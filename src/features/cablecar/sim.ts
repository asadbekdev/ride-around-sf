/** Drives the cable cars. No drawing in here: tools/cablecar/drive.mjs runs hours of it without a browser.
 *  Far from the rider a car simply stands where the timetable has it (minus what it is late), so all of them exist at any time and place at once. Near the rider ("live") a gripman drives: stops, signals, whatever is on the track. */
import type { Leg, Line, Lines } from './line'; import { P, ROPE, SLOW, START, TURN, TYPES } from './line';
const { abs, atan2, ceil, cos, floor, hypot, max, min, PI, round, sin, sqrt } = Math, HOUSE = 8;
export const RUN = 0, STAND = 1, SPIN = 2;
export const NOTHING = 0, STOP = 1, LIGHT = 2, ZONE = 3, CAR = 4, RIDER = 5, TRAM = 6, WALKER = 7;
/** Anything with four corners on the street. */
export interface Box { x: number; z: number; sy: number; cy: number; len: number; wide: number; speed: number }
export interface Around {
  light(node: number, edge: number, time: number): number; rider: { x: number; z: number; yaw: number; speed: number; on: boolean }; /** Where detail is wanted. */ at: { x: number; z: number };
  /** Moving cars. who === 3: waits for a cable car. */ cars: Iterable<any>; solids: Iterable<{ x: number; z: number; r: number; kind: string; y?: number }>; bell(c: Cable, times: number): void; /** Takes a motor car away that will never get out of the way. */ remove(car: any): void; live(c: Cable, on: boolean): void;
}
const wrap = (a: number) => { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; };
/** Colours and boards: which coats of paint run on which line (rows of COATS in paint.ts). */
const COAT = [[0, 1, 2, 0, 3, 1, 0, 4, 2, 0, 1, 3], [1, 0, 2, 3, 0, 1, 4, 2, 0, 3, 1, 2], [5, 5, 6, 5, 7, 5, 6, 5, 5, 7, 6, 5]];
export class Cable implements Box {
  kind = 'cablecar'; type: number; len: number; wide: number; half: number; number: number; coat: number; leg!: Leg; s = 0; speed = 0; acc = 0; state = STAND; timer = 0; stood = 0; si = 0; late = 0; live = false; x = 0; y = 0; z = 0; yaw = 0; sy = 0; cy = 1; pitch = 0; roll = 0; lamps = 0;
  /** 0..1 on the turntable, and the turn it makes there. */ spin = 0; spun = 0; /** What it waits for, how long already. */ why = NOTHING; stuck = 0; other: any = null; /** Gripman's lever (0 let go .. 1 holds the rope) and the brake; for the drawing. */ grip = 0; brake = 0; rolled = 0; /** 0..1 how full the running boards and benches are; changes at stops. */ load = .6; people = 0; trip = 0;
  /** The way it will take in the next seconds, for the cars that want to cross it. */ px = new Float32Array(14); pz = new Float32Array(14); n = 0; circles: { x: number; z: number; r: number; kind: string; ref: any; o: number }[] = []; solid = false; private rung = -9; private greeted = -1; /** Seconds until the gripman rings back at a rider who has rung. */ answer = 0;
  constructor(public id: number, public line: Line, public li: number, public slot: number) { this.type = line.type; const t = TYPES[this.type]; this.len = t.len; this.wide = t.wide; this.half = t.len / 2; this.coat = COAT[li][slot % 12]; this.number = li === 2 ? 49 + slot : li ? 24 + slot : 10 + slot; const m = 5, r = 1.2; for (let i = 0; i < m; i++) this.circles.push({ x: 0, z: 0, r, kind: 'cablecar', ref: this, o: (this.half - r) * (i / (m - 1) * 2 - 1) }); }
  ring(w: Around, clock: number, times: number, every = 2.5) { if (clock - this.rung < every) return; this.rung = clock; w.bell(this, times); }
  hail(w: Around, clock: number, gate: number) { if (this.greeted === gate) return; this.greeted = gate; this.ring(w, clock, 2, 1); }
  /** Puts it on its rails. */
  pose() {
    const l = this.leg, b = TYPES[this.type].truck; if (this.state === SPIN) { l.at(this.s); const y0 = atan2(P.dx, P.dz), t = this.spin, e = t < .08 ? 0 : t > .94 ? 1 : (t - .08) / .86, u = e * e * (3 - 2 * e); this.x = P.x; this.z = P.z; this.y = P.y; this.yaw = y0 + this.spun * u; this.pitch *= .9; this.roll *= .9; }
    else { const f = l.at(this.s + b), fx = f.x, fy = f.y, fz = f.z, t0 = f.tilt, r = l.at(this.s - b), dx = fx - r.x, dz = fz - r.z, d = hypot(dx, dz) || 1; this.x = (fx + r.x) / 2; this.y = (fy + r.y) / 2; this.z = (fz + r.z) / 2; this.yaw = atan2(dx, dz); this.pitch = atan2(fy - r.y, d); this.roll = (t0 + r.tilt) / 2; }
    this.sy = sin(this.yaw); this.cy = cos(this.yaw); for (const o of this.circles) { o.x = this.x + this.sy * o.o; o.z = this.z + this.cy * o.o; }
  }
  touches(o: Box, grow = 0, ahead = 0) { const dx = o.x - this.x - this.sy * ahead, dz = o.z - this.z - this.cy * ahead, al = this.half + grow, aw = this.wide / 2 + grow, bl = o.len / 2, bw = o.wide / 2; if (dx * dx + dz * dz > (al + bl + 2) ** 2) return false; const c = abs(this.sy * o.sy + this.cy * o.cy), s = abs(this.sy * o.cy - this.cy * o.sy); return abs(dx * this.sy + dz * this.cy) < al + bl * c + bw * s && abs(dx * this.cy - dz * this.sy) < aw + bl * s + bw * c && abs(dx * o.sy + dz * o.cy) < bl + al * c + aw * s && abs(dx * o.cy - dz * o.sy) < bw + al * s + aw * c; }
}
export class Sim {
  cars: Cable[] = []; clock = 0; private n = 0; reach = 345; /** Before each step: brings `Around` up to date. */ before: (() => void) | null = null; stats = { zone: 0, removed: 0 };
  constructor(public lines: Lines, private w: Around) { let id = 9001; lines.lines.forEach((l, i) => { for (let k = 0; k < l.cars; k++) this.cars.push(new Cable(id++, l, i, k)); }); }
  /** Second of its loop at which the timetable wants a car now. Mason cars leave half a gap after the Hyde cars. */
  private due(c: Cable) { const l = c.line, gap = l.loop / l.cars; return this.clock + c.slot * gap + (c.li === 1 ? gap / 2 : 0); }
  /** Everybody to where the timetable has him: at the start, after a jump in time. */
  reset(clock = this.clock) { this.clock = clock; for (const z of this.lines.zones) z.by.length = 0; for (const c of this.cars) { this.quit(c); c.late = 0; this.place(c, this.due(c)); c.speed = 0; this.after(c); c.pose(); } for (const c of this.cars) this.claim(c, 0); }
  /** Sets a car where the timetable has it at second t. */
  private place(c: Cable, t: number) {
    const l = c.line, [a, b] = l.legs, u = ((t % l.loop) + l.loop) % l.loop, rest = l.type ? 0 : TURN; let leg = a, v = u, spin = -1; if (u < a.time) leg = a; else if (u < a.time + rest) spin = (u - a.time) / rest; else if (u < b.off + b.time) { leg = b; v = u - b.off; } else { leg = b; spin = (u - b.off - b.time) / rest; }
    const was = c.s, old = c.leg; if (spin >= 0) { c.leg = leg; c.s = leg.to; c.state = SPIN; c.spin = min(1, spin); this.turning(c); return; } c.leg = leg; c.s = leg.when(v); c.state = old === leg && c.s === was ? STAND : RUN; if (old && old !== leg) this.swap(c);
  }
  private turning(c: Cable) { const o = c.line.legs[1 - c.leg.k]; c.leg.at(c.leg.to); const y0 = atan2(P.dx, P.dz); o.at(o.from); c.spun = wrap(atan2(P.dx, P.dz) - y0); if (c.spun < 0) c.spun += 2 * PI; if (c.spun > 3.9) c.spun -= 2 * PI; }
  /** Where am I in the list of stops? */
  private after(c: Cable) { c.si = 0; const l = c.leg.stops; while (c.si < l.length && l[c.si].s < c.s - .6) c.si++; }
  private swap(c: Cable) { c.si = 0; c.trip++; for (const z of this.lines.zones) if (z.by.includes(c.id) && !c.leg.parts.some(p => p.zone === z)) z.leave(c.id); }
  private join(c: Cable) { if (c.live) return; c.live = true; this.after(c); if (c.state === STAND) { const st = c.leg.stops[c.si]; if (st && abs(st.s - c.s) < 1) { c.timer = min(st.wait, 8); c.s = st.s; } else c.state = RUN; c.speed = 0; } else if (c.state === RUN) { const st = c.leg.stops[c.si]; c.speed = st && st.s - c.s < 6 ? sqrt(2 * SLOW * max(0, st.s - c.s)) : ROPE; } c.stuck = 0; c.why = NOTHING; this.w.live(c, true); for (const o of this.w.cars) if (o.len && c.touches(o, .1)) this.w.remove(o); }
  private quit(c: Cable) { if (!c.live) return; c.live = false; c.n = 0; const l = c.line, t = c.state === SPIN ? c.leg.off + c.leg.time + c.spin * TURN : c.leg.off + c.leg.clock(c.s); let d = (this.due(c) - t) % l.loop; if (d > l.loop / 2) d -= l.loop; if (d < -l.loop / 2) d += l.loop; c.late = d; this.w.live(c, false); }
  step(dt: number) {
    this.before?.(); this.clock += dt; const n = this.n++, { x, z } = this.w.at; for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i], d = hypot(c.x - x, c.z - z); if (!c.live && d < this.reach) this.join(c); else if (c.live && d > this.reach + 55) this.quit(c);
      if (c.live) { if (c.answer > 0 && (c.answer -= dt) <= 0) c.ring(this.w, this.clock, 3, 0); if ((n + i) % HOUSE === 0) this.think(c, dt * HOUSE); this.move(c, dt); } else if ((n + i) % 3 === 0) this.glide(c, dt * 3);
    }
  }
  /** A far car follows the timetable, gently makes up for being late, and keeps off those ahead. */
  private glide(c: Cable, dt: number) {
    const s = c.s, leg = c.leg, st = c.state; if (c.late > 0) c.late = max(0, c.late - dt * .22); else if (c.late < 0) c.late = min(0, c.late + dt * .5); this.place(c, this.due(c) - c.late); if (c.leg === leg && c.s <= s && c.state !== SPIN) { if (c.s < s) c.s = s; c.speed = 0; } else c.speed = ROPE;
    if (c.leg === leg && c.s > s && (this.ahead(c) < 2.5 || !this.claim(c, 3))) { c.s = s; c.state = st; c.speed = 0; c.late += dt; } this.claim(c, 0); c.pose(); if (c.state !== SPIN) this.after(c);
  }
  /** Metres to the cable car in front on the same rails. */
  private ahead(c: Cable) {
    let best = 99; c.other = null; for (const o of this.cars) { if (o === c || abs(o.x - c.x) > 34 || abs(o.z - c.z) > 34) continue; const l = c.leg, a = ceil(c.s + .5); let near = 1.35 * 1.35, at = -1; for (let i = a, e = min(l.n - 1, a + 32); i <= e; i++) { const dx = l.x[i] - o.x, dz = l.z[i] - o.z, d = dx * dx + dz * dz; if (d < near) { near = d; at = i; } } if (at < 0) continue; const g = at - c.s - c.half - o.half; if (g < best) { best = g; c.other = o; } } return best;
  }
  /** Takes the single-track places within `look` metres ahead, gives back those behind. False where somebody else is in one. */
  private claim(c: Cable, look: number): boolean {
    let ok = true; const nose = c.s + c.half, tail = c.s - c.half; this.wall = 1e3; for (const p of c.leg.parts) { if (tail > p.b + .3) { if (p.zone.by.includes(c.id) && !this.keeps(c, p)) p.zone.leave(c.id); continue; } if (nose < p.a - look) break; if (p.zone.free(c.id, p.group)) { if (nose < p.a && p.group >= 0 && !p.zone.by.includes(c.id)) { const g = this.ahead(c); if (g < p.b - nose + c.len + 2) { this.wall = min(this.wall, p.a - 1 - nose); ok = false; break; } } p.zone.take(c.id, p.group); } else { if (nose > p.a + .5) continue; this.wall = min(this.wall, p.a - 1 - nose); ok = false; break; } } return ok;
  }
  private wall = 1e3;
  private keeps(c: Cable, p: any) { return c.leg.parts.some(q => q !== p && q.zone === p.zone && c.s - c.half < q.b); }
  /** Does the way ahead run into a box? Metres from the nose, or 99. */
  private meets(c: Cable, look: number, o: Box, grow: number) { const l = c.leg, nose = c.s + c.half, hl = o.len / 2 + .25, hw = o.wide / 2 + c.wide / 2 + grow; for (let i = ceil(nose), e = min(l.n - 1, nose + look); i <= e; i++) { const dx = l.x[i] - o.x, dz = l.z[i] - o.z; if (abs(dx) > hl + hw || abs(dz) > hl + hw) continue; const a = dx * o.sy + dz * o.cy, b = dx * o.cy - dz * o.sy, j = min(i, l.n - 2), px = l.x[j + 1] - l.x[j], pz = l.z[j + 1] - l.z[j], al = abs(px * o.sy + pz * o.cy), ac = abs(px * o.cy - pz * o.sy), w = c.wide / 2 + grow; if (abs(a) < hl + w * ac && abs(b) < o.wide / 2 + w * al) return max(0, i - nose - .5); } return 99; }
  /** Eyes and hands of the gripman. */
  private think(c: Cable, dt: number) {
    const w = this.w, l = c.leg, v = c.speed; if (c.state === SPIN) { c.n = 0; return; } let d = 1e3, lead = 0, v0 = ROPE; c.why = NOTHING; c.other = null; const look = v * v / 1.9 + 5.5, nose = c.s + c.half;
    for (let i = ceil(c.s), e = min(l.n - 1, c.s + 14); i <= e; i++) if (l.vm[i] < ROPE) v0 = min(v0, sqrt(l.vm[i] ** 2 + 2 * .6 * max(0, i - c.s - 2)));
    let st = l.stops[c.si]; const want = (x: number, why: number) => { if (x < d) { d = x; c.why = why; lead = 0; } };
    if (c.state === STAND) {
      c.timer -= dt; c.stood += dt; const last = c.si === 0, due = l.off + l.T[round(st?.s ?? 0)] + (st?.wait ?? 0), loop = c.line.loop; let early = (due - this.due(c)) % loop; if (early > loop / 2) early -= loop; if (early < -loop / 2) early += loop; c.why = STOP;
      if (c.timer <= 0 && (early <= 0 || c.stood > (last ? 400 : 26))) { if (l.type && st && c.si === l.stops.length - 1) { this.flip(c); return; } c.state = RUN; st = l.stops[++c.si]; c.stood = 0; c.why = NOTHING; c.ring(w, this.clock, 2, 1.5); } else { c.acc = 0; c.speed = 0; if (c.timer > 2.5 || early > 3) c.n = 0; else this.shadow(c, 9); return; }
    } else if (st) want(st.s - c.s, STOP); if (c.si >= l.stops.length || !l.type) want(l.to - c.s, STOP);
    if (st && c.state === RUN && st.s - c.s < .3 && v < .3) { c.state = STAND; c.stood = 0; c.timer = c.si === 0 ? 15 : min(st.wait, 13); c.s = max(c.s, min(c.s + .05, st.s)); c.speed = c.acc = 0; c.load = .35 + abs(sin(c.id * 7.1 + c.si * 3.3 + c.trip)) * .65; return; }
    for (const g of l.gates) { const q = g.line - nose; if (q < -1.3) continue; if (q > 40) break; if (g.ctl === 2) { const s = w.light(g.node, g.edge, this.clock); if (s === 0 && q > -1 || s === 1 && q > (v < 1.5 ? -.8 : v * v / 3)) want(max(0, q), LIGHT); else if (q < 16 && d > q) c.hail(w, this.clock, g.node); } else if (q < 14 && v > 2 && d > q) c.hail(w, this.clock, g.node); }
    if (!this.claim(c, 13)) { want(max(0, this.wall), ZONE); this.stats.zone += dt; }
    const g = this.ahead(c); if (g < look + 6) { const o: any = c.other, q = max(0, g - 1.8) + o.speed * o.speed / (2 * 1.4); if (q < d) { d = q; c.why = TRAM; } }
    for (const o of w.cars) { if (!o.len || o.kind === 'cablecar' || o.gone || abs(o.x - c.x) > 26 || abs(o.z - c.z) > 26) continue; const m = this.meets(c, look, o, .16); if (m > 90) continue; const al = o.speed * (o.sy * c.sy + o.cy * c.cy), q = max(0, m - 1.1) + (al > 0 ? al * al / (2 * 1.4) : 0); if (q < d) { d = q; c.why = CAR; c.other = o; } }
    const r = w.rider; if (r.on && abs(r.x - c.x) < 28 && abs(r.z - c.z) < 28) { ME.x = r.x; ME.z = r.z; ME.sy = sin(r.yaw); ME.cy = -cos(r.yaw); const m = this.meets(c, look + 3, ME, .2); if (m < 90) { const al = r.speed * (ME.sy * c.sy + ME.cy * c.cy), q = max(0, m - 1.6) + (al > 0 ? al * al / (2 * 1.4) : 0); if (q < d) { d = q; c.why = RIDER; } if (al < ROPE - .4) c.ring(w, this.clock, al < 1 ? 3 : 2, v > 1 ? 2.2 : 4.5); } }
    if (v > .1 || c.why === NOTHING || c.why === WALKER) for (const o of w.solids) { if (o.kind !== 'person' && o.kind !== 'dog') continue; const dx = o.x - c.x, dz = o.z - c.z; if (abs(dx) > 13 || abs(dz) > 13) continue; DOT.x = o.x; DOT.z = o.z; const m = this.meets(c, look, DOT, .1); if (m < 90 && m - .7 < d) { d = max(0, m - .7); c.why = WALKER; if (v > 1) c.ring(w, this.clock, 2, 3.5); } }
    v0 = min(v0, sqrt(2 * SLOW * max(0, d - .12))); const hard = d < v * v / (2 * 1.7) ? -3.4 : -1.9; c.acc = min(max((v0 - v) * 2.6, hard), START * (1 - max(0, v - 3.4) * .5)); if (d < .16 && v < .35) { c.acc = 0; c.speed = 0; }
    if (c.speed < .05 && c.why >= CAR) { c.stuck += dt; if (c.why === CAR && c.stuck > 3) c.ring(w, this.clock, 2, 6); if (c.why === CAR && c.stuck > 16 && c.other?.who === 3 && c.other.speed < .1) { w.remove(c.other); this.stats.removed++; c.stuck = 6; } } else if (c.speed > .5) c.stuck = 0;
    c.grip += ((c.acc > .05 || v > 3.9 && c.acc > -.2 ? 1 : 0) - c.grip) * min(1, dt * 3); c.brake += ((c.acc < -.3 || c.speed < .05 ? 1 : 0) - c.brake) * min(1, dt * 4); this.shadow(c, min(24, d));
  }
  /** Notes the way of the next `far` metres. */
  private shadow(c: Cable, far: number) { const l = c.leg, a = c.s + c.half; c.n = 0; for (let s = a, k = 0; s < a + far && k < 14; s += 2, k++) { const i = min(l.n - 1, round(s)); c.px[k] = l.x[i]; c.pz[k] = l.z[i]; c.n = k + 1; } }
  /** California Street: the crew walks to the other end, the car goes back the way it came. */
  private flip(c: Cable) { c.leg = c.line.legs[1 - c.leg.k]; c.s = c.leg.from; this.swap(c); c.state = STAND; c.timer = 9; c.stood = 0; c.speed = c.acc = 0; c.n = 0; c.pose(); }
  private move(c: Cable, dt: number) {
    if (c.state === SPIN) { c.spin += dt / TURN; c.speed = 0; if (c.spin >= 1) { const o = c.line.legs[1 - c.leg.k]; c.leg = o; c.s = o.from; c.state = RUN; c.spin = 0; c.acc = 0; this.swap(c); c.ring(this.w, this.clock, 3, 1); } c.pose(); return; }
    c.speed = min(ROPE, max(0, c.speed + c.acc * dt)); const d = c.speed * dt; if (d <= 0) return; const s = c.s; c.s += d; c.rolled += d; c.pose(); if (this.bump(c, d)) { c.s = s; c.rolled -= d; c.speed = 0; c.acc = 0; c.pose(); return; }
    if (c.si < c.leg.stops.length && c.s > c.leg.stops[c.si].s + 1.5) c.si++; if (!c.line.type && c.s >= c.leg.to - .2) { c.s = c.leg.to; c.state = SPIN; c.spin = 0; c.speed = c.acc = 0; this.turning(c); }
  }
  /** The last word: whoever would touch somebody stays where he is. Backing off from what is behind is always allowed. */
  private bump(c: Cable, d: number) {
    for (const o of this.w.cars) if (o.len && o.kind !== 'cablecar' && !o.gone && abs(o.x - c.x) < 14 && abs(o.z - c.z) < 14 && c.touches(o, .05)) { const f = (o.x - c.x) * c.sy + (o.z - c.z) * c.cy; if (f > -c.half * .6) { c.why = CAR; c.other = o; return true; } }
    for (const o of this.cars) if (o !== c && abs(o.x - c.x) < 11 && abs(o.z - c.z) < 11 && c.touches(o, .02)) { const f = (o.x - c.x) * c.sy + (o.z - c.z) * c.cy; if (f > 0) return true; }
    const r = this.w.rider; if (r.on) { const dx = r.x - c.x, dz = r.z - c.z, f = dx * c.sy + dz * c.cy; if (f > c.half - .2 && f < c.half + .75 && abs(dx * c.cy - dz * c.sy) < c.wide / 2 + .1) return true; } return false;
  }
}
const ME: Box = { x: 0, z: 0, sy: 0, cy: 1, len: 1.7, wide: .6, speed: 0 }, DOT: Box = { x: 0, z: 0, sy: 0, cy: 1, len: .5, wide: .5, speed: 0 };
