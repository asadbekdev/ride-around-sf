/** The scooter while the player walks (docs/walk.md): it stands up onto its stand, waits, and is taken again, or another one is. Reads ctx.foot, writes foot.near. Nothing is allocated while one stands about. */
import * as THREE from 'three/webgpu'; import type { Ctx } from '../../core/types'; import type { Solid } from '../../core/world'; import type { Foot } from '../../core/foot'; import { ROAD, WALK, WATER } from '../../core/tile'; import type { Parked, Spot } from './parked'; import type { Mark } from './mark'; import { ASKEW, HINGE, LEG, OUT } from './scooter';
const AWAY = [0, 1.5, -1.5, 3, -3, 5, -5, 8, -8], { abs, atan, atan2, cos, exp, hypot, max, min, sin, PI } = Math, sm = (a: number, b: number, x: number) => { const t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, wrap = (x: number) => atan2(sin(x), cos(x)), mix = (a: number, b: number, k: number) => a + (b - a) * k;
/** Place and turns of the scooter as three.js has them (order YXZ, ry = -yaw), bar, stand. */
export interface Pose { x: number; y: number; z: number; rx: number; ry: number; rz: number; steer: number; stand: number; leg: number }
export const pose = (): Pose => ({ x: 0, y: 0, z: 0, rx: 0, ry: 0, rz: 0, steer: 0, stand: 0, leg: LEG }); const copy = (a: Pose, b: Pose) => Object.assign(a, b);
/** Riding (or never off yet); getting off and off; getting on. */ export const RIDES = 0, OFF = 1, ON = 2;
/** Reach of a hand; seconds until the display goes dark; half the wheelbase; metres from which on it is drawn like the parked ones; half the width of the player (core/foot.ts), a little less. */ const REACH = 1.8, DARK = 20, HALF = .56, FAR = 20, BODY = .24, WAYS = 16, ROOM = 4.6;
export class Afoot {
  mode = RIDES; /** 1 lamps and display on .. 0 dark. */ power = 1; /** Seconds on the stand. */ age = 0; /** For the body: hands and feet off, on which side. */ off = 0; side = -1; /** The stand has the weight: a moment of rocking. */ private rock = 9; /** The push with which one rides off, seconds. */ push = 9;
  /** Drawn by `Parked` now, not by us. */ far = false;
  private from = pose(); private to = pose(); private was = { x: 0, y: 0, z: 0 }; private start = 1; private landed = false; /** The player's own on its stand, as one of the parked. */ mine: Spot | null = null; best: Spot | null = null; private calm = true; private last = 0;
  private near: NonNullable<Foot['near']> = { x: 0, y: 0, z: 0, yaw: 0, own: false, lying: false }; private close: Spot[] = []; private cx = 1e9; private cz = 0; private stamp = -1; private room = new Float32Array(WAYS); private road = new Uint8Array(WAYS); private way = 0; private heading = 0;
  /** What one bumps into beside the round thing in the middle: wheels and bars of the scooters close by. */ private rim: (Solid & { full: number; keep: number; on: boolean })[] = Array.from({ length: 24 }, () => ({ x: 0, z: 0, r: 0, y: 0, kind: 'thing', full: 0, keep: 0, on: false }));
  /** The blink of its lamps when it comes into reach again. */ get flash() { return this.mark.own; }
  constructor(private ctx: Ctx, private parked: Parked, private mark: Mark) {
    ctx.on('foot', (v: any) => { if (v && !v.on && v.x !== undefined && this.mode === OFF) { let d = .5; for (const s of this.close) { const e = hypot(s.px - v.x, s.pz - v.z); if (e < d) { d = e; this.best = s; } } this.mount(); } });      // the one he walked up to, whatever is nearer now
    ctx.on('seated', (v: any) => { const S = ctx.foot?.scooter; if (v.on && this.mode === OFF && S) this.aside(S); });      // while the picture changes to the seat
  }
  /** Picked another one on the map: if one stands beside the own one, it stays there. */
  picked() { if (this.mode === OFF && this.mine) { this.parked.show(null); this.parked.leave(this.mine); this.mine = null; this.far = true; } }
  /** Where a scooter comes to rest at a place: both wheels on the ground, leaning onto its stand, which reaches down to the ground too. */
  rest(x: number, y: number, z: number, yaw: number, out: Pose) {
    const W = this.ctx.world, s = sin(yaw), c = -cos(yaw), A = W.ground(x + s * HALF, z + c * HALF, y + .3).y, B = W.ground(x - s * HALF, z - c * HALF, y + .3).y; out.x = x; out.y = (A + B) / 2 - .004; out.z = z; out.rx = atan((A - B) / HALF / 2); out.ry = -yaw; out.steer = ASKEW; out.stand = 1;
    const lx = x + c * .15, lz = z - s * .15, L = W.ground(lx, lz, y + .3).y + .004; out.rz = min(.15, max(.05, .075 + atan((out.y - L) / .15))); M.compose(P.set(out.x, out.y, out.z), Q.setFromEuler(E.set(out.rx, out.ry, out.rz, 'YXZ')), ONE); P.copy(HINGE).applyMatrix4(M); V.copy(OUT).transformDirection(M); out.leg = min(.18, max(.105, (L - P.y) / min(-.3, V.y)));
  }
  /** What stands in the street is in everybody's way: cars wait behind it, and so does the taxi one has just got into. When nobody looks it is put onto the pavement, beside the kerb. */
  private aside(s: { x: number; y: number; z: number; yaw: number }): boolean {
    const W = this.ctx.world, g0 = W.ground(s.x, s.z, s.y + .5); if (g0.deck || g0.cls !== ROAD) return false; const g = this.ctx.graph.nearest(s.x, s.z, 18, e => !!e.ride && !e.tunnel && !e.bridge); if (!g) return false; const own = g.side > 0 ? 1 : -1, yaw = atan2(g.dx, -g.dz);
    const free = (x: number, z: number, y: number) => { const q = W.ground(x, z, y + .5); return !q.deck && q.cls === WALK && abs(q.y - y) < .35 && !W.collide(x, z, .28, q.y).hit; };
    for (const e of [own, -own]) for (const a of AWAY) { const kerb = e > 0 ? g.edge.wr : g.edge.wl; for (let d = max(.5, kerb - .8); d < kerb + 2.5; d += .2) {
      const u = -g.dz * e, v = g.dx * e, q = W.ground(g.x + g.dx * a + u * d, g.z + g.dz * a + v * d, s.y + 1.5); if (q.deck || q.cls !== WALK) continue; const x = g.x + g.dx * a + u * (d + .4), z = g.z + g.dz * a + v * (d + .4); if (free(x, z, q.y) && free(x + g.dx * .6, z + g.dz * .6, q.y) && free(x - g.dx * .6, z - g.dz * .6, q.y)) { s.x = x; s.z = z; s.y = q.y; s.yaw = cos(yaw - s.yaw) < 0 ? wrap(yaw + PI) : yaw; return true; } break;
    } } return false;
  }
  /** Nobody sees what happens there. */
  private unseen(x: number, z: number, m: number) { const c = this.ctx.camera, dx = x - c.position.x, dz = z - c.position.z, d = hypot(dx, dz); if (d < m) return false; if (d > 90) return true; c.getWorldDirection(V); return dx * V.x + dz * V.z < 0; }
  private tidied = 0; private tidy = new WeakSet<Spot>();
  /** Once a second: does one of the player's scooters stand in the street, and is he away? */
  private clean(dt: number, f: Foot) {
    if ((this.tidied += dt) < 1) return; this.tidied = 0; const S = f.scooter; if (this.mode === OFF && S && this.mine && this.age > 4 && !f.seated && this.unseen(S.x, S.z, 12)) this.aside(S);
    for (const s of this.parked.left) if (!this.tidy.has(s) && this.unseen(s.px, s.pz, 12)) { this.tidy.add(s); const n = { x: s.px, y: s.py, z: s.pz, yaw: -s.ry }; if (this.aside(n)) { const T = pose(); this.rest(n.x, n.y, n.z, n.yaw, T); this.parked.remove(s); const t = this.parked.put(T.x, T.y, T.z, T.rx, T.ry, T.rz, 7); this.tidy.add(t); this.parked.leave(t); break; } }
  }
  /** Who has the scooter? P: how it was drawn last. Before anything is drawn. */
  frame(dt: number, P: Pose) {
    const c = this.ctx, f = c.foot, m = f?.mix ?? 0; if (!f) return; this.push += dt;
    if (this.mode !== OFF && f.on && !(this.mode === ON && m <= this.last)) this.leave(f, P); else if (this.mode === OFF && !f.on) { if (m > 0) this.mount(); else { /* a trip by map: the own one is seen where it stood until the camera has landed */ this.parked.show(this.mine); this.mode = RIDES; this.clear(); this.far = false; this.power = 1; this.off = 0; } } else if (this.mode === ON && m <= 0 && !f.on) { this.mode = RIDES; this.off = 0; }
    this.clean(dt, f);
    this.last = m; const S = f.scooter; if (this.mode === OFF && S) {
      this.age += dt; const w = this.was; if (S.x !== w.x || S.z !== w.z) { const y = this.to.y; this.rest(S.x, S.y, S.z, S.yaw, this.to); this.from.x += S.x - w.x; this.from.y += this.to.y - y; this.from.z += S.z - w.z; w.x = S.x; w.z = S.z; if (this.mine) { this.parked.show(null); this.mine = null; } }
      if (m >= 1 && !this.mine && !this.far) { this.mine = this.parked.put(this.to.x, this.to.y, this.to.z, this.to.rx, this.to.ry, this.to.rz, 7); this.stamp = -1; }
      this.power = 1 - sm(DARK, DARK + .7, this.age); const q = c.camera.position, T = this.to, d = (q.x - T.x) ** 2 + (q.y - T.y) ** 2 + (q.z - T.z) ** 2, k = this.far ? FAR - 2 : FAR; if (this.mine) { this.far = this.power <= 0 && d > k * k; this.parked.show(this.far ? this.mine : null); }
    } this.seek(dt, f);
  }
  private leave(f: Foot, P: Pose) { copy(this.from, P); const S = f.scooter ?? { x: P.x, y: P.y, z: P.z, yaw: -P.ry }; this.rest(S.x, S.y, S.z, S.yaw, this.to); this.was.x = S.x; this.was.z = S.z; this.mode = OFF; this.age = 0; this.rock = 9; this.off = 0; this.side = 0; this.calm = true; this.far = false; this.mine = null; this.landed = false; this.power = 1; }
  /** Onto the one in reach: the player's own, or another one, which leaves the parked ones while the own one joins them. */
  private mount() {
    const b = this.best; this.clear(); this.mode = ON; this.start = max(.05, this.ctx.foot!.mix); this.landed = false; this.parked.show(null); this.far = false; this.off = 1;
    if (b && b !== this.mine) { if (this.mine) this.parked.leave(this.mine); this.parked.remove(b); const F = this.from; F.x = b.px; F.y = b.py; F.z = b.pz; F.rx = b.rx; F.ry = b.ry; F.rz = b.rz; F.steer = ASKEW; F.stand = 1; F.leg = LEG; this.power = 0; }
    else copy(this.from, this.at); this.mine = null; this.best = null; this.calm = true;
  }
  /** As drawn last. */ private at = pose();
  /** Turns the riding pose P into what is to be seen now. */
  shape(dt: number, P: Pose) {
    const c = this.ctx, f = c.foot; if (this.mode === RIDES || !f) { copy(this.at, P); return; } const A = this.from, m = f.mix;
    if (this.mode === OFF) {
      const T = this.to, k = sm(0, .75, m), l = sm(.3, 1, m); if (l >= 1 && !this.landed) { this.landed = true; this.rock = 0; c.emit('stand', { x: T.x, z: T.z, down: true }); } this.rock += dt; const r = this.rock < 1.2 ? exp(-this.rock * 5.5) * sin(this.rock * 21) * .016 : 0;
      this.blend(P, A, T, k, k, l, sm(.1, .9, m), sm(.2, .72, m)); P.rz += r; P.steer += r * 1.6; if (!this.side || m < .12) { const s = (f.x - P.x) * cos(P.ry) - (f.z - P.z) * sin(P.ry); this.side = s > .02 ? 1 : -1; } this.off = min(1, m / .3);
    } else {
      // first to where it is wanted, upright; then, with the feet on the deck, into the hands of the physics
      if (f.on && f.scooter) { const S = f.scooter, T = this.to; this.rest(S.x, S.y, S.z, S.yaw, T); T.y += .004; T.rz = T.steer = T.stand = 0; const t = min(1, (this.start - m) / max(.01, this.start - .3)), lying = abs(A.rz) > .5; this.blend(P, A, T, lying ? sm(.35, 1, t) : sm(.1, .95, t), sm(.2, 1, t), lying ? sm(0, .62, t) : sm(.05, .6, t), sm(.3, 1, t), 1 - sm(.55, 1, t)); if (lying) P.y += .05 * sin(PI * sm(0, .8, t)); }
      else { if (!this.landed) { this.landed = true; if (hypot(P.x - this.at.x, P.z - this.at.z) > 3) { this.mode = RIDES; this.off = 0; this.power = 1; copy(this.at, P); return; } copy(A, this.at); this.start = max(.01, m); this.push = 0; c.emit('stand', { x: P.x, z: P.z, down: false }); } const k = sm(0, 1, 1 - m / this.start); this.blend(P, A, P, k, k, k, k, 1); P.stand = A.stand * (1 - k); }
      this.off = min(1, m / .3); this.power = max(this.power, 1 - sm(.2, .6, m)); this.age = 0;
    } copy(this.at, P);
  }
  private blend(o: Pose, a: Pose, b: Pose, go: number, turn: number, lean: number, bar: number, stand: number) { const ry = a.ry + wrap(b.ry - a.ry) * turn; o.x = mix(a.x, b.x, go); o.y = mix(a.y, b.y, go); o.z = mix(a.z, b.z, go); o.rx = mix(a.rx, b.rx, go); o.ry = ry; o.rz = mix(a.rz, b.rz, lean); o.steer = mix(a.steer, b.steer, bar); o.leg = b === this.to && this.mode === OFF ? b.leg : a.leg; o.stand = stand; }
  /** Which one could be taken now. The nearest; of two about as near the one looked at. */
  private seek(dt: number, f: Foot) {
    let best: Spot | null = null; if (this.mode === OFF && f.act === 'to') best = this.best; else if (this.mode === OFF && f.mix > .97 && !this.ctx.paused) {
      if (this.stamp !== this.parked.stamp || (f.x - this.cx) ** 2 + (f.z - this.cz) ** 2 > 4) { this.stamp = this.parked.stamp; this.cx = f.x; this.cz = f.z; this.parked.around(f.x, f.z, 6, this.close); if (this.mine && hypot(this.mine.px - f.x, this.mine.pz - f.z) < 6) this.close.push(this.mine); this.fence(); }
      let score = 1e9; const lx = sin(f.look.yaw), lz = -cos(f.look.yaw); for (const s of this.close) { if (abs(s.py - f.y) > 1.3) continue; const o = -s.fell * .42, x = s.px + cos(s.ry) * o - f.x, z = s.pz - sin(s.ry) * o - f.z, d = hypot(x, z); if (d > REACH) continue; const q = d - .3 * (x * lx + z * lz) / (d + .3) - (s === this.best ? .12 : 0); if (q < score) { score = q; best = s; } }
      // never in the way of somebody who stands between it and a wall: what overlaps the player gives way
      for (const o of this.rim) if (o.on) o.r = max(.01, min(o.full, hypot(o.x - f.x, o.z - f.z) - BODY));
    }
    if (best !== this.best) { this.best = best; this.way = 0; if (best) for (let k = 0; k < WAYS; k++) this.look(best, k); } const n = this.near;
    if (best) {
      this.look(best, this.way = (this.way + 1) % WAYS); const own = best === this.mine, keep = own ? 2.6 : 1.3; let top = -1e9, to = -best.ry; for (let k = 0; k < WAYS; k++) { const yaw = -best.ry + k * PI * 2 / WAYS, r = this.room[k], v = r - (r < 1.3 ? 6 : 0) + keep * cos(k * PI * 2 / WAYS) + (this.road[k] ? 1.5 : 0) + (yaw === this.heading ? .3 : 0) + .6 * cos(yaw - f.look.yaw); if (v > top) { top = v; to = yaw; } } this.heading = to;
      n.own = own; n.lying = best.fell !== 0; n.yaw = wrap(to); n.x = best.px; n.z = best.pz; n.y = best.py; f.near = n;
    } else if (f.near === n) f.near = null;
    if (this.calm && this.mine && hypot(f.x - this.mine.px, f.z - this.mine.pz) > REACH + .3) this.calm = false;
    this.mark.frame(dt, this.ctx, this.ctx.cameraman ? null : best, best === this.mine, this.calm && best === this.mine);
  }
  /** What is solid about a scooter is not in its own way. */ private hush(s: Spot) { for (const o of this.rim) if (o.on) { o.keep = o.r; o.r = -9; } if (s.solid) { this.held = s.solid.r; s.solid.r = -9; } } private loud(s: Spot) { for (const o of this.rim) if (o.on) o.r = o.keep; if (s.solid) s.solid.r = this.held; } private held = 0;
  /** How far one could ride off in direction k (0 = as it stands), and whether that leads onto the street. */
  private look(s: Spot, k: number) { const W = this.ctx.world, a = -s.ry + k * PI * 2 / WAYS, u = sin(a), v = -cos(a); this.hush(s); let y = s.py, d = 0, road = 0; for (d = .4; d <= ROOM; d += .35) { const x = s.px + u * d, z = s.pz + v * d, g = W.ground(x, z, y + .3); if (!g.deck && g.cls === WATER || abs(g.y - y) > .45 || W.collide(x, z, .32, g.y).hit) break; y = g.y; if (g.cls === ROAD && !g.deck) road = 1; } this.loud(s); this.room[k] = d - .35; this.road[k] = road; }
  /** Wheels, middle and bars of the scooters around as things to bump into. */
  private fence() {
    let k = 0; const W = this.ctx.world.moving, add = (s: Spot, ahead: number, left: number, r: number) => { const o = this.rim[k]; if (!o) return; k++; const c = cos(s.ry), n = sin(s.ry); o.x = s.px - n * ahead - c * left; o.z = s.pz - c * ahead + n * left; o.y = s.py; o.full = o.r = r; if (!o.on) { o.on = true; W.add(o); } };
    if (this.mine) { add(this.mine, 0, 0, .19); add(this.mine, .45, 0, .17); add(this.mine, -.45, 0, .14); } for (const s of this.close) { if (s === this.mine) continue; if (s.fell) add(s, .38, .95 * s.fell, .16); else { add(s, .45, 0, .16); add(s, -.45, 0, .13); } } for (; k < this.rim.length; k++) { const o = this.rim[k]; if (o.on) { o.on = false; W.delete(o); } }
  }
  private clear() { this.close.length = 0; this.cx = 1e9; this.mine = this.mode === OFF ? this.mine : null; for (const o of this.rim) if (o.on) { o.on = false; this.ctx.world.moving.delete(o); } const f = this.ctx.foot; if (f && f.near === this.near) f.near = null; }
}
const E = new THREE.Euler(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), V = new THREE.Vector3(), M = new THREE.Matrix4(), ONE = new THREE.Vector3(1, 1, 1);
