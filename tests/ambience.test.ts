import { describe, expect, it } from 'vitest';
import { Geo, REALM_DEFS, siteById } from '../src/game/geo';
import { DUNGEONS } from '../src/game/dungeon';
import { ambienceAt, ambienceProfiles, fadeHold, renderChimeLoop } from '../src/ui/ambience';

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

const LOCATIONS = ['town', 'meadow', 'forest', 'snow', 'frontier', 'crypt', 'grove', 'ice', 'cinder'] as const;

describe('ambience profiles', () => {
  it('has a master level in range for every location', () => {
    expect(Object.keys(ambienceProfiles).sort()).toEqual([...LOCATIONS].sort());
    for (const location of LOCATIONS) {
      const level = ambienceProfiles[location].level;
      expect(level).toBeGreaterThan(0);
      expect(level).toBeLessThanOrEqual(1);
    }
  });

  it('holds a fade at the voice level instead of unity', () => {
    for (const profile of Object.values(ambienceProfiles)) {
      expect(fadeHold(profile.level, 10)).toBe(profile.level);
      expect(fadeHold(profile.level, 1.25)).toBeCloseTo(profile.level / 2);
      expect(fadeHold(profile.level, 0)).toBe(0);
    }
    expect(fadeHold(0.55, -1)).toBe(0);
  });

  it('hits each chime near its gain for about its duration', () => {
    for (const sr of [44100, 48000]) {
      for (const [location, profile] of Object.entries(ambienceProfiles)) {
        for (const ch of profile.chimes) {
          const data = renderChimeLoop(sr, ch, 0);
          const note = Math.round(ch.dur * sr);
          let peak = 0;
          let first = -1;
          let last = -1;
          let stray = 0;
          for (let i = 0; i < data.length; i++) {
            const a = Math.abs(data[i]);
            if (i >= note) stray = Math.max(stray, a);
            if (a > peak) peak = a;
            if (a > 1e-5) {
              if (first < 0) first = i;
              last = i;
            }
          }
          const span = first < 0 ? 0 : (last - first + 1) / sr;
          const floor = ch.wave === 'sine' ? 0.95 : 0.55;
          const label = `${location} ${ch.wave} ${ch.freq}Hz @ ${sr}`;
          expect(peak / ch.gain, label).toBeGreaterThan(floor);
          expect(span, label).toBeGreaterThan(ch.dur * 0.85);
          expect(span, label).toBeLessThanOrEqual(ch.dur + 1 / sr);
          expect(stray, label).toBe(0);
          expect(data.length, label).toBe(Math.round(ch.interval * sr));
        }
      }
    }
  });

  it('places a chime burst at a requested offset', () => {
    const chime = ambienceProfiles.ice.chimes[0];
    const sr = 48000;
    const at = 8000;
    const data = renderChimeLoop(sr, chime, at);
    let peakAt = 0;
    for (let i = 1; i < data.length; i++) {
      if (Math.abs(data[i]) > Math.abs(data[peakAt])) peakAt = i;
    }
    expect(data[0]).toBe(0);
    expect(peakAt).toBeGreaterThan(at);
    expect(peakAt).toBeLessThan(at + Math.round(chime.dur * sr));
  });
});
