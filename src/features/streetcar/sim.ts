/** Drives the streetcars. No drawing in here: tools/streetcar/drive.mjs runs hours of it without a browser.
 *  Far from the rider a car simply stands where the timetable has it (minus what it is late), so all of them exist everywhere at once. Near the rider ("live") somebody drives: stops, doors, signals, corners, whatever is on the track. */
import { HALF, P, SLOW, START, type Track } from './line';
const { abs, atan2, ceil, cos, floor, hypot, max, min, PI, round, sin, sqrt } = Math, HOUSE = 8, wrap = (a: number) => { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; };
export const RUN = 0, STAND = 1; export const NOTHING = 0, STOP = 1, LIGHT = 2, ZONE = 3, CAR = 4, RIDER = 5, TRAM = 6, WALKER = 7;
/** Bodies as in public/streetcar/cars.bin: half length, width, half the way between the trucks, radius of a wheel, pivot of the trolley pole (y, z) and its tip (z). */
export const TYPES = [{ half: 7.12, wide: 2.54, truck: 3.47, r: .33, pole: [3.42, -.9, -6.35] }, { half: 6.98, wide: 2.36, truck: 3.35, r: .34, pole: [3.62, -.7, -6.3] }], DOOR = 4.7, WIRE = 5.5;
export interface Box { x: number; z: number; sy: number; cy: number; len: number; wide: number; speed: number }
export interface Around {
  light(node: number, edge: number, time: number): number; rider: { x: number; z: number; yaw: number; speed: number; on: boolean }; /** Where detail is wanted. */ at: { x: number; z: number }; /** Whatever moves on the road, streetcars among it or not. who === 3: waits for a tram. */ readonly cars: ArrayLike<any>;
  solids: Iterable<{ x: number; z: number; r: number; kind: string }>; bell(c: Streetcar, times: number): void; /** Takes a motor car away that will never get out of the way. */ remove(car: any): void; live(c: Streetcar, on: boolean): void; doors(c: Streetcar, open: boolean): void;
}
/** Which bodies and coats run: two streamlined ones to each with the arched roof. */
const FLEET = [[0, 0], [0, 1], [1, 8], [0, 2], [0, 4], [1, 10], [0, 3], [0, 6], [1, 9], [0, 7], [0, 5], [1, 11]];
export class Streetcar implements Box {
  kind = 'streetcar'; type: number; coat: number; len: number; wide: number; half: number; s = 0; speed = 0; acc = 0; state = RUN; t = 0; si = 0; trip = 0; late = 0; live = false; x = 0; y = 0; z = 0; yaw = 0; sy = 0; cy = 1; pitch = 0; roll = 0; lamps = 0; rolled = 0;
  /** 0 shut .. 1 open, and what they are told to be. */ doors = 0; open = 0; dwell = 14; island = true; /** Turn of the trucks and of the pole. */ front = 0; rear = 0; turn = 0; tip = 0; brake = false; /** What it waits for, how long already. */ why = NOTHING; stuck = 0; other: any = null; /** The light it has decided to stop for. */ held = -1; /** Until when it creeps past somebody who will not leave the track. */ bold = 0; /** Whoever touches its side just now, and the one it may graze after a while. */ pin: any = null; brush: any = null; private rung = -9; private greeted = -1; private begun = false; /** 0..1 how full it is. */ load = .5;
  /** The way it will take in the next seconds, for the cars that want to cross it. */ px = new Float32Array(24); pz = new Float32Array(24); n = 0; circles: { x: number; z: number; r: number; kind: string; ref: any; o: number }[] = []; solid = false;
  constructor(public id: number, public k: number) { [this.type, this.coat] = FLEET[k % 12]; const t = TYPES[this.type], r = t.wide / 2, m = 8; this.half = t.half; this.len = t.half * 2; this.wide = t.wide; for (let i = 0; i < m; i++) this.circles.push({ x: 0, z: 0, r, kind: 'streetcar', ref: this, o: (t.half - r) * (i / (m - 1) * 2 - 1) }); }
  ring(w: Around, clock: number, times: number, every = 2.5) { if (clock - this.rung < every) return; this.rung = clock; w.bell(this, times); }
  /** Before a crossing with stop signs, or one where somebody might not have looked: once. */ greet(w: Around, clock: number, gate: number) { if (this.greeted === gate) return; this.greeted = gate; this.ring(w, clock, 2, 1); }
  /** Puts it on its rails. */
  pose(l: Track) {
    const b = TYPES[this.type], f = l.at(this.s + b.truck), fx = f.x, fy = f.y, fz = f.z, t0 = f.tilt, a0 = atan2(f.dx, f.dz), r = l.at(this.s - b.truck), a1 = atan2(r.dx, r.dz), dx = fx - r.x, dz = fz - r.z, d = hypot(dx, dz) || 1; this.x = (fx + r.x) / 2; this.y = (fy + r.y) / 2; this.z = (fz + r.z) / 2; this.yaw = atan2(dx, dz); this.pitch = atan2(fy - r.y, d); this.roll = (t0 + r.tilt) / 2; const sy = this.sy = sin(this.yaw), cy = this.cy = cos(this.yaw); this.front = wrap(a0 - this.yaw); this.rear = wrap(a1 - this.yaw);
    for (const o of this.circles) { o.x = this.x + sy * o.o; o.z = this.z + cy * o.o; }
    // the pole: its shoe stays on the wire, which hangs over the middle of the track
    const p = b.pole, w = l.at(this.s + p[2]), X = w.x - this.x, Z = w.z - this.z, u = w.y + WIRE - .07 - this.y, along = X * sy + Z * cy, cp = cos(this.pitch), sp = sin(this.pitch), lx = X * cy - Z * sy, ly = u * cp - along * sp - p[0], lz = along * cp + u * sp - p[1]; this.turn = atan2(-lx, -lz); this.tip = atan2(ly, hypot(lx, lz)) - atan2(WIRE - .07 - p[0], p[1] - p[2]);
  }
  touches(o: Box, grow = 0) { const dx = o.x - this.x, dz = o.z - this.z, al = this.half + grow, aw = this.wide / 2 + grow, bl = o.len / 2, bw = o.wide / 2; if (dx * dx + dz * dz > (al + bl + 2) ** 2) return false; const c = abs(this.sy * o.sy + this.cy * o.cy), s = abs(this.sy * o.cy - this.cy * o.sy); return abs(dx * this.sy + dz * this.cy) < al + bl * c + bw * s && abs(dx * this.cy - dz * this.sy) < aw + bl * s + bw * c && abs(dx * o.sy + dz * o.cy) < bl + al * c + aw * s && abs(dx * o.cy - dz * o.sy) < bw + al * s + aw * c; }
  /** For the first ring after a stop. */ get fresh() { return this.begun; } set fresh(v: boolean) { this.begun = v; }
}
export class Sim {
  cars: Streetcar[] = []; clock = 0; private n = 0; reach = 345; /** Before each step: brings `Around` up to date. */ before: (() => void) | null = null; stats = { zone: 0, removed: 0, served: 0 };
  constructor(public line: Track, private w: Around) { for (let k = 0; k < line.cars; k++) this.cars.push(new Streetcar(9201 + k, k)); }
  /** The one in front on the ring: they never overtake. */ private next(c: Streetcar) { return this.cars[(c.k + 1) % this.cars.length]; }
  /** Second of the loop at which the timetable wants a car now. */ private due(c: Streetcar) { return this.clock + c.k * this.line.loop / this.cars.length; }
  /** Everybody to where the timetable has him: at the start, after a jump in time. */
  reset(clock = this.clock) { this.clock = clock; for (const c of this.cars) { this.quit(c); c.late = 0; this.place(c); c.speed = 0; c.pose(this.line); } }
  private place(c: Streetcar) { const L = this.line.loop, u = (((this.due(c) - c.late) % L) + L) % L; c.s = this.line.when(u); }
  private join(c: Streetcar) { // the driver takes over from the timetable
    const l = this.line; c.live = true; c.si = l.stopAt(c.s + c.half - 1); const g = l.off(c.s + c.half, l.stops[c.si].s); c.stuck = c.bold = 0; c.pin = c.brush = null; c.why = NOTHING; c.acc = 0; c.fresh = false; if (abs(g) < 1.2 && c.speed < .1) { c.state = STAND; c.t = 3; c.dwell = 12; c.s = l.on(l.stops[c.si].s - c.half); c.island = l.stops[c.si].island; } else { c.state = RUN; const i = floor(c.s), q = l.gates[l.gateAt(c.s + c.half - 1)], red = q?.ctl === 2 && this.w.light(q.node, q.edge, this.clock) !== 2 ? l.ahead(c.s + c.half - 1, q.line) : 99, free = max(0, min(g, red, l.ahead(c.s, this.next(c).s) - c.len - 3)); c.speed = min(l.vm[i], sqrt(2 * SLOW * free)); }
    c.pose(l); this.w.live(c, true); const a = this.w.cars; for (let i = 0; i < a.length; i++) { const o = a[i]; if (o.len && o.kind !== 'streetcar' && o.kind !== 'cablecar' && c.touches(o, .15)) this.w.remove(o); }
  }
  private quit(c: Streetcar) { if (!c.live) return; if (c.open) this.w.doors(c, false); c.open = c.doors = 0; c.live = false; c.n = 0; const L = this.line.loop; let d = (this.due(c) - this.line.clock(c.s)) % L; if (d > L / 2) d -= L; if (d < -L / 2) d += L; c.late = d; this.w.live(c, false); }
  step(dt: number) {
    this.before?.(); this.clock += dt; const n = this.n++, { x, z } = this.w.at; for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i], d = max(abs(c.x - x), abs(c.z - z)) > this.reach + 60 ? 1e4 : hypot(c.x - x, c.z - z); if (!c.live && d < this.reach) this.join(c); else if (c.live && d > this.reach + 55) this.quit(c);
      if (c.live) { if ((n + i) % HOUSE === 0) this.think(c, dt * HOUSE); this.move(c, dt); } else if ((n + i) % 6 === 0) this.glide(c, dt * 6);
    }
  }
  /** A far car follows the timetable, gently makes up for being late, and keeps off the one ahead. */
  private glide(c: Streetcar, dt: number) {
    const l = this.line, s = c.s, late = c.late; if (c.late > 0) c.late = max(0, c.late - dt * .15); else if (c.late < 0) c.late = min(0, c.late + dt * .5); this.place(c); let m = l.off(s, c.s); if (m < 0) { c.s = s; m = 0; } else if (m > 0 && l.ahead(s, this.next(c).s) - c.len - 3 < m) { c.s = s; c.late = late + dt; m = 0; } c.speed = m / dt; c.rolled += m; if (m) c.pose(l);
  }
  /** Does the way ahead run into a box? Metres from the nose, or 99. */
  private meets(c: Streetcar, look: number, o: Box, grow: number) {
    const l = this.line, n = l.n, hl = o.len / 2 + .25, hw = o.wide / 2 + c.wide / 2 + grow, nose = c.s + c.half; for (let i = ceil(nose), e = nose + look; i <= e; i++) { const k = i % n, dx = l.x[k] - o.x, dz = l.z[k] - o.z, far = max(abs(dx), abs(dz)) - hl - hw; if (far > 0) { i += floor(far); continue; } const a = dx * o.sy + dz * o.cy, b = dx * o.cy - dz * o.sy, j = (k + 1) % n, px = l.x[j] - l.x[k], pz = l.z[j] - l.z[k], al = abs(px * o.sy + pz * o.cy), ac = abs(px * o.cy - pz * o.sy), w = c.wide / 2 + grow; if (abs(a) < hl + w * ac && abs(b) < o.wide / 2 + w * al) return max(0, i - nose - .5); } return 99;
  }
  /** Eyes and hands of the driver. */
  private think(c: Streetcar, dt: number) {
    const w = this.w, l = this.line, v = c.speed, nose = c.s + c.half; let d = 1e3, v0 = 20; c.why = NOTHING; c.other = null; const want = (x: number, why: number) => { if (x < d) { d = x; c.why = why; } }, st = l.stops[c.si];
    if (c.state === STAND) { // doors, people, and off again when the timetable says so, at the latest half a minute later
      const L = l.loop; c.t += dt; c.acc = c.speed = 0; c.why = STOP; c.brake = true; if (!c.open && c.t > .9 && c.t < c.dwell - 3) { c.open = 1; c.load = .25 + .75 * abs(sin(c.id * 7.1 + c.si * 3.3 + c.trip)); w.doors(c, true); this.stats.served++; } else if (c.open && c.t > c.dwell - 2.4) { const i = round(l.on(st.s - HALF)) % l.n; let early = (l.T[i] + l.W[i] - this.due(c)) % L; if (early > L / 2) early -= L; if (early < -L / 2) early += L; if (early > 2.4 && c.t < 26) c.dwell = c.t + 3; else { c.open = 0; w.doors(c, false); } }
      if (!c.open && c.t > c.dwell && c.doors <= 0) { c.state = RUN; c.si = (c.si + 1) % l.stops.length; if (!c.si) c.trip++; c.fresh = true; c.t = 0; } else { if (c.dwell - c.t < 2) this.shadow(c, 9); else c.n = 0; return; }
    }
    const look = v * v / (2 * SLOW) + 8; for (let i = ceil(c.s), e = c.s + look + 6; i <= e; i++) { const m = l.vm[i % l.n]; if (m < v0) v0 = min(v0, sqrt(m * m + 2 * SLOW * .8 * max(0, i - c.s - 1.5))); }
    const next = l.stops[c.si], g = l.off(nose, next.s); if (g < -3) c.si = (c.si + 1) % l.stops.length; else { want(max(0, g), STOP); if (g < .35 && v < .35) { c.state = STAND; c.t = 0; const h = sin(c.id * 3.7 + c.si * 9.1 + c.trip * 5.3) * 43758.5453; c.dwell = 11.5 + (h - floor(h)) * 6; c.island = next.island; c.speed = c.acc = 0; return; } }
    for (let k = l.gateAt(nose - 1.4), i = 0; i < 3 && l.gates.length; i++, k = (k + 1) % l.gates.length) { const q = l.gates[k], m = l.off(nose, q.line); if (m > look + 4) break; if (q.ctl === 2) { const s = w.light(q.node, q.edge, this.clock); if (s === 0 && m > -1 || s === 1 && (c.held === k || m > (v < 1.5 ? -.8 : v * v / 3.2))) { want(max(0, m), LIGHT); c.held = k; } else if (c.held === k) c.held = -1; } else { if (m > .5) v0 = min(v0, sqrt(1.6 * 1.6 + 2 * SLOW * m)); if (m < 14 && d > m) c.greet(w, this.clock, q.node); } }
    for (const q of l.zones) for (let k = 0; k < 4; k += 2) { const m = l.off(c.s, q[k] - 1.5); if (m < -.6 || m > look) continue; for (const o of this.cars) if (o !== c && l.off(q[2 - k] - 13, o.s) > 0 && l.off(o.s, q[3 - k]) > 0 && (o.why !== ZONE || o.id > c.id)) { want(max(0, m), ZONE); this.stats.zone += dt; break; } }
    const f = this.next(c), gap = l.ahead(c.s, f.s) - c.half - f.half; if (gap < look + 6) { const q = max(0, gap - 2.2) + f.speed * f.speed / (2 * 1.5); if (q < d) { d = q; c.why = TRAM; c.other = f; } }
    const a = w.cars; for (let i = 0; i < a.length; i++) { const o = a[i]; if (!o.len || o.kind === 'streetcar' || o.gone || o === c.brush && o.speed < .3 || abs(o.x - c.x) > look + 16 || abs(o.z - c.z) > look + 16) continue; const m = this.meets(c, look + 2, o, .16); if (m > 90) continue; const al = o.speed * (o.sy * c.sy + o.cy * c.cy), q = max(0, m - 1.3) + (al > 0 ? al * al / (2 * 1.5) : 0); if (q < d) { d = q; c.why = CAR; c.other = o; } if (al < 1 && m < 12 && v > 2) c.ring(w, this.clock, 2, 5); }
    const r = w.rider; if (r.on && abs(r.x - c.x) < look + 16 && abs(r.z - c.z) < look + 16) { ME.x = r.x; ME.z = r.z; ME.sy = sin(r.yaw); ME.cy = -cos(r.yaw); const m = this.meets(c, look + 6, ME, .25); if (m < 90) { const al = r.speed * (ME.sy * c.sy + ME.cy * c.cy), q = max(0, m - 1.9) + (al > 0 ? al * al / (2 * 1.5) : 0); if (q < d) { d = q; c.why = RIDER; } if (m < 30 && al < v + .5) c.ring(w, this.clock, al < 1 ? 3 : 2, v > 1 ? 2.2 : 4.5); } }
    if (this.clock < c.bold) v0 = min(v0, 1.2); else if (d > .3) for (const o of w.solids) { if (o.kind !== 'person' && o.kind !== 'dog') continue; if (abs(o.x - c.x) > look + 9 || abs(o.z - c.z) > look + 9) continue; DOT.x = o.x; DOT.z = o.z; const m = this.meets(c, look, DOT, .1); if (m < 90 && m - .8 < d) { d = max(0, m - .8); c.why = WALKER; if (v > 1) c.ring(w, this.clock, 2, 3.5); } }
    v0 = min(v0, sqrt(2 * SLOW * max(0, d - .12))); const hard = d < v * v / (2 * 1.8) ? -3.4 : -1.7; c.acc = min(max((v0 - v) * 2.4, hard), START * (1 - max(0, v - 6) * .11)); if (d < .2 && v < .4) c.acc = c.speed = 0; c.brake = c.acc < -.35 || c.speed < .05; if (c.fresh && c.acc > .1) { c.fresh = false; c.ring(w, this.clock, 2, 1); }
    if (c.pin) { if (c.speed < .2 && c.why !== RIDER) { c.why = CAR; c.other = c.pin; if (c.stuck > 4 && d > c.len + 2 && c.pin !== c.brush && c.pin.speed < .3 && this.slips(c, c.pin)) c.brush = c.pin; } c.pin = null; } else if (c.brush && (abs(c.brush.x - c.x) > 22 || abs(c.brush.z - c.z) > 22)) c.brush = null;
    if (c.speed < .2 && c.why >= CAR) { c.stuck += dt; if (c.why === CAR && c.stuck > 3) c.ring(w, this.clock, 2, 7); if (c.why === WALKER && c.stuck > 20) { c.ring(w, this.clock, 3, 2); c.bold = this.clock + 6; c.stuck = 0; } if (c.why === CAR && c.other && c.other.speed < .1 && (c.stuck > 16 && c.other.who === 3 || c.stuck > 85)) { w.remove(c.other); this.stats.removed++; c.stuck = 6; } } else if (c.speed > .5) c.stuck = 0;
    this.shadow(c, min(v * 4 + 8, d + (c.why === STOP ? 0 : 1)));
  }
  /** Notes the way of the next `far` metres. */
  private shadow(c: Streetcar, far: number) { const l = this.line, a = c.s + c.half; c.n = 0; for (let s = 0, k = 0; s < far && k < 24; s += 2, k++) { const i = round(a + s) % l.n; c.px[k] = l.x[i]; c.pz[k] = l.z[i]; c.n = k + 1; } }
  private move(c: Streetcar, dt: number) {
    if (c.doors !== c.open) c.doors = c.open ? min(1, c.doors + dt / 1.1) : max(0, c.doors - dt / 1.3); c.speed = max(0, c.speed + c.acc * dt); const d = c.speed * dt; if (d <= 0) return; const s = c.s; c.s = this.line.on(s + d); c.rolled += d; c.pose(this.line); if (this.bump(c)) { c.s = s; c.rolled -= d; c.speed = c.acc = 0; c.pose(this.line); }
  }
  /** Would it get past a standing car with no more than a scratch? */
  private slips(c: Streetcar, o: Box) { const s = c.s; let ok = true; for (let m = 0; ok && m < c.len + 6; m += .4) { c.s = this.line.on(s + m); c.pose(this.line); ok = !c.touches(o, -.1); } c.s = s; c.pose(this.line); return ok; }
  /** The last word: whoever would touch somebody stays where he is. What is behind does not count. */
  private bump(c: Streetcar) {
    const a = this.w.cars; for (let i = 0; i < a.length; i++) { const o = a[i]; if (o.len && o.kind !== 'streetcar' && !o.gone && abs(o.x - c.x) < 18 && abs(o.z - c.z) < 18 && c.touches(o, o === c.brush ? -.12 : .05)) { const f = (o.x - c.x) * c.sy + (o.z - c.z) * c.cy; if (f > -c.half * .5) { c.why = CAR; c.other = c.pin = o; return true; } } }
    for (const o of this.cars) if (o !== c && abs(o.x - c.x) < 16 && abs(o.z - c.z) < 16 && c.touches(o, .02) && (o.x - c.x) * c.sy + (o.z - c.z) * c.cy > 0) return true;
    const r = this.w.rider; if (r.on) { const dx = r.x - c.x, dz = r.z - c.z, f = dx * c.sy + dz * c.cy; if (f > c.half - .3 && f < c.half + .8 && abs(dx * c.cy - dz * c.sy) < c.wide / 2 + .1) return true; } return false;
  }
}
const ME: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 1.7, wide: .6, speed: 0 }, DOT: Box = { x: 0, z: 0, sy: 0, cy: 1, len: .5, wide: .5, speed: 0 };
