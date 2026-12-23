/** The scooter: motor, hills, kerbs, walls. No drawing in here: robots run it many times faster than real time. */
import type { Ctx } from './types'; import type { Solid } from './world'; import { GRASS, SAND, WATER, WOOD } from './tile';
export const MPH = 2.23694, LONG = 1.12 /* wheelbase */, STEP = 1 / 120;
/** Going back: m/s it reaches, m/s² it gets there with, seconds it stands first when the brake that stopped it is still held. */
const BACK = 3.2, PULL = 4.2, WAIT = .25;
/** The body is two round things, one ahead of the middle and one behind it, H metres off and R wide. */
const H = .42, R = .3, clamp = (v: number, a: number, b: number) => Math.min(Math.max(v, a), b), wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** Running into things: into = 1 straight on, 0 along it. From BLUNT on, and not at a walking pace, it bounces back, below that it slides along. Seconds of rolling back; seconds of pushing against something until the rider turns the scooter; metres round a place where he has helped himself that count as the same trouble, and how often he tries there. */
const BLUNT = .84, KNOCK = .2, PUSHES = .45, SAME = 3, TRIES = 6; /** Who runs into the same row of cars again and again wants to get past it: metres and seconds that count as again, and how often. */ const AREA = 12, WHILE = 14, AGAIN = 2;
interface Berth { x: number; z: number; yaw: number; y: number }
export class Ride {
  /** Middle of the wheelbase; yaw 0 looks north (-z), grows clockwise (to the east). */
  x = 0; z = 0; y = 0; yaw = 0; speed = 0;
  /** What the drawing needs: bar angle, lean, pitch of the deck, up-and-down of the suspension, how hard motor and brake work (0..1). */
  steer = 0; lean = 0; pitch = 0; roll = 0; bounce = 0; gas = 0; brake = 0; kicking = 0; grade = 0; cls = 0; deck = false; odo = 0; bump = 0; locked = false; fell = 0;
  /** Seconds without getting anywhere although the rider wants to. What holds him: 'wall', 'car', 'tree', 'water', 'step' .. or ''. */ stuck = 0; blocked = ''; hits = 0; safe = { x: 0, z: 0, yaw: 0 };
  private vy = 0; private fy = 0; private by = 0; private left = 0; private ax = 0; private az = 0; /** Seconds since the last touch. */ private apart = 9; private side = 0; /** Seconds since the brake brought it to a stand. */ private stood = 9;
  /** Pushing the scooter out of a corner on foot: where it is to look, for how long already, how far. */ private walk: { yaw: number; t: number; far: number; /** Wanted by somebody going back. */ back: boolean; /** Over or between the things that hold him. */ carry: boolean } | null = null; private walks = 0; /** Where he helped himself last. */ private wx = 0; private wz = 0; /** Seconds left of rolling back from a hit; radians the nose still swings aside; seconds of pushing against something. */ private knock = 0; private swing = 0; private press = 0; /** How often he helped himself hereabouts, where that began, seconds since the last time. */ private again = 0; private gx = 0; private gz = 0; /** The way he was pushed last time there: he keeps to it, and further each time. */ private ox = 0; private oz = 0; private calm = 99;
  constructor(private ctx: Ctx) {}
  get forward() { return { x: Math.sin(this.yaw), z: -Math.cos(this.yaw) }; }
  /** Sets the scooter down. Without y: on the street that runs there, be it on a bridge or under one. A place where nobody can stand (in a house, a tree, the bay) becomes the nearest good one. */
  put(x: number, z: number, yaw = this.yaw, y?: number) {
    this.ctx.foot?.end(); const W = this.ctx.world; let h = y ?? this.level(x, z); if (W.slot(x, z)?.data && !W.free(x, z, h, R + .04, true)) { const p = this.beside(x, z, yaw, h) ?? this.berth(x, z, yaw); if (p) { x = p.x; z = p.z; yaw = p.yaw; h = p.y; } }
    this.x = this.ax = x; this.z = this.az = z; this.yaw = yaw; this.speed = 0; this.steer = this.lean = this.vy = this.fy = this.bounce = this.stuck = this.side = this.walks = this.knock = this.swing = this.press = this.again = 0; this.apart = 9; this.blocked = ''; this.walk = null; this.y = this.by = W.ground(x, z, h).y; this.safe = { x, z, yaw }; this.odo = 0;
  }
  /** Height to look for ground from, at a place on the map: that of the street there. */
  private level(x: number, z: number) { const W = this.ctx.world, G = this.ctx.graph, land = W.height(x, z) + .3, s = G.nearest(x, z, 14, e => e.ride && !e.tunnel && !e.bridge) ?? null, d = G.nearest(x, z, 14, e => e.bridge && !e.tunnel), on = (q: typeof s) => !!q && q.dist < (q.side > 0 ? q.edge.wr : q.edge.wl) + 2; if (d && on(d) && (!on(s) || s!.dist > d.dist + 3 || d.edge.ride && s!.dist > d.dist)) return G.level(d.edge, d.s) + .3; return W.surface(x, z) === WATER ? 1e3 : land; }
  /** Real time in, whole physics steps out. */
  advance(dt: number, more: (dt: number) => void) {
    const F = this.ctx.foot; if (F?.on) { const n = Math.ceil(dt / STEP - 1e-3); for (let k = 0; k < n; k++) F.step(dt / n); this.left = Math.min(this.left + dt, .1); while (this.left >= STEP) { more(STEP); this.left -= STEP; } return; }      // on foot exactly as far as the clock: a camera this close shows every hundredth of a second
    this.left = Math.min(this.left + dt, .1); while (this.left >= STEP) { this.step(STEP); more(STEP); this.left -= STEP; }
  }
  step(dt: number) {
    if (this.locked || this.ctx.foot?.step(dt)) return; const w = this.ctx.input.want(), W = this.ctx.world; let v = this.speed;
    // how the ground tilts along the way: measured between the wheels
    const f = this.forward, h = LONG / 2, A = W.ground(this.x + f.x * h, this.z + f.z * h, this.y), B = W.ground(this.x - f.x * h, this.z - f.z * h, this.y), g = clamp((A.y - B.y) / LONG, -.6, .6); this.grade += (g - this.grade) * Math.min(1, dt * 9); this.deck = A.deck; this.cls = A.cls;
    const soft = A.cls === SAND ? 3.4 : A.cls === GRASS || A.cls === WOOD ? 1.1 : 0, brake = clamp(w.brake, 0, 1), rolls = this.knock > 0 && !brake, gas = rolls ? 0 : clamp(w.gas, 0, 1), on = w.gas > .3 || w.kick; if (this.knock > 0) this.knock -= dt; this.gas += (gas - this.gas) * Math.min(1, dt * 6); this.brake += ((v > .1 || this.ctx.input.rest ? brake : 0) - this.brake) * Math.min(1, dt * 10);
    // a 1000 W hub motor pushing 95 kg: strong off the line, governed at 18 mph on the flat, out of breath on the steep blocks. A kick helps.
    const top = 18 / MPH, kick = w.kick && !rolls && v < 24 / MPH ? 1 : 0; this.kicking += (kick - this.kicking) * Math.min(1, dt * 5);
    let a = gas * (v < top ? Math.min(2.7, 1250 / (95 * Math.max(v, 1.6))) * clamp((top - v) / .8, 0, 1) : 0) + kick * 1.15; const slope = Math.sin(Math.atan(this.grade)) * 9.81; if (gas > 0 || kick) a += (Math.max(slope, 0) * .97 + soft) * clamp((2.8 - v) / .5, 0, 1);   // whatever the hill or the sand: at a walking pace one always gets on
    a -= slope + (v > 0 ? .1 + v * v * .0036 + soft : 0); if (brake) a -= brake * 5.2;
    // the brake stops it; held on, or pressed while it stands, it takes the scooter back
    const back = brake > 0 && v < .25; if (!brake) this.stood = 9; else if (!back) this.stood = 0; else this.stood += dt;
    if (back) v = v > .02 ? Math.max(0, v - dt * 5.2 * brake) : this.stood < WAIT || this.ctx.input.rest ? Math.min(0, v + dt * 6) : Math.max(v - dt * PULL * brake, -BACK * brake);
    else if (v < 0) v = Math.min(0, v + dt * (gas > 0 || kick ? 7 : rolls ? 1.5 : 4)); else { if (!gas && !kick && v < .25) { v *= .9; a = 0; }        // standing on a hill, a foot goes down
      v = clamp(v + a * dt, 0, 18); }
    // steering: quick at walking speed, small at speed, always through a lean. A thumb on glass has no feel for the middle: at speed it turns the bars less far, but they follow it sooner
    const lim = clamp(.62 / (1 + v * v * (w.thumb ? .075 : .055)), .035, .62), aim = clamp(w.steer, -1, 1) * lim; this.steer += (aim - this.steer) * Math.min(1, dt * (Math.abs(aim) > Math.abs(this.steer) ? w.thumb ? 9 : 5.5 : w.thumb ? 14 : 8)); const turn = v * Math.tan(this.steer) / LONG; this.yaw += turn * dt; if (this.swing) { const q = this.swing * Math.min(1, dt * 7); if (on && !brake) this.yaw += q; this.swing = Math.abs(this.swing) < .02 ? 0 : this.swing - q; } this.lean += (clamp(Math.atan(v * turn / 9.81), -.55, .55) - this.lean) * Math.min(1, dt * 7);
    const px = this.x, pz = this.z; this.bump *= 1 - Math.min(1, dt * 5); if (this.walk && ((this.walk.back ? gas > 0 || kick : brake) || !this.push(dt))) { this.walk = null; this.apart = 0; } const most = Math.abs(v) * dt + .08; v = this.walk ? this.speed : this.move(v, dt, on, clamp(w.steer, -1, 1));
    const hop = Math.hypot(this.x - px, this.z - pz); if (hop > most) { this.x = px + (this.x - px) * most / hop; this.z = pz + (this.z - pz) * most / hop; }      // pushed from two sides at once: never flung,
    if (hop && W.within(this.x, this.z, this.y) && !W.within(px, pz, this.y)) { this.x = px; this.z = pz; v = 0; this.apart = 0; this.blocked ||= 'wall'; }      // and never through a wall
    if (this.off(this.x, this.z) && !this.off(px, pz)) { this.x = px; this.z = pz; v *= .5; this.apart = 0; this.blocked ||= 'water'; } this.speed = v; const m = Math.hypot(this.x - px, this.z - pz); this.odo += Math.min(m, Math.abs(v) * dt + .001);
    // up and down: wheels follow the ground, the body follows on springs, and leaves it over a sharp crest at speed
    const t = (A.y + B.y) / 2; this.vy -= 9.81 * dt; let y = this.y + this.vy * dt; if (y <= t) { const hitv = this.vy; y = this.y + clamp(t - this.y, -1, Math.max(.02, Math.abs(v) * dt * .9 + dt * 1.2)); if (y > t || t - y < .002) y = t; this.vy = clamp((y - this.y) / dt, -4, 4); if (hitv < -2) this.bump = Math.min(1, -hitv / 7); if (Math.abs(this.vy) > .9 * Math.abs(v) + .6) this.vy *= .5; }
    this.y = y; const k = 190, d = 17; this.fy += (k * (this.y - this.by) - d * (this.fy)) * dt; this.by += this.fy * dt; this.bounce = clamp(this.by - this.y, -.09, .09); this.by = this.y + this.bounce; this.pitch += (Math.atan(this.grade) - this.pitch) * Math.min(1, dt * 14);
    // getting nowhere? After a moment the rider puts his feet down and turns the scooter to where there is room; if there is none, he carries it to the street
    if (Math.abs(v) > 1.2 && this.apart > .5 && (A.cls === 0 || A.cls === 4)) { this.safe = { x: this.x, z: this.z, yaw: this.yaw }; } if (this.walks && !this.walk && Math.hypot(this.x - this.wx, this.z - this.wz) > SAME) this.walks = 0; this.calm += dt; const wants = on || back && this.stood > WAIT && !this.ctx.input.rest;
    if (Math.hypot(this.x - this.ax, this.z - this.az) > 1) { this.ax = this.x; this.az = this.z; this.stuck = 0; } else if (!this.walk) this.stuck = wants ? this.stuck + dt : 0;
    // pushing against something: half a second is enough to see that it does not give way
    if (!this.walk) this.press = wants && this.blocked && m < .45 * dt && this.knock <= 0 ? this.press + dt : Math.max(0, this.press - dt * (wants ? 1.5 : 9)); if (!this.walk && (this.press > PUSHES || this.stuck > 1.5)) this.help(back, clamp(w.steer, -1, 1));
  }
  /** One step along the way, stopped, turned or slowed down by what is solid. Returns the speed that is left. */
  private move(v: number, dt: number, go: boolean, steer: number) {
    const W = this.ctx.world, n = this.forward, qx = this.x + n.x * H, qz = this.z + n.z * H, fx = qx + n.x * v * dt, fz = qz + n.z * v * dt; let c = W.collide(fx, fz, R, this.y, true), hit: Solid | null = c.hit, x = c.x, z = c.z, nx = c.nx, nz = c.nz; this.apart += dt; this.blocked = '';
    // the shore and high steps are walls too: one slides along them
    const bad = v < 0 && this.off(qx, qz) ? '' : this.off(x, z); if (bad) { let ox = 0, oz = 0; for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6, s = Math.sin(a), q = Math.cos(a); if (this.off(qx + s * .5, qz + q * .5)) { ox -= s; oz -= q; } } const l = Math.hypot(ox, oz); if (l > .1) { ox /= l; oz /= l; } else { ox = -n.x * Math.sign(v || 1); oz = -n.z * Math.sign(v || 1); } const mx = x - qx, mz = z - qz, into = Math.min(0, mx * ox + mz * oz); x = qx + mx - ox * into + ox * .002; z = qz + mz - oz * into + oz * .002; if (this.off(x, z)) { x = qx; z = qz; } nx = ox; nz = oz; hit = { x: qx - ox * .3, z: qz - oz * .3, r: 0, kind: bad }; }
    if (hit) {
      const s = Math.sign(v || 1), into = -(nx * n.x + nz * n.z) * s, rx = -n.z, rz = n.x, lat = nx * rx + nz * rz, first = this.apart > .15; this.apart = 0; this.blocked = hit.kind; let turn = clamp(((x - fx) * rx + (z - fz) * rz) / (2 * H), -.12, .12);        // the front wheel is pushed aside, the rear one stays: that turns the scooter along the wall
      if (into > 0) {
        if (first) { if (Math.abs(v) > 2.2 && into > .3) { this.hits++; this.bump = Math.min(1, Math.abs(v) * into / 6); this.ctx.emit('hit', { with: hit, speed: Math.abs(v), into }); } this.side = 0;
          if (go && v > 3.5 && into > BLUNT) { this.side = this.open(lat, steer); this.swing = this.side * (.35 + (into - BLUNT) * 2); this.knock = KNOCK; v = -clamp(v * .2, .6, 1.3); } else v *= 1 - into * into * .75; } else v -= v * Math.min(1, into * into * dt * 7);
        // still pushing against it: the bars turn to the side that is open, or where the rider steers
        if (go && into > .2 && Math.abs(v) < 2.4) { this.side ||= this.open(lat, steer); if (Math.abs(steer) > .3 && into > .55) this.side = Math.sign(steer); turn += this.side * dt * 2.8 * Math.min(1, into * 1.4); }
      }
      this.yaw += turn;
    }
    const e = this.forward; let bx = x - e.x * 2 * H, bz = z - e.z * 2 * H; if (this.apart < 1.2 || v < .6) {      // the rear wheel, where it can matter
      if (v < 0) { const edge = this.off(bx, bz); if (edge && !this.off(this.x - n.x * H, this.z - n.z * H)) { this.blocked ||= edge; return 0; } }
      const b = W.collide(bx, bz, R, this.y, true); if (b.hit) { const first = this.apart > .15; this.apart = Math.min(this.apart, .1); if (v < 0) { const into = b.nx * e.x + b.nz * e.z; if (into > 0) { if (first && v < -1.6 && into > .3) { this.hits++; this.bump = Math.min(1, -v * into / 6); this.ctx.emit('hit', { with: b.hit, speed: -v, into }); } v *= into > .6 ? 0 : 1 - into * into * (first ? 1 : dt * 14); } this.blocked ||= b.hit.kind; } bx = b.x; bz = b.z; const dx = x - bx, dz = z - bz, l = Math.hypot(dx, dz); if (l > .2) this.yaw += clamp(wrap(Math.atan2(dx, -dz) - this.yaw), -.12, .12); const m = this.forward; this.x = (x + bx) / 2; this.z = (z + bz) / 2; const o = W.collide(this.x + m.x * H, this.z + m.z * H, R, this.y, true); if (o.hit) { this.x = o.x - m.x * H; this.z = o.z - m.z * H; } return v; }
    }
    this.x = x - e.x * H; this.z = z - e.z * H; return v;
  }
  /** Why one cannot ride onto a spot although nothing stands there. */
  private off(x: number, z: number): '' | 'water' | 'step' { const g = this.ctx.world.ground(x, z, this.y); return g.deck ? '' : g.cls === WATER ? 'water' : g.y - this.y > .75 ? 'step' : ''; }
  /** To which side the nose turns away from what it has met: where the rider steers, else where the thing slopes away, else where there is more room. */
  private open(lat: number, steer: number) { return Math.abs(steer) > .3 ? Math.sign(steer) : Math.abs(lat) > .2 ? Math.sign(lat) : this.reach(this.yaw + .9, 3) >= this.reach(this.yaw - .9, 3) ? 1 : -1; }
  /** Metres of room in a direction. */
  private reach(yaw: number, max: number, x = this.x, z = this.z) { const W = this.ctx.world, s = Math.sin(yaw), c = -Math.cos(yaw); let y = this.y; for (let d = .35; d <= max; d += .35) { const a = x + s * d, b = z + c * d, g = W.ground(a, b, y); if (!g.deck && g.cls === WATER || g.y - y > .7 || W.collide(a, b, R + .03, y, true).hit) return d - .35; y = g.y; } return max; }
  /** Turns the scooter to where there is most room, rather to the side the rider steers to, rather onto the street, and pushes it there; going back: the rear, and pulls it. Again and again in the same place: lifts it over what holds it. Only then: the street. */
  private help(back = false, steer = 0) {
    const W = this.ctx.world; let best = 0, to = 0, far = 0; if (!this.walks || Math.hypot(this.x - this.wx, this.z - this.wz) > SAME) { this.wx = this.x; this.wz = this.z; this.walks = 0; } this.press = 0; if (this.calm > WHILE || Math.hypot(this.x - this.gx, this.z - this.gz) > AREA) { this.again = this.ox = this.oz = 0; this.gx = this.x; this.gz = this.z; } this.calm = 0; const n = this.walks++, go = (yaw: number, far: number, carry = false) => { this.walk = { yaw, t: 0, far, back, carry }; this.speed = this.swing = this.knock = 0; };
    if (!back && this.again++ >= AGAIN) { const p = this.past(); if (p) { this.again = 0; go(Math.atan2(p.x - this.x, this.z - p.z), Math.hypot(p.x - this.x, p.z - this.z), true); return; } }
    if (n < TRIES && !W.within(this.x, this.z, this.y)) for (const least of [1.7, .9]) { for (let k = 0; k < 24; k++) { const d = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI / 12, yaw = this.yaw + (back ? Math.PI : 0) + d, r = this.reach(yaw, 4.2); if (r < least || back && Math.abs(d) < .3) continue; const s = r + 1 - Math.abs(d) * .7 + (Math.abs(steer) > .3 && d * steer * (back ? -1 : 1) > 0 ? .8 : 0) + (r > 2.4 && W.surface(this.x + Math.sin(yaw) * 2.4, this.z - Math.cos(yaw) * 2.4) === 0 ? 1.2 : 0) - n * (Math.abs(d) < .8 ? 1.5 : 0) + (back ? 0 : 1.2 * (Math.sin(yaw) * this.ox - Math.cos(yaw) * this.oz)); if (s > best) { best = s; to = yaw; far = r; } } if (best) { if (!back) { this.ox = Math.sin(to); this.oz = -Math.cos(to); } go(back ? to + Math.PI : to, 1 + Math.max(n * .4, back ? 0 : Math.min(far - 1, (this.again - 1) * .6))); return; } }
    if (n <= TRIES + 1) { const p = this.beside(this.x, this.z, this.yaw, this.y, .8); if (p && this.over(p)) { go(Math.atan2(p.x - this.x, this.z - p.z), Math.hypot(p.x - this.x, p.z - this.z), true); return; } } this.rescue();
  }
  /** A place behind what is in the way, to which one gets with the scooter held close: between two parked cars, past a pole. As straight ahead as possible. */
  private past(): Berth | null {
    const W = this.ctx.world; for (let k = 0; k < 11; k++) { const yaw = this.yaw + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI / 15, sx = Math.sin(yaw), sz = -Math.cos(yaw); for (const r of [2, 2.6, 3.3, 4]) { const x = this.x + sx * r, z = this.z + sz * r; if (!W.free(x, z, this.y, R + .06, true)) continue; const y = W.ground(x, z, this.y).y, p = { x, z, yaw, y }; let ok = this.over(p); for (let d = .3; ok && d < r; d += .15) if (W.collide(this.x + sx * d, this.z + sz * d, .17, this.y).hit) ok = false; if (ok && this.reach(yaw, 2, x, z) >= 1.4) return p; } } return null;
  }
  /** May the scooter be lifted there? Not through a house, up a wall or over water. */
  private over(p: Berth) { const W = this.ctx.world, d = Math.hypot(p.x - this.x, p.z - this.z); if (d > 4.1) return false; let y = this.y; for (let s = .2; s < d; s += .2) { const x = this.x + (p.x - this.x) * s / d, z = this.z + (p.z - this.z) * s / d, g = W.ground(x, z, y); if (Math.abs(g.y - y) > .5 || !g.deck && g.cls === WATER || W.within(x, z, y) || W.collide(x, z, .05, y).hit?.kind === 'wall') return false; y = g.y; } return true; }
  /** On foot: turns the scooter on the spot and pushes it that way, gently, as one narrow thing. False when done. */
  private push(dt: number) {
    const q = this.walk!, W = this.ctx.world, d = wrap(q.yaw - this.yaw); q.t += dt; this.yaw += clamp(d * 6, -3.4, 3.4) * dt; this.steer += (clamp(d, -.5, .5) - this.steer) * Math.min(1, dt * 6); const v = (q.back && !q.carry ? -1.4 : 1.4) * clamp(q.t * 4, 0, 1) * clamp(1.7 - Math.abs(d), .35, 1), x = this.x + Math.sin(q.yaw) * v * dt, z = this.z - Math.cos(q.yaw) * v * dt; this.speed = v * Math.max(0, Math.cos(d));
    if (q.carry) { this.x = x; this.z = z; q.far -= v * dt; return q.far > 0 && q.t < 4; }
    if (!this.off(x, z)) { const c = W.collide(x, z, R, this.y, true); q.far -= Math.hypot(c.x - this.x, c.z - this.z); this.x = c.x; this.z = c.z; } const f = this.forward, ok = !W.collide(this.x + f.x * H, this.z + f.z * H, R, this.y, true).hit && !W.collide(this.x - f.x * H, this.z - f.z * H, R, this.y, true).hit; return !(q.t > 3 || ok && q.far < 0 && Math.abs(d) < .25);
  }
  /** The nearest spot within a few metres where one can stand and get away. */
  private beside(x: number, z: number, yaw: number, y: number, from = 0): Berth | null { const W = this.ctx.world; if (W.within(x, z, y)) return null; for (const r of [.4, .8, 1.2, 1.7, 2.3, 3, 4, 5.5]) if (r >= from) for (let k = 0; k < 12; k++) { const a = x + Math.sin(yaw + k * 2.618) * r, b = z - Math.cos(yaw + k * 2.618) * r; if (!W.free(a, b, y, R + .04, true)) continue; const h = W.ground(a, b, y).y, keep = this.y; this.y = h; let open = 0, to = yaw; for (let q = 0; q < 12; q++) { const u = yaw + (q % 2 ? 1 : -1) * Math.ceil(q / 2) * Math.PI / 6, m = this.reach(u, 4, a, b) - q * .1; if (m > open) { open = m; to = u; } } this.y = keep; if (open > 2.5) return { x: a, z: b, yaw: to, y: h + .3 }; } return null; }
  /** The nearest place in the lane of a street with room to stand and to ride off. */
  private berth(x: number, z: number, yaw: number): Berth | null {
    const G = this.ctx.graph, W = this.ctx.world, seen = new Set<number>(), list: { d: number; s: number; e: (typeof G.edges)[0] }[] = []; for (let r = 0; r < 5 && list.length < 6; r++) for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue; for (const k of G.around(x + i * 64, z + j * 64)) { const e = G.edges[k]; if (seen.has(k) || !e.ride || e.tunnel) continue; seen.add(k); const s = G.on(e, x, z); if (s.dist < 330) list.push({ d: s.dist, s: s.s, e }); } } list.sort((a, b) => a.d - b.d);
    for (const q of list.slice(0, 14)) for (const o of [0, 4, -4, 9, -9, 15, -15, 24, -24, 36, -36, 50, -50]) { const s = q.s + o; if (s < Math.min(q.e.sa, q.e.len / 2) || s > Math.max(q.e.len - q.e.sb, q.e.len / 2)) continue; const p = G.along(q.e, s), a = Math.cos(Math.atan2(p.dx, -p.dz) - yaw) >= 0 || q.e.oneway ? 1 : -1; for (const way of q.e.oneway ? [a] : [a, -a]) for (const l of [1, .6, .2, -.2]) { const b = G.lane(q.e, s, way as 1 | -1, l), y = (q.e.bridge ? G.level(q.e, s) : W.height(b.x, b.z)) + .3; if (!W.slot(b.x, b.z)?.data) return { ...b, y }; let ok = true; for (const m of [0, -.8, .8, 1.8, 3, 4.4]) { const u = b.x + Math.sin(b.yaw) * m, v = b.z - Math.cos(b.yaw) * m; if (!W.free(u, v, y + .2, R + .1, true)) { ok = false; break; } } if (ok) return { ...b, y }; } }
    return null;
  }
  /** Back onto the nearest street, in the lane, with room ahead. */
  rescue() { if (this.ctx.foot?.on) { this.ctx.foot.rescue(); return; } const p = this.berth(this.x, this.z, this.yaw); if (!p) return; this.put(p.x, p.z, p.yaw, p.y); this.ctx.emit('rescue', { x: p.x, z: p.z }); }
}
