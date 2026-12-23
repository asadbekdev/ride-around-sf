/** Draws boxes, tubes and sheets into plain arrays (worker). Lengths in metres. A place is given in the pen's own frame: a = to the right, y = up, b = towards whoever looks at the front. */
import earcut from 'earcut'; import { Grow, type Mesh } from '../../core/tile';
/** Kinds of surface (material.ts). */
export const PLAIN = 0, CONCRETE = 1, PLY = 2, BOARD = 3, DIRT = 4, TIMBER = 5, GLASS = 6, WRAP = 7, METAL = 8, RIB = 9, SIGN = 10, BULB = 11, LAMP = 12, BLOCK = 13;
/** Kinds of thin sheet one can look through. */
export const NET = 0, LINK = 1, SAFETY = 2, LATTICE = 3, STUDS = 4, MESH = 5, FILM = 6, PIT = 7;
export type P3 = [number, number, number]; type RGB = [number, number, number];
export const hex = (h: number): RGB => [h >> 16 & 255, h >> 8 & 255, h & 255];
/** Moving things carry two more: piv = where they stand and which way they look, mot = which part they are, their own number, two lengths (material.ts, `move`). */
export class Sink {
  pos = new Grow<Float32Array>(Float32Array, 6000); nor = new Grow<Int8Array>(Int8Array, 8000); paint = new Grow<Uint8Array>(Uint8Array, 8000); uv = new Grow<Float32Array>(Float32Array, 4000); ix = new Grow<Uint32Array>(Uint32Array, 9000); piv?: Grow<Float32Array>; mot?: Grow<Float32Array>;
  constructor(moving = false) { if (moving) { this.piv = new Grow<Float32Array>(Float32Array, 4000); this.mot = new Grow<Float32Array>(Float32Array, 4000); } }
  get n() { return this.pos.n / 3; }
  /** `ix` instead of `index`: the page puts it together itself, so that it is not cut into squares. */
  mesh(whole = false): Mesh | null { if (!this.ix.n) return null; const n = this.n, I = n < 65536 ? new Uint16Array(this.ix.a.subarray(0, this.ix.n)) : this.ix.done(), attrs: Mesh['attrs'] = { position: { array: this.pos.done(), size: 3 }, nor: { array: this.nor.done(), size: 4, norm: true }, paint: { array: this.paint.done(), size: 4, norm: true }, uv: { array: this.uv.done(), size: 2 } }; if (this.piv) { attrs.piv = { array: this.piv.done(), size: 4 }; attrs.mot = { array: this.mot!.done(), size: 4 }; } return whole ? { attrs, ix: I } : { attrs, index: I }; }
}
export class Pen {
  ox = 0; oy = 0; oz = 0; ax = 1; az = 0; /** b axis */ bx = 0; bz = 1; /** Slope of the ground along a and along b: things on a hill lean with it. */ sa = 0; sb = 0; private c: RGB = [200, 200, 200]; private k = 0; /** Light of the sky that reaches a place, 0..1. */ shade = 1; /** Light of the work lamps at night, 0..15. */ glow = 0; piv: number[] = [0, 0, 0, 0]; mot: number[] = [0, 0, 0, 0];
  constructor(public to: Sink) { }
  /** Frame with its origin at (x, y, z); a runs along (ax, az). */
  at(x: number, y: number, z: number, ax = 1, az = 0) { this.ox = x; this.oy = y; this.oz = z; this.ax = ax; this.az = az; this.bx = -az; this.bz = ax; this.sa = this.sb = 0; return this; }
  /** The same with a yaw as cars have it: b looks along (sin yaw, cos yaw). */
  yaw(x: number, y: number, z: number, yaw: number) { return this.at(x, y, z, Math.cos(yaw), -Math.sin(yaw)); }
  paint(c: number | RGB, kind = 0, f = 1) { const q = typeof c === 'number' ? hex(c) : c; this.c = [Math.min(255, q[0] * f), Math.min(255, q[1] * f), Math.min(255, q[2] * f)]; this.k = kind; return this; }
  X(a: number, b: number) { return this.ox + a * this.ax + b * this.bx; } Z(a: number, b: number) { return this.oz + a * this.az + b * this.bz; }
  private v(a: number, y: number, b: number, na: number, ny: number, nb: number, u: number, w: number, s = this.shade) {
    const t = this.to; t.pos.push(this.ox + a * this.ax + b * this.bx, this.oy + y + a * this.sa + b * this.sb, this.oz + a * this.az + b * this.bz); t.nor.push((na * this.ax + nb * this.bx) * 127, ny * 127, (na * this.az + nb * this.bz) * 127, Math.max(0, Math.min(1, s)) * 127); t.paint.push(this.c[0], this.c[1], this.c[2], this.k + 16 * Math.max(0, Math.min(15, Math.round(this.glow)))); t.uv.push(u, w); if (t.piv) { t.piv.push(...this.piv); t.mot!.push(...this.mot); } return t.n - 1;
  }
  /** Four corners, against the clock as seen from the front; uv: lower left and upper right, else metres. s: shade at the lower and at the upper edge. */
  quad(p: P3, q: P3, r: P3, s: P3, uv?: number[], s0 = this.shade, s1 = this.shade) {
    const e = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], f = [s[0] - p[0], s[1] - p[1], s[2] - p[2]], n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], l = Math.hypot(n[0], n[1], n[2]) || 1, w = Math.hypot(...e as P3), h = Math.hypot(...f as P3), [u0, v0, u1, v1] = uv ?? [0, 0, w, h];
    const i = this.v(...p, n[0] / l, n[1] / l, n[2] / l, u0, v0, s0); this.v(...q, n[0] / l, n[1] / l, n[2] / l, u1, v0, s0); this.v(...r, n[0] / l, n[1] / l, n[2] / l, u1, v1, s1); this.v(...s, n[0] / l, n[1] / l, n[2] / l, u0, v1, s1); this.to.ix.push(i, i + 1, i + 2, i, i + 2, i + 3);
  }
  /** Upright sheet at depth b that looks along b. */
  wall(a0: number, y0: number, a1: number, y1: number, b = 0, uv?: number[], s0?: number, s1?: number) { if (a1 - a0 > .004 && y1 - y0 > .004) this.quad([a0, y0, b], [a1, y0, b], [a1, y1, b], [a0, y1, b], uv ?? [a0, y0 + 900, a1, y1 + 900], s0, s1); }
  /** Box; sides: 1 right, 2 left, 4 top, 8 bottom, 16 front, 32 back. */
  box(a0: number, y0: number, b0: number, a1: number, y1: number, b1: number, sides = 63) {
    const w = a1 - a0, h = y1 - y0, d = b1 - b0; if (sides & 1) this.quad([a1, y0, b1], [a1, y0, b0], [a1, y1, b0], [a1, y1, b1], [0, 0, d, h]); if (sides & 2) this.quad([a0, y0, b0], [a0, y0, b1], [a0, y1, b1], [a0, y1, b0], [0, 0, d, h]);
    if (sides & 4) this.quad([a0, y1, b1], [a1, y1, b1], [a1, y1, b0], [a0, y1, b0], [0, 0, w, d]); if (sides & 8) { const s = this.shade * .45; this.quad([a0, y0, b0], [a1, y0, b0], [a1, y0, b1], [a0, y0, b1], [0, 0, w, d], s, s); }
    if (sides & 16) this.quad([a0, y0, b1], [a1, y0, b1], [a1, y1, b1], [a0, y1, b1], [0, 0, w, h]); if (sides & 32) this.quad([a1, y0, b0], [a0, y0, b0], [a0, y1, b0], [a1, y1, b0], [0, 0, w, h]);
  }
  /** Thin round bar from p to q. The card makes it wider far off, so that it does not flicker: that is what the second number of its uv is for. */
  tube(p: P3, q: P3, r: number, n = 3) {
    let d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]]; const l = Math.hypot(d[0], d[1], d[2]) || 1; d = d.map(v => v / l); const e = Math.abs(d[1]) < .9 ? [d[2], 0, -d[0]] : [1, 0, 0], m = Math.hypot(e[0], e[1], e[2]); for (let i = 0; i < 3; i++) e[i] /= m; let f = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]]; const g = Math.hypot(...f as P3); f = f.map(v => v / g); const i0 = this.to.n;
    for (let i = 0; i < n; i++) { const t = (i + .25) / n * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), x = e[0] * c + f[0] * s, y = e[1] * c + f[1] * s, z = e[2] * c + f[2] * s; this.v(p[0] + x * r, p[1] + y * r, p[2] + z * r, x, y, z, 0, -1 - r); this.v(q[0] + x * r, q[1] + y * r, q[2] + z * r, x, y, z, l, -1 - r); }
    for (let i = 0; i < n; i++) { const a = i0 + i * 2, b = i0 + (i + 1) % n * 2; this.to.ix.push(a, b, b + 1, a, b + 1, a + 1); }
  }
  /** Round upright thing with a lid. */
  drum(a: number, y0: number, b: number, r0: number, y1: number, r1: number, n = 10, lid = true) {
    const i0 = this.to.n; for (let i = 0; i <= n; i++) { const t = i / n * Math.PI * 2, c = Math.cos(t), s = Math.sin(t); this.v(a + c * r0, y0, b + s * r0, c, 0, s, t * r0, 0, this.shade * .6); this.v(a + c * r1, y1, b + s * r1, c, 0, s, t * r0, y1 - y0); } for (let i = 0; i < n; i++) { const k = i0 + i * 2; this.to.ix.push(k, k + 1, k + 3, k, k + 3, k + 2); }
    if (lid) { const j = this.to.n; for (let i = 0; i < n; i++) { const t = i / n * Math.PI * 2; this.v(a + Math.cos(t) * r1, y1, b + Math.sin(t) * r1, 0, 1, 0, Math.cos(t) * r1 + 9, Math.sin(t) * r1 + 9); } for (let i = 2; i < n; i++) this.to.ix.push(j, j + i, j + i - 1); }
  }
  /** Flat sheet with holes, in tile metres (x z x z ...), at height y; up or down. */
  flat(rings: number[][], y: number, up = true, shade = this.shade, edge?: (x: number, z: number) => number) {
    const xz = rings.flat(), holes: number[] = []; let n = 0; for (const r of rings.slice(0, -1)) { n += r.length / 2; holes.push(n); } const T = earcut(xz, holes), t = this.to, i0 = t.n;
    for (let k = 0; k < xz.length; k += 2) { t.pos.push(xz[k], y, xz[k + 1]); t.nor.push(0, up ? 127 : -127, 0, (edge ? edge(xz[k], xz[k + 1]) : shade) * 127); t.paint.push(...this.c, this.k + 16 * Math.round(this.glow)); t.uv.push(xz[k] + 300, xz[k + 1] + 300); if (t.piv) { t.piv.push(...this.piv); t.mot!.push(...this.mot); } }
    for (let k = 0; k < T.length; k += 3) { const [a, b, c] = [T[k], T[k + 1], T[k + 2]], s = (xz[b * 2] - xz[a * 2]) * (xz[c * 2 + 1] - xz[a * 2 + 1]) - (xz[b * 2 + 1] - xz[a * 2 + 1]) * (xz[c * 2] - xz[a * 2]); if (s < 0 === up) t.ix.push(i0 + a, i0 + b, i0 + c); else t.ix.push(i0 + a, i0 + c, i0 + b); }
  }
  /** Sheet over uneven ground: corners x y z in tile metres, a fan. */
  fan(p: number[]) { const t = this.to, i0 = t.n, n = p.length / 3; for (let k = 0; k < n; k++) { t.pos.push(p[k * 3], p[k * 3 + 1], p[k * 3 + 2]); t.nor.push(0, 127, 0, this.shade * 127); t.paint.push(...this.c, this.k + 16 * Math.round(this.glow)); t.uv.push(p[k * 3] + 300, p[k * 3 + 2] + 300); } let s = 0; for (let k = 0; k < n; k++) { const q = (k + 1) % n; s += p[k * 3] * p[q * 3 + 2] - p[q * 3] * p[k * 3 + 2]; } for (let k = 2; k < n; k++) s < 0 ? t.ix.push(i0, i0 + k - 1, i0 + k) : t.ix.push(i0, i0 + k, i0 + k - 1); }
}
