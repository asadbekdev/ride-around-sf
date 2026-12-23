/** What is painted on, set into and cut from the streets: records of public/ground/marks.bin (made by pipeline/x_ground.py), four numbers each. */
import { loadPacked } from '../../core/pack';
/** PLOT: a piece of a garden, only on yard ground: a strip from a to b, `what` = its stuff, d = how bright (128 = as in the table) | beds along its left << 8, right << 16 and far side << 24, in 5 cm (0 = none). */
export const BED = 0, LINE = 1, DOUBLE = 2, DISC = 3, SYM = 4, TRACK = 5, SURF = 6, BASIN = 7, PLATE = 8, EDGE = 9, NEAR = 10, PLOT = 11, RAMP = 40, KERB = 41, LAMP = 42;
/** The picture of one tile's marks on the graphics card: WIDE x HIGH texels of four u32. First 1024 texels: where each of the 64 x 64 cells' list starts (14 bits), 1 if its first record is a NEAR (bit 15), how long it is (8), kind of cell (8). Then the lists. NEAR: the kinds of the 3 x 3 cells round this one (8 bits each: x, y, second byte of z) and to what each of them belongs (3 bits each: upper half of z, w), so that the edge between two kinds can be drawn smooth instead of along the squares. */
export const WIDE = 64, HIGH = 192, HEAD = 1024, ROOM = WIDE * HIGH - HEAD;
export interface Marks { n: number; w: Uint32Array[]; at: number; variant: Uint8Array | null }
let runs = new Map<string, [number, number, number]>(), W: Uint32Array[] = [], V = new Uint8Array(0);
const url = import.meta.env.DEV ? new URL('/ground/marks.bin', self.location.origin) : new URL('../ground/marks.bin', self.location.href);
/** Workers wait for this before their first tile. Without the file the ground is bare but whole. In the finished build each tile brings its own marks (tools/squeeze.mjs) and there is nothing to wait for. */
export const ready = !import.meta.env.DEV ? Promise.resolve() : loadPacked(url.href).then(({ a }) => {
  const n = a.ax.length / 2, w = a.w as Uint8Array, un = (p: Uint8Array, k: number) => { const z = p[k] | p[k + n] << 8; return z >>> 1 ^ -(z & 1); }; W = [0, 1, 2, 3].map(() => new Uint32Array(n)); V = a.var; let x = 0, z = 0;
  for (let k = 0; k < n; k++) { x = x + un(a.ax, k) & 65535; z = z + un(a.az, k) & 65535; W[0][k] = x | z << 16; x = x + un(a.bx, k) & 65535; z = z + un(a.bz, k) & 65535; W[1][k] = x | z << 16; W[2][k] = w[k] | w[k + n] << 8 | w[k + n * 2] << 16 | w[k + n * 3] << 24; W[3][k] = w[k + n * 4] | w[k + n * 5] << 8 | w[k + n * 6] << 16 | w[k + n * 7] << 24; }
  for (let k = 0; k < a.run.length; k += 5) runs.set(`${a.run[k]}_${a.run[k + 1]}`, [a.run[k + 2], a.run[k + 3], a.run[k + 4]]);
}).catch(e => console.error('ground: no marks', e));
/** own: the arrays of the tile itself. */
export function marksOf(i: number, j: number, own?: Record<string, any>): Marks {
  if (own?.gm0) { const w = [own.gm0, own.gm1, own.gm2, own.gm3].map(h => new Uint32Array(h.slice().buffer)); return { n: w[0].length, w, at: 0, variant: own.gmv ?? null }; }
  const r = runs.get(`${i}_${j}`); return r ? { n: r[1], w: W, at: r[0], variant: r[2] < 0 ? null : V.subarray(r[2] * 4096, r[2] * 4096 + 4096) } : { n: 0, w: W, at: 0, variant: null }; }
/** Metres from the tile's corner <-> 16 bits in half centimetres. */
export const enc = (v: number) => Math.min(Math.max(Math.round((v + 32) * 200), 0), 65535), dec = (q: number) => q / 200 - 32;
