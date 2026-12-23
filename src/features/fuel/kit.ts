/** Puts boxes, tubes and plates together into one mesh. No three.js here (worker). */
import sheet from './sheet.json';
/** Kinds of surface; material.ts says what each looks like. */
export const MATT = 0, GLOSS = 1, STEEL = 2, CONC = 3, BLACK = 4, DECK = 5, SIGN = 6, LED = 7, ROOM = 8, ROOF = 9, LAMP = 10, SCREEN = 11, GLASS = 12, STRIP = 13;
export type Rect = [number, number, number, number]; export const AT = sheet.at as unknown as Record<string, Rect>;
/** A place in the picture without anything: the colour of the corner shows. */ const BARE = [200 / sheet.w, 40 / sheet.h];
type V3 = [number, number, number];
export class Sink {
  p = new Float32Array(9000); n = new Int8Array(12000); c = new Uint8Array(12000); u = new Uint16Array(6000); own = new Uint8Array(12000); ix = new Uint32Array(15000); nv = 0; ni = 0;
  /** What is lifted onto the ground together (index.ts): first corner, how, x, z, two numbers more, yaw. how 0: as high as the ground in the middle; 1: with its slope too; 2: as a canopy, over the highest ground under it. */ parts: number[] = [];
  private ox = 0; private oy = 0; private oz = 0; private cs = 1; private sn = 0; /** Darkening at the foot: metres up to which it reaches; 0 for none. */ foot = .5; tone = 1; rnd = 0;
  at(x: number, z: number, yaw = 0, y = 0) { this.ox = x; this.oy = y; this.oz = z; this.cs = Math.cos(yaw); this.sn = Math.sin(yaw); return this; }
  part(how: number, x: number, z: number, a = 0, b = 0, yaw = 0) { this.parts.push(this.nv, how, x, z, a, b, yaw); }
  /** Station's own x and z of a place in the present frame. */ out(x: number, z: number): [number, number] { return [this.ox + x * this.cs + z * this.sn, this.oz - x * this.sn + z * this.cs]; }
  private room(v: number, i: number) { const up = (a: any, l: number) => { if (l <= a.length) return a; const b = new a.constructor(Math.max(l, a.length * 2)); b.set(a); return b; }; const q = this.nv + v; this.p = up(this.p, q * 3); this.n = up(this.n, q * 4); this.c = up(this.c, q * 4); this.u = up(this.u, q * 2); this.own = up(this.own, q * 4); this.ix = up(this.ix, this.ni + i); }
  private v(x: number, y: number, z: number, nx: number, ny: number, nz: number, hex: number, kind: number, u: number, v: number) {
    const k = this.nv++, q = k * 4, { cs, sn } = this; this.p[k * 3] = this.ox + x * cs + z * sn; this.p[k * 3 + 1] = this.oy + y; this.p[k * 3 + 2] = this.oz - x * sn + z * cs; this.n[q] = (nx * cs + nz * sn) * 127; this.n[q + 1] = ny * 127; this.n[q + 2] = (nz * cs - nx * sn) * 127;
    this.n[q + 3] = 127 * (this.foot && ny > -.5 && ny < .9 ? Math.min(1, .45 + .55 * Math.max(0, this.oy + y) / this.foot) : 1); const t = this.tone; this.c[q] = Math.min(255, (hex >> 16) * t); this.c[q + 1] = Math.min(255, (hex >> 8 & 255) * t); this.c[q + 2] = Math.min(255, (hex & 255) * t); this.c[q + 3] = kind; this.u[k * 2] = Math.round(u * 65535); this.u[k * 2 + 1] = Math.round(v * 65535); this.own[q + 2] = this.rnd; return k;
  }
  /** Four corners, seen against the clock. uv: left top right bottom, in parts of the picture; or metres / 64 for surfaces that want them. */
  quad(a: V3, b: V3, c: V3, d: V3, hex: number, kind: number, uv?: Rect | null, n?: V3) {
    this.room(4, 6); if (!n) { const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], wx = d[0] - a[0], wy = d[1] - a[1], wz = d[2] - a[2], X = uy * wz - uz * wy, Y = uz * wx - ux * wz, Z = ux * wy - uy * wx, l = Math.hypot(X, Y, Z) || 1; n = [X / l, Y / l, Z / l]; }
    const [l, t, r, o] = uv ?? [BARE[0], BARE[1], BARE[0], BARE[1]], s = this.v(...a, ...n, hex, kind, l, o); this.v(...b, ...n, hex, kind, r, o); this.v(...c, ...n, hex, kind, r, t); this.v(...d, ...n, hex, kind, l, t); this.ix.set([s, s + 1, s + 2, s, s + 2, s + 3], this.ni); this.ni += 6; return s;
  }
  tri(a: V3, b: V3, c: V3, n: V3, hex: number, kind: number, uv?: number[]) { this.room(3, 3); const s = this.v(...a, ...n, hex, kind, uv?.[0] ?? BARE[0], uv?.[1] ?? BARE[1]); this.v(...b, ...n, hex, kind, uv?.[2] ?? BARE[0], uv?.[3] ?? BARE[1]); this.v(...c, ...n, hex, kind, uv?.[4] ?? BARE[0], uv?.[5] ?? BARE[1]); this.ix.set([s, s + 1, s + 2], this.ni); this.ni += 3; }
  /** A piece of the picture, upright, facing +z: middle, width, height. */
  plate(name: string, x: number, y: number, z: number, w: number, h: number, hex: number, kind: number, cut?: Rect) { const r = AT[name], q = cut ?? [0, 0, 1, 1], e = .75, uv: Rect = [(r[0] + e + q[0] * (r[2] - 2 * e)) / sheet.w, (r[1] + e + q[1] * (r[3] - 2 * e)) / sheet.h, (r[0] + e + q[2] * (r[2] - 2 * e)) / sheet.w, (r[1] + e + q[3] * (r[3] - 2 * e)) / sheet.h]; w /= 2; h /= 2; return this.quad([x - w, y - h, z], [x + w, y - h, z], [x + w, y + h, z], [x - w, y + h, z], hex, kind, uv, [0, 0, 1]); }
  /** Box: middle of its foot, width (x), height, depth (z). c: chamfer. no: 1 bottom, 2 top, 4 back left out. */
  box(x: number, y: number, z: number, w: number, h: number, d: number, hex: number, kind: number, c = 0, no = 1) {
    w /= 2; d /= 2; const X0 = x - w, X1 = x + w, Y0 = y, Y1 = y + h, Z0 = z - d, Z1 = z + d, a = c, q = (p: V3, r: V3, s: V3, t: V3) => this.quad(p, r, s, t, hex, kind);
    q([X0 + a, Y0 + a, Z1], [X1 - a, Y0 + a, Z1], [X1 - a, Y1 - a, Z1], [X0 + a, Y1 - a, Z1]); if (!(no & 4)) q([X1 - a, Y0 + a, Z0], [X0 + a, Y0 + a, Z0], [X0 + a, Y1 - a, Z0], [X1 - a, Y1 - a, Z0]);
    q([X1, Y0 + a, Z1 - a], [X1, Y0 + a, Z0 + a], [X1, Y1 - a, Z0 + a], [X1, Y1 - a, Z1 - a]); q([X0, Y0 + a, Z0 + a], [X0, Y0 + a, Z1 - a], [X0, Y1 - a, Z1 - a], [X0, Y1 - a, Z0 + a]);
    if (!(no & 2)) q([X0 + a, Y1, Z1 - a], [X1 - a, Y1, Z1 - a], [X1 - a, Y1, Z0 + a], [X0 + a, Y1, Z0 + a]); if (!(no & 1)) q([X0 + a, Y0, Z0 + a], [X1 - a, Y0, Z0 + a], [X1 - a, Y0, Z1 - a], [X0 + a, Y0, Z1 - a]); if (!a) return;
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, -1], [-1, 1]]) { const ex = sx > 0 ? X1 : X0, ez = sz > 0 ? Z1 : Z0, P: V3 = [ex, Y0 + a, ez - sz * a], R: V3 = [ex - sx * a, Y0 + a, ez], n: V3 = [sx * .707, 0, sz * .707]; const lo: V3[] = sx * sz > 0 ? [R, P] : [P, R]; this.quad(lo[0], lo[1], [lo[1][0], Y1 - a, lo[1][2]], [lo[0][0], Y1 - a, lo[0][2]], hex, kind, null, n); if (!(no & 2)) { const t: V3[] = lo.map(k => [k[0], Y1 - a, k[2]]); this.tri(t[0], t[1], [ex - sx * a, Y1, ez - sz * a], [sx * .577, .577, sz * .577], hex, kind); } }
    if (!(no & 2)) { this.quad([X0 + a, Y1 - a, Z1], [X1 - a, Y1 - a, Z1], [X1 - a, Y1, Z1 - a], [X0 + a, Y1, Z1 - a], hex, kind, null, [0, .707, .707]); this.quad([X1 - a, Y1 - a, Z0], [X0 + a, Y1 - a, Z0], [X0 + a, Y1, Z0 + a], [X1 - a, Y1, Z0 + a], hex, kind, null, [0, .707, -.707]); this.quad([X1, Y1 - a, Z1 - a], [X1, Y1 - a, Z0 + a], [X1 - a, Y1, Z0 + a], [X1 - a, Y1, Z1 - a], hex, kind, null, [.707, .707, 0]); this.quad([X0, Y1 - a, Z0 + a], [X0, Y1 - a, Z1 - a], [X0 + a, Y1, Z1 - a], [X0 + a, Y1, Z0 + a], hex, kind, null, [-.707, .707, 0]); }
  }
  /** Round pipe along a line of points; closed at the ends if `caps`. */
  tube(pts: V3[], r: number, n: number, hex: number, kind: number, caps = false) {
    const m = pts.length; this.room(m * n + 2 * n, (m - 1) * n * 6 + n * 6); let ux = 0, uy = 0, uz = 0; const base = this.nv;
    for (let k = 0; k < m; k++) {
      const a = pts[Math.max(0, k - 1)], b = pts[Math.min(m - 1, k + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) || 1, tx = (b[0] - a[0]) / l, ty = (b[1] - a[1]) / l, tz = (b[2] - a[2]) / l; if (!k) { if (Math.abs(ty) < .9) uy = 1; else ux = 1; } const d = ux * tx + uy * ty + uz * tz; ux -= tx * d; uy -= ty * d; uz -= tz * d; const q = Math.hypot(ux, uy, uz) || 1; ux /= q; uy /= q; uz /= q; const vx = ty * uz - tz * uy, vy = tz * ux - tx * uz, vz = tx * uy - ty * ux;
      for (let i = 0; i < n; i++) { const w = i / n * Math.PI * 2, c = Math.cos(w), s = Math.sin(w), nx = ux * c + vx * s, ny = uy * c + vy * s, nz = uz * c + vz * s; this.v(pts[k][0] + nx * r, pts[k][1] + ny * r, pts[k][2] + nz * r, nx, ny, nz, hex, kind, BARE[0], BARE[1]); }
    }
    for (let k = 0; k < m - 1; k++) for (let i = 0; i < n; i++) { const a = base + k * n + i, b = base + k * n + (i + 1) % n; this.ix.set([a, b, b + n, a, b + n, a + n], this.ni); this.ni += 6; }
    if (caps) for (const [k, s] of [[0, -1], [m - 1, 1]]) { const a = pts[k], b = pts[k ? k - 1 : 1], l = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) || 1, N: V3 = [(a[0] - b[0]) / l, (a[1] - b[1]) / l, (a[2] - b[2]) / l], o = this.nv; for (let i = 0; i < n; i++) { const q = (base + k * n + i) * 3, x = this.p[q] - this.ox, z = this.p[q + 2] - this.oz; this.v(x * this.cs - z * this.sn, this.p[q + 1] - this.oy, x * this.sn + z * this.cs, ...N, hex, kind, BARE[0], BARE[1]); } for (let i = 1; i < n - 1; i++) { this.ix.set(s > 0 ? [o, o + i, o + i + 1] : [o, o + i + 1, o + i], this.ni); this.ni += 3; } }
  }
  /** Upright round post with a lid. */
  post(x: number, y: number, z: number, r: number, h: number, n: number, hex: number, kind: number) { this.tube([[x, y, z], [x, y + h, z]], r, n, hex, kind, true); }
  done(ox: number, oz: number) {
    const p = this.p.slice(0, this.nv * 3); for (let k = 0; k < p.length; k += 3) { p[k] += ox; p[k + 2] += oz; }
    return { attrs: { position: { array: p, size: 3 }, nor: { array: this.n.slice(0, this.nv * 4), size: 4, norm: true }, paint: { array: this.c.slice(0, this.nv * 4), size: 4, norm: true }, uv: { array: this.u.slice(0, this.nv * 2), size: 2, norm: true }, own: { array: this.own.slice(0, this.nv * 4), size: 4, norm: true } }, ix: this.nv < 65536 ? new Uint16Array(this.ix.subarray(0, this.ni)) : this.ix.slice(0, this.ni), lift: new Float32Array([...this.parts, this.nv, 0, 0, 0, 0, 0, 0]) };
  }
}
