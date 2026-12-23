/** A tile's meshes come sorted into squares of 64 m, so that only the squares that can be seen are drawn (unseen.ts picks them, for the eye and for each of the sun's cameras). Runs in the worker, after the features. */
import { T, type Mesh } from './tile';
/** first index of each part, and the end of the last; its box: x0 y0 z0 x1 y1 z1; the square (row * 4 + column) it belongs to. */
export interface Parts { at: Uint32Array; box: Float32Array; cell: Uint8Array }
export const SIDE = 4, SQUARE = T / SIDE;
/** Squares along a line that bends through all of them (Hilbert's), so that neighbours in the list are neighbours on the ground and runs stay long. */
const order = (n: number) => Array.from({ length: n * n }, (_, d) => { let x = 0, y = 0, t = d; for (let s = 1; s < n; s *= 2) { const rx = 1 & (t >> 1), ry = 1 & (t ^ rx); if (!ry) { if (rx) { x = s - 1 - x; y = s - 1 - y; } const q = x; x = y; y = q; } x += s * rx; y += s * ry; t >>= 2; } return y * n + x; }), ORDER: Record<number, number[]> = { 4: order(4), 8: order(8) };
export const square = (x: number, z: number, n = SIDE, s = SQUARE) => Math.max(0, Math.min(n - 1, Math.floor(z / s))) * n + Math.max(0, Math.min(n - 1, Math.floor(x / s)));
/** Sorts the triangles. runs: whole things that must stay together, as pairs (end index, square); left out: every triangle goes by its middle. n: squares a side; if not 4, they cover the mesh, not the tile. */
export function split(m: Mesh, runs?: number[], n4: 4 | 8 = 4) {
  const P = m.attrs?.position?.array, I = m.index; if (!(P instanceof Float32Array) || m.attrs.position.size !== 3 || !I || m.parts) return; const n = I.length / 3, of = new Uint8Array(n), all = n4 * n4, count = new Uint32Array(all); let ox = 0, oz = 0, wide = SQUARE; if (n4 !== SIDE) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let k = 0; k < P.length; k += 3) { a = Math.min(a, P[k]); c = Math.max(c, P[k]); b = Math.min(b, P[k + 2]); d = Math.max(d, P[k + 2]); } ox = a; oz = b; wide = Math.max(c - a, d - b, 1) / n4; }
  if (runs) for (let k = 0, a = 0; k < runs.length; k += 2) { const e = runs[k] / 3; of.fill(runs[k + 1], a, e); a = e; } else for (let t = 0; t < n; t++) { const a = I[t * 3] * 3, b = I[t * 3 + 1] * 3, c = I[t * 3 + 2] * 3; of[t] = square((P[a] + P[b] + P[c]) / 3 - ox, (P[a + 2] + P[b + 2] + P[c + 2]) / 3 - oz, n4, wide); }
  for (let t = 0; t < n; t++) count[of[t]]++; const first = new Uint32Array(all), at: number[] = [], cell: number[] = [], box: number[] = []; let s = 0; for (const c of ORDER[n4]) { first[c] = s; if (count[c]) { at.push(s * 3); cell.push(c); s += count[c]; } } at.push(s * 3);
  const J = new (I.constructor as any)(I.length), go = first.slice(); for (let t = 0; t < n; t++) { const o = go[of[t]]++ * 3, q = t * 3; J[o] = I[q]; J[o + 1] = I[q + 1]; J[o + 2] = I[q + 2]; }
  for (let k = 0; k < cell.length; k++) { let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; for (let i = at[k]; i < at[k + 1]; i++) { const q = J[i] * 3, x = P[q], y = P[q + 1], z = P[q + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } box.push(x0, y0, z0, x1, y1, z1); }
  m.index = J; m.parts = { at: new Uint32Array(at), box: new Float32Array(box), cell: new Uint8Array(cell) } satisfies Parts;
}
/** Every mesh of some size in what a feature has built. */
export function splitAll(v: any, deep = 0) { if (!v || typeof v !== 'object' || ArrayBuffer.isView(v) || deep > 3) return; if (v.attrs) { if (v.index?.length > 3000) split(v); return; } for (const x of Array.isArray(v) ? v.length < 60 ? v : [] : Object.values(v)) splitAll(x, deep + 1); }
