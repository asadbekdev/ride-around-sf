/** The three cable car lines: where the tracks lie, how high, where cars stop, which crossings they pass, and the timetable. No three.js in here.
 *  A line is a loop of two legs (out and back). `s` is always the place of a car's MIDDLE, in metres along its leg. The tracks come from public/cablecar/lines.json (tools/cablecar/track.py),
 *  crossings and signals from the street graph at start, so nothing here goes stale when the city is rebuilt. */
import type { Edge, Graph } from '../../core/graph';
const { abs, atan2, ceil, cos, floor, hypot, max, min, round, sin, sqrt } = Math;
/** 9.5 miles an hour: the cable under the street never runs faster. Powers of starting and stopping in m/s². */
export const ROPE = 4.247, START = .75, SLOW = .8, TURN = 27;
export const TYPES = [{ name: 'powell', len: 8.4, wide: 2.44, truck: 2.02 }, { name: 'california', len: 9.22, wide: 2.44, truck: 2.55 }];
/** Seconds between two cars of the Powell lines (each), and on California Street; how many cars at most. */
export const GAP = [212, 212, 166];
export interface Stop { s: number; wait: number; name: string; far: boolean }
/** A crossing. line: where the nose waits; out: where the crossing ends; both along the leg. ctl 1 stop signs, 2 signals. */
export interface Gate { s: number; line: number; out: number; node: number; edge: number; ctl: number }
/** A place where only one car, or cars of one group, may be at a time. */
export class Zone { by: number[] = []; group = -1; constructor(public name: string) {} free(id: number, group: number) { return !this.by.length || this.by.includes(id) || group >= 0 && this.group === group; } take(id: number, group: number) { if (!this.by.includes(id)) this.by.push(id); this.group = group; } leave(id: number) { const k = this.by.indexOf(id); if (k >= 0) this.by.splice(k, 1); } }
export interface Part { zone: Zone; a: number; b: number; group: number }
export interface Land { height(x: number, z: number): number; /** The height a wheel stands at, or null while the land is not loaded. */ ground(x: number, z: number): number | null }
export const P = { x: 0, y: 0, z: 0, dx: 0, dz: 1, tilt: 0 };
export class Leg {
  n: number; len: number; x: Float32Array; z: Float32Array; y: Float32Array; /** Side slope (left minus right, per metre). */ tilt: Float32Array; private raw: Float32Array; vm: Float32Array; stops: Stop[] = []; gates: Gate[] = []; parts: Part[] = []; from = 0; to = 0;
  /** Timetable: second at which the middle arrives at metre i, and how long it stands there. */ T!: Float32Array; W!: Float32Array; time = 0; off = 0;
  constructor(pts: number[], public type: number, public line: number, public k: number) {
    const m = pts.length / 2, at = new Float64Array(m); for (let i = 1; i < m; i++) at[i] = at[i - 1] + hypot(pts[i * 2] - pts[i * 2 - 2], pts[i * 2 + 1] - pts[i * 2 - 1]); this.len = at[m - 1]; const n = this.n = floor(this.len) + 1; this.to = this.len; this.x = new Float32Array(n); this.z = new Float32Array(n); this.y = new Float32Array(n); this.raw = new Float32Array(n); this.tilt = new Float32Array(n); this.vm = new Float32Array(n).fill(ROPE);
    // the map's corners, rounded a little: a car's trucks do not turn on the spot
    let q = 0; const put = (s: number, w: number, i: number) => { while (q < m - 2 && at[q + 1] < s) q++; while (q > 0 && at[q] > s) q--; const f = (s - at[q]) / (at[q + 1] - at[q] || 1); this.x[i] += (pts[q * 2] + (pts[q * 2 + 2] - pts[q * 2]) * f) * w; this.z[i] += (pts[q * 2 + 1] + (pts[q * 2 + 3] - pts[q * 2 + 1]) * f) * w; };
    const W = [.06, .12, .2, .24, .2, .12, .06]; for (let i = 0; i < n; i++) for (let k = 0; k < 7; k++) put(i + (k - 3) * .55, W[k], i);
    for (let i = 3; i < n - 3; i++) { let t = atan2(this.x[i + 3] - this.x[i], this.z[i + 3] - this.z[i]) - atan2(this.x[i] - this.x[i - 3], this.z[i] - this.z[i - 3]); if (t > Math.PI) t -= 2 * Math.PI; if (t < -Math.PI) t += 2 * Math.PI; if (abs(t) > .05) this.vm[i] = min(ROPE, max(2.5, sqrt(1.15 * 3 / abs(t)))); }
  }
  /** Height of the bridge under a metre of track, where there is one (Hyde Street over Broadway), and from where to where. */
  lid: Float32Array | null = null; over: [number, number][] = [];
  cover(g: Graph, spans: Graph['edges']) { for (const e of spans) { const mx = (e.pts[0] + e.pts[e.pts.length - 2]) / 2, mz = (e.pts[1] + e.pts[e.pts.length - 1]) / 2; let a = -1, b = -1; for (let i = 0; i < this.n; i++) { if (hypot(this.x[i] - mx, this.z[i] - mz) > e.len / 2 + 8) continue; const d = g.deck(this.x[i], this.z[i], 1e3); if (!d) continue; (this.lid ??= new Float32Array(this.n).fill(-1e9))[i] = d.y; if (a < 0) a = i; b = i; } if (a >= 0) this.over.push([a, b]); } }
  /** Reads the heights of metres a..b again (when their land has come). */
  rise(l: Land, a = 0, b = this.n - 1) {
    const r = this.raw, y = this.y; for (let i = a; i <= b; i++) { const j = min(i, this.n - 2), dx = this.x[j + 1] - this.x[j], dz = this.z[j + 1] - this.z[j], x = this.x[i], z = this.z[i], g = l.ground(x, z), lid = this.lid?.[i] ?? -1e9; r[i] = max(lid, g ?? l.height(x, z)); this.tilt[i] = lid > -1e8 ? 0 : (l.height(x + dz * .53, z - dx * .53) - l.height(x - dz * .53, z + dx * .53)) / 1.06; }
    for (let i = max(0, a - 2), e = min(this.n - 1, b + 2); i <= e; i++) { let s = 0, w = 0; for (let k = -2; k <= 2; k++) { const j = i + k; if (j < 0 || j >= this.n) continue; const q = 3 - abs(k); s += r[j] * q; w += q; } y[i] = s / w; }
  }
  /** Place, height and direction at metre s -> P. Goes straight on beyond both ends. */
  at(s: number) { const i = min(max(floor(s), 0), this.n - 2), f = s - i, x0 = this.x[i], z0 = this.z[i], dx = this.x[i + 1] - x0, dz = this.z[i + 1] - z0, l = hypot(dx, dz) || 1, g = min(max(f, 0), 1); P.x = x0 + dx * f; P.z = z0 + dz * f; P.y = this.y[i] + (this.y[i + 1] - this.y[i]) * g; P.dx = dx / l; P.dz = dz / l; P.tilt = this.tilt[i] + (this.tilt[i + 1] - this.tilt[i]) * g; return P; }
  /** How steep it is over the length of a car standing at s. */
  grade(s: number) { const a = min(max(s - 3, 0), this.n - 1) | 0, b = min(max(s + 3, 0), this.n - 1) | 0; return (this.y[b] - this.y[a]) / max(1, b - a); }
  /** Which crossings it passes: walks along the leg and notes where the street's edge changes. */
  crossings(g: Graph) {
    let last: Edge | null = null, up = 1, was = -99; const node = (n: number, e0: Edge, d0: number, e1: Edge, d1: number, s: number) => {
      if (!g.ctl[n]) return; let best = 1e9, at = s; for (let i = max(0, floor(s) - 40); i < min(this.n, s + 40); i++) { const d = hypot(this.x[i] - g.nx[n], this.z[i] - g.nz[n]); if (d < best) { best = d; at = i; } } if (best > 12 || at - was < 5 && this.gates.length) return; was = at;
      this.gates.push({ s: at, line: at - max(d0 > 0 ? e0.sb : e0.sa, 3) - 4.9, out: at + max(d1 > 0 ? e1.sa : e1.sb, 3) + 3.4, node: n, edge: e0.id, ctl: g.ctl[n] }); };
    for (let s = 1; s < this.n - 1; s += 4) {
      const p = this.at(s), px = p.x, pz = p.z, dx = p.dx, dz = p.dz, q = g.nearest(px, pz, 9, e => { if (e.rail !== 2 || e.tunnel) return false; const w = g.along(e, e.len / 2); return abs(w.dx * dx + w.dz * dz) > .8 || e.len < 14; }); if (!q || q.edge === last) { if (q) up = q.dx * dx + q.dz * dz > 0 ? 1 : -1; continue; }
      const d = q.dx * dx + q.dz * dz > 0 ? 1 : -1, e = q.edge; if (last) { const n = up > 0 ? last.b : last.a, m = d > 0 ? e.a : e.b; node(n, last, up, e, d, s); if (m !== n && g.ctl[m]) node(m, last, up, e, d, s); } last = e; up = d;
    }
    this.gates.sort((a, b) => a.s - b.s); for (let i = 1; i < this.gates.length; i++) { const a = this.gates[i - 1], b = this.gates[i]; if (b.line < a.out - 1) { a.out = max(a.out, b.out); a.ctl = max(a.ctl, b.ctl); this.gates.splice(i--, 1); } }
  }
  /** Where exactly a car stands: before a crossing or right behind it, whichever is nearer to the surveyed place, and rather where it is flat. Never in the crossing. */
  settle(list: [number, string][]) {
    const half = TYPES[this.type].len / 2; list.forEach(([s0, name], k) => {
      let s = s0, far = false; const end = k === 0 || k === list.length - 1; if (!end) for (let i = 0; i < this.gates.length; i++) { const g = this.gates[i]; let j = i, e = g; while (j + 1 < this.gates.length && this.gates[j + 1].line - e.out < half * 2 + 1) e = this.gates[++j]; const at = (g.s + e.s) / 2; i = j; if (abs(at - s0) > 32 + (e.s - g.s) / 2) continue; const a = g.line - half - .2, b = e.out + half + .4, ca = abs(a - s0) + abs(this.grade(a)) * 90, cb = abs(b - s0) + abs(this.grade(b)) * 90; far = cb < ca; s = far ? b : a; break; }
      const h = sin(s0 * 12.9898 + this.k * 78.233 + this.line * 3.7) * 43758.5453; if (this.stops.length && s - this.stops[this.stops.length - 1].s < 24) return; this.stops.push({ s: round(s), wait: end ? 14 : 6.5 + (h - floor(h)) * 6, name, far }); });
  }
  /** Works out the timetable of this leg. */
  plan() {
    const n = this.n, v = new Float32Array(n), W = this.W = new Float32Array(n), T = this.T = new Float32Array(n), a = round(this.from), b = min(n - 1, round(this.to)); for (let i = 0; i < n; i++) v[i] = this.vm[i]; v[a] = v[b] = 0; for (const s of this.stops) { v[s.s] = 0; W[s.s] = s.wait; } for (const g of this.gates) if (g.ctl === 2) { const i = max(0, floor(g.line - 4)); if (i > a && !this.stops.some(s => abs(s.s - i) < 9)) W[i] += 5; }
    for (let i = a + 1; i < n; i++) v[i] = min(v[i], sqrt(v[i - 1] ** 2 + 2 * START)); for (let i = b - 1; i >= 0; i--) v[i] = min(v[i], sqrt(v[i + 1] ** 2 + 2 * SLOW)); T[a] = 0; for (let i = a + 1; i < n; i++) T[i] = T[i - 1] + W[i - 1] + 2 / max(.3, v[i] + v[i - 1]); this.time = T[b] + W[b];
  }
  /** Where the timetable has a car t seconds after it left the start of the leg. */
  when(t: number) { const T = this.T; let a = round(this.from), b = min(this.n - 1, round(this.to)); if (t >= T[b]) return b; while (b - a > 1) { const m = a + b >> 1; if (T[m] <= t) a = m; else b = m; } const u = t - T[a] - this.W[a]; return u <= 0 ? a : a + u / (T[b] - T[a] - this.W[a]); }
  /** The second of the timetable that belongs to a place. */
  clock(s: number) { const i = min(max(floor(s), 0), this.n - 2), f = s - i; return f <= .001 ? this.T[i] : this.T[i] + this.W[i] + (this.T[i + 1] - this.T[i] - this.W[i]) * f; }
}
export class Line { legs: Leg[] = []; loop = 0; cars = 0; constructor(public name: string, public type: number) {} }
/** A turntable: middle, radius, height of its deck, how far the brick reaches, and the legs that end on it (1) or start from it (0). */
export class Table {
  y = 0; legs: [Leg, 0 | 1][] = []; wide: number; constructor(public name: string, public x: number, public z: number, public r: number) { this.wide = name === 'beach' ? 9.5 : name === 'market' ? 6 : 5.4; }
  settle(land: Land) { let y = -1e9; for (let k = 0; k < 60; k++) { const a = k * .3142, r = this.r * (1.05 - floor(k / 20) * .33); y = max(y, land.ground(this.x + cos(a) * r, this.z + sin(a) * r) ?? land.height(this.x, this.z)); } this.y = y + .045; for (const [l, end] of this.legs) { const m = l.n - 1, a = end ? m - 16 : 0, b = end ? m : 16; l.rise(land, a, b); for (let i = a; i <= b; i++) { const d = hypot(l.x[i] - this.x, l.z[i] - this.z); l.y[i] = this.level(land, l.x[i], l.z[i], d, l.y[i]); if (d < this.r + 1) l.tilt[i] = 0; } } }
  /** Height of the paving at a distance d from the middle: the disc's at its rim, the ground's further out. */
  level(land: Land, x: number, z: number, d: number, own?: number) { const t = min(1, max(0, (d - this.r - .1) / (this.wide - this.r - .1))), g = own ?? (land.ground(x, z) ?? land.height(x, z)) + .03; return this.y + (g - this.y) * t * t * (3 - 2 * t); }
}
export class Lines {
  lines: Line[] = []; zones: Zone[] = []; tables: Table[] = []; legs: Leg[] = []; private tiles = new Map<string, [Leg, number, number][]>();
  constructor(data: any, g: Graph, land: Land) {
    const spans = g.edges.filter(e => e.rail === 2 && e.bridge);
    data.lines.forEach((l: any, i: number) => { const type = l.name === 'california' ? 1 : 0, line = new Line(l.name, type); this.lines.push(line); l.legs.forEach((q: any, k: number) => { const leg = new Leg(q.pts, type, i, k); line.legs.push(leg); this.legs.push(leg); leg.cover(g, spans); leg.rise(land); leg.crossings(g); leg.settle(q.stops); if (type) { leg.from = leg.stops[0].s; leg.to = leg.stops[leg.stops.length - 1].s; } }); });
    for (const [name, parts] of data.zones) { const z = new Zone(name); this.zones.push(z); for (const [i, k, a, b, group] of parts) this.lines[i].legs[k].parts.push({ zone: z, a, b, group }); } for (const l of this.legs) l.parts.sort((a, b) => a.a - b.a); for (const [name, [x, z, r]] of Object.entries<any>(data.tables)) { const t = new Table(name, x, z, r); this.tables.push(t); for (const l of this.legs) for (const e of [0, 1] as const) { const i = e ? l.n - 1 : 0; if (hypot(l.x[i] - x, l.z[i] - z) < 1.5) t.legs.push([l, e]); } t.settle(land); }
    // the timetable: every loop is a whole number of gaps, so the two Powell lines share their street evenly; what is left over is spent waiting at the outer end
    this.lines.forEach((l, i) => { const [a, b] = l.legs, gap = GAP[i], rest = l.type ? 0 : TURN; a.stops[0].wait = 48; b.stops[0].wait = 40; a.plan(); b.plan(); const base = a.time + b.time + rest * 2; l.cars = ceil(base / gap - .12); l.loop = l.cars * gap; b.stops[0].wait = max(18, b.stops[0].wait + l.loop - base); b.plan(); l.loop = a.time + b.time + rest * 2; a.off = 0; b.off = a.time + rest; });
    for (const l of this.legs) { let a = 0, key = ''; for (let i = 0; i <= l.n; i++) { const k = i < l.n ? `${floor(l.x[i] / 256)}_${floor(l.z[i] / 256)}` : ''; if (k !== key) { if (key) { const q = this.tiles.get(key) ?? []; q.push([l, a, i - 1]); this.tiles.set(key, q); } key = k; a = i; } } }
  }
  /** The land of a tile has come: put the tracks on it. */
  tile(i: number, j: number, land: Land) { const l = this.tiles.get(`${i}_${j}`); if (l) for (const [leg, a, b] of l) leg.rise(land, a, b); for (const t of this.tables) if (t.x + 17 > i * 256 && t.x - 17 < i * 256 + 256 && t.z + 17 > j * 256 && t.z - 17 < j * 256 + 256) t.settle(land); }
}
