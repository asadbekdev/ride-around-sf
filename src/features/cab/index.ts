/** A taxi without a driver, to call and to ride in: one takes out the phone (features/phone), says in the app where to (app.ts), the car comes, one gets in, looks out of the window or skips the way, and gets out at the door. The car itself stays one of the cars of features/cars (fares.ts there finds its way and its place at the kerb); here is what the player does and sees. See docs/cab.md. */
import { Quaternion, Vector3 } from 'three'; import type { Ctx, Feature } from '../../core/types'; import type { Seat } from '../../core/eyes'; import { count } from '../../core/count'; import type { Fares, Goal } from '../cars/fares'; import type { Car, Traffic } from '../cars/traffic'; import { CAB, ROBO } from '../cars/kinds'; import { feature as cars } from '../cars/index'; import { feature as journey } from '../journey/index'; import type { Pick } from '../journey/map'; import { feature as phones } from '../phone/index'; import { miles, TaxiApp } from './app';
const { abs, atan2, hypot, min, sin, cos } = Math, wrap = (a: number) => atan2(sin(a), cos(a));
/** Whom one can call. One more firm: a line here, its body in features/cars, and where one sits in it. */
export interface Firm { id: string; name: string; /** What the car is, for the one who looks out for it. */ car: string; /** The tile of its app. */ icon: string; kind: number; seat: readonly [number, number, number]; /** Beside the open door; both in the car's own axes: x to its left, y up, z ahead. */ door: readonly [number, number] }
/** The mark of Waymo LLC, drawn after the real one: two green bars, two blue ones behind them, a green dot. It stands for the firm whose cars these are; docs/cab.md says more. */
const WAYMO = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#fff" stroke="none"/><g fill="none" stroke-width="6.1" stroke-linecap="round"><path d="M16.95 30.3 24 18M31.1 30.3 38.1 18" stroke="#0078ff"/><path d="M9.9 18l7.05 12.3M24 18l7.1 12.3M38.1 18v.01" stroke="#00eba0"/></g></svg>';
export const FIRMS: Firm[] = [{ id: 'waymo', name: 'Waymo', car: 'White Jaguar, SF on the roof', icon: WAYMO, kind: ROBO, seat: [-.2, 1.2, -.93], door: CAB.door }];
/** '' none; it comes; it stands and waits; one walks to the door; one sits and says where to; it drives; one gets out; it goes. */
type State = '' | 'comes' | 'waits' | 'boards' | 'asks' | 'drives' | 'alights' | 'goes';
/** Metres from which one can get in; seconds it waits at the kerb, and metres it lets one walk away. */ const REACH = 7, PATIENCE = 120, LEASH = 120; /** Seconds from the door to the seat. */ const SLIDE = .45;
let ctx: Ctx; const phone = phones.phone, apps: TaxiApp[] = [];
class Cab {
  state: State = ''; firm = FIRMS[0]; /** What E does now; '' nothing. */ offer = ''; /** The way ahead, x z x z .., for both maps. */ line: number[] = []; /** Counts up whenever the way is another one. */ turns = 0; pick: Pick | null = null; private t = 0; private tick = 0; private x = 0; private z = 0; private tries = 0; private mapped = false; private left = false; private again = false; early = false; private pulled = false; private phase = 0; private from = { x: 0, z: 0 }; private whole = 1; private look: { yaw: number; t: number } | null = null; private busy = false; private rev = -1;
  readonly seat: Seat = { car: this, x: 0, y: 0, z: 0, gx: 0, gy: 0, gz: 0, yaw: 0, q: new Quaternion(), out: false, at: () => this.settle() };
  get fares() { return (cars as any).fares as Fares | undefined; } get car(): Car | null { return this.fares?.car ?? null; } /** One sits in it. */ get inside() { return !!ctx?.foot?.seated; }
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
  private board() { if (!ctx.foot!.follow(dt => this.walk(dt))) return; this.go('boards'); phone.hide(); (journey as any).hud?.said('cab'); this.phase = 0; ctx.input.rest = false; }
  /** To the door by itself: round the car, if one stands on the wrong side. */
  private walk(dt: number) {
    const c = this.car, f = ctx.foot!; if (!c) return; const dx = f.x - c.x, dz = f.z - c.z, l = dx * c.cy - dz * c.sy, a = dx * c.sy + dz * c.cy, half = c.len / 2, side = c.wide / 2 + .55, [q, r] = this.firm.door; let gx = q, gz = r; if (this.phase === 0) { if (l > -c.wide / 2 - .15) { const end = a > .6 ? half + .7 : -half - .7; if (l > side - .3 && abs(a) < half + .3) { gx = side + .2; gz = end; } else { gx = -side - .25; gz = end; } } }
    const p = this.at(c, gx, gz), d = this.phase ? 0 : f.toward(dt, p.x, p.z, 1.9), D = this.at(c, q, r), e = hypot(D.x - f.x, D.z - f.z); if (e < 3.2 && !c.open) this.door(c, 1); if (e < 3) { const L = f.look, k = min(1, dt * 3.2); L.yaw = wrap(L.yaw + wrap(atan2(c.cy, c.sy) - L.yaw) * k); L.pitch += (-.12 - L.pitch) * k; }
    if (!this.phase && (gx === q && d < .22 || f.stuck > .6 && e < 2.2 || f.stuck > 1.5 || this.t > 7)) { this.phase = 1; this.door(c, 1); } if (this.phase) { f.turnTo(dt, atan2(c.cy, c.sy)); if (c.doors > .82) this.sit(c); }
  }
  private door(c: Car, open: number) { if (c.open === open) return; c.open = open; const p = this.at(c, -c.wide / 2, this.firm.door[1]); ctx.emit('doors', { x: p.x, z: p.z, kind: 'car', open: !!open }); }
  private sit(c: Car) { const f = ctx.foot!; this.from.x = f.x; this.from.z = f.z; f.sit(); this.mapped = false; this.seat.out = false; (ctx as any).eyes.seat = this.seat; this.settle(); this.go('asks'); count('cab:got_in'); ctx.emit('seated', { on: true }); }
  private alight() { const c = this.car!; this.go('alights'); this.door(c, 1); this.seat.out = false; }
  /** Stands beside the open door, or as near to it as there is room. */
  private out(to: { x: number; z: number } | null, face: { x: number; z: number } | null) {
    const c = this.car, f = ctx.foot!, list: { x: number; z: number }[] = [], y = c ? c.y : ctx.world.height(to!.x, to!.z); if (c) for (const o of [0, -.35, -.8, -1.4, -2.2, -3]) for (const a of [0, -.8, .9]) list.push(this.at(c, this.firm.door[0] + o, this.firm.door[1] + a)); else list.push(to!); const way = c ? atan2(c.sy, -c.cy) : f.look.yaw; (ctx as any).eyes.seat = null; f.rise(list, y, c ? atan2(-c.cy, -c.sy) : way); f.look.yaw = wrap(way + .35); f.look.pitch = -.08; const r = ctx.ride; r.x = f.x; r.y = f.y; r.z = f.z; r.yaw = f.yaw; r.speed = 0; ctx.emit('seated', { on: false });
    if (face) { const want = atan2(face.x - f.x, f.z - face.z); this.look = { yaw: want, t: 0 }; }
  }
  /** All is over, wherever it stood. */ private over() { this.state = ''; this.offer = ''; this.pick = null; this.line.length = 0; this.turns++; this.busy = false; this.early = false; soon = 0; }
  // ---- every step
  /** Where the seat is now. */
  private settle() { const c = this.car, s = this.seat; if (!c) return; ((cars as any).traffic as Traffic).settle(c); const q = c.q as unknown as number[]; s.car = c; s.q.set(q[0], q[1], q[2], q[3]); const [x, y, z] = this.firm.seat; P.set(x, y, z).applyQuaternion(s.q); s.gx = c.x; s.gy = c.y; s.gz = c.z; s.x = c.x + P.x; s.y = c.y + P.y; s.z = c.z + P.z; s.yaw = atan2(c.sy, -c.cy); }
  /** The car takes the player along. */
  private carry(c: Car) { const f = ctx.foot!, r = ctx.ride; f.x = r.x = c.x; f.y = r.y = c.y; f.z = r.z = c.z; f.yaw = r.yaw = atan2(c.sy, -c.cy); f.speed = 0; r.speed = c.speed; f.cls = r.cls = 0; f.deck = r.deck = false; r.pitch = r.lean = r.bounce = r.bump = 0; }
  private route() { this.fares!.line(this.line); this.turns++; this.rev = this.fares!.plans; }
  step(dt: number) {
    if (this.look) { const L = this.look, l = ctx.foot!.look; L.t += dt; if (L.t > 1.6 || (ctx as any).eyes.idle < .2 && L.t > .3 || !ctx.foot!.on) this.look = null; else if (L.t > .5) l.yaw = wrap(l.yaw + wrap(L.yaw - l.yaw) * min(1, dt * 3.4)); }
    if (!this.state) return; const F = this.fares!, f = ctx.foot!, r = ctx.ride, c = F.car; this.t += dt; this.tick -= dt; const now = this.tick <= 0; if (now) this.tick = .5;
    if ((this.state === 'asks' || this.state === 'drives' || this.state === 'alights' || this.state === 'boards') && f.act !== 'cab') { /* somebody has put the player down elsewhere */ (ctx as any).eyes.seat = null; F.part(); this.over(); return; }
    if (!c) { if (f.seated) this.out({ x: r.x, z: r.z }, null); this.over(); return; } if (now && this.rev !== F.plans) this.route();
    switch (this.state) {
      case 'comes': {
        const away = hypot(r.x - this.x, r.z - this.z); if (away > 500) { F.dismiss(); this.over(); return; } if (now && away > 40 && !c.duty) { this.x = r.x; this.z = r.z; const g = F.aim(r.x, r.z); if (g.length) F.to(g); }
        if (F.lost > 3 || this.t > 170) { if (this.tries++ < 2 && this.send()) return; F.dismiss(); this.over(); this.say('The car did not find a way to you. Try again on a bigger street', 6); phone.buzz(); count('cab:never_came'); return; } if (c.duty === 2) { this.go('waits'); phone.buzz(); count('cab:came'); } break;
      }
      case 'waits': { const d = this.at(c, ...(this.firm.door as [number, number])), m = hypot(d.x - r.x, d.z - r.z), was = this.offer; this.offer = m < REACH && f.on && f.mix >= 1 && !f.act ? 'Get in' : ''; if (was !== this.offer) soon = 0; if (this.t > PATIENCE && m > 12 || m > LEASH) { F.dismiss(); this.over(); this.say(`Your ${this.firm.name} has left`, 4); count('cab:left_without'); } break; }
      case 'boards': if (this.t > 14) this.sit(c); break;
      case 'asks': if (this.t < SLIDE) this.slide(c); else { this.carry(c); if (this.t > 1 && c.open) this.door(c, 0); if (this.t > 1.7 && !this.mapped) { this.mapped = true; const no = this.pick ? this.to(this.pick) : ''; if (this.state === 'asks') { this.pick = null; const app = apps.find(a => a.firm === this.firm); if (app) app.error = no; phone.show(this.firm.id); } } } break;
      case 'drives': {
        this.carry(c); if (c.duty === 2) { if (!this.left || this.again) { if (!c.open && c.doors <= 0) { F.go = true; if (this.again) this.left = this.again = false; } } else { count('cab:arrived'); this.alight(); break; } } else if (c.duty !== 1) this.left = true;
        if (this.early && !this.pulled && c.duty === 0) { this.pulled = true; F.over(); this.route(); } if (this.early && !c.duty && c.idle > 12) { /* nobody has to stay in a car that cannot get on */ F.here(); count('cab:let_out'); this.alight(); break; }
        if (F.lost > 4 && !this.early) { this.early = true; this.pulled = false; this.say('No way through here. The car lets you out', 5); } break;
      }
      case 'alights': this.carry(c); if (c.doors > .85) { const p = this.pick, early = this.early; const face = p && !early ? p.face ?? p : null; this.out(null, face); this.go('goes'); if (p && !early) this.told(p); } break;
      case 'goes': if (this.t > 1.5) this.door(c, 0); if (this.t > 4 && c.doors <= 0) { F.dismiss(); this.over(); } break;
    }
  }
  /** The last half metre into the seat. */
  private slide(c: Car) { const f = ctx.foot!, k = min(1, this.t / SLIDE), s = this.at(c, this.firm.seat[0], this.firm.seat[2]); f.x = this.from.x + (s.x - this.from.x) * k * .8; f.z = this.from.z + (s.z - this.from.z) * k * .8; f.fade = 1 - k; const r = ctx.ride; r.speed = 0; }
  private told(p: Pick) { const f = ctx.foot!, t = p.face ?? p, d = hypot(t.x - f.x, t.z - f.z), way = this.car ? atan2(this.car.sy, -this.car.cy) : f.yaw, a = wrap(atan2(t.x - f.x, f.z - t.z) - way); this.say(p.kind === 'corner' || p.kind === 'street' || p.kind === 'hood' ? p.title : `${p.title}, ${d > 90 ? 'not far from here' : abs(a) < .3 ? 'straight ahead' : a > 0 ? 'on your right' : 'on your left'}`, 7); }
  /** What the app says: a big word and a line. */
  words(): [string, string] {
    const F = this.fares!; switch (this.state) { case 'comes': return [span(F.left().s), this.firm.car]; case 'waits': return ['It is here', ctx.foot!.on ? 'Lights flashing at the curb' : 'Step off the scooter and get in']; case 'drives': if (this.early) return ['Pulling over', 'at the next good place']; return [span(F.left().s), `${miles(F.left().m)} to ${this.pick?.title ?? 'go'}`]; default: return ['Hop in', this.firm.name]; }
  }
  /** What stands on the edge of the phone while it is in the pocket: whose it is, and a word. */
  edge(): [string, string] { switch (this.state) { case 'comes': return [this.firm.name, span(this.fares!.left().s)]; case 'waits': return [this.firm.name, 'is here']; case 'drives': return this.early ? [this.firm.name, 'pulling over'] : [this.pick?.title ?? this.firm.name, span(this.fares!.left().s)]; default: return ['', '']; } }
}
let soon = 0; const span = (s: number) => s < 55 ? `${Math.max(5, Math.round(s / 5) * 5)} s` : `${Math.max(1, Math.round(s / 60))} min`, P = new Vector3(); export const cab = new Cab();
export const feature: Feature & { cab: Cab } = {
  name: 'cab', cab,
  init(c) {
    ctx = c; (c as any).cab = cab; for (const f of FIRMS) { const a = new TaxiApp(c, cab, journey, phone, f); apps.push(a); phone.add(a, true); } const free = () => (journey as any).state === 'ride' && !c.cameraman && !c.paused; c.input.press('Space', () => { if (free() && cab.inside) cab.skip(); });
  },
  step(dt) { cab.step(dt); }, frame(dt) { if ((soon -= dt) > 0) return; soon = .25; const [a, b] = cab.edge(); phone.badge(b ? cab.firm.id : '', a, b); (journey as any).riding?.(cab.inside, cab.offer, cab.state === 'drives' && !cab.early); }
};
