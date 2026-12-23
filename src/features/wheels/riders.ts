/** People on bicycles and scooters: where they ride, how fast, how they lean, what they wait for. No drawing, and nothing thrown away per step.
 *  Everybody lays a tape of points a metre apart along the way ahead and steers after it like a real bicycle: the front wheel is turned towards a point some metres on, and the lean follows from the bend. */
import type { Edge, Graph } from '../../core/graph'; import type { Guest } from '../../core/guests'; import type { Solid } from '../../core/world'; import type { Wheel } from '../cars/traffic'; import type { Machine } from './draw'; import { busy, hourly, kerbside, side } from './ways';
const N = 128, W = N - 1, TICK = 8, L = 1.06, G = 9.81, { abs, atan, atan2, ceil, cos, floor, hypot, max, min, PI, random, round, sin, sqrt } = Math, TAU = PI * 2;
const wrap = (a: number) => { while (a > PI) a -= TAU; while (a < -PI) a += TAU; return a; };
/** Metres a turn of the cranks, smallest gear first. */ const GEARS = [1.9, 2.4, 3, 3.7, 4.6, 5.7, 7];
/** Who else gets in the way on foot. */ const FOLK = new Set(['person', 'dog', 'child', 'cart', 'pram', 'vendor']);
interface Thing { x: number; z: number; speed: number; yaw?: number; len?: number; wide?: number; sy?: number; cy?: number; doors?: number; island?: boolean }
/** A crossing on the tape: where to stand, where one is over it. */
class Gate { at = 0; out = 0; node = 0; edge = 0; ctl = 0; turn = 0; minor = false; go = false; stood = 0 }
export interface Around {
  height(x: number, z: number): number; /** How much higher than the road one is there: 0 on it, .14 on a pavement. */ kerb(x: number, z: number): number; has(x: number, z: number): boolean; /** 0 red, 1 yellow, 2 green. */ light(node: number, edge: number): number; /** Would one see somebody appear there? */ seen(x: number, z: number): boolean;
  cars(): ArrayLike<Thing>; trams(): ArrayLike<Thing>; folk(): Iterable<Solid>; /** The scooter in the first person; `on`: is it there at all? */ me: { x: number; z: number; yaw: number; speed: number; on: boolean }; at: { x: number; z: number }; hour(): number;
  /** Somebody to sit on it; false: not now. */ mount(r: Rider): boolean; leave(r: Rider): void; ring(r: Rider): void; cry(r: Rider): void; /** Feet down, or back on the pedals. */ feet(r: Rider): void;
}
export class Rider {
  on = false; /** 0 city, 1 road, 2 electric with a big bag, 3 scooter. */ sort = 0; guest: Guest | null = null; s = 0; head = -1; v = 0; yaw = 0; x = 0; z = 0; steer = 0; lean = 0; rate = 0; grade = 0; want = 0; pref = 5; watts = 150; age = 0; dead = 0; seed = 0; stops = false; /** Standing with a foot on the ground. */ foot = false; idle = 0; push = false; /** Somebody on wheels right beside me, there. */ nl = false; nr = false; crank = 0; turn = 0; gear = 3; wob = 0; wt = 0; look = 0; peek = 0;
  /** Metres left of the own way: past somebody who is slow. */ dodge = 0; aim = 0; hold = 0; up = 0; lift = 0; /** Seconds of creeping past somebody who does not move on. */ squeeze = 0; bell = 0; phase = 0; stuck = 0; end = false; e!: Edge; way = 1; u = 0; du = 1; left = 0; off = 0; tail = 0;
  px = new Float32Array(N); pz = new Float32Array(N); lim = new Float32Array(N); lev = new Float32Array(N); /** 1: posts on the left there, no way past. */ slim = new Uint8Array(N); gates = [0, 1, 2, 3, 4, 5].map(() => new Gate()); g0 = 0; gn = 0;
  w: Wheel; m: Machine = { kind: 0, x: 0, y: 0, z: 0, yaw: 0, rx: 0, rz: 0, steer: 0, spin: 0, crank: 0, fade: 0, look: 0, dust: 0, speed: 0 }; solids: Solid[];
  constructor(public id: number) { this.w = { id: 90000 + id, x: 0, y: 0, z: 0, yaw: 0, speed: 0, kind: 'bicycle', lamps: 0, len: 1.8, wide: .65, sy: 0, cy: 1 }; this.solids = [0, 1].map(() => ({ x: 0, z: 0, r: .27, kind: 'bicycle', ref: this, y: 0 })); }
}
let X = 0, Z = 0, DX = 0, DZ = 0;
export class Riders {
  all: Rider[] = []; /** Most at once. */ most = 14; want = 0; pop: Float32Array; private tick = 0; private clock = 0; private deg: Uint8Array; private slim: Uint8Array; private mark: Uint16Array; private round = 0; private cand = new Int32Array(8); private wgt = new Float32Array(8);
  constructor(private g: Graph, private a: Around) { for (let k = 0; k < 14; k++) this.all.push(new Rider(k)); this.pop = busy(g); this.slim = Uint8Array.from(g.edges, e => kerbside(e) ? 1 : 0); this.mark = new Uint16Array(g.edges.length); this.deg = new Uint8Array(g.out.length); g.out.forEach((o, n) => { let d = 0; for (const k of o) if (g.edges[k].ride) d++; this.deg[n] = min(d, 255); }); }
  get count() { let n = 0; for (const r of this.all) if (r.on) n++; return n; }
  step(dt: number) {
    this.tick++; if ((this.clock -= dt) < 0) { this.clock = .22; this.fill(); } for (const r of this.all) if (r.on) { if ((this.tick + r.id * 3) % TICK === 0) this.think(r, dt * TICK); this.ride(r, dt); }
  }
  // ---------------------------------------------------------------- the way
  private spot(e: Edge, s: number) { const at = e.at, p = e.pts; let k = 0; while (k < at.length - 2 && at[k + 1] < s) k++; const l = at[k + 1] - at[k] || 1, f = (s - at[k]) / l; DX = (p[k * 2 + 2] - p[k * 2]) / l; DZ = (p[k * 2 + 3] - p[k * 2 + 1]) / l; X = p[k * 2] + DX * f * l; Z = p[k * 2 + 1] + DZ * f * l; }
  /** Metres from a node at which the open street ends. */ private back(e: Edge, node: number) { const raw = e.a === node ? e.sa : e.sb, o = e.a === node ? e.sb : e.sa, m = this.deg[node] > 2 || this.g.ctl[node] ? max(raw, 3) : max(min(raw, 6), 3); return min(m, max(.5, e.len * (m / (m + max(o, 3))) - .5)); }
  /** Where one rides, u metres along the edge in the direction of travel. */
  private lane(r: Rider, u: number) { this.spot(r.e, r.way > 0 ? u : r.e.len - u); if (r.way < 0) { DX = -DX; DZ = -DZ; } X -= DZ * r.off; Z += DX * r.off; }
  private lay(r: Rider, x: number, z: number, lev: number) {
    const h = ++r.head, a = r.px, b = r.pz; a[h & W] = x; b[h & W] = z; r.lev[h & W] = lev; r.slim[h & W] = this.slim[r.e.id]; r.lim[h & W] = 99; if (h - r.tail < 4) return;
    const x0 = a[h - 4 & W], z0 = b[h - 4 & W], x1 = a[h - 2 & W], z1 = b[h - 2 & W], t = abs(wrap(atan2(x - x1, z - z1) - atan2(x1 - x0, z1 - z0))) / 2, v = t < .012 ? 99 : max(1.9, sqrt((r.sort === 1 ? 2.6 : 2) / t)); r.lim[h - 2 & W] = v; if (v < r.lim[h - 3 & W]) r.lim[h - 3 & W] = v;
  }
  private enter(r: Rider, e: Edge, way: number, u: number) { r.e = e; r.way = way; r.u = u; r.off = side(e, way); const end = e.len - this.back(e, way > 0 ? e.b : e.a), span = max(.2, end - u), n = max(1, round(span)); r.du = span / n; r.left = n; }
  private extend(r: Rider) {
    const e = r.e; if (r.left-- > 0) { r.u += r.du; this.lane(r, r.u); this.lay(r, X, Z, e.bridge ? this.g.level(e, r.way > 0 ? r.u : e.len - r.u) : NaN); return; }
    // over the crossing
    this.lane(r, r.u); const node = r.way > 0 ? e.b : e.a; let x0 = X, z0 = Z, tx = DX, tz = DZ; const l0 = e.bridge ? this.g.level(e, r.way > 0 ? r.u : e.len - r.u) : NaN, k = this.choose(r, node, tx, tz); if (k < 0) { r.end = true; r.left = 0; return; }
    const o = this.g.edges[k], way = o.a === node ? 1 : -1; this.enter(r, o, way, this.back(o, node)); this.lane(r, r.u);
    // on the inside of a bend the new lane may begin before the old one ends: cut back the one, begin later on the other
    for (let q = 0; q < 10 && (X - x0) * tx + (Z - z0) * tz < 1.2; q++) { if (q % 2 === 0 && r.head > r.s + 3 && r.head > r.tail + 3) { r.head--; x0 = r.px[r.head & W]; z0 = r.pz[r.head & W]; const ax = x0 - r.px[r.head - 1 & W], az = z0 - r.pz[r.head - 1 & W], l = hypot(ax, az) || 1; tx = ax / l; tz = az / l; } else if (r.left > 2) { r.u += r.du; r.left--; } this.lane(r, r.u); }
    const at = r.head - 3.3, x3 = X, z3 = Z, ux = DX, uz = DZ, d = hypot(x3 - x0, z3 - z0), q = d * .39, x1 = x0 + tx * q, z1 = z0 + tz * q, x2 = x3 - ux * q, z2 = z3 - uz * q; let len = 0, a = x0, b = z0;
    for (let i = 1; i <= 16; i++) { bez(i / 16, x0, z0, x1, z1, x2, z2, x3, z3); len += hypot(X - a, Z - b); a = X; b = Z; } const n = max(1, round(len)), dl = len / n, l1 = o.bridge ? this.g.level(o, way > 0 ? r.u : o.len - r.u) : NaN; let c = 0, m = 1; a = x0; b = z0;
    for (let i = 1; i <= 64 && m < n; i++) { bez(i / 64, x0, z0, x1, z1, x2, z2, x3, z3); c += hypot(X - a, Z - b); a = X; b = Z; if (c >= dl * m) { this.lay(r, X, Z, l0 === l0 && l1 === l1 ? l0 + (l1 - l0) * m / n : NaN); m++; } } this.lay(r, x3, z3, l1);
    const ctl = this.g.ctl[node], deep = this.deg[node]; if (!ctl && deep <= 2) return; if (r.gn === 6) return; const g = r.gates[(r.g0 + r.gn++) % 6], t = wrap(atan2(ux, uz) - atan2(tx, tz)); g.at = at; g.out = r.head + 1; g.node = node; g.edge = e.id; g.ctl = ctl; g.turn = t > .6 ? -1 : t < -.6 ? 1 : 0; g.go = false; g.stood = 0; g.minor = rank(e) <= rank(o) && this.crosses(node, e);
  }
  /** Is there a bigger street to cross? */ private crosses(node: number, e: Edge) { for (const k of this.g.out[node]) { const o = this.g.edges[k]; if (o.ride && o.name !== e.name && rank(o) >= rank(e)) return true; } return false; }
  /** Which street next: mostly straight on, rather where others ride, hardly ever up a steep one. */
  private choose(r: Rider, node: number, tx: number, tz: number) {
    const g = this.g, c = this.cand, w = this.wgt; let n = 0, sum = 0; for (const k of g.out[node]) { const o = g.edges[k]; if (n === 8 || o === r.e || !o.ride || o.tunnel || o.len < 5 || o.cls === 'trunk') continue; const way = o.a === node ? 1 : -1; if (way < 0 && o.oneway) continue; if (this.deg[way > 0 ? o.b : o.a] < 2) continue;
      this.spot(o, way > 0 ? min(3, o.len) : max(o.len - 3, 0)); const f = (DX * tx + DZ * tz) * way; if (f < -.6) continue; const right = (DZ * tx - DX * tz) * way, y0 = this.a.has(X, Z) ? this.a.height(X, Z) : NaN; this.spot(o, way > 0 ? min(o.len, 70) : max(0, o.len - 70)); const up = y0 === y0 && this.a.has(X, Z) ? (this.a.height(X, Z) - y0) / min(o.len, 70) : 0;
      const v = (f > .75 ? 4.5 : right > 0 ? 1.1 : this.g.ctl[node] === 2 ? .45 : .8) * (this.pop[k] + .04) * (up > .14 ? .02 : up > .09 ? .12 : up > .05 ? .5 : 1) + 1e-4; c[n] = k; w[n++] = v; sum += v; }
    let q = random() * sum; for (let k = 0; k < n; k++) if ((q -= w[k]) <= 0) return c[k]; return n ? c[n - 1] : -1;
  }
  // ---------------------------------------------------------------- coming and going
  /** How many are wanted here, and one more if there are too few. */
  private fill() {
    const c = this.a.at, g = this.g; if (++this.round > 65000) { this.round = 1; this.mark.fill(0); } let sum = 0; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const k of g.around(c.x + i * 64, c.z + j * 64)) if (this.mark[k] !== this.round) { this.mark[k] = this.round; const e = g.edges[k]; sum += this.pop[k] * min(e.len, 150); }
    this.want = min(this.most, sum * hourly(this.a.hour()) / 21); const n = this.count; if (n > this.most) { for (const r of this.all) if (r.on && !r.dead && !this.a.seen(r.x, r.z)) { r.dead = .01; break; } } if (n >= floor(this.want + .35)) return; for (let k = 0; k < 5; k++) if (this.spawn()) return;
  }
  private spawn() {
    const { at: c, me } = this.a, moving = me.on && me.speed > 2, far = 48 + random() * 46, way0 = moving ? atan2(sin(me.yaw), -cos(me.yaw)) + (random() + random() - 1) * 1.9 : random() * TAU, x = c.x + sin(way0) * far, z = c.z + cos(way0) * far; let best = -1, bs = 0, bd = 30, bv = 0;
    for (const k of this.g.around(x, z)) { const e = this.g.edges[k], p = this.pop[k]; if (p <= 0 || e.len < 14) continue; const q = e.pts; for (let i = 0; i < e.at.length - 1; i++) { const ax = q[i * 2], az = q[i * 2 + 1], dx = q[i * 2 + 2] - ax, dz = q[i * 2 + 3] - az, l = dx * dx + dz * dz || 1, t = min(max(((x - ax) * dx + (z - az) * dz) / l, 0), 1), d = hypot(x - ax - dx * t, z - az - dz * t); if (d < 30 && d - p * 25 < bd - bv * 25) { bd = d; best = k; bs = e.at[i] + t * sqrt(l); bv = p; } } }
    if (best < 0 || random() > bv * 1.4 + .03) return false; const e = this.g.edges[best]; this.spot(e, bs); const to = (c.x - X) * DX + (c.z - Z) * DZ, way = e.oneway ? 1 : random() < .62 === to > 0 ? 1 : -1, u = min(max(way > 0 ? bs : e.len - bs, 4), e.len - 6); if (u < 4) return false;
    let r: Rider | null = null; for (const q of this.all) if (!q.on) { r = q; break; } if (!r) return false; r.e = e; r.way = way; r.off = side(e, way); this.lane(r, u); const d = hypot(X - c.x, Z - c.z); if (d < 34 || d > 97 || d < 66 && this.a.seen(X, Z) || !this.a.has(X, Z)) return false; const sx = X, sz = Z, h0 = this.a.height(sx - DX * 8, sz - DZ * 8), h1 = this.a.height(sx + DX * 8, sz + DZ * 8), up = (h1 - h0) / 16 * way, hard = abs(up) > .14 ? .06 : up > .09 ? .18 : up > .05 ? .5 : 1; if (random() > hard) return false; for (const q of this.all) if (q.on && hypot(q.x - X, q.z - Z) < 9) return false; const cars = this.a.cars(); for (let k = 0; k < cars.length; k++) if (hypot(cars[k].x - X, cars[k].z - Z) < 4 + (cars[k].len ?? 4.5) / 2) return false;
    const h = this.a.hour(), dine = h > 11 && h < 14 || h > 17 && h < 22, t = random(), sort = t < (dine ? .24 : .36) ? 0 : t < (dine ? .42 : .62) ? 1 : t < (dine ? .8 : .8) ? 2 : 3; this.begin(r, sort, e, way, u); return this.a.mount(r) ? true : (r.on = false);
  }
  /** Puts somebody on the street, already riding. */
  begin(r: Rider, sort: number, e: Edge, way: number, u: number) {
    const f = random(); r.on = true; r.sort = sort; r.seed = random() * 1e6 | 0; r.pref = [4.3 + f * 1.3, 6.2 + f * 1.5, 6 + f * .9, 5.3 + f * 1.3][sort]; r.watts = [150 + f * 60, 220 + f * 90, 420, 380][sort]; r.stops = random() < .3; r.age = r.dead = r.dodge = r.aim = r.hold = r.squeeze = r.up = r.lift = r.idle = r.wob = r.wt = r.look = r.peek = r.stuck = r.steer = r.lean = r.rate = r.grade = r.gn = r.g0 = 0; r.bell = 2 + random() * 3; r.foot = r.end = false; r.push = true; r.crank = random() * TAU; r.turn = 0; r.gear = 3; r.phase = random() * TAU; r.head = r.tail = -1;
    this.enter(r, e, way, max(u - 3, .5)); this.lane(r, r.u); this.lay(r, X, Z, e.bridge ? this.g.level(e, way > 0 ? r.u : e.len - r.u) : NaN); r.tail = 0; r.s = 0; while (r.head < 48 && !r.end) this.extend(r); r.s = min(3, r.head - 1); r.v = r.want = r.pref * .85; const i = floor(r.s); r.x = r.px[i]; r.z = r.pz[i]; r.yaw = atan2(r.px[i + 1] - r.px[i], r.pz[i + 1] - r.pz[i]); this.tell(r);
  }
  drop(r: Rider) { if (!r.on) return; r.on = false; this.a.leave(r); }
  // ---------------------------------------------------------------- deciding how fast, and past whom
  private think(r: Rider, dt: number) {
    const a = this.a, d = hypot(r.x - a.at.x, r.z - a.at.z); if (d > 106 || !a.has(r.x, r.z) || r.dead > .6) return this.drop(r); if (r.end && r.s > r.head - 8 && !r.dead) r.dead = .001; if (r.dead) r.dead += dt; r.age += dt; r.bell -= dt; { const l = r.lev[floor(r.s) & W]; r.up = l === l ? 0 : a.kerb(r.x, r.z); r.w.y = l === l ? l : a.height(r.x, r.z) + r.up; } if (r.peek > 0) r.peek -= dt;
    while (r.head < r.s + 48 && !r.end) this.extend(r); while (r.gn && r.s > r.gates[r.g0].out) { r.g0 = (r.g0 + 1) % 6; r.gn--; }
    { const k = floor(r.s), q = hypot(r.x - r.px[k & W], r.z - r.pz[k & W]); if (q > 2.9 + abs(r.dodge)) { let b = 1e9, at = k; for (let n = max(k - 2, r.tail); n < min(k + 20, r.head - 1); n++) { const e = hypot(r.x - r.px[n & W], r.z - r.pz[n & W]); if (e < b) { b = e; at = n; } } r.s = at; if (b > 6 && !r.dead) r.dead = .001; } } // lost the line: take it up again where it is nearest
    let v = r.pref * (1 + min(max(-r.grade * 6, 0), .55)); v = min(v, 10.5); const i = floor(r.s); for (let k = 0; k < 24; k++) { const l = r.lim[i + k & W]; if (l < 90) v = min(v, sqrt(l * l + 3 * k)); } if (r.end) v = min(v, sqrt(max(0, 3 * (r.head - 1.5 - r.s))));
    let look = 0; for (let k = 0; k < r.gn; k++) {
      const g = r.gates[(r.g0 + k) % 6], q = g.at - r.s; if (q > 34) break; if (q < 13 && g.ctl !== 2 && !r.look) look = sin(r.age * 2.1 + r.phase) * .95; if (g.go || q < -.8) { if (k === 0 && q < 0 && r.s < g.out) v = min(v, g.turn ? 4.2 : 9); continue; }
      let stand = false; if (g.ctl === 2) { const c = a.light(g.node, g.edge); stand = c === 0 || c === 1 && q > r.v * r.v / 5.4; if (!stand && g.turn < 0 && q < 9) stand = !this.free(r, g); if (!stand && q < .6) g.go = true; }
      else if (g.ctl === 1) { v = min(v, sqrt(4.4 + 3 * max(0, q))); if (r.stops && g.stood < .5) { stand = true; if (r.v < .25 && q < 1.6) g.stood += dt; } else if (q < 7) stand = !this.free(r, g); if (!stand && q < .8) g.go = true; }
      else { if (g.minor) v = min(v, sqrt(9 + 3 * max(0, q))); if ((g.minor || g.turn) && q < 9) stand = !this.free(r, g); if (!stand && q < .8) g.go = true; }
      if (stand) v = min(v, q < .15 ? 0 : sqrt(3.4 * max(0, q - .1)));
    } r.look += (look - r.look) * min(1, dt * 5); if (abs(r.look) < .02) r.look = 0;
    v = min(v, this.others(r, dt)); r.want = v < .3 ? 0 : v; if (r.v < .2 && r.want < .2) { r.idle += dt; if (r.idle > .12 && !r.foot) { r.foot = true; a.feet(r); } } else { r.idle = 0; if (r.foot && r.want > 0) { r.foot = false; a.feet(r); } }
    r.stuck = r.v < .3 ? r.stuck + dt : 0; if (r.squeeze > 0) r.squeeze -= dt; else if (r.stuck > 1.6 && this.jam) r.squeeze = 4; if (r.stuck > (this.queue ? 90 : 14) && !a.seen(r.x, r.z)) r.dead = .001;
  }
  /** Is nobody about to be where I am going, in the next seconds? */
  private free(r: Rider, g: Gate) {
    const cars = this.a.cars(), v = max(r.v, 2.4), s0 = r.v < 1 ? r.s : r.s; for (let k = 0; k < cars.length; k++) { const c = cars[k]; if ((c as any) === r.w) continue; const dx = c.x - r.x, dz = c.z - r.z; if (dx * dx + dz * dz > 2500 || c.speed < .7) continue; const sy = c.sy ?? sin(c.yaw ?? 0), cy = c.cy ?? cos(c.yaw ?? 0), same = sy * r.w.sy! + cy * r.w.cy!; if (same > .8 && dx * r.w.sy! + dz * r.w.cy! < 3) continue; const half = (c.len ?? 4.5) / 2 + .9, wide = (c.wide ?? 1.8) / 2 + .7;
      for (let t = .3; t < 3.7; t += .3) { const i = floor(min(s0 + v * t, r.head)); if (i > g.out + 2) break; const ex = r.px[i & W] - c.x - sy * c.speed * t, ez = r.pz[i & W] - c.z - cy * c.speed * t; if (abs(ex * sy + ez * cy) < half && abs(ex * cy - ez * sy) < wide) return false; } } return true;
  }
  /** Everybody on wheels or on foot ahead: how fast one may go because of them, and whom to pass. */
  private others(r: Rider, dt: number) {
    const a = this.a, cars = a.cars(), trams = a.trams(), me = a.me; this.vm = 99; this.need = 0; this.alt = 0; this.gutter = 0; this.jam = this.beside = r.nl = r.nr = false; this.rr = r; const g = r.gn ? r.gates[r.g0] : null; this.queue = !!g && !g.go && g.at - r.s < 30 && g.ctl === 2 && a.light(g.node, g.edge) < 2; this.line = !!g && !g.go && g.at - r.s < 24;
    for (let k = 0; k < cars.length; k++) { const c = cars[k]; if ((c as any) !== r.w) this.meet(c, c.len ?? 4.5, c.wide ?? 1.8, c.speed, c.sy ?? sin(c.yaw ?? 0), c.cy ?? cos(c.yaw ?? 0), 0); }
    for (let k = 0; k < trams.length; k++) { const c = trams[k]; this.meet(c, c.len ?? 12, c.wide ?? 2.6, c.speed, c.sy ?? 0, c.cy ?? 1, c.doors && !c.island ? 2 : 0); } if (me.on) this.meet(me, 1.25, .62, me.speed, sin(me.yaw), -cos(me.yaw), 1); for (const o of a.folk()) if (FOLK.has(o.kind)) this.meet(o as any, o.r * 2, o.r * 2 + .1, 0, r.w.sy!, r.w.cy!, 3);
    // out to the left past somebody slow, if nobody comes from there; back again once past
    r.hold -= dt; const slow = r.squeeze > 0; if (this.gutter < 0 && this.need === 0 && r.aim <= 0) { r.aim = min(r.aim, this.gutter); r.hold = 1.2; } if (r.aim < 0 && !slow) this.vm = min(this.vm, 3.6); if (this.need > 0 && (r.aim >= 0 || r.stuck > 1.5 && r.stuck % 6 < 3)) { if (this.need > r.aim + .1 && this.room(r, this.need)) r.aim = this.need; if (r.aim > 0) r.hold = .7; } else if (r.hold < 0 && !this.beside && !slow) r.aim = 0; if (slow && r.aim <= 0 && this.alt < r.aim - .05) { r.aim = this.alt; r.hold = 1.2; } return slow ? min(this.vm, 1.9) : this.vm;
  }
  private vm = 99; private need = 0; private alt = 0; private gutter = 0; private jam = false; private beside = false; private queue = false; private line = false; private rr!: Rider;
  /** what: 1 the player, 2 a tram with open doors, 3 on foot. */
  private meet(c: { x: number; z: number }, len: number, wide: number, speed: number, sy: number, cy: number, what: number) {
    const r = this.rr, dx = c.x - r.x, dz = c.z - r.z; if (abs(dx) > 26 || abs(dz) > 26) return; const w = r.w, fwd = dx * w.sy! + dz * w.cy!; if (fwd < -len / 2 - 2.6) return;
    // which place on the tape is it nearest to, and how far right of it?
    let i = max(0, fwd), j = 0, tx = 0, tz = 0, al = 0, right = 0; for (let q = 0; q < 4; q++) { j = min(floor(r.s + i), r.head - 1); const ax = r.px[j & W], az = r.pz[j & W]; tx = r.px[j + 1 & W] - ax; tz = r.pz[j + 1 & W] - az; const tl = hypot(tx, tz) || 1; tx /= tl; tz /= tl; al = (c.x - ax) * tx + (c.z - az) * tz; right = (c.z - az) * tx - (c.x - ax) * tz; const n = min(max(j + al - r.s, 0), 27); if (abs(n - i) < .6) { i = n; break; } i = n; } if (i > 0 && abs(al) > 1.7) return;
    const ca = sy * tx + cy * tz, sa = sqrt(max(0, 1 - ca * ca)), hl = (len * abs(ca) + wide * sa) / 2, hw = (len * sa + wide * abs(ca)) / 2, on = i > 0 ? i : fwd, slow = r.squeeze > 0, body = hw + (slow ? .35 : .4), inWay = abs(right) < body, now = abs(right + r.dodge) < body + (what === 1 && !slow ? .12 : 0), v = max(0, speed * ca), gap = on - hl - FRONT[r.sort]; if (on < -hl - 2.6) return; if (what === 0 && len < 2 && abs(on) < 1.9) { const d = right + r.dodge; if (d > 0 && d < 1.05) r.nr = true; else if (d <= 0 && d > -1.05) r.nl = true; }
    if (what === 0 && len < 2 && abs(ca) < .75 && speed > 1 && gap > -.3 && gap < 9) { const rs = speed * (cy * tx - sy * tz), tc = abs(rs) > .5 ? -right / rs : 99, tm = gap / max(r.v, 1); if (tc > -.35 && abs(tc - tm) < 1.1 && (tm > tc + .04 || tm > tc - .04 && (c as any).id < w.id)) this.vm = min(this.vm, sqrt(max(0, 3.4 * (gap - .9)))); } // our ways cross: who comes later lets the other through
    if (r.dodge > .3 && on < hl + 3 + r.v && v < r.v + .8 && inWay) this.beside = true; // still beside or before me: I stay out
    if (on < hl + .6) { if (inWay || abs(right) < body + .5) this.beside = true; if (gap < -1.2) { if (what === 0 && len < 2 && ca > .5 && speed > .8 && on > (((c as any).id < w.id) ? -.3 : .3) && abs(right + r.dodge) < body + .1) this.vm = min(this.vm, max(1.2, v - 1.2)); return; } } // two whose ways join: the hinder one falls back
    if (what === 2 && right < 0 && right > -5 && gap > -1) { this.vm = min(this.vm, sqrt(max(0, 3.6 * (gap - 1)))); return; }
    if (what === 3 && inWay && gap < 11) { this.vm = min(this.vm, gap < 1 ? 0 : max(1.3, sqrt(3 * (gap - 1)))); if (gap < 8 && r.bell < 0) { r.bell = 8; this.a.ring(r); } if (abs(right) < .5) return; }
    if (now && what === 0 && r.stuck > 5 && speed < .3 && ca < .6 && len < 2 && (c as any).id > r.w.id) return; // two who wait for each other
    if (now) { if (v < .5 && (what === 1 || len > 2)) this.jam = true; const keep = .7 + (what === 1 ? .5 : 0) + .25 * v; this.vm = min(this.vm, gap < keep && v < .4 ? 0 : gap < keep ? v * .8 : sqrt(v * v + 3 * (gap - keep))); if (what === 1 && gap < 9 && r.v > v + .3 && r.bell < 0) { r.bell = 7 + random() * 4; this.a.ring(r); } }
    const line = what === 0 && len > 2 && right < .1 && v < 2.5; // cars that wait in their lane: past them along the kerb if there is room, else behind them like everybody
    if (line && inWay && ca > .8 && gap < 5 + r.v * 1.6) { const q = -(hw + .42 + right); if (q > -.68 && q < 0) { this.gutter = min(this.gutter, q); return; } if (r.stuck < 20) return; }
    if (inWay && (ca > -.3 || speed < .3 && r.stuck > 3) && v < r.pref - .9 && gap < 5 + r.v * 1.6 && !(v < 1.2 && what !== 1 && (this.queue || this.line && len < 2))) { const open = r.stuck > 4 && r.gn > 0 && r.gates[r.g0].go, n = hw + .78 - right; /* on a crossing there is room to go round a car that stands across */ if (n > 0 && n < (open ? 4 : 2.7) && !(r.slim[floor(r.s) & W] && r.stuck < 4)) this.need = max(this.need, n); if (v < .5 && right < .35 && (what === 1 || len > 2)) { const q = -(hw + .38 + right); if (q > (open ? -3.2 : -.95) && q < 0) this.alt = min(this.alt, q); } }
  }
  /** Can one ride n metres further left for some seconds? */
  private room(r: Rider, n: number) { const g = r.gn ? r.gates[r.g0] : null; const slow = r.squeeze > 0; if (g && g.at - r.s < 6 && r.s < g.out && !slow) return false; const cars = this.a.cars(), w = r.w; for (let k = -1; k < cars.length; k++) { const me = this.a.me, c: Thing = k < 0 ? me : cars[k]; if ((c as any) === w || k < 0 && !me.on) continue; const dx = c.x - r.x, dz = c.z - r.z, on = dx * w.sy! + dz * w.cy!, right = dz * w.sy! - dx * w.cy!, sy = k < 0 ? sin(me.yaw) : c.sy ?? sin(c.yaw ?? 0), cy = k < 0 ? -cos(me.yaw) : c.cy ?? cos(c.yaw ?? 0), v = (sy * w.sy! + cy * w.cy!) * c.speed - r.v; if (right > .2 - (c.wide ?? .6) / 2 - .4 || right < -n - (c.wide ?? .6) / 2 - .5) continue; if (r.stuck > 1.5 && c.speed < .3 && on + (c.len ?? 1.2) / 2 < 0) continue; const half = (c.len ?? 1.2) / 2 + 1.2, a = on, b = on + v * (slow ? 1.1 : 2.6) - (n > 1.2 && k >= 0 && sy * w.sy! + cy * w.cy! < -.3 ? 16 : 0); if (min(a, b) < half + 1 && max(a, b) > -half - 1.5) return false; } if (random() < .7) r.peek = .7; return true; }
  // ---------------------------------------------------------------- riding
  private ride(r: Rider, dt: number) {
    // legs, hills, brakes
    const m = r.sort < 2 ? 88 : r.sort === 2 ? 118 : 96, up = r.grade, hill = G * (up / sqrt(1 + up * up)), drag = .065 + .0034 * r.v * r.v, power = r.watts / m / max(r.v, 1.3), most = min(r.sort === 3 ? 1.5 : 1.15, max(power - hill - drag, r.v < 1.7 ? .5 : -9)), need = (r.want - r.v) * (r.want < r.v ? 4.5 : 1.9); let acc = max(min(need, most), r.want < .05 ? -3.4 : -2.7); if (r.want < .02 && r.v < .3) { r.v = max(0, r.v - 1.6 * dt); acc = 0; } r.push = acc + hill + drag > .1 && r.want > .3; r.v = max(0, r.v + acc * dt);
    // the bars: towards a point on the tape some metres ahead
    { const was = r.dodge, go = r.aim - r.dodge; if (go > 0 ? !r.nl : !r.nr) r.dodge += min(max(go, -.95 * dt), 1.15 * dt) * max(r.squeeze > 0 ? .32 : 0, min(1, r.v / 2.5)); if (r.v < .6) { const d = r.dodge - was; r.x += r.w.cy! * d; r.z -= r.w.sy! * d; } } /* standing, one shuffles over */ const ahead = 1.7 + .5 * r.v, f = min(r.s + ahead, r.head - 1.01), i = floor(f), t = f - i, ax = r.px[i & W], az = r.pz[i & W], tx = r.px[i + 1 & W] - ax, tz = r.pz[i + 1 & W] - az, tl = hypot(tx, tz) || 1, off = -r.dodge + sin(r.age * .55 + r.phase) * .07 + sin(r.age * 1.35 + r.phase * 3) * .03, gx = ax + tx * t - tz / tl * off - r.x, gz = az + tz * t + tx / tl * off - r.z, sy = r.w.sy!, cy = r.w.cy!, lx = gx * cy - gz * sy, d2 = max(gx * gx + gz * gz, 1), lim = min(1.1, 3.2 / max(r.v * r.v, .5));
    let want = atan(min(max(2 * lx / d2, -lim), lim) * L); if (r.v < 2.6 && r.v > .1) want += sin(r.age * 7.3 + r.phase) * .05 * (2.6 - r.v); if (r.wob > 0) { r.wt += dt; r.wob = max(0, r.wob - dt * .75); want += sin(r.wt * 10) * .42 * r.wob; } if (r.foot) want = r.steer; r.steer += (want - r.steer) * min(1, dt * 8);
    r.rate = r.v * Math.tan(r.steer) / L; r.yaw = wrap(r.yaw + r.rate * dt); const s1 = sin(r.yaw), c1 = cos(r.yaw); r.x += s1 * r.v * dt; r.z += c1 * r.v * dt; r.w.sy = s1; r.w.cy = c1;
    { const k = floor(r.s), ex = r.px[k + 1 & W] - r.px[k & W], ez = r.pz[k + 1 & W] - r.pz[k & W], el = hypot(ex, ez) || 1, on = ((r.x - r.px[k & W]) * ex + (r.z - r.pz[k & W]) * ez) / (el * el); r.s = min(max(r.s, k + min(on, 1.5)), r.head - 1.02); }
    r.lean += (atan(r.v * r.rate / G) * .92 - r.lean) * min(1, dt * 6); r.m.spin += r.v * dt / RADIUS[r.sort]; if (r.m.spin > 1e4) r.m.spin -= TAU * 1500;
    // cranks: in the gear that suits the legs; when rolling they come to rest level
    if (r.sort < 3) { const rpm = r.v / GEARS[r.gear] * 60; if (rpm > 88 && r.gear < 6) r.gear++; else if (rpm < 58 && r.gear > 0) r.gear--; const level = abs(cos(r.crank)) < .12, go = r.push ? r.v / GEARS[r.gear] * TAU : r.foot || level ? 0 : 2.2; r.turn += (go - r.turn) * min(1, dt * (go ? 5 : 14)); r.crank = (r.crank + r.turn * dt) % TAU; }
    this.tell(r);
  }
  private tell(r: Rider) { const w = r.w, a = r.solids[0], b = r.solids[1]; w.sy = sin(r.yaw); w.cy = cos(r.yaw); w.x = r.x + w.sy * MID[r.sort]; w.z = r.z + w.cy * MID[r.sort]; w.yaw = r.yaw; w.speed = r.v; a.x = r.x + w.sy! * .62; a.z = r.z + w.cy! * .62; b.x = r.x - w.sy! * .1; b.z = r.z - w.cy! * .1; }
  /** Somebody ran into this one, or grazed him. */
  bump(r: Rider, speed: number) { if (r.wob > .5) return; r.wob = min(1, .45 + speed * .08); r.wt = random() < .5 ? 0 : PI / 10; r.v *= .45; this.a.cry(r); }
  /** Stands where: heights of both wheels. */
  place(r: Rider, dt: number) {
    const m = r.m, sy = r.w.sy!, cy = r.w.cy!, f = AXLES[r.sort * 2], b = AXLES[r.sort * 2 + 1], k = floor(r.s), l = r.lev[k & W], a = this.a; let yf: number, yb: number; if (l === l) { const l1 = r.lev[k + 1 & W], g = l1 === l1 ? l1 - l : 0, t = r.s - k; yf = l + g * (t + f); yb = l + g * (t + b); } else { r.lift += (r.up - r.lift) * min(1, dt * 9); yf = a.height(r.x + sy * f, r.z + cy * f) + r.lift; yb = a.height(r.x + sy * b, r.z + cy * b) + r.lift; }
    const g = (yf - yb) / (f - b); m.x = r.x; m.z = r.z; m.y = yb - g * b; r.solids[0].y = r.solids[1].y = m.y; m.yaw = r.yaw; const q = min(1, dt * 12); r.grade += (g - r.grade) * q; m.rx = -atan(g); m.rz = -r.lean + (r.push && !r.foot ? sin(r.crank) * .012 * (1 + min(max(r.grade, 0) * 14, 2)) : 0) - r.wob * sin(r.wt * 10 - .7) * .13; m.steer = r.steer; m.crank = r.crank; m.speed = r.v; m.fade = max(0, min(1, r.age / .6, (105 - hypot(r.x - a.at.x, r.z - a.at.z)) / 8, r.dead ? 1 - r.dead / .55 : 1));
  }
}
const RADIUS = [.345, .337, .35, .112], /** From the saddle's foot to the nose, and to the middle. */ FRONT = [1.15, 1.09, 1.18, .66], MID = [.27, .25, .27, .045], /** Front and rear axle, metres ahead of the saddle's foot, kind by kind. */ AXLES = [.8, -.265, .752, -.245, .83, -.285, .545, -.455];
const RANK: Record<string, number> = { trunk: 6, primary: 5, secondary: 4, tertiary: 3, unclassified: 1.5, residential: 1.5, living_street: 1 }, rank = (e: Edge) => RANK[e.cls] ?? 1;
function bez(t: number, x0: number, z0: number, x1: number, z1: number, x2: number, z2: number, x3: number, z3: number) { const u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t; X = a * x0 + b * x1 + c * x2 + d * x3; Z = a * z0 + b * z1 + c * z2 + d * z3; }
