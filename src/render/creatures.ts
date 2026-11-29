import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import wolfUrl from '../assets/timber-wolf.glb?url';
import boarUrl from '../assets/wild-boar.glb?url';
import bearUrl from '../assets/moss-bear.glb?url';
import ratUrl from '../assets/river-rat.glb?url';
import spiderUrl from '../assets/cave-spider.glb?url';
import crabUrl from '../assets/shore-crab.glb?url';
import type { MobDef } from '../game/data';
import type { Entity } from '../game/types';
import type { Rig } from './models';
import { fromZero } from './anim';

/**
 * Creatures with a sculpted model, by MobDef variant. Each GLB comes from a script in `art/`
 * and has Idle, Stride, Bite and Fall clips. `tints` dyes a material with one of the
 * creature's colours (the vertex colours carry the pattern), times a brightness that
 * suits that model's paint. `stride` is the ground speed, in metres a second at scale 1,
 * at which the Stride clip plays at normal speed.
 */
export const CREATURES: Record<string, { url: string; tints: Record<string, [keyof Pick<MobDef, 'color' | 'color2'>, number]>; stride: number }> = {
  wolf: { url: wolfUrl, tints: { GuardHair: ['color', 2.8], Underfur: ['color2', 1.45] }, stride: 1.65 },
  boar: { url: boarUrl, tints: { Coat: ['color', 2.6], Bristle: ['color2', 3.3] }, stride: 1.3 },
  rat: { url: ratUrl, tints: { Coat: ['color', 3.2], Belly: ['color2', 1.7] }, stride: 2.4 },
  spider: { url: spiderUrl, tints: { Coat: ['color', 2.6], Pattern: ['color2', 1.9] }, stride: 2 },
  crab: { url: crabUrl, tints: { Coat: ['color', 2.4], Pattern: ['color2', 1.2] }, stride: 1.6 },
  bear: { url: bearUrl, tints: { Coat: ['color', 3.6], Moss: ['color2', 1.7] }, stride: 1.5 },
};

export async function loadCreature(variant: string) {
  const { scene, animations } = await new GLTFLoader().loadAsync(CREATURES[variant].url);
  fromZero(animations);
  function clip(name: string) {
    const result = THREE.AnimationClip.findByName(animations, name);
    if (!result) throw new Error(`Missing ${variant} animation: ${name}`);
    return result;
  }
  const height = new THREE.Box3().setFromObject(scene).max.y;
  return { variant, scene, height, idle: clip('Idle'), stride: clip('Stride'), bite: clip('Bite'), fall: clip('Fall') };
}
export type CreatureAsset = Awaited<ReturnType<typeof loadCreature>>;

// Cache dyed materials by coat so packs share geometry and materials but pose independently.
const coats = new Map<string, THREE.MeshStandardMaterial>();
function tint(material: THREE.MeshStandardMaterial, color: string, brightness: number) {
  const key = `${material.uuid}${color}`;
  let dyed = coats.get(key);
  if (!dyed) {
    dyed = material.clone();
    dyed.color.set(color).multiplyScalar(brightness);
    coats.set(key, dyed);
  }
  return dyed;
}

export function buildCreature(e: Entity, asset: CreatureAsset): Rig {
  const def = CREATURES[asset.variant];
  const body = clone(asset.scene) as THREE.Group;
  body.traverse(node => {
    if (!(node instanceof THREE.SkinnedMesh)) return;
    node.castShadow = true;
    node.geometry.userData.shared = true;
    const material = node.material as THREE.MeshStandardMaterial;
    const dye = def.tints[material.name];
    if (dye) node.material = tint(material, e.mob![dye[0]], dye[1]);
  });
  const mixer = new THREE.AnimationMixer(body);
  const idle = mixer.clipAction(asset.idle), stride = mixer.clipAction(asset.stride);
  const bite = mixer.clipAction(asset.bite), fall = mixer.clipAction(asset.fall);
  for (const once of [bite, fall]) {
    once.setLoop(THREE.LoopOnce, 1);
    once.clampWhenFinished = true;
  }
  const phase = (e.id * 0.618034) % 1;
  let current = idle;
  idle.play();
  idle.time = phase * idle.getClip().duration;
  const root = new THREE.Group();
  root.add(body);
  root.scale.setScalar(e.scale);

  function updatePose(dt: number, moved: number, dead: boolean, swingT: number) {
    const speed = moved / Math.max(dt * e.scale, 0.001);
    const next = dead ? fall : swingT < bite.getClip().duration ? bite : speed > 0.12 ? stride : idle;
    if (next !== current || (next === bite && swingT === 0)) {
      next.reset().play();
      if (next === stride) next.time = phase * stride.getClip().duration;
      if (next !== current) next.crossFadeFrom(current, next === bite ? 0.06 : 0.12, false);
      current = next;
    }
    stride.timeScale = THREE.MathUtils.clamp(speed / def.stride, 0.4, 2.7);
    mixer.update(dt);
  }

  return { root, body, legs: [], arms: [], height: asset.height * e.scale, kind: 'quadruped',
    phase, swingT: 9, castT: 0, casting: null, dieT: -1, updatePose };
}
