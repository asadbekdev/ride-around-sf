/** The pavements: both sides of every street, corners and crossings. All of it without making garbage: answers land in `P`. */
import type { Ctx } from '../../core/types'; import type { Edge, Graph } from '../../core/graph'; import { GRASS, PATH, PLAZA, SAND, T, TileData, WALK, WATER, lift } from '../../core/tile';
const tents = import.meta.glob('../camps/places.ts');
export const P = { x: 0, z: 0, dx: 0, dz: 0, off: 0 }; const B = 8;
export class Ways {
  g: Graph; private ok: Int8Array; tiles = new Map<number, TileData>(); near = new Map<number, any>(); /** Benches: x, z, yaw, ... */ benches: number[] = []; stops: number[] = []; private sorted = new Map<number, number[]>(); shore: number[] = []; stale = true; /** Does something of a camp stand within r of x, z? (features/camps, when it is there) */ camp: (x: number, z: number, r: number) => boolean = () => false; private count = new WeakMap<object, number>();
  constructor(private ctx: Ctx) {
    this.g = ctx.graph; this.ok = new Int8Array(this.g.edges.length * 2); const all = () => { this.stale = true; }; ctx.on('tile', all); ctx.on('tile-gone', all); const only = ctx.params.get('only')?.split(','), skip = ctx.params.get('skip')?.split(',');
    if ((!only || only.includes('camps')) && !skip?.includes('camps')) for (const f of Object.values(tents)) f().then(async (m: any) => { await m.camps(); this.camp = m.standing; this.forget(); }).catch(() => {});
  }
  /** Something new stands about: look again where there is room. */ private forget() { this.room.clear(); this.ok.fill(0); }
  /** Looks through the loaded tiles again. */
  refresh() {
    let more = false; for (const n of this.near.values()) { const c = n.round.length; if ((this.count.get(n) ?? c) !== c) more = true; this.count.set(n, c); } if (more) this.forget(); // stands of a market join a tile later
    if (!this.stale) return; this.stale = false; this.tiles.clear(); this.near.clear(); this.benches.length = this.stops.length = this.shore.length = 0;
    for (const s of this.ctx.world.slots.values() as any) { if (!s.data) continue; const k = (s.i + 512) * 1024 + s.j + 512; this.tiles.set(k, s.data); if (s.near) this.near.set(k, s.near); if (s.lod !== 0) continue; const a = s.data.a, d = s.data as TileData;
      if (a.p_kind) for (let q = 0; q < a.p_kind.length; q++) if (a.p_kind[q] === 4 || a.p_kind[q] === 7) (a.p_kind[q] === 4 ? this.benches : this.stops).push(d.x0 + a.p_pos[q * 2] / 50, d.z0 + a.p_pos[q * 2 + 1] / 50, a.p_yaw[q] / 65536 * Math.PI * 2);
      if (a.sp) { let o = 0; for (const n of a.ss) { for (let q = 0; q < n; q += 1) this.shore.push(d.x0 + a.sp[(o + q) * 2] / 50, d.z0 + a.sp[(o + q) * 2 + 1] / 50); o += n; } }
    }
  }
  tile(x: number, z: number) { return this.tiles.get((Math.floor(x / T) + 512) * 1024 + Math.floor(z / T) + 512); }
  /** What is underfoot; -1 where nothing is loaded. Ground the waves wash over counts as water. */
  kind(x: number, z: number) { const t = this.tile(x, z); return t ? t.height(x, z) < .6 ? WATER : t.surface(x, z) : -1; }
  height(x: number, z: number) { const t = this.tile(x, z); return t ? t.height(x, z) : this.ctx.world.height(x, z); }
  floor(x: number, z: number) { const q = this.ctx.world.square(x, z); if (q !== null) return q; const t = this.tile(x, z); return t ? t.height(x, z) + lift(t.surface(x, z)) : this.ctx.world.height(x, z); }
  /** Point s metres along a street, `off` metres to the side (+1 right, -1 left of its direction), into P. */
  at(e: Edge, s: number, side: number, off: number) { const a = e.at, p = e.pts, n = a.length; s = s < 0 ? 0 : s > e.len ? e.len : s; let k = 0; while (k < n - 2 && a[k + 1] < s) k++; const l = a[k + 1] - a[k] || 1, dx = (p[k * 2 + 2] - p[k * 2]) / l, dz = (p[k * 2 + 3] - p[k * 2 + 1]) / l, f = s - a[k]; P.dx = dx; P.dz = dz; P.x = p[k * 2] + dx * f - dz * side * off; P.z = p[k * 2 + 1] + dz * f + dx * side * off; return P; }
  /** Distance from the middle of the street to a lane on the pavement: 0 by the kerb, 1 by the houses. With `s`: by the houses as they stand there. */
  lane(e: Edge, side: number, f: number, s = -1) { const w = side > 0 ? e.wr : e.wl, k = Math.max(e.walk, 2); let lo = w + (k > 3 ? 1.05 : .8), hi = w + k - (k > 3 ? .6 : .4); if (s >= 0) { hi = Math.min(hi, this.free(e, side, s)); lo = Math.max(lo, this.from); if (hi < lo) return Math.max(w + .35, hi); } return lo + f * (hi - lo); }
  private room = new Map<number, Uint16Array>(); /** Beside what stands by the kerb: how far out the free part begins (free() says). */ private from = 0;
  /** How far out from the middle one can walk at `s` before a wall, a tent or a stand is in the way; looked up once every 2 m. The widest gap counts. */
  private free(e: Edge, side: number, s: number) {
    const key = e.id * 2 + (side > 0 ? 1 : 0), n = Math.ceil(e.len / 2) + 1; let a = this.room.get(key); if (!a) this.room.set(key, a = new Uint16Array(n)); this.from = 0; let k = Math.floor(s / 2), m = 99; k = k < 0 ? 0 : k > n - 2 ? Math.max(0, n - 2) : k;
    for (let i = k; i <= k + 1 && i < n; i++) { if (!a[i]) { const w = side > 0 ? e.wr : e.wl, top = w + Math.max(e.walk, 2); let o = w - 1.45; const o0 = o; let ok = o, b0 = 0, b1 = 0, run = -1, met = false; this.at(e, i * 2, side, o); const x = P.x, z = P.z, dx = -P.dz * side, dz = P.dx * side; if (!this.near.has((Math.floor(x / T) + 512) * 1024 + Math.floor(z / T) + 512)) continue; for (; o < top; o += .25) { const u = o - o0, X = x + dx * u, Z = z + dz * u; if (this.wall(X, Z, .44)) break; ok = o; if (o < w + .3) continue; if (this.camp(X, Z, .44) || this.stand(X, Z, .42)) { run = -1; met = true; } else { if (run < 0) run = o; if (o - run >= b1 - b0) { b0 = run; b1 = o; } } } if (met && b1) { ok = b1; if (b0 < w + .55) b0 = 0; } else b0 = 0; a[i] = Math.max(1, Math.min(255, ok * 8)) | Math.min(255, Math.ceil(b0 * 8)) << 8; } const hi = (a[i] & 255) / 8, lo = (a[i] >> 8) / 8; if (hi < m) m = hi; if (lo > this.from) this.from = lo; } if (this.from > m) this.from = m; return m;
  }
  /** Is there a fruit stand, a cart (features/market) or a bus shelter within r? It counts when it is closed, too. */
  private stand(x: number, z: number, r: number) { for (let i = Math.floor((x - 1) / B); i <= Math.floor((x + 1) / B); i++) for (let j = Math.floor((z - 1) / B); j <= Math.floor((z + 1) / B); j++) { const n = this.near.get((Math.floor((i * B + 4) / T) + 512) * 1024 + Math.floor((j * B + 4) / T) + 512), c = n && n.rcell.get((i + 4096) * 8192 + j + 4096); if (c) for (let q = 0; q < c.length; q++) { const o = n.round[c[q]]; if (o.kind !== 'cafe' && o.kind !== 'bus_stop') continue; const R = r + (o.r > 0 ? o.r : .4), dx = x - o.x, dz = z - o.z; if (dx * dx + dz * dz < R * R) return true; } } return false; }
  /** Room for somebody to stand here? */ clear(x: number, z: number, r: number) { this.push(x, z, r); return P.dx === 0 && P.dz === 0 && !this.camp(x, z, r); }
  /** Is there a wall within r? (Parked cars are none.) */
  wall(x: number, z: number, r: number) {
    for (let i = Math.floor((x - r) / B); i <= Math.floor((x + r) / B); i++) for (let j = Math.floor((z - r) / B); j <= Math.floor((z + r) / B); j++) { const key = (i + 4096) * 8192 + j + 4096, ti = Math.floor((i * B + 4) / T), tj = Math.floor((j * B + 4) / T); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { const n = this.near.get((ti + a + 512) * 1024 + tj + b + 512), l = n && n.cells.get(key); if (!l) continue; const g = n.seg; for (let q = 0; q < l.length; q++) { if (n.who[l[q]] >= 0) continue; const k = l[q] * 4, dx = g[k + 2] - g[k], dz = g[k + 3] - g[k + 1]; let t = ((x - g[k]) * dx + (z - g[k + 1]) * dz) / (dx * dx + dz * dz || 1); t = t < 0 ? 0 : t > 1 ? 1 : t; const ox = x - g[k] - dx * t, oz = z - g[k + 1] - dz * t; if (ox * ox + oz * oz < r * r) return true; } } } return false;
  }
  /** Is there a pavement on this side? 1 yes, -1 no, 0 not known yet. */
  good(e: Edge, side: number) {
    const k = e.id * 2 + (side > 0 ? 1 : 0); if (this.ok[k]) return this.ok[k]; if (e.bridge || e.tunnel || !e.ride && e.cls !== 'living_street' && e.cls !== 'unclassified' || e.cls === 'motorway' || e.cls === 'motorway_link' || e.cls === 'busway' || e.walk <= 0) return this.ok[k] = -1;
    let y = 0; const off = this.lane(e, side, .5); for (let q = 1; q < 4; q++) { this.at(e, e.len * q / 4, side, off); const c = this.kind(P.x, P.z); if (c < 0) return 0; if (c === WALK || c === PLAZA || c === PATH) y++; } if (y < 2 && e.len > 14) return this.ok[k] = -1;
    // houses that stand almost at the kerb leave no room
    let tight = 0, known = true; for (let q = 1; q < 4; q++) { const f = this.free(e, side, e.len * q / 4); if (f > 90) known = false; else if (this.narrow(e, side, e.len * q / 4)) tight++; } if (tight > 1) return this.ok[k] = -1; if (!known) return 1;
    // the strip between two halves of a divided road is no pavement
    this.at(e, e.len / 2, side, off); const x = P.x, z = P.z, dx = P.dx, dz = P.dz, own = this.ok; for (const m of this.g.around(x, z)) { if (m === e.id) continue; const o = this.g.edges[m], p = o.pts; if (o.tunnel || o.bridge) continue; for (let q = 0; q < o.at.length - 1; q++) { const l = o.at[q + 1] - o.at[q]; if (l < 1) continue; const ex = (p[q * 2 + 2] - p[q * 2]) / l, ez = (p[q * 2 + 3] - p[q * 2 + 1]) / l; if (Math.abs(ex * dx + ez * dz) < .9) continue; const u = (x - p[q * 2]) * ex + (z - p[q * 2 + 1]) * ez, d = Math.abs((z - p[q * 2 + 1]) * ex - (x - p[q * 2]) * ez); if (u > -2 && u < l + 2 && d < Math.max(o.wl, o.wr) + 3.2) return own[k] = -1; } } return own[k] = 1;
  }
  /** Does a house stand within a metre of the kerb? */ private narrow(e: Edge, side: number, s: number) { const w = side > 0 ? e.wr : e.wl; this.at(e, s, side, w); const x = P.x, z = P.z, dx = -P.dz * side, dz = P.dx * side; for (let u = -.4; u <= 1; u += .35) if (this.wall(x + dx * u, z + dz * u, .44)) return true; return false; }
  /** How far from this end the pavement of the crossing street begins. */
  end(e: Edge, node: number) { return e.a === node ? e.sa : e.sb; }
  private around(n: number) { let l = this.sorted.get(n); if (!l) { const g = this.g, a = (k: number) => { const e = g.edges[k], p = this.at(e, e.a === n ? Math.min(8, e.len) : Math.max(0, e.len - 8), 1, 0); return Math.atan2(p.z - g.nz[n], p.x - g.nx[n]); }; const m = g.out[n].filter(k => !g.edges[k].tunnel && !(g.edges[k].cls === 'busway')).map(k => [a(k), k]); m.sort((u, v) => u[0] - v[0]); this.sorted.set(n, l = m.map(q => q[1])); } return l; }
  /** The street next to `e` at a crossing, clockwise (way = 1) or the other way; `e` itself at a dead end. */
  next(e: Edge, node: number, way: number): Edge { const l = this.around(node), k = l.indexOf(e.id), n = l.length; return k < 0 ? e : this.g.edges[l[(k + way + n) % n]]; }
  degree(node: number) { return this.around(node).length; }
  /** Pushes a point out of walls, trees, posts and parked cars; P.dx, P.dz = the push. True if it had to. */
  push(x: number, z: number, r: number, cars = true, wall = 0) {
    let px = 0, pz = 0, any = false; for (let i = Math.floor((x - r - .9) / B); i <= Math.floor((x + r + .9) / B); i++) for (let j = Math.floor((z - r - .9) / B); j <= Math.floor((z + r + .9) / B); j++) {
      const key = (i + 4096) * 8192 + j + 4096, ti = Math.floor((i * B + 4) / T), tj = Math.floor((j * B + 4) / T); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
        const n = this.near.get((ti + a + 512) * 1024 + tj + b + 512); if (!n) continue; const l = n.cells.get(key), c = n.rcell.get(key), g = n.seg;
        if (l) for (let q = 0; q < l.length; q++) { const car = n.who[l[q]] >= 0; if (car && !cars) continue; const rw = car ? r + n.fat[l[q]] : r + wall, k = l[q] * 4, ax = g[k], az = g[k + 1], dx = g[k + 2] - ax, dz = g[k + 3] - az; let t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1); t = t < 0 ? 0 : t > 1 ? 1 : t; const ox = x - ax - dx * t, oz = z - az - dz * t, d = Math.sqrt(ox * ox + oz * oz); if (d < rw && d > 1e-5) { const m = (rw - d) / d; x += ox * m; z += oz * m; px += ox * m; pz += oz * m; any = true; } }
        if (c) for (let q = 0; q < c.length; q++) { const o = n.round[c[q]]; const ox = x - o.x, oz = z - o.z, R = r + o.r; if (ox > R || oz > R || -ox > R || -oz > R) continue; const d = Math.sqrt(ox * ox + oz * oz); if (d < R && d > 1e-5) { const m = (R - d) / d; x += ox * m; z += oz * m; px += ox * m; pz += oz * m; any = true; } }
      }
    } P.x = x; P.z = z; P.dx = px; P.dz = pz; return any;
  }
  /** Open ground without streets: may one stroll from here to there? */
  open(x0: number, z0: number, x1: number, z1: number) { for (let q = 0; q <= 5; q++) { const c = this.kind(x0 + (x1 - x0) * q / 5, z0 + (z1 - z0) * q / 5); if (c !== GRASS && c !== PATH && c !== PLAZA && c !== SAND && c !== WALK || this.camp(x0 + (x1 - x0) * q / 5, z0 + (z1 - z0) * q / 5, .4)) return false; } return this.clear(x1, z1, .5); }
}
