/** public/market/kit.bin (tools/market/pack.py): models and heaps of fruit; and `Sink`, which gathers corners of many of them into one mesh. No three.js here. */
import { loadPacked } from '../../core/pack';
/** Kinds of surface, the same numbers as in tools/market/gear.py. */
export const MATT = 0, PAINT = 1, METAL = 2, FRUIT = 3, CLOTH = 4, GLASS = 5, LAMP = 6, LEAF = 7, FOOD = 8;
/** Inside of a crate and its rim. */ export const CW = .47, CD = .39, RIM = .13; const VIEW = .3 + 40 * Math.PI / 180;
export interface Part { p: Float32Array; n: Int8Array; uv: Uint16Array; s: Uint8Array; t: Uint16Array; /** Triangles that are not glass come first. */ solid: number }
/** What lies in one crate, ready to be put somewhere: only the sides one can see. */ export interface Heap { p: Float32Array; n: Int8Array; uv: Uint16Array; c: Uint8Array; t: Uint16Array }
type Rect = [number, number, number, number]; interface Fruit { name: string; part: number[]; at: number; n: number; ao: number; heap: Rect }
const rnd = (a: number) => { let h = Math.imul(a ^ 0x5bd1e995, 1540483477); h ^= h >>> 15; h = Math.imul(h, 1540483477); return ((h ^ h >>> 13) >>> 0) / 4294967296; };
export class Kit {
  parts = new Map<string, [Part, Part]>(); heaps = new Map<string, [Heap | undefined, Heap | undefined]>(); low = new Map<string, Heap>(); private F = new Map<string, Fruit>(); w: number; h: number; cards: Record<string, Rect>; cells: Record<string, Rect>;
  constructor(meta: any, private a: Record<string, any>) {
    this.w = meta.w; this.h = meta.h; this.cards = meta.cards; this.cells = meta.cells; for (const f of meta.fruit) { this.F.set(f.name, f); this.names.push(f.name); }
    for (const k of Object.keys(meta.parts)) if (k.endsWith('_f')) { const n = k.slice(0, -2); this.parts.set(n, [this.part(meta.parts[k]), this.part(meta.parts[n + '_c'] ?? meta.parts[k])]); }
    for (const f of meta.fruit as Fruit[]) this.low.set(f.name, this.flat(f, meta.fruit.indexOf(f)));
  }
  private part([v, n, t, m]: number[]): Part {
    const { p, n: N, uv, s, t: T } = this.a, P = new Float32Array(n * 3), S = s.subarray(v * 5, (v + n) * 5), ix = T.subarray(t * 3, (t + m) * 3) as Uint16Array; for (let k = 0; k < n * 3; k++) P[k] = p[v * 3 + k] / 1000; const o = new Uint16Array(m * 3); let q = 0, solid = 0;
    for (const glass of [false, true]) { for (let k = 0; k < m * 3; k += 3) if ((S[ix[k] * 5 + 4] === GLASS) === glass) { o[q++] = ix[k]; o[q++] = ix[k + 1]; o[q++] = ix[k + 2]; } if (!glass) solid = q; } return { p: P, n: N.subarray(v * 3, (v + n) * 3), uv: uv.subarray(v * 2, (v + n) * 2), s: S, t: o, solid };
  }
  names: string[] = []; get kinds() { return this.names; }
  /** Every single fruit of a crate; `flip`: the same heap seen in a mirror. */
  heap(name: string, flip: number): Heap {
    let h = this.heaps.get(name); if (!h) this.heaps.set(name, h = [undefined, undefined]); return h[flip] ??= this.pile(this.F.get(name)!, flip);
  }
  private next = 0; /** Makes one more heap ready, half a millisecond; false when all are. */ warm() { const n = this.F.size * 2; if (this.next >= n) return false; const k = this.next++; this.heap(this.names[k >> 1], k & 1); return true; }
  private pile(f: Fruit, flip: number): Heap {
    const [v, n, t0, m] = f.part, { p, n: N, uv, t, at, ao } = this.a, m1 = flip ? -1 : 1, P = new Float32Array(n * 3), Q = new Float32Array(n * 3), id = new Int32Array(n), op: number[] = [], on: number[] = [], ou: number[] = [], oc: number[] = [], ot: number[] = [];
    for (let k = 0; k < f.n; k++) {
      const a = (f.at + k) * 8, w = at[a + 3] / 32767, x = at[a + 4] / 32767, y = at[a + 5] / 32767, z = at[a + 6] / 32767, s = at[a + 7] / 1e7, X = at[a] / 20000, Y = at[a + 1] / 20000, Z = at[a + 2] / 20000;
      const r = [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], light = .88 + .2 * rnd(k * 7 + v), warm = (rnd(k * 13 + v + 5) - .5) * .12; id.fill(-1);
      for (let i = 0; i < n; i++) { const b = (v + i) * 3; for (let c = 0; c < 3; c++) { P[i * 3 + c] = (r[c * 3] * p[b] + r[c * 3 + 1] * p[b + 1] + r[c * 3 + 2] * p[b + 2]) * s + [X, Y, Z][c]; Q[i * 3 + c] = r[c * 3] * N[b] + r[c * 3 + 1] * N[b + 1] + r[c * 3 + 2] * N[b + 2]; } }
      for (let q = t0 * 3; q < (t0 + m) * 3; q += 3) {
        const A = t[q], B = t[q + 1], C = t[q + 2], o = f.ao + k * n; if (ao[o + A] < 26 && ao[o + B] < 26 && ao[o + C] < 26) continue; const ny = Q[A * 3 + 1] + Q[B * 3 + 1] + Q[C * 3 + 1], nz = Q[A * 3 + 2] + Q[B * 3 + 2] + Q[C * 3 + 2]; if (ny < -230 || nz < -150 && ny < 130) continue;
        for (const i of flip ? [A, C, B] : [A, B, C]) { if (id[i] < 0) { id[i] = op.length / 3; op.push(P[i * 3] * m1, P[i * 3 + 1], P[i * 3 + 2]); on.push(Q[i * 3] * m1, Q[i * 3 + 1], Q[i * 3 + 2], ao[o + i] >> 1); ou.push(uv[(v + i) * 2], uv[(v + i) * 2 + 1]); oc.push(Math.min(255, 255 * light * (1 + warm)), Math.min(255, 255 * light), Math.min(255, 255 * light * (1 - warm))); } ot.push(id[i]); }
      }
    }
    return { p: new Float32Array(op), n: new Int8Array(on), uv: new Uint16Array(ou), c: new Uint8Array(oc), t: new Uint16Array(ot) };
  }
  /** From further off: a cloth of 6 x 5 corners over the heap with its picture on it. */
  private flat(f: Fruit, k: number): Heap {
    const p = new Float32Array(90), n = new Int8Array(120), uv = new Uint16Array(60), t: number[] = [], top = this.a.top, sv = Math.sin(VIEW), cv = Math.cos(VIEW), H = (j: number, i: number) => top[k * 30 + Math.min(4, Math.max(0, j)) * 6 + Math.min(5, Math.max(0, i))] / 1000;
    for (let j = 0; j < 5; j++) for (let i = 0; i < 6; i++) { const q = j * 6 + i, x = (i / 5 - .5) * CW, y = (j / 4 - .5) * CD, z = H(j, i), nx = H(j, i - 1) - H(j, i + 1), ny = H(j - 1, i) - H(j + 1, i), l = Math.hypot(nx, ny, .19), U = Math.min(.995, Math.max(.005, .5 + x / CW)), V = Math.min(.99, Math.max(.01, .5 + (y * sv + (z - RIM) * cv) / (CW * 216 / 256))); p.set([x, z, -y], q * 3); n.set([nx / l * 127, .19 / l * 127, -ny / l * 127, 122], q * 4); uv[q * 2] = (f.heap[0] + U * f.heap[2]) / this.w * 65535; uv[q * 2 + 1] = (f.heap[1] + (1 - V) * f.heap[3]) / this.h * 65535; if (i < 5 && j < 4) t.push(q, q + 1, q + 7, q, q + 7, q + 6); }
    return { p, n, uv, c: new Uint8Array(90).fill(255), t: new Uint16Array(t) };
  }
}
export const load = async (url: string) => { const m = await loadPacked(url); return new Kit(m.meta, m.a); };

/** Where a thing stands: its middle, the way it looks, how the pavement slopes along x and z of its own. */
export interface Place { x: number; y: number; z: number; yaw: number; sx: number; sz: number }
/** One thing in a stand. t: 0 model, 1 heap, 2 box, 3 flat piece. */
export interface Op { t: 0 | 1 | 2 | 3; name: string; x: number; y: number; z: number; yaw: number; pitch: number; k: number; /** Dyes everything; of an umbrella the first colour. */ tint: number; /** Second colour of an umbrella, or -1. */ tint2: number; m: number; /** Box: how far to each side of x, y, z it reaches. Flat piece: width, height. */ w: number; h: number; d: number; /** Sides that are left out: 1 front 2 back 4 left 8 right 16 top 32 bottom. */ no: number; /** 1: only from nearby. 2: only from further off. */ only: number }
/** Buffers of a mesh being filled. In a pool every slot is one of these, looking at its stretch of the big arrays. */
export class Sink {
  v = 0; i = 0; full = false; ox = 0; oz = 0; /** Number of the thing and its hours, written to every corner. */ own = [255, 255, 0, 255]; /** Lamp over it, in its own metres; no light when h is 0. */ lamp = { x: 0, h: 0, z: 0, w: 0 };
  constructor(public pos: Float32Array, public nor: Int8Array, public paint: Uint8Array, public uv: Uint16Array, public id: Uint8Array, public ix: Uint32Array, public base = 0, private grows = false) { }
  static of(n: number, m: number, grows = true) { return new Sink(new Float32Array(n * 3), new Int8Array(n * 4), new Uint8Array(n * 4), new Uint16Array(n * 2), new Uint8Array(n * 4), new Uint32Array(m), 0, grows); }
  room(n: number, m: number) {
    if ((this.v + n) * 3 <= this.pos.length && this.i + m <= this.ix.length) return true; if (!this.grows) { this.full = true; return false; } const up = (a: any, l: number) => { if (l <= a.length) return a; const b = new a.constructor(Math.max(l, a.length * 2)); b.set(a); return b; };
    const c = this.v + n; this.pos = up(this.pos, c * 3); this.nor = up(this.nor, c * 4); this.paint = up(this.paint, c * 4); this.uv = up(this.uv, c * 2); this.id = up(this.id, c * 4); this.ix = up(this.ix, this.i + m); return true;
  }
  /** One corner in the thing's own metres. */
  corner(P: Place, cy: number, sy: number, x: number, y: number, z: number, nx: number, ny: number, nz: number, ao: number, r: number, g: number, b: number, m: number, u: number, v: number) {
    const k = this.v++, a = k * 3, q = k * 4, L = this.lamp; this.pos[a] = P.x + x * cy + z * sy - this.ox; this.pos[a + 1] = P.y + y + x * P.sx + z * P.sz; this.pos[a + 2] = P.z - x * sy + z * cy - this.oz; const l = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1); nx *= l; ny *= l; nz *= l;
    this.nor[q] = (nx * cy + nz * sy) * 127; this.nor[q + 1] = ny * 127; this.nor[q + 2] = (nz * cy - nx * sy) * 127; this.nor[q + 3] = ao; let glow = 0;
    if (L.h) { let dx = L.x - x; dx = Math.sign(dx) * Math.max(0, Math.abs(dx) - L.w); const dy = L.h - y, dz = L.z - z, d = dx * dx + dy * dy + dz * dz, e = (dx * nx + dy * ny + dz * nz) / Math.sqrt(d + .01); glow = Math.max(0, Math.min(15, Math.round((Math.max(0, e) * .85 + .15) / (d + .35) * 13 * (.35 + ao / 195)))); }
    this.paint[q] = r; this.paint[q + 1] = g; this.paint[q + 2] = b; this.paint[q + 3] = m + 16 * glow; this.uv[k * 2] = u; this.uv[k * 2 + 1] = v; const o = this.own; this.id[q] = o[0]; this.id[q + 1] = o[1]; this.id[q + 2] = o[2]; this.id[q + 3] = o[3];
  }
  /** Adds one thing. fine: 0 near, 1 further off. glass: take only the panes. */
  add(kit: Kit, P: Place, o: Op, fine: 0 | 1, glass = false) {
    if (o.only && o.only !== 1 + fine) return; const cy = Math.cos(P.yaw), sy = Math.sin(P.yaw);
    if (o.t < 2) {
      const cp = Math.cos(o.pitch) * o.k, sp = Math.sin(o.pitch) * o.k, ca = Math.cos(o.yaw), sa = Math.sin(o.yaw), start = this.base + this.v, tr = (o.tint >> 16) / 255, tg = (o.tint >> 8 & 255) / 255, tb = (o.tint & 255) / 255; let p: Float32Array, n: Int8Array, uv: Uint16Array, t: Uint16Array, from = 0, to: number;
      if (o.t === 1) {
        if (glass) return; let h = fine ? kit.low.get(o.name)! : kit.heap(o.name, o.no & 1); if (!this.room(h.p.length / 3, h.t.length)) h = kit.low.get(o.name)!; ({ p, n, uv, t } = h); to = t.length; const c = h.c, N = p.length / 3; if (!this.room(N, to)) return;
        for (let k = 0; k < N; k++) { const X = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2], a = n[k * 4], b = n[k * 4 + 1], d = n[k * 4 + 2], y1 = y * cp - z * sp, z1 = y * sp + z * cp, b1 = b * cp - d * sp, d1 = b * sp + d * cp; this.corner(P, cy, sy, X * o.k * ca + z1 * sa + o.x, y1 + o.y, z1 * ca - X * o.k * sa + o.z, a * o.k * ca + d1 * sa, b1, d1 * ca - a * o.k * sa, n[k * 4 + 3], c[k * 3], c[k * 3 + 1], c[k * 3 + 2], FRUIT, uv[k * 2], uv[k * 2 + 1]); }
      } else {
        const q = kit.parts.get(o.name)?.[fine]; if (!q) return; ({ p, n, uv, t } = q); from = glass ? q.solid : 0; to = glass ? t.length : q.solid; const s = q.s, N = p.length / 3; if (to <= from || !this.room(N, to - from)) return; const two = o.tint2 >= 0, ur = (o.tint2 >> 16 & 255), ug = (o.tint2 >> 8 & 255), ub = o.tint2 & 255;
        for (let k = 0; k < N; k++) {
          const X = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2], a = n[k * 3], b = n[k * 3 + 1], d = n[k * 3 + 2], y1 = y * cp - z * sp, z1 = y * sp + z * cp, b1 = b * cp - d * sp, d1 = b * sp + d * cp, m = s[k * 5 + 4]; let r = s[k * 5], g = s[k * 5 + 1], bl = s[k * 5 + 2];
          if (two) { if (m === CLOTH) { const f = r / 255; r = ur + (tr * 255 - ur) * f; g = ug + (tg * 255 - ug) * f; bl = ub + (tb * 255 - ub) * f; } } else { r *= tr; g *= tg; bl *= tb; }
          this.corner(P, cy, sy, X * o.k * ca + z1 * sa + o.x, y1 + o.y, z1 * ca - X * o.k * sa + o.z, a * o.k * ca + d1 * sa, b1, d1 * ca - a * o.k * sa, s[k * 5 + 3] >> 1, r, g, bl, m, uv[k * 2], uv[k * 2 + 1]);
        }
      }
      for (let k = from; k < to; k++) this.ix[this.i++] = start + t[k]; return;
    }
    if (glass) return; const cell = (o.name in kit.cards ? kit.cards : kit.cells)[o.name] ?? kit.cells.plain, r = o.tint >> 16, g = o.tint >> 8 & 255, b = o.tint & 255, U = 65535 / kit.w, V = 65535 / kit.h, cp = Math.cos(o.pitch), sp = Math.sin(o.pitch), ca = Math.cos(o.yaw), sa = Math.sin(o.yaw);
    const face = (c: number[], n: number[], u0: number, v0: number, u1: number, v1: number, ao: (y: number) => number) => {
      if (!this.room(4, 6)) return; const s = this.base + this.v; for (let k = 0; k < 4; k++) { const x = c[k * 3], y = c[k * 3 + 1], z = c[k * 3 + 2], y1 = y * cp - z * sp, z1 = y * sp + z * cp, n1 = n[1] * cp - n[2] * sp, n2 = n[1] * sp + n[2] * cp, X = x * ca + z1 * sa + o.x, Z = z1 * ca - x * sa + o.z, Y = y1 + o.y; this.corner(P, cy, sy, X, Y, Z, n[0] * ca + n2 * sa, n1, n2 * ca - n[0] * sa, ao(Y) * 127, r, g, b, o.m, (cell[0] + (k === 1 || k === 2 ? u1 : u0) * cell[2]) * U, (cell[1] + (1 - (k > 1 ? v1 : v0)) * cell[3]) * V); } this.ix[this.i++] = s; this.ix[this.i++] = s + 1; this.ix[this.i++] = s + 2; this.ix[this.i++] = s; this.ix[this.i++] = s + 2; this.ix[this.i++] = s + 3;
    };
    if (o.t === 3) { const w = o.w / 2, h = o.h, one = () => o.d || 1; face([-w, 0, 0, w, 0, 0, w, h, 0, -w, h, 0], [0, 0, 1], 0, 0, 1, 1, one); if (!(o.no & 2)) face([w, 0, -.002, -w, 0, -.002, -w, h, -.002, w, h, -.002], [0, 0, -1], 1, 0, 0, 1, one); return; }
    const w = o.w, h = o.h, d = o.d, wall = (y: number) => Math.min(1, .30 + .62 * Math.min(1, Math.max(0, y) / .55)), lid = () => .55, q = (l: number) => Math.min(1, l), no = o.no;
    if (!(no & 1)) face([-w, -h, d, w, -h, d, w, h, d, -w, h, d], [0, 0, 1], 0, 0, q(w * 2), q(h * 2), wall); if (!(no & 2)) face([w, -h, -d, -w, -h, -d, -w, h, -d, w, h, -d], [0, 0, -1], 0, 0, q(w * 2), q(h * 2), wall); if (!(no & 4)) face([-w, -h, -d, -w, -h, d, -w, h, d, -w, h, -d], [-1, 0, 0], 0, 0, q(d * 2), q(h * 2), wall); if (!(no & 8)) face([w, -h, d, w, -h, -d, w, h, -d, w, h, d], [1, 0, 0], 0, 0, q(d * 2), q(h * 2), wall); if (!(no & 16)) face([-w, h, d, w, h, d, w, h, -d, -w, h, -d], [0, 1, 0], 0, 0, q(w * 2), q(d * 2), o.m === LAMP ? () => 1 : lid); if (!(no & 32)) face([-w, -h, -d, w, -h, -d, w, -h, d, -w, -h, d], [0, -1, 0], 0, 0, q(w * 2), q(d * 2), () => .4);
  }
}
