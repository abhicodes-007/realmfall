import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone } from 'three/examples/jsm/utils/SkeletonUtils.js';
import wolfUrl from '../assets/timber-wolf.glb?url';
import type { Entity } from '../game/types';
import type { Rig } from './models';

export async function loadWolf() {
  const { scene, animations } = await new GLTFLoader().loadAsync(wolfUrl);
  function clip(name: string) {
    const result = THREE.AnimationClip.findByName(animations, name);
    if (!result) throw new Error(`Missing wolf animation: ${name}`);
    return result;
  }
  return { scene, idle: clip('Idle'), stride: clip('Stride'), bite: clip('Bite'), fall: clip('Fall') };
}
export type WolfAsset = Awaited<ReturnType<typeof loadWolf>>;

// Vertex colours carry the pelt pattern. Only the two fur materials are dyed.
// Cache by coat so packs share geometry and materials but pose independently.
const coats = new Map<string, THREE.MeshStandardMaterial>();
function tint(material: THREE.MeshStandardMaterial, color: string) {
  const key = material.name + color;
  let dyed = coats.get(key);
  if (!dyed) {
    dyed = material.clone();
    dyed.color.set(color).multiplyScalar(material.name === 'GuardHair' ? 2.8 : 1.45);
    coats.set(key, dyed);
  }
  return dyed;
}

export function buildWolf(e: Entity, asset: WolfAsset): Rig {
  const body = clone(asset.scene) as THREE.Group;
  body.traverse(node => {
    if (!(node instanceof THREE.SkinnedMesh)) return;
    node.castShadow = true;
    node.geometry.userData.shared = true;
    const material = node.material as THREE.MeshStandardMaterial;
    if (material.name === 'GuardHair') node.material = tint(material, e.mob!.color);
    if (material.name === 'Underfur') node.material = tint(material, e.mob!.color2);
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
    stride.timeScale = THREE.MathUtils.clamp(speed / 1.65, 0.4, 2.7);
    mixer.update(dt);
  }

  return { root, body, legs: [], arms: [], height: 1.73 * e.scale, kind: 'quadruped',
    phase, swingT: 9, castT: 0, casting: null, dieT: -1, updatePose };
}
