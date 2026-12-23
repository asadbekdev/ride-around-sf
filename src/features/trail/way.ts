/** What one has ridden, as a line: written down on the way, and cleaned before it leaves the game. No three.js, no page: tools/trail/clean.mjs runs it in node. */
import { ups } from '../../core/line';
/** Metres between two points. Further apart than JUMP nobody rides from one picture to the next: flown there, or set down by a taxi. */ export const STEP = 4, JUMP = 45;
export class Way {
  n = 0; len = 0; x = new Float32Array(512); z = new Float32Array(512); y = new Float32Array(512);
  put(x: number, z: number, y: number) { const n = this.n; if (n === this.x.length) for (const k of ['x', 'z', 'y'] as const) { const v = new Float32Array(n * 2); v.set(this[k]); this[k] = v; } if (n) this.len += Math.hypot(x - this.x[n - 1], z - this.z[n - 1]); this.x[n] = x; this.z[n] = z; this.y[n] = y; this.n++; }
  /** Decimetres, each as the step from the one before: short enough for the browser's drawer. */
  toString() { const o: number[] = []; let a = 0, b = 0, c = 0; for (let k = 0; k < this.n; k++) { const p = Math.round(this.x[k] * 10), q = Math.round(this.z[k] * 10), r = Math.round(this.y[k] * 10); o.push(p - a, q - b, r - c); a = p; b = q; c = r; } return o.join(' '); }
  static from(s: string): Way | null { const v = s.split(' ').map(Number), w = new Way(); if (v.length < 6 || v.length % 3 || !v.every(Number.isFinite)) return null; let a = 0, b = 0, c = 0; for (let k = 0; k < v.length; k += 3) w.put((a += v[k]) / 10, (b += v[k + 1]) / 10, (c += v[k + 2]) / 10); return w; }
}
/** Without the backing up and the turning on the spot, without the shake of the bars, a point every 8 m or so, heights smoothed. */
export function clean(w: Way) {
  // where one stood in a corner, backed up and went on: the line comes back to a place it has just been and goes on the way it went before
  const X: number[] = [], Z: number[] = [], Y: number[] = []; for (let i = 0; i < w.n; i++) { X.push(w.x[i]); Z.push(w.z[i]); Y.push(w.y[i]); let far = 0, to = 0; for (let j = i + 1; j < w.n && far < 34; j++) { far += Math.hypot(w.x[j] - w.x[j - 1], w.z[j] - w.z[j - 1]); if (far > 7 && Math.hypot(w.x[j] - w.x[i], w.z[j] - w.z[i]) < 3.5) to = j; } if (!to) continue; const a = Math.max(0, i - 3), b = Math.min(w.n - 1, to + 3); if ((w.x[i] - w.x[a]) * (w.x[b] - w.x[to]) + (w.z[i] - w.z[a]) * (w.z[b] - w.z[to]) > 0) i = to; }
  const n = X.length; for (const v of [X, Z]) for (let r = 0; r < 2; r++) { let was = v[0]; for (let k = 1; k < n - 1; k++) { const o = v[k]; v[k] = (was + 2 * o + v[k + 1]) / 4; was = o; } }
  const x: number[] = [], z: number[] = [], h: number[] = [], d: number[] = []; let s = 0; for (let k = 0; k < n; k++) { const m = x.length, l = m ? Math.hypot(X[k] - x[m - 1], Z[k] - z[m - 1]) : 0; if (m && l < STEP * 1.6 && k < n - 1) continue; s += l; x.push(X[k]); z.push(Z[k]); h.push(Y[k]); d.push(s); }
  const u = ups(d, h, x.length); return { n: x.length, x, z, y: d.map(u.at), len: s, climb: u.climb };
}
