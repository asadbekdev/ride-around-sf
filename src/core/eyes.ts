/** Where the picture is taken from. On the scooter: a head that looks about and keeps itself level, or a camera behind. On foot: behind the right shoulder, or the walker's own eyes. No cut between them. See docs/walk.md, "How it moves". */
import { Matrix4, Quaternion, Vector3 } from 'three'; import type { Ctx } from './types'; import type { Foot } from './foot'; import { settings } from './settings';
const { abs, cos, exp, hypot, max, min, sin, sqrt, PI } = Math, clamp = (v: number, a: number, b: number) => min(max(v, a), b), wrap = (a: number) => Math.atan2(sin(a), cos(a)), smooth = (k: number) => { k = clamp(k, 0, 1); return k * k * k * (k * (k * 6 - 15) + 10); };
/** Up and down as far as 80 degrees; radians for each point the mouse moves. */ const HIGH = 80 * PI / 180, TURN = .0034, TILT = .0028; /** Straight ahead on the scooter. */ const REST = -.19;
/** The camera behind: how far, how far to the right, height of the neck it turns about. On foot, on the scooter. */ const FOOT = { far: 3.1, side: .42, neck: 1.52, rise: .1 }, RIDE = { far: 4.2, side: 0, neck: 1.35, rise: .07 }; type Rig = typeof FOOT;
/** Behind a car one rides in. */ const TAIL = { far: 7.4, side: 0, neck: 1.75, rise: .16 };
/** A seat in a car (features/cab): the car, where the eyes are, how it lies, whether one looks at it from outside. `at` brings it up to date. */
export interface Seat { car: object; x: number; y: number; z: number; /** The ground under the car. */ gx: number; gy: number; gz: number; yaw: number; q: Quaternion; out: boolean; /** He is getting in or out: his head turns by itself, that way (against the car, clockwise; up). */ moves: boolean; hy: number; hp: number; at(): void }
/** Half the thickness of the camera: more than the corner of its near plane. */ const LENS = .17;
/** Seconds. */ const AHEAD = [.1, .22];
export class Eyes {
  /** Set while one sits in a car; which way one looks there, against the car (clockwise), and up. */ seat: Seat | null = null; sy = 0; sp = -.04; private ease = 1; private sy0 = 0; private sp0 = 0; private moved = false; private gx = 0; private gy = 0; private gz = 0;
  yaw = 0; tilt = REST; private idle = 9; height = 1.68; back = -.16; third = false; private lx = 0; private q = new Quaternion(); private e = new Vector3(); private up = new Vector3(0, 1, 0);
  /** The view of this moment and the one it comes from. */ private p = new Vector3(); private o = new Quaternion(); private p0 = new Vector3(); private o0 = new Quaternion(); private k = 1; private span = .7; private view = ''; /** Turning straight ahead while stepping on, 0 .. 1, and from where. */ private turn = 1; private yaw0 = 0; private tilt0 = 0;
  private d = 3; private s = 0; private fy = 0; private fl = 0; private fx = 1e9; private fz = 0; private over = 0; private next = 0; private lastx = 0; private lastz = 0; private dip = 0; private bob = 0; private drift = 0;
  frame(dt: number, ctx: Ctx) {
    const F = ctx.foot!, l = ctx.input.look, r = ctx.ride, c = ctx.camera, S = ctx.cameraman ? null : this.seat, walks = F.on && F.act !== 'up', view = S ? S.out ? S.moves ? 'door' : 'tail' : 'seat' : walks ? F.third ? 'behind' : 'eyes' : this.third ? 'chase' : 'ride';
    if (S) { this.car(dt, ctx, S, view, l); return; } if (this.view === 'seat' || this.view === 'tail' || this.view === 'door') this.view = walks ? 'left' : '';
    if (view !== this.view) {
      const was = this.view, foot = was === 'behind' || was === 'eyes' || was === 'left'; this.view = view; this.turn = 1; if (was) { this.p0.copy(c.position); this.o0.copy(c.quaternion); this.k = 0; this.span = this.out ? F.third ? .9 : .5 : walks === foot ? .3 : .75; this.out = false; }
      if (walks && !foot) { F.look.yaw = wrap(r.yaw + this.yaw + this.lx); F.look.pitch = clamp(this.tilt + r.pitch * .72, -HIGH, HIGH); this.yaw = this.lx = 0; this.tilt = REST; }
      // onto the scooter: from where he looked straight ahead, the short way round. Put down by somebody else (a trip by map): that one says where to look, and there is nothing to blend with
      else if (!walks && foot) { if (F.act === 'up') { this.yaw0 = wrap(F.look.yaw - r.yaw); this.tilt0 = F.look.pitch - r.pitch * .72; this.turn = 0; this.lx = 0; } else this.k = 1; }
    }
    if (F.cut && this.turn < 1 && this.yaw === this.yaw0 * (1 - smooth(this.turn))) { this.yaw = 0; this.tilt = REST; }
    if (ctx.cameraman || F.cut) this.k = this.turn = 1; F.cut = false;
    if (this.turn < 1) { this.turn = min(1, this.turn + dt / (.8 + .5 * abs(this.yaw0) / PI)); this.yaw0 += l.x * TURN; this.tilt0 -= l.y * TILT; l.x = l.y = 0; const w = 1 - smooth(this.turn); this.yaw = this.yaw0 * w; this.tilt = REST + (this.tilt0 - REST) * w; this.idle = 9; }
    if (l.x || l.y) { if (walks) { F.look.yaw = wrap(F.look.yaw + l.x * TURN); F.look.pitch = clamp(F.look.pitch - l.y * TILT, -HIGH, HIGH); } else { this.yaw += l.x * TURN; this.tilt = clamp(this.tilt - l.y * TILT, -HIGH, HIGH); } l.x = l.y = 0; this.idle = 0; } else this.idle += dt;
    // who walks by keys alone, without the mouse: the camera slowly comes round behind him
    const own = walks && F.third && !F.act && !ctx.input.free && !ctx.input.legs && this.idle > 1.2 && F.speed > .4, off = own ? wrap(F.yaw - F.look.yaw) : 0; this.drift += ((abs(off) < 2 ? .55 * sin(off) : 0) - this.drift) * min(1, dt * 2.5); if (own) F.look.yaw = wrap(F.look.yaw + this.drift * dt);
    // the knees give when he lands
    this.dip += ((walks && settings.sway && F.gait === 'land' ? (.04 + .3 * (F.late - .13)) * max(0, 1 - F.t / F.late) : 0) - this.dip) * (1 - exp(-dt * 16));
    if (walks) { if (F.third) this.behind(dt, ctx, F.x, F.y, F.z, F.look.yaw, F.look.pitch, FOOT); else this.walker(dt, F); } else this.rider(dt, ctx);
    if (this.k < 1) { this.k = min(1, this.k + dt / this.span); if (hypot(this.p0.x - this.p.x, this.p0.z - this.p.z) > 6) this.k = 1; const w = smooth(this.k); this.p.lerpVectors(this.p0, this.p, w); if (this.turn >= 1 || this.k <= 0) this.o.copy(this.q.copy(this.o0).slerp(this.o, w));
      if (view === 'behind') { const x = this.p.x - F.x, y = this.p.y - F.y - 1.5, z = this.p.z - F.z, l = hypot(x, y, z); if (l > .05) { const q = sweep(F.x, F.y + 1.5, F.z, x / l, y / l, z / l, l, LENS); if (q < l) this.p.set(F.x + x * q / l, F.y + 1.5 + y * q / l, F.z + z * q / l); } } } c.position.copy(this.p); c.quaternion.copy(this.o);
  }
  /** Got out just now: a longer way for the camera. */ private out = false;
  /** In a car: through the passenger's eyes, bound to his head, or from behind it. The mouse turns the head. */
  private car(dt: number, ctx: Ctx, S: Seat, view: string, l: { x: number; y: number }) {
    const F = ctx.foot!, c = ctx.camera; S.at(); if (view !== this.view) { const was = this.view, inside = was === 'seat' || was === 'tail' || was === 'door'; this.view = view; this.k = 0; this.p0.copy(c.position); this.o0.copy(c.quaternion); this.span = !inside ? .45 : was === 'door' ? 1.4 : .55; if (!inside) { this.sy = wrap(F.look.yaw - S.yaw); this.sp = F.look.pitch; this.moved = false; this.ease = 1; } if (view === 'seat') this.moved = false; this.d = view === 'door' && was === 'behind' ? this.d : -1; } else { this.p0.x += S.gx - this.gx; this.p0.y += S.gy - this.gy; this.p0.z += S.gz - this.gz; } this.gx = S.gx; this.gy = S.gy; this.gz = S.gz;
    if (l.x || l.y) this.idle = 0; else this.idle += dt; const x = l.x * TURN, y = l.y * TILT; l.x = l.y = 0;
    if (S.moves && !S.out) {      // the head goes with the body; how far he looks away from that is up to the player, and dies away when left alone
      if (!this.moved) { this.moved = true; this.sy0 = wrap(this.sy - S.hy); this.sp0 = this.sp - S.hp; } this.sy0 += x; this.sp0 -= y; const w = this.idle > .5 ? exp(-dt * 2.6) : 1; this.sy0 = clamp(this.sy0, -2.2, 2.2) * w; this.sp0 *= w; this.sy = wrap(S.hy + this.sy0); this.sp = clamp(S.hp + this.sp0, -1.2, 1.2); this.ease = 1;
    } else { if (this.moved || S.moves) { this.moved = S.moves; if (S.out && !S.moves) { this.sy0 = this.sy; this.sp0 = this.sp; this.ease = 0; } }
      if (S.moves) { const w = this.idle > .4 ? 1 - exp(-dt * 2.4) : 0; this.sy = wrap(this.sy + x + wrap(S.hy - this.sy) * w); this.sp = clamp(this.sp - y + (S.hp - this.sp) * w, -1.2, 1.2); this.ease = 1; }      // seen from where the open door does not hide him
      else if (this.ease < 1) { this.ease = min(1, this.ease + dt / 1.7); this.sy0 += x; this.sp0 -= y; const w = 1 - smooth(this.ease); this.sy = this.sy0 * w; this.sp = -.04 + (this.sp0 + .04) * w; } else if (x || y) { this.sy = wrap(this.sy + x); this.sp = clamp(this.sp - y, -1.2, 1.2); } }
    F.look.yaw = wrap(S.yaw + this.sy); F.look.pitch = this.sp; this.out = true;
    if (view === 'door') this.behind(dt, ctx, F.x, F.y, F.z, F.look.yaw, F.look.pitch, FOOT, S.car); else if (S.out) this.behind(dt, ctx, S.gx, S.gy, S.gz, F.look.yaw, clamp(this.sp - .1, -1.2, .5), TAIL, S.car); else { this.p.set(S.x, S.y, S.z); this.o.copy(S.q).multiply(this.q.setFromAxisAngle(this.up, PI - this.sy)).multiply(this.q.setFromAxisAngle(this.e.set(1, 0, 0), this.sp)); }
    if (this.k < 1) { this.k = min(1, this.k + dt / this.span); if (hypot(this.p0.x - this.p.x, this.p0.z - this.p.z) > 14) this.k = 1; const w = smooth(this.k); this.p.lerpVectors(this.p0, this.p, w); this.o.copy(this.q.copy(this.o0).slerp(this.o, w)); } c.position.copy(this.p); c.quaternion.copy(this.o);
  }
  private aim(yaw: number, pitch: number) { this.e.set(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch)); this.o.setFromRotationMatrix(M.lookAt(O, this.e, this.up)); }
  private rider(dt: number, ctx: Ctx) {
    const r = ctx.ride; if (this.turn >= 1) this.yaw = clamp(this.yaw, -2.7, 2.7); if (this.idle > 1.6 && abs(r.speed) > 1) { const k = min(1, dt * 1.8); this.yaw *= 1 - k; this.tilt += (REST - this.tilt) * k; }
    const f = r.forward, into = r.steer * .55 * min(1, abs(r.speed) / 3); this.lx += (into - this.lx) * min(1, dt * 3); const y = r.yaw + this.yaw + this.lx, t = clamp(this.tilt + r.pitch * .72, -1.5, 1.5);
    if (this.third) { this.behind(dt, ctx, r.x, r.y, r.z, y, clamp(this.tilt - .05, -HIGH, HIGH), RIDE); return; }
    const sway = settings.sway ? 1 : 0, lean = sin(r.lean) * this.height * .8; this.p.set(r.x + f.x * this.back - f.z * lean, r.y + r.bounce * sway + this.height * cos(r.lean) - (r.kicking * .06 + r.bump * .07) * sway, r.z + f.z * this.back + f.x * lean);
    this.aim(y, t); this.q.setFromAxisAngle(this.e, r.lean * .45 * sway); this.o.premultiply(this.q);
  }
  /** Through the walker's own eyes. */
  private walker(dt: number, F: Foot) {
    this.ground(dt, F.x, F.y, F.z); const v = min(F.speed / 5, 1), a = !settings.sway ? 0 : min(F.speed / 1.2, 1) * (.011 + .02 * v) * (F.gait === 'jump' || F.gait === 'fall' ? 0 : 1); this.bob += (a - this.bob) * min(1, dt * 8); const w = F.phase * PI * 2, s = sin(F.look.yaw), c = -cos(F.look.yaw), side = sin(w) * this.bob * .7;
    this.p.set(F.x + s * .09 - c * side, this.fy + 1.62 - cos(w * 2) * this.bob - this.dip, F.z + c * .09 + s * side); this.aim(F.look.yaw, F.look.pitch);
  }
  /** Height of the soles without the jolts: kerbs and steps are climbed softly. */
  private ground(dt: number, x: number, y: number, z: number) { if (hypot(x - this.fx, z - this.fz) > 2 || abs(y - this.fy) > 2.5) { this.fy = y; this.d = -1; } this.fx = x; this.fz = z; this.fy += (y - this.fy) * (1 - exp(-dt * 13)); }
  private behind(dt: number, ctx: Ctx, x: number, y: number, z: number, yaw: number, pitch: number, R: Rig, own: object | null = null) {
    this.ground(dt, x, y, z); const s = sin(yaw), c = -cos(yaw), fresh = this.d < 0; look(ctx, x, z, this.fy, R.far + 1, own);
    // how high it swings: above the shoulder looking ahead, over the head looking down, near the ground looking up
    const e = pitch < 0 ? min(R.rise - pitch, R.rise - pitch * .25 + .5) : R.rise - .54 * (1 - exp(-pitch * 1.5)), long = R.far * (1 - .3 * clamp((e - .35) / .8, 0, 1)), ce = cos(e), se = sin(e), Y = this.fy + R.neck;
    const vx = (x - this.lastx) / max(dt, 1e-3), vz = (z - this.lastz) / max(dt, 1e-3), v = hypot(vx, vz), goes = !fresh && v > .3 && v < 20; if (dt) { this.lastx = x; this.lastz = z; }
    let room = 0; if (R.side) { room = sweep(x, Y, z, -c, 0, s, R.side + .45, LENS); if (goes) { const w = min(v * .2, sweep(x, Y, z, vx / v, 0, vz / v, v * .2, LENS)); this.next = sweep(x + vx / v * w, Y, z + vz / v * w, -c, 0, s, R.side + .45, LENS); } else this.next = room; }
    const side = R.side * min(room, this.next) / (R.side + .45) * clamp(1.15 - abs(pitch) * .25, 0, 1); this.s = fresh ? side : min(this.s + (side - this.s) * (1 - exp(-dt * (side < this.s ? 9 : 4))), max(0, room - .02));
    const X = x - c * this.s, Z = z + s * this.s, bx = -s * ce, bz = -c * ce, hard = sweep(X, Y, Z, bx, se, bz, long, LENS); let want = min(hard, people(X, Z, bx, bz, long));
    // where he will be in a moment: round a corner it begins to come closer before it has to
    if (goes) for (const t of AHEAD) { const w = min(v * t, sweep(X, Y, Z, vx / v, 0, vz / v, v * t, LENS)); want = min(want, sweep(X + vx / v * w, Y, Z + vz / v * w, bx, se, bz, long, LENS)); }
    // feelers to both sides, for when the view turns
    for (let k = -2; k <= 2; k++) if (k) { const a = k * .24, u = sin(yaw + a), v = -cos(yaw + a), q = sweep(X, Y, Z, -u * ce, se, -v * ce, long, LENS); want = min(want, long - (long - q) * (abs(k) === 1 ? .6 : .3)); } want = max(want, .3);
    if (fresh) this.d = want; else this.d += (want - this.d) * (1 - exp(-dt * (want < this.d ? 11 : 2.6))); this.d = max(.02, min(this.d, hard));
    // no room behind him: up, over the head
    const px = X + bx * this.d, pz = Z + bz * this.d; let py = Y + se * this.d + max(0, 1.2 - this.d) * .5 - this.dip;   const g = ctx.world.ground(px, pz, this.fy + .3).y, low = max(0, g + .3 - py); this.fl = fresh || low > this.fl + .15 ? low : this.fl + (low - this.fl) * (1 - exp(-dt * 12)); py = max(py + this.fl, g + .16);
    this.over += (roof(px, py, pz) - this.over) * (fresh ? 1 : 1 - exp(-dt * 9)); this.p.set(px, py + this.over, pz); this.aim(yaw, pitch);
  }
}
const M = new Matrix4(), O = new Vector3();
/** A car stops the camera up to here; over its roof the camera is lifted to OVER (the tallest at the kerb are 1.94 m). */ const ROOF = 1.33, OVER = 2.15;
/** What stands around the walker, looked up once a picture: lines with a thickness and round things. ax az bx bz thickness top; x z radius top. */
const L = new Float64Array(6 * 512), C = new Float64Array(4 * 256), P = new Float64Array(4 * 64); let nl = 0, nc = 0, np = 0;
const TALL: Record<string, number> = { car: ROOF, streetcar: 3.4, cablecar: 3.3, tent: 1.5, cart: 1.2, cafe: 1.2 };
function look(ctx: Ctx, x: number, z: number, y: number, far: number, own: object | null = null) {
  const W = ctx.world, B = 8; nl = nc = np = 0; if (y > W.height(x, z) + 2.2 && W.ground(x, z, y + .3).deck) { /* up on a bridge: what stands below is not in the way */ } else for (let i = Math.floor((x - far - 1) / B); i <= Math.floor((x + far + 1) / B); i++) for (let j = Math.floor((z - far - 1) / B); j <= Math.floor((z + far + 1) / B); j++) {
    const key = (i + 4096) * 8192 + j + 4096; for (const s of W['nearSlots'](i, j)) {
      const l = s.cells.get(key), g = s.seg; if (l) for (const k of l) { if (nl >= 512) break; const f = s.fat[k]; if (f < 0) continue; const o = nl * 6, ax = L[o] = g[k * 4], az = L[o + 1] = g[k * 4 + 1], bx = L[o + 2] = g[k * 4 + 2], bz = L[o + 3] = g[k * 4 + 3]; if (min(ax, bx) > x + far + f || max(ax, bx) < x - far - f || min(az, bz) > z + far + f || max(az, bz) < z - far - f) continue; L[o + 4] = f; L[o + 5] = s.who[k] < 0 ? 1e9 : W.height((ax + bx) / 2, (az + bz) / 2) + ROOF; nl++; }
      const c = s.rcell.get(key); if (c) for (const k of c) { const q = s.round[k]; if (q.kind !== 'tree' || q.r < .2 || np >= 64 || abs(q.x - x) > far + 1 || abs(q.z - z) > far + 1) continue; const o = np++ * 4; P[o] = q.x; P[o + 1] = q.z; P[o + 2] = q.r; P[o + 3] = 1; }
    }
  }
  for (const q of W.moving) { if (abs(q.x - x) > far + 2 || abs(q.z - z) > far + 2 || q.r < .2 || own && q.ref === own) continue; if (q.y !== undefined && abs(q.y - y) > 3.5) continue; if (q.kind === 'person' || q.kind === 'bicycle' || q.kind === 'scooter') { if (np < 64) { const o = np++ * 4; P[o] = q.x; P[o + 1] = q.z; P[o + 2] = q.r; P[o + 3] = 0; } continue; } const t = TALL[q.kind]; if (!t || nc >= 256) continue; const o = nc++ * 4; C[o] = q.x; C[o + 1] = q.z; C[o + 2] = q.r; C[o + 3] = W.height(q.x, q.z) + (q.kind === 'car' && ((q.ref as any)?.len ?? 0) > 6 ? 3.1 : t); }
}
/** Way into and out of a circle, measured along the ray: IN and OUT. */ let IN = 0, OUT = 0;
function round(px: number, pz: number, ux: number, uz: number, R: number) { const a = ux * ux + uz * uz, b = px * ux + pz * uz, c = px * px + pz * pz - R * R; IN = OUT = 1e9; if (a < 1e-9) return false; const q = b * b - a * c; if (q <= 0) return false; const w = sqrt(q); IN = (-b - w) / a; OUT = (-b + w) / a; return OUT > 0; }
/** How far a ball of radius r gets from (x, y, z) along (ux, uy, uz), at most `far`, before it meets a wall, a car, a tent. */
function sweep(x: number, y: number, z: number, ux: number, uy: number, uz: number, far: number, r: number) {
  let best = far; const hit = (t: number, out: number, top: number) => { if (t < 0) t = 0; if (t >= best) return; if (y + uy * t < top + r) best = t; else if (uy < 0) { const q = (top + r - y) / uy; if (q < out && q < best) best = q; } };
  for (let k = 0; k < nl; k++) {
    const o = k * 6, ax = L[o], az = L[o + 1], ex = L[o + 2] - ax, ez = L[o + 3] - az, len = hypot(ex, ez) || 1e-6, R = L[o + 4] + r, qx = x - ax, qz = z - az, nx = -ez / len, nz = ex / len, d = qx * nx + qz * nz, v = ux * nx + uz * nz, w = (qx * ex + qz * ez) / len, h = (ux * ex + uz * ez) / len;
    if (d > R && v >= 0 || d < -R && v <= 0) continue; if (abs(d) <= R && d * v >= 0 && w > -R && w < len + R) { if (w >= 0 && w <= len || abs(d) > 1e-6 && w * h >= 0 === w > len) continue; }      // already beside it and going away
    const t0 = abs(d) <= R ? 0 : (R * (d > 0 ? 1 : -1) - d) / v; if (t0 >= best) continue; const w0 = w + h * t0, t1 = abs(v) < 1e-9 ? 1e9 : (-R * (v < 0 ? 1 : -1) - d) / v; if (w0 >= 0 && w0 <= len) { hit(t0, t1, L[o + 5]); continue; }
    if (round(qx, qz, ux, uz, R) && IN > 0) hit(IN, OUT, L[o + 5]); if (round(qx - ex, qz - ez, ux, uz, R) && IN > 0) hit(IN, OUT, L[o + 5]);
  }
  for (let k = 0; k < nc; k++) { const o = k * 4, qx = x - C[o], qz = z - C[o + 1], R = C[o + 2] + r; if (!round(qx, qz, ux, uz, R)) continue; if (IN < 0 && qx * ux + qz * uz > 0) continue; hit(IN, OUT, C[o + 3]); }
  return best;
}
/** How much higher the camera has to be not to sit in the roof of a car. */
function roof(x: number, y: number, z: number) {
  let up = 0; const add = (d: number, top: number) => { if (d <= 0) return; const need = top - ROOF + OVER - y; if (need > 0) up = max(up, need * min(1, d / .4)); };
  for (let k = 0; k < nl; k++) { const o = k * 6; if (L[o + 5] > 1e8) continue; const ex = L[o + 2] - L[o], ez = L[o + 3] - L[o + 1], t = clamp(((x - L[o]) * ex + (z - L[o + 1]) * ez) / (ex * ex + ez * ez || 1), 0, 1); add(L[o + 4] + LENS - hypot(x - L[o] - ex * t, z - L[o + 1] - ez * t), L[o + 5]); }
  for (let k = 0; k < nc; k++) { const o = k * 4; if (C[o + 2] > .8 && C[o + 2] < 1.1 && y > C[o + 3]) add(C[o + 2] + LENS - hypot(x - C[o], z - C[o + 1]), C[o + 3]); } return up;
}
/** People and tree trunks may come between the camera and the walker, but the camera does not end up in one: it stays in front of them, and makes room a little early. */
function people(x: number, z: number, ux: number, uz: number, far: number) { let best = far; for (let k = 0; k < np; k++) { const o = k * 4; if (!round(x - P[o], z - P[o + 1], ux, uz, P[o + 2] + .24) || IN < .35 || IN > best || OUT < far - .5) continue; best = IN; } return best; }
