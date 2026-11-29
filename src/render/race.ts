/**
 * How each race changes a hero's body. The same proportions shape the sculpted hero GLBs (by
 * scaling and leaning bones of the shared skeleton, so any class model takes them) and the
 * block-built people everyone else uses. Ears, tusks, brows and moss are small meshes pinned to
 * the head or chest. Size is only for show: the game gives every race the same reach and hitbox.
 */
import * as THREE from 'three';
import type { RaceId } from '../game/data';
import type { Entity } from '../game/types';

export interface RaceBody {
  /** overall height */
  size: number;
  /** leg length (thicker and longer together) */
  legs: number;
  /** arm length, on top of bulk */
  arms: number;
  /** chest and shoulders; arms grow with it */
  bulk: number;
  /** head size, whatever the bulk */
  head: number;
  /** hands, and what they hold */
  hands: number;
  /** forward lean of the upper back, in radians */
  hunch: number;
  ears: 'none' | 'pointed' | 'leaf' | 'goblin';
  tusks: boolean;
  brow: boolean;
  moss: boolean;
  /** skin tones; none keeps the usual human ones */
  skin?: string[];
  hair?: string[];
}

const PLAIN: RaceBody = { size: 1, legs: 1, arms: 1, bulk: 1, head: 1, hands: 1, hunch: 0, ears: 'none', tusks: false, brow: false, moss: false };

export const RACE_BODY: Record<RaceId, RaceBody> = {
  hearthling: { ...PLAIN, size: 0.8, legs: 0.82, arms: 0.9, bulk: 1.1, head: 1.12 },
  valmoran: PLAIN,
  ironborn: { ...PLAIN, size: 1.2, legs: 1.02, arms: 0.98, bulk: 1.14, head: 0.9, hands: 1.1, hunch: 0.05, brow: true },
  thistlekin: { ...PLAIN, size: 0.72, legs: 0.8, arms: 1, bulk: 0.88, head: 1.38, ears: 'leaf', skin: ['#e9d3ad', '#d7dcae', '#e3c9b8'], hair: ['#c9a14a', '#7d9a4a', '#d9d2c0', '#a0603a'] },
  eldwynn: { ...PLAIN, size: 1.05, legs: 1.06, arms: 1, bulk: 0.92, head: 0.96, ears: 'pointed', skin: ['#f3dcc2', '#e9cfae', '#d9b996'] },
  barkborn: { ...PLAIN, size: 1.24, legs: 0.98, arms: 1.04, bulk: 1.16, head: 0.94, hands: 1.15, hunch: 0.08, brow: true, moss: true, skin: ['#7a5a3a', '#6b5236', '#86684a'], hair: ['#5f7a35', '#4c6a2e', '#728a3c'] },
  rimeling: { ...PLAIN, size: 0.74, legs: 0.8, arms: 1.08, bulk: 0.9, head: 1.26, hunch: 0.14, ears: 'goblin', skin: ['#a3bcd2', '#aac6cf', '#93aec6'], hair: ['#e8eef2', '#c8d2da', '#2c3440'] },
  hrothi: { ...PLAIN, size: 1.03, bulk: 1.04 },
  troll: { ...PLAIN, size: 1.3, legs: 0.88, arms: 1.14, bulk: 1.2, head: 0.84, hands: 1.3, hunch: 0.34, tusks: true, brow: true, skin: ['#8a9396', '#7c898b', '#949086'], hair: ['#2e2a26', '#4a4038', '#6a6e70'] },
};

export function raceBody(e: Entity): RaceBody {
  return e.race ? RACE_BODY[e.race] : PLAIN;
}

/** Visible height compared with an ordinary hero, for nameplates and the camera. */
export function raceHeight(b: RaceBody) {
  return b.size * (0.54 + 0.46 * b.legs);
}

/** Where the face is, in the head's own space: forward is +x, up is +y and the sides are ±z. */
export interface HeadFrame { front: number; back: number; side: number; bottom: number; top: number }

type MatFn = (colour: string) => THREE.Material;

function part(geo: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0) {
  const o = new THREE.Mesh(geo, m);
  o.position.set(x, y, z);
  o.rotation.set(rx, ry, rz);
  o.castShadow = true;
  return o;
}

/**
 * Ears, tusks and a heavy brow, sized to the head. `hooded` hides what a helm or hood would cover.
 */
export function headFeatures(b: RaceBody, f: HeadFrame, skin: string, mat: MatFn, hooded: boolean): THREE.Object3D[] {
  const out: THREE.Object3D[] = [];
  const h = f.top - f.bottom, d = f.front - f.back;
  const mid = (f.front + f.back) / 2;
  const skinM = mat(skin);
  const earY = f.bottom + h * 0.5;
  if (b.ears !== 'none' && !hooded) {
    // a flattened cone sticking out to each side; leaf ears are long and swept back, goblin ears wide
    const [len, wide, sweep, lift] = b.ears === 'pointed' ? [h * 0.42, h * 0.16, 0.9, 0.45]
      : b.ears === 'leaf' ? [h * 0.9, h * 0.3, 0.7, 0.3]
      : [h * 0.75, h * 0.34, 0.35, 0.12];
    const geo = new THREE.ConeGeometry(wide / 2, len, 5).translate(0, len / 2, 0).scale(0.45, 1, 1);
    for (const side of [-1, 1]) {
      // the cone points along +y; tip it out sideways (z), back (-x) and a little up
      const ear = part(geo, skinM, mid - d * 0.08, earY, side * f.side * 0.92);
      ear.rotation.set(side * (Math.PI / 2 - lift), 0, sweep * 0.6);
      out.push(ear);
    }
  }
  if (b.tusks) {
    const geo = new THREE.ConeGeometry(h * 0.075, h * 0.45, 6).translate(0, h * 0.22, 0);
    for (const side of [-1, 1]) {
      out.push(part(geo, mat('#ece3c8'), f.front + d * 0.02, f.bottom + h * 0.12, side * f.side * 0.45, side * 0.3, 0, -0.45));
    }
  }
  if (b.brow && !hooded) {
    const ridge = part(new THREE.BoxGeometry(d * 0.16, h * 0.09, f.side * 1.5), mat(shadeHex(skin, 0.92)), f.front + d * 0.02, f.bottom + h * 0.58, 0);
    ridge.rotation.z = -0.35; // sloping back over the forehead
    out.push(ridge);
  }
  return out;
}

/** Moss on the shoulders of the Barkborn: a few lumps pinned to the chest. */
export function chestMoss(b: RaceBody, width: number, y: number, mat: MatFn): THREE.Object3D[] {
  if (!b.moss) return [];
  const out: THREE.Object3D[] = [];
  const geo = new THREE.IcosahedronGeometry(width * 0.16, 0);
  const greens = ['#5f7a35', '#4c6a2e', '#728a3c'];
  for (let i = 0; i < 6; i++) {
    const side = i % 2 ? 1 : -1;
    const k = Math.floor(i / 2);
    out.push(part(geo, mat(greens[i % 3]), -width * (0.05 + k * 0.12), y + width * 0.05 * (2 - k), side * width * (0.55 + k * 0.12)));
  }
  return out;
}

function shadeHex(hex: string, k: number) {
  const c = new THREE.Color(hex).multiplyScalar(k);
  return `#${c.getHexString()}`;
}

// ---------- sculpted heroes ----------

const frames = new WeakMap<THREE.BufferGeometry, HeadFrame | null>();

/**
 * Measures the head of a skinned model from the vertices the Head bone moves, in that bone's
 * space. The body may be split into several meshes (one per material) under a group named Body.
 */
function measureHead(model: THREE.Object3D): HeadFrame | null {
  const parts: THREE.SkinnedMesh[] = [];
  model.traverse((o) => {
    const m = o as THREE.SkinnedMesh;
    if (m.isSkinnedMesh && (m.name === 'Body' || m.parent?.name === 'Body')) parts.push(m);
  });
  if (!parts.length) return null;
  const key = parts[0].geometry;
  if (frames.has(key)) return frames.get(key)!;
  const box = new THREE.Box3();
  const v = new THREE.Vector3();
  for (const m of parts) {
    const hi = m.skeleton.bones.findIndex((b) => b.name === 'Head');
    const pos = m.geometry.attributes.position, si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight;
    if (hi < 0 || !pos || !si || !sw) continue;
    const toHead = new THREE.Matrix4().multiplyMatrices(m.skeleton.boneInverses[hi], m.bindMatrix);
    for (let i = 0; i < pos.count; i++) {
      let w = 0;
      for (let k = 0; k < 4; k++) if (si.getComponent(i, k) === hi) w += sw.getComponent(i, k);
      if (w >= 0.6) box.expandByPoint(v.fromBufferAttribute(pos, i).applyMatrix4(toHead));
    }
  }
  const f = box.isEmpty() ? null : { front: box.max.x, back: box.min.x, side: Math.max(-box.min.z, box.max.z), bottom: box.min.y, top: box.max.y };
  frames.set(key, f);
  return f;
}

const standard = new Map<string, THREE.MeshStandardMaterial>();
function standardMat(colour: string) {
  let m = standard.get(colour);
  if (!m) standard.set(colour, (m = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.85, flatShading: true })));
  return m;
}

/** Anything a model wears on its head other than these counts as a hat, hood or helm. */
const BARE = /^(Hair|Beard)$/;

/**
 * Shapes a sculpted hero for its race. Bone scales are set once (the animations never touch
 * scale); the lean is added after every animation update, through the returned function.
 * `root` is the group the clone sits in, which is moved down to keep shortened legs on the ground.
 */
export function shapeHero(e: Entity, model: THREE.Object3D, skin: string): () => void {
  const b = raceBody(e);
  if (b === PLAIN) return () => {};
  const bone = (n: string) => model.getObjectByName(n) as THREE.Bone | undefined;
  const hips = bone('Hips'), spine = bone('Spine'), chest = bone('Chest'), neck = bone('Neck'), head = bone('Head');
  if (!hips || !spine || !chest || !neck || !head) return () => {};
  for (const s of ['L', 'R']) {
    bone(`Thigh_${s}`)?.scale.setScalar(b.legs);
    bone(`UpperArm_${s}`)?.scale.setScalar(b.arms);
    bone(`Hand_${s}`)?.scale.setScalar(b.hands);
  }
  chest.scale.setScalar(b.bulk);
  neck.scale.setScalar(1 / b.bulk);
  // Weapons and shields hang off the arm bones; keep them near their usual size in bigger hands.
  for (const side of ['L', 'R']) {
    for (const [n, k] of [[`Forearm_${side}`, b.arms], [`Hand_${side}`, b.arms * b.hands]] as const) {
      // gear is pivoted at the model's origin, not the hand, so shrink it towards the bone instead
      for (const c of bone(n)?.children ?? []) if (!(c as THREE.Bone).isBone) { c.scale.multiplyScalar(1 / k); c.position.multiplyScalar(1 / k); }
    }
  }
  head.scale.setScalar(b.head);
  // keep the feet on the ground: the hips sit at about the height of an unscaled leg
  model.updateMatrixWorld(true);
  const hipY = new THREE.Vector3().setFromMatrixPosition(hips.matrixWorld).y - new THREE.Vector3().setFromMatrixPosition(model.matrixWorld).y;
  model.position.y -= hipY * (1 - b.legs);

  let hooded = false;
  head.traverse((o) => {
    if (!(o as THREE.Mesh).isMesh || !o.visible || o.parent === head && !o.name) return;
    // a mesh counts if it, or the group it sits in, is something other than hair or a beard
    const named = o.parent === head ? o.name : o.parent?.name ?? '';
    let shown = true;
    for (let p: THREE.Object3D | null = o; p && p !== head; p = p.parent) shown &&= p.visible;
    if (shown && !BARE.test(named) && !BARE.test(o.name)) hooded = true;
  });
  const f = measureHead(model);
  if (f) for (const o of headFeatures(b, f, skin, standardMat, hooded)) head.add(o);
  const chestTop = 0.26;
  for (const o of chestMoss(b, 0.28, chestTop, standardMat)) chest.add(o);

  if (!b.hunch) return () => {};
  // lean the back forward and lift the head back up, so a troll looks ahead rather than at its feet
  const lean = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -b.hunch);
  const lift = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), b.hunch * 0.85);
  return () => {
    chest.quaternion.multiply(lean);
    neck.quaternion.multiply(lift);
  };
}

// ---------- block-built people ----------

export interface Blocks {
  body: THREE.Group;
  legs: THREE.Object3D[];
  head: THREE.Object3D;
  arms: THREE.Object3D[];
}

/** Shapes a block-built person. Their hips are at 0.95 and the face looks along +x. */
export function shapeBlocks(e: Entity, p: Blocks, skin: string, hooded: boolean, mat: MatFn) {
  const b = raceBody(e);
  if (b === PLAIN) return;
  const drop = 0.95 * (1 - b.legs);
  for (const leg of p.legs) { leg.scale.y = b.legs; leg.scale.x = leg.scale.z = 0.5 + b.legs / 2; leg.position.y -= drop; }
  for (const o of p.body.children) {
    if (p.legs.includes(o)) continue;
    o.position.y -= drop;
    // the torso, tabard, belt and cape broaden with the chest
    if (o !== p.head && !p.arms.includes(o)) { o.scale.x *= b.bulk; o.scale.z *= b.bulk; o.position.x *= b.bulk; }
  }
  for (const a of p.arms) {
    a.position.z *= b.bulk;
    a.position.x += b.hunch * 0.35;
    a.scale.setScalar(b.arms * (0.6 + b.bulk * 0.4));
  }
  p.head.scale.setScalar(b.head);
  // no bending a block torso, so a hunch pushes the head forward and down instead
  p.head.position.x += b.hunch * 0.6;
  p.head.position.y -= b.hunch * 0.35;
  const f: HeadFrame = { front: 0.15, back: -0.15, side: 0.14, bottom: 0.01, top: 0.33 };
  for (const o of headFeatures(b, f, skin, mat, hooded)) p.head.add(o);
  for (const o of chestMoss(b, 0.27 * b.bulk, 1.6 - drop, mat)) p.body.add(o);
}
