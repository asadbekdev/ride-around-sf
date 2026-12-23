/** Cars at the pumps. They are drawn by features/cars, as one more list of parked ones; without it the lanes stay empty. */
import type { Ctx } from '../../core/types'; import type { Solid } from '../../core/world'; import { KERB } from '../../core/tile'; import type { Here } from './index'; import { inside, type Station } from './places'; import { rnd } from './models';
/** Numbers a car, squares a side, as in features/cars/build.ts. */ const STRIDE = 10, SIDE = 4;
export interface Stand { s: Station; x: number; z: number; yaw: number; /** Island, side of it (1: right of its yaw), place along it of the pump. */ i: number; e: number; at: number; kind: number; len: number; wide: number; seed: number }
const kindsOf = import.meta.glob('../cars/kinds.ts'), buildOf = import.meta.glob('../cars/build.ts'), index = import.meta.glob('../cars/index.ts');
export class Cars {
  stands = new Map<Station, Stand[]>(); private K: any = null; private quat: any = null; private of: any = null; private lots = new Map<Station, { low: number; lot: any }>(); private wayside = new Map<string, number[]>(); private done = new WeakSet<object>(); private near: Solid[] = Array.from({ length: 24 }, () => ({ x: 0, z: 0, r: .92, kind: 'car' })); private used = 0; private tick = 0;
  constructor(private ctx: Ctx) { for (const k in kindsOf) kindsOf[k]().then((m: any) => { this.K = m; }, () => {}); for (const k in buildOf) buildOf[k]().then((m: any) => { this.quat = m.quat; }, () => {}); for (const k in index) index[k]().then((m: any) => { this.of = m.feature; }, () => {}); }
  /** Who stands where; the same every time. */
  private plan(s: Station): Stand[] {
    const K = this.K, all: Stand[] = [], corner = (x: number, z: number, yaw: number, l: number, w: number) => [[l, w], [l, -w], [-l, w], [-l, -w], [0, w], [0, -w]].map(([a, b]) => [x + Math.sin(yaw) * a + Math.cos(yaw) * b, z + Math.cos(yaw) * a - Math.sin(yaw) * b]);
    s.i.forEach(([x, z, yaw, hl, n, step], i) => { for (const e of [1, -1]) for (let k = 0; k < n; k++) {
      const seed = s.s * 13 + i * 97 + k * 11 + e, a = (k - (n - 1) / 2) * step; let kind = 0; for (let q = 0; q < 8; q++) { kind = K.atKerb(rnd(seed, 1 + q)); if (K.KINDS[kind].len < 5.1) break; } const b = K.KINDS[kind], side = .62 + .34 + rnd(seed, 20) * .16 + b.wide / 2, along = a + (rnd(seed, 21) - .5) * .8, turn = rnd(s.s, i * 2 + (e > 0 ? 1 : 0) + 300) < .5 ? 0 : Math.PI, X = x + Math.cos(yaw) * e * side + Math.sin(yaw) * along, Z = z - Math.sin(yaw) * e * side + Math.cos(yaw) * along;
      if (corner(X, Z, yaw, b.len / 2 + .3, b.wide / 2 + .3).some(([p, q]) => s.b.some(h => inside(h.p, p, q)) || s.i.some(o => { const u = (p - o[0]) * Math.sin(o[2]) + (q - o[1]) * Math.cos(o[2]), v = (p - o[0]) * Math.cos(o[2]) - (q - o[1]) * Math.sin(o[2]); return Math.abs(u) < o[3] && Math.abs(v) < .55; }))) continue; void hl; all.push({ s, x: X, z: Z, yaw: yaw + turn + (rnd(seed, 22) - .5) * .05, i, e, at: a, kind, len: b.len, wide: b.wide, seed });
    } }); all.sort((a, b) => rnd(a.seed, 9) - rnd(b.seed, 9)); const out: Stand[] = [], most = Math.min(3, 1 + Math.round(rnd(s.s, 8) + all.length / 8)); for (const c of all) if (out.length < most && !out.some(o => Math.hypot(o.x - c.x, o.z - c.z) < 5.3 && Math.abs((o.x - c.x) * Math.cos(c.yaw) - (o.z - c.z) * Math.sin(c.yaw)) < 2.3)) out.push(c); return out;
  }
  private set(h: Here, low: number) {
    const { s } = h, W = this.ctx.world, K = this.K, list = this.stands.get(s) ?? this.plan(s), n = list.length, cars = new Float32Array(n * STRIDE), runs = new Uint16Array(SIDE * SIDE * 2), balls = new Float32Array(SIDE * SIDE * 4); this.stands.set(s, list); runs[1] = n; for (let c = 1; c < SIDE * SIDE; c++) runs[c * 2] = n; const x0 = s.x - 128, z0 = s.z - 128;
    list.forEach((c, i) => {
      const b = K.KINDS[c.kind], sn = Math.sin(c.yaw), cs = Math.cos(c.yaw), x = s.x + c.x, z = s.z + c.z, g = (f: number, l: number) => W.height(x + sn * f + cs * l, z + cs * f - sn * l) + KERB, fl = g(b.front, b.track), fr = g(b.front, -b.track), rl = g(b.rear, b.track), rr = g(b.rear, -b.track), fy = (fl + fr - rl - rr) / 2 / (b.front - b.rear), ly = (fl + rl - fr - rr) / 4 / b.track, fn = 1 / Math.hypot(1, fy), F = [sn * fn, fy * fn, cs * fn]; let L = [cs, ly, -sn]; const d = L[0] * F[0] + L[1] * F[1] + L[2] * F[2]; L = L.map((v, k) => v - F[k] * d); const l = Math.hypot(L[0], L[1], L[2]); L = L.map(v => v / l); const U = [F[1] * L[2] - F[2] * L[1], F[2] * L[0] - F[0] * L[2], F[0] * L[1] - F[1] * L[0]], o = i * STRIDE;
      cars[o] = x - x0; cars[o + 1] = (fl + fr + rl + rr) / 4 - F[1] * (b.front + b.rear) / 2; cars[o + 2] = z - z0; this.quat(L, U, F, cars, o + 3); cars[o + 7] = K.colour(c.kind, rnd(c.seed, 2)) + Math.min(.998, rnd(c.seed, 3)); cars[o + 8] = (rnd(c.seed, 4) - .5) * .1; cars[o + 9] = c.kind; balls[0] += cars[o] / n; balls[1] += cars[o + 1] / n; balls[2] += cars[o + 2] / n;
    }); for (let i = 0; i < n; i++) balls[3] = Math.max(balls[3], Math.hypot(cars[i * STRIDE] - balls[0], cars[i * STRIDE + 1] - balls[1], cars[i * STRIDE + 2] - balls[2]) + 4); const lot = { x: x0, z: z0, p: { n, cars, runs, balls } }; if (n) this.of.fleet.lots.set(s, lot); this.lots.set(s, { low, lot });
  }
  gone(s: Station) { this.of?.fleet?.lots.delete(s); this.lots.delete(s); }
  /** Places at the kerb that must stay free, for each tile: x, z, way into the lot, half width. */
  ways(i: number, j: number, list: Station[]) { this.wayside.set(`${i}_${j}`, list.flatMap(s => s.w.flatMap(w => [s.x + w[0], s.z + w[1], w[2], w[3], w[4]]))); }
  /** Is a parked car in the way of those who want in? */
  private blocks(w: number[], x: number, z: number) { for (let k = 0; k < w.length; k += 5) { const dx = x - w[k], dz = z - w[k + 1], u = dx * w[k + 2] + dz * w[k + 3], v = Math.abs(dz * w[k + 2] - dx * w[k + 3]); if (u > -3.4 && u < 1 && v < w[k + 4] + 2.3) return true; } return false; }
  private clear() {
    for (const [key, lot] of this.of.fleet.lots) { if (!lot.p || typeof lot.x !== 'number' || this.done.has(lot.p) || stationKey(key)) continue; const id = `${Math.round(lot.x / 256)}_${Math.round(lot.z / 256)}`, w = this.wayside.get(id); if (!w?.length || !(this.ctx.world.slots.get(id) as any)?.near) continue; this.done.add(lot.p);
      const p = lot.p, c = p.cars as Float32Array; let to = 0; for (let q = 0; q < SIDE * SIDE; q++) { const from = p.runs[q * 2], n = p.runs[q * 2 + 1]; p.runs[q * 2] = to; for (let i = from; i < from + n; i++) { const o = i * STRIDE; if (this.blocks(w, lot.x + c[o], lot.z + c[o + 2])) continue; if (i !== to) c.copyWithin(to * STRIDE, o, o + STRIDE); to++; } p.runs[q * 2 + 1] = to - p.runs[q * 2]; } p.n = to;
      const n = (this.ctx.world.slots.get(id) as any).near; for (let k = 0; k < n.who.length; k++) if (n.who[k] >= 0 && n.fat[k] > 0 && this.blocks(w, (n.seg[k * 4] + n.seg[k * 4 + 2]) / 2, (n.seg[k * 4 + 1] + n.seg[k * 4 + 3]) / 2)) n.fat[k] = -99; }
  }
  frame(here: Map<Station, Here>) {
    if (this.tick++ % 20 || !this.K || !this.quat || !this.of?.fleet?.ready) return; this.clear(); for (const [s, h] of here) { const low = h.low.get(h.near)!; let sum = 0; for (let k = 0; k < low.length; k++) sum += low[k]; if (this.lots.get(s)?.low !== sum) this.set(h, sum); }
  }
  /** Three round bodies a car, only for those near the rider. */
  bump(x: number, z: number) {
    let n = 0; const M = this.ctx.world.moving; for (const s of this.lots.keys()) { if (Math.abs(s.x - x) > 60 || Math.abs(s.z - z) > 60) continue; for (const c of this.stands.get(s)!) { if (Math.hypot(s.x + c.x - x, s.z + c.z - z) > 14) continue; for (let k = -1; k <= 1 && n < this.near.length; k++) { const b = this.near[n++], d = k * (c.len / 2 - .92); b.x = s.x + c.x + Math.sin(c.yaw) * d; b.z = s.z + c.z + Math.cos(c.yaw) * d; } } }
    for (let k = 0; k < n; k++) M.add(this.near[k]); for (let k = n; k < this.used; k++) M.delete(this.near[k]); this.used = n;
  }
}
const stationKey = (k: any) => k && typeof k === 'object' && 'sign' in k;
