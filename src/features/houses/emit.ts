/** Writes a mesh, vertex by vertex, into typed arrays. Runs about a million times a tile, so: no objects, no spreads.
 *  A frame is a wall seen from outside: u to the right, v up (world height), w out of the wall. */
import type { Mesh } from '../../core/tile';
/** What a surface is made of; 0..11 are pictures in public/houses/skin.webp, the rest is drawn by the shader (material.ts). */
export const CLAP = 0, SCALE = 1, STUCCO = 2, PAINT = 3, GRAVEL = 4, CONC = 5, TILE = 6, ASPH = 7, BRICK = 8, SLAT = 9, SHAKE = 10, PANEL = 11, METAL = 12, GARAGE = 13, DOOR = 14, DARK = 15, GLASS = 16, CELL = 32, /** Added to CELL: a side wall with a few odd things on it (see `spare`). */ ODD = 32;
/** Window patterns, added to GLASS. */
export const HUNG = 0, HUNG2 = 1, LITES = 2, TRIPLE = 3, SLIDER = 4, FIXED = 5, CASE = 6, SHOPPY = 7;
const F0 = 0, F1 = 0xffff, F2 = 0xffffffff, F3 = 0xffff0000;
export const pack = (x: number, y: number, z: number) => ((x * 127) & 255) | (((y * 127) & 255) << 8) | (((z * 127) & 255) << 16);
const UP = pack(0, 1, 0), DOWN = pack(0, -1, 0);
export class Out {
  P = new Float32Array(3 << 16); N = new Uint32Array(1 << 16); C = new Uint32Array(1 << 16); F = new Uint32Array(1 << 16); Q = new Uint32Array(1 << 16); I = new Uint32Array(3 << 16); v = 0; i = 0;
  /** Colour (r | g << 8 | b << 16 | extra << 24), material word (id | a << 8 | b << 16 | seed << 24), light that reaches the place (0..1). */
  col = 0; mat = 0; ao = 127 << 24;
  ox = 0; oz = 0; ux = 1; uz = 0; nx = 0; nz = 1; pn = 0; pb = 0; pr = 0; pl = 0;
  reset() { this.v = this.i = 0; }
  room(v: number) { if (this.v + v < this.N.length) return; const g = (a: any, k = 2) => { const b = new a.constructor(a.length * k); b.set(a); return b; }; this.P = g(this.P); this.N = g(this.N); this.C = g(this.C); this.F = g(this.F); this.Q = g(this.Q); this.I = g(this.I); }
  light(a: number) { this.ao = Math.max(1, a * 127) << 24; }
  paint(col: number, mat: number) { this.col = col; this.mat = mat; }
  /** Stand in front of a wall: its left end and the way to its right end. */
  frame(ox: number, oz: number, ux: number, uz: number) { this.ox = ox; this.oz = oz; this.ux = ux; this.uz = uz; const nx = this.nx = -uz, nz = this.nz = ux; this.pn = pack(nx, 0, nz); this.pb = pack(-nx, 0, -nz); this.pr = pack(ux, 0, uz); this.pl = pack(-ux, 0, -uz); }
  private at(u: number, y: number, w: number, n: number, q: number) { const v = this.v++, k = v * 3, P = this.P; P[k] = this.ox + u * this.ux + w * this.nx; P[k + 1] = y; P[k + 2] = this.oz + u * this.uz + w * this.nz; this.N[v] = n; this.C[v] = this.col; this.F[v] = this.mat; this.Q[v] = q; }
  private put(x: number, y: number, z: number, n: number, q: number) { const v = this.v++, k = v * 3, P = this.P; P[k] = x; P[k + 1] = y; P[k + 2] = z; this.N[v] = n; this.C[v] = this.col; this.F[v] = this.mat; this.Q[v] = q; }
  private four() { const v = this.v - 4, i = this.i, I = this.I; I[i] = v; I[i + 1] = v + 1; I[i + 2] = v + 2; I[i + 3] = v; I[i + 4] = v + 2; I[i + 5] = v + 3; this.i = i + 6; }
  /** Facing out of the wall. */
  rect(u0: number, u1: number, v0: number, v1: number, w: number) { const n = this.pn | this.ao; this.at(u0, v0, w, n, F0); this.at(u1, v0, w, n, F1); this.at(u1, v1, w, n, F2); this.at(u0, v1, w, n, F3); this.four(); }
  /** The same with the windows of a CELL surface: across and rows of them. */
  cells(u0: number, u1: number, v0: number, v1: number, w: number, across: number, rows: number, from = 0) { const n = this.pn | this.ao, a = from * 2047 | 0, b = (from + across) * 2047 | 0, c = (rows * 2047 | 0) << 16; this.at(u0, v0, w, n, a); this.at(u1, v0, w, n, b); this.at(u1, v1, w, n, b | c); this.at(u0, v1, w, n, a | c); this.four(); }
  /** A side wall that is nobody's front, one piece from v0 to v1: `across` by `rows` cells and a strip of `strip` metres at the head that stays bare (and 45 cm at the foot). In which cells there is a small window, a vent, a patch or a pipe, material.ts works out from the seed. No corners more than a blank wall. */
  spare(u0: number, u1: number, v0: number, v1: number, m: number, seed: number, across: number, rows: number, strip: number) { const h = (v1 - strip - v0 - .45) / rows, n = this.pn | this.ao, b = across * 2047 | 0, c = ((16 - rows - .45 / h) * 2047 | 0) << 16, d = ((16 + strip / h) * 2047 | 0) << 16; this.mat = CELL + ODD + m | Math.min(255, (u1 - u0) / across * 20 + .5) << 8 | Math.min(255, h * 40 + .5) << 16 | seed << 24; this.at(u0, v0, 0, n, c); this.at(u1, v0, 0, n, b | c); this.at(u1, v1, 0, n, b | d); this.at(u0, v1, 0, n, d); this.four(); }
  /** Any four corners in the wall's plane. */
  poly4(u0: number, v0: number, u1: number, v1: number, u2: number, v2: number, u3: number, v3: number, w: number) { const n = this.pn | this.ao; this.at(u0, v0, w, n, F0); this.at(u1, v1, w, n, F1); this.at(u2, v2, w, n, F2); this.at(u3, v3, w, n, F3); this.four(); }
  /** Facing into the wall. */
  back(u0: number, u1: number, v0: number, v1: number, w: number) { const n = this.pb | this.ao; this.at(u1, v0, w, n, F0); this.at(u0, v0, w, n, F1); this.at(u0, v1, w, n, F2); this.at(u1, v1, w, n, F3); this.four(); }
  /** Facing right (s = 1) or left (s = -1). */
  side(s: number, u: number, v0: number, v1: number, w0: number, w1: number) { const n = (s > 0 ? this.pr : this.pl) | this.ao, a = s > 0 ? w1 : w0, b = s > 0 ? w0 : w1; this.at(u, v0, a, n, F0); this.at(u, v0, b, n, F1); this.at(u, v1, b, n, F2); this.at(u, v1, a, n, F3); this.four(); }
  /** Facing up (s = 1) or down (s = -1). */
  flat(s: number, v: number, u0: number, u1: number, w0: number, w1: number) { const n = (s > 0 ? UP : DOWN) | this.ao, a = s > 0 ? u0 : u1, b = s > 0 ? u1 : u0; this.at(a, v, w1, n, F0); this.at(b, v, w1, n, F1); this.at(b, v, w0, n, F2); this.at(a, v, w0, n, F3); this.four(); }
  /** Sides to draw: 1 front, 2 back, 4 right, 8 left, 16 top, 32 bottom. */
  box(u0: number, u1: number, v0: number, v1: number, w0: number, w1: number, m = 61) { if (m & 1) this.rect(u0, u1, v0, v1, w1); if (m & 2) this.back(u0, u1, v0, v1, w0); if (m & 4) this.side(1, u1, v0, v1, w0, w1); if (m & 8) this.side(-1, u0, v0, v1, w0, w1); if (m & 16) this.flat(1, v1, u0, u1, w0, w1); if (m & 32) this.flat(-1, v0, u0, u1, w0, w1); }
  /** Four corners anywhere, anticlockwise from outside, in (u, v, w). */
  quad(u0: number, v0: number, w0: number, u1: number, v1: number, w1: number, u2: number, v2: number, w2: number, u3: number, v3: number, w3: number) {
    const ax = u1 - u0, ay = v1 - v0, az = w1 - w0, bx = u3 - u0, by = v3 - v0, bz = w3 - w0; let a = ay * bz - az * by, b = az * bx - ax * bz, c = ax * by - ay * bx; const l = Math.sqrt(a * a + b * b + c * c) || 1; a /= l; b /= l; c /= l;
    const n = pack(a * this.ux + c * this.nx, b, a * this.uz + c * this.nz) | this.ao; this.at(u0, v0, w0, n, F0); this.at(u1, v1, w1, n, F1); this.at(u2, v2, w2, n, F2); this.at(u3, v3, w3, n, F3); this.four();
  }
  /** For see-through sheets: the pattern runs nu times across and nv times up (at most 128). */
  uvs(u0: number, u1: number, v0: number, v1: number, w: number, nu: number, nv: number) { this.free(u0, v0, w, u1, v0, w, u1, v1, w, u0, v1, w, nu, nv); }
  free(u0: number, v0: number, w0: number, u1: number, v1: number, w1: number, u2: number, v2: number, w2: number, u3: number, v3: number, w3: number, nu: number, nv: number) { const v = this.v; this.quad(u0, v0, w0, u1, v1, w1, u2, v2, w2, u3, v3, w3); const a = Math.min(65535, nu * 512) | 0, b = Math.min(65535, nv * 512) << 16, Q = this.Q; Q[v] = 0; Q[v + 1] = a; Q[v + 2] = a | b; Q[v + 3] = b; }
  tri(u0: number, v0: number, w0: number, u1: number, v1: number, w1: number, u2: number, v2: number, w2: number) {
    const ax = u1 - u0, ay = v1 - v0, az = w1 - w0, bx = u2 - u0, by = v2 - v0, bz = w2 - w0; let a = ay * bz - az * by, b = az * bx - ax * bz, c = ax * by - ay * bx; const l = Math.sqrt(a * a + b * b + c * c) || 1; a /= l; b /= l; c /= l;
    const n = pack(a * this.ux + c * this.nx, b, a * this.uz + c * this.nz) | this.ao, i = this.i, I = this.I, v = this.v; this.at(u0, v0, w0, n, F0); this.at(u1, v1, w1, n, F1); this.at(u2, v2, w2, n, F2); I[i] = v; I[i + 1] = v + 1; I[i + 2] = v + 2; this.i = i + 3;
  }
  /** A flat polygon (x, z pairs) with triangles from earcut, at one height or at a height for each corner. */
  plate(xz: ArrayLike<number>, tri: ArrayLike<number>, y: number | ArrayLike<number>, up = true) {
    const o = this.v, fixed = typeof y === 'number'; this.room(xz.length); let n = (up ? UP : DOWN) | this.ao;
    if (!fixed && tri.length) { const a = tri[0], b = tri[1], c = tri[2], Y = y as ArrayLike<number>, ux = xz[b * 2] - xz[a * 2], uy = Y[b] - Y[a], uz = xz[b * 2 + 1] - xz[a * 2 + 1], vx = xz[c * 2] - xz[a * 2], vy = Y[c] - Y[a], vz = xz[c * 2 + 1] - xz[a * 2 + 1]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1, s = ny < 0 ? -1 : 1; n = pack(nx * s / l, ny * s / l, nz * s / l) | this.ao; }
    for (let k = 0; k < xz.length; k += 2) this.put(xz[k], fixed ? y as number : (y as ArrayLike<number>)[k >> 1], xz[k + 1], n, 0);
    const I = this.I; let i = this.i; for (let k = 0; k < tri.length; k += 3) { const a = tri[k], b = tri[k + 1], c = tri[k + 2], s = (xz[b * 2 + 1] - xz[a * 2 + 1]) * (xz[c * 2] - xz[a * 2]) - (xz[b * 2] - xz[a * 2]) * (xz[c * 2 + 1] - xz[a * 2 + 1]) > 0; I[i++] = o + a; if (s === up) { I[i++] = o + b; I[i++] = o + c; } else { I[i++] = o + c; I[i++] = o + b; } } this.i = i;
  }
  /** Runs a profile (w, v pairs, from the foot up) along a path of n points (x, z, and the mitre mx, mz for each), in the order the walls run (outside on the side of (dz, -dx)). */
  sweep(path: ArrayLike<number>, n: number, prof: ArrayLike<number>, y: number, caps = 3) {
    const m = prof.length >> 1; this.room(n * m * 4 + 40);
    for (let s = 0; s < n - 1; s++) {
      const a = s * 4, b = a + 4, dx = path[b] - path[a], dz = path[b + 1] - path[a + 1], l = Math.sqrt(dx * dx + dz * dz); if (l < .01) continue; const nx = dz / l, nz = -dx / l;
      for (let j = 0; j < m - 1; j++) {
        const w0 = prof[j * 2], v0 = prof[j * 2 + 1], w1 = prof[j * 2 + 2], v1 = prof[j * 2 + 3], dw = w1 - w0, dv = v1 - v0, q = Math.sqrt(dw * dw + dv * dv) || 1, no = dv / q, nv = -dw / q, N = pack(nx * no, nv, nz * no) | this.ao;
        this.put(path[b] + path[b + 2] * w0, y + v0, path[b + 1] + path[b + 3] * w0, N, F0); this.put(path[a] + path[a + 2] * w0, y + v0, path[a + 1] + path[a + 3] * w0, N, F1); this.put(path[a] + path[a + 2] * w1, y + v1, path[a + 1] + path[a + 3] * w1, N, F2); this.put(path[b] + path[b + 2] * w1, y + v1, path[b + 1] + path[b + 3] * w1, N, F3); this.four();
      }
    }
    for (let e = 0; e < 2; e++) if (caps & (1 << e)) {                   // close the ends: a fan
      const k = (e ? n - 1 : 0) * 4, p = (e ? n - 2 : 1) * 4, dx = path[k] - path[p], dz = path[k + 1] - path[p + 1], l = Math.sqrt(dx * dx + dz * dz) || 1, N = pack(dx / l, 0, dz / l) | this.ao, o = this.v; for (let j = 0; j < m; j++) this.put(path[k] + path[k + 2] * prof[j * 2], y + prof[j * 2 + 1], path[k + 1] + path[k + 3] * prof[j * 2], N, F0);
      const I = this.I; let i = this.i; for (let j = 1; j < m - 1; j++) { I[i++] = o; if (e) { I[i++] = o + j; I[i++] = o + j + 1; } else { I[i++] = o + j + 1; I[i++] = o + j; } } this.i = i;
    }
  }
  done(): Mesh | null {
    const v = this.v; if (!v) return null; const u8 = (a: Uint32Array) => new Uint8Array(a.slice(0, v).buffer);
    return { attrs: { position: { array: this.P.slice(0, v * 3), size: 3 }, normal: { array: new Int8Array(this.N.slice(0, v).buffer), size: 4, norm: true }, color: { array: u8(this.C), size: 4, norm: true }, info: { array: u8(this.F), size: 4, norm: true }, uv: { array: new Uint16Array(this.Q.slice(0, v).buffer), size: 2, norm: true } }, index: this.I.slice(0, this.i) };
  }
}
/** Holes in a stretch of wall, left to right. */
export const holes = { n: 0, a: new Float64Array(64), b: new Float64Array(64), s: new Float64Array(64), t: new Float64Array(64), add(a: number, b: number, s: number, t: number) { const n = this.n++; this.a[n] = a; this.b[n] = b; this.s[n] = s; this.t[n] = t; } };
/** A stretch of wall with the holes cut out of it (and the list emptied). */
export function wall(o: Out, u0: number, u1: number, v0: number, v1: number, w = 0) {
  const h = holes, n = h.n; h.n = 0; o.room(n * 12 + 8); let u = u0;
  for (let k = 0; k < n; k++) { const a = h.a[k], b = h.b[k], s = h.s[k], t = h.t[k]; if (a > u + .004) o.rect(u, a, v0, v1, w); if (s > v0 + .004) o.rect(a, b, v0, s, w); if (t < v1 - .004) o.rect(a, b, t, v1, w); u = b; }
  if (u1 > u + .004) o.rect(u, u1, v0, v1, w);
}
