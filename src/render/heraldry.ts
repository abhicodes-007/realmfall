/**
 * Realm devices. One near-black charge on the realm's own colour, the same shape
 * on the creator's shield, the war map and a keep's banners.
 *
 * The three realm colours sit close together in lightness, and a dusk light
 * darkens them together, so hue alone will not say whose keep it is. The charge
 * is a flat silhouette, dark against every field, and the four shapes do not
 * resemble one another: a tower, an oak, a split peak, a hollow diamond.
 */
import * as THREE from 'three';
import { REALM_DEFS } from '../game/geo';

const NEUTRAL = '#8a96a8';
/** Sable. Dark enough to read on red, green, blue and Mistborn grey alike. */
export const CHARGE = '#100e0c';

export function ownerColor(owner: number) {
  return owner === -1 ? NEUTRAL : REALM_DEFS[owner].color;
}

export type Crest = 'tower' | 'oak' | 'peaks' | 'diamond';

export function crestOf(owner: number): Crest {
  if (owner === 0) return 'tower';
  if (owner === 1) return 'oak';
  if (owner === 2) return 'peaks';
  return 'diamond';
}

/** War-map keep marker, in the map canvas's pixels. Large enough to read the charge. */
export const MAP_SHIELD = { w: 36, h: 42 };

interface Fill { t: 'fill'; pts: number[]; hole?: number[] }
interface Disc { t: 'disc'; x: number; y: number; r: number }
type Op = Fill | Disc;

/** A rectangle around a segment, in the 64×64 charge space (y grows downward). */
function limb(x0: number, y0: number, x1: number, y1: number, width: number): number[] {
  const dx = x1 - x0, dy = y1 - y0;
  const len = Math.hypot(dx, dy) || 1;
  const px = (-dy / len) * (width / 2);
  const py = (dx / len) * (width / 2);
  return [x0 + px, y0 + py, x1 + px, y1 + py, x1 - px, y1 - py, x0 - px, y0 - py];
}

/**
 * Charges occupy a 64×64 square. Gaps in the tower and the oak are about as
 * wide as the strokes, so they survive being drawn at the size of a map marker.
 */
const CREST_OPS: Record<Crest, Op[]> = {
  // Three battlements on a square tower.
  tower: [{
    t: 'fill',
    pts: [
      4, 62, 4, 2, 16, 2, 16, 24, 26, 24, 26, 2, 38, 2, 38, 24, 48, 24, 48, 2, 60, 2, 60, 62,
    ],
  }],
  // A trunk, three limbs and five lobes, with sky between the limbs.
  oak: [
    { t: 'fill', pts: [27, 63, 37, 63, 37, 46, 27, 46] },
    { t: 'fill', pts: limb(32, 52, 32, 16, 6.5) },
    { t: 'fill', pts: limb(32, 50, 10, 38, 6.5) },
    { t: 'fill', pts: limb(32, 50, 54, 38, 6.5) },
    { t: 'fill', pts: limb(16, 36, 14, 22, 5) },
    { t: 'fill', pts: limb(48, 36, 50, 22, 5) },
    { t: 'disc', x: 32, y: 11, r: 10 },
    { t: 'disc', x: 8, y: 40, r: 8.5 },
    { t: 'disc', x: 56, y: 40, r: 8.5 },
    { t: 'disc', x: 15, y: 20, r: 6.5 },
    { t: 'disc', x: 49, y: 20, r: 6.5 },
  ],
  // Two summits and a cleft between them.
  peaks: [{ t: 'fill', pts: [3, 62, 18, 4, 32, 42, 46, 4, 61, 62] }],
  // A hollow lozenge: the field shows through the middle.
  diamond: [{
    t: 'fill',
    pts: [32, 2, 62, 32, 32, 62, 2, 32],
    hole: [32, 18, 48, 32, 32, 46, 16, 32],
  }],
};

function inside(pts: number[], x: number, y: number) {
  let c = false;
  for (let i = 0, j = pts.length - 2; i < pts.length; j = i, i += 2) {
    const xi = pts[i], yi = pts[i + 1], xj = pts[j], yj = pts[j + 1];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}

function covers(ops: Op[], x: number, y: number) {
  for (const op of ops) {
    if (op.t === 'disc') {
      if ((x - op.x) ** 2 + (y - op.y) ** 2 <= op.r * op.r) return true;
    } else if (inside(op.pts, x, y) && !(op.hole && inside(op.hole, x, y))) return true;
  }
  return false;
}

/** 1 where the charge paints, in an n×n grid, y down. Shared by the shape tests. */
export function chargeMask(owner: number, n = 48): Uint8Array {
  const ops = CREST_OPS[crestOf(owner)];
  const mask = new Uint8Array(n * n);
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      if (covers(ops, ((x + 0.5) / n) * 64, ((y + 0.5) / n) * 64)) mask[y * n + x] = 1;
    }
  }
  return mask;
}

function trace(g: CanvasRenderingContext2D, pts: number[]) {
  g.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) g.lineTo(pts[i], pts[i + 1]);
  g.closePath();
}

/** Paints the charge into a square at (x, y) of the given size. */
export function paintCharge(g: CanvasRenderingContext2D, owner: number, x: number, y: number, size: number) {
  g.save();
  g.translate(x, y);
  g.scale(size / 64, size / 64);
  g.fillStyle = CHARGE;
  for (const op of CREST_OPS[crestOf(owner)]) {
    g.beginPath();
    if (op.t === 'disc') {
      g.arc(op.x, op.y, op.r, 0, Math.PI * 2);
      g.fill();
    } else {
      trace(g, op.pts);
      if (op.hole) trace(g, op.hole);
      g.fill(op.hole ? 'evenodd' : 'nonzero');
    }
  }
  g.restore();
}

function shieldPath(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) {
  g.moveTo(x, y);
  g.lineTo(x + w, y);
  g.lineTo(x + w, y + h * 0.62);
  g.lineTo(x + w / 2, y + h);
  g.lineTo(x, y + h * 0.62);
  g.closePath();
}

/** Where the charge sits inside a shield so the point of the shield does not clip it. */
function chargeBox(x: number, y: number, w: number, h: number) {
  const size = Math.min(w * 0.8, h * 0.54);
  return { size, x: x + (w - size) / 2, y: y + h * 0.3 - size / 2 };
}

/**
 * Shield badge: the realm's colour, then the charge. (x, y) is the top-left.
 * The stroke is the shield's rim. Callers that mark an attack pass a red rim
 * and draw the swords outside the shield, clear of the charge.
 */
export function drawShield(
  g: CanvasRenderingContext2D, owner: number, x: number, y: number, w: number, h: number,
  stroke = '#1a120c', lineWidth = Math.max(1.25, w / 16),
) {
  g.save();
  g.beginPath();
  shieldPath(g, x, y, w, h);
  g.clip();
  g.fillStyle = ownerColor(owner);
  g.fillRect(x - 1, y - 1, w + 2, h + 2);
  const box = chargeBox(x, y, w, h);
  paintCharge(g, owner, box.x, box.y, box.size);
  g.restore();
  g.beginPath();
  shieldPath(g, x, y, w, h);
  g.lineJoin = 'miter';
  g.miterLimit = 2;
  g.strokeStyle = stroke;
  g.lineWidth = lineWidth;
  g.stroke();
}

const crestUrls = new Map<number, string>();

function svgPath(pts: number[], ox: number, oy: number, s: number) {
  let d = '';
  for (let i = 0; i < pts.length; i += 2) {
    d += `${i ? 'L' : 'M'}${(ox + pts[i] * s).toFixed(2)} ${(oy + pts[i + 1] * s).toFixed(2)}`;
  }
  return d + 'Z';
}

/** CSS `url(...)` for a shield badge. One cached image per owner. */
export function crestUrl(owner: number) {
  const key = owner === 0 || owner === 1 || owner === 2 ? owner : -1;
  let url = crestUrls.get(key);
  if (url) return url;
  const w = 34, h = 40;
  const shield = `M0 0H${w}V${(h * 0.62).toFixed(2)}L${w / 2} ${h}L0 ${(h * 0.62).toFixed(2)}Z`;
  const box = chargeBox(0, 0, w, h);
  const s = box.size / 64;
  const shapes = CREST_OPS[crestOf(key)].map((op) => {
    if (op.t === 'disc') {
      return `<circle cx="${(box.x + op.x * s).toFixed(2)}" cy="${(box.y + op.y * s).toFixed(2)}" r="${(op.r * s).toFixed(2)}"/>`;
    }
    const d = svgPath(op.pts, box.x, box.y, s) + (op.hole ? svgPath(op.hole, box.x, box.y, s) : '');
    return `<path${op.hole ? ' fill-rule="evenodd"' : ''} d="${d}"/>`;
  }).join('');
  // The charge is sized to the straight part of the shield, so it needs no clip.
  // A clip url(#…) would break once this SVG is used as a CSS image.
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}">` +
    `<path d="${shield}" fill="${ownerColor(key)}"/>` +
    `<g fill="${CHARGE}">${shapes}</g>` +
    `<path d="${shield}" fill="none" stroke="#1a120c" stroke-width="1.4" stroke-linejoin="miter"/>` +
    `</svg>`;
  url = `url('data:image/svg+xml,${encodeURIComponent(svg)}')`;
  crestUrls.set(key, url);
  return url;
}

type Cloth = 'banner' | 'flag';

const clothMats = new Map<string, THREE.MeshLambertMaterial>();

function clothCanvas(owner: number, w: number, h: number) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d')!;
  g.fillStyle = ownerColor(owner);
  g.fillRect(0, 0, w, h);
  // A little shade in the cloth, under the charge, so a banner is not a flat card.
  const shade = g.createLinearGradient(0, 0, w * 0.2, h);
  shade.addColorStop(0, 'rgba(255,255,255,0.14)');
  shade.addColorStop(0.55, 'rgba(255,255,255,0)');
  shade.addColorStop(1, 'rgba(0,0,0,0.12)');
  g.fillStyle = shade;
  g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgba(0,0,0,0.45)';
  g.lineWidth = Math.max(6, Math.round(Math.min(w, h) * 0.04));
  g.strokeRect(g.lineWidth / 2, g.lineWidth / 2, w - g.lineWidth, h - g.lineWidth);
  const size = Math.min(w, h) * 0.84;
  paintCharge(g, owner, (w - size) / 2, (h - size) / 2, size);
  return c;
}

/**
 * One material per owner and cloth shape, shared by every keep that flies it.
 * Swapping a keep's owner points its banners at the other material.
 */
export function clothMaterial(owner: number, kind: Cloth) {
  const key = `${owner === 0 || owner === 1 || owner === 2 ? owner : -1}:${kind}`;
  let mat = clothMats.get(key);
  if (mat) return mat;
  const [w, h] = kind === 'banner' ? [256, 582] : [436, 256];
  const map = new THREE.CanvasTexture(clothCanvas(owner, w, h));
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  // A little of the cloth lights itself, so a banner in the gate's shadow
  // keeps a dark device on a still-coloured field instead of two blacks.
  mat = new THREE.MeshLambertMaterial({
    map, emissive: new THREE.Color('#ffffff'), emissiveMap: map, emissiveIntensity: 0.28, side: THREE.DoubleSide,
  });
  clothMats.set(key, mat);
  return mat;
}
