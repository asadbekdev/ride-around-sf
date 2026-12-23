/** Keeps the scooter on the bridge. Every barrier, railing, ramp wall and column is a line or a circle in a grid; each physics step the few next to the rider become round bodies in ctx.world.moving.
 *  Also the floors that graph.deck() does not know (pavements, foot bridges, the walks round the towers), for ctx.world.floors if the core has that. */
import type { Ctx } from '../../core/types'; import { GG, LOOP, local, loop, type Station } from './gg';
const G = 8, key = (i: number, j: number) => (i + 4096) * 8192 + j + 4096, AWAY = 1e7;
function grid(n: number, box: (k: number, put: (x: number, z: number) => void) => void) { const m = new Map<number, number[]>(); for (let k = 0; k < n; k++) box(k, (x, z) => { const c = key(Math.floor(x / G), Math.floor(z / G)), l = m.get(c); if (!l) m.set(c, [k]); else if (l[l.length - 1] !== k) l.push(k); }); return m; }
const run = (a: Float32Array, o: number, put: (x: number, z: number) => void, pad = 0) => { const l = Math.hypot(a[o + 2] - a[o], a[o + 3] - a[o + 1]), n = Math.ceil(l / 3) + 1; for (let s = 0; s <= n; s++) { const x = a[o] + (a[o + 2] - a[o]) * s / n, z = a[o + 1] + (a[o + 3] - a[o + 1]) * s / n; put(x, z); if (pad) { put(x - pad, z - pad); put(x + pad, z - pad); put(x - pad, z + pad); put(x + pad, z + pad); } } };
export class Guard {
  private rail: Map<number, number[]>; private post: Map<number, number[]>; private walk: Map<number, number[]>; private body = Array.from({ length: 5 }, () => ({ x: AWAY, z: AWAY, r: 1, kind: 'rail', y: 0, d: 0 })); private paved = new Set<number>(); on = true;
  constructor(private R: Float32Array, private P: Float32Array, private F: Float32Array, private st: Station[] | null, private ctx: Ctx, lift: number) {
    this.rail = grid(R.length / 7, (k, put) => run(R, k * 7, put)); this.post = grid(P.length / 5, (k, put) => { for (const a of [-1, 1]) for (const b of [-1, 1]) put(P[k * 5] + a * 3, P[k * 5 + 1] + b * 3); }); this.walk = grid(F.length / 7, (k, put) => run(F, k * 7, put, 2)); for (const b of this.body) ctx.world.moving.add(b as any);
    for (const e of ctx.graph.edges) if (e.bridge && e.walk >= .8 && e.cls !== 'busway' && e.cls !== 'trunk' && !e.cls.startsWith('motorway') && e.name !== 'Golden Gate Bridge') for (let k = 0; k < e.at.length - 1; k++) run(e.pts, k * 2, (x, z) => { for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) this.paved.add(key(Math.floor(x / G) + i, Math.floor(z / G) + j)); });
    const floors = (ctx.world as any).floors as ((x: number, z: number, y: number) => number | null)[] | undefined; floors?.push((x, z, y) => this.floor(x, z, y, lift));
  }
  /** Before each step: put bodies behind the barriers that the front wheel is about to reach. */
  step() {
    const r = this.ctx.ride, B = this.body, px = r.x + Math.sin(r.yaw) * .42, pz = r.z - Math.cos(r.yaw) * .42, i0 = Math.floor(px / G), j0 = Math.floor(pz / G); let n = 0; if (this.on) for (let i = i0 - 1; i <= i0 + 1; i++) for (let j = j0 - 1; j <= j0 + 1; j++) {
      const c = key(i, j), l = this.rail.get(c), R = this.R; if (l) for (const k of l) {
        const o = k * 7, ax = R[o], az = R[o + 1], dx = R[o + 2] - ax, dz = R[o + 3] - az, L = dx * dx + dz * dz || 1, t = Math.min(1, Math.max(0, ((px - ax) * dx + (pz - az) * dz) / L)), cx = ax + dx * t, cz = az + dz * t, d = Math.hypot(px - cx, pz - cz); if (d > 1.6) continue; const y = R[o + 4] + (R[o + 5] - R[o + 4]) * t; if (r.y > y + 1.1 || r.y < y - R[o + 6]) continue;
        let nx: number, nz: number; if (t > 0 && t < 1 || d < .02) { const l = Math.sqrt(L), s = (r.x - ax) * -dz + (r.z - az) * dx > 0 ? 1 : -1; nx = dz / l * s; nz = -dx / l * s; } else { nx = (cx - px) / d; nz = (cz - pz) / d; }
        n = this.place(n, cx + nx * 1.5, cz + nz * 1.5, 1.5, d);
      }
      const q = this.post.get(c), P = this.P; if (q) for (const k of q) { const o = k * 5, d = Math.hypot(px - P[o], pz - P[o + 1]) - P[o + 2]; if (d < 1.2 && r.y > P[o + 3] - 1.5 && r.y < P[o + 4]) n = this.place(n, P[o], P[o + 1], P[o + 2], d); }
    }
    for (let k = n; k < B.length; k++) B[k].x = AWAY; 
  }
  /** Keeps the nearest few. */
  private place(n: number, x: number, z: number, r: number, d: number) { const B = this.body; let k = n; for (let q = 0; q < n; q++) if (Math.abs(B[q].x - x) < .01 && Math.abs(B[q].z - z) < .01) return n; if (n === B.length) { k = 0; for (let q = 1; q < n; q++) if (B[q].d > B[k].d) k = q; if (B[k].d <= d) return n; } const b = B[k]; b.x = x; b.z = z; b.r = r; b.d = d; b.y = this.ctx.ride.y; return Math.min(n + 1, B.length); }
  private near = 0;
  /** Does the roadway of another deck or street run through the pavement of deck k here, at about that height? Then there is no pavement (roads.ts draws none either). */
  private road(x: number, z: number, h: number, k: number) { const g = this.ctx.graph; for (const j of g.around(x, z)) { const e = g.edges[j]; if (j === k || e.tunnel) continue; const s = g.nearest(x, z, 20, q => q === e); if (s && s.s > .01 && s.s < e.len - .01 && (s.side > 0 ? s.side < e.wr : -s.side < e.wl) && Math.abs((e.bridge ? (g as any).level(e, s.s) : this.ctx.world.height(x, z)) - h) < 3) return true; } return false; }
  /** Height of a floor of ours at a place, for a wheel at height y; null where there is none. */
  floor(x: number, z: number, y: number, lift: number): number | null {
    let best: number | null = null; const c = key(Math.floor(x / G), Math.floor(z / G)), l = this.walk.get(c), F = this.F; if (l) for (const k of l) { const o = k * 7, dx = F[o + 2] - F[o], dz = F[o + 3] - F[o + 1], L = dx * dx + dz * dz || 1, t = ((x - F[o]) * dx + (z - F[o + 1]) * dz) / L; if (t < -.02 || t > 1.02 || Math.abs((x - F[o]) * dz - (z - F[o + 1]) * dx) > F[o + 6] * Math.sqrt(L)) continue; const h = F[o + 4] + (F[o + 5] - F[o + 4]) * t; if (h < y + .8 && h > (best ?? -1e9)) best = h; }
    if (this.paved.has(c)) { const G2 = this.ctx.graph as any; for (const k of this.ctx.graph.around(x, z)) { const e = this.ctx.graph.edges[k]; if (!e.bridge || e.walk < .8 || e.cls.startsWith('motorway')) continue; const s = this.ctx.graph.nearest(x, z, 20, q => q === e); if (!s || s.s < .01 || s.s > e.len - .01) continue; const v = s.side > 0 ? s.side - e.wr : -s.side - e.wl; if (v < 0 || v > e.walk + .4) continue; const h = (G2.level ? G2.level(e, s.s) : e.ya + (e.yb - e.ya) * s.s / e.len) + lift; if (h < y + .8 && h > (best ?? -1e9) && !this.road(x, z, h, k)) best = h; } }
    const S = this.st; if (S && Math.abs(x + 3580) < 320 && z < -4100 && z > -6980) {
      const [a, b] = local(x, z); let k = Math.min(this.near, S.length - 2), d = 1e9; if (Math.hypot(S[k].x - a, S[k].z - b) > 40) { k = 0; for (let q = 0; q < S.length - 1; q++) { const e = Math.hypot(S[q].x - a, S[q].z - b); if (e < d) { d = e; k = q; } } } for (let q = 0; q < 12; q++) { const p = S[k], e = S[k + 1], dx = e.x - p.x, dz = e.z - p.z, t = ((a - p.x) * dx + (b - p.z) * dz) / (dx * dx + dz * dz); if (t < 0 && k > 0) k--; else if (t > 1 && k < S.length - 2) k++; else break; }
      this.near = k; const p = S[k], e = S[k + 1], dx = e.x - p.x, dz = e.z - p.z, L = Math.hypot(dx, dz), t = ((a - p.x) * dx + (b - p.z) * dz) / (L * L), v = ((b - p.z) * dx - (a - p.x) * dz) / L, w = Math.abs(v), u = p.u + (e.u - p.u) * t, T = Math.abs(u) < Math.abs(u - GG.main) ? u : u - GG.main;
      if (t >= -.01 && t <= 1.01 && w > GG.road - .5 && (w < GG.walk + .2 || Math.abs(T) < LOOP.half && w < edge(Math.abs(T)))) { const h = v < 0 ? p.yw + (e.yw - p.yw) * t : p.ye + (e.ye - p.ye) * t; if (h < y + .8 && h > (best ?? -1e9)) best = h; }
    }
    return best;
  }
}
const O = loop(0); /** Outer rail beside a tower at t metres from its middle. */ function edge(t: number) { for (let k = 0; k < 3; k++) { const [x0, z0] = O[k], [x1, z1] = O[k + 1]; if (t <= z0 && t >= z1) return x0 + (x1 - x0) * (z0 - t) / (z0 - z1) + .2; } return LOOP.out + .2; }
