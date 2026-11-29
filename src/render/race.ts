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
    // Build a tapered pinna with a cupped interior and a rounded outer rim.
    const outline = [[0, -.37], [.18, -.49], [.49, -.28], [.84, .06],
      [1, .29], [.74, .39], [.39, .43], [.10, .29], [0, .12]];
    for (const side of [-1, 1]) {
      const positions: number[] = [], indices: number[] = [];
      for (const [inset, depth] of [[1, -.055], [1, .045], [.78, .12], [.50, .025], [.03, -.015]]) {
        for (const [u, v] of outline) {
          const along = .33 + (u - .33) * inset;
          positions.push(mid + d * (.02 + depth - sweep * along * .43),
            earY + wide * v * inset + len * lift * along,
            side * (f.side * .71 + len * along));
        }
      }
      const count = outline.length;
      for (let ring = 0; ring < 4; ring++) for (let i = 0; i < count; i++) {
        const j = (i + 1) % count, a = ring * count + i, b = ring * count + j;
        indices.push(a, b, b + count, a, b + count, a + count);
      }
      // Close the back of the ear; the front rim and bowl share their normals.
      for (let j = 1; j < count - 1; j++) indices.push(0, j + 1, j);
      if (side > 0) indices.reverse();
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
      geo.setIndex(indices);
      geo.computeVertexNormals();
      const ear = part(geo, skinM, 0, 0, 0);
      ear.name = 'Ear';
      out.push(ear);
    }
  }
  if (b.tusks) {
    // The wide root disappears into the lip; the ivory tip curves back over it.
    const geo = new THREE.LatheGeometry([
      new THREE.Vector2(h * 0.056, 0), new THREE.Vector2(h * 0.069, h * 0.07),
      new THREE.Vector2(h * 0.050, h * 0.17), new THREE.Vector2(h * 0.029, h * 0.26),
      new THREE.Vector2(0, h * 0.34),
    ], 10);
    const vertices = geo.attributes.position;
    for (let i = 0; i < vertices.count; i++) {
      const t = vertices.getY(i) / (h * 0.34);
      vertices.setX(i, vertices.getX(i) + h * 0.08 * Math.sin(t * Math.PI));
    }
    geo.computeVertexNormals();
    for (const side of [-1, 1]) {
      const tusk = part(geo, mat('#dccca9'), f.front - d * 0.065, f.bottom + h * 0.24, side * f.side * 0.41, side * 0.18, 0, -0.13);
      tusk.name = 'Tusk';
      out.push(tusk);
    }
  }
  if (b.brow && !hooded && !b.tusks) {
    const geo = new THREE.SphereGeometry(1, 10, 6).scale(d * 0.08, h * 0.044, f.side * 0.40);
    for (const side of [-1, 1]) {
      const brow = part(geo, mat(shadeHex(skin, 0.79)), f.front - d * 0.075, f.bottom + h * 0.64,
        side * f.side * 0.34, side * 0.18);
      brow.name = 'Brow';
      out.push(brow);
    }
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

/** Fitted costumes store the face and its headwear in one rigid mesh on Head. */
function costumeFace(mesh: THREE.Mesh, head: THREE.Object3D): HeadFrame {
  mesh.geometry.computeBoundingBox();
  const relative = new THREE.Matrix4().copy(head.matrixWorld).invert().multiply(mesh.matrixWorld);
  const box = mesh.geometry.boundingBox!.clone().applyMatrix4(relative);
  const height = box.max.y - box.min.y;
  const top = box.max.y - height * 0.16;
  return { front: box.max.x, back: box.max.x - 0.18, side: Math.min(0.094, box.max.z),
    top, bottom: top - Math.min(0.22, height * 0.78) };
}

/** Keep the painted eyes, creases and beard. Only warm facial pigment takes the race tint. */
function tintCostumeFace(mesh: THREE.Mesh, color: string) {
  const base = mesh.material as THREE.MeshStandardMaterial;
  if (!base.isMeshStandardMaterial || !base.map) return;
  const material = base.clone();
  const bounds = mesh.geometry.boundingBox!;
  material.onBeforeCompile = shader => {
    shader.uniforms.racePigment = { value: new THREE.Color(color) };
    shader.uniforms.faceMin = { value: bounds.min };
    shader.uniforms.faceExtent = { value: bounds.getSize(new THREE.Vector3()) };
    shader.vertexShader = 'varying vec3 faceCoord; uniform vec3 faceMin, faceExtent;\n' + shader.vertexShader;
    shader.vertexShader = shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nfaceCoord = (position - faceMin) / faceExtent;');
    shader.fragmentShader = 'varying vec3 faceCoord; uniform vec3 racePigment;\n' + shader.fragmentShader;
    shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', `
      #include <map_fragment>
      vec3 c = diffuseColor.rgb;
      float warm = smoothstep(0.08, 0.26, (c.r - c.b) / max(c.r, 0.001));
      float mask = warm * smoothstep(0.34, 0.68, faceCoord.x)
        * smoothstep(0.10, 0.29, faceCoord.y) * (1.0 - smoothstep(0.79, 0.91, faceCoord.y));
      float value = dot(c, vec3(0.30, 0.58, 0.12));
      diffuseColor.rgb = mix(c, racePigment * value * 2.25, mask * 0.94);
    `);
  };
  material.userData.raceTint = true;
  mesh.material = material;
}

/**
 * Shapes a sculpted hero for its race. Bone scales are set once (the animations never touch
 * scale); the lean is added after every animation update, through the returned function.
 * `root` is the group the clone sits in, which is moved down to keep shortened legs on the ground.
 */
export function shapeHero(e: Entity, model: THREE.Object3D, skin: string): ((apply: boolean) => void) | undefined {
  const b = raceBody(e);
  if (b === PLAIN) return;
  const bone = (n: string) => model.getObjectByName(n) as THREE.Bone | undefined;
  const hips = bone('Hips'), spine = bone('Spine'), chest = bone('Chest'), neck = bone('Neck'), head = bone('Head');
  if (!hips || !spine || !chest || !neck || !head) return;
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

  const costume = head.children.find(o => (o as THREE.Mesh).isMesh && o.visible
    && !['Hair', 'Beard', 'Helm', 'Hood', 'Hat', 'Crown'].includes(o.name)) as THREE.Mesh | undefined;
  const f = costume ? costumeFace(costume, head) : measureHead(model);
  const covered = costume ? /Sallet|Hood|Cowl|Coif|KettleHelm/.test(costume.name)
    : head.children.some(o => o.visible && ['Helm', 'Hood'].includes(o.name));
  if (costume && (e.race === 'barkborn' || e.race === 'rimeling' || e.race === 'troll')) {
    tintCostumeFace(costume, skin);
  }
  if (f && costume?.name !== 'Sallet') {
    for (const o of headFeatures(b, f, skin, standardMat, covered)) head.add(o);
  }
  const chestTop = 0.26;
  for (const o of chestMoss(b, 0.28, chestTop, standardMat)) chest.add(o);

  if (!b.hunch) return;
  // lean the back forward and lift the head back up, so a troll looks ahead rather than at its feet
  const lean = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -b.hunch);
  const lift = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), b.hunch * 0.85);
  const neutralChest = chest.quaternion.clone(), neutralNeck = neck.quaternion.clone();
  return apply => {
    if (apply) {
      neutralChest.copy(chest.quaternion);
      neutralNeck.copy(neck.quaternion);
      chest.quaternion.multiply(lean);
      neck.quaternion.multiply(lift);
    } else {
      chest.quaternion.copy(neutralChest);
      neck.quaternion.copy(neutralNeck);
    }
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
