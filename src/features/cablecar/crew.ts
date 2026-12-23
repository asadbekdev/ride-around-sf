/** The people on the cable cars: gripman, conductor, passengers on the benches and on the running boards, and the two who push the car round on the turntable. They are drawn by the people feature (its Herd) from rows of its table that its own crowd leaves free. */
import type { Ctx } from '../../core/types'; import type { Figure, Herd } from '../people/gpu'; import { RUN, SPIN, STAND, type Cable, type Sim } from './sim'; import type { Table } from './line'; import * as THREE from 'three/webgpu';
const { abs, cos, hypot, min, PI, sin, tan } = Math, TEXELS = 10, HAT = 64, NAVY = [.018, .022, .036], BROWN = [.05, .032, .022], TAN = [.2, .14, .08];
/** A place for somebody, in the car's own metres (x to its left, z ahead). hold: the right hand is on a pole there, the body stands where that puts it. need: how full the car must be. */
interface Spot { x: number; y: number; z: number; yaw: number; clip: string; job: number; need: number; hold: boolean }
const RIDER = 0, GRIP = 1, CONDUCTOR = 2, PUSH = 3, rnd = (a: number, b: number) => { const s = sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
const spot = (x: number, y: number, z: number, yaw: number, clip: string, need = 0, job = RIDER, hold = false): Spot => ({ x, y, z, yaw, clip, need, job, hold }), SIT = .682, FLOOR = .705, STEP = .389;
const needs = (l: Spot[]) => { l.forEach((s, i) => { if (s.job === RIDER) s.need = s.hold ? .2 + .6 * rnd(i, 3) : .08 + .72 * rnd(i, 7); }); return l; };
const clips = ['sit', 'sit2', 'sit', 'sittext', 'sit2'], bench = (z: number[], x: number, out: number) => z.flatMap((q, i) => [1, -1].map(s => spot(x * s, SIT, q, out * s * PI / 2, clips[(i * 2 + (s > 0 ? 0 : 1)) % 5]))), poles = (z: number[]) => z.flatMap(q => [spot(1.15, STEP, q, 2.5, 'call', 0, RIDER, true), spot(-1.15, STEP, q, .15, 'call', 0, RIDER, true)]);
export const SPOTS: Spot[][] = [
  needs([spot(0, FLOOR, 1.95, 0, 'wpram', 0, GRIP), spot(.42, FLOOR, -3.42, .5, 'idle', 0, CONDUCTOR), ...bench([.72, 1.25, 1.78, 2.31, 2.84], .57, 1), ...bench([-2.7, -2.08, -1.46, -.84, -.22], .76, -1), ...poles([3.02, 2.13, 1.24]), spot(-.45, FLOOR, 3.45, .4, 'idle2'), spot(.12, FLOOR, -.7, 1.2, 'look'), spot(-.1, FLOOR, -1.9, -1.4, 'talk'), spot(-.5, FLOOR, -3.6, -2.4, 'listen')]),
  needs([spot(0, FLOOR, 2.95, 0, 'wpram', 0, GRIP), spot(.3, FLOOR, -1.95, .5, 'idle', 0, CONDUCTOR), ...bench([2.12, 2.72, 3.3], .57, 1), ...bench([-2.12, -2.72, -3.3], .57, 1), ...bench([-1.25, -.62, 0, .62, 1.25], .76, -1), ...poles([3.55, 2.65]), ...poles([-2.65, -3.55]), spot(.5, FLOOR, -3.95, 2.7, 'idle2'), spot(0, FLOOR, .4, 1.3, 'talk'), spot(.1, FLOOR, -.7, -1.6, 'listen')])];
/** On the turntable, on foot: one at each end, on the side from which it has to be pushed. */
const PUSHERS = [spot(1.62, 0, 3.35, 0, 'wpram', 0, PUSH), spot(1.62, 0, -3.35, 0, 'wpram', 0, PUSH)];
class Guest { f!: Figure; car: Cable | null = null; k = 0; fade = 0; ph = 0; scale = 1; flags = 0; look = 0; glad = 0; constructor(public row: number) {} }
export class Crew {
  private free: Guest[] = []; private busy: Guest[] = []; private at = new Map<Cable, (Guest | null)[]>(); private cast: any = null; private herd: Herd | null = null; private J = new THREE.Vector3(); private clock = 0; reach = 88; shown = 0; private greet = -9; private last = 0;
  constructor(private ctx: Ctx, private sim: Sim, private tables: Table[]) {}
  /** Finds the people feature and joins its drawing. */
  async join() {
    const a = import.meta.glob('../people/index.ts'), b = import.meta.glob('../people/cast.ts'), [f, c] = await Promise.all([Object.values(a)[0]?.(), Object.values(b)[0]?.()]) as any[]; const h: Herd = f?.feature.herd; if (!h?.figures || !Object.keys(h.figures).length || !c) return; this.herd = h; this.cast = c; const n = this.ctx.quality === 'low' ? 34 : this.ctx.quality === 'mid' ? 64 : 104, rows = h.table.length / TEXELS / 4; if (this.ctx.quality === 'low') this.reach = 45;
    for (let i = 0; i < n; i++) { const g = new Guest(rows - 1 - i); if (h.table[g.row * TEXELS * 4 + 7]) break; this.free.push(g); } const end = h.end.bind(h); h.end = () => { this.show(); end(); };
  }
  /** Somebody rings a bell: those who sit near turn round. */
  hail(x: number, z: number) { this.greet = this.clock; let best: Cable | null = null, d = 22; for (const c of this.at.keys()) { const q = hypot(c.x - x, c.z - z); if (q < d) { d = q; best = c; } } return best; }
  private take(c: Cable, k: number, s: Spot): Guest | null {
    const g = this.free.pop(); if (!g) return null; const h = this.herd!, C = this.cast; g.car = c; g.k = k; g.fade = 0; g.ph = Math.random(); g.look = 0; let role = C.pick(false); if (s.job) { const name = ['Male_Adult_12', 'Male_Adult_20', 'Male_Adult_04', 'Male_Adult_07', 'Female_Adult_14'][(c.id * 3 + s.job) % 5]; role = C.ROLES.find((r: any) => r.f === name) ?? role; } g.f = h.figures[role.f]; g.scale = role.tall * (.98 + Math.random() * .04);
    g.flags = C.dress(h, g.row, g.f, role, false, {}); const o = g.row * TEXELS * 4, own = g.f.own; if (s.job) { C.tint(h, g.row, 4, s.job === GRIP ? NAVY : s.job === PUSH ? k ? NAVY : BROWN : BROWN, own.top_gain ?? 1); C.tint(h, g.row, 5, s.job === GRIP ? NAVY : TAN, own.bottom_gain ?? 1); h.table[o + 15] = 0; g.flags = g.f.hat ? HAT : 0; C.hatColour(h, g.row, NAVY); } this.busy.push(g); return g;
  }
  private drop(g: Guest) { const l = g.car && this.at.get(g.car); if (l) l[g.k] = null; g.car = null; this.busy.splice(this.busy.indexOf(g), 1); this.free.push(g); this.herd!.table[g.row * TEXELS * 4 + 7] = 0; }
  frame(dt: number, eye: THREE.Vector3) {
    if (!this.herd) return; this.clock += dt; this.last = dt; for (const c of this.sim.cars) {
      const d = hypot(c.x - eye.x, c.z - eye.z), l = this.at.get(c); if (d > this.reach + (l ? 12 : 0)) { if (l) { for (const g of [...l]) if (g) this.drop(g); this.at.delete(c); } continue; } const spots = SPOTS[c.type], n = spots.length, list = l ?? new Array(n + 2).fill(null); if (!l) this.at.set(c, list);
      const spin = c.state === SPIN, standing = c.state === STAND && c.timer > 1;
      for (let k = 0; k < n + 2; k++) { const s = k < n ? spots[k] : PUSHERS[k - n], on = s.job === PUSH ? spin : s.job ? !spin : !spin && s.need < c.load + (rnd(c.id * 7 + k, c.trip) - .5) * .3; let g = list[k]; if (on && !g && (d < 60 || !(k % 2) || s.job)) { g = list[k] = this.take(c, k, s); if (g && !l) g.fade = 1; } if (!g) continue; const go = dt * (standing || spin || s.job ? 1.3 : .8); g.fade = on ? min(1, g.fade + go) : g.fade - go; if (g.fade <= 0 && !on) this.drop(g); }
    }
  }
  /** Writes everybody into the table; called by the people feature right before it draws. */
  private show() {
    const h = this.herd!, t = h.table, G = h.group.position, cam = this.ctx.camera, e = cam.position, m = cam.matrixWorld.elements, fx = -m[8], fy = -m[9], fz = -m[10], r = this.ctx.ride, wide = Math.cos(Math.atan(tan(cam.fov * PI / 360) * hypot(1, cam.aspect))); this.shown = 0;
    for (const g of this.busy) {
      const c = g.car!, n = SPOTS[c.type].length, push = g.k >= n, s = push ? PUSHERS[g.k - n] : SPOTS[c.type][g.k], o = g.row * TEXELS * 4, clip = g.f.rig.clips[s.clip], sp = push ? 0 : sin(c.pitch), cp = push ? 1 : cos(c.pitch); let yaw = s.yaw, x = s.x, z = s.z, still = s.job === GRIP || s.hold;
      if (push) { const w = c.spun < 0 ? 1 : -1, end = s.z > 0 ? 1 : -1; x = s.x * w * end; yaw = -w * end * PI / 2; g.ph = (c.spin * abs(c.spun) * 3.4 / 1.3) % 1; } else if (!still) g.ph = (g.ph + this.last / clip.time) % 1;
      // the gripman leans into the lever; whoever holds a pole sways a little with the car
      const col = clip.start + (s.job === GRIP ? .1 + c.grip * .06 : s.hold ? .62 + .05 * sin(this.clock * .7 + g.k) : g.ph) * clip.n; let up = s.y;
      // people stand upright on the hill, poles do not: the one point that counts is where the hand is (between wrist and knuckles)
      if (s.hold) { const J = this.J; h.joint(g.f.rigName, 20, col, J); let a = J.x, b = J.z; h.joint(g.f.rigName, 19, col, J); a = (a + J.x) / 2 * g.scale; b = (b + J.z) / 2 * g.scale; up += (J.y + .04) * g.scale; x -= a * cos(yaw) + b * sin(yaw); z -= (-a * sin(yaw) + b * cos(yaw)) / cp; } const foot = z - (up - s.y) * sp / cp;
      const X = c.x + c.cy * x - c.sy * sp * up + c.sy * cp * z, Y = c.y + cp * s.y + sp * foot + (push ? .01 : 0), Z = c.z - c.sy * x - c.cy * sp * up + c.cy * cp * z, dx = X - e.x, dy = Y + .8 - e.y, dz = Z - e.z, d = hypot(dx, dy, dz), seen = d < 2 || dx * fx + dy * fy + dz * fz > d * wide - 1.6; if (!seen && d > 22) continue; const w = c.yaw + yaw;
      // eyes: to the rider when he is near, more so when he has rung
      let want = 0; if (s.job !== GRIP && !push) { const rx = r.x - X, rz = r.z - Z, q = hypot(rx, rz), glad = this.clock - this.greet < 5; if (q < (glad ? 20 : 6)) { let a = Math.atan2(rx, rz) - w; while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; if (abs(a) < 1.9 && (glad || rnd(g.row, 5) < .5)) want = Math.max(-1.15, Math.min(1.15, a)); } } g.look += (want - g.look) * min(1, this.last * 4);
      t[o] = X - G.x; t[o + 1] = Y; t[o + 2] = Z - G.z; t[o + 3] = w; t[o + 4] = t[o + 5] = col; t[o + 6] = 0; t[o + 7] = g.scale; t[o + 8] = push ? 0 : tan(c.pitch) * c.sy; t[o + 9] = push ? 0 : tan(c.pitch) * c.cy; t[o + 10] = g.look; t[o + 11] = min(1, g.fade) * min(1, (this.reach + 12 - d) / 20); t[o + 13] = g.flags; h.add(g.row, g.f, d, seen, d < 45); this.shown++;
    }
  }
}
void RUN;
