import { describe, expect, it } from 'vitest';
import { watchpost } from '../src/game/beacon';
import { classFor } from '../src/game/data';
import { REALMS } from '../src/game/geo';
import { World } from '../src/game/world';
import { migrateChar } from '../src/ui/save';

describe('the Captain’s warning', () => {
  for (const realm of REALMS) {
    it(`calls visible reserves and pays once in realm ${realm}`, () => {
      const w = new World(7, { headless: true, populate: false });
      const ch = World.newChar('Recruit', realm, classFor(realm, 'healer'));
      const p = w.spawnPlayer(ch);
      const purse = ch.copper;
      w.beacon.accept('tank');
      w.beacon.accept('tank');
      expect(ch.party).toHaveLength(1);
      expect(ch.copper).toBe(purse);
      expect(w.beacon.prompt()).toBe('');
      Object.assign(p, watchpost(realm));
      w.gatherParty(true);
      expect(w.beacon.prompt()).toMatch(/warning/);
      w.beacon.interact();
      const runner = w.list.find(e => e.name === 'Signal runner')!;
      for (let i = 0; i < 17; i++) {
        p.target = runner.id;
        w.useAbility(p, 'mend', runner.id);
        w.run(1);
      }
      expect(w.beacon.prompt()).toMatch(/Light/);
      w.beacon.interact();
      const rp = ch.rp;
      w.beacon.interact();
      expect(ch.rp).toBe(rp);
      expect(ch.beacon).toBe('lit');
      expect(w.list.filter(e => e.name.endsWith(' reserve'))).toHaveLength(3);
      w.run(46);
      expect(w.list.some(e => e.name.endsWith(' reserve'))).toBe(false);
    });
  }

  it('retries after losing the runner and restores the warning on load', () => {
    const w = new World(4, { populate: false });
    const ch = World.newChar('Recruit', 0, 'warden');
    ch.version = 5;
    migrateChar(ch);
    expect(ch.beacon).toBe('available');
    const p = w.spawnPlayer(ch);
    w.beacon.accept(null);
    Object.assign(p, watchpost(0));
    w.beacon.interact();
    w.kill(w.list.find(e => e.name === 'Signal runner')!, w.list.find(e => e.name.endsWith(' scout'))!);
    w.run(1);
    expect(w.beacon.prompt()).toMatch(/warning/);
    w.beacon.interact();
    const next = new World(4, { populate: false });
    next.spawnPlayer(structuredClone(w.dump()));
    expect(next.beacon.prompt()).toMatch(/warning/);
    expect(next.char!.rp).toBe(0);
  });
});
