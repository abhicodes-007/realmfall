import * as THREE from 'three';
import { expect, it } from 'vitest';
import { Rng } from '../src/game/rng';
import { World } from '../src/game/world';
import { buildTerrain, groundY } from '../src/render/terrain';

it('groundY matches the drawn terrain, so grass sits on it rather than floating', () => {
  const w = new World(7, { headless: true, populate: false });
  const mesh = buildTerrain(w.geo);
  mesh.updateMatrixWorld();
  const ray = new THREE.Raycaster();
  const rng = new Rng(3);
  for (let k = 0; k < 40; k++) {
    const x = rng.range(-900, 900), z = rng.range(-900, 900);
    ray.set(new THREE.Vector3(x, 500, z), new THREE.Vector3(0, -1, 0));
    const hit = ray.intersectObject(mesh)[0];
    expect(hit, `${x},${z}`).toBeDefined();
    expect(groundY(w.geo, x, z)).toBeCloseTo(hit.point.y, 2);
  }
});
