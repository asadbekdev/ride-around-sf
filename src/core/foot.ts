/** The player off the scooter: walks, runs, jumps, looks all round. No drawing in here, like ride.ts. See docs/walk.md.
 *  While `on`, ctx.ride.x/y/z/yaw/speed follow the walker (so streets load, cars stop and stories are told as ever); where the scooter stands is in `scooter`. */
import type { Ctx } from './types'; import type { Getin } from '../features/people/getin'; import { GRASS, PATH, PLAZA, SAND, WALK, WATER, WOOD } from './tile';
export interface Spot { x: number; y: number; z: number; yaw: number }
export type Gait = 'stand' | 'walk' | 'run' | 'jump' | 'fall' | 'land';
/** Metres a second; how fast the speed changes: starting, stopping, in the air. */ export const WALKS = 1.5, RUNS = 5; const PUSH = 9, STOP = 13, AIR = 3;
/** Pull and take-off speed: .55 m high, .6 s in the air. */ const G = 12, UP = Math.sqrt(2 * G * .55);
/** Half the width of the body; the highest step it climbs; the deepest drop it takes (no deeper than a jump gets it back up); the steepest land up and down. */ const R = .25, STEP = .45, DROP = .9, STEEP = 1.1, SHEER = 1.3;
/** Seconds for stepping off and on; seconds of being wedged before he helps himself. */ const T = .7, WEDGED = 1.2; /** 6 mph. */ const SLOW = 2.7; /** Seconds of pushing straight against a car or a wall before he goes round it; how far he looks for its end. */ const LEAN = { car: .3, wall: .7 }, ROUND = { car: 3.4, wall: 7 };
const { abs, atan2, ceil, cos, hypot, max, min, sin, sign, PI } = Math, clamp = (v: number, a: number, b: number) => min(max(v, a), b), wrap = (a: number) => atan2(sin(a), cos(a)), smooth = (k: number) => { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); };
/** Length of a step at a speed: 74 cm strolling, 1.7 m at a run. */ const pace = (v: number) => v < 1.8 ? .42 + .215 * v : .807 + (v - 1.8) * .28;
/** Sent again and again, never new ones. */ const FALL = { x: 0, z: 0, cls: 0, run: false, left: false }, LANDED = { hard: 0 };
export class Foot {
  /** True from the moment the player steps off until a foot is back on a deck. */ on = false;
  /** 0 riding .. 1 on foot; runs while stepping off and on (about .7 s), for camera, scooter and figure. */ mix = 0;
  /** Soles on the ground; yaw = the way the body faces, 0 north, clockwise, like ctx.ride. */ x = 0; y = 0; z = 0; yaw = 0; speed = 0; gait: Gait = 'stand'; /** Seconds in this gait. */ t = 0;
  /** Class of ground under the soles, on a bridge or pier, slope along the way, metres walked. */ cls = 0; deck = false; grade = 0; odo = 0;
  /** Where in the stride, 0 .. 1: at 0 the left foot comes down, at .5 the right one. */ phase = 0; /** Up or down through the air, m/s. */ vy = 0;
  /** Where the camera looks: yaw as above, pitch up is positive. */ look = { yaw: 0, pitch: 0 }; /** Camera behind the back (true) or in the eyes. */ third = true;
  /** The scooter left behind, on its stand; while one steps on, the one that is being taken (it may be wheeled out a little). Null: it is under the rider, at ctx.ride. */ scooter: Spot | null = null;
  /** The scooter one could take now (own or a parked shared one, standing or lying), or null. features/rider writes it. */ near: (Spot & { own: boolean; lying: boolean }) | null = null;
  /** What goes by itself just now: braking before stepping off, stepping off, walking up to a scooter, stepping onto it, or finding a way out. */ act: '' | 'brake' | 'off' | 'to' | 'up' | 'out' | 'cab' = '';
  /** Act 'cab' (features/cab): somebody else leads him, step by step, to the door of a car; seated: he sits in it, and the car carries him. */ led: ((dt: number) => void) | null = null; seated = false; /** His whole body on the way into the seat, in it, and out again (features/people/getin.ts): it says where he is, not x, y, z. */ body: Getin | null = null;
  /** Seconds without getting anywhere, and what is in the way: 'wall', 'car', 'person', 'water', 'step', 'steep' .. or ''. */ stuck = 0; blocked = ''; /** Somebody has put the player down elsewhere: no soft blend of the camera. eyes.ts takes it back. */ cut = false;
  private vx = 0; private vz = 0; private turn = 0; /** Seconds in this act. */ private at = 0; private a: Spot = { x: 0, y: 0, z: 0, yaw: 0 }; private b: Spot = { x: 0, y: 0, z: 0, yaw: 0 }; private own = true; private roll = 0; private mine = false;
  /** Height of the ground under him, and of that he last stood on; in the air; the jump key was down; seconds since it went down, since the ground was left. */ private gy = 0; private hi = 0; private up = false; private held = false; private asked = 9; private off = 0; private tick = 0; private side = 0; private apart = 9; /** Where he was when he last got on. */ private ax = 0; private az = 0; /** The same for a small pocket: seconds within 1.1 m of a spot. */ private bx = 0; private bz = 0; private long = 0; /** Seconds of pushing against a car or a wall; to which side he goes round it, 0: nowhere. */ private lean = 0; private past = 0; private pace = .8; /** Seconds since something other than a wall was in the way: a table, a pole, a car. */ private thing = 9; private goal = { yaw: 0, far: 0, ghost: false, /** Only round something: if that fails, he stays where he is. */ easy: false }; /** How often he has looked for a way out of this place. */ private asks = 0;
  constructor(protected ctx: Ctx) {}
  // ---- off the scooter and onto one
  /** Step off; false where it is not possible (no room, already on foot). Too fast: brakes first, then steps off by itself. */
  leave(): boolean {
    if (this.on || this.act || this.ctx.ride.locked) return false; if (abs(this.ctx.ride.speed) > SLOW) { this.act = 'brake'; this.at = 0; this.ctx.input.rest = true; return true; } return this.down();
  }
  private down(): boolean {
    const r = this.ctx.ride, s = sin(r.yaw), c = -cos(r.yaw), b = this.b; let ok = false; this.act = ''; this.ctx.input.rest = false;
    for (const side of [-1, 1]) { for (const o of [.1, -.25, .45]) { const x = r.x + s * o - c * side * .62, z = r.z + c * o + s * side * .62; if (!this.clear(x, z, r.y) || !this.clear(r.x + s * o - c * side * .4, r.z + c * o + s * side * .4, r.y)) continue; b.x = x; b.z = z; ok = true; break; } if (ok) break; }
    if (!ok) return false; this.on = true; this.act = 'off'; this.at = 0; this.ctx.input.rest = true; this.scooter = { x: r.x, y: r.y, z: r.z, yaw: r.yaw }; this.roll = r.speed; this.a.x = this.x = r.x; this.a.y = this.y = this.gy = this.hi = r.y; this.a.z = this.z = r.z; this.yaw = r.yaw; this.vx = this.vz = this.vy = this.speed = this.stuck = this.turn = this.phase = 0; this.up = false; this.asked = 9; this.mix = 0; this.set('walk');
    r.speed = r.gas = r.brake = r.steer = r.lean = r.kicking = 0; this.ctx.emit('foot', { on: true }); return true;
  }
  /** Take the scooter in `near`; false if there is none. */
  mount(): boolean {
    if (!this.on || this.act === 'to' || this.act === 'up' || this.act === 'cab') return false; const o = this.scooter, n = this.near ?? (o && hypot(o.x - this.x, o.z - this.z) < 1.8 ? o : null); if (!n) return false;
    const a = this.a; a.x = n.x; a.y = n.y; a.z = n.z; a.yaw = n.yaw; this.own = this.near ? this.near.own : true; this.act = 'to'; this.at = 0; this.mix = 1; return true;
  }
  /** The walk is over: somebody has put the player onto a scooter (ride.put). */
  end() {
    if (this.mine) return; this.cut = true; if (!this.on && !this.act && !this.mix) return; const was = this.on && this.act !== 'up'; this.on = this.up = this.seated = false; this.act = ''; this.mix = 0; this.scooter = null; this.led = null; this.body = null; this.vx = this.vz = this.vy = this.speed = this.stuck = this.turn = 0; this.set('stand'); this.ctx.input.rest = false; if (was) this.ctx.emit('foot', { on: false });
  }
  /** One step of the clock. True while the player is on foot and the scooter has nothing to do. */
  step(dt: number): boolean {
    const r = this.ctx.ride; if (!this.on) { if (this.act === 'brake') { this.at += dt; if (abs(r.speed) < SLOW || this.at > 6) { if (!this.down()) { if (abs(r.speed) > .1 && this.at < 6) { this.act = 'brake'; this.ctx.input.rest = true; } else this.ctx.emit('noroom'); } } } if (this.mix > 0 && !this.on) { this.mix = max(0, this.mix - dt / T); this.x = r.x; this.y = r.y; this.z = r.z; this.yaw = r.yaw; this.speed = 0; } return this.on; }
    if (this.act === 'cab' && this.seated) return true; this.at += dt; this.t += dt; const x = this.x, z = this.z; if (this.act === 'cab') this.led?.(dt); else if (this.act === 'off') this.stepOff(dt); else if (this.act === 'up') this.stepOn(); else if (this.act === 'to') this.reach(dt); else if (this.act === 'out') this.leaveHole(dt); else this.walk(dt, this.ctx.input.walk());
    const far = hypot(this.x - x, this.z - z); if (this.body) this.speed = 0; else if (far < 1) this.stride(far, dt); if (!this.on || this.act === 'up') return true; r.x = this.x; r.y = this.y; r.z = this.z; r.yaw = this.yaw; r.speed = this.speed; r.cls = this.cls; r.deck = this.deck; r.grade = this.grade; r.pitch = r.lean = r.bounce = r.bump = 0; return true;
  }
  private stepOff(dt: number) {
    const S = this.scooter!, k = this.at / .45, W = this.ctx.world; this.mix = min(1, this.at / T); if (this.roll) { const d = this.roll * dt, x = S.x + sin(S.yaw) * d, z = S.z - cos(S.yaw) * d, w = .55 * sign(d), g = W.ground(x, z, S.y); if (W.collide(x + sin(S.yaw) * w, z - cos(S.yaw) * w, .2, S.y).hit || g.cls === WATER && !g.deck || abs(g.y - S.y) > .3) this.roll = 0; else { S.x = x; S.z = z; S.y = g.y; this.roll = sign(d) * max(0, abs(this.roll) - 7 * dt); } }
    if (k < 1) { const q = smooth(k); this.x = this.a.x + (this.b.x - this.a.x) * q; this.z = this.a.z + (this.b.z - this.a.z) * q; const g = W.ground(this.x, this.z, this.y); this.gy = g.y; this.y += (g.y + .1 * sin(PI * q) - this.y) * min(1, dt * 20); this.cls = g.cls; this.deck = g.deck; this.ax = this.x; this.az = this.z; return; }
    if (this.mix >= 1) this.act = ''; this.walk(dt, this.ctx.input.walk());
  }
  /** The last steps to the scooter's side. */
  private reach(dt: number) {
    const a = this.a, s = sin(a.yaw), c = -cos(a.yaw), lat = (this.x - a.x) * -c + (this.z - a.z) * s, side = lat < 0 ? -1 : 1, x = a.x - c * side * .42, z = a.z + s * side * .42, dx = x - this.x, dz = z - this.z, d = hypot(dx, dz), left = hypot(a.x - this.x, a.z - this.z); if (d < .1 || left < .4) { this.board(); return; }
    if (this.at > 2.2 || this.stuck > .5) { if (left < 2) this.board(); else { this.act = ''; this.stuck = 0; } return; } this.steer(dt, dx / d, dz / d, min(1.7, .5 + d * 3));
  }
  private board() {
    const a = this.a, b = this.b, r = this.ctx.ride; b.x = this.x; b.y = this.y; b.z = this.z; b.yaw = this.yaw; this.act = 'up'; this.at = 0; this.up = false; this.vy = 0; this.scooter = { x: a.x, y: a.y, z: a.z, yaw: a.yaw }; this.vx = this.vz = this.speed = 0; this.set('walk'); this.ctx.emit('foot', { on: false, own: this.own, x: a.x, z: a.z, yaw: a.yaw });
    // where it can be ridden from: as it stands, or wheeled out a little; the ride waits there already
    const odo = this.own ? r.odo : (abs(a.x * 7.3 + a.z * 3.1) % 1) * 30000; this.room(a); this.mine = true; r.put(a.x, a.z, a.yaw, a.y + .3); this.mine = false; r.odo = odo; a.x = r.x; a.y = r.y; a.z = r.z; a.yaw = r.yaw;
  }
  /** Finds the nearest pose for both wheels to stand free in. */
  private room(a: Spot) {
    const W = this.ctx.world, y = a.y, fits = (x: number, z: number, yaw: number) => { for (const h of [.42, -.42]) { const u = x + sin(yaw) * h, v = z - cos(yaw) * h, g = W.ground(u, v, y); if (g.cls === WATER && !g.deck || abs(g.y - y) > .5 || W.collide(u, v, .31, y).hit || !g.deck && W.inside(u, v)) return false; } return true; }; const x = a.x, z = a.z, yaw = a.yaw;
    for (const d of [0, .25, .5, .8, 1.1, 1.5]) for (let q = 0; q < 7; q++) { const w = yaw + (q % 2 ? 1 : -1) * ceil(q / 2) * PI / 6; for (let k = 0; k < (d ? 12 : 1); k++) { const u = x + sin(yaw + k * PI / 6) * d, v = z - cos(yaw + k * PI / 6) * d; if (fits(u, v, w)) { a.x = u; a.z = v; a.yaw = w; return; } } }
  }
  private stepOn() {
    const n = this.a, b = this.b, S = this.scooter!, k = smooth(this.at / (T * .7)); this.mix = max(.3, 1 - this.at / T); this.x = b.x + (n.x - b.x) * k; this.z = b.z + (n.z - b.z) * k; this.y = b.y + (n.y - b.y) * k; this.yaw = wrap(b.yaw + wrap(n.yaw - b.yaw) * k); S.x += (n.x - S.x) * k; S.y += (n.y - S.y) * k; S.z += (n.z - S.z) * k; S.yaw += wrap(n.yaw - S.yaw) * k;
    if (this.at < T * .7) return; this.on = false; this.act = ''; this.scooter = null; this.set('stand'); this.ctx.input.rest = false;
  }
  private set(g: Gait) { if (this.gait !== g) { this.gait = g; this.t = 0; } }
  /** Counts the steps. */
  private stride(far: number, dt: number) {
    this.speed += (far / dt - this.speed) * min(1, dt * 18); if (this.up) return; this.odo += far; const was = this.phase, v = this.speed; if (v < .12) { this.phase = this.phase < .25 || this.phase > .75 ? 0 : .5; return; } this.phase = (was + far / (2 * pace(v))) % 1;
    const left = was > this.phase, right = was < .5 && this.phase >= .5; if (left || right) { FALL.x = this.x; FALL.z = this.z; FALL.cls = this.cls; FALL.run = v > 2.6; FALL.left = left; this.ctx.emit('step', FALL); }
  }
  // ---- into a car and out of it (features/cab)
  /** From now on `lead` moves him. False: he is busy. */
  follow(lead: (dt: number) => void): boolean { if (!this.on || this.act || this.mix < 1 || this.up) return false; this.act = 'cab'; this.at = this.stuck = 0; this.seated = false; this.led = lead; return true; }
  /** One step towards a place, for whoever leads him. Metres that are left. */
  toward(dt: number, x: number, z: number, v: number) { const dx = x - this.x, dz = z - this.z, d = hypot(dx, dz) || 1e-6; this.steer(dt, dx / d, dz / d, min(v, .4 + d * 3)); return hypot(x - this.x, z - this.z); }
  /** Stands still and turns, for whoever leads him. */
  turnTo(dt: number, yaw: number) { this.steer(dt, 0, 0, 0); this.yaw = wrap(this.yaw + wrap(yaw - this.yaw) * min(1, dt * 7)); }
  sit() { this.seated = true; this.vx = this.vz = this.vy = this.speed = this.turn = 0; this.up = false; this.set('stand'); }
  /** Is there room for him beside a car, to get out? */
  fits(x: number, z: number, y: number) { return this.clear(x, z, y, 1.2); }
  /** Somebody else says where he is; x, z of his hips, the ground under them. */
  borne(x: number, z: number, yaw: number) { const g = this.ctx.world.ground(x, z, this.y + .6); this.x = x; this.z = z; this.y = this.gy = this.hi = g.y; this.cls = g.cls; this.deck = g.deck; this.yaw = wrap(yaw); this.vx = this.vz = this.vy = this.turn = 0; }
  /** Gets out: the first of these places where one can stand; else the nearest pavement. */
  rise(places: { x: number; z: number }[], y: number, yaw: number) {
    this.led = null; this.act = ''; this.seated = false; for (const p of places) { if (!this.clear(p.x, p.z, y, 1.2)) continue; const g = this.ctx.world.ground(p.x, p.z, y); this.place(p.x, g.y, p.z, yaw, g.cls, g.deck); return; } const q = places[0]; this.place(q.x, y, q.z, yaw); this.rescue(true); this.yaw = wrap(yaw);
  }
  // ---- walking
  /** Can one stand here? */
  private clear(x: number, z: number, y: number, tall = .6) { const W = this.ctx.world, g = W.ground(x, z, y); return (g.deck || g.cls !== WATER) && abs(g.y - y) < tall && !W.collide(x, z, R, g.y).hit && (g.deck || !W.inside(x, z)); }
  private walk(dt: number, w: { x: number; z: number; run: boolean; jump: boolean }) {
    const m = hypot(w.x, w.z), l = this.look.yaw, s = sin(l), c = -cos(l), k = m > .08 ? 1 / m : 0; this.asked += dt; if (w.jump && !this.held) this.asked = 0; this.held = w.jump;
    if (this.asked < .14 && !this.up && this.off < .08 && !(this.gait === 'land' && this.t < .09)) { this.up = true; this.vy = UP; this.asked = 9; this.off = 1; this.set('jump'); this.ctx.emit('jump'); }
    this.steer(dt, (s * w.z - c * w.x) * k, (c * w.z + s * w.x) * k, k ? (w.run ? RUNS : WALKS) * min(1, m) : 0); if ((this.stuck > WEDGED || this.long > 5) && this.act === '') this.help();
  }
  /** Goes that way (a unit vector) at that speed, as far as ground, slope and walls allow. */
  private steer(dt: number, ux: number, uz: number, v: number) {
    const W = this.ctx.world; if (this.tick++ % 12 === 0) this.under();      // the land may have come in finer meanwhile
    // hills, sand and water make it slower
    const g = this.grade, wet = this.cls === WATER, soft = wet ? .55 : this.cls === SAND ? .74 : this.cls === GRASS || this.cls === WOOD ? .93 : 1; v *= soft * (g > 0 ? 1 / (1 + 2 * g) : g < -.12 ? 1 / (1 - (g + .12)) : 1); if (this.gait === 'land') v *= .55;
    const tx = ux * v, tz = uz * v, dx = tx - this.vx, dz = tz - this.vz, d = hypot(dx, dz), most = min((this.up ? AIR : v > 0 && (tx * this.vx + tz * this.vz) >= 0 ? PUSH : STOP) * dt, this.up && !v ? 0 : d * min(1, 14 * dt)); if (d > 1e-5) { this.vx += dx / d * most; this.vz += dz / d * most; }
    const px = this.x, pz = this.z; let nx = px + this.vx * dt, nz = pz + this.vz * dt; this.blocked = ''; this.apart += dt; this.thing += dt; const o = this.scooter; if (o && this.act === '') { const f = clamp((nx - o.x) * sin(o.yaw) - (nz - o.z) * cos(o.yaw), -.45, .45), ex = nx - o.x - sin(o.yaw) * f, ez = nz - o.z + cos(o.yaw) * f, e = hypot(ex, ez); if (e < .34 && e > 1e-4) { const p = min(.34 - e, 1.1 * dt); nx += ex / e * p; nz += ez / e * p; } }      // one can step over the scooter, but not run through it
    const q = W.collide(nx, nz, R, this.y); if (q.hit) {
      const into = this.vx * q.nx + this.vz * q.nz; this.blocked = q.hit.kind; if (q.hit.kind !== 'wall') this.thing = 0; if (into < 0) { this.vx -= q.nx * into; this.vz -= q.nz * into; } nx = q.x; nz = q.z;
      if (v && q.hit.r < .75 && q.hit.kind !== 'wall' && q.hit.kind !== 'car' && ux * q.nx + uz * q.nz < -.35) { const lat = ux * -q.nz + uz * q.nx; if (this.apart > .4) this.side = sign(lat) || 1; const a = .6 * v, h = this.vx * -q.nz + this.vz * q.nx; if (h * this.side < a) { this.vx += -q.nz * (this.side * a - h) * min(1, dt * 12); this.vz += q.nx * (this.side * a - h) * min(1, dt * 12); } }      // round things: a step to the side, and past
      else if (v && (q.hit.kind === 'car' || q.hit.kind === 'wall') && this.act === '') this.round(dt, ux, uz, v, q.nx, q.nz, q.hit.kind); this.apart = 0;
      // pushed by something that moves: gently, and never into a house
      const ox = nx - px, oz = nz - pz, l = hypot(ox, oz), far = (hypot(this.vx, this.vz) + 2.4) * dt; if (l > far) { nx = px + ox / l * far; nz = pz + oz / l * far; } if (!this.deck && W.inside(nx, nz) && !W.inside(px, pz)) { nx = px; nz = pz; this.vx = this.vz = 0; }
    }
    if (this.apart > .5 || !v) this.lean = this.past = 0;
    // the shore, high steps, cliffs are walls too: one slides along them
    let y = 0, cls = 0, deck = false; const look = (x: number, z: number) => { const e = this.no(x, z); y = this.ny; cls = this.nc; deck = this.nd; return e; }; const why = nx === px && nz === pz ? '' : look(nx, nz);
    if (why) { this.blocked = why; let ex = 0, ez = 0; for (let k = 0; k < 12; k++) { const a = k * PI / 6, u = sin(a), w = cos(a); if (this.no(px + u * .4, pz + w * .4)) { ex -= u; ez -= w; } } const l = hypot(ex, ez); let go = false; if (l > .1) { ex /= l; ez /= l; const mx = nx - px, mz = nz - pz, into = min(0, mx * ex + mz * ez); nx = px + mx - ex * into + ex * .001; nz = pz + mz - ez * into + ez * .001; const h = min(0, this.vx * ex + this.vz * ez); this.vx -= ex * h; this.vz -= ez * h; go = !look(nx, nz) && !W.collide(nx, nz, R - .02, this.y).hit; } if (!go) { nx = px; nz = pz; this.vx *= .5; this.vz *= .5; this.under(); y = this.gy; cls = this.cls; deck = this.deck; } } else if (nx === px && nz === pz) { y = this.gy; cls = this.cls; deck = this.deck; }
    this.x = nx; this.z = nz; const far = hypot(nx - px, nz - pz); if (far > 1e-4) { const t = deck ? clamp((y - this.gy) / far, -.4, .4) : (W.height(nx + (nx - px) / far * .5, nz + (nz - pz) / far * .5) - W.height(nx - (nx - px) / far * .5, nz - (nz - pz) / far * .5)); this.grade += (clamp(t, -1.5, 1.5) - this.grade) * min(1, far * (deck ? 1.2 : 5)); } this.cls = cls; this.deck = deck;
    this.height(dt, y); this.face(dt, tx, tz, v);
    if (hypot(this.x - this.ax, this.z - this.az) > .35) { this.ax = this.x; this.az = this.z; this.stuck = 0; } else if (v > .1) this.stuck += dt; else this.stuck = max(0, this.stuck - dt);
    if (hypot(this.x - this.bx, this.z - this.bz) > 1.1) { this.bx = this.x; this.bz = this.z; this.long = this.asks = 0; } else if (v > .1) this.long += dt;
  }
  /** Pushing straight against a car or a wall: after a moment he goes along it to where it ends, if that is near, else slowly to the side he leans to. n: the way it pushes him. */
  private round(dt: number, ux: number, uz: number, v: number, nx: number, nz: number, kind: 'car' | 'wall') {
    const into = -(ux * nx + uz * nz), tx = -nz, tz = nx, lat = ux * tx + uz * tz; if (into < .5) { this.lean = this.past = 0; return; } const was = this.lean; this.lean += dt; if (this.lean < LEAN[kind]) return;
    if (was < LEAN[kind]) { const yaw = atan2(-nx, nz), least = abs(lat) > .2 ? sign(lat) : 1; this.past = 0; for (let d = .4; d <= ROUND[kind] && !this.past; d += .4) for (const s of [least, -least]) { const a = atan2(tx * s, -tz * s); if (this.way(this.x + nx * .06, this.z + nz * .06, a, d) >= d - .01 && this.way(this.x + nx * .06 + tx * s * d, this.z + nz * .06 + tz * s * d, yaw, 1.1) > 1) { this.past = s; this.pace = .8; break; } } if (!this.past && abs(lat) > .12) { this.past = sign(lat); this.pace = .5; } }
    const w = this.pace * v, h = this.vx * tx + this.vz * tz; if (this.past && h * this.past < w) { const k = (this.past * w - h) * min(1, dt * 9); this.vx += tx * k; this.vz += tz * k; }
  }
  /** Soles on the ground, or through the air. */
  private height(dt: number, y: number) {
    this.gy = y; if (!this.up) this.hi = y; const v = hypot(this.vx, this.vz); if (this.up) { this.off += dt; this.vy -= G * dt; this.y += this.vy * dt; if (this.y > y || this.vy > 0 && this.y > y - .02) { if (this.vy < -4.3) this.set('fall'); return; } if (this.vy > 0) { this.y = y; return; } const hard = clamp((-this.vy - 3.9) / 4.5, 0, 1); this.up = false; this.y = y; this.vy = this.off = 0; this.vx *= .8 - .6 * hard; this.vz *= .8 - .6 * hard; this.set('land'); this.late = .13 + .4 * hard; LANDED.hard = hard; this.phase = 0; this.ctx.emit('landed', LANDED); return; }
    const d = y - this.y; if (d < -.5) { this.up = true; this.vy = 0; this.off = 0; this.set('fall'); return; } this.off = 0; this.y += d > 0 ? min(d, (d > .6 ? 6 : 1.4 + v * 1.3) * dt) : max(d, -(1.8 + v * 1.4) * dt);
    if (this.gait === 'land' && this.t < this.late) return; const r = this.speed; this.set(r < .12 ? 'stand' : r < (this.gait === 'run' ? 2.3 : 2.7) ? 'walk' : 'run');
  }
  /** Seconds a landing takes, .13 to .53. */ late = 0;
  /** The body turns towards where it goes; in the eyes view, standing, it follows the head. */
  private face(dt: number, tx: number, tz: number, v: number) {
    let to = this.yaw; if (v > .05) to = atan2(tx * .6 + this.vx * .4, -(tz * .6 + this.vz * .4)); else if (!this.third && this.act === '') { const d = wrap(this.look.yaw - this.yaw); if (abs(d) > .9 || abs(this.turn) > .3) to = this.look.yaw; } if (this.up) to = this.yaw + wrap(to - this.yaw) * .3;
    const top = v > 2 ? 8 : 10, w = clamp(wrap(to - this.yaw) * 11, -top, top); this.turn += (w - this.turn) * min(1, dt * 20); this.yaw = wrap(this.yaw + this.turn * dt);
  }
  /** Why one cannot go to a spot although nothing stands there; leaves behind what the ground is like. */ private ny = 0; private nc = 0; private nd = false;
  private no(x: number, z: number): '' | 'water' | 'step' | 'cliff' | 'steep' {
    const W = this.ctx.world, g = W.ground(x, z, this.y + .6), from = this.up ? this.y - .1 : this.gy;  /* a deck at the height of the chest is in the way too */ this.ny = g.y; this.nc = g.cls; this.nd = g.deck; if (g.deck) return g.y - from > STEP ? 'step' : this.hi - g.y > DROP ? 'cliff' : '';
    if (this.deck && from - g.y > .2 && this.crack(x, z, from)) { this.ny = from; this.nc = this.cls; this.nd = true; return ''; }
    if (g.cls === WATER) { const h = W.height(x, z); if (h < .3 || W.surface(x, z) === WATER) return 'water'; this.ny = h; }      // the wet edge of a beach: up to the ankles
    if (g.y - from > STEP) return 'step'; if (this.hi - g.y > DROP) return 'cliff'; if (this.deck || this.up) return ''; const dx = x - this.x, dz = z - this.z, l = hypot(dx, dz); if (l < 1e-5) return ''; const h = (W.height(this.x + dx / l * .6, this.z + dz / l * .6) - W.height(this.x, this.z)) / .6, made = g.cls <= WALK || g.cls === PATH || g.cls === WOOD || g.cls === PLAZA ? 2 : 1; return h > STEEP * made ? 'steep' : h < -SHEER * made ? 'cliff' : '';      // where there is a path there are stairs
  }
  /** Decks are put together of pieces: is this only a crack between two of them? */
  private crack(x: number, z: number, y: number) { const W = this.ctx.world; for (let k = 0; k < 4; k++) { const g = W.ground(x + (k & 1 ? .3 : -.3), z + (k & 2 ? .3 : -.3), y - .3); if (g.deck && abs(g.y - y) < .3) return true; } return false; }
  /** What he stands on. */
  private under() { const g = this.ctx.world.ground(this.x, this.z, this.y - .3); if (!g.deck && g.cls === WATER && !this.deck) { const h = this.ctx.world.height(this.x, this.z); if (h > max(.3, this.gy)) this.gy = this.hi = h; return; } if (!g.deck && (g.cls === WATER || this.deck && this.gy - g.y > .2 && this.crack(this.x, this.z, this.gy))) return; this.gy = g.y; if (!this.up) this.hi = g.y; this.cls = g.cls; this.deck = g.deck; }
  // ---- out of holes
  /** Metres one could walk that way from a place. */
  private way(x: number, z: number, yaw: number, far: number, from = this.y) { const W = this.ctx.world, s = sin(yaw), c = -cos(yaw); let y = W.ground(x, z, from).y; for (let d = .15; d <= far; d += .15) { const u = x + s * d, v = z + c * d, g = W.ground(u, v, y + .6); if (g.cls === WATER && !g.deck || abs(g.y - y) > STEP || !g.deck && abs(W.height(u, v) - W.height(u - s * .6, v - c * .6)) > STEEP * .6 * (g.cls <= WALK || g.cls === PATH || g.cls === WOOD ? 2 : 1) || W.collide(u, v, R - .01, y).hit) return d - .15; y = g.y; } return far; }
  /** Wants to go and does not get anywhere: is he only leaning against a wall, or is there no way out? */
  private help() {
    const g = this.goal, w = this.wish(); this.stuck = WEDGED - .8; this.long = 3; let open = 0, best = -9; for (let k = 0; k < 16; k++) { const a = k * PI / 8, far = this.way(this.x, this.z, a, 1.2); if (far < .9) continue; open++; const p = cos(a - w); if (p > best) { best = p; g.yaw = a; } } if (open > 3 && !this.ctx.world.within(this.x, this.z, this.y)) { if (this.thing < .4 && best > -.3) { this.at = 0; g.far = .9; g.ghost = false; g.easy = true; this.act = 'out'; } return; }      // a wall is only leant on; round a table he goes
    this.at = 0; g.easy = false; this.asks++; if (open) { g.far = 1.3; g.ghost = false; this.act = 'out'; return; }
    // no gap wide enough: he squeezes through to the nearest open spot
    const W = this.ctx.world; for (const r of [.4, .7, 1, 1.4, 1.8, 2.3, 2.8]) for (let k = 0; k < 16; k++) { const a = w + (k % 2 ? 1 : -1) * ceil(k / 2) * PI / 8, x = this.x + sin(a) * r, z = this.z - cos(a) * r; let firm = true; for (const f of [.25, .5, .75]) { const u = this.x + sin(a) * r * f, v = this.z - cos(a) * r * f, q = W.ground(u, v, this.y); if (abs(q.y - this.y) > .9 || q.cls === WATER && !q.deck && !this.crack(u, v, this.y)) { firm = false; break; } } if (!firm || !this.clear(x, z, this.y, .8) || !W.within(this.x, this.z, this.y) && (W.within(this.x + sin(a) * r * .33, this.z - cos(a) * r * .33, this.y) || W.within(this.x + sin(a) * r * .66, this.z - cos(a) * r * .66, this.y))) continue; let n = 0; for (let q = 0; q < 8; q++) if (this.way(x, z, q * PI / 4, .9) > .7) n++; if (n < 3) continue; g.yaw = a; g.far = r; g.ghost = true; this.act = 'out'; return; }
    if (this.asks > 1) this.rescue();
  }
  private wish() { const w = this.ctx.input.walk(); return this.look.yaw + atan2(w.x, w.z); }
  private leaveHole(dt: number) {
    const g = this.goal, W = this.ctx.world, x = this.x, z = this.z; if (!g.ghost) this.steer(dt, sin(g.yaw), -cos(g.yaw), 1.3); else { const v = 1.2 * min(1, this.at * 5); this.x += sin(g.yaw) * v * dt; this.z -= cos(g.yaw) * v * dt; const q = W.ground(this.x, this.z, this.y); this.cls = q.cls; this.deck = q.deck; this.vx = sin(g.yaw) * v; this.vz = -cos(g.yaw) * v; this.height(dt, q.y); this.face(dt, this.vx, this.vz, v); }
    g.far -= hypot(this.x - x, this.z - z); if (g.far <= 0) { this.act = ''; this.stuck = 0; this.ax = this.x; this.az = this.z; } else if (this.at > (g.easy ? 1.2 : 3.5)) { this.act = ''; if (!g.easy) this.rescue(); }
  }
  /** Back onto the nearest pavement. */
  rescue(quiet = false) {
    if (!this.on || this.act === 'up' || this.act === 'cab') return; const G2 = this.ctx.graph, W = this.ctx.world, seen = new Set<number>(), list: { d: number; x: number; z: number; y: number; yaw: number }[] = [];
    for (let r = 0; r < 5 && list.length < 12; r++) for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { if (max(abs(i), abs(j)) !== r) continue; for (const k of G2.around(this.x + i * 64, this.z + j * 64)) { const e = G2.edges[k]; if (seen.has(k)) continue; seen.add(k); if (e.tunnel || e.walk < .8) continue; const q = G2.on(e, this.x, this.z); for (const o of [0, 3, -3, 8, -8, 16, -16, 30, -30]) { const s = q.s + o; if (s < 0 || s > e.len) continue; const p = G2.along(e, s); for (const h of [1, -1]) { const w = ((h > 0 ? e.wr : e.wl) + min(e.walk * .5, 1.6)) * h, x = p.x - p.dz * w, z = p.z + p.dx * w; list.push({ d: hypot(x - this.x, z - this.z), x, z, y: e.bridge ? G2.level(e, s) + .3 : 1e9, yaw: atan2(p.dx, -p.dz) }); } } } }
    list.sort((a, b) => a.d - b.d); for (const p of list) { if (!W.slot(p.x, p.z)?.data) continue; const g = W.ground(p.x, p.z, p.y < 1e8 ? p.y : W.height(p.x, p.z) + .4); if (!g.deck && g.cls !== WALK && g.cls !== PATH && g.cls !== PLAZA || !this.clear(p.x, p.z, g.y)) continue; let n = 0; for (let k = 0; k < 8; k++) if (this.way(p.x, p.z, k * PI / 4, 1.2, g.y) > 1) n++; if (n < 3) continue; this.stand(p.x, g.y, p.z, cos(p.yaw - this.look.yaw) < 0 ? p.yaw + PI : p.yaw, g.cls, g.deck, quiet); return; }
    const p = this.ctx.ride['berth'](this.x, this.z, this.yaw); if (p) { const g = W.ground(p.x, p.z, p.y); this.stand(p.x, g.y, p.z, p.yaw, g.cls, g.deck, quiet); }
  }
  /** Stands him somewhere else. */
  stand(x: number, y: number, z: number, yaw: number, cls = 0, deck = false, quiet = false) { this.place(x, y, z, yaw, cls, deck); if (!quiet) this.ctx.emit('rescue', { x, z, foot: true }); }
  private place(x: number, y: number, z: number, yaw: number, cls = 0, deck = false) { this.x = this.ax = x; this.z = this.az = z; this.y = this.gy = this.hi = y; this.yaw = wrap(yaw); this.vx = this.vz = this.vy = this.stuck = this.speed = this.turn = this.grade = 0; this.up = this.seated = false; this.act = ''; this.led = this.body = null; this.mix = 1; this.cls = cls; this.deck = deck; this.set('stand'); }
}
