import * as THREE from 'three';
import { expect, it } from 'vitest';
import { SITES, roadDist } from '../src/game/geo';
import { World } from '../src/game/world';
import { Grass } from '../src/render/grass';
import { groundY } from '../src/render/terrain';

function tufts(g: Grass, layer = 0) {
  const mesh = g.group.children[layer] as THREE.InstancedMesh;
  const m = new THREE.Matrix4(), out: THREE.Vector3[] = [];
  for (let i = 0; i < mesh.count; i++) {
    mesh.getMatrixAt(i, m);
    out.push(new THREE.Vector3().setFromMatrixPosition(m));
  }
  return out;
}

it('grass grows on the ground near the player, never on roads or plazas, and stays put as you walk', () => {
  const w = new World(7, { headless: true, populate: false });
  const town = SITES.find(s => s.id === 'town0')!;
  const x = town.x + Math.cos(town.facing) * 60 + 30, z = town.z + Math.sin(town.facing) * 60;
  const g = new Grass(w.geo);
  g.update(x, z);
  const first = tufts(g);
  expect(first.length).toBeGreaterThan(500);
  for (const p of first) {
    expect(Math.hypot(p.x - x, p.z - z)).toBeLessThanOrEqual(30.01);
    expect(roadDist(p.x, p.z)).toBeGreaterThanOrEqual(3.2);
    expect(Math.hypot(p.x - town.x, p.z - town.z)).toBeGreaterThanOrEqual(26);
    expect(p.y).toBeCloseTo(groundY(w.geo, p.x, p.z) - 0.03, 3);
  }
  // walk 6 m and back: the same tufts are there
  g.update(x + 6, z);
  g.update(x, z);
  const again = tufts(g).map(p => `${p.x.toFixed(3)},${p.z.toFixed(3)}`).sort();
  expect(again).toEqual(first.map(p => `${p.x.toFixed(3)},${p.z.toFixed(3)}`).sort());
});

it('keeps a stable layer of meadow clumps beyond the foreground and hides it underground', () => {
  const w = new World(7, { headless: true, populate: false });
  const town = SITES.find(s => s.id === 'town0')!;
  const x = town.x + Math.cos(town.facing) * 60 + 30, z = town.z + Math.sin(town.facing) * 60;
  const g = new Grass(w.geo);
  g.update(x, z);
  const meadow = tufts(g, 2);
  expect(meadow.some(p => Math.hypot(p.x - x, p.z - z) > 75)).toBe(true);
  for (const p of meadow) {
    expect(Math.hypot(p.x - x, p.z - z)).toBeLessThanOrEqual(90.01);
    expect(roadDist(p.x, p.z)).toBeGreaterThanOrEqual(3.2);
    expect(p.y).toBeCloseTo(groundY(w.geo, p.x, p.z) - 0.03, 3);
  }
  g.update(5000, 0);
  expect(g.group.visible).toBe(false);
  g.update(x, z);
  expect(g.group.visible).toBe(true);
  expect(tufts(g, 2)).toEqual(meadow);
});
