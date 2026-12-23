/** The freeways as pipeline/x_freeway.py has strung them together (public/freeway/freeway.bin): read once, for the traffic (features/freeway), the masts (features/bridges) and their light (features/light). No three.js in here. */
import { loadPacked } from './pack'; import type { Packed } from './unpack';
let file: Promise<Packed> | undefined; export const freeway = () => file ??= loadPacked(new URL('freeway/freeway.bin', document.baseURI).href);
/** Metres from the foot of a mast to its lamp: along the arm, up. */ export const ARM = 3.1, MAST = 10.1;
/** The masts, five numbers each: x, y, z of the foot, the way the arm points (x, z). lit: also places that are lit but have no mast of ours. */
export async function masts(lit = false): Promise<Float32Array> { const { a } = await freeway(), o: number[] = []; for (let k = 0; k < a.lx.length; k++) if (lit || !(a.lk[k] & 1)) { const t = a.la[k] / 128 * Math.PI; o.push(a.lx[k] / 10, a.ly[k] / 100, a.lz[k] / 10, Math.cos(t), Math.sin(t)); } return new Float32Array(o); }
/** The decks from above, for the light: strips of road that lie more than a metre and a half above the ground, lowest first. Three numbers a corner: x, z, height; four corners a strip. */
export async function decks(ground: (x: number, z: number) => number): Promise<Float32Array> {
  const { a } = await freeway(), s: number[][] = []; let o = 0; for (let r = 0; r < a.run.length; r += 2) { const n = a.run[r]; let was: number[] | null = null; for (let k = o; k < o + n; k++) { const i = Math.max(o, k - 1), j = Math.min(o + n - 1, k + 1), dx = a.x[j] - a.x[i], dz = a.z[j] - a.z[i], l = Math.hypot(dx, dz) || 1, w = a.w[k] / 20 + .9, x = a.x[k] / 4, z = a.z[k] / 4, y = a.y[k] / 100, now = [x + dz / l * w, z - dx / l * w, y, x - dz / l * w, z + dx / l * w, y]; if (was && !a.hid[k] && !a.hid[k - 1] && y - ground(x, z) > 1.5) s.push([...was, ...now]); was = now; } o += n; }
  return new Float32Array(s.sort((p, q) => p[2] - q[2]).flat());
}
