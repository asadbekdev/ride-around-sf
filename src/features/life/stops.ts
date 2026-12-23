/** People at bus, shuttle and streetcar stops: they wait, walk to the door one after the other when it opens and vanish inside; others get out and walk off. Works with whatever stands in `ctx.traffic.halts`; without buses they just wait. */
import { hypot } from './places'; import type { Halt, Role } from '../../core/guests'; import { rnd } from '../../core/shapes'; import { pick } from './layout'; import type { Scene } from './places'; import { go, toward, type Foot, type Kit, type Person } from './kit';
export interface Stop { id: number; x: number; z: number; /** To the road. */ fx: number; fz: number; /** Where commuters wait for a shuttle: how many. */ coach: number; seed: number; tram: boolean; spots: Float32Array | null; empty: number }
interface One extends Foot { g: Person | null; stop: Stop; seed: number; role: Role; slot: number; state: 'wait' | 'door' | 'in' | 'out' | 'off'; next: number; halt: Halt | null; dx: number; dz: number; way: number; far: number; gone: boolean; count: number; step: number }
const { sin, cos, atan2, min, max } = Math, MOST = { high: 15, mid: 10, low: 5 }, KINDS: Role[] = ['any', 'office', 'any', 'old', 'resident', 'any', 'office'], STEP = .34;
/** Seconds between two who get in. */ const BEAT = 1.25;
export class Stops {
  all: One[] = []; private at = new Map<number, Stop>(); private near: Stop[] = []; private seen = new Map<any, { let: number; next: number }>(); private tick = 0; private coach: Scene[] = []; private room = 0; private numb = 0;
  constructor(private kit: Kit) { }
  /** Fixed shuttle stops from life.bin. */ fixed(l: Scene[]) { this.coach = l; for (const s of this.at.values()) this.name(s); }
  private name(s: Stop) { for (const c of this.coach) if (hypot(c.x - s.x, c.z - s.z) < 4) s.coach = c.n; }
  add(id: number, x: number, z: number, yaw: number, tram = false) { if (this.at.has(id)) return; let own = false; for (const c of this.coach) if (hypot(c.x - x, c.z - z) < 4) own = true; /* where shuttles stop counts even beside another one */ if (!own) for (const o of this.at.values()) if (o.tram === tram && hypot(o.x - x, o.z - z) < 25) return; const s: Stop = { id, x, z, fx: sin(yaw), fz: cos(yaw), coach: 0, seed: Math.round(Math.abs(x * 13 + z * 7)), tram, spots: null, empty: -1e9 }; this.name(s); this.at.set(id, s); }
  get count() { return this.all.length; }
  /** Places to wait: for a shuttle in a line back from its door, else loosely about the pole; only where there is pavement and nothing in the way. */
  private places(s: Stop) {
    const { kit } = this, out: number[] = [], hx = -s.fz, hz = s.fx; let back = 0; while (back < 4 && kit.walk(s.x + s.fx * back, s.z + s.fz * back)) back += .15; // to the kerb
    for (let k = 0; k < 26 && out.length < 24; k++) { const r = rnd(s.seed, 200 + k), a = s.coach ? -1.1 - k * .74 : -1.9 - (k % 8) * .95 - r * .3, b = s.coach ? back - .85 + (r - .5) * .16 : back - .75 - Math.floor(k / 8) * .8 - r * .35, x = s.x + hx * a + s.fx * b, z = s.z + hz * a + s.fz * b; if (kit.data(x, z) && kit.walk(x, z) && kit.walk(x + s.fx * .3, z + s.fz * .3) && kit.ctx.world.free(x, z, undefined, .3)) out.push(x, z); }
    s.spots = Float32Array.from(out); }
  /** How many wait here now. */
  private wanted(s: Stop, hour: number) { const n = s.spots!.length / 2, r = rnd(s.seed, Math.floor(this.kit.ctx.time / 240) + 7); if (s.coach && hour > 6.4 && hour < 10) return min(n, hour < 7 || hour > 9.4 ? Math.ceil(s.coach / 2) : s.coach); const day = hour > 6.5 && hour < 20 ? 1 : hour > 5.5 && hour < 23.5 ? .5 : 0; return min(n, Math.round(r * (hour > 7 && hour < 9.5 || hour > 15.5 && hour < 19 ? 5 : 3.2) * day)); }
  private one(stop: Stop, x: number, z: number, yaw: number, role: Role, state: One['state'], slot = 0): One { const o: One = { g: null, stop, seed: stop.seed * 61 + this.numb++ * 7873, role, x, z, yaw, slot, state, next: 0, halt: null, dx: 0, dz: 0, way: 1, far: 0, gone: false, count: 0, step: 0 }; this.all.push(o); return o; }
  /** Every third of a second: which stops count, who is still to come. */
  choose(room: number) {
    const { kit } = this, c = kit.ctx, hour = c.hour ?? 12, most = min(room, MOST[c.quality]); this.room = room - this.all.length; this.near.length = 0; for (const s of this.at.values()) { const d = kit.far(s.x, s.z); if (d < 88 && kit.data(s.x, s.z)) this.near.push(s); } this.near.sort((a, b) => kit.far(a.x, a.z) * (a.coach ? .6 : 1) - kit.far(b.x, b.z) * (b.coach ? .6 : 1));
    for (const s of this.near) { if (!s.spots) { this.places(s); return; } if (c.time - s.empty < 50 && !kit.fresh) continue; let have = 0; for (const o of this.all) if (o.stop === s && o.state === 'wait') have++; const n = this.wanted(s, hour); if (have >= n || !kit.fresh && this.shut(s)) continue;
      for (let k = 0; k < n && this.all.length < most; k++) { let used = false; for (const o of this.all) if (o.stop === s && o.state === 'wait' && o.slot === k) used = true; const x = s.spots[k * 2], z = s.spots[k * 2 + 1]; if (used || !kit.hidden(x, z)) continue; let full = false; for (const m of c.world.moving) if (hypot(m.x - x, m.z - z) < .5) full = true; if (full) continue; const q = rnd(s.seed, 400 + k + this.numb); const o = this.one(s, x, z, atan2(-s.fz, s.fx) + (s.coach ? 0 : (q - .5) * 2.4 - .8), s.coach && hour < 10.5 ? 'office' : pick(KINDS, q), 'wait', k); o.next = c.time + q * 6; } }
    for (const o of this.all) if (o.state === 'wait' || o.state === 'off') { const d = kit.far(o.x, o.z); if (d > 104 || this.all.length > most + 4 && kit.hidden(o.x, o.z)) o.gone = true; }
  }
  /** Nobody joins once the doors are open; before that they still come, or a shuttle would stand there with nobody to take. */ private shut(s: Stop) { const h = this.halt(s); return !!h && ((h as any).open ?? 1) > .3; }
  private halt(s: Stop): Halt | null { const l = (this.kit.ctx as any).traffic?.halts as Halt[] | undefined; if (l) for (const h of l) if (hypot(h.x - s.x, h.z - s.z) < 15) return h; return null; }
  /** Doors have opened: who gets out. Sets them one after the other into the door. */
  private arrive(h: Halt) {
    const { kit } = this, c = kit.ctx, hour = c.hour ?? 12, r = rnd(Math.round(h.x + h.z), Math.floor(c.time)), room = MOST[c.quality] + 4 - this.all.length; let n = h.kind === 'coach' ? (hour > 15.5 && hour < 20.5 ? 4 + Math.floor(r * 4) : hour < 10.5 ? 0 : 1) : 1 + Math.floor(r * 3); n = min(n, room, this.room); const hx = sin(h.yaw), hz = cos(h.yaw), lx = hz, lz = -hx, rear = h.kind === 'bus' ? -6.2 : 0; if (n <= 0 || kit.far(h.x, h.z) > 85) return;
    const x = h.x + hx * rear, z = h.z + hz * rear; if (!kit.walk(x, z)) return; let s: Stop | null = null; for (const o of this.near) if (hypot(o.x - x, o.z - z) < 24) s = o; s ??= { id: -1, x: h.x, z: h.z, fx: lx, fz: lz, coach: 0, seed: Math.round(h.x), tram: true, spots: null, empty: 0 };
    for (let k = 0; k < n; k++) { const o = this.one(s, x + lx * 1.0, z + lz * 1.0, atan2(-lx, -lz), h.kind === 'coach' ? 'office' : pick(KINDS, rnd(s.seed + this.numb, 5)), 'out'); o.halt = h; o.dx = x - lx * .55; o.dz = z - lz * .55; o.next = c.time + .8 + k * 1.5; o.way = rnd(o.seed, 3) < .5 ? 1 : -1; }
  }
  update() {
    const { kit } = this, c = kit.ctx, now = c.time, dt = kit.dt, step = dt / .5, H = (c as any).traffic?.halts as Halt[] | undefined;
    if (H) for (const h of H) { const open = (h as any).open ?? 1, e = this.seen.get(h); if (open > .6) { if (!e) { this.seen.set(h, { let: h.kind === 'coach' ? 0 : 0, next: now + .6 }); this.arrive(h); } } else if (e) this.seen.delete(h); } if (this.tick++ % 30 === 0) for (const h of this.seen.keys()) if (!H?.includes(h)) this.seen.delete(h);
    for (let k = this.all.length - 1; k >= 0; k--) {
      const o = this.all[k]; if (!o.g) { if (o.gone || o.state === 'out' && now > o.next + 6) { this.all.splice(k, 1); continue; } if (o.state === 'out' && now < o.next) continue; o.g = kit.take(o.seed, o.role, o.state === 'out' ? 'walk' : 'idle', o.x, o.z, o.yaw, 0); if (!o.g) continue; if (o.state === 'out') o.g.fade = 0; }
      const g = o.g, s = o.stop; if (o.gone) { g.fade -= step; if (g.fade <= 0) { kit.drop(g); this.all.splice(k, 1); } continue; }
      if (o.state === 'wait') {
        g.fade = min(1, g.fade + step); const h = this.halt(s), e = h && this.seen.get(h); if (h && e && now > e.next && this.rides(o, h) && this.first(o, h)) { e.next = now + BEAT; o.state = 'door'; o.halt = h; s.empty = now; continue; }
        const v = h && this.rides(o, h) ? atan2(h.x - o.x, h.z - o.z) : o.yaw; g.yaw = o.yaw = toward(o.yaw, v, 1.5 * dt); if (now > o.next) { const n = ++o.count; o.next = now + 5 + rnd(o.seed, n) * 9; kit.play(g, pick(s.coach ? ['text', 'idle', 'text', 'look', 'idle2', 'call'] : ['idle', 'look', 'text', 'idle2', 'listen'], rnd(o.seed, 50 + n)), .5); }
      } else if (o.state === 'door') { const h = o.halt!; if (!this.seen.has(h)) { this.stay(o); continue; } if (go(kit, o, h.x, h.z, 'walk', 1.1)) o.state = 'in'; }
      else if (o.state === 'in') { // up the step and in
        const h = o.halt!, lx = cos(h.yaw), lz = -sin(h.yaw), d = (o.x - h.x) * lx + (o.z - h.z) * lz; kit.play(g, 'walk'); o.yaw = toward(o.yaw, atan2(lx, lz), 7 * dt); const v = kit.speed(g, 'walk') * .7; o.x += lx * v * dt; o.z += lz * v * dt; g.x = o.x; g.z = o.z; g.yaw = o.yaw; g.y = max(kit.floor(o.x, o.z), kit.floor(h.x, h.z) + STEP * min(1, max(0, (d - .25) / .35)) - (d > .25 ? .02 : 0)); if (d > .75) g.fade = max(0, g.fade - dt / .45); if (d > 1.5 || g.fade <= 0) { kit.drop(g); this.all.splice(k, 1); }
      } else if (o.state === 'out') { const h = o.halt!, lx = cos(h.yaw), lz = -sin(h.yaw), d = (o.x - o.dx) * lx + (o.z - o.dz) * lz; g.fade = min(1, g.fade + dt / .4); kit.play(g, 'walk'); const v = kit.speed(g, 'walk') * .75; o.x -= lx * v * dt; o.z -= lz * v * dt; o.yaw = atan2(-lx, -lz); g.x = o.x; g.z = o.z; g.yaw = o.yaw; const base = kit.floor(o.dx, o.dz); g.y = d > .9 ? base + STEP * min(1, (d - .9) / .3) : kit.floor(o.x, o.z); if (d <= .02) { o.state = 'off'; o.far = 0; } }
      else this.off(o);
    }
  }
  /** Commuters with a badge take the shuttle in the morning and nothing else; everybody else takes buses and streetcars. */ private rides(o: One, h: Halt) { const am = (this.kit.ctx.hour ?? 12) < 11, mine = am && o.role === 'office'; return h.kind === 'coach' ? mine : !(mine && o.stop.coach); }
  /** Is it this one's turn? The nearest to the door goes first. */ private first(o: One, h: Halt) { for (const q of this.all) if (q !== o && q.stop === o.stop && q.state === 'wait' && q.g && q.slot < o.slot && this.rides(q, h)) return false; return true; }
  /** The bus has gone without them. */ private stay(o: One) { o.state = 'wait'; o.next = this.kit.ctx.time; this.kit.play(o.g!, 'look'); }
  /** Along the kerb and away; where the pavement ends they stand and look, until nobody sees them go. */
  private off(o: One) {
    const { kit } = this, g = o.g!, h = o.halt!, hx = sin(h.yaw) * o.way, hz = cos(h.yaw) * o.way, now = kit.ctx.time; g.fade = min(1, g.fade + kit.dt * 2); if (o.far > 20 && kit.hidden(o.x, o.z) || o.far > 6 && kit.far(o.x, o.z) > 70) { o.gone = true; return; }
    if (o.step === 0) { if (now > o.next) { o.next = now + .3; const ahead = kit.walk(o.x + hx * 1.1, o.z + hz * 1.1), side = kit.walk(o.x + hx * .9 + h2(h, .7).x, o.z + hz * .9 + h2(h, .7).z); if (!ahead) { if (o.far < 3 && o.count++ < 1) o.way = -o.way; else { o.step = 1; o.next = now + 4; kit.play(g, 'look'); return; } } else if (!side) { o.x -= cos(h.yaw) * .1; o.z += sin(h.yaw) * .1; } let block = false; for (const m of kit.ctx.world.moving) if (m as any !== g && hypot(m.x - o.x - hx * .9, m.z - o.z - hz * .9) < m.r + .35) block = true; o.slot = block ? 1 : 0; }
      if (o.slot) { kit.play(g, 'look'); return; } const v = kit.speed(g, 'walk') * .95; o.x += hx * v * kit.dt; o.z += hz * v * kit.dt; o.far += v * kit.dt; o.yaw = toward(o.yaw, atan2(hx, hz), 4 * kit.dt); kit.play(g, 'walk'); g.x = o.x; g.z = o.z; g.yaw = o.yaw; g.y = kit.floor(o.x, o.z); }
    else { if (now > o.next) { o.next = now + 6; kit.play(g, o.count++ % 2 ? 'text' : 'look', .5); } if (kit.hidden(o.x, o.z)) o.gone = true; }
  }
  end() { for (const o of this.all) if (o.g) this.kit.drop(o.g); this.all.length = 0; }
}
const S2 = { x: 0, z: 0 }; /** A step towards the road. */ function h2(h: Halt, d: number) { S2.x = cos(h.yaw) * d; S2.z = -sin(h.yaw) * d; return S2; }
