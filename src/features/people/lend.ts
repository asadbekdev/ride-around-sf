/** People lent to other features: `ctx.guests` (types in core/guests.ts, rules in docs/additions.md, more in docs/people.md). Whoever borrows somebody says where they are and what they do;
 *  here they get a body, clothes, moving limbs, a look at the rider, and a place in the picture. */
import type { Ctx } from '../../core/types'; import type { Guest, Guests, Role } from '../../core/guests'; import type { Solid } from '../../core/world';
import { BAG, CALL, MAX, PHOTO, RIDERS, TEX, TEXT, TIPS, type Clip, type Figure, type Herd } from './gpu'; import { cast, type Part } from './cast'; import type { Ways } from './ways'; import { FAR, FULL } from './crowd';
const { sin, cos, hypot, atan2, atan, min, max, abs, PI } = Math, angle = (a: number) => { a = (a + PI) % (2 * PI); return a < 0 ? a + PI : a - PI; };
/** Clips on something with wheels: the body tips with it. */ const WHEELS = new Set(['cycle', 'cyclestand', 'cyclewait', 'scoot', 'scootwait']);
/** Clips that begin at their beginning. */ const FIRST = new Set(['cycle', 'cyclestand', 'cyclewait', 'fright', 'take', 'wave', 'hop']);
/** Who does not look up at the rider, or only a little. */ const SHY: Record<string, number> = { sleep: 0, mutter: 0, bent: 0, bent2: .35, cycle: .5, cyclestand: .3, scoot: .5, crouch: .5, picker: .7, sweep: .6, ladle: .6, take: 0, kneeltalk: .5, argue: .4 };
/** How wide they are to bump into; others .27. */ const WIDE: Record<string, number> = { sleep: .4, sitwall: .4, sitwall2: .34, crouch: .34, kneeltalk: .34 };
/** What a clip needs in the hand. */ const HOLDS: Record<string, number> = { text: TEXT, sittext: TEXT, wtext: TEXT, call: CALL, wcall: CALL, photo: PHOTO, wbag: BAG, picker: BAG }; /** Tools that come with a clip. */ const TOOLS: Record<string, string> = { sweep: 'broom', picker: 'picker', ladle: 'ladle' };
export class Body implements Guest, Solid {
  x = 0; y = 0; z = 0; yaw = 0; clip = 'idle'; ph = 0; rate = 0; look = 0; fade = 0; scale = 1; talking = false; woman = false; figure = ''; role: Role = 'any'; child = false; old = false;
  /** See core/guests.ts; without them riders are as steep as the ground, everybody else stands upright. */ pitch: number | undefined = undefined; roll: number | undefined = undefined;
  /** The same as rotation.x and .z of what they ride (order 'YXZ'), read only while pitch and roll are left out. */ rx = NaN; rz = 0;
  r = .27; kind = 'person'; ref: any; on = false; f!: Figure; part!: Part; flags = 0; hand = 0; tool: Figure | undefined; /** 0 small, 1 middling, 2 tall. */ size = 1;
  now!: Clip; was!: Clip; oph = 0; orate = 0; mix = 0; due = .3; turn = 0; mine = 0; px = 0; pz = 0; sx = 0; sz = 0; ax = 1e9; az = 0; solid = false; shy = 1; seen = 0;
  constructor(public row: number) { this.ref = this; }
}
export class Lender implements Guests {
  ready = false; /** Everybody who is out at the moment (sound looks here for `talking`). */ list: Body[] = []; shown = 0; private free: Body[] = []; private tick = 0; private rx = 1e9; private rz = 0; private vx = 0; private vz = 0;
  constructor(private ctx: Ctx, private h: Herd, private w: Ways, first: number) { const n = c3(ctx.quality); for (let k = min(MAX - RIDERS, first + n) - 1; k >= first; k--) this.free.push(new Body(k)); }
  get left() { return this.free.length; }
  has(clip: string) { const c = this.h.rigs.m?.clips; return !!c && !!(c[clip] ?? c[clip + ' 1']); }
  /** Which of the movements it is for this body: those who are old have their own, and what has to touch something is there for three sizes. */
  private find(g: Body, name: string): Clip { const c = g.f.rig.clips; return (g.old ? c['old ' + name] : undefined) ?? c[name + ' ' + g.size] ?? c[name] ?? c.idle; }
  /** Metres a second at which this clip walks by itself (0 for those that stay). */
  speed(g: Guest, clip = g.clip) { const c = this.find(g as Body, clip); return c.dist * g.scale / c.time; }
  take(o: { seed: number; role?: Role; clip: string; x: number; y: number; z: number; yaw: number }): Body | null {
    if (!this.ready) return null; const g = this.free.pop(); if (!g) return null; const p = cast(this.h, g.row, o.seed, o.role ?? 'any'); if (!p) { this.free.push(g); return null; }
    g.f = p.f; g.part = p; g.flags = p.flags; g.size = p.size; g.scale = p.scale; g.old = p.old; g.child = p.child; g.woman = p.woman; g.figure = p.f.name; g.role = o.role ?? 'any'; g.x = g.px = o.x; g.y = o.y; g.z = g.pz = o.z; g.yaw = o.yaw; g.look = g.turn = g.fade = g.mix = g.rz = g.sx = g.sz = g.seen = 0; g.rx = NaN; g.pitch = g.roll = undefined; g.ax = 1e9; g.talking = false; g.on = true; g.clip = ''; this.play(g, o.clip, 0); this.list.push(g); return g;
  }
  play(a: Guest, clip: string, fade = .3) {
    const g = a as Body; if (!g.on || g.clip === clip) return; const c = this.find(g, clip), walks = g.clip !== '' && g.now.dist > 0 && c.dist > 0; if (g.clip !== '' && fade > 0) { g.was = g.now; g.oph = g.ph; g.orate = g.rate; g.mix = 1; g.due = fade; } else g.mix = 0;
    g.now = c; g.clip = clip; g.shy = SHY[clip] ?? 1; g.hand = HOLDS[clip] ?? 0; g.tool = TOOLS[clip] ? this.h.figures[`${g.f.rigName}+${TOOLS[clip]}`] : undefined; g.r = (WIDE[clip] ?? .27) * (g.child ? .75 : 1); if (!walks) g.ph = FIRST.has(clip) ? 0 : Math.random(); g.rate = g.mine = 1 / c.time;
  }
  drop(a: Guest) { const g = a as Body; if (!g.on) return; g.on = false; this.solid(g, false); const k = this.list.indexOf(g); this.list[k] = this.list[this.list.length - 1]; this.list.pop(); this.free.push(g); }
  private solid(g: Body, yes: boolean) { if (g.solid === yes) return; g.solid = yes; yes ? this.ctx.world.moving.add(g) : this.ctx.world.moving.delete(g); }
  /** The ground under somebody: how steep, and do they stand on it at all (not in a bus)? */
  private feel(g: Body) { const t = this.w.tile(g.x, g.z), e = .45; g.ax = g.x; g.az = g.z; let on = false; if (t) { on = abs(this.w.floor(g.x, g.z) - g.y) < .4; const wheels = WHEELS.has(g.clip); if ((on || wheels) && this.ctx.world.square(g.x, g.z) === null) { g.sx = (t.height(g.x + e, g.z) - t.height(g.x - e, g.z)) / (2 * e); g.sz = (t.height(g.x, g.z + e) - t.height(g.x, g.z - e)) / (2 * e); } else g.sx = g.sz = 0; on &&= !wheels; } this.solid(g, on && g.fade > .3); }
  /** After everybody else has had their turn, right before the picture. */
  frame(dt: number, ox: number, oz: number, eye: { x: number; y: number; z: number }, seen: (x: number, y: number, z: number, d: number, r: number) => boolean, shade: number) {
    const h = this.h, t = h.table, R = this.ctx.ride, flying = !!this.ctx.cameraman; this.tick++; this.shown = 0;
    if (dt > 0) { const k = min(1, dt * 10), vx = (R.x - this.rx) / dt, vz = (R.z - this.rz) / dt; if (hypot(vx, vz) > 40) this.vx = this.vz = 0; else { this.vx += (vx - this.vx) * k; this.vz += (vz - this.vz) * k; } this.rx = R.x; this.rz = R.z; }
    for (const g of this.list) {
      const c = g.now; if (dt > 0) { // legs go as fast as one moves them; whoever sets `rate` has it his own way
        if (c.dist > 0 && g.rate === g.mine) { const m = hypot(g.x - g.px, g.z - g.pz); if (m < 2) g.rate = g.mine = m / (c.dist * g.scale * dt); } g.px = g.x; g.pz = g.z; g.ph = (g.ph + g.rate * dt) % 1; if (g.ph < 0) g.ph += 1; if (g.mix > 0) { g.mix = max(0, g.mix - dt / g.due); g.oph = (g.oph + g.orate * dt) % 1; }
      }
      if ((this.tick + g.row & 15) === 0 || abs(g.x - g.ax) + abs(g.z - g.az) > .6) this.feel(g);
      const dx = g.x - eye.x, dz = g.z - eye.z, d = hypot(dx, dz), s = seen(g.x, g.y + .8, g.z, d, 1.2); if (g.fade <= 0 || d > FAR + 4 || !s && d > 24) continue;
      // eyes: where the borrower says, else to a rider who comes near
      let want = g.look; if (!want && !flying && g.shy > 0) { const rx = g.x - R.x, rz = g.z - R.z, q = hypot(rx, rz); if (q < 14) { const v = hypot(this.vx, this.vz); if (v > 1.2) { const u = (rx * this.vx + rz * this.vz) / (v * v), miss = hypot(rx - this.vx * u, rz - this.vz * u); if (u > -.4 && u < 2 && miss < 2.2) g.seen = 1.4; } if (g.seen > 0 || q < 3.4 && (g.row & 3) !== 0) { want = angle(atan2(-rx, -rz) - g.yaw); want = abs(want) > 1.7 ? 0 : max(-1.15, min(1.15, want)) * g.shy; } } } g.seen -= dt; g.turn += (want - g.turn) * min(1, dt * 5);
      const o = g.row * TEX * 4, up = g.pitch, side = g.roll, w = WHEELS.has(g.clip) || up !== undefined || side !== undefined; t[o] = g.x - ox; t[o + 1] = g.y; t[o + 2] = g.z - oz; t[o + 3] = g.yaw; t[o + 4] = c.start + g.ph * c.n; if (g.mix > 0) t[o + 5] = g.was.start + g.oph * g.was.n; t[o + 6] = g.mix * g.mix * (3 - 2 * g.mix); t[o + 7] = g.scale;
      if (w) { t[o + 8] = up !== undefined ? -up : g.rx === g.rx ? g.rx : -atan(g.sx * sin(g.yaw) + g.sz * cos(g.yaw)); t[o + 9] = side ?? g.rz; } else { t[o + 8] = g.sx; t[o + 9] = g.sz; } t[o + 10] = g.turn; t[o + 11] = min(1, g.fade) * min(1, (FAR + 4 - d) / (FAR - FULL)); t[o + 13] = g.flags | g.hand | (w ? TIPS : 0); h.add(g.row, g.f, d, s, d < shade); for (let k = 0; k < g.part.gear.length; k++) h.gear(g.row, g.part.gear[k], d, s, d < shade); if (g.tool && d < 70) h.gear(g.row, g.tool, d, s, d < shade); this.shown++;
    }
  }
}
const c3 = (q: string) => q === 'high' ? 330 : q === 'mid' ? 210 : 110;
