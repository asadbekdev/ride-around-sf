/** The line of the old streetcars as one closed ring: 17th and Castro, down Market Street, along the Embarcadero to Fisherman's Wharf and back. Where the track lies and how high, stops, signals, how fast one may go, and the timetable. No three.js in here.
 *  `s` is always the place of a car's MIDDLE, in metres round the ring (0..n). Track and stops come from public/streetcar/line.json (tools/streetcar/track.py), crossings and signals from the street graph at start, so nothing goes stale when the city is rebuilt. */
import type { Graph } from '../../core/graph';
const { abs, atan2, floor, hypot, max, min, PI, round, sin, sqrt } = Math;
/** Starting and stopping in m/s², seconds between two cars, half a car and the half that sticks out for the timetable. */
export const START = .95, SLOW = 1.05, GAP = 118, HALF = 7.1;
/** nose: where the front of the car stops. side: metres from the middle of the track to where people wait, on the right. */
export interface Stop { s: number; name: string; island: boolean; side: number; wait: number }
/** A crossing. line: where the nose waits; ctl 1 stop signs, 2 signals. */
export interface Gate { s: number; line: number; out: number; node: number; edge: number; ctl: number }
export interface Land { height(x: number, z: number): number; /** Height a wheel stands at, or null while the land is not loaded. */ ground(x: number, z: number): number | null }
export const P = { x: 0, y: 0, z: 0, dx: 0, dz: 1, tilt: 0 };
export class Track {
  n: number; x: Float32Array; z: Float32Array; y: Float32Array; private raw: Float32Array; private tilt: Float32Array; /** Speed limit for a car whose middle is here. */ vm: Float32Array; stops: Stop[]; gates: Gate[] = []; /** Stretches a..b for one car's middle that shut out c..d for all others. */ zones: number[][];
  /** Timetable: second at which the middle comes to metre i, and how long it stands there. */ T: Float32Array; W: Float32Array; loop = 0; cars = 0; private tiles = new Map<string, [number, number][]>(); private nextStop!: Int16Array; private nextGate!: Int16Array;
  constructor(data: { pts: number[]; stops: [number, string, number, number, number][]; zones: number[][] }) {
    const p = data.pts, m = p.length / 2, at = new Float64Array(m + 1); for (let i = 1; i <= m; i++) { const j = i % m; at[i] = at[i - 1] + hypot(p[j * 2] - p[i * 2 - 2], p[j * 2 + 1] - p[i * 2 - 1]); } const len = at[m], n = this.n = round(len), k = n / len; this.x = new Float32Array(n); this.z = new Float32Array(n); this.y = new Float32Array(n); this.raw = new Float32Array(n); this.tilt = new Float32Array(n); this.vm = new Float32Array(n); this.T = new Float32Array(n + 1); this.W = new Float32Array(n);
    // the map's corners, rounded a little
    let q = 0; const X = new Float64Array(n * 2), Z = new Float64Array(n * 2); for (let i = 0; i < n * 2; i++) { const s = i / 2 / k; while (at[q + 1] < s) q++; const f = (s - at[q]) / (at[q + 1] - at[q]), j = (q + 1) % m; X[i] = p[q * 2] + (p[j * 2] - p[q * 2]) * f; Z[i] = p[q * 2 + 1] + (p[j * 2 + 1] - p[q * 2 + 1]) * f; }
    let sum = 0; const w: number[] = []; for (let i = -6; i <= 6; i++) { const v = Math.exp(-((i / 2.6) ** 2) / 2); w.push(v); sum += v; } for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let j = 0; j < 13; j++) { const o = (i * 2 + j - 6 + n * 2) % (n * 2); a += X[o] * w[j]; b += Z[o] * w[j]; } this.x[i] = a / sum; this.z[i] = b / sum; }
    this.stops = data.stops.map(([s, name, island, side], i) => { const h = sin(i * 12.9898 + 4.1) * 43758.5453; return { s: s * k, name, island: !!island, side: max(1.9, side), wait: 11 + (h - floor(h)) * 6 }; }); this.zones = data.zones ?? [];
    let a = 0, key = ''; for (let i = 0; i <= n; i++) { const t = i < n ? `${floor(this.x[i] / 256)}_${floor(this.z[i] / 256)}` : ''; if (t !== key) { if (key) { const l = this.tiles.get(key) ?? []; l.push([a, i - 1]); this.tiles.set(key, l); } key = t; a = i; } }
  }
  /** The slow part, a few milliseconds at a time: somebody may be riding meanwhile. */
  static async make(data: any, g: Graph, land: Land, rest = () => new Promise<void>(r => setTimeout(r, 30))) {
    const t = new Track(data); await rest(); for (let i = 0; i < t.n; i += 2100) { t.limit(g, i, min(t.n, i + 2100)); await rest(); } t.corners(); await rest(); await t.crossings(g, rest); await rest(); t.nextStop = t.index(t.stops.map(s => s.s)); t.nextGate = t.index(t.gates.map(q => q.line)); t.plan(); await rest(); for (let i = 0; i < t.n; i += 1500) { t.rise(land, i, min(t.n, i + 1500) - 1); if (i % 4500 === 0) await rest(); } t.rise(land, 0, 4); return t;
  }
  /** Any number to 0..n. */ on(s: number) { const n = this.n; s %= n; return s < 0 ? s + n : s; }
  /** Metres from a forward to b, 0..n; and the nearer way round, +-. */ ahead(a: number, b: number) { return this.on(b - a); } off(a: number, b: number) { const d = this.on(b - a); return d > this.n / 2 ? d - this.n : d; }
  private index(at: number[]) { const n = this.n, r = new Int16Array(n); let k = 0; for (let i = 0; i < n; i++) { while (k < at.length && at[k] < i) k++; r[i] = k % max(1, at.length); } return r; }
  /** First stop (gate) whose place is at or behind metre s. */ stopAt(s: number) { return this.nextStop[floor(this.on(s))]; } gateAt(s: number) { return this.nextGate[floor(this.on(s))]; }
  /** Place, height and direction at metre s -> P. */
  at(s: number) { s = this.on(s); const n = this.n, i = min(floor(s), n - 1), j = (i + 1) % n, f = s - i, x0 = this.x[i], z0 = this.z[i], dx = this.x[j] - x0, dz = this.z[j] - z0, l = hypot(dx, dz) || 1; P.x = x0 + dx * f; P.z = z0 + dz * f; P.y = this.y[i] + (this.y[j] - this.y[i]) * f; P.dx = dx / l; P.dz = dz / l; P.tilt = this.tilt[i] + (this.tilt[j] - this.tilt[i]) * f; return P; }
  /** Reads the heights of metres a..b again (when their land has come). */
  rise(l: Land, a = 0, b = this.n - 1) {
    const n = this.n, r = this.raw; for (let i = a; i <= b; i++) { const j = (i + 1) % n, dx = this.x[j] - this.x[i], dz = this.z[j] - this.z[i], x = this.x[i], z = this.z[i]; r[i] = l.ground(x, z) ?? l.height(x, z); this.tilt[i] = (l.height(x + dz * .72, z - dx * .72) - l.height(x - dz * .72, z + dx * .72)) / 1.44; }
    for (let i = a - 3; i <= b + 3; i++) { let s = 0, w = 0; for (let k = -3; k <= 3; k++) { const q = 4 - abs(k); s += r[(i + k + n) % n] * q; w += q; } this.y[(i + n) % n] = s / w; }
  }
  tile(i: number, j: number, land: Land) { const l = this.tiles.get(`${i}_${j}`); if (l) for (const [a, b] of l) this.rise(land, a, b); }
  /** Market Street 20 miles an hour, the Embarcadero 24, by the Wharf 15, and slowly round the corners as long as any part of the car is in one. */
  private now = 6.7;
  private limit(g: Graph, a: number, b: number) { for (let i = a; i < b; i++) { if (i % 16 === 0) { const j = (i + 1) % this.n, dx = this.x[j] - this.x[i], dz = this.z[j] - this.z[i], q = g.nearest(this.x[i], this.z[i], 26, e => { if (e.tunnel || !e.name) return false; const a = g.along(e, e.len / 2); return abs(a.dx * dx + a.dz * dz) > .85; }), name = q?.edge.name ?? ''; this.now = /^The Embarcadero/.test(name) ? 10.7 : /^Market/.test(name) ? 8.9 : 6.7; } this.vm[i] = this.now; } }
  private corners() {
    const n = this.n, v = this.vm, c = new Float32Array(n).fill(99); for (let i = 0; i < n; i++) { const a = (i - 4 + n) % n, b = (i + 4) % n, ax = this.x[i] - this.x[a], az = this.z[i] - this.z[a], bx = this.x[b] - this.x[i], bz = this.z[b] - this.z[i], t = abs(atan2(bx * az - bz * ax, bx * ax + bz * az)); if (t > .035) c[i] = max(2.6, sqrt(.85 * 4 / t)); }
    for (let i = 0; i < n; i++) if (c[i] < 99) for (let k = -6; k <= 6; k++) { const j = (i + k + n) % n; v[j] = min(v[j], c[i]); }
  }
  /** Which crossings it passes: every node with signals or stop signs beside the track, those close together taken as one. A stop right behind the line where one waits for the light moves back to that line. */
  private async crossings(g: Graph, rest: () => Promise<void>) {
    const n = this.n, seen = new Map<number, number>(), found: Gate[] = []; for (let i = 0; i < n; i += 8) for (const k of g.around(this.x[i], this.z[i])) { const e = g.edges[k]; if (e.tunnel) continue; for (const q of [e.a, e.b]) if (g.ctl[q] && hypot(g.nx[q] - this.x[i], g.nz[q] - this.z[i]) < 30) { const key = q * 64 + floor(i / 400); if (!seen.has(key)) seen.set(key, i); } }
    let turn = 0; for (const [key, i0] of seen) { if (++turn % 60 === 0) await rest();
      const q = floor(key / 64); let best = 1e9, s = i0; for (let i = i0 - 45; i < i0 + 45; i++) { const j = (i + n) % n, d = hypot(this.x[j] - g.nx[q], this.z[j] - g.nz[q]); if (d < best) { best = d; s = j; } } if (best > (g.ctl[q] === 2 ? 22 : 9) || found.some(o => o.node === q && abs(this.off(o.s, s)) < 40)) continue;
      // the street one comes along, seen from the crossing: straight back; the one ahead will do
      this.at(s); const dx = P.dx, dz = P.dz; let edge = -1, w = -.8, setback = 0; for (const k of g.out[q]) { const e = g.edges[k], a = g.along(e, e.a === q ? min(9, e.len) : max(0, e.len - 9)), x = a.x - g.nx[q], z = a.z - g.nz[q], l = hypot(x, z) || 1, c = (x * dx + z * dz) / l, sb = e.a === q ? e.sa : e.sb; if (c < w) { w = c; edge = k; setback = sb; } } if (edge < 0) for (const k of g.out[q]) { const e = g.edges[k], a = g.along(e, e.a === q ? min(9, e.len) : max(0, e.len - 9)), c = ((a.x - g.nx[q]) * dx + (a.z - g.nz[q]) * dz) / (hypot(a.x - g.nx[q], a.z - g.nz[q]) || 1); if (c > .8) { edge = k; setback = e.a === q ? e.sa : e.sb; } } if (edge < 0) continue;
      const line = s - max(setback, 3) - 4.4; for (const t of this.stops) { const d = this.off(line, t.s); if (d > -.4 && d < 11 && this.off(t.s, s) > 0) t.s = this.on(line - .4); } found.push({ s, line, out: s + max(setback, 3) + 3.4, node: q, edge, ctl: g.ctl[q] });
    }
    found.sort((a, b) => a.s - b.s); const l = this.gates; for (const q of found) { const o = l[l.length - 1]; if (o && q.s - o.s < 34) { o.out = max(o.out, q.out); if (q.ctl > o.ctl) { o.ctl = q.ctl; o.node = q.node; o.edge = q.edge; } } else l.push(q); } for (const q of l) q.line = this.on(q.line);
    l.sort((a, b) => a.line - b.line);
  }
  /** Works out the timetable: a whole number of cars, evenly spread; what is left over is spent waiting at both ends of the line. */
  private plan() {
    const n = this.n, v = Float32Array.from(this.vm), { W, T } = this, stand = (i: number) => round(this.on(this.stops[i].s - HALF)) % n; this.stops.forEach((s, i) => { v[stand(i)] = 0; W[stand(i)] = s.wait + 3; }); for (const q of this.gates) if (q.ctl === 2) { const i = floor(this.on(q.line - HALF - 1)); let near = false; for (let k = -14; k <= 14; k++) if (W[(i + k + n) % n] > 10) near = true; W[i] += near ? 6 : 9; } else v[floor(this.on(q.line - HALF))] = 1.5;
    for (let r = 0; r < 2; r++) { for (let i = 0; i < n; i++) v[(i + 1) % n] = min(v[(i + 1) % n], sqrt(v[i] ** 2 + 2 * START)); for (let i = n - 1; i >= 0; i--) v[i] = min(v[i], sqrt(v[(i + 1) % n] ** 2 + 2 * SLOW)); }
    const sum = () => { T[0] = 0; for (let i = 0; i < n; i++) T[i + 1] = T[i] + W[i] + 2 / max(.3, v[i] + v[(i + 1) % n]); return T[n]; }; const base = sum(); this.cars = Math.ceil(base / GAP); const spare = this.cars * GAP - base, far = this.stops.findIndex(s => /Jones/.test(s.name)); W[stand(0)] += spare / 2; W[stand(max(0, far))] += spare / 2; this.loop = sum();
  }
  /** Where the timetable has a car t seconds after it passed metre 0. */
  when(t: number) { const T = this.T; let a = 0, b = this.n; while (b - a > 1) { const m = a + b >> 1; if (T[m] <= t) a = m; else b = m; } const u = t - T[a] - this.W[a]; return u <= 0 ? a : a + min(.999, u / (T[b] - T[a] - this.W[a])); }
  /** The second of the timetable that belongs to a place. */
  clock(s: number) { s = this.on(s); const i = min(floor(s), this.n - 1), f = s - i; return f <= .001 ? this.T[i] : this.T[i] + this.W[i] + (this.T[i + 1] - this.T[i] - this.W[i]) * f; }
}
