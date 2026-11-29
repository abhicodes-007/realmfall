/**
 * Dungeons: one per realm, built for a group of four. Each lies far outside the world disc
 * (there is no terrain there) as a set of axis-aligned rooms and corridors. A point is
 * walkable when it lies inside one of them; movement slides along their edges, routing
 * goes doorway to doorway, and walls block sight.
 */
import type { RealmId } from './geo';

export interface Rect { x0: number; z0: number; x1: number; z1: number }

export type Theme = 'crypt' | 'grove' | 'ice' | 'cinder';

/** What waits in a room: a pack, a named mini-boss with escorts, or the boss. */
export interface DungeonSpawn {
  kind: 'pack' | 'mini' | 'boss';
  x: number;
  z: number;
  /** monster ids, one per monster (for mini and boss: the escorts) */
  mobs: string[];
  /** mini-boss or boss, from BOSSES */
  boss?: string;
  level: number;
}

export interface DungeonDef {
  id: string;
  realm: RealmId | -1;
  name: string;
  theme: Theme;
  levels: [number, number];
  blurb: string;
  /** world position of the entrance hall's centre */
  ox: number;
  oz: number;
  rects: Rect[];
  spawns: DungeonSpawn[];
}

/** Dungeons start here on the x axis, far past the world's edge. */
export const DUNGEON_X = 2600;
/** The floor every dungeon stands on. */
export const DUNGEON_FLOOR = 2;
export const WALL_H = 4.5;

/**
 * A home dungeon's layout, in metres from the entrance hall's centre: its rooms and corridors as
 * [x0, z0, x1, z1], and where its six packs (levels 13 to 16, in order), two lieutenants and boss
 * wait. Every plan starts with the same entrance hall, whose west wall holds the way out.
 * Neighbouring rectangles overlap by at least 3 m, so anyone up to 1.5 m wide can pass between them.
 */
interface Plan {
  rects: [number, number, number, number][];
  packs: [number, number][];
  minis: [[number, number], [number, number]];
  boss: [number, number];
}

const HALL: [number, number, number, number] = [-10, -10, 10, 10];

/** Barrowdeep: a processional with burial crypts off it, an ambulatory looping round the ossuary, and the king beyond. */
const BARROW: Plan = {
  rects: [
    HALL,
    [7, -3, 33, 3], // passage east
    [30, -8, 90, 8], // the processional
    [47, 5, 53, 23], [38, 20, 62, 40], // north crypt (empty but for the dead)
    [47, -23, 53, -5], [38, -40, 62, -20], // south crypt
    [86, -30, 104, 30], // transept
    [101, 23, 141, 30], [101, -30, 141, -23], // north and south ambulatories, round the ossuary
    [118, 11, 124, 26], [110, -14, 132, 14], // the ossuary, entered from the north ambulatory
    [138, -32, 170, 32], // chapel: Sexton Mord
    [151, 29, 157, 60], [128, 57, 182, 95], // the great hall
    [134, 92, 140, 122], [124, 119, 156, 145], // antechamber: Lady Ashgrave
    [153, 129, 185, 135], [182, 112, 226, 160], // the king's barrow
  ],
  packs: [[45, 0], [75, 0], [50, -30], [121, 0], [142, 70], [168, 84]],
  minis: [[154, 0], [140, 132]],
  boss: [206, 136],
};

/** Rotheart Hollow: a crooked root passage, a grotto off the first glade, and a fork that rejoins at the hollow. */
const HOLLOW: Plan = {
  rects: [
    HALL,
    [7, -4, 28, 3], [24, -7, 39, 1], [35, -4, 50, 4], // a crooked passage east
    [47, -14, 72, 10], [55, -20, 80, 2], // the first glade
    [52, -36, 58, -11], [38, -62, 66, -33], [30, -56, 44, -40], // down to the grotto, a dead end
    [77, -6, 89, 0], [86, -10, 104, 8], // the fork
    [92, 5, 98, 36], [92, 30, 124, 36], // the high way round
    [92, -30, 98, -7], [92, -30, 124, -24], // the low way round
    [120, -34, 152, 40], // the hollow: Mother Thistle
    [140, 37, 146, 63], [128, 60, 172, 98], [165, 70, 185, 92], // the root cathedral
    [182, 78, 205, 84], [202, 62, 230, 96], // Gloamwing's roost
    [210, 93, 216, 125], [183, 119, 216, 125], // a root tunnel doubling back
    [150, 112, 186, 160], [144, 125, 153, 150], // the heart of the hollow
  ],
  packs: [[58, -3], [70, -11], [52, -48], [37, -48], [140, 72], [160, 88]],
  minis: [[136, 3], [216, 79]],
  boss: [170, 137],
};

/** Hrimgard Deep: wide caverns joined by narrow crevasses, a side cave, and a loop past a frozen chamber. */
const DEEP: Plan = {
  rects: [
    HALL,
    [7, -2, 30, 3], [25, -17, 30, 3], [25, -17, 48, -12], // a crevasse, kinking south
    [45, -30, 85, 8], [55, -40, 78, -25], // the first cavern
    [50, 5, 55, 30], [36, 27, 64, 52], // a side cave, a dead end
    [82, -14, 108, -9], [103, -14, 108, 20], // the short crevasse north-east
    [75, -36, 113, -31], [110, -50, 132, -30], [115, -33, 120, 20], // the long way, past a frozen chamber
    [96, 17, 136, 52], // Skadi’s Hound
    [112, 49, 117, 75], [90, 72, 150, 110], // the great cavern
    [147, 88, 175, 93], [172, 75, 200, 105], // the Pale Seer
    [185, 102, 190, 130], [150, 125, 190, 130], // a crevasse turning back west
    [110, 115, 155, 165], // the giant’s cave
  ],
  packs: [[58, -10], [74, -22], [50, 40], [121, -40], [105, 90], [135, 96]],
  minis: [[116, 35], [186, 90]],
  boss: [132, 142],
};

interface Theme0 {
  pack: string[][];
  mini: [string, string, string[]][];
  boss: [string, string[]];
}

function build(id: string, realm: RealmId, name: string, theme: Theme, blurb: string, plan: Plan, t: Theme0): DungeonDef & { realm: RealmId } {
  const ox = DUNGEON_X + realm * 600, oz = 0;
  const rects = plan.rects.map(([x0, z0, x1, z1]) => ({ x0: x0 + ox, z0: z0 + oz, x1: x1 + ox, z1: z1 + oz }));
  const at = ([x, z]: [number, number]) => ({ x: x + ox, z: z + oz });
  const levels = [13, 14, 14, 15, 15, 16];
  const spawns: DungeonSpawn[] = [
    ...plan.packs.map((p, i): DungeonSpawn => ({ kind: 'pack', ...at(p), mobs: t.pack[i], level: levels[i] })),
    { kind: 'mini', ...at(plan.minis[0]), boss: t.mini[0][0], mobs: t.mini[0][2], level: 16 },
    { kind: 'mini', ...at(plan.minis[1]), boss: t.mini[1][0], mobs: t.mini[1][2], level: 17 },
    { kind: 'boss', ...at(plan.boss), boss: t.boss[0], mobs: t.boss[1], level: 18 },
  ];
  return { id, realm, name, theme, levels: [13, 18], blurb, ox, oz, rects, spawns };
}

export const HOME_DUNGEONS = [
  build('barrowdeep', 0, 'Barrowdeep', 'crypt', 'An old king’s barrow under the downs, where the dead will not stay buried.', BARROW, {
    pack: [['skeleton', 'skeleton', 'ghoul'], ['ghoul', 'ghoul', 'grave_caller'], ['skeleton', 'skeleton', 'skeleton'], ['ghoul', 'grave_caller', 'skeleton'], ['skeleton', 'ghoul', 'ghoul', 'grave_caller'], ['wight', 'skeleton', 'grave_caller']],
    mini: [['sexton_mord', 'Sexton Mord', ['skeleton', 'skeleton']], ['lady_ashgrave', 'Lady Ashgrave', ['ghoul']]],
    boss: ['barrow_king', []],
  }),
  build('rotheart', 1, 'Rotheart Hollow', 'grove', 'A grove gone sour beneath the old wood, where the roots remember every grudge.', HOLLOW, {
    pack: [['wisp', 'wisp', 'spriggan'], ['spriggan', 'sprite', 'sprite'], ['wisp', 'wisp', 'wisp'], ['spriggan', 'spriggan', 'wisp'], ['sprite', 'spriggan', 'wisp', 'wisp'], ['treant', 'wisp', 'sprite']],
    mini: [['mother_thistle', 'Mother Thistle', ['spriggan', 'wisp']], ['gloamwing', 'Gloamwing', ['wisp', 'wisp']]],
    boss: ['the_rotheart', []],
  }),
  build('hrimgard', 2, 'Hrimgard Deep', 'ice', 'Ice caves under the glacier, where a giant sleeps and the cold has teeth.', DEEP, {
    pack: [['ice_crawler', 'ice_crawler', 'ice_wraith'], ['ice_wolf', 'ice_wolf', 'ice_wraith'], ['ice_crawler', 'ice_crawler', 'ice_crawler'], ['troll', 'ice_wraith'], ['ice_wolf', 'ice_wolf', 'ice_crawler', 'ice_wraith'], ['troll', 'ice_crawler', 'ice_wraith']],
    mini: [['skadis_hound', 'Skadi’s Hound', ['ice_wolf', 'ice_wolf']], ['pale_seer', 'The Pale Seer', ['ice_wraith']]],
    boss: ['hrimthurs', []],
  }),
];

// Three frontier stairs descend to one vault. The north reliquary is an optional detour.
const vaultX = DUNGEON_X + 1800;
export const UNDERDEEP: DungeonDef = {
  id: 'cinder_vault', realm: -1, name: 'The Cinder Vault', theme: 'cinder', levels: [16, 20],
  blurb: 'Beneath Highcrown, three stairs meet at a drowned forge. Its master still pays his tithe in enchanted steel.',
  ox: vaultX, oz: 0,
  rects: [
    [-11, -10, 12, 10], [9, -4, 42, 4], [39, -14, 66, 14],
    [49, -44, 56, -11], [37, -66, 69, -41],
    [63, -4, 100, 4], [97, -18, 128, 18],
    [109, 15, 117, 52], [94, 49, 134, 81],
  ].map(([x0, z0, x1, z1]) => ({ x0: vaultX + x0, z0, x1: vaultX + x1, z1 })),
  spawns: [
    { kind: 'pack', x: vaultX + 52, z: 0, level: 16, mobs: ['skeleton', 'ghoul', 'grave_caller'] },
    { kind: 'mini', x: vaultX + 53, z: -54, level: 18, boss: 'cinder_keeper', mobs: ['wight'] },
    { kind: 'pack', x: vaultX + 109, z: -9, level: 18, mobs: ['wisp', 'skeleton'] },
    { kind: 'mini', x: vaultX + 119, z: 11, level: 19, boss: 'ash_sentinel', mobs: [] },
    { kind: 'boss', x: vaultX + 115, z: 68, level: 20, boss: 'forge_regent', mobs: [] },
  ],
};

export const DUNGEONS: DungeonDef[] = [...HOME_DUNGEONS, UNDERDEEP];
export const dungeonById = (id: string) => DUNGEONS.find((d) => d.id === id);

/** The dungeon containing a point, if any. */
export function dungeonAt(x: number, z: number): DungeonDef | undefined {
  if (x < DUNGEON_X - 200) return undefined;
  return DUNGEONS.find((d) => x > d.ox - 60 && x < d.ox + 260 && z > d.oz - 120 && z < d.oz + 190);
}

const inside = (r: Rect, x: number, z: number, m = 0) => x >= r.x0 + m && x <= r.x1 - m && z >= r.z0 + m && z <= r.z1 - m;

/** Can something of this radius stand here? */
export function walkable(d: DungeonDef, x: number, z: number, radius = 0): boolean {
  return d.rects.some((r) => inside(r, x, z, radius));
}

/** Nothing but open floor between two points. */
export function los(d: DungeonDef, ax: number, az: number, bx: number, bz: number): boolean {
  const len = Math.hypot(bx - ax, bz - az);
  const n = Math.max(1, Math.ceil(len / 0.7));
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    if (!walkable(d, ax + (bx - ax) * t, az + (bz - az) * t)) return false;
  }
  return true;
}

function overlap(a: Rect, b: Rect): Rect | null {
  const r = { x0: Math.max(a.x0, b.x0), z0: Math.max(a.z0, b.z0), x1: Math.min(a.x1, b.x1), z1: Math.min(a.z1, b.z1) };
  return r.x0 < r.x1 && r.z0 < r.z1 ? r : null;
}

const links = new Map<string, { to: number; x: number; z: number }[][]>();
function graph(d: DungeonDef) {
  let g = links.get(d.id);
  if (!g) {
    g = d.rects.map(() => []);
    for (let i = 0; i < d.rects.length; i++)
      for (let j = 0; j < d.rects.length; j++) {
        if (i === j) continue;
        const o = overlap(d.rects[i], d.rects[j]);
        if (o) g[i].push({ to: j, x: (o.x0 + o.x1) / 2, z: (o.z0 + o.z1) / 2 });
      }
    links.set(d.id, g);
  }
  return g;
}

const IN = 1.5;

/** The next point to walk to on the way from (x, z) to (tx, tz): a doorway, or the target itself. */
export function route(d: DungeonDef, x: number, z: number, tx: number, tz: number): { x: number; z: number } {
  const g = graph(d);
  // a room counts as entered only once we are well inside it, so nobody cuts a corner on the way
  // to the next doorway (a doorway's centre is always this far inside both its rooms)
  const deep = d.rects.map((r, i) => (inside(r, x, z, IN) ? i : -1)).filter((i) => i >= 0);
  const from = deep.length ? deep : d.rects.map((r, i) => (inside(r, x, z) ? i : -1)).filter((i) => i >= 0);
  const goal = new Set(d.rects.map((r, i) => (inside(r, tx, tz) ? i : -1)).filter((i) => i >= 0));
  if (!from.length || !goal.size || from.some((i) => goal.has(i))) return { x: tx, z: tz };
  // breadth-first over the rooms, remembering each room's doorway in
  const prev = new Map<number, { from: number; x: number; z: number }>();
  const queue = [...from];
  const seen = new Set(from);
  let end = -1;
  while (queue.length) {
    const i = queue.shift()!;
    if (goal.has(i)) { end = i; break; }
    for (const l of g[i]) {
      if (seen.has(l.to)) continue;
      seen.add(l.to);
      prev.set(l.to, { from: i, x: l.x, z: l.z });
      queue.push(l.to);
    }
  }
  if (end < 0) return { x: tx, z: tz };
  // walk back to the first doorway we are not already standing in
  const steps: { room: number; x: number; z: number }[] = [];
  for (let i = end; prev.has(i); i = prev.get(i)!.from) steps.unshift({ room: i, ...prev.get(i)! });
  for (const s of steps) if (!inside(d.rects[s.room], x, z, IN)) return { x: s.x, z: s.z };
  return { x: tx, z: tz };
}

/** Where a group arrives and the portal out stands. */
export const startOf = (d: DungeonDef) => ({ x: d.ox - 4, z: d.oz, facing: 0 });
