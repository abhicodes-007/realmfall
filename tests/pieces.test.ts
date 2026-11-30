import { describe, expect, it } from 'vitest';
import { DUNGEONS, los, walkable } from '../src/game/dungeon';
import { World } from '../src/game/world';

describe('solid pillars and furniture', () => {
  for (const d of DUNGEONS) {
    it(`${d.name}: walkers go round its pillars and pieces instead of through them`, () => {
      expect(d.pieces.some((p) => p.kind === 'pillar')).toBe(true);
      expect(d.pieces.some((p) => p.kind === 'large')).toBe(true);
      const w = new World(9, { populate: false, headless: true });
      const p = w.spawnPlayer(World.newChar('Bot', 0, 'warden', 9));
      for (const q of d.pieces) {
        // head-on at it, from one side to the other (along the wall for furniture)
        const ax = q.kind === 'pillar' ? 1 : Math.abs(Math.sin(q.ry)) > 0.5 ? 1 : 0, az = 1 - ax;
        const from = { x: q.x - ax * (q.r + 4), z: q.z - az * (q.r + 4) }, to = { x: q.x + ax * (q.r + 4), z: q.z + az * (q.r + 4) };
        if (!walkable(d, from.x, from.z, 1) || !walkable(d, to.x, to.z, 1)) continue;
        p.x = from.x; p.z = from.z;
        let closest = Infinity;
        for (let i = 0; i < 600 && Math.hypot(to.x - p.x, to.z - p.z) > 0.5; i++) {
          w.moveToward(p, to.x, to.z, 0.05, 0.3);
          closest = Math.min(closest, Math.hypot(p.x - q.x, p.z - q.z));
        }
        expect(Math.hypot(to.x - p.x, to.z - p.z), `${q.kind} at ${(q.x - d.ox).toFixed(1)}, ${(q.z - d.oz).toFixed(1)}`).toBeLessThan(1);
        expect(closest).toBeGreaterThan(q.r + p.radius - 0.05);
      }
    });
  }

  it('a pillar blocks sight and arrows; a sarcophagus can be seen and shot over', () => {
    const d = DUNGEONS[0];
    const pillar = d.pieces.find((p) => p.kind === 'pillar')!;
    expect(los(d, pillar.x - 6, pillar.z, pillar.x + 6, pillar.z)).toBe(false);
    expect(los(d, pillar.x - 6, pillar.z + pillar.r + 1, pillar.x + 6, pillar.z + pillar.r + 1)).toBe(true);
    const tomb = d.pieces.find((p) => p.kind === 'large')!;
    const ax = Math.abs(Math.sin(tomb.ry)) > 0.5 ? 1 : 0, az = 1 - ax;
    expect(los(d, tomb.x - ax * 4, tomb.z - az * 4, tomb.x + ax * 4, tomb.z + az * 4)).toBe(true);
  });
});
