/** Moves the camera: smooth curves through a few points, always ending exactly in the rider's eyes. */
import { Euler, Quaternion, Vector3 } from 'three'; import type { Ctx } from '../../core/types';
/** t in seconds; yaw and pitch in radians, yaw 0 = north, clockwise. */
export interface Key { t: number; x: number; y: number; z: number; yaw: number; pitch: number }
type Pose = Omit<Key, 't'>; const N = ['x', 'y', 'z', 'yaw', 'pitch'] as const, TAU = Math.PI * 2;
export const near = (a: number, to: number) => a + Math.round((to - a) / TAU) * TAU;
/** Cubic spline through (t, v) with no jump in speed or acceleration; speeds at both ends given. */
class Curve {
  private m: Float64Array; constructor(private t: number[], private v: number[], a: number, b: number) {
    const n = t.length, d = new Float64Array(n), c = new Float64Array(n), r = new Float64Array(n); this.m = r; const h = (k: number) => t[k + 1] - t[k], s = (k: number) => (v[k + 1] - v[k]) / h(k);
    for (let k = 0; k < n; k++) { const lo = k ? h(k - 1) : 0, hi = k < n - 1 ? h(k) : 0, q = 2 * (lo + hi), e = 6 * ((k < n - 1 ? s(k) : b) - (k ? s(k - 1) : a)), w = q - lo * (k ? c[k - 1] : 0); c[k] = hi / w; d[k] = (e - lo * (k ? d[k - 1] : 0)) / w; }
    r[n - 1] = d[n - 1]; for (let k = n - 2; k >= 0; k--) r[k] = d[k] - c[k] * r[k + 1];
  }
  at(x: number) { const { t, v, m } = this, n = t.length; let k = 0; while (k < n - 2 && t[k + 1] < x) k++; const h = t[k + 1] - t[k], a = (t[k + 1] - x) / h, b = 1 - a; return a * v[k] + b * v[k + 1] + ((a * a * a - a) * m[k] + (b * b * b - b) * m[k + 1]) * h * h / 6; }
}
const F = new Vector3(), Q = new Quaternion(), R = new Quaternion(), E = new Euler(0, 0, 0, 'YXZ');
export function poseOf(ctx: Ctx): Pose { const c = ctx.camera; F.set(0, 0, -1).applyQuaternion(c.quaternion); return { x: c.position.x, y: c.position.y, z: c.position.z, yaw: Math.atan2(F.x, -F.z), pitch: Math.asin(Math.min(1, Math.max(-1, F.y))) }; }
export function setPose(ctx: Ctx, p: Pose, roll = 0) { const c = ctx.camera; c.position.set(p.x, p.y, p.z); c.up.set(0, 1, 0); c.quaternion.setFromEuler(E.set(p.pitch, -p.yaw, roll)); }
/** Where the rider's eyes would be right now; leaves the camera there. */
export function eyes(ctx: Ctx) { (ctx as any).eyes.frame(0, ctx); return poseOf(ctx); }
export interface Plan { /** Points on the way; the end is added by itself. Called again whenever the landing place moves, so that points may hang on it. */ keys: (end: Pose, start: Pose) => Key[]; total: number; /** Speed at the start, m/s. */ v0?: [number, number, number]; /** Slows down before this second until ready() says the ground is there; rest: seconds that is likely to take, so that it glides on evenly until then instead of standing in the air. */ gate?: number; ready?: () => boolean; rest?: () => number; /** So many times faster once ready() is true, until shortly before the end: for a flight that was only to fill the time. */ haste?: number; /** Seconds over which it eases into motion. */ ease?: number; done: () => void; end?: () => Pose }
export class Flight {
  t = 0; rate = 1; over = false; private end: Pose | null = null; private start: Pose; private roll = 0; private yaw = 0; private pace = 0; private real = new Quaternion(); private ok = 0;
  constructor(private ctx: Ctx, private plan: Plan) { this.start = poseOf(ctx); this.pace = plan.ease ? 0 : 1; }
  frame(dt: number) {
    if (this.over) return; const { ctx, plan } = this, T = plan.total; dt = Math.min(dt, .1); const e = plan.end ? plan.end() : eyes(ctx); this.real.copy(ctx.camera.quaternion);
    if (!this.end) this.end = { ...e }; else { const k = this.t > T - .8 ? 1 : 1 - Math.exp(-dt * 3.2); e.yaw = near(e.yaw, this.end.yaw); for (const n of N) this.end[n] += (e[n] - this.end[n]) * k; }
    if (plan.gate !== undefined && plan.ready) { this.ok = plan.ready() ? this.ok + dt : 0; const left = plan.gate - this.t, want = this.ok > .12 || left < 0 ? this.ok > .12 && T - this.t > 1.8 ? plan.haste ?? 1 : 1 : Math.min(1, Math.max(.03, left / Math.max(1.8, plan.rest?.() ?? 0))); this.rate += (want - this.rate) * (1 - Math.exp(-dt * (want < this.rate ? 6 : 1.6))); }
    if (this.pace < 1) this.pace = Math.min(1, this.pace + dt / (plan.ease ?? 1)); const p = this.pace; this.t = Math.min(T, this.t + dt * this.rate * p * p * (3 - 2 * p)); if (this.t >= T - 1e-4) { this.over = true; if (!plan.end) eyes(ctx); else setPose(ctx, plan.end()); plan.done(); return; }
    const keys = [{ t: 0, ...this.start }, ...plan.keys(this.end, this.start), { t: T, ...this.end }]; for (let k = 1; k < keys.length; k++) keys[k].yaw = near(keys[k].yaw, keys[k - 1].yaw);
    const ts = keys.map(k => k.t), v = plan.v0 ?? [0, 0, 0], o = {} as Pose; N.forEach((n, k) => { o[n] = new Curve(ts, keys.map(q => q[n]), v[k] ?? 0, 0).at(this.t); });
    // leans into its turns like a bird, and is level again well before the ground
    const turn = dt > 0 ? (o.yaw - (this.yaw || o.yaw)) / dt : 0; this.yaw = o.yaw; const fade = Math.min(1, Math.max(0, (T - 1.6 - this.t) / 3)), want = Math.max(-.2, Math.min(.2, -turn * .34)) * fade; this.roll += (want - this.roll) * (1 - Math.exp(-dt * 2.4)); setPose(ctx, o, this.roll);
    const s = (this.t - (T - .5)) / .5; if (s > 0 && !plan.end) { R.copy(ctx.camera.quaternion); ctx.camera.quaternion.copy(Q.copy(R).slerp(this.real, s * s * (3 - 2 * s))); }     // the last bit of the rider's own tilt of the head
  }
}
/** Roofs and hills in 16 m squares, from the light copy of the city: so that no flight goes through a tower. */
export class Roofs {
  private g = new Float32Array(960 * 928); constructor(ctx: Ctx) {
    const a = ctx.far.a, g = this.g; for (let j = 0; j < 928; j += 2) for (let i = 0; i < 960; i += 2) { const q = ctx.world.height(i * 16 - 7680 + 16, j * 16 - 7168 + 16), k = j * 960 + i; g[k] = g[k + 1] = g[k + 960] = g[k + 961] = q; }
    for (let n = 0; n < a.x.length; n++) { const x = a.x[n] / 4, z = a.z[n] / 4, top = (a.y[n] + a.h[n]) / 10, r = Math.min(40, Math.max(a.w[n], a.d[n]) / 20); for (let i = Math.floor((x - r + 7680) / 16); i <= Math.floor((x + r + 7680) / 16); i++) for (let j = Math.floor((z - r + 7168) / 16); j <= Math.floor((z + r + 7168) / 16); j++) if (i >= 0 && j >= 0 && i < 960 && j < 928) { const k = j * 960 + i; if (g[k] < top) g[k] = top; } }
  }
  at(x: number, z: number) { const i = Math.floor((x + 7680) / 16), j = Math.floor((z + 7168) / 16); return i < 0 || j < 0 || i >= 960 || j >= 928 ? 0 : this.g[j * 960 + i]; }
  /** Highest thing under a straight line, with a little room to both sides. */
  over(ax: number, az: number, bx: number, bz: number) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / 14) + 1; let m = 0; for (let k = 0; k <= n; k++) { const x = ax + (bx - ax) * k / n, z = az + (bz - az) * k / n; m = Math.max(m, this.at(x, z), this.at(x + 14, z), this.at(x - 14, z), this.at(x, z + 14), this.at(x, z - 14)); } return m; }
}
