import { describe, expect, it } from 'vitest';
import { CHARGE, chargeMask, crestOf, ownerColor, type Crest } from '../src/render/heraldry';

const OWNERS = [0, 1, 2, -1] as const;

function lum(hex: string) {
  const n = parseInt(hex.slice(1), 16);
  const lin = (c: number) => {
    const s = c / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  const r = lin((n >> 16) & 255), g = lin((n >> 8) & 255), b = lin(n & 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string) {
  const [hi, lo] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (hi + 0.05) / (lo + 0.05);
}

function runs(mask: Uint8Array, n: number, y: number) {
  let count = 0, on = false;
  for (let x = 0; x < n; x++) {
    const v = mask[y * n + x] === 1;
    if (v && !on) count++;
    on = v;
  }
  return count;
}

describe('realm charges', () => {
  it('gives each realm and Mistborn its own device', () => {
    expect(OWNERS.map(crestOf)).toEqual(['tower', 'oak', 'peaks', 'diamond'] satisfies Crest[]);
    expect(new Set(OWNERS.map(crestOf)).size).toBe(4);
    expect(crestOf(9)).toBe('diamond');
  });

  it('keeps the charge much darker than every field, so grey does not wash it out', () => {
    for (const owner of OWNERS) {
      const ratio = contrast(CHARGE, ownerColor(owner));
      expect(ratio, `${crestOf(owner)} ${ownerColor(owner)}`).toBeGreaterThan(4);
      expect(lum(CHARGE)).toBeLessThan(lum(ownerColor(owner)) / 5);
    }
  });

  it('draws four shapes that do not resemble each other', () => {
    const masks = OWNERS.map((o) => chargeMask(o, 48));
    for (let i = 0; i < masks.length; i++) {
      for (let j = i + 1; j < masks.length; j++) {
        let diff = 0;
        for (let k = 0; k < masks[i].length; k++) if (masks[i][k] !== masks[j][k]) diff++;
        expect(diff / masks[i].length, `${crestOf(OWNERS[i])} vs ${crestOf(OWNERS[j])}`).toBeGreaterThan(0.08);
      }
    }
  });

  it('builds Valmora’s tower out of three battlements over one wall', () => {
    const n = 64;
    const m = chargeMask(0, n);
    const row = (y: number) => runs(m, n, Math.round(y / 64 * n));
    expect(row(12)).toBe(3);
    expect(row(44)).toBe(1);
    // The gaps between the merlons are empty.
    expect(m[Math.round(12 / 64 * n) * n + Math.round(21 / 64 * n)]).toBe(0);
  });

  it('splits Hroth’s peak into two summits', () => {
    const n = 64;
    const m = chargeMask(2, n);
    const top = (x0: number, x1: number) => {
      for (let y = 0; y < n; y++) for (let x = x0; x < x1; x++) if (m[y * n + x]) return y;
      return n;
    };
    const left = top(0, n / 2), right = top(n / 2, n);
    expect(left).toBeLessThan(n * 0.2);
    expect(right).toBeLessThan(n * 0.2);
    const mid = Math.floor(n / 2);
    // The cleft is empty well below the summits, and the base is solid.
    expect(m[Math.round(n * 0.22) * n + mid]).toBe(0);
    expect(m[Math.round(n * 0.85) * n + mid]).toBe(1);
  });

  it('leaves the middle of Mistborn’s diamond empty', () => {
    const n = 64;
    const m = chargeMask(-1, n);
    const at = (x: number, y: number) => m[Math.round(y / 64 * n) * n + Math.round(x / 64 * n)];
    expect(at(32, 32)).toBe(0);
    expect(at(32, 8)).toBe(1);
    expect(at(32, 56)).toBe(1);
    expect(at(8, 32)).toBe(1);
    expect(at(56, 32)).toBe(1);
    expect(at(4, 4)).toBe(0);
    expect(at(60, 4)).toBe(0);
  });

  it('gives Eldwyn an oak that branches, wider than its trunk', () => {
    const n = 64;
    const m = chargeMask(1, n);
    const width = (y: number) => {
      let a = n, b = -1;
      const row = Math.round(y / 64 * n);
      for (let x = 0; x < n; x++) if (m[row * n + x]) { a = Math.min(a, x); b = x; }
      return b < 0 ? 0 : b - a + 1;
    };
    expect(width(56)).toBeGreaterThan(4);
    expect(width(56)).toBeLessThan(width(30) * 0.55);
    // Sky between the left limb and the crown: a hole with paint on both sides.
    const y = Math.round(18 / 64 * n);
    let hole = false;
    for (let x = 2; x < n - 2; x++) {
      if (m[y * n + x]) continue;
      const left = m.subarray(y * n, y * n + x).includes(1);
      const right = m.subarray(y * n + x + 1, y * n + n).includes(1);
      if (left && right) hole = true;
    }
    expect(hole).toBe(true);
    // The trunk stands at the bottom centre.
    expect(m[(n - 2) * n + Math.floor(n / 2)]).toBe(1);
  });
});
