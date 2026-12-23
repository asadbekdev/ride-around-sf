/** White vans and pickups without any lettering, in free spaces at the kerb: they join the parked cars of features/cars, which draws them. Without that feature there are none. */
import type { Ctx } from '../../core/types'; import type { TileData } from '../../core/tile'; import { rnd } from '../../core/shapes';
const mods = import.meta.glob(['../cars/index.ts', '../cars/build.ts', '../cars/kinds.ts']) as Record<string, () => Promise<any>>;
export class Vans {
  private lots = new Map<string, any>(); private fleet: any = null; private quat: any = null; private K: any[] = []; count = 0;
  constructor(private ctx: Ctx) { const f = (n: string) => mods[`../cars/${n}.ts`]?.(); Promise.all([f('index'), f('build'), f('kinds')]).then(([a, b, c]) => { if (!a || !b || !c) return; this.quat = b.quat; this.K = c.KINDS; (this as any).car = a.feature; }).catch(() => {}); }
  /** Called now and then: the cars may come later than the sites. */
  look() { const fleet = this.fleet ??= (this as any).car?.fleet; if (!fleet) return; for (const [key, l] of this.lots) if (!l.p) { l.p = this.park(l.data, l.list); fleet.lots.set(l, l); this.ctx.world.solid({ i: l.data.i, j: l.data.j }, 'sites vans', l.walls); void key; this.count += l.p.n; } }
  add(key: string, L: Float32Array, data: TileData) { if (!L.length) return; this.remove(key); this.lots.set(key, { x: data.x0, z: data.z0, p: null, data, list: L, walls: null }); }
  remove(key: string) { const l = this.lots.get(key); if (!l) return; this.fleet?.lots.delete(l); if (l.p) this.count -= l.p.n; this.lots.delete(key); }
  private park(t: TileData, L: Float32Array) {
    const n = Math.min(16, L.length / 4), cars = new Float32Array(n * 10), runs = new Uint16Array(32), balls = new Float32Array(64), walls: number[] = [], l = this.lots.get(`${t.i}_${t.j}`), van = this.K.findIndex(k => k.id === 'van'), pick = this.K.findIndex(k => k.id === 'pickup');
    for (let i = 0; i < n; i++) { const [x, z, yaw, seed] = L.subarray(i * 4, i * 4 + 4), kind = rnd(seed, 3) < .68 || pick < 0 ? van : pick, K = this.K[kind], s = Math.sin(yaw), c = Math.cos(yaw), h = (f: number, w: number) => t.height(x + s * f + c * w, z + c * f - s * w), a = h(K.front, K.track), b = h(K.front, -K.track), d = h(K.rear, K.track), e = h(K.rear, -K.track), fy = (a + b - d - e) / 2 / (K.front - K.rear), ly = (a + d - b - e) / 4 / K.track, q = 1 / Math.hypot(1, fy), F = [s * q, fy * q, c * q]; let W = [c, ly, -s]; const m = W[0] * F[0] + W[1] * F[1] + W[2] * F[2]; W = W.map((v, k) => v - F[k] * m); const r = Math.hypot(W[0], W[1], W[2]); W = W.map(v => v / r); const U = [F[1] * W[2] - F[2] * W[1], F[2] * W[0] - F[0] * W[2], F[0] * W[1] - F[1] * W[0]], o = i * 10;
      cars[o] = x - t.x0; cars[o + 1] = (a + b + d + e) / 4 - F[1] * (K.front + K.rear) / 2; cars[o + 2] = z - t.z0; this.quat(W, U, F, cars, o + 3); cars[o + 7] = .35 + rnd(seed, 4) * .6; cars[o + 8] = 0; cars[o + 9] = kind; runs[i * 2] = i; runs[i * 2 + 1] = 1; balls.set([cars[o], cars[o + 1], cars[o + 2], 4], i * 4);
      const w = .88, u = K.len / 2 - .1; for (const [p0, p1, p2, p3] of [[-w, u, w, u], [w, u, w, -u], [w, -u, -w, -u], [-w, -u, -w, u]]) walls.push(cars[o] + p0 * c + p1 * s, cars[o + 2] - p0 * s + p1 * c, cars[o] + p2 * c + p3 * s, cars[o + 2] - p2 * s + p3 * c, .02); } l.walls = new Float32Array(walls); return { n, cars, runs, balls };
  }
}
