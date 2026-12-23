/** Bridge edges strung together, and their heights exactly as the wheels feel them. */
import { GG, local, type Station } from './gg';
export interface Way { id: number; a: number; b: number; name: string; cls: string; pts: Float32Array; at: Float32Array; len: number; /** Heights at equal steps, as graph.deck() has them. */ ys: Float32Array; /** Height of the street SLAB metres beyond a and b, or NaN. */ slab?: [number, number]; wl: number; wr: number; walk: number; lanes: number; oneway: boolean; deck: boolean; gl?: Float32Array; gr?: Float32Array; doors?: number[]; layer: number }
export const level = (e: { ys: Float32Array; len: number }, s: number) => { const y = e.ys, t = Math.min(Math.max(s / (e.len || 1), 0), 1) * (y.length - 1), k = Math.min(t | 0, y.length - 2); return y[k] + (y[k + 1] - y[k]) * (t - k); };
const lerpAt = (a: Float32Array | undefined, f: number) => { if (!a) return -3; const t = Math.min(Math.max(f, 0), 1) * (a.length - 1), k = Math.min(t | 0, a.length - 2); return a[k] + (a[k + 1] - a[k]) * (t - k); };
export class Chain {
  x: number[] = []; z: number[] = []; s: number[] = []; e: Way[] = []; es: number[] = []; len = 0;
  constructor(ways: Way[]) { for (const w of ways) for (let k = 0; k < w.at.length; k++) { const [x, z] = local(w.pts[k * 2], w.pts[k * 2 + 1]); this.x.push(x); this.z.push(z); this.s.push(this.len + w.at[k]); this.e.push(w); this.es.push(w.at[k]); if (k === w.at.length - 1) this.len += w.len; } }
  private seg(k: number) { return this.e[k] === this.e[k + 1]; }
  nearest(x: number, z: number) { let best = 1e9, r = { s: 0, y: 0, gl: 0, gr: 0, x: 0, z: 0, d: 0 }; for (let k = 0; k < this.x.length - 1; k++) { if (!this.seg(k)) continue; const dx = this.x[k + 1] - this.x[k], dz = this.z[k + 1] - this.z[k], L = dx * dx + dz * dz || 1, t = Math.min(1, Math.max(0, ((x - this.x[k]) * dx + (z - this.z[k]) * dz) / L)), px = this.x[k] + dx * t, pz = this.z[k] + dz * t, d = Math.hypot(x - px, z - pz); if (d < best) { best = d; const w = this.e[k], q = this.es[k] + (this.es[k + 1] - this.es[k]) * t; r = { s: this.s[k] + (this.s[k + 1] - this.s[k]) * t, y: level(w, q), gl: lerpAt(w.gl, q / w.len), gr: lerpAt(w.gr, q / w.len), x: px, z: pz, d }; } } return r; }
  along(s: number) { let k = 0; while (k < this.s.length - 2 && this.s[k + 1] < s) k++; if (!this.seg(k)) k++; const f = Math.min(1, Math.max(0, (s - this.s[k]) / (this.s[k + 1] - this.s[k] || 1))); return [this.x[k] + (this.x[k + 1] - this.x[k]) * f, this.z[k] + (this.z[k + 1] - this.z[k]) * f] as const; }
}
/** The two carriageways of the Golden Gate Bridge as chains, southbound turned round. */
export function golden(ways: Way[]) {
  const g = ways.filter(w => w.name === 'Golden Gate Bridge'), ends = new Set(g.filter(w => w.deck).flatMap(w => [w.a, w.b])), use = g.filter(w => w.deck || ends.has(w.a) && ends.has(w.b)), order = (l: Way[]) => { const o: Way[] = [], left = [...l]; let c = left.find(w => !left.some(q => q.b === w.a)); while (c) { o.push(c); left.splice(left.indexOf(c), 1); c = left.find(w => w.a === o[o.length - 1].b); } return o; };
  for (const w of use) if (!w.deck) { const p = use.find(q => q.b === w.a), n = use.find(q => q.a === w.b); w.ys = new Float32Array([p ? p.ys[p.ys.length - 1] : 70, n ? n.ys[0] : 70]); }
  const north = use.filter(w => w.pts[w.pts.length - 1] < w.pts[1]), south = use.filter(w => !north.includes(w)); return { nb: new Chain(order(north)), sb: new Chain(order(south)) };
}
/** Cross sections every 7.62 m from the toll plaza to Marin; straight between the bends, on the bridge's own axis. */
export function stations(ways: Way[]) {
  const { nb, sb } = golden(ways), P = GG.panel, S: Station[] = [], k0 = Math.ceil(-480 / P), k1 = Math.floor(1850 / P), sA = nb.nearest(4.6, -k0 * P).s, sB = nb.nearest(4.3, -k1 * P).s;
  const bend = (s: number) => { const a = nb.along(s), b = sb.nearest(a[0], a[1]), l = Math.hypot(a[0] - b.x, a[1] - b.z) || 1, rx = (a[0] - b.x) / l, rz = (a[1] - b.z) / l, h = nb.nearest(a[0], a[1]), x = a[0] - rx * 4.65, z = a[1] - rz * 4.65; S.push({ x, z, rx, rz, ye: h.y, yw: b.y, s: 0, u: -z, ge: h.gr, gw: b.gr } as any); };
  const n0 = Math.ceil(sA / P), n1 = Math.ceil((nb.len - sB) / P); for (let k = 0; k < n0; k++) bend(sA * k / n0);
  for (let k = k0; k <= k1; k++) { const e = nb.nearest(4.6, -k * P), w = sb.nearest(-4.6, -k * P); S.push({ x: 0, z: -k * P, rx: 1, rz: 0, ye: e.y, yw: w.y, s: 0, u: k * P, ge: e.gr, gw: w.gr } as any); }
  for (let k = 1; k <= n1; k++) bend(sB + (nb.len - sB) * k / n1);
  // even out the directions in the bends
  for (let r = 0; r < 3; r++) { const o = S.map(q => [q.rx, q.rz]); S.forEach((q, k) => { if (q.u > k0 * P + 8 && q.u < k1 * P - 8 && q.x === 0) return; const a = o[Math.max(k - 1, 0)], b = o[Math.min(k + 1, S.length - 1)], x = a[0] + o[k][0] * 2 + b[0], z = a[1] + o[k][1] * 2 + b[1], l = Math.hypot(x, z); q.rx = x / l; q.rz = z / l; }); }
  let s = 0; S.forEach((q, k) => { if (k) s += Math.hypot(q.x - S[k - 1].x, q.z - S[k - 1].z); q.s = s; }); const s0 = S.find(q => q.x === 0 && Math.abs(q.u) < .01)!.s; for (const q of S) q.s -= s0; return S;
}
