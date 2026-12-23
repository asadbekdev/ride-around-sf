/** Grows a mesh out of quads, boxes and beams. Flat faces, four bytes of colour a corner (the fourth is how much light reaches the place). No three.js: runs in the worker. */
export type P3 = readonly [number, number, number];
export interface Part { name: string; attrs: Record<string, { array: any; size: number; norm?: boolean }>; index: Uint32Array; at: P3; tag?: any; /** Of a joined part, six numbers for each piece: first index, how many, middle, radius. */ runs?: number[] }
export const sub = (a: P3, b: P3): P3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a: P3, b: P3, k = 1): P3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], cross = (a: P3, b: P3): P3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a: P3, b: P3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const unit = (a: P3): P3 => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix3 = (a: P3, b: P3, f: number): P3 => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
export type Colour = readonly [number, number, number];
export class Shape {
  n = 0; m = 0; p = new Float32Array(3072); q = new Int8Array(4096); c = new Uint8Array(4096); x: Float32Array | null = null; ix = new Uint32Array(6144); r = 255; g = 255; b = 255; a = 255;
  /** extra: numbers a corner carries besides (road markings). */
  constructor(public at: P3 = [0, 0, 0], public extra = 0) { if (extra) this.x = new Float32Array(1024 * extra); }
  tint(c: Colour, light = 1) { this.r = c[0]; this.g = c[1]; this.b = c[2]; this.a = Math.round(light * 255); return this; }
  light(l: number) { this.a = Math.round(l * 255); return this; }
  private room(v: number, i: number) {
    if ((this.n + v) * 3 > this.p.length) { const w = Math.max(this.n + v, this.n * 2), p = new Float32Array(w * 3), q = new Int8Array(w * 4), c = new Uint8Array(w * 4); p.set(this.p); q.set(this.q); c.set(this.c); this.p = p; this.q = q; this.c = c; if (this.x) { const x = new Float32Array(w * this.extra); x.set(this.x); this.x = x; } }
    if (this.m + i > this.ix.length) { const ix = new Uint32Array(Math.max(this.m + i, this.m * 2)); ix.set(this.ix); this.ix = ix; }
  }
  v(p: P3, nx: number, ny: number, nz: number, x?: readonly number[]) { this.room(1, 0); const k = this.n++; this.p[k * 3] = p[0] - this.at[0]; this.p[k * 3 + 1] = p[1] - this.at[1]; this.p[k * 3 + 2] = p[2] - this.at[2]; this.q[k * 4] = Math.round(nx * 127); this.q[k * 4 + 1] = Math.round(ny * 127); this.q[k * 4 + 2] = Math.round(nz * 127); this.c[k * 4] = this.r; this.c[k * 4 + 1] = this.g; this.c[k * 4 + 2] = this.b; this.c[k * 4 + 3] = this.a; if (this.x && x) for (let i = 0; i < this.extra; i++) this.x[k * this.extra + i] = x[i]; return k; }
  tri(a: number, b: number, c: number) { this.room(0, 3); this.ix[this.m++] = a; this.ix[this.m++] = b; this.ix[this.m++] = c; }
  /** Four corners, anticlockwise as seen from outside. */
  quad(a: P3, b: P3, c: P3, d: P3, xs?: readonly (readonly number[])[], n?: P3) {
    const m = n ?? unit(cross(sub(c, a), sub(d, b))), i = this.v(a, ...m, xs?.[0]), j = this.v(b, ...m, xs?.[1]), k = this.v(c, ...m, xs?.[2]), l = this.v(d, ...m, xs?.[3]); this.tri(i, j, k); this.tri(i, k, l);
  }
  /** Flat polygon with corners anticlockwise from outside; must be convex. */
  fan(ps: readonly P3[], n?: P3) { const m = n ?? unit(cross(sub(ps[1], ps[0]), sub(ps[2], ps[0]))), i = ps.map(p => this.v(p, ...m)); for (let k = 2; k < i.length; k++) this.tri(i[0], i[k - 1], i[k]); }
  /** Box round c with half axes u, v, w (right-handed). skip: letters of faces to leave out, of u U v V w W (small = minus side). */
  box(c: P3, u: P3, v: P3, w: P3, skip = '') {
    const at = (a: number, b: number, d: number): P3 => [c[0] + u[0] * a + v[0] * b + w[0] * d, c[1] + u[1] * a + v[1] * b + w[1] * d, c[2] + u[2] * a + v[2] * b + w[2] * d];
    if (!skip.includes('U')) this.quad(at(1, -1, -1), at(1, 1, -1), at(1, 1, 1), at(1, -1, 1)); if (!skip.includes('u')) this.quad(at(-1, -1, 1), at(-1, 1, 1), at(-1, 1, -1), at(-1, -1, -1));
    if (!skip.includes('V')) this.quad(at(-1, 1, 1), at(1, 1, 1), at(1, 1, -1), at(-1, 1, -1)); if (!skip.includes('v')) this.quad(at(-1, -1, -1), at(1, -1, -1), at(1, -1, 1), at(-1, -1, 1));
    if (!skip.includes('W')) this.quad(at(-1, -1, 1), at(1, -1, 1), at(1, 1, 1), at(-1, 1, 1)); if (!skip.includes('w')) this.quad(at(1, -1, -1), at(-1, -1, -1), at(-1, 1, -1), at(1, 1, -1));
  }
  /** Upright box between two corners. */
  block(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number, skip = '') { this.box([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], [(x1 - x0) / 2, 0, 0], [0, (y1 - y0) / 2, 0], [0, 0, (z1 - z0) / 2], skip); }
  /** Straight member from a to b, w wide (sideways) and h high (along up). ends: draw the end faces. */
  beam(a: P3, b: P3, w: number, h: number, up: P3 = [0, 1, 0], ends = false) {
    const d = sub(b, a), L = Math.hypot(...d); if (L < 1e-4) return; const f = unit(d); let s = cross(f, up); if (Math.hypot(...s) < 1e-3) s = cross(f, [1, 0, 0]); s = unit(s); const t = cross(s, f);
    this.box(mix3(a, b, .5), [f[0] * L / 2, f[1] * L / 2, f[2] * L / 2], [t[0] * h / 2, t[1] * h / 2, t[2] * h / 2], [s[0] * w / 2, s[1] * w / 2, s[2] * w / 2], ends ? '' : 'uU');
  }
  /** Outline (anticlockwise seen from above, x and z) pushed up from y0 to y1; top drawn when it is convex or `lid` gives triangles. */
  column(o: readonly (readonly [number, number])[], y0: number, y1: number, o1 = o, lid: 'none' | 'top' | 'both' = 'none', shade0 = this.a / 255) {
    const n = o.length, s = this.a; for (let k = 0; k < n; k++) { const a = o[k], b = o[(k + 1) % n], c = o1[(k + 1) % n], d = o1[k], m = unit(cross(sub([b[0], y0, b[1]], [a[0], y0, a[1]]), sub([d[0], y1, d[1]], [a[0], y0, a[1]]))); this.a = Math.round(shade0 * 255); const i = this.v([a[0], y0, a[1]], ...m), j = this.v([b[0], y0, b[1]], ...m); this.a = s; const p = this.v([c[0], y1, c[1]], ...m), q = this.v([d[0], y1, d[1]], ...m); this.tri(i, j, p); this.tri(i, p, q); }
    if (lid !== 'none') this.fan(o1.map(p => [p[0], y1, p[1]] as P3), [0, 1, 0]); if (lid === 'both') this.fan([...o].reverse().map(p => [p[0], y0, p[1]] as P3), [0, -1, 0]);
  }
  done(name: string, tag?: any): Part | null {
    if (!this.m) return null; const at: Part['attrs'] = { position: { array: this.p.slice(0, this.n * 3), size: 3 }, normal: { array: this.q.slice(0, this.n * 4), size: 4, norm: true }, tone: { array: this.c.slice(0, this.n * 4), size: 4, norm: true } }; if (this.x) at.lane = { array: this.x.slice(0, this.n * this.extra), size: this.extra };
    return { name, attrs: at, index: this.ix.slice(0, this.m), at: this.at, tag };
  }
}
/** sRGB bytes of a paint; the shader turns them into light. */
export const PAINT = { orange: [178, 63, 42] as Colour, orange2: [158, 54, 37] as Colour, dark: [116, 42, 32] as Colour, silver: [160, 163, 162] as Colour, silver2: [138, 142, 143] as Colour, white: [214, 215, 210] as Colour, concrete: [176, 170, 158] as Colour, pale: [196, 191, 180] as Colour, old: [150, 144, 132] as Colour, wood: [128, 100, 74] as Colour, black: [38, 38, 40] as Colour, green: [70, 92, 84] as Colour };
/** Several pieces of one material in one set of buffers: near by they are drawn one by one (culling, shadows), from afar all at once. */
export function join(ps: Part[]): Part {
  const z = ps[0], mid: P3 = [0, 1, 2].map(i => ps.reduce((s, p) => s + p.at[i], 0) / ps.length) as unknown as P3, N = ps.reduce((s, p) => s + p.attrs.position.array.length / 3, 0), index = new Uint32Array(ps.reduce((s, p) => s + p.index.length, 0)), attrs: Part['attrs'] = {}, runs: number[] = []; let v = 0, i = 0;
  for (const [k, a] of Object.entries(z.attrs)) attrs[k] = { ...a, array: new a.array.constructor(N * a.size) };
  for (const p of ps) {
    for (const [k, a] of Object.entries(p.attrs)) attrs[k].array.set(a.array, v * a.size); const q = attrs.position.array as Float32Array, n = p.attrs.position.array.length / 3, d = sub(p.at, mid), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let r = 0;
    for (let k = v; k < v + n; k++) for (let j = 0; j < 3; j++) { const w = q[k * 3 + j] += d[j]; if (w < lo[j]) lo[j] = w; if (w > hi[j]) hi[j] = w; } const c = lo.map((w, j) => (w + hi[j]) / 2); for (let k = v; k < v + n; k++) r = Math.max(r, Math.hypot(q[k * 3] - c[0], q[k * 3 + 1] - c[1], q[k * 3 + 2] - c[2]));
    for (let k = 0; k < p.index.length; k++) index[i + k] = p.index[k] + v; runs.push(i, p.index.length, c[0], c[1], c[2], r); v += n; i += p.index.length;
  }
  return { name: z.name, tag: z.tag, attrs, index, at: mid, runs };
}
/** The list with every kind that comes in four or more pieces joined. */
export function joined(ps: (Part | null)[]): Part[] { const by = new Map<string, Part[]>(); for (const p of ps) if (p) { const k = `${p.name} ${p.tag ?? ''}`; by.has(k) ? by.get(k)!.push(p) : by.set(k, [p]); } return [...by.values()].flatMap(l => l.length > 3 ? [join(l)] : l); }
