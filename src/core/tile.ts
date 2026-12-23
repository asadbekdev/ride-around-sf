/** One 256 m square of the city as the workers and the page see it. No three.js in here. */
import type { Packed } from './pack';
export const T = 256, CELL = 4, N = 64, KERB = 0.14;
export const ROAD = 0, WALK = 1, YARD = 2, GRASS = 3, PATH = 4, SAND = 5, WOOD = 6, PITCH = 7, PLAZA = 8, SERVICE = 9, WATER = 10, MIXED = 255;
/** How far a kind of ground stands above the height grid: everything but the road is up on the kerb. */
export const lift = (cls: number) => cls === ROAD ? 0 : cls === WATER ? -0.35 : KERB;
export class TileData {
  readonly x0: number; readonly z0: number; readonly h: Float32Array; meta: any; a: Record<string, any>;
  constructor(public i: number, public j: number, p: Packed) {
    this.x0 = i * T; this.z0 = j * T; this.meta = p.meta; this.a = p.a;
    const d = p.a.h as Int16Array, h = this.h = new Float32Array(67 * 67); let row = 0;       // 67 x 67: one cell of margin all round
    for (let r = 0; r < 67; r++) { let v = 0; for (let c = 0; c < 67; c++) { const q = d[r * 67 + c]; if (c === 0) { row = r === 0 ? q : row + q; v = row; } else v += q; h[r * 67 + c] = v / 100; } }
  }
  /** Bare height of the land at a place in world metres (inside this tile, or up to 4 m outside). */
  height(x: number, z: number): number {
    const u = Math.min(Math.max((x - this.x0) / CELL + 1, 0), 65.999), v = Math.min(Math.max((z - this.z0) / CELL + 1, 0), 65.999), c = u | 0, r = v | 0, f = u - c, g = v - r, k = r * 67 + c, h = this.h;
    return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + 67] * (1 - f) + h[k + 68] * f) * g;
  }
  normal(x: number, z: number, out: number[] | Float32Array = [0, 1, 0], o = 0) {
    const e = 3, a = this.height(x - e, z) - this.height(x + e, z), b = this.height(x, z - e) - this.height(x, z + e), l = Math.hypot(a, 2 * e, b); out[o] = a / l; out[o + 1] = 2 * e / l; out[o + 2] = b / l; return out;
  }
  /** Ramps in the kerb, seven numbers each, metres from the corner: x z, the way into the pavement nx nz, half width, depth, width of the flared sides. The ground feature brings them. */
  ramps?: Float32Array | null; private rcell?: Map<number, number[]>;
  /** How far the pavement comes down at a place because of a ramp (0 .. .124 m). The same shape as `dropAt` in features/ground/build.ts. */
  drop(x: number, z: number): number { const R = this.ramps; if (!R) return 0; if (!this.rcell) { this.rcell = new Map(); for (let k = 0; k < R.length; k += 7) { const r = R[k + 4] + R[k + 5] + .4; for (let c = Math.floor((R[k] - r) / CELL); c <= Math.floor((R[k] + r) / CELL); c++) for (let w = Math.floor((R[k + 1] - r) / CELL); w <= Math.floor((R[k + 1] + r) / CELL); w++) { const q = w * 128 + c, l = this.rcell.get(q); l ? l.push(k) : this.rcell.set(q, [k]); } } }
    const lx = x - this.x0, lz = z - this.z0, l = this.rcell.get(Math.floor(lz / CELL) * 128 + Math.floor(lx / CELL)); if (!l) return 0; let m = 0; for (const k of l) { const ex = lx - R[k], ez = lz - R[k + 1], u = ex * R[k + 2] + ez * R[k + 3], v = Math.abs(ez * R[k + 2] - ex * R[k + 3]), f = 1 - Math.max(0, u) / R[k + 5] - Math.max(0, v - R[k + 4]) / R[k + 6] - Math.max(0, -.3 - u) / .5; if (f > m) m = f; } return Math.min(m, 1) * (KERB - .016); }
  private tri?: Map<number, number[]>;
  /** What the ground is made of at a place (one of ROAD, WALK, ...; MIXED never comes back). */
  surface(x: number, z: number): number {
    const lx = x - this.x0, lz = z - this.z0, c = Math.min(Math.max(lx / CELL | 0, 0), 63), r = Math.min(Math.max(lz / CELL | 0, 0), 63), v = this.a.cell[r * N + c]; if (v !== MIXED) return v;
    const p = this.a.gp as Uint16Array, ix = this.a.gi, q = T / 65535;
    if (!this.tri) {       // which triangles lie in which mixed cell
      this.tri = new Map();
      for (const [cls, s, n] of this.meta.groups) for (let k = s; k < s + n; k += 3) { const a = ix[k] * 2, b = ix[k + 1] * 2, d = ix[k + 2] * 2, cc = Math.min((p[a] + p[b] + p[d]) / 3 * q / CELL | 0, 63), rr = Math.min((p[a + 1] + p[b + 1] + p[d + 1]) / 3 * q / CELL | 0, 63), key = rr * N + cc; let l = this.tri.get(key); if (!l) this.tri.set(key, l = []); l.push(k, cls); }
    }
    const l = this.tri.get(r * N + c); if (!l) return WATER; const X = lx / q, Z = lz / q; let best = WATER;
    for (let m = 0; m < l.length; m += 2) {
      const k = l[m], a = ix[k] * 2, b = ix[k + 1] * 2, d = ix[k + 2] * 2, s1 = (p[b] - p[a]) * (Z - p[a + 1]) - (p[b + 1] - p[a + 1]) * (X - p[a]), s2 = (p[d] - p[b]) * (Z - p[b + 1]) - (p[d + 1] - p[b + 1]) * (X - p[b]), s3 = (p[a] - p[d]) * (Z - p[d + 1]) - (p[a + 1] - p[d + 1]) * (X - p[d]);
      if ((s1 >= -200 && s2 >= -200 && s3 >= -200) || (s1 <= 200 && s2 <= 200 && s3 <= 200)) { best = l[m + 1]; if (best === ROAD) return best; }
    }
    if (best !== WATER) return best;
    // the pieces are rounded to 4 mm, so there are hairline gaps between them: a place in one belongs to the piece next to it, not to the bay
    let gap = .15 / q; for (let m = 0; m < l.length; m += 2) { const k = l[m]; let far = 1e9, near = -1e9; for (let e = 0; e < 3; e++) { const a = ix[k + e] * 2, b = ix[k + (e + 1) % 3] * 2, dx = p[b] - p[a], dz = p[b + 1] - p[a + 1], d = (dx * (Z - p[a + 1]) - dz * (X - p[a])) / (Math.hypot(dx, dz) || 1); far = Math.min(far, d); near = Math.max(near, d); } const d = Math.min(-far, near); if (d < gap) { gap = d; best = l[m + 1]; } }
    return best;
  }
}
/** What a worker builds: plain arrays that become a geometry on the page. */
export interface Mesh { attrs: Record<string, { array: Arr; size: number; norm?: boolean }>; index?: Uint32Array | Uint16Array; tag?: string; [extra: string]: any }
type Arr = Float32Array | Uint8Array | Int8Array | Uint16Array | Int16Array | Uint32Array | Int32Array;
/** src/features/<name>/build.ts exports `build`. lod 0 = around the rider, lod 1 = further off. Runs in a worker. */
export type Build = (t: TileData, lod: 0 | 1) => any;

/** Grows arrays while a mesh is put together. */
export class Grow<A extends Float32Array | Uint8Array | Int8Array | Uint16Array | Int16Array | Uint32Array> {
  n = 0; a: A; constructor(private C: any, size = 1024) { this.a = new C(size); }
  need(k: number) { if (this.n + k > this.a.length) { const b = new this.C(Math.max(this.a.length * 2, this.n + k)); b.set(this.a); this.a = b; } }
  push(...v: number[]) { this.need(v.length); for (const x of v) (this.a as any)[this.n++] = x; }
  done(): A { return this.a.slice(0, this.n) as A; }
}
