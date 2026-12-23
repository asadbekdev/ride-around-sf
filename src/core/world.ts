/** Loads the city around the camera and answers questions about it: how high, what surface, what is in the way. */
import { Group, type Object3D } from 'three'; import type { Ctx, Feature, Tile, TileView } from './types'; import { TileData, T, lift, WATER } from './tile'; import { blocks, taken } from './taken'; import { lean } from './image'; import { hire } from './net';
export interface Solid { x: number; z: number; r: number; kind: string; ref?: any; /** Height it stands at; left out: at any height. */ y?: number }
interface Slot { i: number; j: number; data?: TileData; lod: number; want: number; busy: boolean; views: TileView[]; group?: Group; near?: Near; /** Only while features are still to come (`late`). */ tile?: Tile; /** What hangs here now. */ hung?: Tile; /** How often it did not come. */ tries?: number }
/** What is solid in a tile. seg: lines x0 z0 x1 z1, `fat` metres thick on both sides (walls 0, parked cars half their width), `who` = -1 for a wall, else the number of the car. box and run: the houses, x0 z0 x1 z1 and first line, end of the lines. */
interface Near { cells: Map<number, number[]>; seg: Float32Array; fat: Float32Array; who: Int32Array; box: Float32Array; run: Int32Array; round: Solid[]; rcell: Map<number, number[]>; more?: Set<string>; /** Gaps between parked cars too narrow for a scooter: lines from bumper to bumper, as thick as the cars, solid only for the scooter; `pair`: the lines of the two cars, either of which may drive away or be taken out. */ tie: Float32Array; pair: Int32Array; tcell: Map<number, number[]> }
const NEAR = 330, MID = 1150, B = 8; /** Half the width of a parked car, half the line in its middle, the widest gap between two that is closed for scooters. */ const CAR = .88, HALF = 1.38, GAP = 1.2; /** Land lower than this lies under the water of the bay (0.6 m): the wet edge of a beach. */ const SEA = .65;
export class World {
  root = new Group(); slots = new Map<string, Slot>(); have: Set<string>; radius = { near: NEAR, mid: MID }; private workers: Worker[] = []; private load: number[] = []; private wait = new Map<number, (m: any) => void>(); private id = 0; stats: any = { ms: {}, built: 0 };
  /** Moving things to bump into (cars, people): features add and remove their own, and keep x and z fresh. */ moving = new Set<Solid>();
  constructor(private ctx: Ctx, private features: Feature[], index: any, names: string[] | null) {
    this.root.updateMatrixWorld = force => { if (force) Group.prototype.updateMatrixWorld.call(this.root, true); }; // nothing in a tile ever moves: seven hundred matrices less to look at every frame
    this.have = new Set(index.tiles.map((t: number[]) => t.join('_')));
    for (let k = 0; k < (lean.on ? 2 : Math.min(6, Math.max(2, (navigator.hardwareConcurrency || 4) - 2))); k++) { const w = hire(() => new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' })); w.postMessage({ names, keep: lean.on ? 10 : 40 }); w.onmessage = e => { this.load[k]--; const f = this.wait.get(e.data.id); this.wait.delete(e.data.id); f?.(e.data); }; this.workers.push(w); this.load.push(0); }
  }
  private ask(m: any, k: number) { return new Promise<any>(ok => { m.id = ++this.id; this.wait.set(m.id, ok); this.load[k]++; this.workers[k].postMessage(m); }); }
  slot(x: number, z: number) { return this.slots.get(`${Math.floor(x / T)}_${Math.floor(z / T)}`); }
  /** Distance from a place to a tile's square. */
  private off(x: number, z: number, i: number, j: number) { return Math.hypot(Math.max(i * T - x, 0, x - (i + 1) * T), Math.max(j * T - z, 0, z - (j + 1) * T)); }
  /** Bring in what is close to (x, z), let go of what is not. Looks ahead when dir is given. */
  update(x: number, z: number, high = 0) {
    const near = this.radius.near, mid = this.wide ? this.radius.mid : Math.max(near + 60, 330) /* all that a landing waits for (journey/index.ts) */, r = Math.ceil(mid / T), ci = Math.floor(x / T), cj = Math.floor(z / T), todo: [number, Slot, number][] = [];
    for (let i = ci - r; i <= ci + r; i++) for (let j = cj - r; j <= cj + r; j++) {
      const k = `${i}_${j}`; if (!this.have.has(k)) continue; const d = Math.hypot(this.off(x, z, i, j), high * .8); if (d > mid) continue; let s = this.slots.get(k); if (!s) this.slots.set(k, s = { i, j, lod: -1, want: -1, busy: false, views: [] });
      const want = d < near ? 0 : d > near + 70 || s.lod < 0 ? 1 : s.lod; s.want = want; if (s.lod !== want && !s.busy) todo.push([d + (want ? 1e4 : 0), s, want]);
    }
    for (const [k, s] of this.slots) if (Math.hypot(this.off(x, z, s.i, s.j), high * .8) > mid + 160 && !s.busy) { this.drop(s); this.slots.delete(k); }
    todo.sort((a, b) => a[0] - b[0]); for (const [, s, lod] of todo) { const k = Math.abs(s.i * 7 + s.j * 13) % this.workers.length; if (this.load[k] < 2) this.fetch(s, lod as 0 | 1, k); }
  }
  private queue: (() => void)[] = [];
  private async fetch(s: Slot, lod: 0 | 1, k: number) {
    s.busy = true; const m = await this.ask({ i: s.i, j: s.j, lod, want: !s.data, url: new URL(`world/tiles/${s.i}_${s.j}.bin`, document.baseURI).href }, k); if (m.error) { console.error('tile', s.i, s.j, m.error); if ((s.tries = (s.tries ?? 0) + 1) > 3) { s.busy = false; s.lod = lod; } else setTimeout(() => { s.busy = false; }, 3000 * s.tries); /* `update` asks again; a hole in the city only when it cannot be had */ return; }
    for (const [n, t] of Object.entries<number>(m.ms)) { const q = this.stats.ms[n] ??= [0, 0, 0]; q[0]++; q[1] += t; q[2] = Math.max(q[2], t); }
    this.queue.push(() => this.place(s, lod, m));
  }
  /** Also what lies further off than the streets around: not before those have all their pictures, on a slow line it would hold them up. */ wide = false;
  /** False until every feature that has something to do with tiles is loaded: until then tiles are made, but wait. */ open = false;
  /** Puts finished tiles on the page, a few milliseconds' worth a frame: feature by feature, each in place of what it had there before. */
  settle(budget = 4) {
    if (!this.open) return; const t = performance.now(); if (this.held.length) this.held = this.held.filter(h => { if (h.s.group && (this.ctx as any).warm.holds(h.o)) return true; h.box.removeFromParent(); h.s.group?.add(h.o); h.was(); return false; }); if (this.ends.length) this.ends = this.ends.filter(([s, f]) => this.held.some(h => h.s === s) || f());
    do { const f = this.queue.shift(); if (!f) return; f(); } while (performance.now() - t < budget);
  }
  /** New things whose shaders or data are not on the graphics card yet: hung up out of sight, the old ones stand until then. And tiles that wait for theirs. */ private held: { s: Slot; o: Object3D; box: Group; was: () => void }[] = []; private ends: [Slot, () => void][] = [];
  /** What stands on tiles, in order; features come in one by one, some long after the first tiles. */ private live: Feature[] = []; /** Names of those still to come: what the workers made for them is kept. */ late = new Set<string>();
  /** A feature is ready for tiles. It is told of all that are here already. */
  join(f: Feature) {
    this.late.delete(f.name); if (!f.tile) return; this.live.push(f); this.live.sort((a, b) => this.features.indexOf(a) - this.features.indexOf(b)); for (const s of this.slots.values()) if (s.tile) this.queue.push(() => { if (s.tile && !s.views.some(v => (v as any).of === f)) this.hang(s, s.tile, f); });
    if (!this.late.size) this.queue.push(() => { for (const s of this.slots.values()) { s.tile = undefined; if (s.hung && !s.busy) s.hung.open = false; } });
  }
  /** Lets a feature put its things on a tile, in place of `was`. */
  private hang(s: Slot, t: Tile, f: Feature, was?: TileView) {
    const gone = () => { was?.object?.removeFromParent(); was?.dispose?.(); }; try {
      const v = f.tile!(t, this.ctx), o = v?.object; if (v) { s.views.push(v); (v as any).of = f; }
      if (o) { o.userData.feature = f.name; s.group!.add(o); o.traverse(q => { q.static = true; }); o.updateMatrixWorld(true); const w = (this.ctx as any).warm; w.scan(o); if (w.holds(o)) { const box = new Group(); box.visible = false; s.group!.add(box); box.add(o); this.held.push({ s, o, box, was: gone }); return; } }
    } catch (e) { console.error(`feature ${f.name}, tile ${s.i}_${s.j}:`, e); } gone();
  }
  private place(s: Slot, lod: 0 | 1, m: any) {
    if (m.data) s.data = new TileData(s.i, s.j, m.data); if (lod === 0 && !s.near) s.near = this.obstacles(s.data!); const t: Tile = { i: s.i, j: s.j, lod, data: s.data!, built: m.built, open: true }, old = s.views; if (s.hung) s.hung.open = false; s.hung = t; s.views = []; if (!s.group) { s.group = new Group(); s.group.name = `${s.i}_${s.j}`; this.root.add(s.group); }
    if (this.late.size) { const built: any = {}; for (const n of this.late) built[n] = m.built[n]; s.tile = { ...t, built }; }
    this.queue.unshift(...this.live.map(f => () => this.hang(s, t, f, old.find(v => (v as any).of === f))), () => { this.ends.push([s, () => { s.busy = false; s.lod = lod; this.stats.built++; this.ctx.emit('tile', t); for (const k in t.built) delete t.built[k]; if (!s.tile) t.open = false; }]); });
  }
  private drop(s: Slot) { if (s.hung) s.hung.open = false; for (const v of s.views) v.dispose?.(); if (s.group) this.root.remove(s.group); this.ctx.emit('tile-gone', s); }
  get busy() { return this.queue.length + this.ends.length + this.load.reduce((a, b) => a + b, 0); }
  /** True once everything within r metres of a place stands. */
  settled(x: number, z: number, r = 300) { if (!this.open) return false; for (let i = Math.floor((x - r) / T); i <= Math.floor((x + r) / T); i++) for (let j = Math.floor((z - r) / T); j <= Math.floor((z + r) / T); j++) if (this.have.has(`${i}_${j}`) && this.off(x, z, i, j) < r) { const s = this.slots.get(`${i}_${j}`); if (!s || s.lod < 0 || s.lod !== s.want) return false; } return true; }
  hills?: { a: Int16Array; w: number; h: number; s: number; x0: number; z0: number };
  /** Bare land; from the coarse hills where the tile is not here yet. */
  height(x: number, z: number): number {
    const d = this.slot(x, z)?.data; if (d) return d.height(x, z); const q = this.hills; if (!q) return 0;
    const u = Math.min(Math.max((x - q.x0) / q.s, 0), q.w - 1.001), v = Math.min(Math.max((z - q.z0) / q.s, 0), q.h - 1.001), c = u | 0, r = v | 0, f = u - c, g = v - r, k = r * q.w + c, a = q.a; return ((a[k] * (1 - f) + a[k + 1] * f) * (1 - g) + (a[k + q.w] * (1 - f) + a[k + q.w + 1] * f) * g) / 10;
  }
  surface(x: number, z: number): number { return this.slot(x, z)?.data?.surface(x, z) ?? WATER; }
  /** Floors that features add (pavements of bridges, foot bridges): height at a place for a wheel at height y, or null. */ floors: ((x: number, z: number, y: number) => number | null)[] = [];
  /** Squares of landmarks that lie above the ground, on a car park say: height at a place, or null. People of the map walk on them, not under them. */ squares: ((x: number, z: number) => number | null)[] = [];
  square(x: number, z: number): number | null { for (const f of this.squares) { const h = f(x, z); if (h !== null) return h; } return null; }
  /** What a wheel at height y rolls on. */
  ground(x: number, z: number, y = 1e3): { y: number; cls: number; deck: boolean } { const t = this.slot(x, z)?.data, land = this.height(x, z), c = !t ? this.have.has(`${Math.floor(x / T)}_${Math.floor(z / T)}`) ? 0 : WATER : land < SEA && t.surface(x, z) ? WATER : t.surface(x, z), h = land + lift(c) - (t && c !== 0 ? t.drop(x, z) : 0), q = this.ctx.graph.deck(x, z, y); let d: { y: number } | null = q; for (const f of this.floors) { const v = f(x, z, y); if (v !== null && v > (d?.y ?? -1e9)) d = { y: v }; } return d && (d.y > h - .3 || c === WATER) ? { y: d === q && q!.past && c !== WATER ? Math.max(d.y, h) : d.y, cls: 0, deck: true } : { y: h, cls: c, deck: false }; }
  private obstacles(t: TileData): Near {
    const seg: number[] = [], fat: number[] = [], who: number[] = [], box: number[] = [], run: number[] = [], cells = new Map<number, number[]>(), round: Solid[] = [], rcell = new Map<number, number[]>(), tie: number[] = [], pair: number[] = [], own: number[] = [], tcell = new Map<number, number[]>(), ends: number[] = [], ecell = new Map<number, number[]>(), a = t.a, put = (m: Map<number, number[]>, x: number, z: number, v: number) => { const k = (Math.floor(x / B) + 4096) * 8192 + Math.floor(z / B) + 4096, l = m.get(k); if (l) { if (l[l.length - 1] !== v) l.push(v); } else m.set(k, [v]); };
    const line = (x0: number, z0: number, x1: number, z1: number, f: number, w: number) => { const id = fat.length, l = Math.hypot(x1 - x0, z1 - z0), m = Math.ceil(l / 4) + 1; seg.push(x0, z0, x1, z1); fat.push(f); who.push(w); for (let s = 0; s <= m; s++) put(cells, x0 + (x1 - x0) * s / m, z0 + (z1 - z0) * s / m, id); };
    if (a.b_h) { let p = 0, r = 0, gone = false; for (let b = 0; b < a.b_h.length; b++) { let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; const from = fat.length; for (let q = 0; q < a.b_rings[b]; q++) { const n = a.b_ring[r++]; if (!q) { let x = 0, z = 0; for (let k = 0; k < n; k++) { const u = a.b_pts[(p + k) * 2], v = a.b_pts[(p + k) * 2 + 1]; x += u; z += v; if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < z0) z0 = v; if (v > z1) z1 = v; } x = t.x0 + x / n / 50; z = t.z0 + z / n / 50; gone = taken(x, z) && !blocks(x, z); } if (!gone && a.b_min[b] < 125 && a.b_kind[b] !== 10) for (let k = 0; k < n; k++) { const u = (p + k) * 2, v = (p + (k + 1) % n) * 2; line(t.x0 + a.b_pts[u] / 50, t.z0 + a.b_pts[u + 1] / 50, t.x0 + a.b_pts[v] / 50, t.z0 + a.b_pts[v + 1] / 50, 0, -1); } p += n; } if (fat.length > from) { box.push(t.x0 + x0 / 50, t.z0 + z0 / 50, t.x0 + x1 / 50, t.z0 + z1 / 50); run.push(from, fat.length); } } }
    const add = (x: number, z: number, r: number, kind: string, ref: any) => { put(rcell, x, z, round.length); round.push({ x, z, r, kind, ref }); };
    if (a.t_kind) for (let k = 0; k < a.t_kind.length; k++) add(t.x0 + a.t_pos[k * 2] / 50, t.z0 + a.t_pos[k * 2 + 1] / 50, .12 + a.t_size[k] * .011, 'tree', k);
    if (a.p_kind) for (let k = 0; k < a.p_kind.length; k++) { const q = a.p_kind[k]; add(t.x0 + a.p_pos[k * 2] / 50, t.z0 + a.p_pos[k * 2 + 1] / 50, [.12, .06, .12, .17, .5, .3, .3, .5, .06, .2, .3, .35, .06, .2, .3][q] ?? .2, this.ctx.index.props[q], k); }
    // a parked car is one smooth thing 4.5 m long, so that one slides along it
    if (a.c_seed) for (let k = 0; k < a.c_seed.length; k++) { const y = a.c_yaw[k] / 65536 * Math.PI * 2, x = t.x0 + a.c_pos[k * 2] / 50, z = t.z0 + a.c_pos[k * 2 + 1] / 50, u = Math.sin(y) * HALF, v = Math.cos(y) * HALF; line(x - u, z - v, x + u, z + v, CAR, k); own.push(fat.length - 1); ends.push(x - u, z - v, x + u, z + v); }
    for (let k = 0; k < ends.length; k += 2) put(ecell, ends[k], ends[k + 1], k); const far = 2 * CAR + GAP; for (let k = 0; k < ends.length; k += 2) { const x = ends[k], z = ends[k + 1]; for (let i = Math.floor((x - far) / B); i <= Math.floor((x + far) / B); i++) for (let j = Math.floor((z - far) / B); j <= Math.floor((z + far) / B); j++) for (const q of ecell.get((i + 4096) * 8192 + j + 4096) ?? []) { if (q <= k || q >> 2 === k >> 2) continue; const u = ends[q], v = ends[q + 1]; if (Math.hypot(u - x, v - z) > far) continue; const id = tie.length / 4; tie.push(x, z, u, v); pair.push(own[k >> 2], own[q >> 2]); put(tcell, x, z, id); put(tcell, (x + u) / 2, (z + v) / 2, id); put(tcell, u, v, id); } }
    return { tie: new Float32Array(tie), pair: new Int32Array(pair), tcell, cells, seg: new Float32Array(seg), fat: new Float32Array(fat), who: new Int32Array(who), box: new Float32Array(box), run: new Int32Array(run), round, rcell };
  }
  /** For features whose things stand out of a house's wall (outside stairs): five numbers each: x0 z0 x1 z1 from the tile's corner along the wall, and how far it comes out, to the right of that line. */
  solid(t: { i: number; j: number }, name: string, list: Float32Array | null | undefined) {
    const n = this.slots.get(`${t.i}_${t.j}`)?.near; if (!n || !list?.length || (n.more ??= new Set()).has(name)) return; n.more.add(name); const was = n.fat.length, m = list.length / 5 * 3, seg = new Float32Array((was + m) * 4), fat = new Float32Array(was + m), who = new Int32Array(was + m).fill(-1); seg.set(n.seg); fat.set(n.fat); who.set(n.who); let id = was;
    const line = (x0: number, z0: number, x1: number, z1: number) => { seg.set([x0, z0, x1, z1], id * 4); const s = Math.ceil(Math.hypot(x1 - x0, z1 - z0) / 2) + 1; for (let q = 0; q <= s; q++) { const k = (Math.floor((x0 + (x1 - x0) * q / s) / B) + 4096) * 8192 + Math.floor((z0 + (z1 - z0) * q / s) / B) + 4096, l = n.cells.get(k); if (!l) n.cells.set(k, [id]); else if (l[l.length - 1] !== id) l.push(id); } id++; };
    for (let k = 0; k < list.length; k += 5) { const ax = t.i * T + list[k], az = t.j * T + list[k + 1], bx = t.i * T + list[k + 2], bz = t.j * T + list[k + 3], l = Math.hypot(bx - ax, bz - az) || 1, ox = -(bz - az) / l * list[k + 4], oz = (bx - ax) / l * list[k + 4]; line(ax, az, ax + ox, az + oz); line(ax + ox, az + oz, bx + ox, bz + oz); line(bx + ox, bz + oz, bx, bz); }
    n.seg = seg; n.fat = fat; n.who = who;
  }
  /** Pushes a round body out of everything solid. Returns where it ends up, the way it was pushed, and what it met. wheels: a scooter, for which narrow gaps between parked cars are closed. */
  collide(x: number, z: number, r: number, y?: number, wheels = false): { x: number; z: number; nx: number; nz: number; hit: Solid | null } {
    let nx = 0, nz = 0, hit: Solid | null = null; const high = y !== undefined && y > this.height(x, z) + 2.2 && this.ground(x, z, y).deck;      // up on a bridge: what stands on the ground is not in the way
    for (let pass = 0; pass < 3; pass++) {
      let moved = false;
      if (!high) for (let i = Math.floor((x - r - 1) / B); i <= Math.floor((x + r + 1) / B); i++) for (let j = Math.floor((z - r - 1) / B); j <= Math.floor((z + r + 1) / B); j++) {
        const key = (i + 4096) * 8192 + j + 4096;
        for (const s of this.nearSlots(i, j)) {
          const l = s.cells.get(key); if (l) for (const k of l) { const g = s.seg, w = s.fat[k], R = r + w, ax = g[k * 4], az = g[k * 4 + 1], dx = g[k * 4 + 2] - ax, dz = g[k * 4 + 3] - az, t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1), 0), 1), ox = x - ax - dx * t, oz = z - az - dz * t, d = Math.hypot(ox, oz); if (d < R && d > 1e-6) { x += ox / d * (R - d); z += oz / d * (R - d); nx += ox / d; nz += oz / d; moved = true; hit ??= { x: ax + dx * t, z: az + dz * t, r: w, kind: s.who[k] < 0 ? 'wall' : 'car', ref: s.who[k] < 0 ? undefined : s.who[k] }; } }
          const e = wheels && s.tcell.get(key); if (e) for (const k of e) { if (s.fat[s.pair[k * 2]] < .8 || s.fat[s.pair[k * 2 + 1]] < .8) continue; const g = s.tie, R = r + CAR, ax = g[k * 4], az = g[k * 4 + 1], dx = g[k * 4 + 2] - ax, dz = g[k * 4 + 3] - az, t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1), 0), 1), ox = x - ax - dx * t, oz = z - az - dz * t, d = Math.hypot(ox, oz); if (d < R && d > 1e-6) { x += ox / d * (R - d); z += oz / d * (R - d); nx += ox / d; nz += oz / d; moved = true; hit ??= { x: ax + dx * t, z: az + dz * t, r: CAR, kind: 'car' }; } }
          const c = s.rcell.get(key); if (c) for (const k of c) { const o = s.round[k], ox = x - o.x, oz = z - o.z, d = Math.hypot(ox, oz), R = r + o.r; if (d < R && d > 1e-6) { x += ox / d * (R - d); z += oz / d * (R - d); nx += ox / d; nz += oz / d; moved = true; hit ??= o; } }
        }
      }
      for (const o of this.moving) { if (o.y !== undefined && y !== undefined && Math.abs(o.y - y) > 3) continue; const ox = x - o.x, oz = z - o.z, R = r + o.r; if (Math.abs(ox) > R || Math.abs(oz) > R) continue; const d = Math.hypot(ox, oz); if (d < R && d > 1e-6) { x += ox / d * (R - d); z += oz / d * (R - d); nx += ox / d; nz += oz / d; moved = true; hit = o; } }
      if (!moved) break;
    }
    const l = Math.hypot(nx, nz) || 1; return { x, z, nx: nx / l, nz: nz / l, hit };
  }
  private hood: { i: number; j: number; of: number; list: Near[] } = { i: 1e9, j: 0, of: 0, list: [] };
  /** Buildings belong to the tile of their middle and may stick out into the next: look there too. i, j: the 8 m square asked about. */
  private nearSlots(i: number, j: number): Near[] { const a = Math.floor(i * B / T), b = Math.floor(j * B / T), h = this.hood, of = this.stats.built * 4096 + this.slots.size; if (h.i !== a || h.j !== b || h.of !== of) { h.i = a; h.j = b; h.of = of; h.list = []; for (const [u, v] of ROUND) { const n = this.slots.get(`${a + u}_${b + v}`)?.near; if (n) h.list.push(n); } } return h.list; }
  /** Is there a house on this spot? */
  inside(x: number, z: number): boolean { for (const n of this.nearSlots(Math.floor(x / B), Math.floor(z / B))) { const b = n.box, g = n.seg; for (let k = 0; k < b.length; k += 4) { if (x < b[k] || z < b[k + 1] || x > b[k + 2] || z > b[k + 3]) continue; let odd = false; for (let q = n.run[k >> 1], e = n.run[(k >> 1) + 1]; q < e; q++) { const z0 = g[q * 4 + 1], z1 = g[q * 4 + 3]; if (z0 > z !== z1 > z && x < g[q * 4] + (g[q * 4 + 2] - g[q * 4]) * (z - z0) / (z1 - z0)) odd = !odd; } if (odd) return true; } } return false; }
  /** Inside a house for somebody at height y? Not when he is on a bridge above it. */
  within(x: number, z: number, y: number): boolean { return this.inside(x, z) && !this.ground(x, z, y).deck; }
  /** Can somebody stand here with a scooter? y: height one comes from; left out: on the ground. */
  free(x: number, z: number, y?: number, r = .45, wheels = false): boolean { const g = this.ground(x, z, y ?? this.height(x, z) + .3); return (g.cls !== WATER || g.deck) && !this.collide(x, z, r, g.y, wheels).hit && (g.deck && g.y > this.height(x, z) + 2.2 || !this.inside(x, z)); }
}
const ROUND = [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]];
