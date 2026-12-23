/** Puts walls together: a growing mesh, runs of wall that go on round gentle bends, mouldings with mitred corners, boxes, beams. Metres from the tile's corner. */
import type { Mesh } from '../../core/tile'; import { ID, type StyleName } from './styles';
export type RGB = [number, number, number];
/** A stretch of wall without a sharp corner. s = metres from its start; cu = cell number at each point where the wall is folded into bays. */
export interface Run { x: number[]; z: number[]; s: number[]; nx: number[]; nz: number[]; L: number; face: number; cover: number; cu?: number[] }
export interface Ring { x: number[]; z: number[]; nx: number[]; nz: number[]; l: number[]; face: number[]; cover: number[]; n: number }
let cap = 1 << 16, P = new Float32Array(cap * 3), N = new Int8Array(cap * 4), C = new Float32Array(cap * 2), K = new Uint32Array(cap * 4), TR = new Uint32Array(cap), I = new Uint32Array(cap * 2), v = 0, i = 0;
let kd = 0, kw = 0, ks = 0, kc = 0, kt = 0, sty = 0, seed = 0, sky = 0, pane = 0, odd = 0; const byte = (a: number) => a < 0 ? 0 : a > 255 ? 255 : a | 0;
export const begin = () => { v = i = 0; }, verts = () => v;
export function finish(): Mesh { return { attrs: { position: { array: P.slice(0, v * 3), size: 3 }, normal: { array: N.slice(0, v * 4), size: 4, norm: true }, cell: { array: C.slice(0, v * 2), size: 2 }, pk: { array: K.slice(0, v * 4), size: 4 }, trim: { array: new Uint8Array(TR.slice(0, v).buffer), size: 4, norm: true } }, index: I.slice(0, i) }; }
function grow() { cap *= 2; const g = <A extends Float32Array | Int8Array | Uint32Array>(a: A): A => { const b = new (a.constructor as any)(a.length * 2); b.set(a); return b; }; P = g(P); N = g(N) as any; C = g(C); K = g(K); TR = g(TR); I = g(I); }
export const setSeed = (s: number, skyline: number) => { seed = byte(s * 255); sky = byte(skyline / 2); ks = sty | seed << 8 | sky << 16 | odd << 24; };
export const style = (n: StyleName) => { sty = ID[n]; ks = sty | seed << 8 | sky << 16 | odd << 24; };
/** From now on walls with a few odd things on them, in cells the shader picks by this number (1..255); 0 = no more of that. */
export const oddly = (n: number) => { odd = n; ks = sty | seed << 8 | sky << 16 | odd << 24; };
export const colour = (c: RGB) => { kc = (byte(c[0]) | byte(c[1]) << 8 | byte(c[2]) << 16) >>> 0; }, trim = (c: RGB) => { kt = (byte(c[0]) | byte(c[1]) << 8 | byte(c[2]) << 16 | 255 - pane << 24) >>> 0; };
/** Colour of the glass from now on: 0 = the style's own, else a number of GLASS (styles.ts). */
export const tint = (n: number) => { pane = n; kt = (kt & 0xffffff | 255 - n << 24) >>> 0; };
export const cell = (w: number, h: number) => { kd = (Math.min(65535, w * 1000 + .5 | 0) | Math.min(65535, h * 1000 + .5 | 0) << 16) >>> 0; }, hole = (x0: number, x1: number, y0: number, y1: number) => { kw = (byte(x0 * 255 + .5) | byte(x1 * 255 + .5) << 8 | byte(y0 * 255 + .5) << 16 | byte(y1 * 255 + .5) << 24) >>> 0; }, plain = () => { cell(1, 1); kw = 0; };
/** Corners a b (foot) c d (head), each x y z u v; the front is on the side of the normal; sa, sb = light at foot and head (0..1). */
export function quad(ax: number, ay: number, az: number, au: number, av: number, bx: number, by: number, bz: number, bu: number, bv: number, cx: number, cy: number, cz: number, cu: number, cv: number, dx: number, dy: number, dz: number, du: number, dv: number, nx: number, ny: number, nz: number, sa = 1, sb = 1) {
  if (v + 4 > cap || i + 6 > I.length) grow(); let p = v * 3; P[p++] = ax; P[p++] = ay; P[p++] = az; P[p++] = bx; P[p++] = by; P[p++] = bz; P[p++] = cx; P[p++] = cy; P[p++] = cz; P[p++] = dx; P[p++] = dy; P[p] = dz;
  p = v * 2; C[p++] = au; C[p++] = av; C[p++] = bu; C[p++] = bv; C[p++] = cu; C[p++] = cv; C[p++] = du; C[p] = dv; const X = nx * 127, Y = ny * 127, Z = nz * 127, a = sa * 127, b = sb * 127;
  for (let k = 0, q = v * 4; k < 4; k++, q += 4) { N[q] = X; N[q + 1] = Y; N[q + 2] = Z; N[q + 3] = k < 2 ? a : b; K[q] = kd; K[q + 1] = kw; K[q + 2] = ks; K[q + 3] = kc; TR[v + k] = kt; }
  const ex = cx - ax, ey = cy - ay, ez = cz - az, fx = bx - dx, fy = by - dy, fz = bz - dz, out = (ey * fz - ez * fy) * nx + (ez * fx - ex * fz) * ny + (ex * fy - ey * fx) * nz;
  if (out > 0) { I[i++] = v; I[i++] = v + 2; I[i++] = v + 1; I[i++] = v; I[i++] = v + 3; I[i++] = v + 2; } else { I[i++] = v; I[i++] = v + 1; I[i++] = v + 2; I[i++] = v; I[i++] = v + 2; I[i++] = v + 3; } v += 4;
}
/** Any flat shape: points x y z, triangles, cells in metres on the ground plan. */
export function sheet(pts: number[], tri: ArrayLike<number>, nx: number, ny: number, nz: number, s = 1, cells?: number[]) {
  const n = pts.length / 3; while (v + n > cap || i + tri.length > I.length) grow(); const o = v; for (let k = 0; k < n; k++, v++) { P[v * 3] = pts[k * 3]; P[v * 3 + 1] = pts[k * 3 + 1]; P[v * 3 + 2] = pts[k * 3 + 2]; C[v * 2] = cells ? cells[k * 2] : pts[k * 3]; C[v * 2 + 1] = cells ? cells[k * 2 + 1] : pts[k * 3 + 2]; const q = v * 4; N[q] = nx * 127; N[q + 1] = ny * 127; N[q + 2] = nz * 127; N[q + 3] = s * 127; K[q] = kd; K[q + 1] = kw; K[q + 2] = ks; K[q + 3] = kc; TR[v] = kt; }
  for (let k = 0; k < tri.length; k += 3) { const a = tri[k], b = tri[k + 1], c = tri[k + 2], ux = pts[b * 3] - pts[a * 3], uy = pts[b * 3 + 1] - pts[a * 3 + 1], uz = pts[b * 3 + 2] - pts[a * 3 + 2], wx = pts[c * 3] - pts[a * 3], wy = pts[c * 3 + 1] - pts[a * 3 + 1], wz = pts[c * 3 + 2] - pts[a * 3 + 2], up = (uy * wz - uz * wy) * nx + (uz * wx - ux * wz) * ny + (ux * wy - uy * wx) * nz; I[i++] = o + a; I[i++] = o + (up > 0 ? b : c); I[i++] = o + (up > 0 ? c : b); }
}
/** Which piece of a run holds u. */
const seg = (r: Run, u: number) => { let k = 0; while (k < r.s.length - 2 && r.s[k + 1] <= u) k++; return k; };
export function at(r: Run, u: number, out = 0): [number, number, number, number] { const k = seg(r, u), f = (u - r.s[k]) / (r.s[k + 1] - r.s[k]); return [r.x[k] + (r.x[k + 1] - r.x[k]) * f + r.nx[k] * out, r.z[k] + (r.z[k + 1] - r.z[k]) * f + r.nz[k] * out, r.nx[k], r.nz[k]]; }
/** Wall between u0 and u1, y0 and y1, with cells c0..c1 by v0..v1. */
export function wall(r: Run, u0: number, u1: number, y0: number, y1: number, c0: number, c1: number, v0: number, v1: number, sa = 1, sb = 1) {
  if (u1 - u0 < .01 || y1 - y0 < .01) return; const g = (c1 - c0) / (u1 - u0);
  for (let k = seg(r, u0); k < r.nx.length; k++) {
    const a = Math.max(u0, r.s[k]), b = Math.min(u1, r.s[k + 1]); if (b - a < .002) { if (r.s[k] >= u1) break; continue; } const l = r.s[k + 1] - r.s[k], f = (a - r.s[k]) / l, h = (b - r.s[k]) / l, dx = r.x[k + 1] - r.x[k], dz = r.z[k + 1] - r.z[k], ca = r.cu ? r.cu[k] + (r.cu[k + 1] - r.cu[k]) * f : c0 + (a - u0) * g, cb = r.cu ? r.cu[k] + (r.cu[k + 1] - r.cu[k]) * h : c0 + (b - u0) * g, xa = r.x[k] + dx * f, za = r.z[k] + dz * f, xb = r.x[k] + dx * h, zb = r.z[k] + dz * h;
    quad(xa, y0, za, ca, v0, xb, y0, zb, cb, v0, xb, y1, zb, cb, v1, xa, y1, za, ca, v1, r.nx[k], 0, r.nz[k], sa, sb);
  }
}
/** Blank wall; the pen must hold a style. Texture runs on in metres. */
export function solid(r: Run, u0: number, u1: number, y0: number, y1: number, datum: number, foot = false) { const cu = r.cu; r.cu = undefined; plain(); if (foot && y1 - y0 > 4.5) { wall(r, u0, u1, y0, y0 + 3.4, u0, u1, y0 - datum, y0 + 3.4 - datum, .66, 1); y0 += 3.4; foot = false; } wall(r, u0, u1, y0, y1, u0, u1, y0 - datum, y1 - datum, foot ? .66 : 1, 1); r.cu = cu; }
/** Box standing out from the wall, u = its middle. Faces: front and both sides, and t(op), b(ottom). */
export function box(r: Run, u: number, w: number, out: number, y0: number, y1: number, top = false, bottom = false, from = 0) {
  const k = seg(r, Math.min(Math.max(u, 0), r.L)), l = r.s[k + 1] - r.s[k], tx = (r.x[k + 1] - r.x[k]) / l, tz = (r.z[k + 1] - r.z[k]) / l, nx = r.nx[k], nz = r.nz[k], a = u - r.s[k] - w / 2, b = a + w, x0 = r.x[k] + tx * a, z0 = r.z[k] + tz * a, x1 = r.x[k] + tx * b, z1 = r.z[k] + tz * b, X0 = x0 + nx * out, Z0 = z0 + nz * out, X1 = x1 + nx * out, Z1 = z1 + nz * out; x0b = x0 + nx * from; z0b = z0 + nz * from; x1b = x1 + nx * from; z1b = z1 + nz * from;
  const d = out - from; quad(X0, y0, Z0, u, y0, X1, y0, Z1, u + w, y0, X1, y1, Z1, u + w, y1, X0, y1, Z0, u, y1, nx, 0, nz); quad(x0b, y0, z0b, u - d, y0, X0, y0, Z0, u, y0, X0, y1, Z0, u, y1, x0b, y1, z0b, u - d, y1, -tx, 0, -tz, .8, .9); quad(X1, y0, Z1, u, y0, x1b, y0, z1b, u + d, y0, x1b, y1, z1b, u + d, y1, X1, y1, Z1, u, y1, tx, 0, tz, .8, .9);
  if (top) quad(X0, y1, Z0, u, 0, X1, y1, Z1, u + w, 0, x1b, y1, z1b, u + w, d, x0b, y1, z0b, u, d, 0, 1, 0); if (bottom) quad(X0, y0, Z0, u, 0, X1, y0, Z1, u + w, 0, x1b, y0, z1b, u + w, d, x0b, y0, z0b, u, d, 0, -1, 0, .6, .5);
}
let x0b = 0, z0b = 0, x1b = 0, z1b = 0;
/** Box on its own: middle, half sizes along its direction (dx, dz) and across, from y0 to y1. */
export function block(x: number, z: number, dx: number, dz: number, a: number, b: number, y0: number, y1: number, unit = false, bottom = false) {
  const q = [[-a, -b], [a, -b], [a, b], [-a, b]].map(([p, o]) => [x + dx * p - dz * o, z + dz * p + dx * o]), h = y1 - y0;
  for (let k = 0; k < 4; k++) { const [ax, az] = q[k], [bx, bz] = q[(k + 1) % 4], w = k & 1 ? b * 2 : a * 2, nx = (bz - az) / w, nz = -(bx - ax) / w, U = unit ? 1 : w, V = unit ? 1 : h; if (unit) cell(w, h); quad(ax, y0, az, 0, 0, bx, y0, bz, U, 0, bx, y1, bz, U, V, ax, y1, az, 0, V, nx, 0, nz, .8, 1); }
  if (unit) cell(a * 2, b * 2); const U = unit ? 1 : a * 2, V = unit ? 1 : b * 2; for (const y of bottom ? [y1, y0] : [y1]) quad(q[0][0], y, q[0][1], 0, 0, q[1][0], y, q[1][1], U, 0, q[2][0], y, q[2][1], U, V, q[3][0], y, q[3][1], 0, V, 0, y === y1 ? 1 : -1, 0);
}
/** Round thing: drum with a flat or pointed lid. */
export function drum(x: number, z: number, r: number, y0: number, y1: number, tip = 0, n = 10, r1 = r) {
  for (let k = 0; k < n; k++) { const a = k / n * Math.PI * 2, b = (k + 1) / n * Math.PI * 2, m = (a + b) / 2, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), w = 2 * Math.PI * r / n; quad(x + ca * r, y0, z + sa * r, k * w, 0, x + cb * r, y0, z + sb * r, k * w + w, 0, x + cb * r1, y1, z + sb * r1, k * w + w, y1 - y0, x + ca * r1, y1, z + sa * r1, k * w, y1 - y0, Math.cos(m), 0, Math.sin(m), .8, 1); const f = tip ? r1 / Math.hypot(r1, tip) : 1, e = tip ? tip / Math.hypot(r1, tip) : 0; if (r1 > .01) quad(x + ca * r1, y1, z + sa * r1, 0, 0, x + cb * r1, y1, z + sb * r1, w, 0, x, y1 + tip, z, w / 2, r1, x, y1 + tip, z, w / 2, r1, Math.cos(m) * e, f, Math.sin(m) * e); }
}
/** Bar between two points in space, square, seen from all sides (3 faces when thin is set). */
export function bar(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, w: number, h = w) {
  let dx = x1 - x0, dy = y1 - y0, dz = z1 - z0; const l = Math.hypot(dx, dy, dz) || 1; dx /= l; dy /= l; dz /= l; let sx = -dz, sz = dx; const q = Math.hypot(sx, sz); if (q < .01) { sx = 1; sz = 0; } else { sx /= q; sz /= q; } const ux = -dy * sz, uy = dx * sz - dz * sx, uz = dy * sx, S = Math.sign(uy) || 1, a = w / 2, b = h / 2;
  const f = (nx: number, ny: number, nz: number, px: number, py: number, pz: number, d: number, e: number) => { const ox = nx * d, oy = ny * d, oz = nz * d, ex = px * e, ey = py * e, ez = pz * e; quad(x0 + ox - ex, y0 + oy - ey, z0 + oz - ez, 0, 0, x1 + ox - ex, y1 + oy - ey, z1 + oz - ez, l, 0, x1 + ox + ex, y1 + oy + ey, z1 + oz + ez, l, e * 2, x0 + ox + ex, y0 + oy + ey, z0 + oz + ez, 0, e * 2, nx, ny, nz); };
  const UX = ux * S, UY = uy * S, UZ = uz * S; f(sx, 0, sz, UX, UY, UZ, a, b); f(-sx, 0, -sz, UX, UY, UZ, a, b); f(UX, UY, UZ, sx, 0, sz, b, a); f(-UX, -UY, -UZ, sx, 0, sz, b, a);
}
/** A moulding along chosen walls of a ring: profile of [out, y], mitred at corners, closed at its ends. */
export function mould(g: Ring, on: (k: number) => boolean, prof: number[][], y: number) {
  plain(); const n = g.n; for (let k = 0; k < n; k++) {
    if (!on(k) || g.l[k] < .05) continue; const p = (k + n - 1) % n, q = (k + 1) % n, nx = g.nx[k], nz = g.nz[k], mit = (o: number): [number, number, boolean] => { if (!on(o)) return [nx, nz, true]; const c = nx * g.nx[o] + nz * g.nz[o]; if (c < -.2) return [nx, nz, true]; const f = 1 / (1 + c); return [(nx + g.nx[o]) * f, (nz + g.nz[o]) * f, false]; }, [ax, az, ea] = mit(p), [bx, bz, eb] = mit(q), x0 = g.x[k], z0 = g.z[k], x1 = g.x[q], z1 = g.z[q], tx = (x1 - x0) / g.l[k], tz = (z1 - z0) / g.l[k];
    for (let j = 0; j + 1 < prof.length; j++) { const [o0, h0] = prof[j], [o1, h1] = prof[j + 1], dl = Math.hypot(o1 - o0, h1 - h0) || 1, e = (h1 - h0) / dl, f = -(o1 - o0) / dl, dark = f < -.3 ? .7 : 1; quad(x0 + ax * o0, y + h0, z0 + az * o0, 0, h0, x1 + bx * o0, y + h0, z1 + bz * o0, g.l[k], h0, x1 + bx * o1, y + h1, z1 + bz * o1, g.l[k], h0 + dl, x0 + ax * o1, y + h1, z0 + az * o1, 0, h0 + dl, nx * e, f, nz * e, dark, dark);
      if (ea) quad(x0, y + h0, z0, 0, h0, x0 + nx * o0, y + h0, z0 + nz * o0, o0, h0, x0 + nx * o1, y + h1, z0 + nz * o1, o1, h1, x0, y + h1, z0, 0, h1, -tx, 0, -tz); if (eb) quad(x1, y + h0, z1, 0, h0, x1 + nx * o0, y + h0, z1 + nz * o0, o0, h0, x1 + nx * o1, y + h1, z1 + nz * o1, o1, h1, x1, y + h1, z1, 0, h1, tx, 0, tz); }
  }
}
/** Lids over and under the bays of a folded run. */
export function lids(o: Run, y0: number, y1: number, shift = false) { plain(); for (let k = shift ? 1 : 0; k + 3 < o.x.length; k += 4) for (const y of [y0, y1]) { const u = y === y1 ? 1 : -1; quad(o.x[k], y, o.z[k], 0, 0, o.x[k + 3], y, o.z[k + 3], 3, 0, o.x[k + 2], y, o.z[k + 2], 2, 1, o.x[k + 1], y, o.z[k + 1], 1, 1, 0, u, 0, .8, .8); } }
/** Slab along a wall from u0 to u1, standing out d metres, round gentle bends: top, front, underside. A rail (over .6 m high) is a front only; with `under` it also has an underside, which is a whole balcony seen from afar. */
export function slab(r: Run, u0: number, u1: number, d: number, y0: number, y1: number, ends = true, under = false) {
  for (let k = seg(r, u0); k < r.nx.length && r.s[k] < u1; k++) { const l = r.s[k + 1] - r.s[k], a = Math.max(0, (u0 - r.s[k]) / l), b = Math.min(1, (u1 - r.s[k]) / l), dx = r.x[k + 1] - r.x[k], dz = r.z[k + 1] - r.z[k], nx = r.nx[k], nz = r.nz[k], x0 = r.x[k] + dx * a, z0 = r.z[k] + dz * a, x1 = r.x[k] + dx * b, z1 = r.z[k] + dz * b, X0 = x0 + nx * d, Z0 = z0 + nz * d, X1 = x1 + nx * d, Z1 = z1 + nz * d, w = l * (b - a); if (w < .02) continue;
    quad(X0, y0, Z0, 0, y0, X1, y0, Z1, w, y0, X1, y1, Z1, w, y1, X0, y1, Z0, 0, y1, nx, 0, nz); if (y1 - y0 > .6 && !under) continue; if (!under) quad(X0, y1, Z0, 0, 0, X1, y1, Z1, w, 0, x1, y1, z1, w, d, x0, y1, z0, 0, d, 0, 1, 0); quad(X0, y0, Z0, 0, 0, X1, y0, Z1, w, 0, x1, y0, z1, w, d, x0, y0, z0, 0, d, 0, -1, 0, .55, .5);
    if (ends && !under) { const tx = dx / l, tz = dz / l; if (a > 0 || k === 0) quad(x0, y0, z0, 0, 0, X0, y0, Z0, d, 0, X0, y1, Z0, d, .2, x0, y1, z0, 0, .2, -tx, 0, -tz); if (b < 1 || k === r.nx.length - 1) quad(X1, y0, Z1, 0, 0, x1, y0, z1, d, 0, x1, y1, z1, d, .2, X1, y1, Z1, 0, .2, tx, 0, tz); } }
}
/** Cheeks, lid and underside of a bay that stands out d metres between u0 and u1 of a straight run. */
export function jut(r: Run, u0: number, u1: number, d: number, y0: number, y1: number, from = 0) {
  const [x0, z0, nx, nz] = at(r, u0 + 1e-4, from), [x1, z1] = at(r, u1 - 1e-4, from), e = d - from, X0 = x0 + nx * e, Z0 = z0 + nz * e, X1 = x1 + nx * e, Z1 = z1 + nz * e, tx = -nz, tz = nx, w = u1 - u0;
  quad(x0, y0, z0, 0, y0, X0, y0, Z0, e, y0, X0, y1, Z0, e, y1, x0, y1, z0, 0, y1, -tx, 0, -tz, .85, .95); quad(X1, y0, Z1, 0, y0, x1, y0, z1, e, y0, x1, y1, z1, e, y1, X1, y1, Z1, 0, y1, tx, 0, tz, .85, .95); quad(X0, y1, Z0, 0, 0, X1, y1, Z1, w, 0, x1, y1, z1, w, e, x0, y1, z0, 0, e, 0, 1, 0); quad(X0, y0, Z0, 0, 0, X1, y0, Z1, w, 0, x1, y0, z1, w, e, x0, y0, z0, 0, e, 0, -1, 0, .6, .5);
}
/** The ring drawn in by d metres (out when d < 0). Good for shapes without necks narrower than 2 d. */
export function inset(g: Ring, d: number): Ring {
  const pts = new Float32Array(g.n * 2); for (let k = 0; k < g.n; k++) { const p = (k + g.n - 1) % g.n, c = g.nx[k] * g.nx[p] + g.nz[k] * g.nz[p], f = d / Math.max(.45, 1 + c), lim = d > 0 ? Math.min(1, Math.min(g.l[k], g.l[p]) / d * .6) : 1, keep = c > .97 ? 1 : lim; pts[k * 2] = g.x[k] - (g.nx[k] + g.nx[p]) * f * keep; pts[k * 2 + 1] = g.z[k] - (g.nz[k] + g.nz[p]) * f * keep; }
  return ring(pts, Uint8Array.from(g.face, f => f === 2 ? 0 : f), new Float32Array(g.n));
}
/** Sloping walls from ring g at y0 to the same ring drawn in by d at y1. Cells in metres. */
export function slope(g: Ring, y0: number, y1: number, d: number) {
  const h = inset(g, d); if (h.n !== g.n) return; const rise = y1 - y0, sl = Math.hypot(rise, d); for (let k = 0; k < g.n; k++) { const q = (k + 1) % g.n, e = (g.l[k] - h.l[k]) / 2; quad(g.x[k], y0, g.z[k], 0, 0, g.x[q], y0, g.z[q], g.l[k], 0, h.x[q], y1, h.z[q], g.l[k] - e, sl, h.x[k], y1, h.z[k], e, sl, g.nx[k] * rise / sl, d / sl, g.nz[k] * rise / sl); }
}
/** Wall whose head follows a slope: top(x, z) = height there. Cells run on in metres / bw across and floors of fh up from y0. */
export function raked(r: Run, y0: number, top: (x: number, z: number) => number, bw: number, fh: number, v0 = 0) {
  const n = Math.max(1, Math.round(r.L / bw)), g = n / r.L; for (let k = 0; k < r.nx.length; k++) { const a = top(r.x[k], r.z[k]), b = top(r.x[k + 1], r.z[k + 1]); quad(r.x[k], y0, r.z[k], r.s[k] * g, v0, r.x[k + 1], y0, r.z[k + 1], r.s[k + 1] * g, v0, r.x[k + 1], b, r.z[k + 1], r.s[k + 1] * g, v0 + (b - y0) / fh, r.x[k], a, r.z[k], r.s[k] * g, v0 + (a - y0) / fh, r.nx[k], 0, r.nz[k]); }
}
/** Straight piece of a run, set out d metres. */
export function piece(r: Run, u0: number, u1: number, d: number): Run { const [x0, z0, nx, nz] = at(r, u0 + 1e-4, d), [x1, z1] = at(r, u1 - 1e-4, d); return { x: [x0, x1], z: [z0, z1], s: [0, u1 - u0], nx: [nx], nz: [nz], L: u1 - u0, face: r.face, cover: r.cover }; }
/** Clean ring: no walls of no length. */
export function ring(pts: Float32Array, face: Uint8Array, cover: Float32Array): Ring {
  const g: Ring = { x: [], z: [], nx: [], nz: [], l: [], face: [], cover: [], n: 0 }, n = pts.length / 2; for (let k = 0; k < n; k++) { const q = (k + 1) % n, x = pts[k * 2], z = pts[k * 2 + 1], dx = pts[q * 2] - x, dz = pts[q * 2 + 1] - z, l = Math.hypot(dx, dz); if (l < .03) continue; g.x.push(x); g.z.push(z); g.l.push(l); g.nx.push(dz / l); g.nz.push(-dx / l); g.face.push(face[k]); g.cover.push(cover[k]); g.n++; } return g;
}
/** Cuts a ring into runs at corners sharper than 30 degrees and where what the wall looks onto changes. */
export function runs(g: Ring): Run[] {
  const n = g.n, cut: number[] = []; for (let k = 0; k < n; k++) { const p = (k + n - 1) % n; if (g.nx[k] * g.nx[p] + g.nz[k] * g.nz[p] < .86 || (g.face[k] === 2) !== (g.face[p] === 2) || (g.face[k] !== g.face[p] && Math.max(g.l[k], g.l[p]) > 3) || (g.face[k] === 2 && Math.abs(g.cover[k] - g.cover[p]) > .5)) cut.push(k); } if (!cut.length) cut.push(0);
  return cut.map((a, j) => { const b = cut[(j + 1) % cut.length], m = (b - a + n) % n || n, r: Run = { x: [], z: [], s: [0], nx: [], nz: [], L: 0, face: 0, cover: g.cover[a] }; let st = 0; for (let k = 0; k < m; k++) { const q = (a + k) % n; r.x.push(g.x[q]); r.z.push(g.z[q]); r.nx.push(g.nx[q]); r.nz.push(g.nz[q]); r.L += g.l[q]; r.s.push(r.L); if (g.face[q] === 1) st += g.l[q]; } const e = (a + m) % n; r.x.push(g.x[e]); r.z.push(g.z[e]); r.face = g.face[a] === 2 ? 2 : st > r.L * .5 ? 1 : 0; return r; });
}
/** The run folded into bays that stand out d metres: three faces to a bay, `cells` windows on the front, one on each cheek. */
export function fold(r: Run, w: number, d: number, cells: number, shift = false): Run {
  if (shift && r.L < w * 1.5) shift = false; const n = Math.max(1, Math.round(r.L / w)), W = r.L / n, o: Run = { x: [], z: [], s: [0], nx: [], nz: [], L: 0, face: r.face, cover: r.cover, cu: [0] }, put = (u: number, out: number) => { const [x, z] = at(r, Math.min(u, r.L - 1e-4), out); o.x.push(x); o.z.push(z); }; let c = 0; const from = shift ? .5 : 0, m = shift ? n - 1 : n; if (shift) { put(0, 0); c += 1; o.cu!.push(c); } for (let j = 0; j < m; j++) { const k = j + from; put(k * W + W * .06, 0); c += 1; o.cu!.push(c); put(k * W + W * .24, d); c += cells; o.cu!.push(c); put(k * W + W * .76, d); c += 1; o.cu!.push(c); put(k * W + W * .94, 0); if (j < m - 1) { c += 0; o.cu!.push(c); } } if (shift) { c += 1; o.cu!.push(c); put(r.L, 0); }
  o.x[0] = r.x[0]; o.z[0] = r.z[0]; o.x[o.x.length - 1] = r.x[r.x.length - 1]; o.z[o.z.length - 1] = r.z[r.z.length - 1]; for (let k = 0; k + 1 < o.x.length; k++) { const dx = o.x[k + 1] - o.x[k], dz = o.z[k + 1] - o.z[k], l = Math.hypot(dx, dz) || 1e-3; o.L += l; o.s.push(o.L); o.nx.push(dz / l); o.nz.push(-dx / l); } return o;
}
