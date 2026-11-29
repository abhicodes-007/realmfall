/**
 * Dungeon textures, baked in a worker so the game doesn't stall while they are made. Each
 * texture starts as a flat placeholder and is swapped in when its pixels arrive.
 */
import * as THREE from 'three';
import type { Theme } from '../game/dungeon';
import { bakeTex, TEX_SIZE, type TexData, type TexPart } from './dungeonTexGen';

/** Metres of floor or wall one texture covers. */
export const TILE = 4;

export interface DungeonTex { map: THREE.Texture; normal: THREE.Texture; emissive?: THREE.Texture }

const flat = (rgba: number[], srgb: boolean) => {
  const t = new THREE.DataTexture(new Uint8Array(rgba), 1, 1);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
};
const placeholder = { map: flat([150, 150, 150, 255], true), normal: flat([128, 128, 255, 255], false), emissive: flat([0, 0, 0, 255], true) };

function texture(data: Uint8Array, srgb: boolean) {
  const t = new THREE.DataTexture(data, TEX_SIZE, TEX_SIZE);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

let worker: Worker | null | undefined;
const waiting = new Map<number, (d: TexData) => void>();
let nextId = 1;
function bake(theme: Theme, part: TexPart): Promise<TexData> {
  if (worker === undefined) {
    try {
      worker = new Worker(new URL('./dungeonTex.worker.ts', import.meta.url), { type: 'module' });
      worker.onmessage = (e: MessageEvent<TexData & { id: number }>) => {
        waiting.get(e.data.id)?.(e.data);
        waiting.delete(e.data.id);
      };
    } catch {
      worker = null;
    }
  }
  if (!worker) return new Promise((done) => setTimeout(() => done(bakeTex(theme, part)), 0));
  const id = nextId++;
  worker.postMessage({ id, theme, part });
  return new Promise((done) => waiting.set(id, done));
}

/**
 * A material's textures, filled in when they are ready. `onReady` runs once the real ones are
 * in place (to swap them onto the material).
 */
export function dungeonTex(theme: Theme, part: TexPart, glow: boolean, onReady: (t: DungeonTex) => void): DungeonTex {
  bake(theme, part).then((d) => onReady({ map: texture(d.map, true), normal: texture(d.normal, false), emissive: d.emissive ? texture(d.emissive, true) : undefined }));
  return { map: placeholder.map, normal: placeholder.normal, emissive: glow ? placeholder.emissive : undefined };
}
