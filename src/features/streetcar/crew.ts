/** Who drives and who rides along: people lent by the people feature (ctx.guests, docs/additions.md). */
import type { Ctx } from '../../core/types'; import type { Guest, Guests, Role } from '../../core/guests'; import { STAND, type Sim, type Streetcar } from './sim'; import type { Track } from './line';
const { abs, cos, hypot, max, min, sin } = Math, HALF = Math.PI / 2;
/** A place for somebody in the car's own metres (x to its left, y from the rail, z ahead); yaw 0 looks forward. need: how full the car must be. */
interface Spot { x: number; y: number; z: number; yaw: number; clip: string; role: Role; need: number }
const spot = (x: number, y: number, z: number, yaw: number, clip: string, need: number, role: Role = 'any'): Spot => ({ x, y, z, yaw, clip, need, role }), SIT = ['sit', 'sittext', 'sit2'], rnd = (a: number, b: number) => { const s = sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
const seats = (l: number[][], y: number, yaw = 0) => l.map(([x, z, side], i) => spot(x, y, z, yaw + (side ?? 0) * HALF, SIT[i % 3], .12 + .85 * rnd(i, 7 + yaw)));
export const SPOTS: Spot[][] = [
  [spot(.6, .84 + .1, 5.2, 0, 'sit', 0, 'driver'), ...seats([[.98, 3.7], [.98, 2.14], [.56, 2.92], [.98, .58], [-.92, 2.48], [.98, -.98], [.56, -1.76], [-.92, -1.24], [.98, -2.54], [-.92, -2.74], [.98, -3.32], [-.6, -4.24], [.5, -4.1]], .84), spot(-.2, .84, 3.3, .5, 'idle', .55), spot(.08, .84, .3, -1.6, 'look', .7), spot(-.1, .84, -2.2, 2.6, 'talk', .8), spot(.05, .84, -2.9, -.5, 'listen', .8)],
  [spot(.55, .90 + .1, 5.55, 0, 'sit', 0, 'driver'), ...seats([[.82, 3.3, -1], [.82, 2.5, -1], [.82, 1.1, -1], [.82, -.4, -1], [.82, -1.7, -1], [.82, -2.6, -1], [.82, -4.3, -1], [-.82, 3.4, 1], [-.82, 2, 1], [-.82, -1.6, 1], [-.82, -2.4, 1], [-.82, -3.8, 1]], .90), spot(-.1, .90, 3.1, .5, 'idle', .55), spot(.05, .90, .2, -1.6, 'look', .7), spot(0, .90, -1.9, 2.6, 'talk', .8), spot(.05, .90, -2.8, -.4, 'listen', .8)]];
export class Crew {
  private at = new Map<Streetcar, (Guest | null)[]>(); shown = 0; reach = 80; most = 60; private tick = 0;
  constructor(ctx: Ctx, private sim: Sim, private line: Track) { if (ctx.quality === 'low') { this.reach = 40; this.most = 20; } else if (ctx.quality === 'mid') this.most = 40; }
  private clear(c: Streetcar, g: Guests) { for (const p of this.at.get(c) ?? []) if (p) { g.drop(p); this.shown--; } this.at.delete(c); }
  frame(dt: number, ctx: Ctx) {
    const g = (ctx as any).guests as Guests | undefined; if (!g?.ready) return; const e = ctx.camera.position; this.tick++; for (const c of this.sim.cars) {
      const d = hypot(c.x - e.x, c.z - e.z), had = this.at.get(c); if (d > this.reach + (had ? 14 : 0) || !c.live) { if (had) this.clear(c, g); continue; } const spots = SPOTS[c.type], list = had ?? new Array(spots.length).fill(null); if (!had) this.at.set(c, list);
      const sp = sin(c.pitch), cp = cos(c.pitch), still = c.state === STAND; for (let k = 0; k < spots.length; k++) {
        const s = spots[k], wanted = s.role === 'driver' || s.need < c.load; let p = list[k]; if (wanted && !p && this.shown < this.most && (!had || this.tick % 7 === 0 && (still || d > 45)) && (s.clip !== 'sit2' || g.has('sit2'))) { p = list[k] = g.take({ seed: c.id * 97 + k * 13 + (k ? c.trip * 31 + c.si * 7 : 0), role: s.role, clip: g.has(s.clip) ? s.clip : 'idle', x: c.x, y: c.y, z: c.z, yaw: c.yaw }); if (p) { this.shown++; p.fade = had ? 0 : 1; } } if (!p) continue;
        p.fade = wanted ? min(1, p.fade + dt / .6) : max(0, p.fade - dt / .6); if (!wanted && p.fade <= 0) { g.drop(p); this.shown--; list[k] = null; continue; }
        const a = c.cy * s.x + c.sy * (cp * s.z - sp * s.y), b = -c.sy * s.x + c.cy * (cp * s.z - sp * s.y); p.x = c.x + a; p.z = c.z + b; p.y = c.y + cp * s.y + sp * s.z; p.yaw = c.yaw + s.yaw;
      }
    }
  }
}
void abs;
