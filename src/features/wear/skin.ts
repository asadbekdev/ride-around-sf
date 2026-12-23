/** The ground's own triangles of one tile, sorted into its 4 m cells: how high is it here, and which pieces of it lie under a box? Whatever is cut out of them fits kerbs, ramps and hills exactly. */
import { CELL, N, T } from '../../core/tile';
export class Skin {
  private start = new Uint32Array(N * N + 1); private tri: Uint32Array; /** Filled by at(). */ y = 0; cls = -1; lit = 0; nx = 0; nz = 0;
  constructor(readonly pos: Float32Array, readonly nor: Int8Array, readonly kind: Uint8Array, readonly idx: Uint32Array, wanted: number) {
    const cellOf = (k: number) => { const a = idx[k] * 3, b = idx[k + 1] * 3, c = idx[k + 2] * 3; return Math.min(N - 1, Math.max(0, (pos[a + 2] + pos[b + 2] + pos[c + 2]) / 3 / CELL | 0)) * N + Math.min(N - 1, Math.max(0, (pos[a] + pos[b] + pos[c]) / 3 / CELL | 0)); }, ok = (k: number) => wanted >> kind[idx[k] * 4] & 1;
    for (let k = 0; k < idx.length; k += 3) if (ok(k)) this.start[cellOf(k) + 1]++; for (let k = 0; k < N * N; k++) this.start[k + 1] += this.start[k]; const at = this.start.slice(); this.tri = new Uint32Array(at[N * N]); for (let k = 0; k < idx.length; k += 3) if (ok(k)) this.tri[at[cellOf(k)]++] = k;
  }
  /** All triangles of some classes, one after the other: f(three corners, class). */
  each(classes: number, f: (a: number, b: number, c: number) => void) { const { tri, idx, kind } = this; for (const k of tri) if (classes >> kind[idx[k] * 4] & 1) f(idx[k], idx[k + 1], idx[k + 2]); }
  /** What lies under a place (metres from the tile's corner)? Leaves y, cls, lit and the slope here; false where there is nothing of ours. */
  at(x: number, z: number): boolean {
    if (x < 0 || z < 0 || x >= T || z >= T) return false; const { pos, idx, tri, kind, nor } = this, c = (z / CELL | 0) * N + (x / CELL | 0); let best = -.02;
    for (let q = this.start[c]; q < this.start[c + 1]; q++) {
      const k = tri[q], i = idx[k], j = idx[k + 1], l = idx[k + 2], ax = pos[i * 3], az = pos[i * 3 + 2], bx = pos[j * 3] - ax, bz = pos[j * 3 + 2] - az, cx = pos[l * 3] - ax, cz = pos[l * 3 + 2] - az, d = bx * cz - bz * cx; if (Math.abs(d) < 1e-7) continue; const px = x - ax, pz = z - az, u = (px * cz - pz * cx) / d, v = (bx * pz - bz * px) / d, m = Math.min(u, v, 1 - u - v); if (m <= best) continue; best = m;
      const ay = pos[i * 3 + 1], by = pos[j * 3 + 1] - ay, cy = pos[l * 3 + 1] - ay; this.y = ay + by * u + cy * v; this.cls = kind[i * 4]; this.lit = Math.max(0, nor[i * 4 + 3] * (1 - u - v) + nor[j * 4 + 3] * u + nor[l * 4 + 3] * v) / 127; const gx = (by * cz - cy * bz) / d, gz = (cy * bx - by * cx) / d, n = 1 / Math.hypot(1, gx, gz); this.nx = -gx * n; this.nz = -gz * n; if (m > 0) break;
    }
    return best > -.02;
  }
  private a = new Float64Array(64); private b = new Float64Array(64);
  /** Cuts a box out of the ground: middle, way along (unit), half length and half width. Gives every piece as a flat list of (x, y, z, u, v), u and v from -1 to 1 along and across (across = to the right of the way in x and z: (-tz, tx)). */
  cut(cx: number, cz: number, tx: number, tz: number, hl: number, hw: number, classes: number, f: (p: Float64Array, n: number) => void) {
    const { pos, idx, tri, kind } = this, ex = Math.abs(tx) * hl + Math.abs(tz) * hw, ez = Math.abs(tz) * hl + Math.abs(tx) * hw, c0 = Math.max(0, Math.floor((cx - ex) / CELL)), c1 = Math.min(N - 1, Math.floor((cx + ex) / CELL)), r0 = Math.max(0, Math.floor((cz - ez) / CELL)), r1 = Math.min(N - 1, Math.floor((cz + ez) / CELL));
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) for (let q = this.start[r * N + c]; q < this.start[r * N + c + 1]; q++) {
      const k = tri[q]; if (!(classes >> kind[idx[k] * 4] & 1)) continue; let p = this.a, o = this.b, n = 3, u0 = 9, u1 = -9, v0 = 9, v1 = -9;
      for (let e = 0; e < 3; e++) { const i = idx[k + e] * 3, x = pos[i], z = pos[i + 2], u = ((x - cx) * tx + (z - cz) * tz) / hl, v = ((z - cz) * tx - (x - cx) * tz) / hw; p[e * 5] = x; p[e * 5 + 1] = pos[i + 1]; p[e * 5 + 2] = z; p[e * 5 + 3] = u; p[e * 5 + 4] = v; if (u < u0) u0 = u; if (u > u1) u1 = u; if (v < v0) v0 = v; if (v > v1) v1 = v; }
      if (u0 >= 1 || u1 <= -1 || v0 >= 1 || v1 <= -1) continue;
      for (let s = 0; s < 4 && n > 2; s++) {
        const w = 3 + (s >> 1), g = s & 1 ? -1 : 1; if (s === 0 ? u1 <= 1 : s === 1 ? u0 >= -1 : s === 2 ? v1 <= 1 : v0 >= -1) continue; let m = 0;      // g * value <= 1
        for (let e = 0; e < n; e++) { const h = (e + 1) % n, d = 1 - g * p[e * 5 + w], D = 1 - g * p[h * 5 + w]; if (d >= 0) { for (let y = 0; y < 5; y++) o[m * 5 + y] = p[e * 5 + y]; m++; } if (d >= 0 !== D >= 0) { const t = d / (d - D); for (let y = 0; y < 5; y++) o[m * 5 + y] = p[e * 5 + y] + (p[h * 5 + y] - p[e * 5 + y]) * t; m++; } }
        const t = p; p = o; o = t; n = m;
      }
      if (n > 2) f(p, n);
    }
  }
}
