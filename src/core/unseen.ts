/** What stands behind the houses of a street, or behind a hill, is not drawn. For 2048 directions round the eye this knows how high the houses near by reach; a tile, a piece of a bridge or a heap of far boxes that stays below that line, and lies beyond those houses, is left out of the picture (never out of the shadows).
 *  The line is kept low on purpose (houses count with 60 % of their height, 11 m at most), so nothing goes missing. It is worked out for where the eye is and for where it will be a moment later, and the lower of the two counts. */
import { Box3, StandardDrawingPipeline, type Object3D, type Camera } from 'three/webgpu'; import type { Parts } from './parts'; import type { Ctx } from './types'; import { taken } from './taken'; import type { TileData } from './tile'; import { tier } from './tiers';
const RAYS = 2048, TAU = Math.PI * 2, PER = RAYS / TAU, OPEN = -9, /** Houses within so many metres hide what lies beyond that. */ SHELL = [45, 110, 230], N = SHELL.length, FAR = SHELL[N - 1];
/** Hills: their line in 512 directions, up to each of these distances; counted SLACK metres lower than they are, good for as long as the eye has moved less than MOVE. */
const BANDS = [300, 600, 1000, 1600, 2500, 4000, 7000], M = BANDS.length, SLACK = 5, MOVE = 4, HR = RAYS / 4;
const NONE = new Float32Array(RAYS).fill(OPEN);
interface Walls { x0: number; z0: number; n: number; /** For each house: first wall, walls, middle x z, radius, safe top. */ at: Float32Array; /** Corners in world metres, each ring closed. */ pts: Float32Array }
interface Known { x: number; z: number; y: number; g: any; box: Box3 | null; stamp: number; hidden: boolean }
export class Unseen extends (StandardDrawingPipeline as any) {
  on = true; /** Counts up with every new line. */ version = 0; private tiles = new Map<string, Walls>(); /** Tiles too far away to hide anything yet. */ private raw = new Map<string, TileData>(); private low: Float32Array[] = SHELL.map(() => new Float32Array(RAYS).fill(OPEN)); private a: Float32Array[] = SHELL.map(() => new Float32Array(RAYS)); private b: Float32Array[] = SHELL.map(() => new Float32Array(RAYS));
  private hill: Float32Array[] = BANDS.map(() => new Float32Array(HR).fill(OPEN)); private hx = 1e9; private hy = 0; private hz = 1e9;
  private known = new WeakMap<Object3D, Known>(); private px = 1e9; private py = 0; private pz = 1e9; private qx = 1e9; private qz = 1e9; private lx = 0; private lz = 0; private vx = 0; private vz = 0; private last = 0; private ex = 0; private ey = 0; private ez = 0; active = false; stats = { hidden: 0, drawn: 0, ms: 0 }; /** Single things narrower than so many metres for each metre they are away are too small to see (`speck` in tiers.ts). */ private least = 0;
  /** Without WebGPU three.js draws one stretch at a time: from the first to the last square that can be seen. */ private one: boolean;
  constructor(private ctx: Ctx) {
    super(); this.one = !(ctx.renderer as any).backend.isWebGPUBackend; const gather = (t: { i: number; j: number; lod: number; data: TileData }) => { const k = `${t.i}_${t.j}`; if (!this.tiles.has(k)) { if (t.lod === 0) { this.raw.delete(k); this.tiles.set(k, walls(t.data)); } else this.raw.set(k, t.data); } this.px = this.qx = 1e9; };
    ctx.on('tile', gather); ctx.on('tile-gone', (s: any) => { this.raw.delete(`${s.i}_${s.j}`); if (this.tiles.delete(`${s.i}_${s.j}`)) this.px = this.qx = 1e9; });
  }
  /** Call once a frame, when the camera stands where it will be drawn from. */
  look() {
    const e = this.ctx.camera.position, t = performance.now(), dt = Math.min(.2, (t - this.last) / 1000); this.last = t; const jump = Math.hypot(e.x - this.lx, e.z - this.lz); if (dt > .002) { const k = jump > 5 ? 0 : 1 / dt; this.vx += ((e.x - this.lx) * k - this.vx) * .3; this.vz += ((e.z - this.lz) * k - this.vz) * .3; } this.lx = e.x; this.lz = e.z; this.ex = e.x; this.ey = e.y; this.ez = e.z; this.stats.hidden = this.stats.drawn = 0;
    const c = this.ctx.camera; this.least = tier(this.ctx).speck * 2 * Math.tan(c.fov * Math.PI / 360) / c.zoom / (this.ctx.renderer.domElement.height || 810);
    const h = this.on ? this.ctx.world.hills : undefined; if (h && (Math.hypot(e.x - this.hx, e.z - this.hz) > MOVE || Math.abs(e.y - this.hy) > 1)) { this.hx = e.x; this.hy = e.y; this.hz = e.z; this.ridges(h); this.version++; } else if (!h && this.hx < 1e8) { this.hx = 1e9; for (const o of this.hill) o.fill(OPEN); this.version++; }
    for (const [k, d] of this.raw) if (Math.hypot(Math.max(d.x0 - e.x, 0, e.x - d.x0 - 256), Math.max(d.z0 - e.z, 0, e.z - d.z0 - 256)) < FAR + 40) { this.raw.delete(k); this.tiles.set(k, walls(d)); this.px = this.qx = 1e9; break; }      // one a frame
    this.active = this.on && this.tiles.size > 0 && e.y - this.ctx.world.height(e.x, e.z) < 45; if (!this.active) { if (this.px < 1e8) { this.px = 1e9; this.version++; } return; }
    // still between the two places it was worked out for, and are those no further apart than one rides in a moment?
    const far = Math.hypot(this.vx, this.vz) * .4 + .5, ax = this.qx - this.px, az = this.qz - this.pz, l = ax * ax + az * az, u = l > 0 ? Math.max(0, Math.min(1, ((e.x - this.px) * ax + (e.z - this.pz) * az) / l)) : 0; if (Math.hypot(e.x - this.px - ax * u, e.z - this.pz - az * u) < .22 && Math.abs(e.y - this.py) < .5 && (u < .75 || l < .05) && l < far * far) return;
    const near = Math.hypot(e.x - this.qx, e.z - this.qz) < .25 && Math.abs(e.y - this.py) < .3, ahead = .2 * Math.min(1, 14 / (Math.hypot(this.vx, this.vz) || 1)), nx = e.x + this.vx * ahead, nz = e.z + this.vz * ahead; if (near) { const c = this.a; this.a = this.b; this.b = c; } else this.line(e.x, e.y, e.z, this.a); this.px = near ? this.qx : e.x; this.pz = near ? this.qz : e.z; this.py = e.y; this.qx = nx; this.qz = nz;
    if (Math.hypot(nx - this.px, nz - this.pz) > .1) this.line(nx, e.y, nz, this.b); else { this.qx = this.px; this.qz = this.pz; for (let s = 0; s < N; s++) this.b[s].set(this.a[s]); }
    for (let s = 0; s < N; s++) { const o = this.low[s], a = this.a[s], b = this.b[s]; for (let k = 0; k < RAYS; k++) o[k] = a[k] < b[k] ? a[k] : b[k]; } this.version++; this.stats.ms = this.stats.ms * .9 + (performance.now() - t) * .1;
  }
  /** The same for the hills, from the coarse map of the city. */
  private ridges({ a, w, h, s, x0, z0 }: { a: Int16Array; w: number; h: number; s: number; x0: number; z0: number }) {
    const { hx, hy, hz, hill } = this; for (let k = 0; k < HR; k++) {
      const t = k / HR * TAU, sx = Math.sin(t) / s, sz = -Math.cos(t) / s, ox = (hx - x0) / s, oz = (hz - z0) / s; let top = OPEN, d = 90; for (let b = 0; b < M; b++) { const end = BANDS[b]; for (; d < end; d = d * 1.09 + 4) { const u = ox + sx * d, v = oz + sz * d; if (u < 0 || v < 0 || u >= w - 1 || v >= h - 1) { d = 1e9; break; } const c = u | 0, r = v | 0, f = u - c, g = v - r, q = r * w + c, y = (a[q] * (1 - f) + a[q + 1] * f) * (1 - g) + (a[q + w] * (1 - f) + a[q + w + 1] * f) * g, up = (y / 10 - SLACK - hy) / d; if (up > top) top = up; } hill[b][k] = top; }
    }
  }
  /** Height over the distance that the houses reach, in every direction. */
  private line(x: number, y: number, z: number, out: Float32Array[]) {
    for (const o of out) o.fill(OPEN);
    for (const w of this.tiles.values()) {
      if (x < w.x0 - FAR || z < w.z0 - FAR || x > w.x0 + 256 + FAR || z > w.z0 + 256 + FAR) continue; const { at, pts } = w;
      for (let h = 0, end = w.n * 6; h < end; h += 6) {
        const mx = at[h + 2] - x, mz = at[h + 3] - z, r = at[h + 4], up = at[h + 5] - y, d2 = mx * mx + mz * mz; if (up < .4 || d2 > (FAR + r) * (FAR + r)) continue;
        for (let p = at[h] * 2, e = p + at[h + 1] * 2; p < e; p += 2) {
          const x0 = pts[p] - x, z0 = pts[p + 1] - z, x1 = pts[p + 2] - x, z1 = pts[p + 3] - z, c = x0 * z1 - z0 * x1; if (c >= 0) continue; // looks away from the eye
          const d = Math.sqrt(Math.max(x0 * x0 + z0 * z0, x1 * x1 + z1 * z1)); if (d > FAR) continue; let s = 0; while (d > SHELL[s]) s++; const t = up / d, o = out[s]; let a = Math.atan2(x0, -z0) * PER, b = Math.atan2(x1, -z1) * PER; if (a > b) { const q = a; a = b; b = q; } if (b - a > RAYS / 2) { const q = a + RAYS; a = b; b = q; }
          for (let k = Math.ceil(a), m = Math.floor(b); k <= m; k++) { const q = k & (RAYS - 1); if (o[q] < t) o[q] = t; }
        }
      }
    }
    for (let s = 1; s < N; s++) { const o = out[s], i = out[s - 1]; for (let k = 0; k < RAYS; k++) if (i[k] > o[k]) o[k] = i[k]; }
  }
  /** Is a box on the ground, reaching up to `top`, out of sight behind the houses and hills? */
  behind(x0: number, z0: number, x1: number, z1: number, top: number): boolean {
    if (!this.on) return false; const { ex, ey, ez } = this, dx = Math.max(x0 - ex, 0, ex - x1), dz = Math.max(z0 - ez, 0, ez - z1), d = Math.sqrt(dx * dx + dz * dz); if (d <= SHELL[0]) return false; let s = 0; while (s < N - 1 && d > SHELL[s + 1]) s++; let m = -1; while (m < M - 1 && d > BANDS[m + 1] + MOVE) m++; if (!this.active && m < 0) return false;
    const up = top - ey, t = up > 0 ? up / d : up / Math.hypot(Math.max(ex - x0, x1 - ex), Math.max(ez - z0, z1 - ez)), o = this.active ? this.low[s] : NONE, l = m < 0 ? NONE : this.hill[m], cx = (x0 + x1) / 2 - ex, cz = (z0 + z1) / 2 - ez; let a = 0, b = 0;
    for (let k = 0; k < 4; k++) { const x = (k & 1 ? x1 : x0) - ex, z = (k & 2 ? z1 : z0) - ez, v = Math.atan2(cx * z - cz * x, cx * x + cz * z); if (v < a) a = v; if (v > b) b = v; }
    const mid = Math.atan2(cx, -cz) * PER; for (let k = Math.floor(mid + a * PER) - 1, e = Math.ceil(mid + b * PER) + 1; k <= e; k++) if (o[k & (RAYS - 1)] <= t) { const q = k >> 2; if (m < 0 || l[q & (HR - 1)] <= t || l[q + 1 & (HR - 1)] <= t) return false; } return true;
  }
  /** Beyond `reach` metres (`userData.reach`), or too small to be seen from here? */
  private far(b: Box3, reach: number) { const { min, max } = b, x = Math.max(min.x - this.ex, 0, this.ex - max.x), y = Math.max(min.y - this.ey, 0, this.ey - max.y), z = Math.max(min.z - this.ez, 0, this.ez - max.z), d = Math.sqrt(x * x + y * y + z * z); return d > reach || this.least > 0 && Math.hypot(max.x - min.x, max.y - min.y, max.z - min.z) < d * this.least; }
  /** Where an object stands; null for what cannot be told. */
  private place(o: any): Box3 | null {
    const g = o.geometry, b = o.isInstancedMesh ? (o.boundingBox ?? (o.computeBoundingBox(), o.boundingBox)) : g.boundingBox ?? (g.isInstancedBufferGeometry ? null : (g.computeBoundingBox(), g.boundingBox)); if (!b || b.isEmpty()) return null; return new Box3().copy(b).applyMatrix4(o.matrixWorld);
  }
  /** Which squares of a tile's mesh are drawn (parts.ts)? Leaves them in `runs`: number of runs, then first index and length of each. False: none.
   *  A feature may choose among them for the eye: userData.want, one number a square (row * 4 + column), 0 = not; userData.reach, metres beyond which none is drawn. */
  private pick(o: any, p: Parts, eye: boolean): boolean {
    const { at, box, cell } = p, reach = eye ? o.userData.reach : undefined, e = o.matrixWorld.elements, x = e[12], y = e[13], z = e[14], want: Uint8Array | undefined = eye ? o.userData.want : undefined, F = (this as any)._frustum, n = cell.length, r: number[] = o.runs ??= []; let c = 0, last = -1;
    for (let k = 0; k < n; k++) { if (want && !want[cell[k]]) continue; const q = k * 6; BOX.min.set(box[q] + x, box[q + 1] + y, box[q + 2] + z); BOX.max.set(box[q + 3] + x, box[q + 4] + y, box[q + 5] + z); if (reach && Math.hypot(Math.max(BOX.min.x - this.ex, 0, this.ex - BOX.max.x), Math.max(BOX.min.z - this.ez, 0, this.ez - BOX.max.z)) > reach) continue; if (this.on && (!F.intersectsBox(BOX) || eye && this.behind(BOX.min.x, BOX.min.z, BOX.max.x, BOX.max.z, BOX.max.y))) continue; if (last === k - 1 && c) r[c * 2] += at[k + 1] - at[k]; else { r[c * 2 + 1] = at[k]; r[c * 2 + 2] = at[k + 1] - at[k]; c++; } last = k; }
    r[0] = c; if (!c) return false; if (!this.one) return true; const g = o.geometry; g.drawRange.start = r[1]; g.drawRange.count = r[c * 2 - 1] + r[c * 2] - r[1]; return true;
  }
  isCulled(o: any, camera: Camera): boolean {
    const mine = camera === this.ctx.camera; if (mine && o.material.userData?.shadowOnly) return true; if (super.isCulled(o, camera)) return true; const p = o.geometry.userData.parts as Parts | undefined; if (p) return !this.pick(o, p, mine); if (!mine || !this.on || !o.frustumCulled) return false;
    let k = this.known.get(o); const e = o.matrixWorld.elements; if (!k) this.known.set(o, k = { x: 1e9, y: 0, z: 0, g: null, box: null, stamp: -1, hidden: false }); if (k.g !== o.geometry || k.x !== e[12] || k.z !== e[14] || k.y !== e[13]) { k.g = o.geometry; k.x = e[12]; k.y = e[13]; k.z = e[14]; k.box = this.place(o); k.stamp = -1; }
    if (k.stamp !== this.version) { k.stamp = this.version; const b = k.box; k.hidden = !!b && (this.far(b, o.userData.reach ?? 1e9) || this.behind(b.min.x, b.min.z, b.max.x, b.max.z, b.max.y)); } if (k.hidden) this.stats.hidden++; else this.stats.drawn++; return k.hidden;
  }
}
const BOX = new Box3();
/** Lets one draw call of three.js draw several stretches of the index. */
export function runs(renderer: any) {
  const b = renderer.backend; if (!b.isWebGPUBackend || b._runs) return; b._runs = true; const draw = b._draw; b._draw = function (o: any, info: any, rc: any, pipe: any, bind: any, vb: any, dp: any, pass: any, sets: any, slot: any) {
    const r: number[] | null = o.object.runs; if (!r || r[0] < 1 || !dp) return draw.call(this, o, info, rc, pipe, bind, vb, dp, pass, sets, slot); dp.firstVertex = r[1]; dp.vertexCount = r[2]; draw.call(this, o, info, rc, pipe, bind, vb, dp, pass, sets, slot); for (let k = 1; k < r[0]; k++) { pass.drawIndexed(r[k * 2 + 2], dp.instanceCount, r[k * 2 + 1], 0, 0); info.update(o.object, r[k * 2 + 2], dp.instanceCount); }
  };
}
/** Outlines of a tile's houses. Sheds, canopies and what hangs in the air do not count. */
function walls(t: TileData): Walls {
  const a = t.a, at: number[] = [], pts: number[] = []; let p = 0, r = 0, n = 0; if (a.b_h) for (let b = 0; b < a.b_h.length; b++) {
    const c = a.b_ring[r], first = p; for (let q = 0; q < a.b_rings[b]; q++) p += a.b_ring[r++]; if (a.b_min[b] > 25 || a.b_kind[b] > 8 || a.b_h[b] < 175 || c < 3) continue;
    let x = 0, z = 0, R = 0; for (let k = 0; k < c; k++) { x += a.b_pts[(first + k) * 2]; z += a.b_pts[(first + k) * 2 + 1]; } x = t.x0 + x / c / 50; z = t.z0 + z / c / 50; if (taken(x, z)) continue; const s = pts.length / 2;
    for (let k = 0; k <= c; k++) { const q = (first + k % c) * 2, X = t.x0 + a.b_pts[q] / 50, Z = t.z0 + a.b_pts[q + 1] / 50; pts.push(X, Z); R = Math.max(R, Math.hypot(X - x, Z - z)); } at.push(s, c, x, z, R, (a.b_lo[b] + a.b_hi[b]) / 100 + Math.min(11, a.b_h[b] / 50 * .6)); n++;
  }
  return { x0: t.x0, z0: t.z0, n, at: new Float32Array(at), pts: new Float32Array(pts) };
}
