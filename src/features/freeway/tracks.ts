/** One line for every lane of the freeways, out of public/freeway/freeway.bin (pipeline/x_freeway.py), and who drives on it. No three.js in here.
 *  A car is only a number: it started `at` metres along its lane and goes at the lane's speed, round and round, so page and graphics card work out the same place from the clock alone. */
import { freeway } from '../../core/freeway'; import { rnd } from '../../core/shapes'; import { KINDS, onRoad } from '../cars/kinds';
/** start: first point; n: points; step: metres between them; len: metres; v: metres a second; cars [from, to); gap: metres between two starts; box: x0 z0 x1 z1. */
export interface Track { id: number; start: number; n: number; step: number; len: number; v: number; from: number; to: number; gap: number; box: [number, number, number, number]; /** Pieces near the eye, metres along: from, to, from, to .. */ near: number[] }
export interface Net { /** x, y, z, 0 = in a tunnel. */ p: Float32Array; /** How the road leans there: metres up for each metre to the right. */ lean: Float32Array; n: number; tracks: Track[]; /** For every car: metres along its lane at time 0, its rank (0..1: out also when few are), kind, seed. */ at: Float32Array; rank: Float32Array; kind: Uint8Array; seed: Uint32Array; cars: number }
/** Metres at the ends of a lane over which a car comes and goes. */ export const FADE = 30;
/** How many are out, hour by hour: 1 = as many as there are. */
const BUSY = [.3, .2, .15, .15, .2, .4, .7, .95, 1, .92, .85, .82, .84, .86, .9, .97, 1, 1, .97, .9, .78, .68, .56, .42];
export const busy = (h: number) => { const k = Math.floor(h), f = h - k; return BUSY[(k + 24) % 24] * (1 - f) + BUSY[(k + 25) % 24] * f; };
export async function net(gap: number): Promise<Net> {
  const { a } = await freeway(), P: number[] = [], lean: number[] = [], tracks: Track[] = [], at: number[] = [], rank: number[] = [], kind: number[] = [], seed: number[] = []; let o = 0;
  for (let r = 0; r < a.run.length; r += 2) {
    const g = a.run[r], link = !!a.run[r + 1], X = (k: number) => a.x[o + k] / 4, Z = (k: number) => a.z[o + k] / 4, most = Math.max(...a.n.subarray(o, o + g));
    for (let q = 0; q < most; q++) for (let s = 0; s < g;) {      // lane q from the left, as far as there are so many
      if (a.n[o + s] <= q) { s++; continue; } let e = s; while (e + 1 < g && a.n[o + e + 1] > q) e++; const m = e - s + 1, from = s; s = e + 1; if (m < 7) continue;
      const side = Float32Array.from({ length: m }, (_, k) => { const W = a.w[o + from + k] / 10; return -W / 2 + .45 + (q + .5) * (W - .9) / a.n[o + from + k]; }); for (let t = 0; t < 3; t++) { let was = side[0]; for (let k = 1; k < m - 1; k++) { const v = side[k]; side[k] = (was + v * 2 + side[k + 1]) / 4; was = v; } }      // where the road gets wider the lanes move over gently
      const start = P.length / 4, box: Track['box'] = [1e9, 1e9, -1e9, -1e9]; let len = 0; for (let k = 0; k < m; k++) { const i = from + k, u = Math.max(0, i - 1), w = Math.min(g - 1, i + 1), dx = X(w) - X(u), dz = Z(w) - Z(u), l = Math.hypot(dx, dz) || 1, x = X(i) - dz / l * side[k], z = Z(i) + dx / l * side[k]; if (k) len += Math.hypot(x - P[P.length - 4], z - P[P.length - 2]); const half = Math.max(a.w[o + i] / 20 - 1.6, .5), fall = (side[k] < 0 ? -a.dl[o + i] : a.dr[o + i]) / 100 / half; lean.push(fall); P.push(x, a.y[o + i] / 100 + fall * side[k], z, a.hid[o + i] ? 0 : 1); box[0] = Math.min(box[0], x); box[1] = Math.min(box[1], z); box[2] = Math.max(box[2], x); box[3] = Math.max(box[3], z); }
      const id = tracks.length, right = q === a.n[o + from] - 1, n = Math.max(1, Math.floor(len / (gap * (link ? 2.1 : right ? 1.25 : 1)))), real = len / n, c0 = at.length; for (let k = 0; k < n; k++) { const u = rnd(id * 977 + k, 1); let v = onRoad(rnd(id * 977 + k, 2)); if (!right && KINDS[v].len > 6) v = 0; at.push((k + .5 + (rnd(id * 977 + k, 3) - .5) * .62) * real); rank.push(u); kind.push(v); seed.push(id * 977 + k); }
      tracks.push({ id, start, n: m, step: len / (m - 1), len, v: link ? 14 + rnd(id, 5) * 3 : 29.5 - Math.min(q, 4) * 1.5 + rnd(id, 5) * 1.2, from: c0, to: at.length, gap: real, box, near: [] });
    } o += g;
  } return { p: new Float32Array(P), lean: new Float32Array(lean), n: P.length / 4, tracks, at: new Float32Array(at), rank: new Float32Array(rank), kind: new Uint8Array(kind), seed: new Uint32Array(seed), cars: at.length };
}
/** Metres from a place to the box of a lane. */
export const off = (t: Track, x: number, z: number) => Math.hypot(Math.max(t.box[0] - x, 0, x - t.box[2]), Math.max(t.box[1] - z, 0, z - t.box[3]));
/** Which pieces of every lane lie within R metres. */
export function look(N: Net, x: number, z: number, R: number): Track[] {
  const out: Track[] = []; for (const t of N.tracks) { t.near.length = 0; if (off(t, x, z) > R) continue; let open = -1; for (let k = 0; k < t.n; k++) { const o = (t.start + k) * 4, dx = N.p[o] - x, dz = N.p[o + 2] - z, here = dx * dx + dz * dz < R * R; if (here && open < 0) open = k; if (open >= 0 && (!here || k === t.n - 1)) { t.near.push(Math.max(0, open - 1) * t.step, k * t.step); open = -1; } } if (t.near.length) out.push(t); } return out;
}
