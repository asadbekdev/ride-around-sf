/** What real buildings look like: those somebody has seen on an open picture, and for the others what the assessor's roll says they are. Made by pipeline/x_seen.py (seen.json); matched by a point inside the footprint.
 *  Whoever draws or measures buildings takes them from city() instead of buildings(): there the kind is already the right one, so each is drawn by exactly one feature. */
import data from './seen.json'; import { buildings, rnd, type Building } from '../../core/shapes'; import type { TileData } from '../../core/tile';
/** All parts are optional, what is left out is made up as for any other building. Colours '#rrggbb'. */
export interface Look {
  /** Who draws it: a = flats and masonry (apart in build.ts), h = houses; else the renderer of kind k. */ m?: 'a' | 'h'; k?: number; /** Wall and base: material and colour. */ mt?: string; w?: string; bm?: string; b?: string; /** Trim, walls beside square bays, window frames, awning. */ t?: string; rc?: string; f?: string; a?: string;
  /** Windows: type, how many on each floor of the front. */ wt?: string; x?: number; /** Bays: form and number. */ by?: string; n?: number; /** Corner, cornice, roof, ground floor. */ cn?: string; c?: string; r?: string; g?: string; /** Fire escape. */ e?: 0 | 1; /** Floors, year. */ l?: number; y?: number;
  /** A mural on the ground floor. */ mu?: 1; /** Chinatown's tiled skirt roof: 1 alone, 2 with a balcony on the top floor, 3 on every floor. */ p?: 1 | 2 | 3; /** What differs from side to side: compass bearing d of the side. A side with a wall colour of its own (w) brings all its colours along. */ s?: Side[];
}
/** Materials and colours of one side; same letters as in Look. */
export interface Tones { mt?: string; w?: string; bm?: string; b?: string; t?: string; a?: string; /** A mural on the ground floor. */ mu?: 1 }
export interface Side extends Tones { d: number; by?: string; n?: number; x?: number }
export type Real = Building & { look?: Look | null; /** Really seen, not a rule. */ seen?: boolean };
const D = data as unknown as { looks: Look[]; seen: number[]; facts: Record<string, number[]> }, T = 256, EDGE = 60, rows = new Map<string, number[][]>();
for (let k = 0; k < D.seen.length; k += 3) { const [x, z, n] = D.seen.slice(k, k + 3), i0 = Math.floor((x - EDGE) / T), i1 = Math.floor((x + EDGE) / T), j0 = Math.floor((z - EDGE) / T), j1 = Math.floor((z + EDGE) / T); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const q = `${i}_${j}`, l = rows.get(q); l ? l.push([x, z, n]) : rows.set(q, [[x, z, n]]); } }
const within = (p: ArrayLike<number>, x: number, z: number) => { let c = false; for (let a = 0, b = p.length - 2; a < p.length; b = a, a += 2) if ((p[a + 1] > z) !== (p[b + 1] > z) && x < (p[b] - p[a]) * (z - p[a + 1]) / (p[b + 1] - p[a + 1]) + p[a]) c = !c; return c; };
/** Points of a tile, from its corner: x, z, look or -code. */
const cache = new Map<string, Float32Array>();
function marks(t: TileData): Float32Array {
  const k = `${t.i}_${t.j}`; let m = cache.get(k); if (m) return m; const l: number[] = []; for (const [x, z, n] of rows.get(k) ?? []) l.push(x - t.x0, z - t.z0, n);
  for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const v of D.facts[`${t.i + i}_${t.j + j}`] ?? []) { const c = v & 7, q = v >> 3, x = (q % 512 + .5) / 2 + i * T, z = (Math.floor(q / 512) + .5) / 2 + j * T; if (x > -EDGE && x < T + EDGE && z > -EDGE && z < T + EDGE) l.push(x, z, -c); }
  if (cache.size > 80) cache.clear(); cache.set(k, m = Float32Array.from(l)); return m;
}
const BRICK: Look = { m: 'a', k: 4, mt: 'brick' }, PLASTER: Look = { m: 'a', k: 4, mt: 'stucco' }, RULE: (Look | null)[] = [null, BRICK, PLASTER, null, null, { m: 'h', k: 0 }, { m: 'h', k: 1 }];
/** Gives a building the look it has in reality, once. */
export function sight(b: Real, t: TileData): Real {
  if (b.look !== undefined) return b; b.look = null; const m = marks(t); if (!m.length || b.min > 1 && !b.part || b.kind === 10) return b; const p = b.rings[0].pts; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (let k = 0; k < p.length; k += 2) { x0 = Math.min(x0, p[k]); x1 = Math.max(x1, p[k]); z0 = Math.min(z0, p[k + 1]); z1 = Math.max(z1, p[k + 1]); }
  for (let k = 0; k < m.length; k += 3) {
    const x = m[k], z = m[k + 1]; if (x < x0 || x > x1 || z < z0 || z > z1 || !within(p, x, z)) continue; const n = m[k + 2], L = n < 0 ? RULE[-n]! : D.looks[n]; if (!L) continue;
    b.look = L; b.seen = n >= 0; if (L.k !== undefined) b.kind = L.k; if (L.y) b.year = L.y; else if (L.k !== undefined && L.k < 2 && !b.year) b.year = 1910; if (L.l) b.levels = L.l; if (L.w && !L.m) b.colour = L.w; if (L.g === 'shops' && !b.trade && b.min <= 1) b.trade = [2, 11, 2, 4, 11, 6, 2, 8][Math.floor(rnd(b.id, 77) * 8)]; break;
  }
  return b;
}
export function* city(t: TileData): Generator<Real> { for (const b of buildings(t)) yield sight(b, t); }
/** The part of a look that a side has whose outward normal is (nx, nz), z to the south. */
export function side(L: Look, nx: number, nz: number): Side | null { if (!L.s) return null; for (const s of L.s) { const a = s.d * Math.PI / 180; if (nx * Math.sin(a) - nz * Math.cos(a) > .7) return s; } return null; }
/** The colours of that side: its own if somebody saw it in another coat, else those of the building. */
export function tones(L: Look, nx: number, nz: number): Tones { const s = side(L, nx, nz); return s?.w ? s : L; }
