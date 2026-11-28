import * as THREE from 'three';
import { Geo, SITES, WORLD_R, FRONTIER_R, sectorOf, roadDist } from '../game/geo';
import { smoothstep } from '../game/noise';
import { hash2 } from '../game/rng';
import { groundColor, groundY } from './terrain';
import { swayMaterial } from './props';

const RADIUS = 30;     // metres of grass around the player
const CELL = 0.62;     // one chance of a tuft per cell
const MOVE = 4;        // re-plant once the player has moved this far
const MAX_TUFTS = 7500, MAX_FLOWERS = 900;

/** Both windings of each triangle, all normals up: tufts are lit like the ground from either side. */
function upFacing(pos: number[], col: number[]) {
  const p2: number[] = [], c2: number[] = [];
  for (let t = 0; t < pos.length; t += 9) {
    p2.push(...pos.slice(t, t + 9), ...pos.slice(t + 6, t + 9), ...pos.slice(t + 3, t + 6), ...pos.slice(t, t + 3));
    c2.push(...col.slice(t, t + 9), ...col.slice(t + 6, t + 9), ...col.slice(t + 3, t + 6), ...col.slice(t, t + 3));
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p2, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(c2, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(p2.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  return g;
}

/** Five thin, tapered blades fanning out, each bent a little. */
function tuftGeometry() {
  const pos: number[] = [], col: number[] = [];
  for (let b = 0; b < 5; b++) {
    const a = (b / 5) * Math.PI * 2 + 0.4;
    const dx = Math.cos(a), dz = Math.sin(a);
    const out = 0.05 + 0.04 * (b % 2);
    const w = 0.035, h = 0.34 + 0.1 * ((b * 7) % 3) / 2;
    const ox = dx * 0.03, oz = dz * 0.03;
    const p0 = [ox - dz * w, 0, oz + dx * w], p1 = [ox + dz * w, 0, oz - dx * w];
    const m0 = [ox + dx * out * 0.5 - dz * w * 0.6, h * 0.55, oz + dz * out * 0.5 + dx * w * 0.6];
    const m1 = [ox + dx * out * 0.5 + dz * w * 0.6, h * 0.55, oz + dz * out * 0.5 - dx * w * 0.6];
    const tip = [ox + dx * out * 1.6, h, oz + dz * out * 1.6];
    const shade = (y: number) => 0.7 + 0.45 * (y / h);
    for (const tri of [[p0, p1, m1], [p0, m1, m0], [m0, m1, tip]]) {
      for (const v of tri) { pos.push(...v); const s = shade(v[1]); col.push(s, s, s); }
    }
  }
  return upFacing(pos, col);
}

/** A stem and a little four-petalled head; the head takes the instance colour. */
function flowerGeometry() {
  const head = new THREE.OctahedronGeometry(0.095, 0).scale(1, 0.5, 1).translate(0, 0.3, 0);
  const stem = new THREE.BufferGeometry();
  stem.setAttribute('position', new THREE.Float32BufferAttribute([-0.014, 0, 0, 0.014, 0, 0, 0, 0.3, 0], 3));
  const parts = [stem, head];
  const pos: number[] = [], col: number[] = [];
  parts.forEach((g, k) => {
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      pos.push(p.getX(i), p.getY(i), p.getZ(i));
      // stems are tinted green by dividing out the head colour later; keep them dark
      const c = k === 0 ? 0.35 : 1;
      col.push(c, c, c);
    }
  });
  return upFacing(pos, col);
}

const FLOWERS = ['#f4e26b', '#ffffff', '#c99be8', '#f08a5d', '#8ec5ff'];

/**
 * Grass tufts and wildflowers around the player. Each spot on the ground decides for itself
 * (from a hash of where it is) whether it grows anything, so the same tufts are there whenever
 * you come back, and only the ring at the edge changes as you walk.
 */
export class Grass {
  readonly group = new THREE.Group();
  private tufts: THREE.InstancedMesh;
  private flowers: THREE.InstancedMesh;
  private cx = Infinity;
  private cz = Infinity;

  constructor(private geo: Geo) {
    const material = swayMaterial(0, 0.22, { flatShading: false });
    this.tufts = new THREE.InstancedMesh(tuftGeometry(), material, MAX_TUFTS);
    this.flowers = new THREE.InstancedMesh(flowerGeometry(), material, MAX_FLOWERS);
    for (const m of [this.tufts, this.flowers]) {
      m.receiveShadow = true;
      m.frustumCulled = false;
      m.count = 0;
      this.group.add(m);
    }
    this.group.name = 'grass';
  }

  /** How lush the grass is here, 0 to 1: none on water, sand, roads, plazas, rock and snow. */
  private lushness(x: number, z: number, h: number) {
    if (h < 1.3 || Math.hypot(x, z) > WORLD_R - 30) return 0;
    const slope = Math.hypot(this.geo.height(x + 1, z) - h, this.geo.height(x, z + 1) - h);
    if (slope > 0.55 || h > 30) return 0;
    if (roadDist(x, z) < 3.2) return 0;
    for (const s of SITES) {
      const pr = s.kind === 'town' ? 26 : s.kind === 'gate' ? 20 : s.kind === 'keep' ? 24 : 0;
      if (pr && Math.hypot(x - s.x, z - s.z) < pr) return 0;
    }
    const sector = sectorOf(x, z);
    const home = smoothstep(FRONTIER_R - 40, FRONTIER_R + 60, Math.hypot(x, z));
    // Hroth's tundra is thin; the frontier is trampled
    const base = sector === 2 ? 0.45 - home * 0.25 : 0.75 + home * 0.2;
    return base * (1 - smoothstep(0.3, 0.55, slope)) * (1 - smoothstep(18, 30, h)) * smoothstep(1.3, 2.2, h);
  }

  /** What grows in each ground cell, worked out once and kept while the cell is near the player. */
  private cells = new Map<number, Spot | null>();

  private spot(i: number, j: number): Spot | null {
    const seed = this.geo.seed;
    const px = (i + hash2(i, j, seed + 1)) * CELL, pz = (j + hash2(i, j, seed + 2)) * CELL;
    const h = this.geo.height(px, pz);
    const lush = this.lushness(px, pz, h);
    const roll = hash2(i, j, seed + 3);
    if (roll > lush) return null;
    const flower = roll < lush * 0.06 && sectorOf(px, pz) !== 2;
    const colour = new THREE.Color();
    if (flower) colour.set(FLOWERS[Math.floor(hash2(i, j, seed + 6) * FLOWERS.length)]);
    else {
      // the ground's own colour, a little brighter and greener; nothing grows on snow
      groundColor(this.geo, px, pz, h, 0.2, colour);
      if (colour.r + colour.g + colour.b > 1.6) return null;
      colour.multiplyScalar(1.12);
      colour.g *= 1.06;
    }
    return {
      x: px, y: groundY(this.geo, px, pz) - 0.03, z: pz, flower, colour,
      angle: hash2(i, j, seed + 5) * Math.PI * 2,
      size: 0.75 + hash2(i, j, seed + 4) * 0.6, tall: 0.8 + hash2(i, j, seed + 7) * 0.6,
    };
  }

  update(x: number, z: number) {
    if (Math.hypot(x - this.cx, z - this.cz) < MOVE) return;
    this.cx = x;
    this.cz = z;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), p = new THREE.Vector3();
    const up = new THREE.Vector3(0, 1, 0);
    let nt = 0, nf = 0;
    const i0 = Math.floor((x - RADIUS) / CELL), i1 = Math.ceil((x + RADIUS) / CELL);
    const j0 = Math.floor((z - RADIUS) / CELL), j1 = Math.ceil((z + RADIUS) / CELL);
    // forget cells well out of reach
    for (const key of this.cells.keys()) {
      const i = Math.floor(key / 65536) - 32768, j = (key % 65536) - 32768;
      if (Math.abs(i * CELL - x) > RADIUS + 10 || Math.abs(j * CELL - z) > RADIUS + 10) this.cells.delete(key);
    }
    for (let i = i0; i <= i1; i++) {
      for (let j = j0; j <= j1; j++) {
        const key = (i + 32768) * 65536 + (j + 32768);
        let s = this.cells.get(key);
        if (s === undefined) { s = this.spot(i, j); this.cells.set(key, s); }
        if (!s) continue;
        const d = Math.hypot(s.x - x, s.z - z);
        if (d > RADIUS) continue;
        // shrink toward the edge of the patch so it fades in rather than pops
        const size = s.size * (0.35 + 0.65 * (1 - smoothstep(RADIUS * 0.75, RADIUS, d)));
        q.setFromAxisAngle(up, s.angle);
        p.set(s.x, s.y, s.z);
        if (s.flower) {
          if (nf >= MAX_FLOWERS) continue;
          sc.setScalar(size * 1.1);
          this.flowers.setMatrixAt(nf, m.compose(p, q, sc));
          this.flowers.setColorAt(nf++, s.colour);
        } else {
          if (nt >= MAX_TUFTS) continue;
          sc.set(size, size * s.tall, size);
          this.tufts.setMatrixAt(nt, m.compose(p, q, sc));
          this.tufts.setColorAt(nt++, s.colour);
        }
      }
    }
    this.tufts.count = nt;
    this.flowers.count = nf;
    for (const mesh of [this.tufts, this.flowers]) {
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
  }
}

interface Spot { x: number; y: number; z: number; angle: number; size: number; tall: number; flower: boolean; colour: THREE.Color }
