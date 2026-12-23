/** Reads public/life/life.bin (pipeline/x_life.py): which scene stands where, and the ways round the blocks on which some of them walk. No three.js here. */
import { loadPacked } from '../../core/pack';
/** Without the list that Math.hypot makes of its arguments. */ export const hypot = (a: number, b: number, c = 0) => Math.sqrt(a * a + b * b + c * c);
export interface Way { n: number; /** 1 closed, 0 open, 2 the places of a kitchen's line. */ closed: number; x: Float32Array; z: Float32Array; /** Metres from the start. */ s: Float32Array; /** Metres free on both sides of the piece that begins here. */ wide: Float32Array; len: number }
export interface Scene { k: number; kind: string; x: number; z: number; /** Away from the wall. */ yaw: number; seed: number; n: number; flag: number; way: Way | null; at: number }
export interface Life { scenes: Scene[]; ways: Way[]; hard: Set<string> }
export async function load(): Promise<Life> {
  const { meta, a } = await loadPacked(new URL('life/life.bin', document.baseURI).href); return read(meta, a);
}
export function read(meta: any, a: any): Life {
  const ways: Way[] = []; for (let w = 0, p = 0, d = 0; w < a.w_first.length / 2; w++) {
    const n = a.w_head[w * 2], q: Way = { n, closed: a.w_head[w * 2 + 1], x: new Float32Array(n), z: new Float32Array(n), s: new Float32Array(n), wide: new Float32Array(n), len: 0 }; let x = a.w_first[w * 2], z = a.w_first[w * 2 + 1];
    for (let k = 0; k < n; k++) { if (k) { x += a.w_step[d++]; z += a.w_step[d++]; } q.x[k] = x / 100; q.z[k] = z / 100; if (k) q.s[k] = q.s[k - 1] + hypot(q.x[k] - q.x[k - 1], q.z[k] - q.z[k - 1]); if (k) q.wide[k - 1] = a.w_wide[p + k] * .05; } q.len = q.s[n - 1]; q.wide[n - 1] = q.wide[Math.max(0, n - 2)]; p += n; ways.push(q);
  }
  const scenes: Scene[] = []; for (let k = 0; k < a.kind.length; k++) scenes.push({ k, kind: meta.kinds[a.kind[k]], x: a.x[k], z: a.z[k], yaw: a.yaw[k] / 65536 * Math.PI * 2, seed: a.seed[k], n: a.n[k], flag: a.flag[k], way: a.way[k] < 0 ? null : ways[a.way[k]], at: a.at[k] });
  return { scenes, ways, hard: new Set(meta.hard) };
}
/** A place on a way: x, z, the way it goes, and how much is free on both sides. `from` is where to begin to look. Allocates nothing. */
export const P = { x: 0, z: 0, yaw: 0, wide: 1, k: 0 };
export function on(w: Way, s: number, from = 0) {
  s = w.closed === 1 ? (s % w.len + w.len) % w.len : Math.max(0, Math.min(w.len, s)); let k = Math.min(from, w.n - 2); while (k > 0 && w.s[k] > s) k--; while (k < w.n - 2 && w.s[k + 1] < s) k++;
  const l = w.s[k + 1] - w.s[k] || 1, f = (s - w.s[k]) / l, dx = w.x[k + 1] - w.x[k], dz = w.z[k + 1] - w.z[k]; P.x = w.x[k] + dx * f; P.z = w.z[k] + dz * f; P.yaw = Math.atan2(dx, dz); P.wide = w.wide[k]; P.k = k; return P;
}
/** Where on a way one is nearest to x, z: metres from its start, and in P the distance as `wide`. */
export function nearest(w: Way, x: number, z: number) {
  let best = 1e9, s = 0; for (let k = 0; k < w.n - 1; k++) { const dx = w.x[k + 1] - w.x[k], dz = w.z[k + 1] - w.z[k], l = dx * dx + dz * dz || 1, f = Math.max(0, Math.min(1, ((x - w.x[k]) * dx + (z - w.z[k]) * dz) / l)), d = (w.x[k] + dx * f - x) ** 2 + (w.z[k] + dz * f - z) ** 2; if (d < best) { best = d; s = w.s[k] + Math.sqrt(l) * f; } } P.wide = Math.sqrt(best); return s;
}
