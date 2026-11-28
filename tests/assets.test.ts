import { describe, expect, it } from 'vitest';
import { MOBS } from '../src/game/data';
import { CREATURES } from '../src/render/creatures';

const models = import.meta.glob<string>('../src/assets/*.glb', { query: '?inline', import: 'default', eager: true });
const scripts = import.meta.glob<string>('../art/*.py', { query: '?raw', import: 'default', eager: true });
const fileOf = (path: string) => path.split('/').pop()!.split('?')[0];

/** A GLB's size and its JSON chunk: scenes, materials, skins and animations. */
function gltf(file: string) {
  const inline = Object.entries(models).find(([path]) => fileOf(path) === file)?.[1];
  if (!inline) throw new Error(`No model ${file} in src/assets`);
  const bytes = Uint8Array.from(atob(inline.split(',')[1]), (c) => c.charCodeAt(0));
  const view = new DataView(bytes.buffer);
  expect(view.getUint32(0, true)).toBe(0x46546c67); // 'glTF'
  const json = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + view.getUint32(12, true))));
  return { size: bytes.length, json };
}

describe('creature models', () => {
  for (const [variant, def] of Object.entries(CREATURES)) {
    it(`${variant} has the clips and dyeable materials the renderer uses`, () => {
      const { json } = gltf(fileOf(def.url));
      expect(json.animations.map((a: { name: string }) => a.name).sort()).toEqual(['Bite', 'Fall', 'Idle', 'Stride']);
      const materials = json.materials.map((m: { name: string }) => m.name);
      for (const name of Object.keys(def.tints)) expect(materials).toContain(name);
      expect(json.skins).toHaveLength(1);
      expect(MOBS.some((m) => m.variant === variant)).toBe(true);
    });
  }

  it('every model in src/assets is built by a script in art/ and stays small', () => {
    const built = Object.entries(scripts).map(([path, source]) => source.match(/'src\/assets\/([\w-]+\.glb)'/)?.[1] ?? `${fileOf(path)} builds nothing`);
    expect(Object.keys(models).map(fileOf).sort()).toEqual(built.sort());
    for (const file of built) expect(gltf(file).size).toBeLessThan(400_000);
  });
});
