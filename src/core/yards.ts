/** Back gardens as pipeline/x_yards.py found them: fences along the lot lines, gardens, trees. Used by features/yards (fences, decks, bushes), ground (what each garden is made of) and trees. No three.js in here. */
import { loadPacked } from './pack'; import { buildings, rnd } from './shapes'; import { YARD, type TileData } from './tile';
/** f: fences, x0 z0 x1 z1 each; how: look 0..7 | on a street 8 | decimetres over 1.5 m << 4. g: gardens, x z of the middle of the house's back wall; yaw; size: deep, half width, from, to (decimetres); look: seed; own: so many are this tile's, the others only reach into it. t..: trees as in the tiles. */
export interface Yard { f: Uint16Array; how: Uint8Array; g: Uint16Array; yaw: Uint16Array; size: Uint8Array; look: Uint16Array; own: number; t: Int16Array; kind: Uint8Array; thick: Uint8Array; high: Uint16Array; wide: Uint8Array }
const all = new Map<string, Yard>(), url = import.meta.env.DEV ? new URL('/yards/yards.bin', self.location.origin) : null;
/** While we build the game, workers read the file of the whole city; in the finished build each tile brings its own gardens (tools/squeeze.mjs). */
export const ready = !url ? Promise.resolve() : loadPacked(url.href).then(({ a }) => { for (let k = 0; k < a.run.length; k += 9) { const [i, j, f, fn, g, gn, t, tn, own] = a.run.subarray(k, k + 9); all.set(`${i}_${j}`, { f: a.f_at.subarray(f * 4, (f + fn) * 4), how: a.f_how.subarray(f, f + fn), g: a.g_at.subarray(g * 2, (g + gn) * 2), yaw: a.g_yaw.subarray(g, g + gn), size: a.g_size.subarray(g * 4, (g + gn) * 4), look: a.g_look.subarray(g, g + gn), own, t: a.t_at.subarray(t * 2, (t + tn) * 2), kind: a.t_kind.subarray(t, t + tn), thick: a.t_size.subarray(t, t + tn), high: a.t_high.subarray(t, t + tn), wide: a.t_wide.subarray(t, t + tn) }); } }).catch(e => console.error('no gardens', e));
export function yard(i: number, j: number, a: Record<string, any>): Yard | null { return a.yn ? { f: a.yf, how: a.yh, g: a.yg, yaw: a.yy, size: a.ys, look: a.yl, own: a.yn[0], t: a.yt, kind: a.yk, thick: a.yd, high: a.yu, wide: a.yw } : all.get(`${i}_${j}`) ?? null; }
/** Metres from the tile's corner. */
const dec = (q: number) => q / 200 - 32;
/** One garden: s runs from the house into it, c across. Everything about it that more than one feature must agree on. */
export interface Plot { id: number; x: number; z: number; /** into the garden */ ux: number; uz: number; /** across it */ vx: number; vz: number; deep: number; half: number; /** what lies behind the house: 0 nothing, 1 laid on the ground, 2 a deck on posts; across from a to b, `out` metres deep, of stuff `what` */ patio: number; a: number; b: number; out: number; what: number; /** the garden itself: its stuff, how bright, beds along the left, right and far side (metres, 0 = none) */ base: number; tone: number; left: number; right: number; end: number }
/** Stuff numbers of features/ground/shader.ts. */
const LAWN = 5, DRY = 6, EARTH = 7, SHRUBS = 8, TAN = 10, PLANKS = 11, BRICK = 3, STONE = 4, CONCRETE = 17;
export function plots(y: Yard): Plot[] {
  const out: Plot[] = []; for (let k = 0; k < y.yaw.length; k++) {
    const id = y.look[k] * 7 + 13, r = (q: number) => rnd(id, q), yaw = y.yaw[k] / 65536 * 2 * Math.PI, ux = Math.sin(yaw), uz = Math.cos(yaw), deep = y.size[k * 4] / 10, half = y.size[k * 4 + 1] / 10, s8 = (v: number) => (v << 24 >> 24) / 10; let a = s8(y.size[k * 4 + 2]), b = s8(y.size[k * 4 + 3]);
    const big = deep * half * 2 > 45, p = r(1), patio = deep < 3 ? 0 : p < .3 && big ? 2 : p < .82 ? 1 : 0, d = Math.min(deep * .55, 2.2 + 2.6 * r(2)); if (b - a > 4.5 && r(3) < .55) { const w = 3 + (b - a - 3) * r(4); if (r(5) < .5) b = a + w; else a = b - w; }
    const q = r(6), small = !big || deep < 4.5, wide = deep * half * 2 > 170, base = small && q < .6 ? CONCRETE : wide ? q < .5 ? LAWN : q < .9 ? DRY : SHRUBS : q < .4 ? LAWN : q < .62 ? DRY : q < .76 ? EARTH : q < .83 ? TAN : q < .94 ? CONCRETE : SHRUBS, w = r(7), what = patio === 2 ? PLANKS : w < .62 ? CONCRETE : w < .8 ? BRICK : w < .94 ? STONE : PLANKS, bed = (n: number, m: number) => half > 2.2 && deep > 4 && r(n) < m ? .6 + .8 * r(n + 1) : 0;
    out.push({ id, x: dec(y.g[k * 2]), z: dec(y.g[k * 2 + 1]), ux, uz, vx: -uz, vz: ux, deep, half, patio, a, b, out: d, what, base, tone: .78 + .44 * r(8), left: bed(10, .5), right: bed(12, .5), end: bed(14, .6) });
  } return out;
}
export interface Fence { x0: number; z0: number; x1: number; z1: number; look: number; high: number; street: boolean; id: number }
export function fences(y: Yard): Fence[] { const out: Fence[] = []; for (let k = 0; k < y.how.length; k++) { const h = y.how[k]; out.push({ x0: dec(y.f[k * 4]), z0: dec(y.f[k * 4 + 1]), x1: dec(y.f[k * 4 + 2]), z1: dec(y.f[k * 4 + 3]), look: h & 7, street: (h & 8) > 0, high: 1.5 + (h >> 4) / 10, id: Math.imul(h, 7919) ^ Math.imul(y.f[k * 4] >> 6, 31) ^ y.f[k * 4 + 1] >> 6 }); } return out; }
/** What lies between a house and the pavement, beside its doors and its drive: from a to b along the wall (which starts at x, z and runs along u), `deep` metres out along n, made of `what`. */
export interface Front { id: number; x: number; z: number; ux: number; uz: number; nx: number; nz: number; a: number; b: number; deep: number; what: number; tone: number }
const known = new WeakMap<TileData, Front[]>();
/** house: a `House` of features/houses/house.ts, which knows where the doors are; without one there are no front gardens. */
export function fronts(t: TileData, house: any): Front[] {
  let l = known.get(t); if (l) return l; known.set(t, l = []); if (!house) return l; const hard = t.a.gmv as Uint8Array | undefined;
  try { for (const b of buildings(t)) { if (b.kind > 3 || b.trade > 0 || !house.set(b, t)) continue; for (const f of house.fronts) {
    const r = f.run, L = r.len, nx = -r.uz, nz = r.ux; if (L < 2.5) continue; let deep = 9; for (const u of [.2, .5, .8]) { let d = .3; while (d < deep && t.surface(t.x0 + r.x + r.ux * L * u + nx * d, t.z0 + r.z + r.uz * L * u + nz * d) === YARD) d += .3; deep = Math.min(deep, d); } if (deep < 1.1 || deep > 8.5) continue; if (hard && hard[Math.min(63, Math.max(0, (r.z + r.uz * L / 2 + nz) / 4 | 0)) * 64 + Math.min(63, Math.max(0, (r.x + r.ux * L / 2 + nx) / 4 | 0))] & 128) continue;
    const q = rnd(b.id, 900), what = q < .32 ? LAWN : q < .6 ? SHRUBS : q < .7 ? EARTH : q < .78 ? TAN : 0; if (!what) continue; let at = .1; const put = (e: number) => { if (e - at > 1) l!.push({ id: b.id ^ Math.round(at * 10), x: r.x, z: r.z, ux: r.ux, uz: r.uz, nx, nz, a: at, b: e, deep, what, tone: .85 + .3 * rnd(b.id, 901) }); };
    for (const g of [...f.gaps].sort((p: any, q: any) => p.a - q.a)) if (g.t !== 3) { put(g.a - .35); at = Math.max(at, g.b + .35); } put(L - .1); } } } catch (e) { console.warn('no front gardens', e); } return l;
}
