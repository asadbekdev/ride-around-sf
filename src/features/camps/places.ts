/** Reads public/camps/camps.bin (pipeline/x_camps.py): what stands along the walls where people live outside, and places for people. No three.js here: any feature, and a worker, may import it.
 *  Places are sorted by tile. yaw as everywhere: facing (sin yaw, cos yaw), away from the wall. All stand on the pavement: y = data.height(x, z) + .14. */
import { loadPacked } from '../../core/pack';
/** Kinds of places. BESIDE: next to a tent, wall .3 m behind; SEAT: sit against a wall, .3 m behind; DOORWAY: lie along the wall (1.9 x .6 m free), .36 m behind; CORNER: stand, .5 m free all round. */
export const BESIDE = 0, SEAT = 1, DOORWAY = 2, CORNER = 3;
const T = 256, TURN = Math.PI * 2 / 65536;
/** Points sorted by tile. run: tile i, tile j, first, how many, for every tile that has any. */
class Points {
  readonly x: Float32Array; readonly z: Float32Array; readonly yaw: Float32Array; readonly run: Int32Array; readonly n: number;
  constructor(run: Int32Array, col: number, readonly kind: Uint8Array, x: Uint16Array, z: Uint16Array, yaw: Uint16Array) {
    const n = this.n = kind.length, R = run.length / 6; this.x = new Float32Array(n); this.z = new Float32Array(n); this.yaw = new Float32Array(n); this.run = new Int32Array(R * 4);
    for (let r = 0; r < R; r++) { const i = run[r * 6], j = run[r * 6 + 1], a = run[r * 6 + col], c = run[r * 6 + col + 1]; this.run[r * 4] = i; this.run[r * 4 + 1] = j; this.run[r * 4 + 2] = a; this.run[r * 4 + 3] = c; for (let k = a; k < a + c; k++) { this.x[k] = i * T + x[k] / 250; this.z[k] = j * T + z[k] / 250; this.yaw[k] = yaw[k] * TURN; } }
  }
  /** Writes the numbers of those within r metres of x, z into `out` (as many as fit) and gives back how many. Allocates nothing. */
  near(x: number, z: number, r: number, out: Int32Array | Uint16Array): number {
    const R = this.run, X = this.x, Z = this.z; let n = 0;
    for (let t = 0; t < R.length; t += 4) { const a = R[t] * T, b = R[t + 1] * T; if (x + r < a || x - r > a + T || z + r < b || z - r > b + T) continue; for (let k = R[t + 2], e = k + R[t + 3]; k < e; k++) { const dx = X[k] - x, dz = Z[k] - z; if (dx * dx + dz * dz < r * r) { if (n === out.length) return n; out[n++] = k; } } }
    return n;
  }
}
export type Places = Points;
/** Things: kind = number of the model, seed 0..1, size[kind] = [metres along the wall, metres out from it] around x, z. */
export interface Camps { places: Places; things: Points & { seed: Float32Array }; kinds: string[]; size: [number, number][] }
let got: Promise<Camps> | undefined, here: Camps | undefined;
export function camps(): Promise<Camps> {
  return got ??= loadPacked('camps/camps.bin').then(({ meta, a }) => ({ kinds: meta.kinds, size: meta.size, places: new Points(a.run, 4, a.p_kind, a.p_x, a.p_z, a.p_yaw), things: Object.assign(new Points(a.run, 2, a.o_kind, a.o_x, a.o_z, a.o_yaw), { seed: Float32Array.from(a.o_seed as Uint16Array, s => s / 65535) }) })).then(c => here = c);
}
/** Does something of a camp stand within r metres of x, z? For whoever walks here: false until camps() has loaded, exact afterwards, cheap (one box test for each thing of the tile). */
export function standing(x: number, z: number, r: number): boolean {
  if (!here) return false; const o = here.things, R = o.run; for (let t = 0; t < R.length; t += 4) {
    const a = R[t] * T, b = R[t + 1] * T; if (x < a - 3 || x > a + T + 3 || z < b - 3 || z > b + T + 3) continue;
    for (let k = R[t + 2], e = k + R[t + 3]; k < e; k++) { const dx = x - o.x[k], dz = z - o.z[k]; if (dx * dx + dz * dz > 9) continue; const s = Math.sin(o.yaw[k]), c = Math.cos(o.yaw[k]), [w, d] = here.size[o.kind[k]], u = Math.max(0, Math.abs(dx * c - dz * s) - w / 2), v = Math.max(0, Math.abs(dx * s + dz * c) - d / 2); if (u * u + v * v < r * r) return true; }
  } return false;
}
/** The places for people. The same object every time. */
export const load = (): Promise<Places> => camps().then(c => c.places);
