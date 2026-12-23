/** Modelling kit of the landmarks: everything grows into one mesh with one material. No three.js here, it runs in a worker.
 *  Local axes: y up, the front looks along +z, metres. Faces are given counter-clockwise as seen from outside. */
import earcut from 'earcut';
export type V = [number, number, number]; export type P2 = [number, number];
/** What the shared material draws (material.ts). GRID: uv counts cells, `win` = width and height of the glass in a cell, how much it mirrors (0 dark .. 1 mirror), a number to shuffle by. ASHLAR, BRICK, TILE: uv in metres, `win` = width, height of a piece (metres, up to 12). */
export const PLAIN = 0, ASHLAR = 1, BRICK = 2, GRID = 3, LEAF = 4, TILE = 5, LAMP = 6, /** Coloured lights at night; with `win` (metres) a glasshouse: whitened panes between bars. */ LED = 7, FLAG = 8, WATER = 9, /** One window with bars: like GRID, but the whole pane is lit or dark. */ PANE = 10, /** Leaves with flower heads in the paint's colour, uv in metres. */ BLOOM = 11, /** Turns for ever in the x-y plane of the landmark: made by turn(). */ SPIN = 12, /** Baroque carving, the same left and right of x = 0 (uv in metres). */ CARVE = 13, /** Clean panels of metal or cement: joints like ASHLAR, hardly any weather. */ SHEET = 14, /** Natural rock, made by rock.ts: beds, cracks and grain in relief (uv = how much grows there, metres above the sea; win.x = white of birds). */ ROCK = 15;
export interface Paint { c: number; s?: number; rough?: number; metal?: number; /** Light at night, 0..1: lit windows for GRID, floodlight for walls, the lamp itself for LAMP. */ glow?: number; ao?: number; win?: [number, number, number?, number?] }
export interface Arrays { position: Float32Array; normal: Int16Array; color: Uint8Array; kind: Uint8Array; win: Uint8Array; uv: Float32Array; index: Uint32Array; sphere: number[]; box: number[] }
const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
export const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], mid = (a: V, b: V, t = .5): V => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export const cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a: V) => Math.hypot(a[0], a[1], a[2]), unit = (a: V): V => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const TAU = Math.PI * 2, rad = (d: number) => d * Math.PI / 180;
/** The same number for the same place every time, 0..1. */
export const rnd = (a: number, b = 0) => { let h = Math.imul(a + 1 | 0, 374761393) ^ Math.imul(b + 7 | 0, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
export const ring = (r: number, n: number, a0 = 0, rz = r): P2[] => Array.from({ length: n }, (_, k) => { const a = a0 + k / n * TAU; return [Math.sin(a) * r, Math.cos(a) * rz]; });
export const rect = (w: number, d: number, x = 0, z = 0): P2[] => [[x - w / 2, z + d / 2], [x + w / 2, z + d / 2], [x + w / 2, z - d / 2], [x - w / 2, z - d / 2]];
export class Shape {
  n = 0; m = 0; private size = 4096; private isize = 8192; P = new Float32Array(4096 * 3); N = new Int16Array(4096 * 4); C = new Uint8Array(4096 * 4); K = new Uint8Array(4096 * 4); W = new Uint8Array(4096 * 4); U = new Float32Array(4096 * 2); X = new Uint32Array(8192);
  private t = I; private cof = [1, 0, 0, 0, 1, 0, 0, 0, 1]; private flip = false; private cr = [128, 128, 128, 200]; private ck = [0, 0, 0, 255]; private cw = [0, 0, 0, 0]; paintNow: Paint = { c: 0x808080 };
  /** lod 0 from the street, 1 from some streets away, 2 the shape on the skyline. */
  constructor(public lod: number, /** Height of the ground (pavement included) at a local place, in local metres. */ public ground: (x: number, z: number) => number = () => 0, public klass: (x: number, z: number) => number = () => 1) {}
  /** Things to bump into: x, z, radius, height in the frame of the landmark (only those of the near model count; height NaN: at any height). */ solids: number[] = [];
  solid(x: number, z: number, r: number, y = NaN) { const t = this.t; this.solids.push(t[0] * x + t[2] * z + t[3], t[8] * x + t[10] * z + t[11], r, y); }
  /** A row of them. */ fence(a: P2, b: P2, r: number, step = r * 1.3, y = NaN) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(l / step)); for (let k = 0; k <= n; k++) this.solid(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, r, y); }
  paint(p: Paint) { this.paintNow = p; const w = p.win ?? [0, 0, 0, 0], q = p.s === ASHLAR || p.s === BRICK || p.s === TILE || p.s === LED || p.s === SHEET ? 20 : 255; this.cr = [p.c >> 16 & 255, p.c >> 8 & 255, p.c & 255, (p.rough ?? .82) * 255]; this.ck = [p.s ?? 0, (p.metal ?? 0) * 255, (p.glow ?? 0) * 255, (p.ao ?? 1) * 255]; this.cw = [Math.min(255, w[0] * q), Math.min(255, w[1] * q), (w[2] ?? 0) * 255, (w[3] ?? 0) * 255]; return this; }
  /** Draws f moved, turned (yaw: +z goes to (sin, cos)), leaned (pitch: +z goes down) and scaled. */
  at(x: number, y: number, z: number, f: () => void, yaw = 0, scale: number | V = 1, pitch = 0, roll = 0) {
    const old = this.t, oc = this.cof, of = this.flip, s = typeof scale === 'number' ? [scale, scale, scale] : scale, cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll);
    // yaw * pitch * roll
    const r = [cy * cr + sy * sp * sr, -cy * sr + sy * sp * cr, sy * cp, cp * sr, cp * cr, -sp, -sy * cr + cy * sp * sr, sy * sr + cy * sp * cr, cy * cp], a = [r[0] * s[0], r[1] * s[1], r[2] * s[2], x, r[3] * s[0], r[4] * s[1], r[5] * s[2], y, r[6] * s[0], r[7] * s[1], r[8] * s[2], z], o: number[] = [];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) o.push(old[i * 4] * a[j] + old[i * 4 + 1] * a[4 + j] + old[i * 4 + 2] * a[8 + j] + (j === 3 ? old[i * 4 + 3] : 0));
    this.set(o); f(); this.t = old; this.cof = oc; this.flip = of; return this;
  }
  private set(o: number[]) { this.t = o; const [a, b, c, , d, e, f, , g, h, i] = o; this.cof = [e * i - f * h, f * g - d * i, d * h - e * g, c * h - b * i, a * i - c * g, b * g - a * h, b * f - c * e, c * d - a * f, a * e - b * d]; this.flip = a * this.cof[0] + b * this.cof[1] + c * this.cof[2] < 0; }
  vert(x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number) {
    if (this.n >= this.size) { this.size *= 2; const g = (a: any) => { const b = new a.constructor(a.length * 2); b.set(a); return b; }; this.P = g(this.P); this.N = g(this.N); this.C = g(this.C); this.K = g(this.K); this.W = g(this.W); this.U = g(this.U); }
    const t = this.t, c = this.cof, k = this.n * 4, p = this.n * 3; this.P[p] = t[0] * x + t[1] * y + t[2] * z + t[3]; this.P[p + 1] = t[4] * x + t[5] * y + t[6] * z + t[7]; this.P[p + 2] = t[8] * x + t[9] * y + t[10] * z + t[11];
    const a = c[0] * nx + c[1] * ny + c[2] * nz, b = c[3] * nx + c[4] * ny + c[5] * nz, d = c[6] * nx + c[7] * ny + c[8] * nz, l = 32767 / (Math.hypot(a, b, d) || 1) * (this.flip ? -1 : 1); this.N[k] = a * l; this.N[k + 1] = b * l; this.N[k + 2] = d * l;
    for (let q = 0; q < 4; q++) { this.C[k + q] = this.cr[q]; this.K[k + q] = this.ck[q]; this.W[k + q] = this.cw[q]; } this.U[this.n * 2] = u; this.U[this.n * 2 + 1] = v; return this.n++;
  }
  face(a: number, b: number, c: number) { if (this.m + 3 > this.isize) { this.isize *= 2; const x = new Uint32Array(this.isize); x.set(this.X); this.X = x; } this.X[this.m++] = a; if (this.flip) { this.X[this.m++] = c; this.X[this.m++] = b; } else { this.X[this.m++] = b; this.X[this.m++] = c; } }
  /** Four corners from bottom left; uv in metres unless given as [u0, v0, u1, v1] or corner by corner. */
  quad(a: V, b: V, c: V, d: V, uv?: number[]) {
    let n = cross(sub(c, a), sub(d, b)); const l = len(n); if (l < 1e-9) return; n = [n[0] / l, n[1] / l, n[2] / l]; let u: number[]; if (uv) u = uv.length > 4 ? uv : [uv[0], uv[1], uv[2], uv[1], uv[2], uv[3], uv[0], uv[3]]; else { const ex = unit(len(sub(b, a)) > 1e-6 ? sub(b, a) : sub(c, d)), ey = cross(n, ex), o = Math.abs(n[1]) > .8 ? [a[0], -a[2]] : [a[0] * ex[0] + a[2] * ex[2], a[1]], f = (p: V) => { const q = sub(p, a); return [o[0] + q[0] * ex[0] + q[1] * ex[1] + q[2] * ex[2], o[1] + q[0] * ey[0] + q[1] * ey[1] + q[2] * ey[2]]; }; u = [...f(a), ...f(b), ...f(c), ...f(d)]; }
    const i = this.vert(...a, ...n, u[0], u[1]); this.vert(...b, ...n, u[2], u[3]); this.vert(...c, ...n, u[4], u[5]); this.vert(...d, ...n, u[6], u[7]); this.face(i, i + 1, i + 2); this.face(i, i + 2, i + 3);
  }
  tri(a: V, b: V, c: V) { this.quad(a, b, c, c); }
  /** Both sides. */
  sheet(a: V, b: V, c: V, d: V, uv?: number[]) { this.quad(a, b, c, d, uv); this.quad(b, a, d, c, uv && [uv[2], uv[1], uv[0], uv[3]]); }
  /** Middle x, z; y is the underside. skip: letters of sides to leave out (l r f b t u). */
  box(x: number, y: number, z: number, w: number, h: number, d: number, skip = 'u') {
    const a = x - w / 2, b = x + w / 2, c = y, e = y + h, f = z - d / 2, g = z + d / 2;
    if (!skip.includes('f')) this.quad([a, c, g], [b, c, g], [b, e, g], [a, e, g]); if (!skip.includes('b')) this.quad([b, c, f], [a, c, f], [a, e, f], [b, e, f]); if (!skip.includes('l')) this.quad([a, c, f], [a, c, g], [a, e, g], [a, e, f]); if (!skip.includes('r')) this.quad([b, c, g], [b, c, f], [b, e, f], [b, e, g]); if (!skip.includes('t')) this.quad([a, e, g], [b, e, g], [b, e, f], [a, e, f]); if (!skip.includes('u')) this.quad([a, c, f], [b, c, f], [b, c, g], [a, c, g]);
  }
  /** Flat polygon at height y, looking up (or down), with holes. */
  flat(pts: P2[], y: number, up = true, holes: P2[][] = []) {
    const all = [...pts], hs: number[] = []; for (const h of holes) { hs.push(all.length); all.push(...h); } const t = earcut(all.flat(), hs.length ? hs : undefined), o = this.n; for (const p of all) this.vert(p[0], y, p[1], 0, up ? 1 : -1, 0, p[0], -p[1]);
    for (let k = 0; k < t.length; k += 3) { const [a, b, c] = [all[t[k]], all[t[k + 1]], all[t[k + 2]]], ccw = (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]) > 0; ccw === up ? this.face(o + t[k], o + t[k + 1], o + t[k + 2]) : this.face(o + t[k], o + t[k + 2], o + t[k + 1]); }
  }
  private turned(r: P2[]) { let a = 0; for (let k = 0; k < r.length; k++) { const p = r[k], q = r[(k + 1) % r.length]; a += p[1] * q[0] - p[0] * q[1]; } return a > 0 ? r : [...r].reverse(); }
  /** Walls around a ring, from y0 to y1, with a lid on top. scale shrinks the top. */
  prism(pts: P2[], y0: number, y1: number, o: { top?: boolean; bottom?: boolean; scale?: number; mid?: P2; uv?: P2 } = {}) {
    const r = this.turned(pts), s = o.scale ?? 1, c = o.mid ?? [0, 0], up = r.map(p => [c[0] + (p[0] - c[0]) * s, c[1] + (p[1] - c[1]) * s] as P2); let u = 0;
    for (let k = 0; k < r.length; k++) { const p = r[k], q = r[(k + 1) % r.length], a = up[k], b = up[(k + 1) % r.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l < 1e-4) continue; if (o.uv) { const n = Math.max(1, Math.round(l / o.uv[0])), v = Math.max(1, Math.round((y1 - y0) / o.uv[1])); this.quad([p[0], y0, p[1]], [q[0], y0, q[1]], [b[0], y1, b[1]], [a[0], y1, a[1]], [u, 0, u + n, v]); u += n; } else { const v = Math.hypot(y1 - y0); this.quad([p[0], y0, p[1]], [q[0], y0, q[1]], [b[0], y1, b[1]], [a[0], y1, a[1]], [u, y0, u + l, y0 + v]); u += l; } }
    if (o.top !== false && s > .001) this.flat(up, y1); if (o.bottom) this.flat(r, y0, false);
  }
  /** Turned on the y axis: profile of [radius, height] from the bottom up (outside to the right). Edges sharper than `soft` degrees stay sharp. uv in metres, or uv=[cells round, cells per metre up]. */
  lathe(pr: P2[], n: number, o: { a0?: number; a1?: number; soft?: number; uv?: P2; flat?: boolean; sq?: number } = {}) {
    const a0 = o.a0 ?? 0, a1 = o.a1 ?? TAU, soft = Math.cos(rad(o.soft ?? 32)), rm = Math.max(...pr.map(p => p[0])), seg: number[][] = []; let v = 0;
    for (let k = 0; k < pr.length - 1; k++) { const dr = pr[k + 1][0] - pr[k][0], dy = pr[k + 1][1] - pr[k][1], l = Math.hypot(dr, dy) || 1e-9; seg.push([dy / l, -dr / l, l]); }
    for (let k = 0; k < seg.length; k++) {
      if (seg[k][2] < 1e-6) continue; const [nr, ny, l] = seg[k], pv = seg[k - 1], nx = seg[k + 1], s0 = pv && pv[0] * nr + pv[1] * ny > soft ? [pv[0] + nr, pv[1] + ny] : [nr, ny], s1 = nx && nx[0] * nr + nx[1] * ny > soft ? [nx[0] + nr, nx[1] + ny] : [nr, ny], u = o.uv ? o.uv[0] : rm * (a1 - a0), v0 = o.uv ? v * o.uv[1] : v, v1 = o.uv ? (v + l) * o.uv[1] : v + l; v += l;
      if (o.flat) { for (let q = 0; q < n; q++) { const a = a0 + (a1 - a0) * q / n, b = a0 + (a1 - a0) * (q + 1) / n, f = (r: number, y: number, t: number): V => [Math.sin(t) * r, y, Math.cos(t) * r]; this.quad(f(pr[k][0], pr[k][1], a), f(pr[k][0], pr[k][1], b), f(pr[k + 1][0], pr[k + 1][1], b), f(pr[k + 1][0], pr[k + 1][1], a), [u * q / n, v0, u * (q + 1) / n, v1]); } continue; }
      const i = this.n; for (let q = 0; q <= n; q++) { const a = a0 + (a1 - a0) * q / n, x = Math.sin(a), z = Math.cos(a); this.vert(x * pr[k][0], pr[k][1], z * pr[k][0], x * s0[0], s0[1], z * s0[0], u * q / n, v0); this.vert(x * pr[k + 1][0], pr[k + 1][1], z * pr[k + 1][0], x * s1[0], s1[1], z * s1[0], u * q / n, v1); }
      for (let q = 0; q < n; q++) { const a = i + q * 2; if (pr[k][0] > 1e-6) this.face(a, a + 2, a + 3); if (pr[k + 1][0] > 1e-6) this.face(a, a + 3, a + 1); }
    }
  }
  /** Skin over rings of points (all the same number), from the bottom up. smooth: soft normals. uv: cells round and up. */
  loft(rows: V[][], o: { closed?: boolean; smooth?: boolean; uv?: (i: number, k: number) => P2 } = {}) {
    const n = rows[0].length, c = o.closed !== false, at = (k: number, i: number) => rows[Math.min(Math.max(k, 0), rows.length - 1)][c ? (i % n + n) % n : Math.min(Math.max(i, 0), n - 1)], uv = o.uv ?? ((i, k) => { let u = 0, v = 0; for (let q = 1; q <= i; q++) u += len(sub(at(0, q), at(0, q - 1))); for (let q = 1; q <= k; q++) v += len(sub(at(q, 0), at(q - 1, 0))); return [u, v] as P2; });
    if (!o.smooth) { for (let k = 0; k < rows.length - 1; k++) for (let i = 0; i < (c ? n : n - 1); i++) { const a = uv(i, k), b = uv(i + 1, k + 1); this.quad(at(k, i), at(k, i + 1), at(k + 1, i + 1), at(k + 1, i), [a[0], a[1], b[0], b[1]]); } return; }
    const s = this.n, w = n + (c ? 1 : 0), U = Array.from({ length: w }, (_, i) => uv(i, 0)[0]), VV = rows.map((_, k) => uv(0, k)[1]); for (let k = 0; k < rows.length; k++) for (let i = 0; i < w; i++) { const p = at(k, i), q = unit(cross(sub(at(k, i + 1), at(k, i - 1)), sub(at(k + 1, i), at(k - 1, i)))); this.vert(...p, ...q, o.uv ? o.uv(i, k)[0] : U[i], VV[k]); }
    for (let k = 0; k < rows.length - 1; k++) for (let i = 0; i < w - 1; i++) { const a = s + k * w + i; this.face(a, a + 1, a + w + 1); this.face(a, a + w + 1, a + w); }
  }
  /** Square bar from p to q, w wide and d deep (d along `up`). */
  bar(p: V, q: V, w: number, d = w, up: V = [0, 1, 0], ends = false) {
    const f = unit(sub(q, p)); if (Math.abs(f[0] * up[0] + f[1] * up[1] + f[2] * up[2]) > .97) up = Math.abs(f[1]) > .9 ? [0, 0, 1] : [0, 1, 0]; const r = unit(cross(f, up)), u = cross(r, f), c = (o: V, a: number, b: number): V => add(add(o, r, a * w / 2), u, b * d / 2), A = [c(p, -1, -1), c(p, 1, -1), c(p, 1, 1), c(p, -1, 1)], B = [c(q, -1, -1), c(q, 1, -1), c(q, 1, 1), c(q, -1, 1)];
    for (let k = 0; k < 4; k++) { const j = (k + 1) % 4; this.quad(A[k], B[k], B[j], A[j]); } if (ends) { this.quad(A[0], A[1], A[2], A[3]); this.quad(B[1], B[0], B[3], B[2]); }
  }
  /** Round bar. */
  rod(p: V, q: V, r: number, n = 8, r2 = r) {
    const f = unit(sub(q, p)), a = unit(cross(f, Math.abs(f[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), b = cross(f, a), l = len(sub(q, p)), s = this.n; for (let k = 0; k <= n; k++) { const t = k / n * TAU, c = Math.cos(t), e = Math.sin(t), o: V = [a[0] * c + b[0] * e, a[1] * c + b[1] * e, a[2] * c + b[2] * e]; this.vert(...add(p, o, r), ...o, t * r, 0); this.vert(...add(q, o, r2), ...o, t * r, l); }
    for (let k = 0; k < n; k++) { const i = s + k * 2; this.face(i, i + 2, i + 3); this.face(i, i + 3, i + 1); }
  }
  /** A wall in the x-y plane (z = 0, looking to +z) from x0..x1, y0..y1 with a round-headed opening; the reveal runs back `deep`. half = half the width of the opening, spring = height where the curve starts. rise < half makes it flatter. */
  arch(x0: number, x1: number, y0: number, y1: number, cx: number, half: number, spring: number, deep: number, n = 10, rise = half) {
    const L = cx - half, R = cx + half; if (L > x0) this.quad([x0, y0, 0], [L, y0, 0], [L, y1, 0], [x0, y1, 0]); if (x1 > R) this.quad([R, y0, 0], [x1, y0, 0], [x1, y1, 0], [R, y1, 0]);
    const p = Array.from({ length: n + 1 }, (_, k) => { const a = Math.PI * (1 - k / n); return [cx + Math.cos(a) * half, spring + Math.sin(a) * rise]; }); for (let k = 0; k < n; k++) this.quad([p[k][0], p[k][1], 0], [p[k + 1][0], p[k + 1][1], 0], [p[k + 1][0], y1, 0], [p[k][0], y1, 0]);
    if (deep > 0) { this.quad([L, y0, 0], [L, y0, -deep], [L, spring, -deep], [L, spring, 0]); this.quad([R, y0, -deep], [R, y0, 0], [R, spring, 0], [R, spring, -deep]); for (let k = 0; k < n; k++) this.quad([p[k][0], p[k][1], 0], [p[k][0], p[k][1], -deep], [p[k + 1][0], p[k + 1][1], -deep], [p[k + 1][0], p[k + 1][1], 0]); }
  }
  /** The glass or door behind arch(). */
  pane(cx: number, half: number, y0: number, spring: number, z: number, uv: P2, n = 10, rise = half) { const was = this.paintNow; if (was.s === GRID) { const t = this.t; this.paint({ ...was, s: PANE, win: [was.win?.[0] ?? 1, was.win?.[1] ?? 1, was.win?.[2] ?? 0, rnd(Math.round((t[3] + cx * t[0] + z * t[2]) * 7), Math.round((t[11] + cx * t[8] + y0) * 7))] }); } const s = this.n, H = spring + rise - y0, f = (x: number, y: number) => this.vert(x, y, z, 0, 0, 1, (x - cx + half) / half / 2 * uv[0], (y - y0) / H * uv[1]); f(cx, spring); f(cx - half, y0); f(cx + half, y0); for (let k = 0; k <= n; k++) { const a = Math.PI * k / n; f(cx + Math.cos(a) * half, spring + Math.sin(a) * rise); } this.face(s, s + 1, s + 2); this.face(s, s + 2, s + 3); for (let k = 0; k < n; k++) this.face(s, s + 3 + k, s + 4 + k); this.face(s, s + 3 + n, s + 1); this.paint(was); }
  /** A wall between four corners with nx by ny real windows set in. w, h: opening on the face as a part of the cell; w2, h2: the glass at the back (splayed when smaller); from afar the same thing drawn by the material. */
  facade(a: V, b: V, c: V, d: V, nx: number, ny: number, o: { w: number; h: number; deep: number; w2?: number; h2?: number; y?: number; pane: Paint; cut?: P2; reveal?: number }) {
    const wall = this.paintNow; if (this.lod > 0) { const bars = o.pane.s === GRID && this.lod < 2 ? o.pane.win ?? [1, 1] : [1, 1]; /* near, the bars take this much of the glass */ this.paint({ ...wall, s: GRID, win: [(o.w2 ?? o.w) * (.2 + .8 * bars[0]), (o.h2 ?? o.h) * (.2 + .8 * bars[1]), o.pane.win?.[2] ?? 0, rnd(nx, ny)], glow: o.pane.glow }); this.quad(a, b, c, d, [0, 0, nx, ny]); this.paint(wall); return; }
    const n = unit(cross(sub(c, a), sub(d, b))), at = (u: number, v: number, z = 0): V => add(mid(mid(a, b, u), mid(d, c, u), v), n, -z), w = o.w / 2, h = o.h / 2, w2 = (o.w2 ?? o.w) / 2, h2 = (o.h2 ?? o.h) / 2, yo = .5 + (o.y ?? 0), q = o.cut ?? [1, 1];
    for (let j = 0; j < ny; j++) {
      const y = (t: number) => (j + t) / ny, lo = yo - h, hi = yo + h; this.quad(at(0, y(0)), at(1, y(0)), at(1, y(lo)), at(0, y(lo))); this.quad(at(0, y(hi)), at(1, y(hi)), at(1, y(1)), at(0, y(1)));
      for (let i = 0; i <= nx; i++) { const l = i ? (i - .5 + w) / nx : 0, r = i < nx ? (i + .5 - w) / nx : 1; this.quad(at(l, y(lo)), at(r, y(lo)), at(r, y(hi)), at(l, y(hi))); }
      this.paint({ ...wall, ao: (wall.ao ?? 1) * (o.reveal ?? .8) }); for (let i = 0; i < nx; i++) { const x = (t: number) => (i + .5 + t) / nx, A = at(x(-w), y(lo)), B = at(x(w), y(lo)), C = at(x(w), y(hi)), D = at(x(-w), y(hi)), E = at(x(-w2), y(yo - h2), o.deep), F = at(x(w2), y(yo - h2), o.deep), G = at(x(w2), y(yo + h2), o.deep), H = at(x(-w2), y(yo + h2), o.deep); this.quad(A, B, F, E); this.quad(B, C, G, F); this.quad(C, D, H, G); this.quad(D, A, E, H); }
      for (let i = 0; i < nx; i++) { const x = (t: number) => (i + .5 + t) / nx; this.paint({ ...o.pane, s: o.pane.s === GRID ? PANE : o.pane.s, win: [o.pane.win?.[0] ?? 1, o.pane.win?.[1] ?? 1, o.pane.win?.[2] ?? 0, rnd(Math.round(at(x(0), y(yo))[0] * 9) + i * 91, Math.round(at(x(0), y(yo))[1] * 9 + this.t[3] * 5 + this.t[11] * 7))] }); this.quad(at(x(-w2), y(yo - h2), o.deep), at(x(w2), y(yo - h2), o.deep), at(x(w2), y(yo + h2), o.deep), at(x(-w2), y(yo + h2), o.deep), [0, 0, q[0], q[1]]); } this.paint(wall);
    }
  }
  /** Copies another shape in at the present place. */
  stamp(o: Shape) { const s = this.n, keep = [this.cr, this.ck, this.cw]; for (let k = 0; k < o.n; k++) { const p = k * 3, q = k * 4; this.cr = o.C.subarray(q, q + 4) as any; this.ck = o.K.subarray(q, q + 4) as any; this.cw = o.W.subarray(q, q + 4) as any; this.vert(o.P[p], o.P[p + 1], o.P[p + 2], o.N[q] / 32767, o.N[q + 1] / 32767, o.N[q + 2] / 32767, o.U[k * 2], o.U[k * 2 + 1]); } for (let k = 0; k < o.m; k += 3) this.face(s + o.X[k], s + o.X[k + 1], s + o.X[k + 2]); [this.cr, this.ck, this.cw] = keep; }
  /** Everything drawn by f turns about (cx, cy) in the x-y plane of the landmark, `speed` radians a second. hang: it keeps upright and only travels round, as a cabin does; then (hx, hy) is where it hangs from. The paint's glow is a lamp of its own colour. */
  turn(cx: number, cy: number, speed: number, f: () => void, hang?: P2) { // the paint's win[2] = 1: lamps that change colour
    const a = this.n; f(); for (let k = a; k < this.n; k++) { this.K[k * 4] = SPIN; this.W[k * 4] = Math.min(255, speed / .5 * 255); this.W[k * 4 + 1] = hang ? 0 : 255; this.U[k * 2] = (hang ? hang[0] : this.P[k * 3]) - cx; this.U[k * 2 + 1] = (hang ? hang[1] : this.P[k * 3 + 1]) - cy; }
  }
  /** A new shape to stamp many times. */
  part(f: (s: Shape) => void) { const s = new Shape(this.lod, this.ground, this.klass); f(s); return s; }
  done(): Arrays {
    const n = this.n, b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; for (let k = 0; k < n * 3; k++) { const v = this.P[k], q = k % 3; if (v < b[q]) b[q] = v; if (v > b[q + 3]) b[q + 3] = v; } const c = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]; let r = 0; for (let k = 0; k < n; k++) r = Math.max(r, (this.P[k * 3] - c[0]) ** 2 + (this.P[k * 3 + 1] - c[1]) ** 2 + (this.P[k * 3 + 2] - c[2]) ** 2);
    return { position: this.P.slice(0, n * 3), normal: this.N.slice(0, n * 4), color: this.C.slice(0, n * 4), kind: this.K.slice(0, n * 4), win: this.W.slice(0, n * 4), uv: this.U.slice(0, n * 2), index: this.X.slice(0, this.m), sphere: [...c, Math.sqrt(r)], box: b };
  }
}
export interface Landmark {
  name: string; /** Middle of the place, metres. */ x: number; z: number; /** Way the front looks, degrees clockwise from SOUTH turned to the east: forward = (sin, +cos). */ yaw: number; /** World height of local y = 0. */ y: number; /** Size on the map. */ r: number; h: number;
  /** Distances at which the near and the middle model take over. */ near?: number; mid?: number; /** Needs the ground of the tiles within this many metres. */ land?: number; shadow?: boolean;
  /** A floor above the ground that one can ride and walk on: height over y at a place of the landmark, or null. */ floor?(x: number, z: number): number | null;
  build(s: Shape): void;
}
