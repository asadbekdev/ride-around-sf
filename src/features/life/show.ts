/** One scene while somebody is there to see it: borrows its people, lets them act, walk, talk, and puts their things around them. */
import type { Solid } from '../../core/world'; import { rnd } from '../../core/shapes'; import { hypot, on, P, type Scene } from './places'; import { plan, type Item, type Plan, type Post } from './layout'; import { toward, turn, type Kit, type Person, type Row } from './kit'; import { Line } from './line';
interface Actor { p: Post; g: Person | null; x: number; z: number; yaw: number; next: number; count: number; act: string; cup: Row | null; /** Of a child that runs ahead. */ ahead: number; run: boolean; /** Where a hopping child is. */ hop: number }
interface Thing { i: Item; row: Row }
const { sin, cos, max, min, PI } = Math, H = PI / 2;
/** How fast walkers go, as a part of what their clip does by itself; the wheelchair: metres a second. */ const PACE: Record<string, number> = { push: .72, frame: .5, trolley: .78, family: .84, picker: 1, badges: .97, wheels: 1.3 };
/** What a walking clip becomes when they have to stop. */ const HALT: Record<string, string> = { push: 'pushstand', leadchild: 'leadwait', holdhand: 'holdwait', skip: 'idle', walk: 'look', wbag: 'look', brisk: 'look', wtext: 'text', wcall: 'call', picker: 'picker', sit: 'sit' };
export const speedOf = (s: Scene) => (s.kind === 'wheels' ? 1.3 : (PACE[s.kind] ?? 1) * 1.1);
const F = { x: 0, z: 0 };
export class Show {
  plan: Plan; actors: Actor[] = []; things: Thing[] = []; solids: Solid[] = []; fade = 0; leaving = false; line: Line | null = null; x: number; z: number; yaw: number; s: number; way = 1; private k = 0; private v = 0; private held = 0; private rude = 0; private side = 0; private want = 0; private speaker = 0; private turnAt = 0; private noise = 0; private talker = -1; private sc: number; private ss: number; private tick: number;
  constructor(readonly scene: Scene, private kit: Kit, s0: number, dir: number, most: number, places: number) {
    const s = scene; this.plan = plan(s, most); this.x = s.x; this.z = s.z; this.yaw = s.yaw; this.s = s0; this.way = dir; this.sc = cos(s.yaw); this.ss = sin(s.yaw); this.tick = s.k % 6; if (this.moves) { on(s.way!, s0); this.k = P.k; this.x = P.x; this.z = P.z; this.yaw = P.yaw + (dir < 0 ? PI : 0); this.frame(); }
    for (const p of this.plan.posts) { this.at(p.X, p.Z); this.actors.push({ p, g: null, x: F.x, z: F.z, yaw: this.yaw + p.yaw, next: kit.ctx.time + 3 + rnd(p.seed, 5) * 8, count: 0, act: p.acts[0], cup: null, ahead: p.Z, run: true, hop: p.X }); }
    for (const [X, Z, r] of this.plan.solid) { this.at(X, Z); const o = { x: F.x, z: F.z, r, kind: 'cart' }; this.solids.push(o); kit.solid(o, true); } if (s.kind === 'push' || s.kind === 'trolley') { const o = { x: this.x, z: this.z, r: s.kind === 'push' ? .42 : .26, kind: 'cart' }; this.solids.push(o); kit.solid(o, true); }
    for (const i of this.plan.items) { const row = kit.put(i, s.seed + s.k); if (row) { const t = { i, row }; this.things.push(t); this.lay(t); } } if (s.kind === 'kitchen') this.line = new Line(s, kit, places);
  }
  get moves() { return this.scene.way !== null && this.scene.kind !== 'kitchen'; }
  get count() { return this.actors.length + (this.line?.room ?? 0); }
  private frame() { this.sc = cos(this.yaw); this.ss = sin(this.yaw); }
  private at(X: number, Z: number) { F.x = this.x + X * this.sc + Z * this.ss; F.z = this.z - X * this.ss + Z * this.sc; return F; }
  private lay(t: Thing) { const { i, row } = t; if (i.of >= 0) { const a = this.actors[i.of], g = a.g; if (g) this.kit.set(row, a.x, a.z, a.yaw + i.yaw, min(this.fade, g.fade), g.scale); else this.kit.set(row, a.x, a.z, a.yaw + i.yaw, 0); } else { this.at(i.X, i.Z); this.kit.set(row, F.x, F.z, this.yaw + i.yaw, this.fade); } }
  /** False when nothing of it is left. */
  update(): boolean {
    const { kit } = this, dt = kit.dt, s = this.scene, step = dt / .6; this.tick++; this.fade = max(0, min(1, this.fade + (this.leaving ? -step : step))); let any = this.fade > 0;
    if (this.moves) this.walk();
    for (const a of this.actors) {
      if (!a.g) { if (this.leaving) continue; a.g = kit.take(a.p.seed, a.p.role, a.act, a.x, a.z, a.yaw, a.p.y, this.actors); if (!a.g) continue; if (a.p.look) a.g.look = 0; for (const t of this.things) if (t.i.of >= 0 && this.actors[t.i.of] === a) this.lay(t); if (a.p.cup) a.cup = kit.put({ m: 'cup', X: 0, Z: 0, yaw: 0, y: 1, of: -1, tint: 40 }, a.p.seed & 1023); }
      const g = a.g; g.fade = max(0, min(1, g.fade + (this.leaving ? -step : step))); if (g.fade > 0) any = true; if (a.cup) this.sip(a);
    }
    if (!this.moves) this.acts(); if (this.line) any = this.line.update(this.leaving) || any;
    if (this.fade < 1 || this.moves || this.tick < 60 && this.tick % 12 === 0) for (const t of this.things) { if (this.moves || this.fade === 1) this.lay(t); else kit.fade(t.row, t.i.of < 0 ? this.fade : min(this.fade, this.actors[t.i.of].g?.fade ?? 0)); }
    if (this.tick % 15 === 0) this.voice(); if (!any && this.leaving) { this.end(); return false; } return s !== null;
  }
  end() { for (const a of this.actors) { if (a.g) this.kit.drop(a.g); if (a.cup) this.kit.away(a.cup); a.g = null; } for (const t of this.things) this.kit.away(t.row); for (const o of this.solids) this.kit.solid(o, false); this.line?.end(); this.noise = 1; this.leaving = true; this.voice(); }
  /** A cup in the right hand, upright whatever the hand does. */
  private sip(a: Actor) { const g = a.g as any, h = this.kit.G.h; if (!h?.joint || !g.now) return; const b = g.f.rig.names.indexOf('R Hand'), f = g.f.rig.names.indexOf('R Finger2'); if (b < 0) return; h.joint(g.f.rigName, f < 0 ? b : f, g.now.start + g.ph * g.now.n, J); const s = sin(g.yaw), c = cos(g.yaw), k = g.scale, X = J.x * k, Z = (J.z + .035) * k; this.kit.set(a.cup!, g.x + X * c + Z * s, g.z + Z * c - X * s, g.yaw, g.fade, 1, g.y + J.y * k - .075); }
  /** What people who stay in a place do: now this, now that; in a circle one talks and the others listen. */
  private acts() {
    const { kit } = this, now = kit.ctx.time, kind = this.scene.kind, A = this.actors; if (kind === 'talk' || kind === 'office') {
      if (now > this.turnAt) { const n = A.length, c = this.tick; this.turnAt = now + 4.5 + rnd(this.scene.k, c) * 6; this.speaker = (this.speaker + 1 + Math.floor(rnd(this.scene.k, c + 1) * (n - 1))) % n; A.forEach((a, k) => { a.act = k === this.speaker ? 'talk' : a.p.acts.includes('text') && rnd(a.p.seed, c) < .14 ? 'text' : rnd(a.p.seed, c + 2) < .27 ? 'laugh' : 'listen'; if (a.g) kit.play(a.g, a.act, .5); }); }
    } else for (const a of A) {
      const g = a.g; if (!g) continue; if (kind === 'keeper' || kind === 'sweeper') { this.sweep(a); continue; } if (a.p.acts[0] === 'hop') { this.hops(a); continue; }
      if (now > a.next) { const c = ++a.count, l = a.p.acts; if (g.clip === 'wave' || l.length > 1) { a.act = l[Math.floor(rnd(a.p.seed, 20 + c) * l.length)]; kit.play(g, a.act, .5); } a.next = now + (a.act === 'take' ? 3.4 : a.act === 'cheer' ? 2 : 5 + rnd(a.p.seed, 60 + c) * 9); if (a.p.look) g.look = rnd(a.p.seed, 100 + c) < .5 ? a.p.look : 0; }
    }
  }
  /** Sweeps along the wall, a few metres up and down. */
  private sweep(a: Actor) { const g = a.g!, dir = Math.sign(a.p.yaw) || 1, now = this.kit.ctx.time; if (now > a.next) { a.count++; const stop = a.act === 'sweep' && a.count % 3 === 0; a.act = stop ? 'look' : 'sweep'; a.next = now + (stop ? 3 : 7); this.kit.play(g, a.act, .5); } if (a.act !== 'sweep' || g.clip !== 'sweep') return; a.hop += dir * (a.run ? 1 : -1) * .11 * this.kit.dt; if (dir * a.hop > .75) a.run = false; else if (dir * a.hop < -.75) a.run = true; this.at(a.hop, a.p.Z); a.x = g.x = F.x; a.z = g.z = F.z; g.y = this.kit.floor(F.x, F.z); const y = this.yaw + (a.run ? a.p.yaw : -a.p.yaw); a.yaw = g.yaw = toward(a.yaw, y, 1.6 * this.kit.dt); }
  /** Hopscotch: up the squares on one leg, a breath, and back on foot. */
  private hops(a: Actor) { const g = a.g!, { kit } = this, now = kit.ctx.time; if (g.clip === 'wave' && now < a.next) return; if (a.run) { if (now < a.next && a.act === 'idle') return; a.act = 'hop'; kit.play(g, 'hop', .2); a.hop += .52 * kit.dt; if (a.hop > 1.75) { a.run = false; a.act = 'cheer'; kit.play(g, 'cheer', .2); a.next = now + 2; } } else { if (now < a.next) return; a.act = 'walk'; kit.play(g, 'walk', .3); a.hop -= .85 * kit.dt; if (a.hop < -1.8) { a.run = true; a.act = 'idle'; kit.play(g, 'idle', .3); a.next = now + 2 + rnd(a.p.seed, ++a.count) * 5; } }
    this.at(a.hop, a.act === 'walk' ? a.p.Z + .42 : a.p.Z); a.x += (F.x - a.x) * min(1, kit.dt * 5); a.z += (F.z - a.z) * min(1, kit.dt * 5); g.x = a.x; g.z = a.z; g.y = kit.floor(a.x, a.z); a.yaw = g.yaw = toward(a.yaw, this.yaw + (a.act === 'walk' ? -H : H), 5 * kit.dt); }
  /** On along the way round the block; slower and round whoever stands in it. */
  private walk() {
    const { kit } = this, w = this.scene.way!, kind = this.scene.kind, lead = this.actors[0], dt = kit.dt; let full = kind === 'wheels' ? 1.3 : lead.g ? kit.speed(lead.g, lead.p.acts[0]) * (PACE[kind] ?? 1) : 0; if (this.leaving && this.fade < .2) full = 0;
    if (this.tick % 5 === 0) this.want = this.free() ? 1 : 0; const stop = this.want === 0 && this.rude <= 0; if (stop) { this.held += dt; if (this.held > 4) { this.rude = 3.5; this.held = 0; } } else this.held = max(0, this.held - dt); if (this.rude > 0) this.rude -= dt;
    this.v += ((stop ? 0 : full) - this.v) * min(1, dt * (stop ? 5 : 2)); if (stop && this.v < .05) this.v = 0; this.s += this.v * this.way * dt; if (w.closed !== 1) { if (this.s > w.len - .5) this.way = -1; else if (this.s < .5) this.way = 1; } else if (this.s > w.len) this.s -= w.len; else if (this.s < 0) this.s += w.len;
    on(w, this.s, this.k); this.k = P.k; const give = max(0, P.wide - .42), to = P.yaw + (this.way < 0 ? PI : 0); this.yaw = toward(this.yaw, to, dt * (.5 + 2.4 * min(1, Math.abs(turn(to - this.yaw))))); this.side += (max(-give, min(give, this.side)) - this.side) * min(1, dt * 2); this.x = P.x; this.z = P.z; this.frame(); this.x += this.side * this.sc; this.z -= this.side * this.ss; if (this.want === 1 && this.rude <= 0) this.side *= 1 - min(1, dt * .25);
    for (const a of this.actors) {
      const p = a.p, pair = p.acts[0] === 'leadchild' || p.acts[0] === 'holdhand'; let X = p.X, Z = p.Z; if (!pair && X) { const lim = max(0, give - .05), m = Math.abs(X) - lim; if (m > 0) { X = Math.sign(X) * lim; if (this.actors.length > 1 && Z > -1) Z -= a === lead ? 0 : min(1, m * 3); } }
      let clip = p.acts[0]; if (clip === 'skip') { const v = max(1.5, kit.speed(a.g, 'skip')); if (a.run) { a.ahead += (v - this.v) * dt; if (a.ahead > 5.2) a.run = false; } else { a.ahead -= this.v * dt; if (a.ahead < 1.5 && this.v > 0) a.run = true; } Z = a.ahead; if (!a.run) clip = 'idle'; if (this.v === 0 && !a.run) clip = 'look'; }
      else if (this.v < .06) clip = HALT[clip] ?? 'idle';
      if (Z > 1.2) { on(w, this.s + this.way * Z, this.k); a.yaw = toward(a.yaw, P.yaw + (this.way < 0 ? PI : 0), 4 * dt); const lx = cos(a.yaw), lz = -sin(a.yaw), q = min(Math.abs(X), max(0, P.wide - .4)) * Math.sign(X); a.x += (P.x + lx * q - a.x) * min(1, dt * 9); a.z += (P.z + lz * q - a.z) * min(1, dt * 9); } else { this.at(X, Z); const k = pair || a === lead ? 1 : min(1, dt * 4); a.x += (F.x - a.x) * k; a.z += (F.z - a.z) * k; a.yaw = this.yaw + p.yaw; }
      const g = a.g; if (!g) continue; g.x = a.x; g.z = a.z; g.yaw = a.yaw; g.y = kit.floor(a.x, a.z) + p.y; if (g.clip !== 'wave' || kit.ctx.time > a.next) kit.play(g, clip, .3); a.act = clip;
    }
    const o = this.solids[0]; if (o) { this.at(0, kind === 'push' ? 1.0 : .62); o.x = F.x; o.z = F.z; }
  }
  /** Is there room for the next steps? If somebody stands there, tries to pass on one side. */
  private free(): boolean {
    const reach = this.scene.kind === 'push' ? 2.5 : this.scene.kind === 'trolley' || this.scene.kind === 'frame' ? 1.9 : 1.4, half = this.actors.length > 1 ? .55 : .34, r = this.kit.ctx.ride, dx = r.x - this.x, dz = r.z - this.z, f0 = dx * this.ss + dz * this.sc, s0 = dx * this.sc - dz * this.ss; if (!this.kit.ctx.cameraman && f0 > 0 && f0 < reach + .8 && Math.abs(s0) < half + .45) return false;
    for (const o of this.kit.ctx.world.moving) { const ox = o.x - this.x, oz = o.z - this.z; if (ox > 4 || ox < -4 || oz > 4 || oz < -4) continue; const f = ox * this.ss + oz * this.sc, s = ox * this.sc - oz * this.ss; if (f < .1 || f > reach + o.r || Math.abs(s) > half + o.r * .8) continue; let mine = this.solids.includes(o); for (const a of this.actors) if (a.g as any === o) mine = true; if (mine) continue; this.side = max(-.7, min(.7, this.side + (s > 0 ? -.3 : .3))); return false; } return true;
  }
  /** Somebody who stands or sits free lifts a hand; true if there was one. */
  wave(x: number, z: number): boolean { for (const a of this.actors) { const g = a.g; if (!g || g.fade < 1 || a.p.y || a.cup || !/^(idle|idle2|look|listen|talk|laugh|walk|sweep|lean|pushstand|cheer)$/.test(g.clip) || a.p.role === 'office' && rnd(a.p.seed, 77) < .6) continue; const dx = x - g.x, dz = z - g.z, d = hypot(dx, dz); if (d < 2.5 || d > 13 || Math.abs(turn(Math.atan2(dx, dz) - g.yaw)) > 1.4) continue; this.kit.play(g, 'wave', .3); a.next = this.kit.ctx.time + 2.6; a.act = 'wave'; return true; } return false; }
  /** Tells the sound who talks, sweeps or pushes near the rider. */
  private voice() {
    const v = this.plan.voice, id = 71e4 + this.scene.k * 8, c = this.kit.ctx; if (!v) return; const d = this.kit.far(this.x, this.z), near = !this.leaving && this.fade > .5 && d < (this.noise ? 46 : 38);
    if (v === 'talk') { let who = -1; if (near) { const t = Math.floor(c.time / 6.5); for (let k = 0; k < this.actors.length; k++) { const q = this.scene.kind === 'talk' || this.scene.kind === 'office' ? (k === this.speaker ? 0 : 9) : (k + t + this.scene.k) % (this.actors.length + 1); if (q === 0 && this.actors[k].g && !/sleep|text|call/.test(this.actors[k].g!.clip)) who = k; } } if (who === this.talker) return; if (this.talker >= 0) { VOICE.on = false; VOICE.id = id + this.talker; VOICE.kind = v; VOICE.who = undefined; c.emit('voice', VOICE); } this.talker = who; if (who >= 0) { const g = this.actors[who].g!; VOICE.on = true; VOICE.id = id + who; VOICE.x = g.x; VOICE.z = g.z; VOICE.y = g.y; VOICE.woman = g.woman; VOICE.who = g; VOICE.kind = v; c.emit('voice', VOICE); } this.noise = who >= 0 ? 1 : 0; return; }
    const lead = this.actors[0]?.g ?? null, yes = near && !!lead && (v !== 'broom' || lead.clip === 'sweep') && (v !== 'cart' || this.v > .1); if (yes === (this.talker >= 0)) return; this.talker = yes ? 0 : -1; this.noise = yes ? 1 : 0; VOICE.on = yes; VOICE.id = id; VOICE.kind = v; VOICE.x = this.x; VOICE.z = this.z; VOICE.y = this.kit.y; VOICE.woman = false; VOICE.who = yes && v !== 'crowd' ? lead : undefined; c.emit('voice', VOICE);
  }
}
const VOICE: any = { x: 0, y: 0, z: 0, kind: 'talk', on: false, id: 0, woman: false, who: undefined }, J: any = { x: 0, y: 0, z: 0, set(x: number, y: number, z: number) { this.x = x; this.y = y; this.z = z; return this; } };
