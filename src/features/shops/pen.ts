/** Writes the shops' three meshes: joinery (painted, tiled, wooden things), panes (glass with a room behind it) and letters. Runs in the worker. */
import { Grow, type Mesh } from '../../core/tile'; import G from './glyphs.json';
export type Col = [number, number, number]; export const hex = (h: number): Col => [h >> 16, h >> 8 & 255, h & 255];
export const mul = (c: Col, k: number): Col => [Math.min(255, c[0] * k), Math.min(255, c[1] * k), Math.min(255, c[2] * k)], mix = (a: Col, b: Col, k: number): Col => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k], lum = (c: Col) => (c[0] * .3 + c[1] * .59 + c[2] * .11) / 255;
/** Numbers of the surfaces the joinery shader knows: 0..9 are layers of skins.webp, PIC + n is layer n of pics.webp (uv 0..1), SHUT + n the same picture on a roll-down grille. */
export const PLASTER = 0, PAINT = 1, WOOD = 2, SUBWAY = 3, SQUARE = 4, HEXA = 5, SHUTTER = 6, CANVAS = 7, STONE = 8, GLOSS = 9, PLAIN = 10, METAL = 11, LIT = 12, FARGLASS = 13, STRIPES = 14, BARBER = 15, PIC = 16, SHUT = 32, ROOF = 48, LEAF = 49, NEON = 50, /** Steel slats of 7.5 cm; the same rolled up until evening (normal.w = when, uv = [height, y - upper edge]); plywood. */ SLAT = 51, NIGHT = 52, PLY = 53, /** Polished slabs of 1.2 by .75 m. */ SLAB = 54;
/** Lettering effects. */
export const FX = { paint: 0, gold: 1, neon: 2, lit: 3, vinyl: 4, pool: 5, grille: 6, gate: 7 };
/** A flat place to draw on: origin, way to the right, way up, way out. */
export interface Frame { o: number[]; r: number[]; u: number[]; n: number[] }
interface Face { em: number; cap: number; space: number; kern: Record<string, number>; g: Record<string, number[]> } const FONTS = G.fonts as unknown as Record<string, Face>, [AW, AH] = G.size;
export const has = (font: string, s: string) => { const f = FONTS[font]; for (const c of s) if (c !== ' ' && !f.g[c]) return false; return true; };
/** Width of a line of lettering whose capitals are 1 high. */
export function width(font: string, s: string, gap = 0) { const f = FONTS[font], a = [...s]; let w = 0; for (let i = 0; i < a.length; i++) w += a[i] === ' ' ? f.space : (f.g[a[i]]?.[6] ?? .5) + (f.kern[a[i] + (a[i + 1] ?? '')] ?? 0); return w / f.cap + gap * Math.max(0, a.length - 1); }
export class Pen {
  P = new Grow<Float32Array>(Float32Array, 1 << 14); N = new Grow<Int8Array>(Int8Array, 1 << 14); C = new Grow<Uint8Array>(Uint8Array, 1 << 14); U = new Grow<Float32Array>(Float32Array, 1 << 14); I = new Grow<Uint32Array>(Uint32Array, 1 << 14); v = 0;
  c: Col = [255, 255, 255]; m = PLAIN; /** Darkness near the ground. */ dirt = 0;
  set(c: Col, m = PLAIN) { this.c = c; this.m = m; return this; }
  vert(x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, w: number, dark = 0) { this.P.need(3); this.N.need(4); this.C.need(4); this.U.need(2); const { P, N, C, U, c } = this; P.a[P.n++] = x; P.a[P.n++] = y; P.a[P.n++] = z; N.a[N.n++] = nx * 127; N.a[N.n++] = ny * 127; N.a[N.n++] = nz * 127; N.a[N.n++] = dark * 127; C.a[C.n++] = c[0]; C.a[C.n++] = c[1]; C.a[C.n++] = c[2]; C.a[C.n++] = this.m; U.a[U.n++] = u; U.a[U.n++] = w; return this.v++; }
  tri(a: number, b: number, c: number) { this.I.need(3); const { I } = this; I.a[I.n++] = a; I.a[I.n++] = b; I.a[I.n++] = c; }
  /** Four corners, counter-clockwise from outside. */
  quad(a: number[], b: number[], c: number[], d: number[], uv: number[], dark = [0, 0, 0, 0]) { const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l; const o = this.vert(a[0], a[1], a[2], nx, ny, nz, uv[0], uv[1], dark[0]); this.vert(b[0], b[1], b[2], nx, ny, nz, uv[2], uv[3], dark[1]); this.vert(c[0], c[1], c[2], nx, ny, nz, uv[4], uv[5], dark[2]); this.vert(d[0], d[1], d[2], nx, ny, nz, uv[6], uv[7], dark[3]); this.tri(o, o + 1, o + 2); this.tri(o, o + 2, o + 3); }
  done(tag: string): Mesh | null { return this.I.n ? { tag, attrs: { position: { array: this.P.done(), size: 3 }, normal: { array: this.N.done(), size: 4, norm: true }, color: { array: this.C.done(), size: 4, norm: true }, uv: { array: this.U.done(), size: 2 } }, index: this.I.done() } : null; }
}
/** The place of one wall: u runs along it from left to right as seen from the street, d comes out of it. */
export class Wall {
  constructor(public pen: Pen, public ox: number, public oz: number, public tx: number, public tz: number, public nx: number, public nz: number) {}
  at(u: number, y: number, d: number) { return [this.ox + this.tx * u + this.nx * d, y, this.oz + this.tz * u + this.nz * d]; }
  frame(u: number, y: number, d: number): Frame { return { o: this.at(u, y, d), r: [this.tx, 0, this.tz], u: [0, 1, 0], n: [this.nx, 0, this.nz] }; }
  /** Upright rectangle facing the street. */
  face(u0: number, u1: number, y0: number, y1: number, d: number, dark = 0, uv?: number[]) { this.pen.quad(this.at(u0, y0, d), this.at(u1, y0, d), this.at(u1, y1, d), this.at(u0, y1, d), uv ?? [u0, y0, u1, y0, u1, y1, u0, y1], [dark, dark, 0, 0]); }
  /** Box from d0 out to d1. Sides: f front, l left, r right, t top, b underneath. */
  box(u0: number, u1: number, y0: number, y1: number, d0: number, d1: number, sides = 'flrtb', dark = 0) {
    const p = this.pen, a = this.at(u0, y0, d0), b = this.at(u0, y0, d1), c = this.at(u1, y0, d1), e = this.at(u1, y0, d0), up = (q: number[]) => [q[0], y1, q[2]], k = [dark, dark, 0, 0];
    for (const s of sides) if (s === 'f') p.quad(b, c, up(c), up(b), [u0, y0, u1, y0, u1, y1, u0, y1], k); else if (s === 'l') p.quad(a, b, up(b), up(a), [d0, y0, d1, y0, d1, y1, d0, y1], k); else if (s === 'r') p.quad(c, e, up(e), up(c), [d1, y0, d0, y0, d0, y1, d1, y1], k); else if (s === 't') p.quad(up(b), up(c), up(e), up(a), [u0, d1, u1, d1, u1, d0, u0, d0]); else p.quad(a, e, c, b, [u0, d0, u1, d0, u1, d1, u0, d1], [.45, .45, .2, .2]);
  }
  /** Free quad given as [u, y, d] corners. */
  free(a: number[], b: number[], c: number[], d: number[], uv: number[], dark?: number[]) { this.pen.quad(this.at(a[0], a[1], a[2]), this.at(b[0], b[1], b[2]), this.at(c[0], c[1], c[2]), this.at(d[0], d[1], d[2]), uv, dark); }
  /** Round post along the height; n sides. */
  post(u: number, d: number, r: number, y0: number, y1: number, n = 6, r1 = r, uvy = 1) { const p = this.pen; let o = -1; for (let k = 0; k <= n; k++) { const a = k / n * Math.PI * 2, cu = Math.cos(a), cd = -Math.sin(a), q = this.at(u + cu * r, y0, d + cd * r), w = this.at(u + cu * r1, y1, d + cd * r1), nx = this.tx * cu + this.nx * cd, nz = this.tz * cu + this.nz * cd, v = p.vert(q[0], q[1], q[2], nx, 0, nz, k / n, 0); p.vert(w[0], w[1], w[2], nx, 0, nz, k / n, (y1 - y0) * uvy); if (k) { p.tri(o, o + 1, v); p.tri(v, o + 1, v + 1); } o = v; } }
  /** Turned body: list of [radius, height]. */
  turn(u: number, d: number, y: number, prof: number[][], n = 8) { const p = this.pen, m = prof.length; let first = p.v; for (let k = 0; k <= n; k++) { const a = k / n * Math.PI * 2, cu = Math.cos(a), cd = -Math.sin(a); for (let i = 0; i < m; i++) { const [r, h] = prof[i], q = this.at(u + cu * r, y + h, d + cd * r), e = prof[Math.min(m - 1, i + 1)], b = prof[Math.max(0, i - 1)], s = e[1] - b[1], c = b[0] - e[0], l = Math.hypot(s, c) || 1; p.vert(q[0], q[1], q[2], (this.tx * cu + this.nx * cd) * s / l, c / l, (this.tz * cu + this.nz * cd) * s / l, k / n, h); } } for (let k = 0; k < n; k++) for (let i = 0; i < m - 1; i++) { const a = first + k * m + i, b = a + m; p.tri(a, a + 1, b); p.tri(b, a + 1, b + 1); } }
}
/** Glass: every pane knows where it sits in the room behind it. */
export class Panes {
  P = new Grow<Float32Array>(Float32Array, 4096); N = new Grow<Int8Array>(Int8Array, 4096); C = new Grow<Uint8Array>(Uint8Array, 4096); R = new Grow<Float32Array>(Float32Array, 4096); F = new Grow<Float32Array>(Float32Array, 4096); I = new Grow<Uint32Array>(Uint32Array, 1024); v = 0;
  /** room: x and y of the lower left corner in the room, its width and height. info: picture, depth, sill (or door for a recess), seed. kind 0 window, 1 recessed door, 2 dim window (side wall, upstairs). */
  pane(w: Wall, u0: number, u1: number, y0: number, y1: number, d: number, col: Col, kind: number, room: number[], info: number[]) {
    const { P, N, C, R, F, I } = this, o = this.v; for (const [u, y, x, h] of [[u0, y0, 0, 0], [u1, y0, 1, 0], [u1, y1, 1, 1], [u0, y1, 0, 1]]) { const q = w.at(u, y, d); P.push(q[0], q[1], q[2]); N.push(w.nx * 127, 0, w.nz * 127, 0); C.push(col[0], col[1], col[2], kind); R.push(room[0] + (u1 - u0) * x, room[1] + (y1 - y0) * h, room[2], room[3]); F.push(info[0], info[1], info[2], info[3]); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); this.v += 4;
  }
  done(): Mesh | null { return this.v ? { tag: 'glass', attrs: { position: { array: this.P.done(), size: 3 }, normal: { array: this.N.done(), size: 4, norm: true }, color: { array: this.C.done(), size: 4, norm: true }, room: { array: this.R.done(), size: 4 }, info: { array: this.F.done(), size: 4 } }, index: this.I.done() } : null; }
}
/** Letters, one quad each. */
export class Letters {
  P = new Grow<Float32Array>(Float32Array, 1 << 13); N = new Grow<Int8Array>(Int8Array, 1 << 13); C = new Grow<Uint8Array>(Uint8Array, 1 << 13); U = new Grow<Uint16Array>(Uint16Array, 1 << 13); X = new Grow<Uint8Array>(Uint8Array, 1 << 13); I = new Grow<Uint32Array>(Uint32Array, 1 << 13); v = 0;
  /** One line. h = height of a capital in metres. x: 0 starts at the frame's origin, .5 is centred, 1 ends there. grow: thicker (+) letters in 1/56 em, blur: soft edge. down: letters under each other. */
  line(f: Frame, font: string, s: string, h: number, col: Col, fx: number, { x = .5, gap = 0, grow = 0, blur = 0, seed = 0, du = 0, dy = 0, dn = 0, down = 0 } = {}) {
    const F = FONTS[font], a = [...s], k = h / F.cap, pad = Math.max(0, G.pad - 2.4 - grow - blur) / F.em, { P, N, C, U, X, I } = this; let pen = down ? 0 : -width(font, s, gap) * h * x; const [ox, oy, oz] = f.o, [rx, ry, rz] = f.r, [ux, uy, uz] = f.u, [nx, ny, nz] = f.n;
    for (let i = 0; i < a.length; i++) {
      if (a[i] === ' ') { pen += F.space * k + gap * h; continue; } const g = F.g[a[i]]; if (!g) continue; const [px, py, w, H, gx, gy, adv] = g, L = down ? -adv * k / 2 : pen, l = L + (gx + pad) * k + du, r = L + (gx + w / F.em - pad) * k + du, t = (gy - pad) * k - (down ? i * down : 0) + dy, b = (gy - H / F.em + pad) * k - (down ? i * down : 0) + dy, q = pad * F.em, u0 = (px + q) / AW * 65535, u1 = (px + w - q) / AW * 65535, v0 = (py + q) / AH * 65535, v1 = (py + H - q) / AH * 65535;
      P.need(12); N.need(16); C.need(16); U.need(8); X.need(16); I.need(6); for (let c = 0; c < 4; c++) { const e = c === 0 || c === 3 ? l : r, m = c < 2 ? b : t; P.a[P.n++] = ox + rx * e + ux * m + nx * dn; P.a[P.n++] = oy + ry * e + uy * m + ny * dn; P.a[P.n++] = oz + rz * e + uz * m + nz * dn; N.a[N.n++] = nx * 127; N.a[N.n++] = ny * 127; N.a[N.n++] = nz * 127; N.a[N.n++] = 0; C.a[C.n++] = col[0]; C.a[C.n++] = col[1]; C.a[C.n++] = col[2]; C.a[C.n++] = fx; U.a[U.n++] = c === 0 || c === 3 ? u0 : u1; U.a[U.n++] = c < 2 ? v1 : v0; X.a[X.n++] = 128 + grow * 20; X.a[X.n++] = blur * 40; X.a[X.n++] = seed * 255; X.a[X.n++] = 0; }
      const o = this.v; I.a[I.n++] = o; I.a[I.n++] = o + 1; I.a[I.n++] = o + 2; I.a[I.n++] = o; I.a[I.n++] = o + 2; I.a[I.n++] = o + 3; this.v += 4; pen += (adv + (F.kern[a[i] + (a[i + 1] ?? '')] ?? 0)) * k + gap * h;
    }
  }
  /** Light that falls out of a window onto the pavement at night. c: four corners, from the outer left one round to the inner left one; a, b: where the piece begins and ends in the whole patch. */
  pool(c: number[][], col: Col, a: number, b: number, night = 0) { const { P, N, C, U, X, I } = this, o = this.v; c.forEach((q, k) => { P.push(q[0], q[1], q[2]); N.push(0, 127, 0, 0); C.push(col[0], col[1], col[2], FX.pool); U.push(0, 0); X.push(255 * (k === 0 || k === 3 ? a : b), k < 2 ? 255 : 0, 255 * night, 0); }); I.push(o, o + 1, o + 2, o, o + 2, o + 3); this.v += 4; }
  /** Steel lattice in front of a window: 6 roll-down grille, 7 folding gate. */
  lattice(w: Wall, u0: number, u1: number, y0: number, y1: number, d: number, col: Col, kind: number) { const { P, N, C, U, X, I } = this, o = this.v; for (const [u, y] of [[u0, y0], [u1, y0], [u1, y1], [u0, y1]]) { const q = w.at(u, y, d); P.push(q[0], q[1], q[2]); N.push(w.nx * 127, 0, w.nz * 127, 0); C.push(col[0], col[1], col[2], kind); U.push((u - u0) / 32 * 65535, (y - y0) / 32 * 65535); X.push(128, 0, 0, 0); } I.push(o, o + 1, o + 2, o, o + 2, o + 3); this.v += 4; }
  done(): Mesh | null { return this.v ? { tag: 'letters', attrs: { position: { array: this.P.done(), size: 3 }, normal: { array: this.N.done(), size: 4, norm: true }, color: { array: this.C.done(), size: 4, norm: true }, uv: { array: this.U.done(), size: 2, norm: true }, fx: { array: this.X.done(), size: 4, norm: true } }, index: this.I.done() } : null; }
}
