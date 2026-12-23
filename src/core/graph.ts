/** The streets as a graph: names, widths, crossings, bridges. Used for street names, the map, traffic, the robot. */
import { loadPacked } from './pack';
export interface Edge { id: number; a: number; b: number; pts: Float32Array; at: Float32Array; len: number; name: string; cls: string; oneway: boolean; bridge: boolean; tunnel: boolean; bike: 0 | 1 | 2; rail: 0 | 1 | 2; ride: boolean; lanes: number; wl: number; wr: number; walk: number; sa: number; sb: number; ya: number; yb: number; /** Decks: heights at equal steps from a to b. */ ys?: Float32Array; /** Decks: height of the street SLAB metres beyond a and b, where one goes on; else NaN. */ slab?: [number, number] }
export const SLAB = 4.2;
export interface Spot { edge: Edge; s: number; side: number; dist: number; x: number; z: number; dx: number; dz: number }
/** Valencia Street from 15th to 23rd: the bicycle lane runs along the kerb, behind a buffer with posts and the parked cars (pipeline/x_valencia.py, which also puts the street's line in the middle). */
export const kerbside = (e: Edge) => e.name === 'Valencia Street' && e.bike === 2 && e.pts[1] > 380 && e.pts[e.pts.length - 1] < 1812 && Math.abs(e.wl - e.wr) < .35 && e.wl > 7;
const hit: Edge[] = new Array(12), high = new Float64Array(12), share = new Float64Array(12);
export class Graph {
  edges: Edge[] = []; nx!: Float32Array; nz!: Float32Array; ctl!: Uint8Array; out: number[][] = []; private grid = new Map<number, number[]>(); private hood!: Uint8Array; private hm!: number[]; private hn!: string[];
  static async load(url: string) {
    const decks = loadPacked(new URL('../bridges/bridges.bin', new URL(url, document.baseURI)).href).catch(() => null), g = new Graph(), { meta, a } = await loadPacked(url), [nn, ne] = meta.counts; g.nx = new Float32Array(nn); g.nz = new Float32Array(nn); for (let k = 0; k < nn; k++) { g.nx[k] = a.n_pos[k * 2] / 10; g.nz[k] = a.n_pos[k * 2 + 1] / 10; g.out.push([]); } g.ctl = a.n_ctl; let o = 0;
    for (let k = 0; k < ne; k++) {
      const n = a.e_n[k], pts = new Float32Array(n * 2), at = new Float32Array(n), f = a.e_flag[k]; for (let q = 0; q < n * 2; q++) pts[q] = a.e_pts[o + q] / 10; o += n * 2; for (let q = 1; q < n; q++) at[q] = at[q - 1] + Math.hypot(pts[q * 2] - pts[q * 2 - 2], pts[q * 2 + 1] - pts[q * 2 - 1]);
      const e: Edge = { id: k, a: a.e_ab[k * 2], b: a.e_ab[k * 2 + 1], pts, at, len: at[n - 1], name: meta.names[a.e_name[k]], cls: meta.classes[a.e_cls[k]], oneway: !!(f & 1), bridge: !!(f & 2), tunnel: !!(f & 4), bike: (f >> 3 & 3) as any, rail: (f >> 5 & 3) as any, ride: !(f & 128), lanes: a.e_lanes[k], wl: a.e_wl[k] / 10, wr: a.e_wr[k] / 10, walk: a.e_sw[k] / 10, sa: a.e_sa[k] / 10, sb: a.e_sb[k] / 10, ya: a.e_y[k * 2] / 100, yb: a.e_y[k * 2 + 1] / 100 };
      g.edges.push(e); g.out[e.a].push(k); g.out[e.b].push(k);
      for (let q = 0; q < n - 1; q++) { const x0 = pts[q * 2], z0 = pts[q * 2 + 1], x1 = pts[q * 2 + 2], z1 = pts[q * 2 + 3]; for (let i = Math.floor((Math.min(x0, x1) - 20) / 64); i <= Math.floor((Math.max(x0, x1) + 20) / 64); i++) for (let j = Math.floor((Math.min(z0, z1) - 20) / 64); j <= Math.floor((Math.max(z0, z1) + 20) / 64); j++) { const key = (i + 512) * 1024 + j + 512; let l = g.grid.get(key); if (!l) g.grid.set(key, l = []); if (l[l.length - 1] !== k) l.push(k); } }
    }
    g.hood = a.hood; g.hm = meta.hood; g.hn = meta.hoods; const b = await decks;
    if (b && b.meta.edges === ne) { let o = 0; b.a.e_id.forEach((id: number, k: number) => { const e = g.edges[id], n = b.a.e_n[k]; e.ys = Float32Array.from(b.a.y.subarray(o, o + n) as Int16Array, v => v / 100); o += n; e.bridge = true; e.ya = e.ys[0]; e.yb = e.ys[n - 1]; const q = b.a.slab; if (q) e.slab = [q[k * 2], q[k * 2 + 1]].map(v => v < -32000 ? NaN : v / 100) as [number, number]; }); } else console.warn('bridges.bin does not belong to this graph: run pipeline/x_bridges.py'); return g;
  }
  /** Height of a deck s metres along its edge. */
  level(e: Edge, s: number) { const y = e.ys, f = Math.min(Math.max(s / (e.len || 1), 0), 1); if (!y) return e.ya + (e.yb - e.ya) * f; const t = f * (y.length - 1), k = Math.min(t | 0, y.length - 2); return y[k] + (y[k + 1] - y[k]) * (t - k); }
  hoodAt(x: number, z: number) { const [w, d, s, x0, z0] = this.hm, c = Math.floor((x - x0) / s), r = Math.floor((z - z0) / s); return c < 0 || r < 0 || c >= w || r >= d ? '' : this.hn[this.hood[r * w + c]]; }
  /** Edges that pass within about 20 m of a place. */
  around(x: number, z: number): number[] { return this.grid.get((Math.floor(x / 64) + 512) * 1024 + Math.floor(z / 64) + 512) ?? []; }
  /** Point and direction at s metres along an edge. */
  along(e: Edge, s: number) { s = Math.min(Math.max(s, 0), e.len); let k = 0; while (k < e.at.length - 2 && e.at[k + 1] < s) k++; const p = e.pts, l = e.at[k + 1] - e.at[k] || 1, f = (s - e.at[k]) / l, dx = (p[k * 2 + 2] - p[k * 2]) / l, dz = (p[k * 2 + 3] - p[k * 2 + 1]) / l; return { x: p[k * 2] + dx * f * l, z: p[k * 2 + 1] + dz * f * l, dx, dz }; }
  /** Nearest street. side > 0: right of the edge's direction. */
  nearest(x: number, z: number, max = 20, ok: (e: Edge) => boolean = () => true): Spot | null {
    let best: Spot | null = null; for (const k of this.around(x, z)) { const e = this.edges[k]; if (!ok(e)) continue; const p = e.pts;
      for (let q = 0; q < e.at.length - 1; q++) { const ax = p[q * 2], az = p[q * 2 + 1], dx = p[q * 2 + 2] - ax, dz = p[q * 2 + 3] - az, L = Math.hypot(dx, dz) || 1, t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (L * L), 0), 1), px = ax + dx * t, pz = az + dz * t, d = Math.hypot(x - px, z - pz); if (d < (best?.dist ?? max)) best = { edge: e, s: e.at[q] + t * L, side: ((z - az) * dx - (x - ax) * dz) / L, dist: d, x: px, z: pz, dx: dx / L, dz: dz / L }; } }
    return best;
  }
  /** Nearest street to ride on, looked for ever further out (to about 300 m). */
  street(x: number, z: number): Spot | null { let best: Spot | null = null; const ok = (e: Edge) => e.ride && !e.tunnel; for (let r = 0; r <= 4 && !best; r++) for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (const k of this.around(x + i * 64, z + j * 64)) { const e = this.edges[k]; if (!ok(e)) continue; const s = this.on(e, x, z); if (s.dist < (best?.dist ?? 320)) best = s; } return best; }
  /** The point of one street nearest to a place. */
  on(e: Edge, x: number, z: number): Spot { let best: Spot | null = null; const p = e.pts; for (let q = 0; q < e.at.length - 1; q++) { const ax = p[q * 2], az = p[q * 2 + 1], dx = p[q * 2 + 2] - ax, dz = p[q * 2 + 3] - az, L = Math.hypot(dx, dz) || 1, t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (L * L), 0), 1), px = ax + dx * t, pz = az + dz * t, d = Math.hypot(x - px, z - pz); if (!best || d < best.dist) best = { edge: e, s: e.at[q] + t * L, side: ((z - az) * dx - (x - ax) * dz) / L, dist: d, x: px, z: pz, dx: dx / L, dz: dz / L }; } return best!; }
  /** A deck reaches a step beyond its end, or over the first metres of the street that goes on there: how much higher that is than its end. */
  private past(e: Edge, s: Spot, x: number, z: number) { const end = s.s < .01 ? 0 : s.s > e.len - .01 ? 1 : -1; if (end < 0) return 0; const far = (x - s.x) * s.dx + (z - s.z) * s.dz, d = Math.min(3, e.len), q = e.slab ? e.slab[end ? 1 : 0] : NaN; if (q === q) return Math.abs(far) * (q - (end ? e.yb : e.ya)) / SLAB; return far * (end ? this.level(e, e.len) - this.level(e, e.len - d) : this.level(e, d) - this.level(e, 0)) / d; }
  /** Road deck of a bridge under a rider at height y: its height, or null. */
  deck(x: number, z: number, y: number): { y: number; edge: Edge; /** Beyond the end: ground that is higher lies on top. */ past: boolean } | null {
    let r: { y: number; edge: Edge; past: boolean } | null = null, n = 0; for (const k of this.around(x, z)) {
      const e = this.edges[k]; if (!e.bridge) continue; const s = this.on(e, x, z); if (s.dist > 20 || s.side > e.wr + 1.6 || -s.side > e.wl + 1.6) continue; const out = Math.max(0, s.dist * s.dist - s.side * s.side), all = s.s < .01 || s.s > e.len - .01 ? this.out[s.s < 1 ? e.a : e.b].every(q => this.edges[q].bridge) : false; if (out > .6) { const q = e.slab ? e.slab[s.s < 1 ? 0 : 1] : NaN; if (all ? out > 9 : q !== q || out > SLAB * SLAB || s.side > e.wr || -s.side > e.wl) continue; }
      const h = this.level(e, s.s) + this.past(e, s, x, z); if (h >= y + 1.2) continue; hit[n] = e; high[n] = h; share[n++] = Math.max(.002, 1 - Math.abs(s.side) / ((s.side > 0 ? e.wr : e.wl) + 1.62)) * (all ? 1.002 - Math.sqrt(out) / 3 : 1); if (h > (r?.y ?? -1e9)) r = { y: h, edge: e, past: out > .001 && !all }; if (n === hit.length) break; }
    if (r && n > 1) { let a = 0, b = 0; const top = r.y; for (let k = 0; k < n; k++) if (top - high[k] < 1.6) { const w = share[k] * share[k]; a += high[k] * w; b += w; } r.y = a / b; } return r;      // decks that lie side by side or meet: from one to the other without a step
  }
  /** Do cars stand along the kerb, on the right when riding that way? The same rule as in pipeline/s5_things.py. */
  kerb(e: Edge, way: 1 | -1): boolean { const spare = e.wl + e.wr - e.lanes * 3 - (e.bike ? 1.7 : 0) - (e.rail === 1 && e.lanes < 3 ? 3 : 0), room = (w: number) => e.oneway || w >= 3.9; return !e.bridge && e.ride && e.cls !== 'trunk' && e.cls !== 'busway' && room(way > 0 ? e.wr : e.wl) && spare >= (way > 0 || !room(e.wr) ? 1.9 : 3.8); }
  /** A place in the right-hand lane of a street, s metres along it, clear of the cars at the kerb. way 1: as the edge runs, -1: against it. l: 1 in the lane .. 0 on the centre line. Where the bicycle lane is at the kerb, 1 is in it and less than 1 left of the parked cars. */
  lane(e: Edge, s: number, way: 1 | -1 = 1, l = 1): { x: number; z: number; yaw: number } { const p = this.along(e, s), w = way > 0 ? e.wr : e.wl, o = kerbside(e) ? (l === 1 ? w - .85 : (w - 4.8) * l) * way : Math.max(e.oneway && way > 0 ? (this.kerb(e, -1) ? 2.8 : 1) - e.wl : -.6, Math.min(w * .45, this.kerb(e, way) ? w - 2.8 : 9)) * way * l; return { x: p.x - p.dz * o, z: p.z + p.dx * o, yaw: Math.atan2(p.dx * way, -p.dz * way) }; }
  /** Name of the street that crosses next to a place on it. */
  cross(s: Spot) { let best = '', d = 1e9; for (const [n, dist] of [[s.edge.a, s.s], [s.edge.b, s.edge.len - s.s]] as const) for (const k of this.out[n]) { const o = this.edges[k]; if (o.name && o.name !== s.edge.name && dist < d) { d = dist; best = o.name; } } return best; }
}
