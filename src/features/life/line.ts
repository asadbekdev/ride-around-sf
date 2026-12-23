/** The line at a free kitchen: people wait along the wall, move up when somebody has been served, take their meal at the table and go off along the street; others come and join at the end. */
import { rnd } from '../../core/shapes'; import { hypot, nearest, on, P, type Scene, type Way } from './places'; import { eating, guestOf, hungry } from './layout'; import { go, toward, type Foot, type Kit, type Person } from './kit';
interface One extends Foot { g: Person | null; seed: number; /** wait: in the line; come: on the way to it; meal, drink: at the table; leave. */ state: 'wait' | 'come' | 'meal' | 'drink' | 'leave'; step: number; next: number; until: number; s: number; k: number; slow: number; gone: boolean; hello: number }
const { max, min, sin, cos, PI, sign } = Math, WAIT = ['idle', 'look', 'idle2', 'text', 'listen', 'idle', 'talk', 'look', 'call'];
export const waysNear: { list: Way[] } = { list: [] };
export class Line {
  private all: One[] = []; private row: One[] = []; private spots: Way; private serve = 0; private seed = 0; private way: Way | null = null; private s0 = 0; private sEnd = 0; private g: number; private join = 0; private sn: number; private cs: number; private first = true; room = 0;
  constructor(private scene: Scene, private kit: Kit, private most: number) {
    this.spots = scene.way!; this.g = scene.flag ? -1 : 1; this.sn = sin(scene.yaw); this.cs = cos(scene.yaw); let best = 9; const x = scene.x + this.sn * 2.2, z = scene.z + this.cs * 2.2; for (const w of waysNear.list) { if (w.closed === 2 || Math.abs(w.x[0] - x) > 400 || Math.abs(w.z[0] - z) > 400) continue; const s = nearest(w, x, z); if (P.wide < best) { best = P.wide; this.way = w; this.s0 = s; } }
    const e = this.spots, n = e.n - 1; if (this.way) this.sEnd = nearest(this.way, e.x[n], e.z[n]); this.room = this.wanted(); for (let k = 0; k < this.room; k++) this.add(k, true); this.serve = kit.ctx.time + 3;
  }
  private wanted() { return min(this.spots.n, this.most, Math.round(this.spots.n * hungry(this.kit.ctx.hour ?? 12))); }
  private at(X: number, Z: number, o: Foot | null = null) { G.x = this.scene.x + X * this.cs + Z * this.sn; G.z = this.scene.z - X * this.sn + Z * this.cs; if (o) { o.x = G.x; o.z = G.z; } return G; }
  /** Which way one looks who waits at a place: at the back of the one in front. */
  private ahead(k: number) { const w = this.spots; return k ? Math.atan2(w.x[k - 1] - w.x[k], w.z[k - 1] - w.z[k]) : Math.atan2(w.x[0] - w.x[1], w.z[0] - w.z[1]); }
  private add(k: number, there: boolean) { const seed = this.scene.seed * 977 + 13 + this.seed++ * 6101, o: One = { g: null, seed, x: this.spots.x[k], z: this.spots.z[k], yaw: this.ahead(k) + (rnd(seed, 8) - .5) * .5, state: there ? 'wait' : 'come', step: 0, next: this.kit.ctx.time + rnd(seed, 9) * 8, until: 0, s: 0, k: 0, slow: .8 + rnd(seed, 6) * .25, gone: false, hello: 0 }; this.all.push(o); this.row.push(o); return o; }
  update(leaving: boolean): boolean {
    const { kit } = this, now = kit.ctx.time, dt = kit.dt, step = dt / .6, open = eating(kit.ctx.hour ?? 12); let any = false;
    for (let k = this.all.length - 1; k >= 0; k--) {
      const o = this.all[k]; if (!o.g) { if (leaving || o.gone) { this.all.splice(k, 1); const q = this.row.indexOf(o); if (q >= 0) this.row.splice(q, 1); continue; } if (o.state === 'come' && !kit.hidden(o.x, o.z)) continue; o.g = kit.take(o.seed, guestOf(o.seed), o.state === 'come' ? 'walk' : 'idle', o.x, o.z, o.yaw, 0, this.all); if (!o.g) continue; }
      const g = o.g, away = leaving || o.gone; g.fade = max(0, min(1, g.fade + (away ? -step : step))); if (g.fade > 0) any = true; else if (away) { kit.drop(g); o.g = null; continue; } if (away && g.fade < .4) continue; this.move(o, now);
    }
    if (leaving) return any; const N = this.wanted();
    // the next one goes to the table when the place in front of it is free
    const head = this.row[0]; if (open && head?.g && head.state === 'wait' && now > this.serve && !this.all.some(o => o.state === 'meal')) { this.serve = now + 6.5 + rnd(this.seed, 3) * 4; head.state = 'meal'; head.step = 0; head.until = 0; this.row.shift(); }
    // the line is as long as the hour says: others come round the corner, and by and by it gets shorter
    if (this.row.length < N && now > this.join) { this.join = now + 2.5 + rnd(this.seed, 4) * 5; const o = this.add(min(this.spots.n - 1, this.row.length), false), w = this.way; if (w) { const dir = this.off(), l = 26 + rnd(o.seed, 5) * 22; o.s = this.sEnd + dir * l; on(w, o.s); o.k = P.k; o.x = P.x; o.z = P.z; } if (!kit.hidden(o.x, o.z)) { this.all.pop(); this.row.pop(); } }
    else if (this.row.length > N + 2 && now > this.join) { this.join = now + 4; const o = this.row.pop()!; o.state = 'leave'; o.step = 9; }
    this.room = max(N, this.all.length); this.first = false; return any;
  }
  /** The way along the ring that leads away from the table, beyond the end of the line: +1 or -1. */
  private off() { const w = this.way!; let d = this.sEnd - this.s0; if (w.closed === 1 && Math.abs(d) > w.len / 2) d -= sign(d) * w.len; return sign(d) || 1; }
  private move(o: One, now: number) {
    const { kit } = this, g = o.g!, e = this.spots, dt = kit.dt; if (o.state === 'come') { // along the pavement, then to the end of the line
      const w = this.way, i = min(e.n - 1, this.row.indexOf(o)); if (w && o.step === 0) { const dir = this.off(), left = (o.s - this.sEnd) * dir; if (left < 1) o.step = 1; else { const v = kit.speed(g, 'walk') * o.slow; o.s -= dir * v * dt; on(w, o.s, o.k); o.k = P.k; kit.play(g, 'walk'); o.x += (P.x - o.x) * min(1, dt * 6); o.z += (P.z - o.z) * min(1, dt * 6); o.yaw = toward(o.yaw, P.yaw + (dir > 0 ? PI : 0), 4 * dt); g.x = o.x; g.z = o.z; g.yaw = o.yaw; g.y = kit.floor(o.x, o.z); } }
      else if (go(kit, o, e.x[max(0, i)], e.z[max(0, i)], 'walk', o.slow)) { o.state = 'wait'; o.next = now; } return;
    }
    if (o.state === 'wait') { const i = this.row.indexOf(o); if (i < 0) return; const k = min(e.n - 1, i), d = hypot(e.x[k] - o.x, e.z[k] - o.z); if (d > .3 && !o.until) o.until = now + .3 + i * .22 + rnd(o.seed, i) * .5; if (o.until && now > o.until) { if (go(kit, o, e.x[k], e.z[k], 'walk', .62)) { o.until = 0; o.next = now; } return; }
      o.yaw = toward(o.yaw, this.ahead(k) + (rnd(o.seed, 8) - .5) * .5 + o.hello, 1.5 * dt); g.yaw = o.yaw; if (now > o.next) { const c = ++o.step, a = WAIT[Math.floor(rnd(o.seed, 30 + c) * WAIT.length)]; o.hello = (a === 'talk' || a === 'listen') && i ? (rnd(o.seed, 40 + c) < .5 ? PI * .8 : 0) : 0; if (o.hello) o.hello *= this.g; kit.play(g, a, .5); o.next = now + 5 + rnd(o.seed, 50 + c) * 9; } return; }
    if (o.state === 'meal' || o.state === 'drink') { const drink = o.state === 'drink'; if (o.step === 0 && !drink) { this.at(this.g * .35, 1.55); if (go(kit, o, G.x, G.z, 'walk', .8)) o.step = 1; return; } if (o.step <= 1) { this.at(this.g * (drink ? -2.66 : -1), 1.6); if (go(kit, o, G.x, G.z, 'walk', .8)) { o.step = 2; o.until = now + 3.4; } return; }
      o.yaw = toward(o.yaw, this.scene.yaw + PI, 4 * dt); g.yaw = o.yaw; kit.play(g, 'take', .3); if (now > o.until) { o.step = 1; o.until = 0; if (drink) { o.state = 'leave'; o.step = 0; } else o.state = 'drink'; } return; }
    // off along the street
    const w = this.way; if (!w) { o.gone = kit.hidden(o.x, o.z); return; } if (o.step === 0 || o.step === 9) { const late = o.step === 9; this.at(this.g * -3.7, 1.9); if (late || go(kit, o, G.x, G.z, 'walk', .9)) { o.s = nearest(w, o.x, o.z); o.k = P.k; o.step = 1; o.until = now + 60; } return; }
    const dir = -this.off(), v = kit.speed(g, 'walk') * o.slow; o.s += dir * v * dt; kit.play(g, 'walk'); on(w, o.s, o.k); o.k = P.k; o.x += (P.x - o.x) * min(1, dt * 2.5); o.z += (P.z - o.z) * min(1, dt * 2.5); o.yaw = toward(o.yaw, P.yaw + (dir < 0 ? PI : 0), 4 * dt); g.x = o.x; g.z = o.z; g.yaw = o.yaw; g.y = kit.floor(o.x, o.z); if (hypot(o.x - this.scene.x, o.z - this.scene.z) > 22 && kit.hidden(o.x, o.z)) o.gone = true;
  }
  end() { for (const o of this.all) if (o.g) this.kit.drop(o.g); this.all.length = this.row.length = 0; }
}
const G = { x: 0, z: 0 };
