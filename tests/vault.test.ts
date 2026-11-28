import { expect, it } from 'vitest';
import { classFor } from '../src/game/data';
import { UNDERDEEP, dungeonAt, startOf } from '../src/game/dungeon';
import { REALMS, type RealmId } from '../src/game/geo';
import { World, dist } from '../src/game/world';

function expedition(realm: RealmId) {
  const w = new World(7, { populate: false, headless: true });
  w.war.setup();
  const ch = World.newChar('Delver', realm, classFor(realm, 'tank'));
  ch.level = 20;
  const p = w.spawnPlayer(ch);
  const crown = w.keeps.find(k => k.site.id === 'keepC')!;
  const stair = w.entrances.find(e => e.dungeon === UNDERDEEP && e.realm === realm)!;
  p.x = stair.x;
  p.z = stair.z;
  function capture(owner: RealmId) {
    const lord = w.get(crown.lordId)!;
    const raider = w.makeCombatant('soldier', classFor(owner, 'tank'), owner, 20, lord.x, lord.z, 'Raider');
    w.damage(lord, raider, lord.hp, 'melee', false, 'hit');
  }
  return { w, p, stair, capture };
}

for (const realm of REALMS) {
  it(`checks Highcrown and the correct stair for realm ${realm}, including after a reload`, () => {
    const { w, p, stair, capture } = expedition(realm);
    expect(w.enterDungeon(UNDERDEEP.id)).toMatch(/neutral/);
    expect(w.instance).toBeNull();
    capture(realm);
    const wrong = w.entrances.find(e => e.dungeon === UNDERDEEP && e.realm !== realm)!;
    p.x = wrong.x;
    p.z = wrong.z;
    expect(w.enterDungeon(UNDERDEEP.id)).toMatch(/own frontier gate/);
    p.x = stair.x;
    p.z = stair.z;
    expect(w.enterDungeon(UNDERDEEP.id)).toBeNull();
    expect(dungeonAt(p.x, p.z)).toBe(UNDERDEEP);
    const fresh = new World(7, { populate: false });
    const restored = fresh.spawnPlayer(structuredClone(w.dump()));
    expect(dist(restored, stair)).toBeCloseTo(6);
    expect(w.leaveDungeon()).toBeNull();
    expect(dist(p, stair)).toBeCloseTo(6);
  });
}

it('keeps the party and the cleared rooms intact as a new owner sends a patrol', () => {
  const { w, p, stair, capture } = expedition(0);
  capture(0);
  w.hire('healer', 0);
  expect(w.enterDungeon(UNDERDEEP.id)).toBeNull();
  const keeper = w.list.find(e => e.boss === 'cinder_keeper')!;
  w.kill(keeper, p);
  const party = w.companions().map(e => e.id);
  const patrol = () => w.list.filter(e => e.dungeon === UNDERDEEP.id && e.kind === 'guard');
  p.x = UNDERDEEP.ox + 53;
  p.z = -50;
  w.gatherParty(true);
  capture(1);
  w.run(8);
  expect(patrol()).toHaveLength(0);
  expect(w.instance).toBe(UNDERDEEP.id);
  expect(w.companions().map(e => e.id)).toEqual(party);
  expect(keeper.dead).toBe(true);
  w.run(16);
  expect(patrol()).toHaveLength(3);
  expect(patrol().every(e => e.realm === 1)).toBe(true);
  expect(patrol().some(e => e.x > UNDERDEEP.ox + 16)).toBe(true);
  Object.assign(p, startOf(UNDERDEEP));
  p.lastCombat = -99;
  expect(w.leaveDungeon()).toBeNull();
  expect(patrol()).toHaveLength(0);
  expect(dist(p, stair)).toBeCloseTo(6);
  expect(w.enterDungeon(UNDERDEEP.id)).toMatch(/Eldwyn/);
});

it('replaces a pending incursion on a quick recapture and releases outside after death', () => {
  const { w, p, stair, capture } = expedition(2);
  capture(2);
  expect(w.enterDungeon(UNDERDEEP.id)).toBeNull();
  capture(1);
  w.run(4);
  capture(0);
  w.run(13);
  const patrols = w.list.filter(e => e.dungeon === UNDERDEEP.id && e.kind === 'guard');
  expect(patrols.map(e => e.realm)).toEqual([0, 0, 0]);
  w.kill(p, patrols[0]);
  w.release();
  expect(w.instance).toBeNull();
  expect(dist(p, stair)).toBeCloseTo(6);
  expect(w.list.some(e => e.dungeon === UNDERDEEP.id)).toBe(false);
});
