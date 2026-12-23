/** A taxi without a driver, to call and to ride in: one takes out the phone (features/phone), says in the app where to (app.ts), the car comes, one gets in, looks out of the window or skips the way, and gets out at the door. The car itself stays one of the cars of features/cars (fares.ts there finds its way and its place at the kerb); here is what the player does and sees. See docs/cab.md. */
import { Quaternion, Vector3 } from 'three'; import type { Ctx, Feature } from '../../core/types'; import type { Seat } from '../../core/eyes'; import { count } from '../../core/count'; import type { Fares, Goal } from '../cars/fares'; import type { Car, Traffic } from '../cars/traffic'; import { cabin, CYBER, doorAt, ROBO, ZOOX } from '../cars/kinds'; import { feature as cars } from '../cars/index'; import { feature as journey } from '../journey/index'; import type { Pick } from '../journey/map'; import { feature as phones } from '../phone/index'; import { Getin, type Move, type Place } from '../people/getin'; import { miles, TaxiApp } from './app';
const { abs, atan2, exp, hypot, max, min, sin, cos, PI } = Math, clamp = (v: number, a: number, b: number) => min(max(v, a), b), wrap = (a: number) => atan2(sin(a), cos(a));
/** Whom one can call. One more firm: a line here, its body in features/cars, and where one sits in it (`cabin` in cars/kinds.ts, all in the car's own axes: x to its left, y up, z ahead). */
export interface Firm { id: string; name: string; /** What the car is, for the one who looks out for it. */ car: string; /** The tile of its app. */ icon: string; kind: number }
/** The mark of Waymo LLC, drawn after the real one: two green bars, two blue ones behind them, a green dot. It stands for the firm whose cars these are; docs/cab.md says more. */
const WAYMO = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#fff" stroke="none"/><g fill="none" stroke-width="6.1" stroke-linecap="round"><path d="M16.95 30.3 24 18M31.1 30.3 38.1 18" stroke="#0078ff"/><path d="M9.9 18l7.05 12.3M24 18l7.1 12.3M38.1 18v.01" stroke="#00eba0"/></g></svg>';
/** The script on the doors of the Cybercab, gold on black as on its screen; and Zoox's word in two rows, as on the windows of its cars. Both traced from the real ones (tools/cars/letters.py). */
const CYBERCAB = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#0b0b0c" stroke="none"/><path fill="#d9b673" stroke="none" fill-rule="evenodd" d="M4 26.4 4.1 25.9 4.6 25.5 5.5 25.1 9.4 22.3 9.5 22 9.6 21.8 10.8 21.9 10.9 22.6 11.5 23.1 12.8 24.7 13.2 25 13.3 24.9 14.4 23.2 14.8 22.3 15.1 22.2 15.3 22.2 15.5 22.6 15.4 22.9 14 24.9 13.8 25.4 13.8 25.8 13.5 25.9 13.3 26.2 10.8 30.8 10.4 31.3 10.1 31.5 10 31.4 9.9 31.1 10.1 30.7 10.3 30.2 10.7 29.7 11 29 12.4 26.8 12.9 25.6 12.9 25.4 11 23.4 10.5 23 10.1 22.8 9.3 23.1 7.1 24.5 5.3 25.8 6.4 25.8 8.8 25.6 10.2 25.4 10.5 25.1 11.7 25.4 11.7 25.7 11.3 26.2 8.9 26.3 7.7 26.5 4.2 26.6 4 26.5zM14.2 27.3 14.7 26 15.7 24.6 15.7 24.3 15.5 24.1 15.6 23.9 15.6 23.7 15.7 23.6 16.3 23.5 16.7 23 17.5 21.4 17.8 20.6 17.8 20.1 18.2 20 18.2 19.9 18.6 19.3 18.9 19.4 19 19.6 19.1 20.2 18.5 21 17 23.4 17 23.6 17.1 23.7 19.3 24 20.1 24.2 20.4 24.3 21.2 22.9 21.2 22.6 21 22.5 21.1 22.3 21.3 22.1 21.8 21.9 22.2 21.5 22.5 21.3 22.7 21.6 22.7 22.2 22.7 22.3 24.5 23.2 25.3 23.3 25.4 23.2 25.5 22.8 25.5 21.6 25.8 21.1 25.9 21 26.1 21 26.5 21.4 27 21.6 29.6 21.8 30.9 21.7 31.1 21.9 31.2 22.2 31.4 22 31.6 22 31.8 21.7 32.4 21.3 32.5 21.5 32.5 21.8 32.6 22.1 33 22.5 32.9 22.9 32.8 23 32.6 23 32.6 22.8 32.3 22.5 31.9 22.4 30.3 24.1 29.7 24.7 29.7 24.8 31.8 24.5 34.1 23.9 34.8 22.4 34.8 21.8 35.1 21.2 35.3 20.9 35.6 20.8 35.9 20.9 36.1 21.3 36.1 22.1 36.4 23.4 37.8 23.1 38.9 22.8 41.2 17.1 41.4 16.7 41.8 16.6 41.8 16.8 41.6 17.4 40.6 19.8 39.8 21.9 39.7 22.5 40 22.5 43.7 21.9 43.9 22 44 22.1 42.3 23.4 39.2 26 38.8 26.5 38.3 26.8 38 26.9 37.8 26.7 37.7 26.2 38.4 25.2 38.7 24 38.7 23.6 37.9 23.7 36.7 24.1 37.5 27.6 37.7 28.3 37.7 28.7 37.6 28.8 37.4 28.6 37 27.6 36 24.3 35.4 24.4 34.3 24.7 33.4 26.3 33.1 26.3 33.1 26.2 33.7 24.9 33.6 24.8 32.4 25 29.9 25.6 28.9 26.2 28.5 26.3 29.6 27.5 33.1 30.7 33.2 31 33.1 31.1 32.4 30.7 30.7 29.1 28.4 27.2 27.6 26.5 27.2 26 26.3 25.2 25.8 24.9 25.6 25.1 25.1 26.6 24.9 26.9 24.7 26.8 24.7 26.7 24.7 25.7 20.8 26.4 19.6 26.5 19.5 26.3 19.8 25.6 19.9 25 16.3 26.7 14.8 27.5 14.3 27.5 14.2 27.3zM26.1 23.8 27 24.8 27.9 25.4 28.5 24.6 30 23.2 30.6 22.7 30.6 22.6 28.8 23.2 27.5 23.4 26.2 23.8zM20.3 25.3 20.4 25.4 21.1 25.4 23 25.1 24.3 24.5 24.8 24.5 24.8 24.3 24.9 24.3 24.7 24.2 24.6 23.9 24.2 23.8 22.8 24.3 21.2 24.6 20.5 25 20.3 25.3zM15 26.1 15.1 26.1 15.8 25.9 17 25.2 18.4 24.4 18.4 24.3 18.2 24.3 16.4 24.1 16.2 24.1 15.2 25.5 15 26zM38.9 25 39 25.1 39.2 25 41.9 22.8 41 22.9 39.5 23.2 39.3 23.6 38.9 24.9zM25.8 23.2 25.9 23.3 26.2 23.3 27.2 23 28.3 22.8 29.3 22.4 29.4 22.3 29.3 22.2 27.2 22.1 26.5 22.1 26.1 22.4 25.8 23.1zM21.3 23.7 21.4 23.9 21.7 23.9 22.8 23.7 23.6 23.4 23.4 23.1 22.7 22.8 22.2 22.7 21.7 23.2 21.3 23.7zM34.7 23.6 34.9 23.7 35.7 23.5 35.5 22.6 35.4 22.3 35.3 22.3 34.7 23.6z"/></svg>';
const ZOX = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#17302f" stroke="none"/><path fill="#eef4f1" stroke="none" fill-rule="evenodd" d="M10.3 22.3 10.3 20.6 10.4 20.4 10.8 20 21.1 12 20.9 11.8 10.5 11.8 10.4 11.8 10.3 11.6 10.4 10.4 22.2 10.3 22.6 10.5 22.8 10.9 22.8 12.3 22.5 12.9 12 21.1 12.2 21.3 22.5 21.3 22.7 21.4 22.8 21.6 22.7 22.7 10.8 22.8 10.5 22.6 10.3 22.3zM25.2 18.9 25.2 14.2 25.4 13.3 25.8 12.4 26.2 11.8 26.8 11.2 27.9 10.6 28.8 10.3 34.2 10.3 35.1 10.6 36.1 11.2 36.8 11.9 37.4 12.8 37.8 14.2 37.8 19 37.6 19.9 37.1 20.8 36.8 21.3 36.2 21.9 35.1 22.5 34.2 22.8 28.8 22.8 28 22.6 26.8 21.9 26.2 21.3 25.6 20.2 25.2 18.9zM26.7 14.6 26.8 15 26.8 18.1 26.7 18.4 26.9 19.4 27.5 20.3 27.8 20.6 28.5 21.1 29.2 21.3 33.8 21.3 34.3 21.1 35.1 20.7 35.6 20.2 36 19.5 36.2 18.6 36.2 14.4 36 13.6 35.6 12.9 34.7 12.1 33.8 11.8 29.1 11.8 28.6 12 27.8 12.4 27.4 12.9 27 13.6 26.8 14.6zM10.3 33.8 10.3 29.1 10.5 28.2 10.9 27.3 11.4 26.6 11.9 26.1 13 25.5 13.9 25.2 19.3 25.2 20.2 25.5 21.2 26.1 21.9 26.8 22.5 27.7 22.9 29.1 22.9 33.9 22.7 34.6 22.4 35.5 21.9 36.1 21 37 20.2 37.4 19.3 37.7 13.9 37.7 13.4 37.6 12.5 37.2 11.8 36.7 11.3 36.2 10.7 35.1 10.3 33.8zM11.9 29.5 11.9 33.4 12 34.3 12.6 35.2 12.9 35.5 13.6 36 14.2 36.2 18.9 36.2 19.4 36 20.2 35.6 20.8 35.1 21.2 34.2 21.3 33.5 21.3 29.3 21.1 28.5 20.5 27.5 19.7 26.9 18.9 26.7 14 26.8 13.3 27.1 12.6 27.7 12 28.6 11.9 29.5zM25.2 37.5 25.4 37.2 30.5 31.5 30.2 31 25.5 25.8 25.2 25.4 25.2 25.3 26.9 25.2 27.1 25.3 31.5 30.2 32 29.8 36 25.3 36.2 25.2 37.7 25.2 37.9 25.4 37.4 26 32.6 31.4 32.7 31.6 37.4 36.9 37.9 37.4 37.8 37.6 36.2 37.7 36 37.6 31.6 32.7 31.4 32.8 27.1 37.6 26.9 37.7 25.4 37.7 25.2 37.6z"/></svg>';
export const FIRMS: Firm[] = [{ id: 'waymo', name: 'Waymo', car: 'White Jaguar, SF on the roof', icon: WAYMO, kind: ROBO }, { id: 'zoox', name: 'Zoox', car: 'Pale green, two sliding doors', icon: ZOX, kind: ZOOX }, { id: 'cybercab', name: 'Robotaxi', car: 'Gold Cybercab, doors that go up', icon: CYBERCAB, kind: CYBER }].filter(f => f.kind >= 0);
/** '' none; it comes; it stands and waits; one walks to the door; one sits and says where to; it drives; one gets out; it goes. */
type State = '' | 'comes' | 'waits' | 'boards' | 'asks' | 'drives' | 'alights' | 'goes';
/** Metres from which one can get in; seconds it waits at the kerb, and metres it lets one walk away. */ const REACH = 7, PATIENCE = 120, LEASH = 120; /** Metres from the door at which one that opens by itself does so; how one looks at him from outside while he gets in and out: against the car, clockwise, and up. */ const NEAR = 3.2, SIDE = -1, DOWN = -.16, /** How fast his look turns to the door at most, radians a second. */ WHIRL = 2.4;
let ctx: Ctx; const phone = phones.phone, apps: TaxiApp[] = [];
class Cab {
  state: State = ''; firm = FIRMS[0]; /** What E does now; '' nothing. */ offer = ''; /** The way ahead, x z x z .., for both maps. */ line: number[] = []; /** Counts up whenever the way is another one. */ turns = 0; pick: Pick | null = null; private t = 0; private tick = 0; private x = 0; private z = 0; private tries = 0; private mapped = false; private left = false; private again = false; early = false; private pulled = false; private phase = 0; private whirl = 0; private body: Getin | null = null; private solids: Solid[] = []; private acc = 0; private bend = 0; private v0 = 0; private yaw0 = 0; private glance = { yaw: 0, pitch: 0, next: 2, w: 0 }; private whole = 1; private look: { yaw: number; t: number } | null = null; private busy = false; private rev = -1;
  readonly seat: Seat = { car: this, x: 0, y: 0, z: 0, gx: 0, gy: 0, gz: 0, yaw: 0, q: new Quaternion(), out: false, moves: false, hy: 0, hp: 0, at: () => this.settle() };
  get fares() { return (cars as any).fares as Fares | undefined; } get car(): Car | null { return this.fares?.car ?? null; } /** Seat and door. */ private get room() { return cabin(this.firm.kind) as any; } /** One sits in it. */ get inside() { return !!ctx?.foot?.seated; }
  private go(s: State) { this.state = s; this.t = 0; this.offer = ''; soon = 0; } private say(text: string, s = 5) { (journey as any).hud?.say(text, s, 'cab'); }
  // ---- what the player asks for
  /** Calls one for a ride to p. Says what is wrong, '' when it is on its way. */
  request(p: Pick, firm = this.firm): string {
    const F = this.fares; if (this.state === 'goes') { F!.dismiss(); this.over(); } if (this.state || !ctx.foot) return 'You have a car already'; if (!F || !(cars as any).traffic?.on) return 'No cars are out right now'; if (!this.aim(p).length) return 'No street there that a car can take'; if (hypot(p.x - ctx.ride.x, p.z - ctx.ride.z) < 60) return 'You are already there'; this.tries = 0; this.firm = firm; this.pick = p; if (this.send()) { count('cab:called'); return ''; } this.pick = null; count('cab:none'); return 'No car can get here. Walk to a bigger street';
  }
  /** Calls it off. */
  cancel() { if (this.state !== 'comes' && this.state !== 'waits') return; this.fares!.dismiss(); this.over(); count('cab:called_off'); }
  private send() { const r = ctx.ride; this.x = r.x; this.z = r.z; const c = this.fares!.call(r.x, r.z, this.firm.kind, u => (u % 1 * 17.3) % 1 > .45); if (!c) return false; this.go('comes'); this.whole = Math.max(5, this.fares!.left().s); return true; }
  /** E. True: it had something to do with the car. */
  use(): boolean {
    const f = ctx.foot!; if (this.state === 'waits' && this.offer && f.on) { this.board(); return true; } if (this.state === 'boards' || this.state === 'alights') return true; if (!this.inside) return false;
    if (this.state === 'asks') this.alight(); else if (this.state === 'drives' && !this.early) { this.early = true; this.pulled = false; soon = 0; count('cab:got_out_early'); (journey as any).hud?.used('out'); } return true;
  }
  /** A place on the big map was picked, in the car or for the app. */
  chosen(p: Pick, id = '') { if (!this.inside) { (apps.find(a => a.id === id) ?? apps[0])?.chosen(p); return; } const no = this.to(p); if (no) this.say(no); }
  /** Another place, or the first one, from inside the car. Says what is wrong. */
  to(p: Pick): string {
    const F = this.fares!, c = this.car; if (!c || !this.inside || this.state !== 'asks' && this.state !== 'drives') return 'Not now'; const goals = this.aim(p); if (!goals.length) return 'No street there that a car can take';
    if (hypot(goals[0].x - c.x, goals[0].z - c.z) < 40) return 'You are already there'; const pulls = c.duty === 1; if (!F.to(goals)) { if (this.pick && this.state === 'drives') F.to(this.aim(this.pick)); return 'The car knows no way there'; }
    this.pick = p; this.early = false; this.again = this.state === 'drives' && pulls; if (this.state === 'asks') { c.open = 0; this.left = false; this.go('drives'); } this.whole = Math.max(5, F.left().s); this.route(); soon = 0; return '';
  }
  private aim(p: Pick): Goal[] { return this.fares!.aim(p.x, p.z, p.on ?? '', p.kind === 'place' || p.free ? 380 : 300); }
  /** C: from outside, or from the seat. */ view() { this.seat.out = !this.seat.out; }
  /** Space: fog, and there it is. */
  skip() {
    const p = this.pick; if (this.state !== 'drives' || !p || this.busy || this.early || !this.left && !this.car) return; const g = this.fares!.goal; if (!g || this.car!.duty === 1) return; this.busy = true;
    if (!(journey as any).veil({ x: g.x, z: g.z }, () => { this.busy = false; const F = this.fares!, goals = this.aim(p), n = goals.length ? F.leap(goals) : null; if (n) { this.left = true; this.again = false; this.route(); this.carry(n); (ctx as any).eyes.sy = 0; } else { /* no room for it there: one simply stands there */ this.out({ x: g.x, z: g.z }, goals[0] ?? g); this.over(); } }, () => this.car)) this.busy = false; else { count('cab:skipped'); (journey as any).hud?.used('skip'); }
  }
  // ---- in and out
  /** A point of the car's own axes on the map. */
  private at(c: Car, x: number, z: number) { return { x: c.x + c.cy * x + c.sy * z, z: c.z - c.sy * x + c.cy * z }; }
  /** The same back: a point of the map, in the car's axes. */
  private on(c: Car, x: number, z: number) { const dx = x - c.x, dz = z - c.z; return { x: dx * c.cy - dz * c.sy, z: dx * c.sy + dz * c.cy }; }
  private board() { if (!ctx.foot!.follow(dt => this.walk(dt))) return; this.go('boards'); phone.hide(); (journey as any).hud?.said('cab'); this.phase = 0; this.whirl = 0; ctx.input.rest = false; }
  /** To the door by itself: round the car, if one stands on the wrong side; and in. */
  private walk(dt: number) {
    const c = this.car, f = ctx.foot!; if (!c) return; if (this.phase === 2) { this.moving(dt, c); if (this.body!.done) this.sit(c); return; }
    const R = this.room, m: Move = R.berth.in, own = m.open !== undefined, { x: l, z: a } = this.on(c, f.x, f.z), half = c.len / 2, side = c.wide / 2 + .55, s = Getin.end(m, true), n = this.lean(c), q = s.x + n.x, r = s.z + n.z; let gx = q, gz = r; if (this.phase === 0) { if (l > -c.wide / 2 - .15) { const end = a > .6 ? half + .7 : -half - .7; if (l > side - .3 && abs(a) < half + .3) { gx = side + .2; gz = end; } else { gx = -side - .25; gz = end; } } else if (R.round && a > r + .3) gx -= min(R.round, (a - r) * .7);  /* a wing hangs over the way */ }
    const p = this.at(c, gx, gz), D = this.at(c, q, r), e = hypot(D.x - f.x, D.z - f.z), to = atan2(c.sy, -c.cy) + s.yaw * PI / 180; if (e < NEAR && !own) this.door(c, 1); if (e < 3) { const L = f.look, k = min(1, dt * 3.2), v = wrap((f.third ? atan2(c.sy, -c.cy) + SIDE : to) - L.yaw) * k; this.whirl = min(1, this.whirl + dt * 2.5); L.yaw = wrap(L.yaw + clamp(v, -WHIRL * dt * this.whirl, WHIRL * dt * this.whirl)); L.pitch += ((f.third ? DOWN : -.2) - L.pitch) * k; }
    if (this.phase === 0) { const d = f.toward(dt, p.x, p.z, 1.9); if (gx === q && d < .12) this.phase = 1; else if (f.stuck > 1.2 || this.t > 9) this.phase = 3; }
    else if (this.phase === 3) { const v = min(1.4, .4 + e * 3) * dt; if (e < .12) this.phase = 1; else f.borne(f.x + (D.x - f.x) / e * min(e, v), f.z + (D.z - f.z) / e * min(e, v), f.yaw + wrap(to - f.yaw) * min(1, dt * 5)); }      // something stands in the way: he squeezes past
    else { f.turnTo(dt, to); if (abs(wrap(to - f.yaw)) < .1 && f.speed < .15) { this.start(c, 'in', { ...this.on(c, f.x, f.z), yaw: wrap(f.yaw - atan2(c.sy, -c.cy)) * 180 / PI }); this.seat.out = f.third; (ctx as any).eyes.seat = this.seat; } }
  }
  private door(c: Car, open: number) { if (c.open === open) return; c.open = open; const p = this.at(c, -c.wide / 2, this.room.door[1]); ctx.emit('doors', { x: p.x, z: p.z, kind: 'car', open: !!open }); }
  /** What getin.ts has to know about the car and the street. */
  private readonly place: Place = { x: 0, y: 0, z: 0, q: this.seat.q, ground: (x, z) => ctx.world.ground(x, z, this.place.y + .5).y, door: (p, open) => doorAt(this.firm.kind, p, open) };
  private set(c: Car) { ((cars as any).traffic as Traffic).settle(c); const q = c.q as unknown as number[], p = this.place; this.seat.q.set(q[0], q[1], q[2], q[3]); p.x = c.x; p.y = c.y; p.z = c.z; }
  private lean(c: Car) { this.set(c); return Getin.lean(this.place.q); }
  /** Begins to get in or out: from now on his body says where he is. */
  private start(c: Car, way: 'in' | 'out', at?: { x: number; z: number; yaw?: number }) { this.set(c); if (!this.body || way === 'in') this.body = new Getin(this.room.berth, this.place); this.body.start(way, at); ctx.foot!.body = this.body; this.phase = 2; }
  /** One step of getting in or out. */
  private moving(dt: number, c: Car) {
    const b = this.body!, m: Move = b.berth[b.way === 'out' ? 'out' : 'in'], f = ctx.foot!; this.set(c); if (m.open !== undefined && b.t >= m.open) this.door(c, 1); b.step(dt, c.doors); b.look.w = max(0, b.look.w - dt * 2.5); b.sway.x *= exp(-dt * 4); b.sway.z *= exp(-dt * 4);
    b.trunk(); b.out(P.copy(b.P[0])); f.borne(P.x, P.z, this.seat.yaw + this.turned(b)); this.phase = 2;
  }
  /** Where his hips point, against the car. */ private turned(b: Getin) { P2.set(0, 0, -1).applyQuaternion(b.R[0]); return atan2(P2.x, -P2.z); }
  private sit(c: Car) { const f = ctx.foot!; if (!this.body) { this.start(c, 'in'); this.body!.sit(); } f.sit(); this.phase = 0; this.mapped = false; this.seat.out = false; (ctx as any).eyes.seat = this.seat; this.settle(); this.v0 = c.speed; this.yaw0 = atan2(c.sy, -c.cy); this.go('asks'); count('cab:got_in'); ctx.emit('seated', { on: true }); }
  private alight() { const c = this.car!; this.go('alights'); this.door(c, 1); this.phase = 0; }
  /** A place beside the door where he can stand once he is out; null: something stands there. */
  private free(c: Car) { const e = Getin.end(this.room.berth.out, false), n = this.lean(c); e.x += n.x; e.z += n.z; for (const o of [0, -.3, .25]) for (const a of [0, -.35, .35, -.7]) { const x = e.x + min(o, .1), z = e.z + a, p = this.at(c, x, z); if ((!this.room.back || z <= e.z + .1) && ctx.foot!.fits(p.x, p.z, c.y)) return { x, z }; } return null; }
  /** Out he comes: the way he got in, back again. */
  private leave(dt: number, c: Car) {
    const f = ctx.foot!; if (!this.phase) { this.set(c); const at = this.free(c); if (at) { this.start(c, 'out', at); f.seated = false; f.led = d => this.leave(d, c); this.seat.out = f.third; } else if (this.t > 4) this.gone(null); return; }
    this.moving(dt, c); if (!this.body!.done) return; const g = ctx.world.ground(f.x, f.z, f.y + .5); f.stand(f.x, g.y, f.z, f.yaw, g.cls, g.deck, true); this.done(); this.gone(c);
  }
  /** He stands in the street again. */
  private gone(c: Car | null) { const p = this.pick, early = this.early, face = p && !early ? p.face ?? p : null; if (!c) this.out(null, face); else { ctx.emit('seated', { on: false }); this.facing(face); } this.go('goes'); if (p && !early) this.told(p); }
  private done() { const f = ctx.foot!, r = ctx.ride; (ctx as any).eyes.seat = null; this.body = null; this.phase = 0; r.x = f.x; r.y = f.y; r.z = f.z; r.yaw = f.yaw; r.speed = 0; }
  private facing(face: { x: number; z: number } | null) { const f = ctx.foot!; if (face) this.look = { yaw: atan2(face.x - f.x, f.z - face.z), t: 0 }; }
  /** No way to climb out (the car is gone, or somebody stands before the door and stays): he simply stands beside it, or as near as there is room. */
  private out(to: { x: number; z: number } | null, face: { x: number; z: number } | null) {
    const c = this.car, f = ctx.foot!, list: { x: number; z: number }[] = [], y = c ? c.y : ctx.world.height(to!.x, to!.z); if (c && !to) for (const o of [0, -.35, -.8, -1.4, -2.2, -3]) for (const a of [0, -.8, .9]) list.push(this.at(c, this.room.door[0] + o, this.room.door[1] + a)); else list.push(to!); const way = c ? atan2(c.sy, -c.cy) : f.look.yaw; f.rise(list, y, c ? atan2(-c.cy, -c.sy) : way); f.look.yaw = wrap(way + .35); f.look.pitch = -.08; this.done(); ctx.emit('seated', { on: false }); this.facing(face);
  }
  // ---- the door is solid while it is open
  /** Round things along the open door, for walkers, scooter and player; those of a wing only where it comes down to the head. */
  private solid(c: Car | null) {
    const l: number[][] = (c && c.doors > .12 && this.state !== 'comes' ? this.room.solid : null) ?? []; for (let i = 0; i < Math.max(l.length, this.solids.length); i++) { let o = this.solids[i]; const s = l[i]; if (!s) { ctx.world.moving.delete(o as any); continue; } o ??= this.solids[i] = { x: 0, z: 0, r: 0, kind: 'car', ref: c! }; P3.set(s[0], s[1], s[2]); doorAt(c!.k, P3, c!.doors); if (P3.y > 1.75) { ctx.world.moving.delete(o as any); continue; } const p = this.at(c!, P3.x, P3.z); o.x = p.x; o.z = p.z; o.r = s[3]; o.ref = c!; ctx.world.moving.add(o as any); } this.solids.length = l.length;
  }
  /** May the door shut? Not through him, on its whole way from here (`rim`: points along its edge). */
  private clear(c: Car) { const p = this.on(c, ctx.ride.x, ctx.ride.z); if (this.t < 20) for (const s of (this.room.rim ?? []) as number[][]) for (let o = c.doors; o > -.1; o -= .1) { P3.set(s[0], s[1], s[2]); doorAt(c.k, P3, max(0, o)); if (P3.y < 1.85 && hypot(P3.x - p.x, P3.z - p.z) < .32) return false; } return true; }
  // ---- small life in the seat
  private live(dt: number, c: Car) {
    const b = this.body, e = (ctx as any).eyes, g = this.glance; if (!b) return; b.breath += dt; const yaw = atan2(c.sy, -c.cy), k = 1 - exp(-dt * 3); let a = (c.speed - this.v0) / max(dt, 1e-3), w = wrap(yaw - this.yaw0) / max(dt, 1e-3) * c.speed; if (abs(a) > 12) a = 0; if (abs(w) > 12) w = 0; this.v0 = c.speed; this.yaw0 = yaw; this.acc += (a - this.acc) * k; this.bend += (w - this.bend) * k; b.sway.x = clamp(-this.acc * .018, -.03, .07); b.sway.z = clamp(-this.bend * .016, -.06, .06);
    let y = e.sy, p = e.sp; if (this.seat.out || ctx.cameraman) { if ((g.next -= dt) < 0) { const u = Math.random(), away = this.firm.kind === ZOOX ? 1.2 : 1; g.yaw = u < .42 ? (.75 + .35 * Math.random()) * away : u < .62 ? -.55 - .4 * Math.random() : (Math.random() - .5) * .3; g.pitch = u > .85 ? -.4 : -.03 - .08 * Math.random(); g.next = 2.5 + 4 * Math.random(); } y = g.yaw; p = g.pitch; } const n = 1 - exp(-dt * (this.seat.out || ctx.cameraman ? 3.4 : 14)); b.look.w = min(1, b.look.w + dt * 1.6); b.look.yaw += (clamp(y, -1.15, 1.15) - b.look.yaw) * n; b.look.pitch += (clamp(p, -.6, .45) - b.look.pitch) * n;
  }
  /** All is over, wherever it stood. */ private over() { this.state = ''; this.offer = ''; this.pick = null; this.line.length = 0; this.turns++; this.busy = false; this.early = false; this.body = null; this.phase = 0; this.solid(null); soon = 0; }
  // ---- every step
  /** Where the seat is now. */
  private settle() {
    const c = this.car, s = this.seat, b = this.body; if (!c) return; this.set(c); s.car = c; s.gx = c.x; s.gy = c.y; s.gz = c.z; s.yaw = atan2(c.sy, -c.cy); s.moves = this.phase === 2; if (s.moves) s.out = ctx.foot!.third; if (b) { b.trunk(); b.out(P.copy(b.eye)); s.x = P.x; s.y = P.y; s.z = P.z; b.gaze(GAZE); s.hy = GAZE.yaw; s.hp = GAZE.pitch * .45; } else { const [x, y, z] = this.room.seat; P.set(x, y, z).applyQuaternion(s.q); s.x = c.x + P.x; s.y = c.y + P.y; s.z = c.z + P.z; } if (s.moves && s.out) { s.hy = SIDE; s.hp = DOWN; }
  }
  /** The car takes the player along. */
  private carry(c: Car) { const f = ctx.foot!, r = ctx.ride; f.x = r.x = c.x; f.y = r.y = c.y; f.z = r.z = c.z; f.yaw = r.yaw = atan2(c.sy, -c.cy); f.speed = 0; r.speed = c.speed; f.cls = r.cls = 0; f.deck = r.deck = false; r.pitch = r.lean = r.bounce = r.bump = 0; }
  private route() { this.fares!.line(this.line); this.turns++; this.rev = this.fares!.plans; }
  step(dt: number) {
    if (this.look) { const L = this.look, l = ctx.foot!.look; L.t += dt; if (L.t > 1.6 || (ctx as any).eyes.idle < .2 && L.t > .3 || !ctx.foot!.on) this.look = null; else if (L.t > .5) l.yaw = wrap(l.yaw + wrap(L.yaw - l.yaw) * min(1, dt * 3.4)); }
    if (!this.state) return; const F = this.fares!, f = ctx.foot!, r = ctx.ride, c = F.car; this.t += dt; this.tick -= dt; const now = this.tick <= 0; if (now) this.tick = .5;
    if ((this.state === 'asks' || this.state === 'drives' || this.state === 'alights' || this.state === 'boards') && f.act !== 'cab') { /* somebody has put the player down elsewhere */ (ctx as any).eyes.seat = null; F.part(); this.over(); return; }
    if (!c) { if (f.act === 'cab') this.out({ x: r.x, z: r.z }, null); this.over(); return; } this.solid(c); if (now && this.rev !== F.plans) this.route();
    switch (this.state) {
      case 'comes': {
        const away = hypot(r.x - this.x, r.z - this.z); if (away > 500) { F.dismiss(); this.over(); return; } if (now && away > 40 && !c.duty) { this.x = r.x; this.z = r.z; const g = F.aim(r.x, r.z); if (g.length) F.to(g); }
        if (F.lost > 3 || this.t > 170) { if (this.tries++ < 2 && this.send()) return; F.dismiss(); this.over(); this.say('The car did not find a way to you. Try again on a bigger street', 6); phone.buzz(); count('cab:never_came'); return; } if (c.duty === 2) { this.go('waits'); phone.buzz(); count('cab:came'); } break;
      }
      case 'waits': { const d = this.at(c, ...(this.room.door as [number, number])), m = hypot(d.x - r.x, d.z - r.z), was = this.offer; this.offer = m < REACH && f.on && f.mix >= 1 && !f.act ? 'Get in' : ''; if (was !== this.offer) soon = 0; if (this.t > PATIENCE && m > 12 || m > LEASH) { F.dismiss(); this.over(); this.say(`Your ${this.firm.name} has left`, 4); count('cab:left_without'); } break; }
      case 'boards': if (this.t > 24 && this.phase !== 2) { this.body = null; this.sit(c); } break;
      case 'asks': { this.carry(c); this.live(dt, c); if (this.t > .35 && c.open) this.door(c, 0); if (this.t > 1.2 && !this.mapped) { this.mapped = true; const no = this.pick ? this.to(this.pick) : ''; if (this.state === 'asks') { this.pick = null; const app = apps.find(a => a.firm === this.firm); if (app) app.error = no; phone.show(this.firm.id); } } } break;
      case 'drives': {
        this.carry(c); this.live(dt, c); if (c.duty === 2) { if (!this.left || this.again) { if (!c.open && c.doors <= 0) { F.go = true; if (this.again) this.left = this.again = false; } } else { count('cab:arrived'); this.alight(); break; } } else if (c.duty !== 1) this.left = true;
        if (this.early && !this.pulled && c.duty === 0) { this.pulled = true; F.over(); this.route(); } if (this.early && !c.duty && c.idle > 12) { /* nobody has to stay in a car that cannot get on */ F.here(); count('cab:let_out'); this.alight(); break; }
        if (F.lost > 4 && !this.early) { this.early = true; this.pulled = false; this.say('No way through here. The car lets you out', 5); } break;
      }
      case 'alights': if (!this.phase) { this.carry(c); this.live(dt, c); this.leave(dt, c); } break;
      case 'goes': if (this.t > .5 && this.clear(c)) this.door(c, 0); if (this.t > 3 && c.doors <= 0) { F.dismiss(); this.over(); } break;
    }
  }
  private told(p: Pick) { const f = ctx.foot!, t = p.face ?? p, d = hypot(t.x - f.x, t.z - f.z), way = this.car ? atan2(this.car.sy, -this.car.cy) : f.yaw, a = wrap(atan2(t.x - f.x, f.z - t.z) - way); this.say(p.kind === 'corner' || p.kind === 'street' || p.kind === 'hood' ? p.title : `${p.title}, ${d > 90 ? 'not far from here' : abs(a) < .3 ? 'straight ahead' : a > 0 ? 'on your right' : 'on your left'}`, 7); }
  /** What the app says: a big word and a line. */
  words(): [string, string] {
    const F = this.fares!; switch (this.state) { case 'comes': return [span(F.left().s), this.firm.car]; case 'waits': return ['It is here', ctx.foot!.on ? 'Lights flashing at the curb' : 'Step off the scooter and get in']; case 'drives': if (this.early) return ['Pulling over', 'at the next good place']; return [span(F.left().s), `${miles(F.left().m)} to ${this.pick?.title ?? 'go'}`]; default: return ['Hop in', this.firm.name]; }
  }
  /** What stands on the edge of the phone while it is in the pocket: whose it is, and a word. */
  edge(): [string, string] { switch (this.state) { case 'comes': return [this.firm.name, span(this.fares!.left().s)]; case 'waits': return [this.firm.name, 'is here']; case 'drives': return this.early ? [this.firm.name, 'pulling over'] : [this.pick?.title ?? this.firm.name, span(this.fares!.left().s)]; default: return ['', '']; } }
}
let soon = 0; const span = (s: number) => s < 55 ? `${Math.max(5, Math.round(s / 5) * 5)} s` : `${Math.max(1, Math.round(s / 60))} min`, P = new Vector3(), P2 = new Vector3(), P3 = new Vector3(), GAZE = { yaw: 0, pitch: 0 }; interface Solid { x: number; z: number; r: number; kind: string; ref: object } export const cab = new Cab();
export const feature: Feature & { cab: Cab; firms: Firm[] } = {
  name: 'cab', cab, firms: FIRMS,
  init(c) {
    ctx = c; (c as any).cab = cab; for (const f of FIRMS) apps.push(new TaxiApp(c, cab, journey, phone, f)); for (const a of [...apps].reverse()) phone.add(a, true); /* each goes to the front */ const free = () => (journey as any).state === 'ride' && !c.cameraman && !c.paused; c.input.press('Space', () => { if (free() && cab.inside) cab.skip(); });
  },
  step(dt) { cab.step(dt); }, frame(dt) { if ((soon -= dt) > 0) return; soon = .25; const [a, b] = cab.edge(); phone.badge(b ? cab.firm.id : '', a, b); (journey as any).riding?.(cab.inside, cab.offer, cab.state === 'drives' && !cab.early); }
};
