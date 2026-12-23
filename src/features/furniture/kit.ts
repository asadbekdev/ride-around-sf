/** A small workshop for street furniture: turned, bent, extruded and boxed parts with paint on them, collected into one geometry. y is up, +z is the front. */
import * as THREE from 'three/webgpu';
export interface Paint { /** Dull 1 .. mirror 0. */ rough?: number; metal?: number; /** Light channel, see material.ts. */ glow?: number; /** 0..1: how far the colour of the instance colours this. */ tint?: number; /** Takes its picture from the sheet of decals. */ decal?: boolean }
type V = [number, number, number];
export class Kit {
  P: number[] = []; N: number[] = []; C: number[] = []; M: number[] = []; UV: number[] = []; I: number[] = []; private m = new THREE.Matrix4(); private n3 = new THREE.Matrix3(); private c = [128, 128, 128, 128]; private k = [0, 0, 0, 0]; private v = new THREE.Vector3(); /** Every vertex drawn sways with this share of the instance's lean. */ lean = 0;
  /** q: 0 close by, 1 across the street, 2 far away. */ constructor(public q = 0) { this.n3.identity(); }
  paint(hex: number, o: Paint = {}) { this.c = [hex >> 16, hex >> 8 & 255, hex & 255, Math.round((o.rough ?? .6) * 255)]; this.k = [Math.round((o.metal ?? 0) * 255), o.glow ?? 0, Math.round((o.tint ?? 0) * 255), o.decal ? 255 : 0]; return this; }
  /** Everything f makes is turned (about x, y, z) and then moved. */
  at(x: number, y: number, z: number, f: () => void, ry = 0, rx = 0, rz = 0, s = 1) { const m = this.m, n = this.n3; this.m = m.clone().multiply(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')), new THREE.Vector3(s, s, s))); this.n3 = new THREE.Matrix3().getNormalMatrix(this.m); f(); this.m = m; this.n3 = n; return this; }
  vert(x: number, y: number, z: number, nx: number, ny: number, nz: number, u = 0, v = 0) { const q = this.v; q.set(x, y, z).applyMatrix4(this.m); this.P.push(q.x, q.y, q.z); q.set(nx, ny, nz).applyMatrix3(this.n3).normalize(); this.N.push(q.x, q.y, q.z); this.C.push(...this.c); this.M.push(...this.k); this.UV.push(u, v); return this.P.length / 3 - 1; }
  tri(a: number, b: number, c: number) { this.I.push(a, b, c); }
  /** Flat four-cornered face, corners against the clock seen from its front; the picture stands upright on it (a = bottom left). */
  quad(a: V, b: V, c: V, d: V, uv = [0, 0, 1, 1]) { const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], wx = d[0] - a[0], wy = d[1] - a[1], wz = d[2] - a[2], n: V = [uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx], i = this.vert(...a, ...n, uv[0], uv[1]); this.vert(...b, ...n, uv[2], uv[1]); this.vert(...c, ...n, uv[2], uv[3]); this.vert(...d, ...n, uv[0], uv[3]); this.I.push(i, i + 1, i + 2, i, i + 2, i + 3); return this; }
  /** Box around (x, y, z), its edges cut by b. */
  box(x: number, y: number, z: number, w: number, h: number, d: number, b = .006) {
    const X = w / 2, Y = h / 2, Z = d / 2; if (this.q > 0) b = 0; b = Math.min(b, X * .9, Y * .9, Z * .9);
    const f = (ax: number, s: number) => { const p = (u: number, v: number): V => ax === 0 ? [x + s * X, y + v * (Y - b), z - s * u * (Z - b)] : ax === 1 ? [x + u * (X - b), y + s * Y, z - s * v * (Z - b)] : [x + s * u * (X - b), y + v * (Y - b), z + s * Z]; this.quad(p(-1, -1), p(1, -1), p(1, 1), p(-1, 1)); };
    for (const a of [0, 1, 2]) for (const s of [-1, 1]) f(a, s); if (!b) return this;
    for (const s of [-1, 1]) for (const t of [-1, 1]) { const e = (p: V, q: V, r: V, o: V, n: V) => { const ux = q[0] - p[0], uy = q[1] - p[1], uz = q[2] - p[2], wx = o[0] - p[0], wy = o[1] - p[1], wz = o[2] - p[2]; ((uy * wz - uz * wy) * n[0] + (uz * wx - ux * wz) * n[1] + (ux * wy - uy * wx) * n[2]) > 0 ? this.quad(p, q, r, o) : this.quad(q, p, o, r); };
      e([x + s * X, y - Y + b, z + t * (Z - b)], [x + s * X, y + Y - b, z + t * (Z - b)], [x + s * (X - b), y + Y - b, z + t * Z], [x + s * (X - b), y - Y + b, z + t * Z], [s, 0, t]);
      e([x + s * X, y + t * (Y - b), z - Z + b], [x + s * X, y + t * (Y - b), z + Z - b], [x + s * (X - b), y + t * Y, z + Z - b], [x + s * (X - b), y + t * Y, z - Z + b], [s, t, 0]);
      e([x - X + b, y + s * Y, z + t * (Z - b)], [x + X - b, y + s * Y, z + t * (Z - b)], [x + X - b, y + s * (Y - b), z + t * Z], [x - X + b, y + s * (Y - b), z + t * Z], [0, s, t]);
      for (const r of [-1, 1]) { const A: V = [x + r * X, y + s * (Y - b), z + t * (Z - b)], B: V = [x + r * (X - b), y + s * Y, z + t * (Z - b)], C: V = [x + r * (X - b), y + s * (Y - b), z + t * Z], n: V = [r, s, t], i = this.vert(...A, ...n), j = this.vert(...B, ...n), k = this.vert(...C, ...n); r * s * t > 0 ? this.I.push(i, j, k) : this.I.push(i, k, j); } }
    return this;
  }
  /** Turned on a lathe: outline as [radius, height] from below. Corners sharper than 32 degrees stay corners. flute: a ripple of that depth around. sides: a fixed number of flat sides. */
  lathe(o: number[][], seg: number, a: { sides?: number; flute?: number; from?: number; to?: number } = {}) {
    const n = a.sides ?? Math.max(5, Math.round(seg * [1, .55, .34][this.q])), f0 = a.from ?? 0, f1 = a.to ?? Math.PI * 2, flat = !!a.sides, s = o.map((p, i) => { const q = o[i + 1]; if (!q) return null; const dr = q[0] - p[0], dy = q[1] - p[1], l = Math.hypot(dr, dy) || 1; return [dy / l, -dr / l, l]; });
    for (let i = 0; i < o.length - 1; i++) { const m = s[i]!; if (m[2] < 1e-5) continue; const pr = s[i - 1], nx = s[i + 1], mix = (e: any) => { if (!e || e[0] * m[0] + e[1] * m[1] < .85) return m; const x = m[0] + e[0], y = m[1] + e[1], l = Math.hypot(x, y); return [x / l, y / l]; }, na = mix(pr), nb = mix(nx), base = this.P.length / 3;
      for (let k = 0; k < (flat ? n * 2 : n + 1); k++) { const t = flat ? (k + 1 >> 1) : k, g = f0 + (f1 - f0) * t / n, gn = flat ? f0 + (f1 - f0) * ((k >> 1) + .5) / n : g, c = Math.cos(g), z = Math.sin(g), cn = Math.cos(gn), zn = Math.sin(gn), w = a.flute && !(k & 1) ? 1 - a.flute : 1; const [r0, y0] = o[i], [r1, y1] = o[i + 1]; this.vert(c * r0 * w, y0, z * r0 * w, cn * na[0], na[1], zn * na[0], t / n * 1, 0); this.vert(c * r1 * w, y1, z * r1 * w, cn * nb[0], nb[1], zn * nb[0], t / n, 1); }
      for (let k = 0; k < n; k++) { const b = base + (flat ? k * 4 : k * 2); this.I.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); } }
    return this;
  }
  cyl(x: number, y: number, z: number, r: number, h: number, seg = 14, r2 = r) { return this.at(x, y, z, () => { this.lathe([[0, 0], [r, 0], [r2, h], [0, h]], seg); }); }
  ball(x: number, y: number, z: number, r: number, seg = 14, tall = 1) { return this.at(x, y, z, () => { const n = Math.max(3, Math.round(seg * .55 * [1, .6, .5][this.q])), p: number[][] = []; for (let k = 0; k <= n; k++) { const a = -Math.PI / 2 + k / n * Math.PI; p.push([Math.cos(a) * r, Math.sin(a) * r * tall]); } this.lathe(p, seg); }); }
  /** Pipe along points; r a number or one for every point. */
  tube(p: V[], r: number | number[], seg = 8) {
    const n = Math.max(3, Math.round(seg * [1, .6, .45][this.q])), T = new THREE.Vector3(), U = new THREE.Vector3(), W = new THREE.Vector3(), A = new THREE.Vector3(), B = new THREE.Vector3(); let base = -1; const R = (i: number) => typeof r === 'number' ? r : r[i];
    for (let i = 0; i < p.length; i++) { A.set(...p[Math.max(0, i - 1)]); B.set(...p[Math.min(p.length - 1, i + 1)]); T.copy(B).sub(A).normalize(); if (!i) { U.set(Math.abs(T.y) > .9 ? 1 : 0, Math.abs(T.y) > .9 ? 0 : 1, 0); } U.addScaledVector(T, -U.dot(T)).normalize(); W.crossVectors(T, U); const s = this.P.length / 3; for (let k = 0; k <= n; k++) { const a = k / n * Math.PI * 2, c = Math.cos(a), z = Math.sin(a), nx = U.x * c + W.x * z, ny = U.y * c + W.y * z, nz = U.z * c + W.z * z; this.vert(p[i][0] + nx * R(i), p[i][1] + ny * R(i), p[i][2] + nz * R(i), nx, ny, nz, k / n, i); } if (base >= 0) for (let k = 0; k < n; k++) this.I.push(base + k, base + k + 1, s + k, s + k, base + k + 1, s + k + 1); base = s; }
    for (const e of [0, p.length - 1]) { const o = p[e], q = p[e ? e - 1 : 1], d: V = [o[0] - q[0], o[1] - q[1], o[2] - q[2]], c = this.vert(...o, ...d), s = e ? base : 0, st = e ? base : c - 1 - (n + 1) * p.length + 1; for (let k = 0; k < n; k++) { const g = (e ? s : st) + k; const a = this.copy(g, d), b = this.copy(g + 1, d); e ? this.I.push(c, a, b) : this.I.push(c, b, a); } }
    return this;
  }
  private copy(i: number, n: V) { const o = this.P; const q = this.v.set(...n).applyMatrix3(this.n3).normalize(); this.P.push(o[i * 3], o[i * 3 + 1], o[i * 3 + 2]); this.N.push(q.x, q.y, q.z); this.C.push(...this.c); this.M.push(...this.k); this.UV.push(0, 0); return this.P.length / 3 - 1; }
  /** Convex outline in x-y (against the clock seen from +z), z0..z1 thick. */
  slab(o: number[][], z0: number, z1: number, sides = true) {
    const n = o.length; for (const [z, s] of [[z1, 1], [z0, -1]]) { const b = this.P.length / 3; for (const [x, y] of o) this.vert(x, y, z, 0, 0, s, x, y); for (let k = 1; k < n - 1; k++) s > 0 ? this.I.push(b, b + k, b + k + 1) : this.I.push(b, b + k + 1, b + k); }
    if (sides) for (let k = 0; k < n; k++) { const [x0, y0] = o[k], [x1, y1] = o[(k + 1) % n]; this.quad([x0, y0, z0], [x1, y1, z0], [x1, y1, z1], [x0, y0, z1]); } return this;
  }
  /** Only the front of such an outline. */
  face(o: number[][], z: number) { const b = this.P.length / 3; for (const [x, y] of o) this.vert(x, y, z, 0, 0, 1, x, y); for (let k = 1; k < o.length - 1; k++) this.I.push(b, b + k, b + k + 1); return this; }
  /** Curved sheet from f(u, v), both sides; u and v go from 0 to 1. */
  sheet(f: (u: number, v: number) => V, nu: number, nv: number, both = true) {
    const e = 1e-3, one = (s: number) => { const b = this.P.length / 3; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv, p = f(u, v), a = f(u + e, v), c = f(u, v + e), x = a[0] - p[0], y = a[1] - p[1], z = a[2] - p[2], X = c[0] - p[0], Y = c[1] - p[1], Z = c[2] - p[2]; this.vert(...p, (y * Z - z * Y) * s, (z * X - x * Z) * s, (x * Y - y * X) * s, u, v); }
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const k = b + j * (nu + 1) + i, w = nu + 1; s > 0 ? this.I.push(k, k + 1, k + w, k + w, k + 1, k + w + 1) : this.I.push(k, k + w, k + 1, k + 1, k + w, k + w + 1); } }; one(1); if (both) one(-1); return this;
  }
  done(): THREE.BufferGeometry { const g = new THREE.BufferGeometry(), a = (n: string, v: any, s: number, norm = false) => g.setAttribute(n, new THREE.BufferAttribute(v, s, norm)), nn = new Int8Array(this.N.length / 3 * 4); for (let k = 0; k < this.N.length / 3; k++) for (let c = 0; c < 3; c++) nn[k * 4 + c] = Math.round(this.N[k * 3 + c] * 127); a('position', new Float32Array(this.P), 3); a('normal', nn, 4, true); a('paint', new Uint8Array(this.C), 4, true); a('kind', new Uint8Array(this.M), 4, true); a('uv', new Float32Array(this.UV), 2); g.setIndex(this.P.length / 3 > 65535 ? this.I : new THREE.BufferAttribute(new Uint16Array(this.I), 1)); return g; }
}
