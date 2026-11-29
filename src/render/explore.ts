/**
 * Which rooms of a dungeon the hero has seen on this visit: a room counts once the hero stands in
 * it or has a clear line of sight into it. The minimap draws only those, and the roof over the
 * others stays on. Presentation only: the simulation never asks.
 */
import { los, type DungeonDef, type Rect } from '../game/dungeon';

/** How far into the dark the hero can make out a room. */
const SIGHT = 48;
/** Seconds for the roof over a newly seen room to dissolve. */
const REVEAL = 0.5;

/** Points spread over a room, to look for. */
function samples(r: Rect) {
  const out: [number, number][] = [[(r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2]];
  const nx = Math.max(1, Math.round((r.x1 - r.x0) / 3)), nz = Math.max(1, Math.round((r.z1 - r.z0) / 3));
  for (let i = 0; i <= nx; i++)
    for (let k = 0; k <= nz; k++) out.push([r.x0 + 0.6 + ((r.x1 - r.x0 - 1.2) * i) / nx, r.z0 + 0.6 + ((r.z1 - r.z0 - 1.2) * k) / nz]);
  return out;
}

export class Exploration {
  readonly d: DungeonDef;
  readonly seen: boolean[];
  /** 0 = roofed over, 1 = open; eases up once a room is seen */
  readonly open: Float32Array;
  private pts: [number, number][][];
  private next = 0;

  constructor(d: DungeonDef, x: number, z: number) {
    this.d = d;
    this.seen = d.rects.map(() => false);
    this.open = new Float32Array(d.rects.length);
    this.pts = d.rects.map(samples);
    // whatever is in sight on arrival is simply there, without a reveal
    this.look(x, z, d.rects.length);
    this.seen.forEach((s, i) => { if (s) this.open[i] = 1; });
  }

  /** Each frame: look into a few unseen rooms, and ease the roofs of seen ones away. */
  update(x: number, z: number, dt: number) {
    this.look(x, z, 4);
    for (let i = 0; i < this.open.length; i++) if (this.seen[i] && this.open[i] < 1) this.open[i] = Math.min(1, this.open[i] + dt / REVEAL);
  }

  /** Is this point in a room the hero has seen? */
  seenAt(x: number, z: number) {
    return this.d.rects.some((r, i) => this.seen[i] && x >= r.x0 && x <= r.x1 && z >= r.z0 && z <= r.z1);
  }

  /** Check up to `n` unseen rooms, taking turns so every room is checked within a few frames. */
  private look(x: number, z: number, n: number) {
    const rects = this.d.rects;
    for (let tries = 0; tries < rects.length && n > 0; tries++) {
      const i = this.next;
      this.next = (this.next + 1) % rects.length;
      if (this.seen[i]) continue;
      n--;
      const r = rects[i];
      if (x >= r.x0 && x <= r.x1 && z >= r.z0 && z <= r.z1) { this.seen[i] = true; continue; }
      for (const [px, pz] of this.pts[i])
        if (Math.hypot(px - x, pz - z) < SIGHT && los(this.d, x, z, px, pz)) { this.seen[i] = true; break; }
    }
  }
}
