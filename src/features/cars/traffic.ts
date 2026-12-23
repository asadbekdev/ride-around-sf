/** The cars that drive. No drawing in here and nothing thrown away per step: robots run it many times faster than real time, and tools/cars/drive.mjs without a browser.
 *  Every car lays a tape of points one metre apart along its lane, over the next crossings and a little behind itself; both axles run on that tape. Lanes, stop lines, signals, right of way and other cars only decide how fast it unrolls.
 *
 *  FOR OTHERS (`ctx.traffic`, there from cars' init on; forward = (sin yaw, cos yaw), its right hand side = (-cos yaw, sin yaw)):
 *  - `cars`   READ only: everything that moves on the road, { id, x, y, z, yaw, speed, kind, lamps } and mostly also len, wide, sy, cy. Ask for `ctx.traffic.cars` again each time (cable cars put their own array there at 'ready'). A car's `lamps`: 1 brakes, 2 left, 4 right, 6 hazards, 8 low beam. Buses and coaches carry `doors` 0..1.
 *  - `wheels` WRITE: bicycles, delivery riders, other scooters. Push your object once, splice it out when it leaves, keep its fields up to date in your `step`; nothing else to do: `cars` shows it by itself and cable cars see it too. Type `Wheel` below: { id, x, y, z, yaw, speed, kind: 'bicycle' | 'scooter', lamps: 0 }, optional len (1.8), wide (.65). Keep to the bike lane or to within about 1.4 m of the right kerb or of the parked cars, ride with the traffic, up to about 60 of them and only within 250 m of the rider (y counts: put the real height there).
 *    Motor cars then: stay behind at the wheel's speed, pass at most 5 m/s faster with 1 m of room when the lane or the other side is free, do not turn right across it, let it go first at stop signs, never drive through it. You: stop at red and for cars ahead (`len`, `wide`, `sy`, `cy`).
 *    Wrapping `ctx.traffic.cars` like cablecar does is understood as well (kinds 'bicycle' and 'scooter' are looked up there), but `wheels` is simpler. Never do both.
 *  - `trams`  WRITE: what runs on rails and does not steer: cable cars, streetcars. Push once while near the rider (345 m), splice out. Type `Tram` below: { x, z, sy, cy, len, wide, speed, px, pz, n } where px/pz = its way ahead, points 2 m apart, n of them (0 while it stands for longer), plus optional `kind: 'streetcar'`, `y`, `doors` 0..1 and `island` (true where people step onto an island in the street).
 *    Motor cars give way to it, wait behind it, and while `doors` > 0 without an island nobody drives past on its right (door) side: those behind the tail stop there, those already beside it go on. You: look for motor cars on the rails yourself (`cars` with `len`), a car may stand there at a red light.
 *  - `halts`  READ: `Halt[]` (src/core/guests.ts), stops being served within 120 m of the rider. x, z = on the pavement at the kerb beside the front door, yaw = the way the bus faces. An entry is there from the moment the bus begins to pull in until it leaves, always the same object, so people can gather in time; `open` 1 while the doors are open (missing in entries of others: then they are), `id` = the stop, `car` = the bus. Streetcars may push their own (kind 'streetcar') and splice them out.
 *  - events: `doors` { x, z, kind: 'bus' | 'coach' | 'streetcar', open } (reused object), `honk` the car itself, `car-near` { id, x, z, speed }. */
import type { Edge, Graph } from '../../core/graph'; import * as Kinds from './kinds'; import { quat, STRIDE, type Parked } from './build'; import type { Stop, Stops } from './stops'; import type { Halt } from '../../core/guests';
const { BUS, KINDS, TAXI, colour, onRoad } = Kinds, ROBO: number = (Kinds as any).ROBO ?? -1, COACH: number = (Kinds as any).COACH ?? -1;
const N = 256, M = N - 1, PARK = 2.2, BIKE = 1.65, AHEAD = 72, TICK = 8, { abs, atan2, ceil, cos, exp, floor, hypot, max, min, PI, sin, sqrt } = Math;
const SPEED: Record<string, number> = { trunk: 12.5, primary: 12.5, secondary: 12.1, tertiary: 11.3, residential: 9.5, unclassified: 8.6, living_street: 6.8 }, RANK: Record<string, number> = { trunk: 5, primary: 5, secondary: 4, tertiary: 3, residential: 1.5, unclassified: 1.2, living_street: 1 }, BUSY: Record<string, number> = { trunk: 1, primary: 1, secondary: .9, tertiary: .7, residential: .22, unclassified: .15, living_street: .03 };
const wrap = (a: number) => { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; };
export const NOBODY = 0, CAR = 1, RIDER = 2, THING = 3, LINE = 4, WHEEL = 5;
/** A bus at a stop: on its way to the kerb, standing there, wanting to leave. */ export const PULL = 1, OPEN = 2, LEAVE = 3;
/** What a driverless car is shy of. */ const PLEA = 6, LIVE = new Set(['person', 'dog', 'child']), SHY = new Set(['person', 'dog', 'child', 'tent', 'cart', 'camp', 'tarp', 'stand', 'vendor']);
/** What the cars need to know about the world. */
export interface Around {
  /** Height of the road; false where the land is not loaded. */ height(x: number, z: number): number; has(x: number, z: number): boolean; /** 0 red, 1 yellow, 2 green. */ light(node: number, edge: number, time: number): number;
  rider: { x: number; z: number; yaw: number; speed: number; on: boolean }; /** Where the traffic is wanted, and whether somebody would see a car appear there. */ at: { x: number; z: number }; seen(x: number, z: number): boolean;
  /** Parked cars, by tile. */ lots: () => Iterable<{ x: number; z: number; p: Parked | null }>; solids: Iterable<{ x: number; z: number; r: number; kind: string; ref?: any }>; honk(c: Car): void; join(c: Car): void; leave(c: Car): void;
  /** Is this road, and not pavement? */ road?(x: number, z: number): boolean; /** Hour of the day. */ hour?: number; /** A bus or coach: 1 comes to its stop, 2 opens the doors, 3 closes them, 0 is gone. c.stop is the stop. */ serve?(c: Car, what: 0 | 1 | 2 | 3): void;
}
/** One crossing on a car's tape. i0: stop line, c0..c1: the way over it. */
class Gate { i0 = 0; c0 = 0; c1 = 0; type = 0; node = 0; edge = 0; turn = 0; minor = false; go = false; t = 0; near = false; /** Driverless cars: how far they are with making up their mind, and seconds left of it. */ mood = 0; look = 0; /** Since when it lets a streetcar go first that waited beside it. */ rail = 0 }
/** A stop that comes up on a bus's tape: where its nose should stand, and how far right of the middle line the lane was laid there. */
class Call { i = 0; off = 0; stop: Stop | null = null }
interface Slow { x: number; z: number; speed: number; len?: number; wide?: number }
const SIGNAL = 2, STOP = 1, FREE = 0;
/** A cable car near the rider (src/features/cablecar): a box, and points 2 m apart along the way it is about to take. Set from outside. */
export interface Tram { x: number; z: number; sy: number; cy: number; len: number; wide: number; speed: number; px: Float32Array; pz: Float32Array; n: number; /** 'streetcar' or 'cablecar'. */ kind?: string; y?: number; /** 0..1, open: nobody drives past on its right. */ doors?: number; /** People step onto an island: the lane beside it stays free. */ island?: boolean }
/** A bicycle or a scooter, set from outside (src/features/wheels). */
export interface Wheel { id: number; x: number; y: number; z: number; yaw: number; speed: number; kind: 'bicycle' | 'scooter' | string; lamps?: number; len?: number; wide?: number; sy?: number; cy?: number }
type Box = { x: number; z: number; sy: number; cy: number; len: number; wide: number };
let ids = 0;
export class Car {
  id = 0; x = 0; y = 0; z = 0; /** forward = (sin yaw, cos yaw) */ yaw = 0; speed = 0; kind = ''; k = 0; look = 0; q = new Float32Array(4); steer = 0; spin = 0; lamps = 0; /** 0..1: fades in and out */ here = 0; gone = false;
  acc = 0; s = 0; head = 0; len = 0; wide = 0; hurry = 1; arc = 0; along = 0; next = -1; off = 0; room = 0; aim = 0; passing = 0; wait = 0; stall = 0; who = NOBODY; gap = 99; other: Car | null = null; /** Whom it would have touched; until when it may squeeze past a bicycle at its side. */ hit: Car | null = null; /** The bicycle at its side that it must not brush. */ rub: Wheel | null = null; nudge = 0; /** Metres left to reverse; until when it then waits. */ back = 0; hold = 0; /** Long ones swing out to the left in a turn, or a corner of them brushes the parked cars. */ swing = 0; blind = false; /** For index.ts: its circles are in the way of the rider; the rider has been told of it. */ solid = false; near = false; turning = 0; roll = 0; pitch = 0; sy = 0; cy = 1; braking = 0; free = 0;
  px = new Float32Array(N); pz = new Float32Array(N); bx = new Float32Array(N); bz = new Float32Array(N); lx = new Float32Array(N); lz = new Float32Array(N); py = new Float32Array(N); tilt = new Float32Array(N); vl = new Float32Array(N); to = new Float32Array(N); rm = new Float32Array(N);
  /** 0 car, 1 bus, 2 coach (tech shuttle), 3 driverless. */ role = 0; /** Seconds it has stood. */ idle = 0; /** Why it may not cross (see may()), and because of whom. */ no = 0; whom: Car | null = null; /** Seconds it has waited at the line while others kept coming: from PLEA on they let it in. */ wish = 0; /** What it is passing. */ past: Slow | null = null; thing = { x: 0, z: 0, speed: 0, len: 0, wide: 0 };
  /** Bus: PULL, OPEN, LEAVE; the stop; where on the tape the nose stands; metres to the right of the lane there; clock of the present duty. */ duty = 0; stop: Stop | null = null; mark = 0; slid = 0; t = 0; dwell = 0; open = 0; /** 0..1 */ doors = 0; calls = [new Call(), new Call(), new Call(), new Call()]; nc = 0; pull = 0; /** For index.ts: what others see of it. */ halt: (Halt & { open: number; car: Car; id: number }) | null = null;
  /** Driverless: 0..1 how careful; seconds it has stood for no good reason; seconds left of standing with the hazards on, of a stop for somebody near its way and where; when it may do the next of each. */ temper = 0; fuss = 0; hazard = 0; pause = 0; shyAt = 0; calm = 0; brave = 0; own = false;
  gates = [new Gate(), new Gate(), new Gate(), new Gate()]; ng = 0; circles: { x: number; z: number; r: number; kind: string; ref: any; o: number }[] = [];
  /** Tail on the tape. */ get tail() { return this.s - this.len / 2; } get nose() { return this.s + this.len / 2; }
}
export class Traffic {
  cars: Car[] = []; trams: Tram[] = []; wheels: Wheel[] = []; stops: Stops | null = null; /** How many driverless cars, and which bodies they and the shuttles have (tests put others in). */ robos = 99; robo = ROBO; coach = COACH; private pool: Car[] = []; want = 60; buses = 4; clock = 0; on = false; /** Called before each step to bring `Around` up to date. */ before: (() => void) | null = null; private seed = 12345; private n = 0; private ok: Uint8Array; private lo: Float32Array; private hi: Float32Array; private nl: Uint8Array; private hs: Float32Array; private he: Float32Array; private s0: Float32Array; private s1: Float32Array; private rank: Float32Array; private deg: Uint8Array; private fit: Uint8Array; private top: Float32Array; private fx = 1e9; private fz = 1e9; stats = { spawned: 0, freed: 0, passed: 0, served: 0, shy: 0, hazards: 0 };
  constructor(private g: Graph, private w: Around) {
    const E = g.edges, n = E.length, ok = this.ok = new Uint8Array(n * 2), lo = this.lo = new Float32Array(n * 2), hi = this.hi = new Float32Array(n * 2), nl = this.nl = new Uint8Array(n * 2), hs = this.hs = new Float32Array(n * 2), he = this.he = new Float32Array(n * 2), s0 = this.s0 = new Float32Array(n * 2), s1 = this.s1 = new Float32Array(n * 2), rank = this.rank = new Float32Array(n), deg = this.deg = new Uint8Array(g.nx.length), top = this.top = new Float32Array(g.nx.length); this.fit = new Uint8Array(n * 2);
    for (const e of E) { const r = RANK[e.cls]; if (!r || e.tunnel || !e.ride) continue; rank[e.id] = r; for (const v of [e.a, e.b]) { deg[v]++; top[v] = max(top[v], r); } }
    for (const e of E) {
      if (!rank[e.id]) continue; const F = e.id * 2, B = F + 1, spare = e.wl + e.wr - e.lanes * 3 - (e.bike ? 1.7 : 0) - (e.rail === 1 && e.lanes < 3 ? 3 : 0), pr = spare >= 1.9 && !e.bridge ? PARK : 0, pl = spare >= 3.8 && !e.bridge ? PARK : 0; let br = e.bike ? BIKE : 0, bl = e.bike && !e.oneway ? BIKE : 0, R = e.wr - pr - br - (pr ? 0 : .35), L = -e.wl + pl + bl + (pl ? 0 : .35);
      if (R - L < (e.oneway ? 2.6 : 5.2)) { R = e.wr - pr; L = -e.wl + pl; } let nb = e.oneway ? 0 : max(1, e.lanes >> 1), nf = max(1, e.lanes - nb); const c0 = !e.oneway && nf !== nb && min(R, -L) > 2.5 ? min(max(L + (R - L) * nb / (nf + nb), L * .5), R * .5) : 0;
      lo[F] = e.oneway ? L : c0; hi[F] = R; lo[B] = -c0; hi[B] = -L; while (nf > 1 && (hi[F] - lo[F]) / nf < 2.75) nf--; while (nb > 1 && (hi[B] - lo[B]) / nb < 2.75) nb--; nl[F] = nf; nl[B] = nb;
      const back = (node: number, raw: number) => deg[node] > 2 || g.ctl[node] ? max(raw, 3) : max(min(raw, 6), 3); let a = back(e.a, e.sa), b = back(e.b, e.sb); const f = min(1, max(.5, e.len - 1) / (a + b)); a *= f; b *= f; s0[F] = a; s1[F] = b; s0[B] = b; s1[B] = a; const w = e.oneway ? 2.5 : 2.3;
      ok[F] = hi[F] - lo[F] >= w && e.len > 3 ? 1 : 0; ok[B] = !e.oneway && hi[B] - lo[B] >= w && e.len > 3 ? 1 : 0; this.edge(e, 0); const x0 = X, z0 = Z; this.edge(e, min(9, e.len)); hs[F] = atan2(X - x0, Z - z0); he[B] = wrap(hs[F] + PI); this.edge(e, e.len); const x1 = X, z1 = Z; this.edge(e, max(0, e.len - 9)); he[F] = atan2(x1 - X, z1 - Z); hs[B] = wrap(he[F] + PI);
    }
    // streets that lead nowhere are left alone
    const list: number[] = []; for (let a = 0; a < n * 2; a++) if (ok[a] && !this.ways(a)) list.push(a); while (list.length) { const a = list.pop()!; if (!ok[a]) continue; ok[a] = 0; const from = a & 1 ? E[a >> 1].b : E[a >> 1].a; for (const k of g.out[from]) for (const b of [k * 2, k * 2 + 1]) if (ok[b] && this.end(b) === from && !this.ways(b)) list.push(b); }
  }
  private rnd() { let t = this.seed = this.seed + 0x6D2B79F5 | 0; t = Math.imul(t ^ t >>> 15, 1 | t); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  private end(a: number) { const e = this.g.edges[a >> 1]; return a & 1 ? e.a : e.b; }
  /** May a car go from one street into another? The turn (left > 0), or 9. */
  private turn(a: number, b: number) { if (!this.ok[b] || a >> 1 === b >> 1) return 9; const e = this.g.edges[b >> 1]; if ((b & 1 ? e.b : e.a) !== this.end(a)) return 9; const t = wrap(this.hs[b] - this.he[a]); return abs(t) < 2.45 ? t : 9; }
  /** The first time a street is used: keeps its lanes clear of the cars that really stand there (roads with two carriageways overlap on paper). */
  private clear(a: number) {
    if (this.fit[a] || !this.ok[a]) return; const e = this.g.edges[a >> 1], p = e.pts; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let i = 0; i < p.length; i += 2) { x0 = min(x0, p[i]); x1 = max(x1, p[i]); z0 = min(z0, p[i + 1]); z1 = max(z1, p[i + 1]); } x0 -= 14; z0 -= 14; x1 += 14; z1 += 14; if (!this.w.has(p[0], p[1]) || !this.w.has(p[p.length - 2], p[p.length - 1])) return; this.fit[a] = 1;
    const d = a & 1 ? -1 : 1, sa = (a & 1 ? this.s1[a] : this.s0[a]) - 6, sb = e.len - (a & 1 ? this.s0[a] : this.s1[a]) + 6, mid = e.oneway ? (this.lo[a] + this.hi[a]) / 2 : this.lo[a] + .4; let lo = max(this.lo[a], .15 - this.twin(a) / 2), hi = this.hi[a];
    for (const l of this.w.lots()) { if (!l.p || l.x > x1 || l.z > z1 || l.x + 256 < x0 || l.z + 256 < z0) continue; const c = l.p.cars; for (let k = 0; k < l.p.n; k++) {
      const o = k * STRIDE, x = l.x + c[o], z = l.z + c[o + 2]; if (x < x0 || x > x1 || z < z0 || z > z1) continue; let best = 14, s = 0, side = 0; for (let q = 0; q < e.at.length - 1; q++) { const ax = p[q * 2], az = p[q * 2 + 1], dx = p[q * 2 + 2] - ax, dz = p[q * 2 + 3] - az, L = hypot(dx, dz) || 1, t = min(max(((x - ax) * dx + (z - az) * dz) / (L * L), 0), 1), r = hypot(x - ax - dx * t, z - az - dz * t); if (r < best) { best = r; s = e.at[q] + t * L; side = ((z - az) * dx - (x - ax) * dz) / L; } }
      if (best >= 14 || s < sa || s > sb) continue; const r = side * d, h = KINDS[c[o + 9]].wide / 2 + .12; if (r > mid) hi = min(hi, r - h); else if (e.oneway) lo = max(lo, r + h); } }
    this.lo[a] = lo; this.hi[a] = hi; while (this.nl[a] > 1 && (hi - lo) / this.nl[a] < 2.75) this.nl[a]--; if (hi - lo < 2.3) this.ok[a] = 0;
  }
  /** How far to the left the nearest street in the other direction runs that is drawn for itself (its middle line): what lies between belongs to both by half. */
  private twin(a: number) {
    const e = this.g.edges[a >> 1], p0 = this.s0[a] + 3, p1 = e.len - this.s1[a] - 3; let best = 99; for (let i = 0, n = min(6, max(1, ceil((p1 - p0) / 12))); i <= n; i++) {
      this.lane(a, p0 + (p1 - p0) * i / n, 0); const x = X, z = Z, dx = DX, dz = DZ; for (const k of this.g.around(x, z)) { const f = this.g.edges[k]; if (f === e || !this.rank[k] || !this.ok[k * 2] && !this.ok[k * 2 + 1] || f.bridge !== e.bridge) continue; const p = f.pts; for (let q = 0; q < p.length - 2; q += 2) {
        const ux = p[q + 2] - p[q], uz = p[q + 3] - p[q + 1], L = hypot(ux, uz) || 1, dot = (ux * dx + uz * dz) / L; if (dot > -.8 && (f.oneway || dot < .8)) continue; const t = ((x - p[q]) * ux + (z - p[q + 1]) * uz) / (L * L); if (t < 0 || t > 1) continue; const d = (p[q] + ux * t - x) * dz - (p[q + 1] + uz * t - z) * dx; if (d > .3 && d < best) best = d; } } } return best;
  }
  private ways(a: number) { let n = 0; for (const k of this.g.out[this.end(a)]) { if (this.turn(a, k * 2) < 9) n++; if (this.turn(a, k * 2 + 1) < 9) n++; } return n; }
  private choose(a: number, kind: number) {
    const o = this.g.out[this.end(a)], E = this.g.edges, me = E[a >> 1], bus = kind === BUS || KINDS[kind].len > 6, L = this.stops, own = kind === BUS ? L?.line : kind === this.coach ? L?.shuttle : null; let sum = 0, best = -1; for (let i = 0; i < o.length; i++) for (let d = 0; d < 2; d++) { const b = o[i] * 2 + d; this.clear(b); const t = this.turn(a, b); if (t === 9) continue; const e = E[o[i]], r = this.rank[o[i]]; let w = (abs(t) < .55 ? 5 : t < 0 ? 1.4 : 1) * r * r * (e.name === me.name ? 2 : 1); if (bus) w *= (abs(t) < .55 ? 12 : 1) * (own?.[o[i]] ? 14 : r < 3 ? .02 : own ? .4 : 1) * (this.fits(b) ? 1 : .001); const q = this.queue(b); if (q > 1) w *= q > 4 ? .04 : q > 2 ? .2 : .5; sum += w; if (this.rnd() * sum < w) best = b; } return best;
  }
  /** How many stand at the end of this street: nobody likes to join them. */
  private queue(a: number) { const n = this.end(a), e = a >> 1; let q = 0; for (const c of this.cars) if (c.ng && c.speed < 1.5 && c.gates[0].edge === e && c.gates[0].node === n && !c.gone) q++; return q; }
  /** Wide enough for the long ones, and no cable cars: a bus turning there sweeps over the car that waits at the corner. */
  private fits(a: number) { return this.hi[a] - this.lo[a] >= 3.1 && this.g.edges[a >> 1].rail !== 2; }
  /** Point on a street's middle line -> X, Z. */
  private edge(e: Edge, s: number) { s = min(max(s, 0), e.len); let k = 0; const at = e.at, p = e.pts; while (k < at.length - 2 && at[k + 1] < s) k++; const f = (s - at[k]) / (at[k + 1] - at[k] || 1); X = p[k * 2] + (p[k * 2 + 2] - p[k * 2]) * f; Z = p[k * 2 + 1] + (p[k * 2 + 3] - p[k * 2 + 1]) * f; }
  /** Point of a lane: p metres into the street in the direction of travel, `off` metres right of its middle -> X, Z, DX, DZ (direction). Bends are rounded. */
  private lane(a: number, p: number, off: number) { const e = this.g.edges[a >> 1], s = a & 1 ? e.len - p : p, d = a & 1 ? -1 : 1; this.edge(e, s + 2.5 * d); const x1 = X, z1 = Z; this.edge(e, s - 2.5 * d); let dx = x1 - X, dz = z1 - Z; const l = hypot(dx, dz) || 1, mx = (X + x1) / 2, mz = (Z + z1) / 2; dx /= l; dz /= l; this.edge(e, s); if (s > 2.5 && s < e.len - 2.5) { X = (X + mx) / 2; Z = (Z + mz) / 2; } X -= dz * off; Z += dx * off; DX = dx; DZ = dz; }
  private offset(a: number, lane: number) { const n = this.nl[a], w = (this.hi[a] - this.lo[a]) / n; return this.lo[a] + (n === 1 ? min(w / 2, 2.15) : (lane + .5) * w); }
  private deck(a: number, p: number) { const e = this.g.edges[a >> 1], f = (a & 1 ? e.len - p : p) / e.len; return e.ya + (e.yb - e.ya) * f; }
  private push(c: Car, x: number, z: number, dx: number, dz: number, y: number, tilt: number, v: number, room: number) {
    const i = c.head++, k = i & M; c.bx[k] = x; c.bz[k] = z; c.lx[k] = dz; c.lz[k] = -dx; c.py[k] = y; c.tilt[k] = tilt; c.vl[k] = v; c.rm[k] = room; const q = c.to[k] = c.aim + c.swing; c.px[k] = x + dz * q; c.pz[k] = z - dx * q;
    if (i >= 4) { const a = i - 4 & M, b = i - 2 & M, t = abs(wrap(atan2(x - c.bx[b], z - c.bz[b]) - atan2(c.bx[b] - c.bx[a], c.bz[b] - c.bz[a]))) / 2; if (t > .004) c.vl[b] = min(c.vl[b], max(sqrt(2.3 / t), 3)); }
  }
  /** A bit of land: height and side slope under a point of the tape. */
  private land(x: number, z: number, dx: number, dz: number) { const w = this.w; H = w.height(x, z); TILT = (w.height(x + dz * .8, z - dx * .8) - w.height(x - dz * .8, z + dx * .8)) / 1.6; }
  private lanePoint(c: Car, p: number) { if (c.swing > 0) c.swing = max(0, c.swing - .08); this.lane(c.arc, p, c.off); const e = this.g.edges[c.arc >> 1]; if (e.bridge) { H = this.deck(c.arc, p); TILT = 0; } else { if (!this.w.has(X, Z)) c.blind = true; this.land(X, Z, DX, DZ); } this.push(c, X, Z, DX, DZ, H, TILT, (SPEED[e.cls] ?? 9) * c.hurry, c.room); }
  private bound(c: Car) { const a = c.arc, e = this.g.edges[a >> 1], left = e.oneway ? this.lo[a] + c.wide / 2 + .3 : -this.hi[a ^ 1] + c.wide / 2 + .3; c.room = max(0, c.off - left); }
  /** Unrolls more tape: one metre of lane, or a whole crossing. */
  private extend(c: Car) {
    const a = c.arc, e = this.g.edges[a >> 1], out = e.len - this.s1[a]; if (c.along + 1 <= out) { this.lanePoint(c, ++c.along); return; }
    const b = c.next; if (b < 0) { c.blind = true; return; } const node = this.end(a), cc = this.choose(b, c.k), t = this.turn(a, b), t2 = cc < 0 ? 0 : this.turn(b, cc), n = this.nl[b], was = this.nl[a] > 1 ? round((c.off - this.lo[a]) / ((this.hi[a] - this.lo[a]) / this.nl[a]) - .5) : 0, big = c.wide > 2.2;
    const lane = n === 1 ? 0 : abs(t2) < .55 ? big ? n - 1 : abs(t) < .55 ? min(was, n - 1) : t > 0 ? 0 : n - 1 : t2 > 0 ? 0 : n - 1, off = this.offset(b, lane), o = c.head - 1, x0 = c.bx[o & M], z0 = c.bz[o & M], u0 = -c.lz[o & M], v0 = c.lx[o & M]; let p = this.s0[b], x3 = 0, z3 = 0, u3 = 0, v3 = 0; const f = this.g.edges[b >> 1];
    for (let k = 0; k < 6; k++) { this.lane(b, p, off); x3 = X; z3 = Z; u3 = DX; v3 = DZ; const x = x3 - x0, z = z3 - z0; if (x * u0 + z * v0 > 1.6 && x * u3 + z * v3 > 1.6 || p + 1.5 > f.len - this.s1[b]) break; p += 1.5; }
    const d = hypot(x3 - x0, z3 - z0), h = d * (.33 + .07 * min(1.5, abs(t) / 1.57)), x1 = x0 + u0 * h, z1 = z0 + v0 * h, x2 = x3 - u3 * h, z2 = z3 - v3 * h, y0 = c.py[o & M]; let y3 = 0; if (f.bridge) y3 = this.deck(b, p); else y3 = this.w.height(x3, z3); const hung = e.bridge || f.bridge;
    // the curve in even steps
    let L = 0, ax = x0, az = z0; for (let k = 1; k <= 24; k++) { this.curve(k / 24, x0, z0, x1, z1, x2, z2, x3, z3); L += TAB[k] = hypot(X - ax, Z - az); ax = X; az = Z; } const m = max(1, round(L)), v = min(SPEED[e.cls] ?? 9, SPEED[f.cls] ?? 9) * c.hurry, c0 = c.head - 1; let k = 1, run = 0;
    const plain = this.deg[node] <= 2; const wasRoom = c.room; c.arc = b; c.next = cc; c.along = p; c.off = off; this.bound(c); this.enlist(c, c.head - 1 + m);
    const wide = c.len > 8 && abs(t) > .4 && !c.aim ? min(.75, max(0, off - this.lo[b] - c.wide / 2 + .1)) : 0; for (let i = 1; i <= m; i++) { const s = L * i / m; if (wide) c.swing = wide * ease(i / m); while (k < 24 && run + TAB[k] < s) run += TAB[k++]; const q = min(1, (k - 1 + (s - run) / (TAB[k] || 1)) / 24); this.curve(q, x0, z0, x1, z1, x2, z2, x3, z3); const l = hypot(DX, DZ) || 1; DX /= l; DZ /= l; if (hung) { H = y0 + (y3 - y0) * i / m; TILT = 0; } else this.land(X, Z, DX, DZ); this.push(c, X, Z, DX, DZ, H, TILT, v, plain ? min(wasRoom, c.room) : 0); }
    const ctl = this.g.ctl[node]; if (plain && !ctl) return; const last = c.ng ? c.gates[c.ng - 1] : null, i0 = max(c0 - (ctl ? 4.9 : 1), last ? last.c1 : 0); if (last && i0 - last.c1 < c.len + 1.5) { last.c1 = c.head - 1; if (abs(t) > abs(last.turn)) last.turn = t; return; }
    const g = c.gates[c.ng++]; g.i0 = i0; g.c0 = c0; g.c1 = c.head - 1; g.type = ctl === 2 ? SIGNAL : ctl === 1 ? STOP : FREE; g.node = node; g.edge = e.id; g.turn = t; g.minor = this.rank[e.id] < this.top[node] - 1.6; g.go = g.near = false; g.t = g.mood = g.look = g.rail = 0;
  }
  private curve(t: number, x0: number, z0: number, x1: number, z1: number, x2: number, z2: number, x3: number, z3: number) { const u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t; X = a * x0 + b * x1 + c * x2 + d * x3; Z = a * z0 + b * z1 + c * z2 + d * z3; const e = u * u, f = 2 * u * t, g = t * t; DX = e * (x1 - x0) + f * (x2 - x1) + g * (x3 - x2); DZ = e * (z1 - z0) + f * (z2 - z1) + g * (z3 - z2); }
  /** Sets a car down on its tape: where it is, how it lies, how its front wheels stand. */
  private pose(c: Car) {
    const K = KINDS[c.k], f = c.s + K.front, r = c.s + K.rear, i = floor(f) & M, j = i + 1 & M, u = f - floor(f), k = floor(max(r, 0)) & M, l = k + 1 & M, v = max(r, 0) - floor(max(r, 0)); const fx = c.px[i] + (c.px[j] - c.px[i]) * u, fy = c.py[i] + (c.py[j] - c.py[i]) * u, fz = c.pz[i] + (c.pz[j] - c.pz[i]) * u, rx = c.px[k] + (c.px[l] - c.px[k]) * v, ry = c.py[k] + (c.py[l] - c.py[k]) * v, rz = c.pz[k] + (c.pz[l] - c.pz[k]) * v;
    const dx = fx - rx, dz = fz - rz, d = hypot(dx, dz) || 1, b = K.front - K.rear; c.sy = dx / d; c.cy = dz / d; c.yaw = atan2(dx, dz); c.pitch = (fy - ry) / d; const w = K.front / b; c.x = fx - c.sy * K.front; c.z = fz - c.cy * K.front; c.y = fy + (ry - fy) * w; c.roll = (c.tilt[i] + c.tilt[k]) / 2; c.turning = wrap(atan2(c.px[j] - c.px[i], c.pz[j] - c.pz[i]) - c.yaw);
    for (const o of c.circles) { o.x = c.x + c.sy * o.o; o.z = c.z + c.cy * o.o; }
  }
  /** The turn for drawing (three axes to a quaternion). */
  settle(c: Car) { const n = 1 / hypot(1, c.pitch); AZ[0] = c.sy * n; AZ[1] = c.pitch * n; AZ[2] = c.cy * n; AX[0] = c.cy; AX[1] = c.roll; AX[2] = -c.sy; const d = AX[0] * AZ[0] + AX[1] * AZ[1] + AX[2] * AZ[2]; for (let k = 0; k < 3; k++) AX[k] -= AZ[k] * d; const l = 1 / hypot(AX[0], AX[1], AX[2]); for (let k = 0; k < 3; k++) AX[k] *= l; AY[0] = AZ[1] * AX[2] - AZ[2] * AX[1]; AY[1] = AZ[2] * AX[0] - AZ[0] * AX[2]; AY[2] = AZ[0] * AX[1] - AZ[1] * AX[0]; quat(AX, AY, AZ, c.q, 0); }
  /** First metre of tape (from i on, at most to `to`) that runs into a box; -1 if none. shift: the tape moved to the left. */
  private meets(c: Car, i: number, to: number, x: number, z: number, sy: number, cy: number, hl: number, hw: number, shift = 0, front = 0) {
    for (let k = ceil(i); k <= to; k += 2) { const q = k & M, dx = c.px[q] + c.lx[q] * shift - x, dz = c.pz[q] + c.lz[q] * shift - z, l = dx * sy + dz * cy, w = dx * cy - dz * sy; if (abs(w) < hw && l > -hl && l < hl + front) { if (k > i + 1) { const p = k - 1 & M, ex = c.px[p] + c.lx[p] * shift - x, ez = c.pz[p] + c.lz[p] * shift - z, m = ex * sy + ez * cy; if (abs(ex * cy - ez * sy) < hw && m > -hl && m < hl + front) return k - 1; } return k; } } return -1;
  }
  /** Would its body, overhang and all, brush a streetcar on the way over this crossing: where that stands, or on the metres of track it is about to take? */
  private sweeps(c: Car, g: Gate, o: Tram): boolean {
    if (this.touch(c, o, .12)) return false; const K = KINDS[c.k], stands = o.speed < 2.2, b = SWEPT, q = TRACK; b.len = c.len; b.wide = c.wide; q.wide = o.wide; q.len = 2.4;
    let n = 0; for (; n < o.n - 1; n++) { const x = o.px[n] - c.x, z = o.pz[n] - c.z; if (abs(x * c.sy + z * c.cy) < c.len / 2 + 1 && abs(x * c.cy - z * c.sy) < c.wide / 2 + .3) break; } // from there on it only follows this car
    // both wait for the same light: it goes straight on when we do, though it does not say so yet
    const h = AHEAD_OF; h.sy = o.sy; h.cy = o.cy; h.len = 22; h.wide = o.wide; h.x = o.x + o.sy * (o.len / 2 + 11); h.z = o.z + o.cy * (o.len / 2 + 11); const both = stands && !o.doors && o.n < 8 && !(g.rail && this.clock - g.rail > 25) && o.sy * c.sy + o.cy * c.cy > .7 && !this.touch(c, h, .3);
    for (let s = ceil(c.s) + 1, to = min(c.head - 2 - ceil(K.front), g.c1 + c.len / 2 + 1); s <= to; s++) {
      const f = s + K.front, r = s + K.rear, i = floor(f), k = floor(r), u = f - i, v = r - k, fx = c.px[i & M] + (c.px[i + 1 & M] - c.px[i & M]) * u, fz = c.pz[i & M] + (c.pz[i + 1 & M] - c.pz[i & M]) * u, dx = fx - c.px[k & M] - (c.px[k + 1 & M] - c.px[k & M]) * v, dz = fz - c.pz[k & M] - (c.pz[k + 1 & M] - c.pz[k & M]) * v, d = hypot(dx, dz) || 1;
      b.sy = dx / d; b.cy = dz / d; b.x = fx - b.sy * K.front; b.z = fz - b.cy * K.front; if (stands && this.touch(b, o, .12)) return true; if (both && this.touch(b, h, .05)) { g.rail ||= this.clock; return true; }
      for (let m = 0; m < n; m++) { const ex = o.px[m + 1] - o.px[m], ez = o.pz[m + 1] - o.pz[m], e = hypot(ex, ez) || 1; q.x = o.px[m]; q.z = o.pz[m]; q.sy = ex / e; q.cy = ez / e; if (this.touch(b, q, .05)) return true; }
    } return false;
  }
  /** Do two cars touch, the first one moved forward a little? Separating axes. */
  touch(a: Box, b: Box, grow = 0, ahead = 0) {
    const dx = b.x - a.x - a.sy * ahead, dz = b.z - a.z - a.cy * ahead, al = a.len / 2 + grow, aw = a.wide / 2 + grow, bl = b.len / 2, bw = b.wide / 2; if (dx * dx + dz * dz > (al + bl + 2) ** 2) return false; const c = abs(a.sy * b.sy + a.cy * b.cy), s = abs(a.sy * b.cy - a.cy * b.sy);
    return abs(dx * a.sy + dz * a.cy) < al + bl * c + bw * s && abs(dx * a.cy - dz * a.sy) < aw + bl * s + bw * c && abs(dx * b.sy + dz * b.cy) < bl + al * c + aw * s && abs(dx * b.cy - dz * b.sy) < bw + al * s + aw * c;
  }
  /** Do the ways of two cars over a crossing come too close? */
  private cross(a: Car, g: Gate, b: Car, h: Gate) {
    // side by side out of the same street: whoever is ahead goes first where the lanes come together
    if (g.edge === h.edge && g.node === h.node) { const i = g.c1 & M, j = h.c1 & M, d = (g.c1 - a.s) - (h.c1 - b.s); return h.go && abs(d) < (a.len + b.len) / 2 + 1.5 && b.tail < h.c1 && (a.px[i] - b.px[j]) ** 2 + (a.pz[i] - b.pz[j]) ** 2 < ((a.wide + b.wide) / 2 + .35) ** 2 && this.apart(a, b); } const R = (a.wide + b.wide) / 2 + .5 + (a.len > 8 && abs(g.turn) > .4 || b.len > 8 && abs(h.turn) > .4 ? .5 : 0), R2 = R * R, i0 = max(ceil(g.i0), ceil(a.s)), j0 = max(ceil(h.i0) - 1, ceil(b.tail)); for (let i = i0; i <= g.c1 + 2; i += 2) { const x = a.px[i & M], z = a.pz[i & M]; for (let j = j0; j <= h.c1 + 1; j += 2) { const dx = b.px[j & M] - x, dz = b.pz[j & M] - z; if (dx * dx + dz * dz < R2) return true; } } return false;
  }
  /** Beside each other, not one behind the other. */
  private apart(a: Car, b: Car) { const dx = b.x - a.x, dz = b.z - a.z; return abs(dx * a.cy - dz * a.sy) > (a.wide + b.wide) / 2 - .3; }
  /** May this car leave the stop line now? Leaves the reason in c.no: 1 light, 2 has to stop first, 3 no room beyond, 4 somebody is crossing, 5 not its turn, 6 oncoming, 7 the bigger street goes first, 8 bicycle, 9 rails, 10 rider, 11 lets somebody in who has waited long. */
  private may(c: Car, g: Gate, dist: number) {
    const light = g.type === SIGNAL ? this.w.light(g.node, g.edge, this.clock) : 2, v = c.speed; c.no = 1; c.whom = null; if (light === 0) return false; if (light === 1 && dist > v * v / 6) return false;
    c.no = 2; if (g.type === STOP) { if (!g.t) { if (v < .25 && dist < 3.2) g.t = this.clock; return false; } if (this.clock - g.t < (c.role === 3 ? 1.7 + c.temper * 1.4 : .5 + c.hurry)) { if (this.clock - g.t > 1.4) c.own = true; return false; } }
    // room on the other side?
    const E = g.c1 + c.len + 2.5; for (const o of this.cars) {
      if (o === c || abs(o.x - c.x) > 90 || abs(o.z - c.z) > 90) continue; if (o.speed < 2.2 && this.meets(c, o.speed < .4 ? c.nose + 1 : g.c1 - 1, min(E, c.head - 1), o.x, o.z, o.sy, o.cy, o.len / 2 + .3, (o.wide + c.wide) / 2) >= 0 && !(o.ng && o.gates[0].go && o.idle < 2)) { c.no = 3; c.whom = o; return false; }
      for (let k = 0; k < o.ng; k++) {
        const h = o.gates[k], begs = c.wish > PLEA && !h.go && c.wish > o.wish && (o.speed < .5 || h.i0 - o.nose > o.speed * o.speed / 3 + 1); if (h.go) { if (!this.after(o, c) && this.cross(c, g, o, h)) { c.no = 4; c.whom = o; return false; } continue; } const d = h.i0 - o.nose; if (o.wish > PLEA && o.wish > c.wish && (o.no !== 3 || o.whom && o.whom !== c && o.whom.speed > .3) && dist > v * v / 5 && (h.type !== SIGNAL || this.w.light(h.node, h.edge, this.clock) === 2) && this.cross(c, g, o, h)) { c.no = 11; c.whom = o; return false; } if (h.node !== g.node && !(g.type === SIGNAL && h.type === SIGNAL) || begs) break;
        if (g.type === STOP) { if (h.type === STOP && h.t && o.fuss < 4 && (h.t < g.t || h.t === g.t && o.id < c.id) && d < 4 && this.cross(c, g, o, h)) { c.no = 5; c.whom = o; return false; } }
        else if (g.type === SIGNAL) { if (g.turn > .55 && h.turn < .55 && light === 2 && d / max(o.speed, o.stall > 1 ? .5 : 3.5) < 4.6 && this.cross(c, g, o, h) && this.w.light(h.node, h.edge, this.clock) === 2) { c.no = 6; c.whom = o; return false; } }
        else if (g.minor && !h.minor && d / max(o.speed, 3) < 4.5 && this.cross(c, g, o, h)) { c.no = 7; c.whom = o; return false; } break;
      }
    }
    c.no = 8; // bicycles and scooters: not across the way of one, and not round the corner in front of one that comes up on the right
    for (const o of this.wheels) {
      const dx = o.x - c.x, dz = o.z - c.z; if (abs(dx) > 34 || abs(dz) > 34) continue; const oy = o.sy!, ow = o.cy!, same = oy * c.sy + ow * c.cy; if (g.turn < -.5 && same > .6) { const f = dx * c.sy + dz * c.cy - c.len / 2, l = dz * c.sy - dx * c.cy; if (l > .3 && l < 5 && f < 5 && f > -2 - o.speed * 2.6 && (o.speed > .6 || g.type === SIGNAL && this.clock - (g.t ||= this.clock) < 2.5)) return false; }
      if (o.speed < .3) continue; const R2 = ((c.wide + (o.wide ?? .65)) / 2 + .5) ** 2; for (let i = ceil(max(g.i0 + 1, c.nose + 1)); i <= g.c1 + 1; i += 2) { const x = c.px[i & M], z = c.pz[i & M]; for (let t = 0; t < 3; t += .5) { const ex = o.x + oy * o.speed * t - x, ez = o.z + ow * o.speed * t - z; if (ex * ex + ez * ez < R2 && !(same > .7 && dx * c.sy + dz * c.cy < 0 && abs(g.turn) < .5)) return false; } }
    }
    c.no = 9; // a cable car stops for nobody that it does not have to: it goes first, unless it only waits behind this car
    for (const o of this.trams) { if (abs(o.x - c.x) > 60 || abs(o.z - c.z) > 60) continue; if (this.sweeps(c, g, o)) return false; if (o.speed < 2.2 && this.meets(c, g.c1 - 1, min(E, c.head - 1), o.x, o.z, o.sy, o.cy, o.len / 2 + .3, (o.wide + c.wide) / 2) >= 0) return false; const R2 = ((o.wide + c.wide) / 2 + .15) ** 2; let hit = false; for (let k = 0; k < o.n; k++) { const x = o.px[k], z = o.pz[k], a = (x - c.x) * c.sy + (z - c.z) * c.cy, b = (x - c.x) * c.cy - (z - c.z) * c.sy; if (abs(a) < c.len / 2 + 1 && abs(b) < c.wide / 2 + 1) break; for (let i = ceil(max(g.i0 + 1, c.nose)); i <= g.c1 + 1 && !hit; i += 2) { const dx = c.px[i & M] - x, dz = c.pz[i & M] - z; hit = dx * dx + dz * dz < R2; } if (hit) return false; } }
    c.no = 10; const r = this.w.rider; if (r.on) { const fx = sin(r.yaw) * r.speed, fz = -cos(r.yaw) * r.speed, R2 = (c.wide / 2 + .95) ** 2; for (let i = ceil(max(g.i0 + 1, c.nose + 1)); i <= g.c1 + 1; i += 2) { const x = c.px[i & M], z = c.pz[i & M]; for (let t = 0; t < 3.3; t += .5) { const dx = r.x + fx * t - x, dz = r.z + fz * t - z; if (dx * dx + dz * dz < R2) return false; } } }
    c.no = 0; return true;
  }
  /** Eyes and foot of one driver. */
  private think(c: Car, dt: number) {
    const v = c.speed, nose = c.nose, K = KINDS[c.k], big = c.wide > 2.2, robo = c.role === 3, bus = c.role === 1 || c.role === 2, amax = big ? 1.15 : robo ? 1.15 : 1.9, soft = robo ? 1.5 : 2.4; while (c.ng < 4 && c.head < c.s + (bus ? 92 : AHEAD) && !c.blind) this.extend(c); if (v > .5) c.hit = c.rub = null; c.idle = v < .2 ? c.idle + dt : 0; c.own = false; const end = c.head - 1, look = min(end, nose + v * v / (robo ? 3.2 : 5) + v * 1.7 + 9); c.gap = 99; c.who = NOBODY; c.other = null; let lead = 0;
    // how fast the way ahead lets us go
    let v0 = 99; for (let i = ceil(c.s - 2), to = min(end, c.s + 40); i <= to; i += 2) { const d = max(0, i - c.s - K.front); v0 = min(v0, sqrt(c.vl[i & M] ** 2 + 3.4 * d)); }
    // who is on it
    for (const o of this.cars) { if (o === c) continue; const dx = o.x - c.x, dz = o.z - c.z, R = look - c.s + o.len; if (dx * dx + dz * dz > R * R) continue; const same = o.sy * c.sy + o.cy * c.cy, i = this.meets(c, nose, look, o.x, o.z, o.sy, o.cy, o.len / 2 + .35, (o.wide + c.wide) / 2 + (same < -.7 ? .06 : .28)); if (i >= 0 && i - nose < c.gap) { c.gap = max(0, i - nose); c.who = CAR; c.other = o; const q = i & M, p = i - 1 & M; lead = max(0, o.speed * (o.sy * (c.px[q] - c.px[p]) + o.cy * (c.pz[q] - c.pz[p]))); } }
    let slow: Slow | null = null; for (const o of this.wheels) {
      const dx = o.x - c.x, dz = o.z - c.z, d2 = dx * dx + dz * dz; if (d2 > (look - c.s + 4) ** 2 || o.y !== undefined && abs(o.y - c.y) > 3.5 + sqrt(d2) * .3) continue; const oy = o.sy!, ow = o.cy!, same = oy * c.sy + ow * c.cy, hl = (o.len ?? 1.8) / 2, w = (c.wide + (o.wide ?? .65)) / 2, i = this.meets(c, nose, look, o.x, o.z, oy, ow, hl + .5, w + (same < -.7 ? .15 : robo ? .8 : .6));
      if (i >= 0) { if (i - nose < c.gap) { c.gap = max(0, i - nose); c.who = WHEEL; c.other = null; slow = o; const q = i & M, p = i - 1 & M; lead = max(0, o.speed * (oy * (c.px[q] - c.px[p]) + ow * (c.pz[q] - c.pz[p]))); } }
      else if (same > .5) { const j = this.meets(c, nose - c.len * .8, min(end, nose + 16), o.x, o.z, oy, ow, hl + .5, w + 1.1); if (j >= 0) v0 = min(v0, sqrt((max(o.speed, 1) + (robo ? 2.5 : 4.5)) ** 2 + 3.4 * max(0, j - nose - 2))); }
      // not on the way yet, but soon: who would be there at the same time as it, brakes early, or else is through before it comes
      if (i < 0 && o.speed > .8 && d2 < 900 && (v > .2 || c.idle < 6)) for (let t = .4; t < 2.5; t += .4) {
        const j = this.meets(c, nose, min(end, nose + 4 + v * 2.6), o.x + oy * o.speed * t, o.z + ow * o.speed * t, oy, ow, hl + .3, w + .25); if (j < 0) continue; const q = j - nose, at = q / max(v, 1.5); if (t < at - .7 || t > at + (c.len + 1) / max(v, 2)) continue;
        if (q > v * v / 9 && q < c.gap) { c.gap = q; c.who = WHEEL; c.other = null; slow = null; lead = 0; } break;
      }
    }
    const r = this.w.rider; if (r.on) { const dx = r.x - c.x, dz = r.z - c.z, sy = sin(r.yaw), cy = -cos(r.yaw); if (dx * dx + dz * dz < (look - c.s + 6) ** 2) for (let k = 0; k < 2; k++) { const t = k * .7 * r.speed, i = this.meets(c, nose, look, r.x + sy * t, r.z + cy * t, sy, cy, 1.05, c.wide / 2 + (robo ? .75 : .55)); if (i >= 0 && i - nose < c.gap) { const q = i & M, p = i - 1 & M; c.gap = max(0, i - nose); c.who = RIDER; c.other = null; lead = max(0, r.speed * (sy * (c.px[q] - c.px[p]) + cy * (c.pz[q] - c.pz[p]))); } else if (robo && k === 0) this.shy(c, r.x, r.z, .4, v); } }
    for (const o of this.trams) { const dx = o.x - c.x, dz = o.z - c.z; if (dx * dx + dz * dz > (look - c.s + o.len) ** 2) continue; const i = this.meets(c, nose, look, o.x, o.z, o.sy, o.cy, o.len / 2 + .8, (o.wide + c.wide) / 2 + (o.sy * c.sy + o.cy * c.cy < -.7 ? .06 : .2)); if (i >= 0 && i - nose < c.gap) { c.gap = max(0, i - nose); c.who = THING; c.other = null; const q = i & M, p = i - 1 & M; lead = max(0, o.speed * (o.sy * (c.px[q] - c.px[p]) + o.cy * (c.pz[q] - c.pz[p]))); }
      // people get on and off on its right: nobody drives past there
      if (o.doors && !o.island && dx * dx + dz * dz < 3600 && o.sy * c.sy + o.cy * c.cy > .7 && c.len / 2 - dx * o.sy - dz * o.cy < 2 - o.len / 2) { const a = o.wide / 2 + 1.9, j = this.meets(c, nose, look, o.x - o.cy * a, o.z + o.sy * a, o.sy, o.cy, o.len / 2 + 1.5, 1.7 + c.wide / 2); if (j >= 0 && j - nose < c.gap) { c.gap = max(0, j - nose); c.who = THING; c.other = null; lead = 0; } } }
    let thing: Slow | null = null; for (const o of this.w.solids) { if (o.ref instanceof Car || WHEELS.has(o.kind)) continue; const dx = o.x - c.x, dz = o.z - c.z; if (abs(dx) > 40 || abs(dz) > 40) continue; const i = this.meets(c, nose, look, o.x, o.z, c.sy, c.cy, o.r + .5, o.r + c.wide / 2 + (LIVE.has(o.kind) ? .35 : .1)); if (i >= 0 && i - nose < c.gap) { c.gap = max(0, i - nose); c.who = THING; c.other = null; lead = 0; thing = c.thing; c.thing.x = o.x; c.thing.z = o.z; c.thing.len = c.thing.wide = o.r * 2; } else if (robo && i < 0 && SHY.has(o.kind)) this.shy(c, o.x, o.z, o.r, v); }
    // the next stop line
    let wall = 99; while (c.ng && c.tail > c.gates[0].c1) { const g = c.gates[0]; for (let k = 1; k < 4; k++) c.gates[k - 1] = c.gates[k]; c.gates[3] = g; c.ng--; }
    if (bus) wall = this.serve(c, dt); for (let k = 0; k < c.ng; k++) {
      const g = c.gates[k], d = g.i0 - nose; if (c.duty && c.mark < g.i0 + .2) break; if (g.go) { if (g.type === SIGNAL && d > v * v / 5 + .5 && this.w.light(g.node, g.edge, this.clock) !== 2 || d > .2 && c.idle > 1.5 || g.type === SIGNAL && d > (v < .3 ? -.3 : v * v / 9 + .1) && this.w.light(g.node, g.edge, this.clock) === 0) g.go = false; else continue; } if (d < -1.2) { g.go = true; continue; }
      if (g.type === FREE && !g.go) v0 = min(v0, sqrt((g.minor ? 4 : 7) ** 2 + 3.4 * max(0, d))); if (robo && abs(g.turn) > .5) v0 = min(v0, sqrt(6 + 2 * max(0, d))); if (d < v * v / (robo ? 2.6 : 3.6) + 7 && (k === 0 || c.gates[k - 1].go)) { if (this.may(c, g, d) && (!robo || this.sure(c, g, d, dt))) { g.go = true; if (c.wish > PLEA) for (const o of this.cars) if (o.other === c && o.who === CAR && o.wish < 3 && o.ng && o.gates[0].node === g.node) o.wish = 3; c.wish = 0; continue; } if (v < .3 && d < 3 && c.no > 3 && c.no < 8) c.wish += dt; else if (c.no === 3) c.wish = min(c.wish + dt * .7, PLEA + 3); else if (c.no === 1) c.wish = min(c.wish, 4); if (c.wish > 24) c.wish = 0; } wall = min(wall, max(0, g.i0 - nose)); if (robo && g.mood > 1) v0 = min(v0, .9); break;
    }
    if (robo) { if (c.pause > 0) { const d = max(0, c.shyAt - nose); wall = min(wall, d); c.pause -= v < .3 || d < .5 ? dt : dt * .35; if (v < .3) c.own = true; } if (c.brave > this.clock) v0 = min(v0, 3); if (c.own && v < .3) c.fuss += dt; else if (v > 2) c.fuss = 0; }
    // past somebody who is slower, if the other side is free
    if (!c.passing) { const o = c.other, p: Slow | null = c.gap > 24 || v0 < 5 || c.duty || bus && c.nc && c.calls[0].i < nose + 80 ? null : c.who === RIDER ? r : c.who === WHEEL ? slow : c.who === CAR ? o && (o.duty > PULL || o.fuss > 2.5) ? o : null : c.who === THING && c.idle > 5 ? thing : null; if (p && p.speed < v0 - 1.3) this.overtake(c, v0, p); }
    else { const p = c.past!, along = (p.x - c.x) * c.sy + (p.z - c.z) * c.cy, half = (c.len + (p.len ?? 1.8)) / 2; c.passing += dt; if (along < -half - 1.3 || along > half + 30 || c.passing > 14 && along > half + 2) { if (c.aim > 0) this.stats.passed++; this.shift(c, 0, 14); c.passing = 0; c.past = null; } }
    // foot (the intelligent driver model)
    let k = 0; if (c.who) k = need(c.gap, v, lead, c.who === CAR ? robo ? 2.5 : 1.9 : robo ? 3.8 : c.who === THING ? 1.9 : 2.6, amax, soft); if (wall < 98) k = max(k, need(wall + .5, v, 0, .6, amax, soft)); const free = v <= v0 ? 1 - (v / max(v0, .1)) ** 4 : -(v - v0) * 1.1; let a = v <= v0 ? amax * (free - k * k) : min(free * 1.6, amax * (1 - k * k)); a = min(max(a, -7.5), amax);
    if (c.gap < .45 || c.duty === OPEN || c.back > 0 || this.clock < c.hold) { a = 0; c.speed = 0; } if (v < .4 && k > .93) { a = 0; c.speed = 0; }
    // cars that wait for each other in a ring: the oldest one feels its way round
    if (c.speed < .2 && c.who === CAR && !c.duty) { c.stall += dt; if (c.stall > 4 && !c.free && wall > 3) { const k = this.ring(c); const o = c.other!; if (k && !c.passing && o.sy * c.sy + o.cy * c.cy < -.8) { this.shift(c, -.22, 4); c.passing = .01; c.past = o; } if (k && (k === 2 || c.stall > 13) && !this.blocked(c, .22, .9)) c.free = 1; } } else if (!c.free) c.stall = max(0, c.stall - dt * (c.speed > 1 ? 3 : .5));
    if (c.free) { c.stall -= dt; if (c.stall <= 0 || wall < 2.5 || c.who === CAR && c.other!.speed > .6 || this.blocked(c, .2, .8)) { c.free = 0; c.speed = 0; a = 0; } else a = c.speed > 1.3 ? 0 : .8; }
    c.acc = a; if (c.who === RIDER && v < .8 && r.speed < 1.5) { c.wait += robo ? 0 : dt; if (c.wait > 5) { c.wait = -4 - this.rnd() * 9; this.w.honk(c); } } else if (c.wait > 0) c.wait = max(0, c.wait - dt);
    // a bicycle squeezed against its side: makes room for it
    if (c.rub && c.idle > 5 && !c.back && !c.duty && this.clock > c.nudge && c.rub.speed < .3) { c.nudge = this.clock + 1; for (let m = 2.4; m > .7 && !c.back; m -= .8) if (this.empty(c, m)) c.back = m; }
    // wedged: the one further back reverses until the other can get out
    if (c.idle > 5 && !c.back && !c.duty && this.clock > c.nudge) {
      c.nudge = this.clock + 1; const o = c.hit ?? (c.who === CAR ? c.other : null); if (o && o.speed < .1 && o.idle > 3 && !o.back && !o.duty && this.clock > o.hold && (o.hit === c || this.after(o, c)) && ((o.x - c.x) * c.sy + (o.z - c.z) * c.cy > (c.x - o.x) * o.sy + (c.z - o.z) * o.cy || o.idle > 12)) {
        let m = 0; for (let k = 1.5; k < 8 && this.empty(c, k + .4); k += .8) { m = k; if (this.meets(o, o.nose - 1, min(o.head - 1, o.nose + 12), c.x - c.sy * k, c.z - c.cy * k, c.sy, c.cy, c.len / 2 + .4, (c.wide + o.wide) / 2 + .32) < 0) break; } if (m) { c.back = m; c.hit = o; } else for (let k = 0, f = this.tail; k < 7 && f && f.speed < .1 && !f.back && !f.duty; k++, f = this.tail) if (this.empty(f, 2.8)) { f.back = 2.4; break; } }
    }
    // lamps
    const g = c.ng ? c.gates[0] : null; let blink = g && g.i0 - nose < 32 && abs(g.turn) > .55 ? g.turn > 0 ? 2 : 4 : 0; if (c.passing && c.passing < 3 || c.duty === LEAVE || c.pull > 0) blink = 2; if (c.duty === PULL && c.mark - nose < 34) blink = 4; if (c.pull > 0) c.pull -= dt; if (c.hazard > 0) blink = 6; if (blink && (this.clock * 1.45 + c.hurry * 9) % 1 > .5) blink = 0; c.braking = a < -1.1 || c.speed < .15 ? .35 : max(0, c.braking - dt); c.lamps = c.lamps & 24 | blink | (c.braking > 0 ? 1 : 0);
  }
  /** Does the first one stand in the queue behind the second one? */
  private after(o: Car, c: Car) { let p: Car | null = o; for (let k = 0; k < 7 && p && p.who === CAR; k++) if ((p = p.other) === c) return true; return false; }
  /** Does it wait for cars that in the end wait for it? 2: and it is the oldest of them. */
  private ring(c: Car) { let o: Car | null = c, old = c.id; for (let k = 0; k < 12; k++) { o = o!.who === CAR ? o!.other : o!.speed < .2 ? o!.hit : null; if (!o) return 0; if (o === c) return old === c.id ? 2 : 1; old = min(old, o.id); } return 0; }
  /** Is there room to reverse? */
  private tail: Car | null = null;
  private empty(c: Car, m: number) { this.tail = null; if (c.tail - m < max(1, c.head - N + 3)) return false; const r = this.w.rider, dx = r.x - c.x, dz = r.z - c.z; if (r.on && abs(dx * c.cy - dz * c.sy) < c.wide / 2 + 1 && dx * c.sy + dz * c.cy < 0 && dx * c.sy + dz * c.cy > -c.len / 2 - m - 2) return false; for (const o of this.cars) if (o !== c && o !== c.hit && this.touch(c, o, .15, -m)) { this.tail = o; return false; } for (const o of this.trams) if (this.touch(c, o, .3, -m)) return false; for (const o of this.wheels) if (o !== c.rub && this.touch(c, this.box(o), .4, -m)) return false; return true; }
  private blocked(c: Car, grow: number, ahead: number) { for (const o of this.cars) if (o !== c && this.touch(c, o, o.sy * c.sy + o.cy * c.cy < -.8 ? min(grow, .05) : grow, ahead)) return true; for (const o of this.trams) if (this.touch(c, o, grow, ahead)) return true; for (const o of this.wheels) if (this.touch(c, this.box(o), grow, ahead)) return true; const r = this.w.rider; if (r.on) { const dx = r.x - c.x, dz = r.z - c.z; if (abs(dx * c.cy - dz * c.sy) < c.wide / 2 + .7 && abs(dx * c.sy + dz * c.cy) < c.len / 2 + 2.5) return true; } return false; }
  /** Moves the tape in front of the car sideways, to `aim` metres left of the lane. */
  private shift(c: Car, aim: number, ramp: number) { const i0 = ceil(c.s + KINDS[c.k].front) + 1, was = c.to[i0 - 1 & M]; for (let i = i0; i < c.head; i++) { const u = min(1, (i - i0 + 1) / ramp), k = i & M; c.to[k] = was + (aim - was) * u * u * (3 - 2 * u); c.px[k] = c.bx[k] + c.lx[k] * c.to[k]; c.pz[k] = c.bz[k] + c.lz[k] * c.to[k]; } c.aim = aim; }
  private overtake(c: Car, v0: number, p: Slow) {
    const pl = p.len ?? 1.8, pw = p.wide ?? .6, nose = c.nose, bus = pl > 6 || p === c.thing, at = ceil(nose + c.gap + .5) & M, lat = (p.x - c.bx[at]) * c.lx[at] + (p.z - c.bz[at]) * c.lz[at], by = lat + (c.wide + pw) / 2 + (bus ? .5 : c.role === 3 ? 1 : .75); if (by <= 0 || by > 4.4) return;
    const u = max(5, v0 - .5) * (c.role === 3 ? .75 : 1), way = c.gap + pl + c.len + 5, T = min(12, way / max(1.5, u - p.speed) + max(0, u - c.speed) / 3.4), D = min(c.head - 2 - nose, p.speed * T + way + 2), end = nose + D; if (D < c.gap + pl + 6) return;
    for (let k = 0; k < c.ng; k++) if (c.gates[k].i0 < end && c.gates[k].c1 > nose && !(p === c.thing && c.gates[k].go)) return; for (let i = ceil(nose) + 2; i < end; i += 3) if (c.rm[i & M] < by) return; const old = max(c.head - N + 2, 1);
    for (const o of this.cars) { if (o === c || o === p || abs(o.x - c.x) > 150 || abs(o.z - c.z) > 150) continue; const onc = o.sy * c.sy + o.cy * c.cy < -.3; if (this.meets(c, max(old, nose - c.len - max(2, (o.speed - c.speed) * 2.8)), end, o.x, o.z, o.sy, o.cy, o.len / 2 + 2, (o.wide + c.wide) / 2 + .3, by, onc ? max(o.speed, 6) * T : 0) >= 0) return; }
    for (const o of this.wheels) { if (o === p || abs(o.x - c.x) > 110 || abs(o.z - c.z) > 110) continue; if (this.meets(c, max(old, nose - c.len - o.speed * 2), end, o.x, o.z, o.sy!, o.cy!, 2, (c.wide + .65) / 2 + .6, by, o.sy! * c.sy + o.cy! * c.cy < -.3 ? o.speed * T : 0) >= 0) return; }
    const r = this.w.rider; if (r.on && r !== p && this.meets(c, max(old, nose - c.len - r.speed * 2), end, r.x, r.z, sin(r.yaw), -cos(r.yaw), 2, c.wide / 2 + 1, by, cos(r.yaw) * c.cy - sin(r.yaw) * c.sy > .3 ? r.speed * T : 0) >= 0) return;
    for (const o of this.trams) if (this.meets(c, max(old, nose - c.len - max(0, (o.speed - c.speed) * 4)), end, o.x, o.z, o.sy, o.cy, o.len / 2 + 4, (o.wide + c.wide) / 2 + .3, by, o.sy * c.sy + o.cy * c.cy < -.3 ? 4.3 * T : 0) >= 0) return;
    for (const o of this.w.solids) if (!(o.ref instanceof Car) && !WHEELS.has(o.kind) && abs(o.x - c.x) < 60 && abs(o.z - c.z) < 60 && !(p === c.thing && hypot(o.x - p.x, o.z - p.z) < 1) && this.meets(c, nose + 1, end, o.x, o.z, c.sy, c.cy, o.r + .5, o.r + c.wide / 2 + .4, by) >= 0) return;
    this.shift(c, by, min(max(c.gap * .8, 5), 14)); c.passing = .01; c.past = p;
  }
  /** A bicycle as a box, with what it did not say about itself. */
  private box(o: Wheel): Box { BOX.x = o.x; BOX.z = o.z; BOX.sy = o.sy!; BOX.cy = o.cy!; BOX.len = o.len ?? 1.8; BOX.wide = o.wide ?? .65; return BOX; }
  /** A driverless car sees somebody close to its way: it stops well before, looks, and creeps past. */
  private shy(c: Car, x: number, z: number, r: number, v: number) {
    if (this.clock < c.brave + 9 + c.temper * 9 || c.pause > 0 || c.fuss > 8) return; const nose = c.nose, i = this.meets(c, nose + 3, min(c.head - 1, nose + 7 + v * 2.2), x, z, c.sy, c.cy, r + .5, r + c.wide / 2 + 1.15); if (i < 0) return;
    c.shyAt = i - 3.4; c.pause = 1 + c.temper * 1.6; c.brave = this.clock + 5.5; this.stats.shy++;
  }
  /** It may go now, but does it dare? Waits a moment, leans forward, looks again; now and then it thinks about it for some seconds with the hazards on. */
  private sure(c: Car, g: Gate, d: number, dt: number) {
    const v = c.speed, turns = abs(g.turn) > .5; if (c.fuss > 10 || g.mood === 4) return true;
    if (!g.mood) { const u = this.rnd(); g.mood = 1; if (v > 1.2) { if (!turns || u < .55) { g.mood = 4; return true; } g.look = .5 + c.temper * .7; } else { g.look = .4 + c.temper * .8; if (this.clock > c.calm && u < .2) { c.hazard = min(3 + this.rnd() * 3.5, 9.5 - c.fuss); c.calm = this.clock + 70 + this.rnd() * 90; this.stats.hazards++; } } }
    if (v < .3) c.own = true; if (c.hazard > 0) { c.hazard -= dt; return false; }
    if (g.mood === 1) { if (v < .3) g.look -= dt; if (g.look > 0) return false; if (!turns && g.type === SIGNAL) return true; g.mood = 2; g.look = .35 + c.temper * .6; if (g.c0 - g.i0 > 3.4) g.i0 += 1.7; return false; }
    if (g.mood === 2) { if (v < .3 && d < 1.2) g.look -= dt; if (g.look > 0) return false; g.mood = 4; } return true;
  }
  /** Notes the stops of the street whose lane begins at i0 on the tape. */
  private enlist(c: Car, i0: number) {
    const l = c.role === 1 || c.role === 2 ? this.stops?.on(c.arc) : undefined; if (!l) return; for (const s of l) { if (s.p < c.along - 8 || c.nc > 3) continue; const u = sin(c.id * 12.9898 + s.id * 78.233) * 43758.5453; if (u - floor(u) > (c.role === 1 ? .92 : .5)) continue; const q = c.calls[c.nc++]; q.i = i0 + s.p + (KINDS[c.k].doors?.[0] ? c.len / 2 - KINDS[c.k].doors[0] : 1.3) - c.along; q.off = c.off; q.stop = s; }
  }
  private drop(c: Car) { const q = c.calls[0]; for (let k = 1; k < 4; k++) c.calls[k - 1] = c.calls[k]; c.calls[3] = q; q.stop = null; c.nc--; }
  /** The work of a bus at its stops. How many metres from here its nose must stand, or 99. */
  private serve(c: Car, dt: number): number {
    const nose = c.nose, w = this.w; if (!c.duty) {
      while (c.nc && c.calls[0].i < nose + 2) this.drop(c); if (!c.nc || c.passing || c.free) return 99; const q = c.calls[0], s = q.stop!; if (q.i - nose > 54 || q.i + 18 > c.head - 1) return 99;
      if (s.busy || this.clock - s.last < 25 || !this.approach(c, q, s)) { this.drop(c); return 99; } c.duty = PULL; c.stop = s; s.busy = c; c.t = 0; w.serve?.(c, 1);
    }
    const d = c.mark - nose, s = c.stop!;
    if (c.duty === PULL) { if (c.speed > .15) c.t = 0; else { c.t += dt; if (d < 1.7 || c.t > 9 && d < 26 && !(c.ng && c.gates[0].i0 < nose && c.gates[0].c1 > c.tail - 1)) { c.duty = OPEN; c.t = 0; c.mark = min(c.mark, nose + .3); c.dwell = (c.role === 2 ? 17 : 8) + this.rnd() * 12; } } }
    else if (c.duty === OPEN) { c.t += dt; if (!c.open && c.t < 2 && c.t > .6) { c.open = 1; w.serve?.(c, 2); this.stats.served++; } else if (c.open && c.t > c.dwell - 1.3) { c.open = 0; w.serve?.(c, 3); } else if (!c.open && c.t > c.dwell && c.doors <= 0) { c.duty = LEAVE; c.t = 0; } }
    else { c.t += dt; if (c.t > .5 && (c.slid < .5 || c.t > 8 || !this.behind(c))) { this.quit(c); this.drop(c); c.pull = 2.5; return 99; } }
    return max(0, d);
  }
  /** A bus is done with its stop, or taken away. */
  private quit(c: Car) { if (!c.duty) return; const s = c.stop!; s.busy = null; s.last = this.clock; c.duty = c.open = 0; this.w.serve?.(c, 0); c.stop = null; }
  /** Somebody comes up from behind on the left, where the bus wants to go. */
  private behind(c: Car) {
    for (const o of this.cars) if (o !== c && abs(o.x - c.x) < 45 && abs(o.z - c.z) < 45 && this.nears(c, o.x, o.z, o.sy, o.cy, o.speed, o.len)) return true; for (const o of this.wheels) if (this.nears(c, o.x, o.z, o.sy!, o.cy!, o.speed, 1.8)) return true; for (const o of this.trams) if (this.nears(c, o.x, o.z, o.sy, o.cy, o.speed, o.len)) return true; const r = this.w.rider; return r.on && this.nears(c, r.x, r.z, sin(r.yaw), -cos(r.yaw), r.speed, 1.8);
  }
  private nears(c: Car, x: number, z: number, sy: number, cy: number, v: number, len: number) { const dx = x - c.x, dz = z - c.z, f = dx * c.sy + dz * c.cy, l = dx * c.cy - dz * c.sy, h = (c.len + len) / 2; return sy * c.sy + cy * c.cy > .6 && l > -.3 && l < c.slid + c.wide / 2 + 1 && f < h && f > -h - v * 2.2 && (v > .8 || f > -h); }
  /** A stop comes near: where exactly to stand, and a way to the kerb and back, laid on the tape. False: drives on. */
  private approach(c: Car, q: Call, s: Stop): boolean {
    const K = KINDS[c.k], front = c.len / 2 - K.front, rear = c.len / 2 - K.rear, nose = c.nose, v = c.speed; let S = q.i, from = ceil(c.s + K.front) + 2, corner = false;
    for (let k = 0; k < c.ng; k++) { const g = c.gates[k]; if (S - c.len > g.c1 + .5) { from = max(from, g.c1); continue; } if (S < g.i0 - .3) { corner = g.turn < -.5 && g.i0 < S + 12; break; } if (S < g.c0 + 5) S = g.i0 - .4; else S = g.c1 + c.len + .6; if (S > g.c1) from = max(from, g.c1); else { corner = g.turn < -.5; break; } }
    if (S > q.i + 11 || S < q.i - 12 || S + 17 > c.head - 1 || S - nose < max(2, v * v / 2.8)) return false; for (let k = 0; k < c.ng; k++) if (S - c.len < c.gates[k].c1 && S > c.gates[k].i0) return false;
    let right = min(5, s.kerb - c.wide / 2 - .3 - q.off); if (corner) right = min(right, .6); let i1 = S - rear, i0 = i1 - min(max(right * 4.6, 6), 15); if (i0 < from) { i0 = from; i1 = max(i1, min(S - front - .4, i0 + right * 4.2)); } if (i1 - i0 < 3) right = 0; else right = min(right, (i1 - i0) / 2.6);
    const o0 = S - front + .6, o1 = o0 + min(max(right * 4, 6), 13); this.gather(c, i0, o1); for (let k = 0; k < 9 && right > .15; k++) { if (this.clears(c, i0, i1, o0, o1, right)) break; right = k > 6 ? 0 : right * .78; } if (right < .15) right = 0;
    c.mark = S; c.slid = right; if (right) for (let i = ceil(i0); i < min(o1, c.head); i++) { const k = i & M; c.to[k] = -right * bay(i, i0, i1, o0, o1); c.px[k] = c.bx[k] + c.lx[k] * c.to[k]; c.pz[k] = c.bz[k] + c.lz[k] * c.to[k]; } for (let k = 0; k < c.ng; k++) if (c.gates[k].i0 > S - .5) c.gates[k].go = false; return true;
  }
  /** Parked cars near a piece of tape -> NEAR. */
  private gather(c: Car, i0: number, i1: number) {
    near = 0; const m = ceil((i0 + i1) / 2) & M, x = c.bx[m], z = c.bz[m]; for (const l of this.w.lots()) { if (!l.p || l.x > x + 32 || l.z > z + 32 || l.x + 256 < x - 32 || l.z + 256 < z - 32) continue; const a = l.p.cars; for (let k = 0; k < l.p.n && near < 40; k++) { const o = k * STRIDE, px = l.x + a[o], pz = l.z + a[o + 2]; if (abs(px - x) > 32 || abs(pz - z) > 32) continue; const n = near++ * 6, qx = a[o + 3], qy = a[o + 4], qz = a[o + 5], qw = a[o + 6], sy = 2 * (qx * qz + qw * qy), cy = 1 - 2 * (qx * qx + qy * qy), h = hypot(sy, cy) || 1, K = KINDS[a[o + 9]]; NEAR[n] = px; NEAR[n + 1] = pz; NEAR[n + 2] = sy / h; NEAR[n + 3] = cy / h; NEAR[n + 4] = K.len / 2 + .3; NEAR[n + 5] = K.wide / 2 + .1; } }
  }
  /** Does a bus stay on the road and off the parked cars that way? */
  private clears(c: Car, i0: number, i1: number, o0: number, o1: number, right: number) {
    for (let i = ceil(i0); i < o1; i++) { const k = i & M, sh = right * bay(i, i0, i1, o0, o1); for (let e = 0; e < 3; e++) { const a = sh + (e ? e === 1 ? c.wide / 2 - .7 : 0 : c.wide / 2 + .12), x = c.bx[k] - c.lx[k] * a, z = c.bz[k] - c.lz[k] * a; if (!e && this.w.road && !this.w.road(x, z)) return false; for (let n = 0; n < near * 6; n += 6) { const dx = x - NEAR[n], dz = z - NEAR[n + 1]; if (abs(dx * NEAR[n + 2] + dz * NEAR[n + 3]) < NEAR[n + 4] && abs(dx * NEAR[n + 3] - dz * NEAR[n + 2]) < NEAR[n + 5]) return false; } } } return true;
  }
  /** One step of all cars. */
  step(dt: number) {
    this.before?.(); this.clock += dt; const n = this.n++; for (const o of this.wheels) { o.sy = sin(o.yaw); o.cy = cos(o.yaw); } for (let i = 0; i < this.cars.length; i++) { const c = this.cars[i]; if ((n + i) % TICK === 0) this.think(c, dt * TICK); if (c.doors !== c.open) c.doors = c.open ? min(1, c.doors + dt / 1.3) : max(0, c.doors - dt / 1.3); c.speed = max(0, c.speed + c.acc * dt); if (c.back > 0) { const m = dt * min(1.1, .3 + c.back); c.back -= m; c.speed = c.acc = 0; c.s -= m; this.pose(c); const stop = !this.empty(c, .1) || c.hit && this.touch(c, c.hit) || c.rub && this.touch(c, this.box(c.rub)); if (stop) { c.s += m; this.pose(c); } if (stop || c.back <= 0) { c.back = c.idle = 0; c.hit = c.rub = null; c.nudge = this.clock + 7; c.hold = this.clock + 4; } } const d = c.speed * dt; c.s += d; this.pose(c); if (d > 0 && this.bump(c, d)) { c.s -= d; c.speed = 0; c.acc = min(c.acc, 0); this.pose(c); } else { c.spin += d / KINDS[c.k].r; if (c.spin > 1e4) c.spin -= 6283.18530718; } c.steer += (min(max(c.turning * 1.05, -.6), .6) - c.steer) * min(1, dt * 9); c.here = c.gone ? c.here - dt / 1.1 : min(1, c.here + dt / 1.1); }
    if (n % 30 === 0) this.manage();
  }
  /** The last word: whoever would touch another car stays where it is. */
  private bump(c: Car, d: number) {
    for (const o of this.wheels) { const dx = o.x - c.x, dz = o.z - c.z, R = c.len / 2 + 2; if (dx * dx + dz * dz > R * R || o.y !== undefined && abs(o.y - c.y) > 4 || !this.touch(c, this.box(o), .08)) continue; if (dx * c.sy + dz * c.cy < c.len / 2 - .7) { if (c.idle > 3 && !this.touch(c, this.box(o), .01)) continue; } c.rub = o; c.who = WHEEL; return true; }
    // two side by side, closer than one would like: the one in front goes on
    for (const o of this.cars) { if (o === c) continue; const dx = o.x - c.x, dz = o.z - c.z, R = (c.len + o.len) / 2 + 1; if (dx * dx + dz * dz < R * R && this.touch(c, o, o.sy * c.sy + o.cy * c.cy < -.8 ? .025 : .06) && !((dx * c.sy + dz * c.cy < -.2 || c.idle > 5 && o.idle > 5 && c.id < o.id) && !this.touch(c, o, .004))) { c.hit = o; return true; } }
    for (const o of this.trams) { const dx = o.x - c.x, dz = o.z - c.z; if (abs(dx) < 14 && abs(dz) < 14 && dx * c.sy + dz * c.cy > -c.len * .3 && this.touch(c, o, .06)) { c.who = THING; return true; } }
    const r = this.w.rider; if (r.on && c.speed < 1 && c.idle < 6) { const dx = r.x - c.x, dz = r.z - c.z; if (abs(dx * c.sy + dz * c.cy) < c.len / 2 + .4 && abs(dx * c.cy - dz * c.sy) < c.wide / 2 + .3) { c.who = RIDER; return true; } } return false;
  }
  /** Takes away who is far off, brings in new ones where nobody looks. */
  manage() {
    const { x, z } = this.w.at, jump = hypot(x - this.fx, z - this.fz) > 130; this.fx = x; this.fz = z; if (jump) for (const c of this.cars) if (hypot(c.x - x, c.z - z) > 230) { c.gone = true; c.here = -1; }
    for (let i = this.cars.length - 1; i >= 0; i--) { const c = this.cars[i], d = hypot(c.x - x, c.z - z), seen = d < 240 && this.w.seen(c.x, c.z); if (d > 330 || c.blind && c.head - c.s < 30 || d > 210 && !seen && this.cars.length > this.want * .8 || (c.idle > (d > 120 ? 18 : 25) && (c.hit || c.who === CAR) || c.idle > 70) && !seen) c.gone = true; if (c.gone && (!seen || c.here <= 0)) { this.cars[i] = this.cars[this.cars.length - 1]; this.cars.pop(); this.quit(c); this.pool.push(c); this.w.leave(c); this.stats.freed++; } }
    for (let k = 0, m = jump ? 6000 : 14; k < m && this.cars.length < this.want; k++) this.spawn(jump);
  }
  private spawn(anywhere: boolean) {
    const a0 = this.rnd() * 6.2832, d0 = anywhere ? 26 + 254 * sqrt(this.rnd()) : 62 + this.rnd() * 218, x = this.w.at.x + cos(a0) * d0, z = this.w.at.z + sin(a0) * d0; if (!anywhere && d0 < 170 && this.w.seen(x, z)) return; const near = this.g.around(x, z); if (!near.length) return; const id = near[this.rnd() * near.length | 0], e = this.g.edges[id], arc = id * 2 + (this.rnd() < .5 ? 0 : 1); this.clear(arc); if (!this.ok[arc] || this.queue(arc) > 2 || this.rnd() > (BUSY[e.cls] ?? 0) * this.nl[arc] * .6) return;
    const fits = this.fits(arc), rank = this.rank[id], line = this.stops ? this.stops.line[id] : 1, h = this.w.hour ?? 13, rush = h > 6.3 && h < 10 || h > 15.7 && h < 20; let buses = 0, robos = 0, coaches = 0, role = 0; for (const c of this.cars) if (c.role === 1) buses++; else if (c.role === 2) coaches++; else if (c.role === 3) robos++;
    let k = onRoad(this.rnd()); if (k === this.robo || k === this.coach) k = 0; if (buses < this.buses && (line ? rank >= 1.5 : rank >= 3 && this.rnd() < .06) && fits && this.rnd() < .5) { k = BUS; role = 1; } if (this.coach >= 0 && this.stops?.shuttle[id] && rank >= 3 && fits && coaches < (this.want < 45 ? 1 : rush ? 3 : h > 5 && h < 23 ? 1 : 0) && this.rnd() < .4) { k = this.coach; role = 2; } if (!role && this.robo >= 0 && robos < min(this.robos, this.want * ((Kinds as any).roboShare?.(x, z) ?? .07)) && this.rnd() < .12) { k = this.robo; role = 3; } if (!role && KINDS[k].wide > 2.2 && (!fits || rank < 3)) k = 1; const K = KINDS[k], a = this.s0[arc] + K.len + 1, b = e.len - this.s1[arc] - 6 - K.len / 2; if (b <= a) return; const p = a + this.rnd() * (b - a); this.lane(arc, p, this.offset(arc, 0)); const d = hypot(X - this.w.at.x, Z - this.w.at.z); if (d < (anywhere ? 24 : 60) || d > 300 || !this.w.has(X, Z) || !anywhere && d < 165 && this.w.seen(X, Z)) return;
    for (const c of this.cars) if (hypot(c.x - X, c.z - Z) < 13 + (c.len + K.len) / 2) return; const r = this.w.rider; if (hypot(r.x - X, r.z - Z) < 22) return; for (const o of this.trams) if (hypot(o.x - X, o.z - Z) < 19) return; for (const o of this.w.solids) if (!(o.ref instanceof Car) && abs(o.x - X) < 6 && abs(o.z - Z) < 6) return;
    const c = this.pool.pop() ?? new Car(); c.id = ++ids; c.k = k; c.kind = K.id; c.len = K.len; c.wide = K.wide; const u = this.rnd(); c.role = role; c.look = colour(k, this.rnd()) + min(.998, (role === 3 ? .12 : role === 2 ? .3 : k === BUS || k === TAXI ? .45 : .7) * u + .01); c.hurry = role === 3 ? .8 + this.rnd() * .08 : .88 + this.rnd() * .16; c.temper = this.rnd(); c.other = c.hit = c.whom = c.rub = null; c.back = c.hold = c.nudge = c.wish = c.no = c.idle = c.duty = c.open = c.doors = c.nc = c.pull = c.fuss = c.hazard = c.pause = c.slid = c.swing = 0; c.brave = this.clock - 9 - this.rnd() * 9; c.calm = this.clock + 8 + this.rnd() * 60; c.past = null; c.arc = arc; const n = this.nl[arc]; c.next = this.choose(arc, k); if (c.next < 0) { this.pool.push(c); return; } const t = this.turn(arc, c.next), lane = n === 1 ? 0 : abs(t) < .55 ? K.wide > 2.2 ? n - 1 : this.rnd() * n | 0 : t > 0 ? 0 : n - 1;
    c.off = this.offset(arc, lane); this.bound(c); c.head = c.ng = 0; c.aim = c.passing = c.wait = c.stall = c.free = c.acc = c.steer = c.turning = c.braking = 0; c.blind = c.gone = false; c.here = anywhere ? 1 : 0; c.lamps = c.lamps & 0 | (this.rnd() < .35 ? 8 : 0); c.along = p - K.len; this.lanePoint(c, c.along); c.s = K.len; this.enlist(c, 0); while (c.head < c.s + AHEAD && c.ng < 4 && !c.blind) this.extend(c); if (c.blind) { this.pool.push(c); return; }
    c.speed = 0; this.pose(c); if (this.blocked(c, .8, 0)) { this.pool.push(c); return; } const m = K.len > 9 ? 7 + (K.len > 11.5 ? 2 : 0) : K.len > 6 ? 5 : 3; if (c.circles.length !== m) { const R = K.wide / 2 + .04; c.circles = Array.from({ length: m }, (_, i) => ({ x: 0, z: 0, r: R, kind: 'car', ref: c, o: (K.len / 2 - R) * (i / (m - 1) * 2 - 1) })); } else for (let i = 0, R = K.wide / 2 + .04; i < m; i++) { c.circles[i].r = R; c.circles[i].o = (K.len / 2 - R) * (i / (m - 1) * 2 - 1); }
    this.pose(c); this.cars.push(c); this.think(c, .05); c.speed = c.gap < 14 || c.ng && c.gates[0].i0 - c.nose < 16 && !c.gates[0].go ? 0 : c.vl[ceil(c.s) & M] * .75; this.stats.spawned++; this.w.join(c);
  }
}
const need = (gap: number, v: number, u: number, s0: number, a: number, b: number) => (s0 + max(0, v * 1.25 + v * (v - u) / (2 * sqrt(a * b)))) / max(gap, .1), WHEELS = new Set(['cablecar', 'streetcar', 'bicycle', 'scooter', 'wheel']);
/** 0 in the lane .. 1 at the kerb, along the tape. */ const ease = (u: number) => { u = min(1, max(0, u)); return u * u * (3 - 2 * u); }, bay = (i: number, i0: number, i1: number, o0: number, o1: number) => min(ease((i - i0) / (i1 - i0)), 1 - ease((i - o0) / (o1 - o0)));
const NEAR = new Float32Array(240), BOX: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 1.8, wide: .65 }, SWEPT: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 0, wide: 0 }, AHEAD_OF: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 0, wide: 0 }, TRACK: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 0, wide: 0 }; let near = 0;
const round = Math.round, TAB = new Float32Array(25), AX = [0, 0, 0], AY = [0, 0, 0], AZ = [0, 0, 0]; let X = 0, Z = 0, DX = 0, DZ = 0, H = 0, TILT = 0;
