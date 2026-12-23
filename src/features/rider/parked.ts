/** The city's parked scooters: two instanced meshes, a fine one up close and a plain one as far as the tiles go. */
import * as THREE from 'three/webgpu'; import type { Ctx, Tile, TileView } from '../../core/types'; import type { Solid } from '../../core/world'; import type { Packed } from '../../core/pack'; import { rnd } from '../../core/shapes'; import { tier } from '../../core/tiers'; import { mesh, onlyShadow, type Maps } from './stuff'; import * as TSL from 'three/tsl';
const { texture, vec3, smoothstep, positionView, uniform } = TSL as any;
const FINE = 17, SHADE = 48, NF = 12, NM = 320, NS = 64, KIND = 9, LEFT = 24;
/** A scooter that stands or lies somewhere. x, z: its place in the tile's list; px, py, pz and the three turns (order YXZ): where and how it really is. */
export interface Spot { x: number; y: number; z: number; m: THREE.Matrix4; id: number; fell: number; lean: number; px: number; py: number; pz: number; rx: number; ry: number; rz: number; /** What one bumps into; none while nobody is near. */ solid: Solid | null; /** Taken by the player. */ gone: boolean }
/** Where one stands and how: fell, lean: 1 to its left, -1 to its right. */ interface How { x: number; z: number; yaw: number; fell: number; lean: number; row: boolean }
/** What is upright and thin enough to lean on: signal, stop sign, lamp, bus stop, meter, name of the street: half their thickness. */ const POLES: Record<number, number> = { 0: .1, 1: .035, 2: .09, 7: .04, 8: .05, 12: .035 };
/** What one bumps into goes where the scooter is (core/world.ts puts it at the place in the tile: trees first, then things). */
const round = (ctx: Ctx, t: Tile, k: number): Solid | null => { const o = (ctx.world.slot(t.data.x0 + 1, t.data.z0 + 1) as any)?.near?.round[((t.data.a as any).t_kind?.length ?? 0) + k]; return o?.kind === 'scooter' ? o : null; };
function move(ctx: Ctx, t: Tile, k: number, x: number, z: number, r: number) { const n = (ctx.world.slot(t.data.x0 + 1, t.data.z0 + 1) as any)?.near, i = ((t.data.a as any).t_kind?.length ?? 0) + k, o = round(ctx, t, k); if (!o) return; o.x = x; o.z = z; o.r = r; const q = (Math.floor(x / 8) + 4096) * 8192 + Math.floor(z / 8) + 4096, l = n.rcell.get(q); if (!l) n.rcell.set(q, [i]); else if (!l.includes(i)) l.push(i); }
/** The rider's own lamp is on them: 0 while he walks. */ export const beam = uniform(1);
/** The paint of the ride without the extras. Its red and amber reflectors throw the rider's lamp back at night, and a little of the day. */
export function plain(m: Maps, ctx: Ctx, fine: boolean) {
  const s = new THREE.MeshStandardNodeMaterial(); s.map = m.map; s.roughnessMap = s.metalnessMap = m.orm; s.metalness = s.roughness = 1; if (fine) { s.aoMap = m.orm; s.normalMap = m.nor; } const c = texture(m.map).rgb, red = smoothstep(.10, .28, c.r.sub(c.g)), d = positionView.length(), cone = smoothstep(.86, .985, positionView.z.negate().div(d)), night = (ctx.u as any).night ?? uniform(0);
  s.emissiveNode = vec3(c.r, c.g, c.b).mul(red).mul(night.mul(beam).mul(cone).mul(30).div(d.mul(d).mul(.01).add(1)).add(.22)); s.name = fine ? 'scooter, parked' : 'scooter, far'; return s;
}
export class Parked {
  spots = new Map<string, Spot[]>(); private fine: THREE.InstancedMesh; private mid: THREE.InstancedMesh; private shade: THREE.InstancedMesh; group = new THREE.Group(); private at = new THREE.Vector3(1e9, 0, 0); private wait = 0; private dirty = true; shown = 0; /** Counts the changes of the list. */ stamp = 0;
  /** Places in the tiles from which the player took one: as long as the visit lasts. */ private taken = new Set<string>(); /** The one picked on the map whose tile is not here yet. */ private wish: { x: number; z: number } | null = null; /** Those the player left behind. */ left: Spot[] = []; /** The player's own while it stands and is drawn like the others. */ own: Spot | null = null;
  constructor(private ctx: Ctx, p: Packed, near: THREE.Material, far: THREE.Material, scene: THREE.Scene) { const make = (n: string, m: THREE.Material, k: number) => { const o = new THREE.InstancedMesh(mesh(p, n), m, k); o.instanceMatrix.setUsage(THREE.StreamDrawUsage); o.count = 0; o.frustumCulled = false; o.receiveShadow = true; o.name = 'parked ' + n; this.group.add(o); return o; }; this.fine = make('near', near, NF); this.mid = make('mid', far, NM); this.shade = make('mid', far, NS); this.shade.name = 'shadows of the parked'; onlyShadow(this.shade, scene); this.group.name = 'parked scooters'; }
  tile(t: Tile, ctx: Ctx): TileView | void {
    const a = t.data.a as any; if (!a.p_kind) return; const X0 = t.data.x0, Z0 = t.data.z0, key = `${t.i}_${t.j}`, list: Spot[] = [], all: number[] = []; for (let k = 0; k < a.p_kind.length; k++) if (a.p_kind[k] === KIND) all.push(X0 + a.p_pos[k * 2] / 50, Z0 + a.p_pos[k * 2 + 1] / 50, k);
    for (let q = 0; q < all.length; q += 3) {
      const x = all[q], z = all[q + 1], k = all[q + 2], yaw = a.p_yaw[k] / 65536 * Math.PI * 2, id = Math.abs((X0 * 31 + Z0 * 17 + k * 101) | 0) + a.p_var[k], how = this.how(t, ctx, x, z, yaw, id, all), px = how.x, pz = how.z, w = how.yaw, fx = Math.sin(w) * .56, fz = Math.cos(w) * .56, up = t.data.height(px + fx, pz + fz), dn = t.data.height(px - fx, pz - fz);
      const s = this.stand(px, (up + dn) / 2 + .14, pz, w, Math.atan((up - dn) / 1.12), id, how); s.x = x; s.z = z; list.push(s); s.solid = round(ctx, t, k); if (this.taken.has(`${x},${z}`)) this.vanish(s); else if (how.fell || how.lean) move(ctx, t, k, px + Math.cos(w) * .42 * how.fell, pz - Math.sin(w) * .42 * how.fell, how.fell ? .34 : .2);
    }
    if (!list.length) return; this.spots.set(key, list); this.touch(); if (this.wish) this.take(this.wish.x, this.wish.z); return { dispose: () => { if (this.spots.get(key) === list) { this.spots.delete(key); this.touch(); } } };
  }
  /** One in nine lies on its side, a few lean on a pole, a tree or a wall, the others stand, in a row where there are several. Whatever it does, 1.3 m of the pavement stay free: one that would lie across it stands. */
  private how(t: Tile, ctx: Ctx, x: number, z: number, yaw: number, id: number, all: number[]): How {
    const r = (k: number) => rnd(id, k + 40), sy = Math.sin(yaw), cy = Math.cos(yaw), o: How = { x, z, yaw, fell: 0, lean: 0, row: false }, a = t.data.a as any; let left = false, right = false;
    for (let q = 0; q < all.length; q += 3) { const dx = all[q] - x, dz = all[q + 1] - z, d = dx * dx + dz * dz; if (d < 1e-4 || d > 2.6) continue; const l = dx * cy - dz * sy; if (d < 1.7) o.row = true; if (l > 0) left = true; else right = true; }
    const g = ctx.graph.nearest(x, z, 18, e => e.ride && !e.tunnel && !e.bridge); if (!g) return o; const sign = g.side > 0 ? 1 : -1, wide = g.edge.walk, kerb = sign > 0 ? g.edge.wr : g.edge.wl, off = (px: number, pz: number) => ((pz - g.z) * g.dx - (px - g.x) * g.dz) * sign - kerb;
    const fits = (px: number, pz: number, s: number, c: number, l: number) => { let lo = 9, hi = -9; for (const [u, v] of [[.6, 0], [-.6, 0], [.5, l], [.1, l]]) { const d = off(px + s * u + c * v, pz + c * u - s * v); lo = Math.min(lo, d); hi = Math.max(hi, d); } return lo > -.05 && hi < wide + .1 && (wide - hi >= 1.35 || lo >= 1.35); };
    const alone = (px: number, pz: number) => { for (let q = 0; q < all.length; q += 3) { const d = Math.hypot(all[q] - px, all[q + 1] - pz); if (d < .75 && !(all[q] === x && all[q + 1] === z)) return false; } return true; };
    if (r(1) < .165) { const first = r(2) < .5 ? 1 : -1; for (const s of [first, -first]) if (!(s > 0 ? left : right) && fits(x, z, sy, cy, 1.12 * s)) { o.fell = s; return o; } }
    if (r(3) < .3 && !(left && right)) {
      // something upright within reach: beside it, with the bar against it
      let bx = 0, bz = 0, br = 0, bd = 2.1; const look = (px: number, pz: number, R: number) => { const d = Math.hypot(px - x, pz - z); if (d < bd) { bd = d; bx = px; bz = pz; br = R; } }; for (let k = 0; k < a.p_kind.length; k++) if (POLES[a.p_kind[k]]) look(t.data.x0 + a.p_pos[k * 2] / 50, t.data.z0 + a.p_pos[k * 2 + 1] / 50, POLES[a.p_kind[k]]); if (a.t_kind) for (let k = 0; k < a.t_kind.length; k++) look(t.data.x0 + a.t_pos[k * 2] / 50, t.data.z0 + a.t_pos[k * 2 + 1] / 50, .06 + a.t_size[k] * .008);
      if (br) { const s = (bx - x) * cy - (bz - z) * sy > 0 ? 1 : -1, d = br + .27, px = bx - cy * d * s - sy * .32, pz = bz + sy * d * s - cy * .32; if (alone(px, pz) && fits(px, pz, sy, cy, .3 * s)) { o.x = px; o.z = pz; o.lean = s; return o; } }
      const n = (ctx.world.slot(x, z) as any)?.near; let wd = 1.9; if (n) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const k of n.cells.get((Math.floor(x / 8) + i + 4096) * 8192 + Math.floor(z / 8) + j + 4096) ?? []) { if (n.who[k] !== -1 || n.fat[k] !== 0) continue; const ax = n.seg[k * 4], az = n.seg[k * 4 + 1], ex = n.seg[k * 4 + 2] - ax, ez = n.seg[k * 4 + 3] - az, l = Math.hypot(ex, ez); if (l < 2.4) continue; const u = ((x - ax) * ex + (z - az) * ez) / l; if (u < .8 || u > l - .8) continue; const v = ((x - ax) * ez - (z - az) * ex) / l, d = Math.abs(v); if (d < .1 || d > wd) continue; wd = d; const s = Math.sign(v), m = (d - .33) * s; o.x = x - ez / l * m; o.z = z + ex / l * m; o.yaw = Math.atan2(ex, ez) + (r(4) < .5 ? Math.PI : 0); o.lean = ((ax - x) * Math.cos(o.yaw) - (az - z) * Math.sin(o.yaw)) > 0 ? 1 : -1; }
      if (o.lean && !(alone(o.x, o.z) && fits(o.x, o.z, Math.sin(o.yaw), Math.cos(o.yaw), 0))) { o.x = x; o.z = z; o.yaw = yaw; o.lean = 0; }
    } return o;
  }
  private touch() { this.dirty = true; this.stamp++; }
  /** Leans on its stand to the left unless `how` says otherwise; some are pushed askew, less so in a row. yaw as in tile data: faces (sin, +cos). */
  private stand(x: number, y: number, z: number, yaw: number, slope: number, id: number, how?: How): Spot {
    const r = (k: number) => rnd(id, k), fell = how?.fell ?? 0, lean = how?.lean ?? 0, skew = lean ? 0 : (r(2) - .5) * (r(3) < .25 && !how?.row ? 1.1 : how?.row ? .12 : .16), m = new THREE.Matrix4();
    E.set(slope, yaw + Math.PI + skew, fell ? fell * 1.29 : lean ? lean * .19 : .075 + (r(5) - .5) * .02, 'YXZ'); Q.setFromEuler(E); m.compose(P.set(x, y + (fell ? .032 : -.004), z), Q, ONE); return { x, y, z, m, id, fell, lean, px: P.x, py: P.y, pz: P.z, rx: E.x, ry: E.y, rz: E.z, solid: null, gone: false };
  }
  /** One that stands just so. */
  put(x: number, y: number, z: number, rx: number, ry: number, rz: number, id: number): Spot { E.set(rx, ry, rz, 'YXZ'); return { x, y, z, m: new THREE.Matrix4().compose(P.set(x, y, z), Q.setFromEuler(E), ONE), id, fell: 0, lean: 0, px: x, py: y, pz: z, rx, ry, rz, solid: null, gone: false }; }
  /** The rider picked the one at x, z on the map: gone now, or as soon as its tile is here. */
  take(x: number, z: number) { let d = 2.2, best: Spot | null = null; const near = (s: Spot) => { const q = (s.x - x) ** 2 + (s.z - z) ** 2; if (q < d && !s.gone) { d = q; best = s; } }; for (const l of this.spots.values()) for (const s of l) near(s); for (const s of this.left) near(s); this.wish = best ? null : { x, z }; if (best) this.remove(best); }
  private vanish(s: Spot) { s.gone = true; if (s.solid) s.solid.r = -9; }
  /** Somebody has got onto this one. */
  remove(s: Spot) { const k = this.left.indexOf(s); if (k >= 0) { this.left.splice(k, 1); if (s.solid) this.ctx.world.moving.delete(s.solid); } else { this.taken.add(`${s.x},${s.z}`); } this.vanish(s); this.touch(); }
  /** Left behind by the player. */
  leave(s: Spot) { s.solid = { x: s.px, z: s.pz, r: .2, y: s.py, kind: 'thing' }; this.left.push(s); if (this.left.length > LEFT) this.remove(this.left[0]); this.touch(); }
  /** The player's own, while it is to be drawn with the others. */
  show(s: Spot | null) { if (this.own !== s) { this.own = s; this.dirty = true; } }
  /** Those within r metres. */
  around(x: number, z: number, r: number, out: Spot[]) { out.length = 0; for (const l of this.spots.values()) { if (Math.abs(l[0].x - x) > 270 || Math.abs(l[0].z - z) > 270) continue; for (const s of l) if (!s.gone && (s.px - x) ** 2 + (s.pz - z) ** 2 < r * r) out.push(s); } for (const s of this.left) if ((s.px - x) ** 2 + (s.pz - z) ** 2 < r * r) out.push(s); }
  frame(dt: number, ctx: Ctx) {
    this.wait -= dt; const c = ctx.camera.position; if (!this.dirty && (this.wait > 0 || (c.x - this.at.x) ** 2 + (c.z - this.at.z) ** 2 < 9)) return; if (this.wait > 0 && !this.dirty) return; this.wait = .35; this.dirty = false; this.at.copy(c); const g = this.group; g.position.set(Math.round(c.x), 0, Math.round(c.z)); g.updateMatrixWorld();
    let n = 0, m = 0, k = 0; const FAR = tier(ctx).parked; const put = (s: Spot) => { const d = (s.x - c.x) ** 2 + (s.z - c.z) ** 2 + (s.y - c.y) ** 2; if (d > FAR * FAR || s.gone) return; M.copy(s.m); M.elements[12] -= g.position.x; M.elements[14] -= g.position.z; if (d < SHADE * SHADE && k < NS) this.shade.setMatrixAt(k++, M); if (d < FINE * FINE && n < NF) this.fine.setMatrixAt(n++, M); else if (m < NM) this.mid.setMatrixAt(m++, M); };
    for (const l of this.spots.values()) { const f = l[0]; if ((f.x - c.x) ** 2 + (f.z - c.z) ** 2 > (FAR + 370) ** 2) continue; for (const s of l) put(s); } for (const s of this.left) { put(s); const near = (s.px - c.x) ** 2 + (s.pz - c.z) ** 2 < 3600; if (near !== ctx.world.moving.has(s.solid!)) near ? ctx.world.moving.add(s.solid!) : ctx.world.moving.delete(s.solid!); } if (this.own) put(this.own);
    this.fine.count = n; this.mid.count = m; this.shade.count = k; this.shade.visible = k > 0; this.shade.instanceMatrix.needsUpdate = true; this.fine.visible = n > 0; this.mid.visible = m > 0; this.fine.instanceMatrix.needsUpdate = this.mid.instanceMatrix.needsUpdate = true; this.shown = n + m;
  }
}
const E = new THREE.Euler(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), M = new THREE.Matrix4();
