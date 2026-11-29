/**
 * Procedural, tileable textures for dungeon floors, walls and the rock they are cut into:
 * a colour map, a normal map from a height field and, for the cinder vault, glowing cracks.
 * Pure pixel maths with no DOM or three.js, so it runs in a worker (dungeonTex.worker.ts).
 */
import type { Theme } from '../game/dungeon';

export const TEX_SIZE = 512;
const N = TEX_SIZE;

function hash(x: number, y: number, s: number) {
  let h = (x * 374761393 + y * 668265263 + s * 982451653) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}
const wrap = (a: number, p: number) => ((a % p) + p) % p;
const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Value noise that repeats every `p` lattice cells. */
function vnoise(x: number, y: number, p: number, s: number) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const fx = x - xi, fy = y - yi;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const x0 = wrap(xi, p), x1 = wrap(xi + 1, p), y0 = wrap(yi, p), y1 = wrap(yi + 1, p);
  const a = hash(x0, y0, s), b = hash(x1, y0, s), c = hash(x0, y1, s), d = hash(x1, y1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
/** Tileable fractal noise over u, v in [0, 1). */
function fbm(u: number, v: number, base: number, oct: number, s: number) {
  let sum = 0, amp = 0.5, f = base, norm = 0;
  for (let i = 0; i < oct; i++) {
    sum += amp * vnoise(u * f, v * f, f, s + i * 31);
    norm += amp;
    amp *= 0.5;
    f *= 2;
  }
  return sum / norm;
}
/** Tileable Voronoi over g×g cells: nearest and second-nearest distances, and the nearest cell's id. */
function voronoi(u: number, v: number, g: number, s: number) {
  const x = u * g, y = v * g;
  const xi = Math.floor(x), yi = Math.floor(y);
  let f1 = 9, f2 = 9, id = 0;
  for (let j = -1; j <= 1; j++)
    for (let i = -1; i <= 1; i++) {
      const cx = xi + i, cy = yi + j;
      const wx = wrap(cx, g), wy = wrap(cy, g);
      const px = cx + 0.1 + 0.8 * hash(wx, wy, s), py = cy + 0.1 + 0.8 * hash(wx, wy, s + 7);
      const d = Math.hypot(px - x, py - y);
      if (d < f1) { f2 = f1; f1 = d; id = hash(wx, wy, s + 13); } else if (d < f2) f2 = d;
    }
  return { f1, f2, id };
}

type Rgb = [number, number, number];
const hex = (h: string): Rgb => {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
};
const mix = (a: Rgb, b: Rgb, t: number): Rgb => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const mul = (a: Rgb, k: number): Rgb => [a[0] * k, a[1] * k, a[2] * k];

/** One texel: its colour, its height (0..1) and how much it glows. */
type Texel = (u: number, v: number) => { c: Rgb; h: number; e?: number };

/** RGBA pixels, row 0 at v = 0. */
export interface TexData { map: Uint8Array; normal: Uint8Array; emissive?: Uint8Array }

function bake(f: Texel, bump: number, glow = false): TexData {
  const col = new Uint8Array(N * N * 4), hgt = new Float32Array(N * N);
  const em = glow ? new Uint8Array(N * N * 4) : undefined;
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) {
      const t = f(x / N, y / N);
      const i = y * N + x;
      col[i * 4] = Math.min(255, t.c[0] * 255);
      col[i * 4 + 1] = Math.min(255, t.c[1] * 255);
      col[i * 4 + 2] = Math.min(255, t.c[2] * 255);
      col[i * 4 + 3] = 255;
      hgt[i] = t.h;
      if (em) {
        const e = t.e ?? 0;
        em[i * 4] = 255 * e;
        em[i * 4 + 1] = 255 * e * e * 0.55;
        em[i * 4 + 2] = 255 * e * e * e * 0.15;
        em[i * 4 + 3] = 255;
      }
    }
  const nrm = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) {
      const l = hgt[y * N + wrap(x - 1, N)], r = hgt[y * N + wrap(x + 1, N)];
      const dn = hgt[wrap(y - 1, N) * N + x], up = hgt[wrap(y + 1, N) * N + x];
      let nx = (l - r) * bump, ny = (dn - up) * bump;
      const len = Math.hypot(nx, ny, 1);
      nx /= len; ny /= len;
      const i = (y * N + x) * 4;
      nrm[i] = (nx * 0.5 + 0.5) * 255;
      nrm[i + 1] = (ny * 0.5 + 0.5) * 255;
      nrm[i + 2] = (1 / len * 0.5 + 0.5) * 255;
      nrm[i + 3] = 255;
    }
  return { map: col, normal: nrm, emissive: em };
}

/** Stones in rows: bricks when every row has the same count and alternate rows are offset, flagstones otherwise. */
function masonry(o: { rows: number; cols: number[]; mortar: number; bevel: number; stone: Rgb[]; grout: Rgb; jitter: number; seed: number; bricks?: boolean; dirt?: Rgb }): Texel {
  return (u, v) => {
    const ju = u + (fbm(u, v, 6, 2, o.seed) - 0.5) * o.jitter, jv = v + (fbm(u, v, 6, 2, o.seed + 3) - 0.5) * o.jitter;
    const rv = wrap(jv, 1) * o.rows;
    const row = Math.floor(rv), fy = rv - row;
    const n = o.cols[row % o.cols.length];
    const shift = o.bricks ? (row % 2) * 0.5 / n : hash(row, 0, o.seed);
    const cu = wrap(ju + shift, 1) * n;
    const col = Math.floor(cu), fx = cu - col;
    const d = Math.min(Math.min(fx, 1 - fx) / n, Math.min(fy, 1 - fy) / o.rows);
    const id = hash(row, col, o.seed + 1);
    const grain = fbm(u, v, 16, 4, o.seed + 5);
    const big = fbm(u, v, 3, 3, o.seed + 9);
    const edge = smooth(o.mortar, o.mortar + o.bevel, d);
    // worn: some stones sag, all are pitted
    const h = edge * (0.75 + 0.15 * id + 0.25 * grain) + (1 - edge) * 0.1 * grain;
    let c = mul(o.stone[Math.floor(id * o.stone.length)], 0.78 + 0.32 * grain + 0.12 * (id - 0.5));
    if (o.dirt) c = mix(c, o.dirt, smooth(0.5, 0.75, big) * 0.6);
    c = mix(mul(o.grout, 0.8 + 0.4 * grain), c, edge);
    // fine cracks across a few stones
    const cr = voronoi(u, v, 7, o.seed + 11);
    if (id > 0.7 && cr.f2 - cr.f1 < 0.03) c = mul(c, 0.6);
    return { c, h };
  };
}

const crypt = {
  floor: masonry({ rows: 5, cols: [3, 4, 2, 3, 4], mortar: 0.006, bevel: 0.012, stone: [hex('#8b8173'), hex('#7d7466'), hex('#958a79'), hex('#6f685d')], grout: hex('#2d2822'), jitter: 0.012, seed: 1, dirt: hex('#4a4034') }),
  wall: masonry({ rows: 9, cols: [4], mortar: 0.005, bevel: 0.01, stone: [hex('#857c6e'), hex('#7a7164'), hex('#8f8676'), hex('#6e675c')], grout: hex('#2a2520'), jitter: 0.006, seed: 2, bricks: true, dirt: hex('#3e382f') }),
};

const cinder = {
  floor: ((u, v) => {
    const vo = voronoi(u, v, 6, 21);
    const grain = fbm(u, v, 18, 4, 22);
    const e = vo.f2 - vo.f1;
    const crack = 1 - smooth(0.0, 0.045, e);
    const heat = smooth(0.5, 0.8, fbm(u, v, 3, 3, 23));
    const c = mix(mul(mix(hex('#3a3236'), hex('#4d4246'), vo.id), 0.75 + 0.4 * grain), hex('#1a1012'), crack * 0.9);
    return { c, h: smooth(0.0, 0.08, e) * (0.7 + 0.3 * grain), e: crack * crack * heat };
  }) as Texel,
  wall: masonry({ rows: 11, cols: [5], mortar: 0.005, bevel: 0.008, stone: [hex('#4a3c3e'), hex('#3e3335'), hex('#55474a'), hex('#5c3f36')], grout: hex('#160f10'), jitter: 0.004, seed: 24, bricks: true, dirt: hex('#1d1517') }),
};

const ice = {
  floor: ((u, v) => {
    const wu = u + (fbm(u, v, 4, 2, 34) - 0.5) * 0.08, wv = v + (fbm(u, v, 4, 2, 35) - 0.5) * 0.08;
    const vo = voronoi(wrap(wu, 1), wrap(wv, 1), 3, 31);
    const fine = voronoi(u, v, 11, 32);
    const frost = fbm(u, v, 6, 5, 33);
    const deep = fbm(u, v, 2, 3, 36);
    const e = vo.f2 - vo.f1;
    let c = mix(hex('#5d8bb0'), hex('#9cc4dc'), deep * 0.7 + vo.id * 0.3);
    c = mix(c, hex('#e3f1f9'), smooth(0.5, 0.85, frost) * 0.75);
    c = mix(c, hex('#33607f'), (1 - smooth(0, 0.025, e)) * 0.55);
    c = mix(c, hex('#d4eaf7'), (1 - smooth(0, 0.012, fine.f2 - fine.f1)) * 0.18 * smooth(0.3, 0.7, deep));
    return { c, h: smooth(0, 0.04, e) * 0.5 + frost * 0.5 };
  }) as Texel,
  wall: ((u, v) => {
    const warp = fbm(u, v, 4, 3, 41);
    const strata = fbm(0.37, wrap(v + warp * 0.25, 1), 9, 4, 42);
    const vo = voronoi(u * 1, v, 4, 43);
    const grain = fbm(u, v, 20, 3, 44);
    let c = mix(hex('#5b88aa'), hex('#b8d8ea'), strata);
    c = mix(c, hex('#e9f5fb'), smooth(0.6, 0.85, grain) * 0.5);
    c = mix(c, hex('#2e5878'), (1 - smooth(0, 0.04, vo.f2 - vo.f1)) * 0.6);
    return { c, h: strata * 0.6 + grain * 0.4 };
  }) as Texel,
};

const grove = {
  floor: ((u, v) => {
    const soil = fbm(u, v, 6, 5, 51);
    const moss = fbm(u, v, 4, 4, 52);
    const peb = voronoi(u, v, 22, 53);
    const roots = Math.abs(fbm(u, v, 3, 4, 54) - 0.5);
    let c = mix(hex('#3b2e1f'), hex('#5c4a30'), soil);
    let h = soil * 0.5;
    const m = smooth(0.52, 0.66, moss);
    c = mix(c, mix(hex('#34502a'), hex('#4f6c2c'), soil), m * 0.85);
    if (peb.id < 0.1 && peb.f1 < 0.22) { const k = 1 - peb.f1 / 0.22; c = mix(c, mul(hex('#5e5648'), 0.6 + 0.5 * soil), smooth(0, 0.4, k) * 0.8); h += k * 0.4; }
    const r = 1 - smooth(0.004, 0.018, roots);
    c = mix(c, hex('#2a1c10'), r * 0.85);
    h += r * 0.4;
    return { c, h };
  }) as Texel,
  wall: ((u, v) => {
    const warp = fbm(u, v, 3, 3, 61);
    const layers = fbm(0.21, wrap(v + warp * 0.2, 1), 10, 4, 62);
    const grain = fbm(u, v, 16, 4, 63);
    const roots = Math.abs(fbm(u * 1, v, 4, 4, 64) - 0.5);
    const moss = smooth(0.55, 0.7, fbm(u, v, 5, 3, 65));
    let c = mix(hex('#3a2a1a'), hex('#6a5034'), layers * 0.7 + grain * 0.3);
    c = mix(c, hex('#4f6e2a'), moss * 0.8);
    const r = 1 - smooth(0.006, 0.025, roots);
    c = mix(c, hex('#2b1d10'), r * 0.9);
    return { c, h: layers * 0.5 + grain * 0.3 + r * 0.5 };
  }) as Texel,
};

/** The rock every dungeon is cut into, seen from above; tinted per theme. */
const rock: Texel = (u, v) => {
  const g = fbm(u, v, 5, 5, 71);
  const vo = voronoi(u, v, 6, 72);
  const crack = 1 - smooth(0, 0.05, vo.f2 - vo.f1);
  const k = 0.55 + 0.55 * g - crack * 0.35;
  return { c: [k, k, k], h: g * 0.8 + (1 - crack) * 0.2 };
};

const GEN: Record<Theme, { floor: Texel; wall: Texel; floorBump: number; wallBump: number; glow?: boolean }> = {
  crypt: { ...crypt, floorBump: 6, wallBump: 6 },
  cinder: { ...cinder, floorBump: 6, wallBump: 6, glow: true },
  ice: { ...ice, floorBump: 2.5, wallBump: 3 },
  grove: { ...grove, floorBump: 4, wallBump: 5 },
};

export type TexPart = 'floor' | 'wall' | 'rock';
export function bakeTex(theme: Theme, part: TexPart): TexData {
  if (part === 'rock') return bake(rock, 5);
  const g = GEN[theme];
  return part === 'floor' ? bake(g.floor, g.floorBump, g.glow) : bake(g.wall, g.wallBump);
}
