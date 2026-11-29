import { describe, expect, it } from 'vitest';
import { Geo, REALM_DEFS, siteById } from '../src/game/geo';
import { DUNGEONS } from '../src/game/dungeon';
import { ambienceAt } from '../src/ui/ambience';

const geo = new Geo(7);
const at = (x: number, z: number) => ambienceAt(geo.zoneAt(x, z), x, z);

describe('location ambience', () => {
  it('uses town ambience in every realm, and distinct homeland sounds outside town', () => {
    for (const realm of REALM_DEFS) {
      const town = siteById(`town${realm.id}`);
      expect(at(town.x, town.z)).toBe('town');
      const x = town.x * 0.8, z = town.z * 0.8;
      expect(at(x, z)).toBe(['meadow', 'forest', 'snow'][realm.id]);
    }
  });
  it('uses frontier ambience in the central battlefield', () => {
    expect(at(0, 0)).toBe('frontier');
  });
  it('uses each dungeon theme even though dungeons are outside the realm map', () => {
    for (const dungeon of DUNGEONS) {
      expect(at(dungeon.ox, dungeon.oz)).toBe(dungeon.theme);
    }
  });
});
