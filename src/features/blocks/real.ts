/** Real buildings with a look of their own, and the kind of look for the others downtown. Made by pipeline/x_downtown.py (real.json); matched by place, not by number or height, so it outlives a rebuild of the city. */
import data from './real.json'; import type { Building } from '../../core/shapes'; import type { StyleName } from './styles';
/** All parts are optional; what is left out comes from the family `f` (F in build.ts). Colours '#rrggbb'. Lengths in metres. */
export interface Look {
  /** Who draws it: tower (default), flats, loft, old, works, civic; h = homes: flats up to 40 m, a tower above. */ m?: 't' | 'f' | 'l' | 'o' | 'w' | 'c' | 'h'; /** Family. */ f?: string; /** Wall. */ c?: string; /** Second colour: panels, spandrels. */ t?: string; /** Colour of the glass, a number of GLASS. */ g?: number;
  /** Width of a bay, height of a floor, blank ends of a wall. */ b?: number; h?: number; e?: number; /** Opening in a cell, shares of 1. */ o?: [number, number, number, number]; st?: StyleName; blank?: StyleName;
  /** Balconies: 1 stacks, 2 corners, 3 all along, 4 many. */ y?: number; /** Piers in front of the wall: width, depth. */ pier?: [number, number]; /** Wall folded into bays: width, depth, windows on the front. */ d?: [number, number, number]; /** Folds shift every so many floors. */ dn?: number;
  /** Ground floor: 1 = flush glass, 2 = plain wall. */ r?: number; /** Its colour. */ lc?: string; /** Height of the ground floor. */ lh?: number;
  /** Top: 'screen' glass goes up past the roof, 'louvre', 'plain', 'band'. */ k?: 'screen' | 'louvre' | 'plain' | 'band'; /** Height of it. */ kh?: number; /** The top edge slopes: metres it falls, and the compass bearing towards which it falls. */ z?: [number, number];
  /** Steps in: [metres above the pavement (from the top when negative), metres in]. */ s?: [number, number][]; /** Sloping cap: height, how far it comes in, colour, style. */ cap?: [number, number, string, StyleName]; /** Mast on the roof, m. */ x?: number;
  /** Lower part in other clothes: up to this height; `in` = how far the tower stands back on it. */ pod?: Look & { up: number; in?: number }; /** Braces every so many floors. */ a?: number; /** Scheme of flats 0-3. */ v?: number; /** Machine floor half way up. */ mech?: boolean;
}
interface Data { looks: Look[]; /** Own look: x, z, number, then the outline x z x z .. */ own: number[][]; /** Kind of look: x, z, number, ... */ rest: number[] }
const D = data as unknown as Data, T = 256, own = new Map<string, { e: number[]; x0: number; x1: number; z0: number; z1: number }[]>(), rest = new Map<string, [number, number, number][]>();
const add = <A>(m: Map<string, A[]>, i: number, j: number, v: A) => { const k = `${i}_${j}`, l = m.get(k); l ? l.push(v) : m.set(k, [v]); };
for (const e of D.own) { let x0 = e[0], x1 = x0, z0 = e[1], z1 = z0; for (let k = 3; k < e.length; k += 2) { x0 = Math.min(x0, e[k]); x1 = Math.max(x1, e[k]); z0 = Math.min(z0, e[k + 1]); z1 = Math.max(z1, e[k + 1]); } for (let i = Math.floor(x0 / T); i <= Math.floor(x1 / T); i++) for (let j = Math.floor(z0 / T); j <= Math.floor(z1 / T); j++) add(own, i, j, { e, x0: x0 - 3, x1: x1 + 3, z0: z0 - 3, z1: z1 + 3 }); }
for (let k = 0; k < D.rest.length; k += 3) add(rest, Math.floor(D.rest[k] / T), Math.floor(D.rest[k + 1] / T), [D.rest[k], D.rest[k + 1], D.rest[k + 2]]);
const within = (p: ArrayLike<number>, o: number, x: number, z: number) => { let c = false; for (let a = o, b = p.length - 2; a < p.length; b = a, a += 2) if ((p[a + 1] > z) !== (p[b + 1] > z) && x < (p[b] - p[a]) * (z - p[a + 1]) / (p[b + 1] - p[a + 1]) + p[a]) c = !c; return c; };
/** What only the highest part of a building carries, and what only its tall parts do. */
const plainer = (l: Look, low: boolean): Look => { const r = { ...l }; delete r.z; delete r.cap; delete r.x; if (low) { delete r.s; delete r.k; delete r.kh; delete r.a; } return r; };
export interface Dress { look: Look; key: number; /** Found by its outline. */ own: boolean; /** Height of its highest part. */ top: number }
/** The look of each building of a tile that has one, and a number that all parts of one building share. */
export function dress(x0: number, z0: number, list: Building[]): Map<Building, Dress> {
  const out = new Map<Building, Dress>(), k = `${Math.round(x0 / T)}_${Math.round(z0 / T)}`, A = own.get(k), B = rest.get(k); if (!A && !B) return out; const high = new Map<number, number>(), num = (e: number[]) => Math.round(e[0]) * 8192 + Math.round(e[1]) & 0x7fffffff;
  for (const b of list) {
    const p = b.rings[0].pts, n = p.length; let ax = 0, az = 0, S = 0; for (let a = 0, q = n - 2; a < n; q = a, a += 2) { const c = p[q] * p[a + 1] - p[a] * p[q + 1]; S += c; ax += (p[q] + p[a]) * c; az += (p[q + 1] + p[a + 1]) * c; } const cx = Math.abs(S) > .1 ? ax / S / 3 : p[0], cz = Math.abs(S) > .1 ? az / S / 3 : p[1], area = Math.abs(S) / 2;
    // smallest outline first: its middle lies in this building, or this building is a part that lies in the outline
    if (A) for (const { e, x0: ex, x1: fx, z0: ez, z1: fz } of A) { const wx = x0 + cx, wz = z0 + cz; if (wx < ex || wx > fx || wz < ez || wz > fz) continue; let yes = !b.part && within(p, 0, e[0] - x0, e[1] - z0); if (!yes && (b.part || area > 250)) { let c = 0, m = 0; for (let a = 0; a < n; a += 2) { m++; if (within(e, 3, x0 + p[a] * .96 + cx * .04, z0 + p[a + 1] * .96 + cz * .04)) c++; } yes = c > m * .6 && within(e, 3, x0 + cx, z0 + cz) || c > m * .85; } if (yes) { const key = num(e); out.set(b, { look: D.looks[e[2]], key, own: true, top: 0 }); high.set(key, Math.max(high.get(key) ?? 0, b.top - b.lo)); break; } }
    if (B && !out.has(b)) for (const e of B) if (within(p, 0, e[0] - x0, e[1] - z0)) { out.set(b, { look: D.looks[e[2]], key: num(e), own: false, top: b.top - b.lo }); break; }
  }
  for (const [b, r] of out) if (r.own) { const h = high.get(r.key)!, own = b.top - b.lo; r.top = h; if (own < h - 1) r.look = plainer(r.look, own < h * .6); }
  return out;
}
