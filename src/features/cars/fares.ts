/** A car without a driver that somebody has called (features/cab): where it can stop, which way it takes, how it stands at the kerb. It stays one of the cars of traffic.ts and keeps to all their rules; here is only what is its own. One fare at a time.
 *  No drawing: tools/cars/cab.mjs runs it without a browser. See docs/cab.md. */
import { kerbside, type Edge } from '../../core/graph'; import { cabin, KINDS } from './kinds'; import { bay, LEAVE, NEAR, OPEN, PULL, SPEED, type Car, type Leg, type Traffic } from './traffic';
const { abs, ceil, hypot, max, min, round } = Math, NEVER = 1e9;
/** How fast it gets on, as a part of the speed of the street; seconds that a light, a stop sign, a left turn cost. For choosing a way, and for the minutes on the screen. */ const PACE = .6, LIGHT = 12, SIGN = 6, LEFT = 4;
/** Somewhere it could stop: metres into the street in the direction of travel, where the door will be. w: what that costs the one who walks, in seconds. */
export interface Goal { arc: number; p: number; w: number; x: number; z: number }
export class Fares {
  /** The car that is out for somebody. */ car: Car | null = null; /** Set to let it go on from the kerb. */ go = false; /** Metres of tape at which the nose is to stand; -1 while that street is not on the tape. */ S = -1; /** The way did not hold: look for another. */ private stale = false; /** At the next good place. */ private soon = false; private goals: Goal[] = []; private wish = new Map<number, Goal>(); private cost: Float32Array; private via: Int32Array; private heap: number[] = []; private keys: number[] = []; private tried = 0; /** How often in a row it has found no way: the street it is in may lead nowhere after all. */ lost = 0; private free = false; /** Streets one gets to from everywhere and gets away from again: not the way out of a dead end, where nobody can have come in, and not into a crossing that all other streets only lead to. */ private open: Uint8Array | null = null; /** What a traffic light costs. Somebody who stands and waits wants one that meets none. */ private light = LIGHT;
  constructor(private T: Traffic) { const n = T['ok'].length; this.cost = new Float32Array(n).fill(NEVER); this.via = new Int32Array(n).fill(-1); }
  private edge(a: number): Edge { return this.T['g'].edges[a >> 1]; } private speed(a: number) { return (SPEED[this.edge(a).cls] ?? 9) * PACE; } /** From the middle of the door to the nose. */ private nose(c: Car) { return c.len / 2 - cabin(c.k).door[1]; }
  // ---- the way
  /** Seconds for going from one street into another; NEVER: not allowed. */
  private turn(a: number, b: number) { const t = this.T['turn'](a, b, true); if (t === 9) return NEVER; const k = this.T['g'].ctl[this.T['end'](a)]; return (k === 2 ? t < -.55 ? this.light * .6 : this.light : k === 1 ? SIGN : 1) + (t > .55 ? LEFT : 0); }
  private *after(a: number) { for (const k of this.T['g'].out[this.T['end'](a)]) { yield k * 2; yield k * 2 + 1; } }
  private reach() {
    if (this.open) return this.open; const ok = this.T['ok'], rank = this.T['rank']; let best = new Uint8Array(ok.length), most = 0; for (let a = 0, tries = 0; a < ok.length && tries < 6 && most < 8000; a++) { if (!ok[a] || rank[a >> 1] < 3 || best[a]) continue; tries++; const seen = new Uint8Array(ok.length), q = [a]; seen[a] = 1; for (let i = 0; i < q.length; i++) for (const b of this.after(q[i])) if (!seen[b] && this.T['turn'](q[i], b, true) !== 9) { seen[b] = 1; q.push(b); } if (q.length <= most) continue; most = q.length; best = seen;
      // and back: from which of them does one get to the first one?
      const G = this.T['g'], back = new Uint8Array(ok.length), p = [a]; back[a] = 1; for (let i = 0; i < p.length; i++) { const b = p[i], node = b & 1 ? G.edges[b >> 1].b : G.edges[b >> 1].a; for (const k of G.out[node]) for (let c = k * 2; c < k * 2 + 2; c++) if (ok[c] && !back[c] && this.T['turn'](c, b, true) !== 9) { back[c] = 1; p.push(c); } } for (let i = 0; i < best.length; i++) best[i] &= back[i];
    } return this.open = best;
  }
  /** The places around (x, z) where it may stop, the handiest first. on: the street it should be. */
  aim(x: number, z: number, on = '', far = 300): Goal[] {
    const T = this.T, G = T['g'], open = this.reach(), seen = new Set<number>(), list: Goal[] = []; for (let r = 0; r < 6; r++) { for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { if (max(abs(i), abs(j)) !== r) continue; for (const k of G.around(x + i * 64, z + j * 64)) {
      if (seen.has(k)) continue; seen.add(k); const e = G.edges[k]; if (!T['rank'][k] || e.bridge || e.tunnel) continue; const s = G.on(e, x, z); if (s.dist > far) continue;
      for (let d = 0; d < 2; d++) { const arc = k * 2 + d; T['clear'](arc); if (!T['ok'][arc] || !open[arc]) continue; const lo = T['s0'][arc] + 3, hi = e.len - T['s1'][arc] - 4.6; if (hi < lo) continue; const p = min(hi, max(lo, d ? e.len - s.s : s.s)), q = T.spot(arc, p, d ? e.wl : e.wr); list.push({ arc, p, x: q.x, z: q.z, w: hypot(q.x - x, q.z - z) * 1.5 + (on && e.name !== on ? 30 : 0) + (kerbside(e) ? 5 : 0) + (e.rail === 1 ? 3 : 0) }); }
    } } if (list.length > 3 && r > 0) break; }
    list.sort((a, b) => a.w - b.w); return list.filter(g => g.w < list[0].w + 60).slice(0, 14);
  }
  private push(a: number, c: number) { const h = this.heap, q = this.keys; let i = h.length; h.push(a); q.push(c); while (i) { const p = i - 1 >> 1; if (q[p] <= c) break; h[i] = h[p]; q[i] = q[p]; i = p; } h[i] = a; q[i] = c; }
  private pop() { const h = this.heap, q = this.keys, top = h[0], a = h.pop()!, c = q.pop()!, n = h.length; if (n) { let i = 0; for (;;) { let k = i * 2 + 1; if (k >= n) break; if (k + 1 < n && q[k + 1] < q[k]) k++; if (q[k] >= c) break; h[i] = h[k]; q[i] = q[k]; i = k; } h[i] = a; q[i] = c; } return top; }
  /** Seconds from the beginning of every street to the best of the goals, and the street that comes next. Backwards from the goals, until the streets in `from` are reached and what lies around them, or to `limit`. */
  private tree(goals: Goal[], from: Iterable<number> | null, limit = NEVER) {
    const { cost, via, heap, keys, wish, T } = this, G = T['g'], ok = T['ok'], start = from && new Set(from), done = new Set<number>(); cost.fill(NEVER); via.fill(-1); heap.length = keys.length = 0; wish.clear(); this.goals = goals; this.stale = false;
    for (const g of goals) { if (!ok[g.arc]) continue; const c = g.w + g.p / this.speed(g.arc); if (c < cost[g.arc]) { cost[g.arc] = c; via[g.arc] = g.arc; wish.set(g.arc, g); this.push(g.arc, c); } }
    while (heap.length) {
      const c = keys[0], b = this.pop(); if (done.has(b)) continue; if (c > limit) break; done.add(b); if (start?.has(b) && limit === NEVER) limit = c + 90; const e = G.edges[b >> 1], node = b & 1 ? e.b : e.a;
      for (const k of G.out[node]) for (let a = k * 2; a < k * 2 + 2; a++) { if (!ok[a] || T['end'](a) !== node) continue; const t = this.turn(a, b); if (t === NEVER) continue; const q = c + t + G.edges[k].len / this.speed(a); if (q < cost[a]) { cost[a] = q; via[a] = b; this.push(a, q); } }
    }
  }
  /** The best street after a, and what it costs from the end of a. lane: its place in the street, when it is already there and cannot change any more. */
  private best(a: number, lane = -1) { let b = -1, c = NEVER; const n = this.T['nl'][a]; for (const s of this.after(a)) { const t = this.turn(a, s); if (t === NEVER || this.cost[s] >= NEVER) continue; const w = this.T['turn'](a, s, true), wrong = lane >= 0 && n > 1 && (w > .55 && lane > 0 || w < -.55 && lane < n - 1), q = t + this.cost[s] + (wrong ? 200 : 0); if (q < c) { c = q; b = s; } } BEST.arc = b; BEST.cost = c; return BEST; }
  /** Wherever the others go from there; out of a narrow street, wherever one can. */
  private any(c: Car, b: number) { let a = this.T['choose'](b, c.k); if (a < 0) for (const s of this.after(b)) if (this.turn(b, s) < NEVER) { a = s; break; } return a; }
  /** traffic.ts asks: the car is about to enter b, where does it go from there? */
  next(c: Car, b: number): number {
    if (this.S >= 0 || !this.goals.length || this.via[b] === b) return this.any(c, b); for (const s of this.after(b)) this.T['clear'](s); const v = this.via[b], q = this.best(b); if (q.arc < 0 || v >= 0 && this.T['turn'](b, v, true) === 9) this.stale = true; return q.arc < 0 ? this.any(c, b) : q.arc;
  }
  /** traffic.ts tells: the lane of c.arc begins at i0 on the tape. */
  enters(c: Car, i0: number) { if (this.S >= 0 || this.via[c.arc] !== c.arc) return; const S = i0 + this.wish.get(c.arc)!.p - c.along + this.nose(c); if (S > c.nose + 10) this.S = S; else this.stale = true; }
  /** Is the land there for the next bit of tape? It waits at the end of what is there. */
  ready(c: Car): boolean {
    const T = this.T, w = T['w'], e = this.edge(c.arc); if (c.along + 1 <= e.len - T['s1'][c.arc]) { if (e.bridge) return true; const q = T.spot(c.arc, c.along + 1, c.off); return w.has(q.x, q.z); }
    const b = c.next; if (b < 0) return true; const f = this.edge(b), p = f.pts, x = w.has(p[0], p[1]), y = w.has(p[p.length - 2], p[p.length - 1]); return f.bridge || x && y || f.len > 420 && (b & 1 ? y : x);
  }
  private leg(c: Car, i: number): Leg | null { let l: Leg | null = null; for (const q of c.legs) if (q.i <= i) l = q; return l; }
  /** Takes back the tape from metre `from` on, so that it can go another way there. Never in the middle of a crossing. */
  private cut(c: Car, from: number) {
    let J = ceil(from); if (c.passing) J = max(J, ceil(c.nose) + 16); if (c.duty) J = max(J, ceil(c.mark) + 14); for (let k = 0; k < c.ng; k++) if (c.gates[k].i0 <= J + 1 && c.gates[k].c1 > J) J = c.gates[k].c1; for (let k = 0; k < c.legs.length - 1; k++) if (c.legs[k].end < J && c.legs[k + 1].i > J) J = c.legs[k + 1].i;
    const l = this.leg(c, J); if (J >= c.head - 1 || !l || J < c.s) return; while (c.legs[c.legs.length - 1] !== l) c.legs.pop(); c.head = J + 1; c.arc = l.arc; c.along = l.p + J - l.i; c.off = l.off; l.end = NEVER; while (c.ng && c.gates[c.ng - 1].i0 > J) c.ng--; c.swing = 0; c.blind = false; this.T['bound'](c); if (c.passing && c.aim) { this.T['shift'](c, 0, 14); c.passing = 0; c.past = null; }
  }
  /** Finds its way from the end of its tape. */
  /** Counts up with every new plan. */ plans = 0; /** The best place it is on its way to. */ get goal(): Goal | null { return this.goals[0] ?? null; }
  private plan(c: Car): boolean { this.plans++; const yes = this.find(c); this.keep(); return yes; }
  private find(c: Car): boolean {
    const T = this.T, a = c.arc, e = this.edge(a), n = T['nl'][a], lane = n > 1 ? round((c.off - T['lo'][a]) / ((T['hi'][a] - T['lo'][a]) / n) - .5) : 0; this.S = -1; for (const s of this.after(a)) T['clear'](s); /* only where it may turn: the street it came along is near too, and the search would end there */ this.tree(this.goals, [...this.after(a)].filter(s => this.turn(a, s) < NEVER)); const g = this.wish.get(a), q = this.best(a, lane), rest = (e.len - c.along) / this.speed(a);
    if (g) { const S = c.head - 1 + g.p - c.along + this.nose(c); if (S > c.nose + max(9, c.speed * c.speed / 2.2 + 5) + (c.duty ? 14 : 0) && g.w + max(0, g.p - c.along) / this.speed(a) <= q.cost + rest) { this.S = S; if (c.next < 0 || T['turn'](a, c.next, true) === 9) c.next = this.any(c, a); return true; } } if (q.arc < 0) return false; c.next = q.arc; return true;
  }
  /** Where two cars cannot pass each other on its way, the others are not to come towards it. */
  private keep() { const c = this.car, T = this.T, ok = T['ok'], kept = T.kept; kept.clear(); if (!c) return; for (const l of c.legs) if (ok[l.arc] === 2 || ok[l.arc ^ 1] === 2) kept.add(l.arc ^ 1); let a = c.next; for (let k = 0; k < 900 && a >= 0; k++) { if (ok[a] === 2 || ok[a ^ 1] === 2) kept.add(a ^ 1); if (this.via[a] === a) break; a = this.via[a]; } }
  // ---- what the player asks for
  /** Sends one to somebody at (x, z): the nearest empty one that is about, or one from round the corner where nobody looks. Null: no way there. */
  call(x: number, z: number, kind: number, ok: (look: number) => boolean): Car | null {
    this.part(); const T = this.T, w = T['w'], goals = this.aim(x, z); if (!goals.length || kind < 0) return null; this.light = 24; /* the seconds count from where it will stop: the walk there is in them too */ const w0 = goals[0].w; this.tree(goals, null, w0 + 125); this.S = -1; this.go = this.soon = this.free = false; let near: Car | null = null, late = NEVER;
    for (const c of T.cars) { if (c.role !== 3 || c.k !== kind || c.gone || c.here < 1 || c.duty || c.free || c.idle > 8 || !ok(c.look) || hypot(c.x - x, c.z - z) > 260) continue; const e = this.edge(c.arc), g = this.wish.get(c.arc), on = g && g.p > c.along ? g.w + (g.p - c.along) / this.speed(c.arc) : (e.len - c.along) / this.speed(c.arc) + this.best(c.arc).cost, t = (c.head - c.nose) / 7 + on; if (t < late) { late = t; near = c; } }
    const spots = this.spots(kind, w0 + 7, w0 + 75, true); if (near && late < min(w0 + 55, (spots[0]?.t ?? w0 + 55) + 12)) { this.car = near; near.fare = this; this.cut(near, near.nose + near.speed ** 2 / 2.6 + 7); if (this.plan(near)) return near; near.fare = null; this.car = null; this.tree(goals, null, w0 + 125); }
    for (const s of spots.slice(0, 60)) { const c = this.bring(s, kind); if (c) return c; } if (spots.length) return null;
    // up in the hills: the way there is long, or the last bit is on foot
    this.tree(goals, null, w0 + 330); for (const s of this.spots(kind, w0 + 7, w0 + 300, true).slice(0, 40)) { const c = this.bring(s, kind); if (c) return c; } return null;
  }
  /** Places on the streets from which it is between `from` and `to` seconds to the goal, the nearest first. */
  private spots(kind: number, from: number, to: number, hidden: boolean) {
    const T = this.T, w = T['w'], L = KINDS[kind].len, list: { arc: number; p: number; t: number; next: number }[] = []; for (let a = 0; a < this.cost.length; a++) {
      if (this.cost[a] >= NEVER || !T['ok'][a]) continue; const e = this.edge(a), g = this.wish.get(a), v = this.speed(a), end = e.len - T['s1'][a] - 5 - L / 2; if (e.bridge) continue; T['clear'](a); if (!T['ok'][a]) continue; const q = this.best(a), next = q.arc, on = q.cost;
      for (let p = T['s0'][a] + L + 1; p < end; p += 9) { const ahead = g && g.p - p > 24, t = ahead ? g.w + (g.p - p) / v : on + (e.len - p) / v; if (t < from || t > to || !ahead && next < 0) continue; const s = T.spot(a, p, T['offset'](a, 0)), d = hypot(s.x - w.at.x, s.z - w.at.z); if (!w.has(s.x, s.z) || hidden && (d < 58 || d > 300 || d < 170 && w.seen(s.x, s.z) && !w.hides?.(s.x, s.z)) || hidden && !T.vacant(s.x, s.z, L)) continue; list.push({ arc: a, p, t, next: ahead ? -1 : next }); }
    } return list.sort((a, b) => a.t - b.t);
  }
  private bring(s: { arc: number; p: number; next: number }, kind: number): Car | null { this.S = -1; const c = this.T.put(s.arc, s.p, kind, 3, false, this, s.next); if (c) { this.car = c; if (this.S < 0 && s.next < 0) { this.T.away(c); this.car = null; return null; } this.keep(); } return c; }
  /** To a place in the city. False: no way there. */
  to(goals: Goal[]): boolean { const c = this.car; if (!c || !goals.length) return false; this.goals = goals; this.light = LIGHT; this.soon = this.go = false; this.cut(c, c.nose + c.speed * c.speed / 2.6 + 7); return this.plan(c); }
  /** Stop at the next good place. */ over() { const c = this.car; if (!c || c.duty) return; this.goals = []; this.soon = true; this.S = -1; }
  /** It can neither go on nor get to the kerb: the door opens where it stands. */ here() { const c = this.car; if (!c || c.duty) return; c.duty = OPEN; c.t = 0; c.mark = c.nose + .1; c.slid = 0; this.goals = []; this.soon = this.go = false; this.S = -1; }
  /** Nobody wants it any more: it goes on as one of the many. */ dismiss() { const c = this.car; if (!c) return; if (c.duty > PULL) { this.goals = []; this.S = -1; this.go = this.free = true; return; } c.duty = c.open = 0; this.drop(c); }
  /** Lets go of it at once, wherever it stands: another one is wanted. */ part() { const c = this.car; if (!c) return; if (c.duty) c.pull = 2.5; c.duty = c.open = 0; this.drop(c); }
  private drop(c: Car) { this.T.kept.clear(); this.lost = 0; c.fare = null; this.car = null; this.goals = []; this.S = -1; this.go = this.free = this.soon = false; }
  /** The same car a few seconds before its goal: the ride in between is skipped. Whoever is in the way there goes. The land must be loaded. */
  leap(goals: Goal[]): Car | null {
    const T = this.T, c = this.car; if (!c || !goals.length) return null; const { k, look } = c; this.tree(goals, null, 60); T.away(c); this.S = -1; this.go = this.soon = this.free = false; const list = this.spots(k, goals[0].w + 3.6, goals[0].w + 24, false).sort((a, b) => abs(a.t - goals[0].w - 6) - abs(b.t - goals[0].w - 6));
    for (const s of list.slice(0, 40)) { const q = { ...T.spot(s.arc, s.p, T['offset'](s.arc, 0)) }; for (const o of [...T.cars]) if (hypot(o.x - q.x, o.z - q.z) < 17 + o.len / 2) T.away(o); if (!T.vacant(q.x, q.z, 5)) continue; const n = this.bring(s, k); if (n) { n.look = look; n.here = 1; return n; } } this.car = null; return null;
  }
  /** Metres and seconds that are left. */
  left() {
    const c = this.car; LEFT_.m = LEFT_.s = 0; if (!c) return LEFT_; if (c.duty === PULL || c.duty && !this.goals.length) { LEFT_.m = c.duty === PULL ? max(0, c.mark - c.nose) : 0; LEFT_.s = LEFT_.m / 4; return LEFT_; } if (this.S >= 0) { LEFT_.m = max(0, this.S - c.nose); LEFT_.s = LEFT_.m / 7 + 2; return LEFT_; } const e = this.edge(c.arc); LEFT_.m = c.head - c.nose + e.len - c.along; LEFT_.s = LEFT_.m / this.speed(c.arc); let a = c.next; if (a >= 0 && this.cost[a] < NEVER) LEFT_.s += this.cost[a] - (this.goals[0]?.w ?? 0);
    for (let k = 0; k < 900 && a >= 0; k++) { const v = this.via[a]; if (v === a) { LEFT_.m += this.wish.get(a)!.p; break; } LEFT_.m += this.edge(a).len; a = v; } return LEFT_;
  }
  /** The way ahead as points x, z: for the maps. */
  line(out: number[]) {
    out.length = 0; const c = this.car; if (!c) return out; const to = c.duty === PULL ? c.mark : this.S >= 0 ? this.S : c.head - 1; for (let i = ceil(c.s); i <= min(to, c.head - 1); i += 6) out.push(c.px[i & 255], c.pz[i & 255]); if (c.duty === PULL || this.S >= 0 || !this.goals.length) return out;
    const lay = (a: number, from: number, end: number) => { const e = this.edge(a), n = e.at.length; for (let q = 0; q < n; q++) { const i = a & 1 ? n - 1 - q : q, p = a & 1 ? e.len - e.at[i] : e.at[i]; if (p > from && p < end) out.push(e.pts[i * 2], e.pts[i * 2 + 1]); } }; lay(c.arc, c.along, NEVER); let a = c.next; for (let k = 0; k < 900 && a >= 0; k++) { const v = this.via[a], g = v === a ? this.wish.get(a)! : null; lay(a, 0, g ? g.p : NEVER); if (g) { out.push(g.x, g.z); break; } a = v; } return out;
  }
  // ---- at the kerb
  /** Nobody who sits in it is to wait for ever: whoever comes face to face with it where only one fits through goes, and whoever has not moved for long in front of it. */
  private unstick(c: Car) {
    const T = this.T, nose = c.nose;
    if (c.idle > 5) { const o = c.hit ?? c.other ?? c.whom, a = this.leg(c, c.nose)?.arc ?? c.arc; if (o && !o.fare && o.sy * c.sy + o.cy * c.cy < -.5 && o.idle > 4 && (T['ok'][a] === 2 || T['ok'][a ^ 1] === 2)) o.gone = true; }
    if (c.idle > 24) { const o = c.hit ?? c.other ?? c.whom, g = c.ng ? c.gates[0] : null; if (o && !o.fare && o.idle > 20 && o.duty !== OPEN && (o.gates[0].type !== 2 || o.idle > 45)) o.gone = true; if (g && c.idle > 55 && g.i0 - nose < 4) { if (g.type === 2) g.type = 1; /* a light that stays red counts as a stop sign */ else if (c.idle > 70) g.go = true; } }
  }
  /** Its work each time traffic.ts lets it think. Metres from here to where its nose must stand, or 99. */
  serve(c: Car, dt: number): number {
    const T = this.T, nose = c.nose; if (c.duty !== OPEN) this.unstick(c); if (!c.duty) {
      const wall = c.head < c.s + 88 && (c.blind || !this.ready(c)) ? max(0, c.head - 3 - nose) : 99; this.tried -= dt; if ((this.stale || c.blind) && this.S < 0 && this.goals.length && this.tried <= 0) { this.tried = 2; this.stale = false; this.cut(c, nose + c.speed * c.speed / 2.6 + 7); if (this.plan(c)) this.lost = 0; else this.lost++; }
      // stuck behind somebody who does not move either: that one goes
      if (this.soon && !c.passing && !c.free) this.S = nose + max(8, c.speed * c.speed / 2.2 + 5); if (this.S < 0) return wall; const d = this.S - nose; if (d > 58 || c.passing || c.free) return min(wall, d > 0 ? 99 : 99); if (this.S + 19 > c.head - 1 && d > 34) return wall;
      if (!this.berth(c)) { if (this.soon) { this.S = -1; return wall; } if (d > c.speed * c.speed / 2.6 + 6) return wall; this.S = -1; this.stale = this.goals.length > 0; return wall; } this.S = -1; this.soon = false; c.duty = PULL; c.t = 0;
    }
    const d = c.mark - nose; if (c.duty === PULL) { if (c.speed > .15) c.t = 0; else { c.t += dt; if (d < 1.2 || c.t > 3 && d < 26 && !(c.ng && c.gates[0].i0 < nose && c.gates[0].c1 > c.tail - 1)) { c.duty = OPEN; c.t = 0; c.mark = min(c.mark, nose + .3); } } }
    else if (c.duty === OPEN) { c.t += dt; if (this.go && !c.open && c.doors <= 0) { c.duty = LEAVE; c.t = 0; this.go = false; } }
    else { c.t += dt; if (c.t > .5 && (c.slid < .5 || c.t > 8 || !T['behind'](c))) { c.duty = 0; c.pull = 2.5; if (this.free) this.drop(c); return 99; } } return max(0, d);
  }
  /** The best place to stand around S: near the wish, close to the kerb, with a gap between the parked cars for the door. Lays the way in and out on the tape. */
  private berth(c: Car): boolean {
    const T = this.T, K = KINDS[c.k], front = c.len / 2 - K.front, rear = c.len / 2 - K.rear, nose = c.nose, v = c.speed; let best = NEVER, B = { S: 0, right: 0, i0: 0, i1: 0, o0: 0, o1: 0 }; const [a, b] = this.soon ? [0, 46] : [-24, 24];
    for (let o = a; o <= b; o += 1.5) {
      const S = this.S + o, cheap = abs(o) * (this.soon ? .5 : .4); if (cheap >= best || S - nose < max(2, v * v / 2.7) || S + 17 > c.head - 1) continue; let from = ceil(c.s + K.front) + 2, corner = false, bad = false;
      for (let k = 0; k < c.ng; k++) { const g = c.gates[k]; if (S - c.len > g.c1 + .5) { from = max(from, g.c1); continue; } if (S < g.i0 - .3) { corner = g.turn < -.5 && g.i0 < S + 12; break; } bad = true; break; } if (bad) continue; const l = this.leg(c, S - c.len / 2); if (!l || S - c.len < l.i || S > l.end) continue;
      const e = this.edge(l.arc), kerb = l.arc & 1 ? e.wl : e.wr, room = kerb - c.wide / 2 - .3 - l.off, most = min(5, corner ? min(room, .6) : room, kerbside(e) ? 0 : 9); let i1 = S - rear, right = max(0, most), i0 = i1 - min(max(right * 4.6, 6), 15); if (i0 < from) { i0 = from; i1 = max(i1, min(S - front - .4, i0 + right * 4.2)); } if (i1 - i0 < 3) right = 0; else right = min(right, (i1 - i0) / 2.6);
      const o0 = S - front + .6, o1 = o0 + min(max(right * 4, 6), 13), near = T['gather'](c, i0, o1); for (let k = 0; k < 9 && right > .15; k++) { if (T['clears'](c, i0, i1, o0, o1, right)) break; right = k > 6 ? 0 : right * .78; } if (right < .15) right = 0;
      const score = cheap * 1.2 + (room - right) * 1.6 + (this.gap(c, S - this.nose(c), right, room, near) ? 0 : 7); if (score < best) { best = score; B = { S, right, i0, i1, o0, o1 }; }
    }
    if (best >= NEVER) return false; const { S, right, i0, i1, o0, o1 } = B; c.mark = S; c.slid = right; if (right) for (let i = ceil(i0); i < min(o1, c.head); i++) { const k = i & 255; c.to[k] = -right * bay(i, i0, i1, o0, o1); c.px[k] = c.bx[k] + c.lx[k] * c.to[k]; c.pz[k] = c.bz[k] + c.lz[k] * c.to[k]; } for (let k = 0; k < c.ng; k++) if (c.gates[k].i0 > S - .5) c.gates[k].go = false; return true;
  }
  /** Can one get from the door to the pavement there, or does a parked car stand in the way? */
  private gap(c: Car, i: number, right: number, room: number, near: number) { const k = round(i) & 255; for (let a = c.wide / 2 + .25; a < c.wide / 2 + .3 + room - right; a += .35) { const x = c.bx[k] - c.lx[k] * (right + a), z = c.bz[k] - c.lz[k] * (right + a); for (let n = 0; n < near * 6; n += 6) { const dx = x - NEAR[n], dz = z - NEAR[n + 1]; if (abs(dx * NEAR[n + 2] + dz * NEAR[n + 3]) < NEAR[n + 4] && abs(dx * NEAR[n + 3] - dz * NEAR[n + 2]) < NEAR[n + 5] + .12) return false; } } return true; }
}
const BEST = { arc: -1, cost: NEVER }, LEFT_ = { m: 0, s: 0 };
