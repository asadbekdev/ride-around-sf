/** 555 California Street: 237 m of polished red-brown granite and bronze glass, its walls folded into sawtooth bays that end at different heights. */
import { GRID, PLAIN, type Landmark, type P2, type Paint, type Shape } from './kit';
import { offset } from './parts';
const X = 2980.3, Z = -2453.4, F = 4.3, STONE = 0x54423e;
/** Foot of the tower: [x, z] pairs times ten, as surveyed (OpenStreetMap). */
const FOOT: P2[] = [[243, -222], [210, -201], [178, -223], [147, -204], [112, -224], [92, -204], [62, -223], [31, -202], [-3, -223], [-34, -203], [-69, -220], [-94, -203], [-126, -219], [-155, -203], [-187, -218], [-217, -202], [-250, -217], [-286, -197], [-311, -214], [-345, -191], [-368, -151], [-351, -124], [-375, -91], [-354, -65], [-375, -34], [-355, -3], [-375, 30], [-355, 68], [-374, 94], [-355, 132], [-368, 153], [-345, 190], [-311, 214], [-276, 194], [-243, 216], [-218, 200], [-193, 216], [-156, 201], [-126, 216], [-95, 200], [-60, 217], [-31, 201], [-1, 215], [30, 202], [63, 219], [93, 201], [121, 217], [151, 200], [187, 219], [211, 202], [243, 220], [276, 200], [306, 213], [342, 192], [366, 153], [347, 121], [368, 93], [351, 64], [370, 34], [351, 2], [371, -26], [349, -60], [369, -90], [350, -123], [367, -151], [344, -188], [307, -216], [278, -199]].map(p => [p[0] / 10, p[1] / 10]);
/** Teeth along a rectangle: n bays on the long sides, m on the short. */
function saw(w: number, d: number, n: number, m: number, t: number): P2[] {
  const r: P2[] = [], side = (ax: number, az: number, bx: number, bz: number, k: number, ox: number, oz: number) => { for (let i = 0; i < k * 2; i++) { const q = i / (k * 2), o = i % 2 ? t : 0; r.push([ax + (bx - ax) * q + ox * o, az + (bz - az) * q + oz * o]); } };
  side(-w, d, w, d, n, 0, 1); side(w, d, w, -d, m, 1, 0); side(w, -d, -w, -d, n, 0, -1); side(-w, -d, -w, d, m, -1, 0); return r;
}
export const cal555: Landmark = {
  name: '555 California Street', x: X, z: Z, yaw: 9.1, y: 10.2, r: 42, h: 238, near: 520, mid: 2600,
  build(s: Shape) {
    const lod = s.lod, wall: Paint = { c: STONE, rough: .34 }, glass = (h: number, w = .84): Paint => ({ c: STONE, s: GRID, rough: .34, glow: .34, win: [w, h, .22, .3] });
    /** One zone of a folded wall; belts of plant floors show almost no glass. */
    const zone = (ring: P2[], a: number, b: number, h = .62) => { const n = ring.length, f = Math.max(1, Math.round((b - a) / F)); let id = 0, area = 0; ring.forEach((p, k) => { const q = ring[(k + 1) % n]; area += p[0] * q[1] - p[1] * q[0]; }); for (let k = 0; k < n; k++) { const p = ring[k], q = ring[(k + 1) % n], l = Math.hypot(q[0] - p[0], q[1] - p[1]), c = Math.max(1, Math.round(l / 4)), flip = area > 0, [u, v] = flip ? [q, p] : [p, q], side = (v[0] - u[0]) / (l || 1); s.paint({ ...glass(h, lod > 1 ? .8 : .84), ao: .9 + side * .1, win: [.84, h, .4, (id = (id * 7 + 13) % 97) / 97] }); s.quad([u[0], a, u[1]], [v[0], a, v[1]], [v[0], b, v[1]], [u[0], b, u[1]], [0, Math.round(a / F), c, Math.round(a / F) + f]); } };
    const tower = (ring: P2[], a: number, b: number) => { let y = a; for (const [t, h] of [[87, .62], [95.5, .16], [171, .62], [179.5, .16], [400, .62]]) { if (y >= b) break; if (t <= y) continue; const e = Math.min(b, t); zone(ring, y, e, h); y = e; } };
    const lid = (ring: P2[], y: number) => { s.paint(wall); s.prism(ring, y, y + 1.3, { top: false }); if (lod < 2) { s.prism(offset(ring, -.45).reverse(), y + .1, y + 1.3, { top: false }); } s.paint({ c: 0x4f4a45, rough: .95 }); s.flat(ring, y + (lod < 2 ? .15 : 1.3)); };
    const foot = lod > 1 ? saw(35.4, 20.1, 5, 3, 2) : FOOT;
    // street hall: tall panes between granite piers, then the shaft
    if (lod === 0) { const n = foot.length; for (let k = 0; k < n; k++) { const q = foot[k], p = foot[(k + 1) % n]; s.paint(wall); s.facade([q[0], -2, q[1]], [p[0], -2, p[1]], [p[0], 0, p[1]], [q[0], 0, q[1]], 1, 1, { w: .01, h: .01, deep: 0, pane: wall }); s.facade([q[0], 0, q[1]], [p[0], 0, p[1]], [p[0], 9, p[1]], [q[0], 9, q[1]], 1, 1, { w: .74, h: .84, deep: .55, pane: { c: 0x30241f, s: GRID, rough: .2, glow: .9, win: [.93, .95, .1] }, cut: [1, 3], reveal: .7 }); s.facade([q[0], 9, q[1]], [p[0], 9, p[1]], [p[0], 9 + F * 4, p[1]], [q[0], 9 + F * 4, q[1]], 1, 4, { w: .84, h: .62, deep: .16, pane: { c: STONE, s: GRID, rough: .25, glow: .34, win: [.96, .97, .4] }, cut: [2, 1] }); } tower(foot, 9 + F * 4, 159.4); } else { zone(foot, -2, 9, .8); tower(foot, 9, 159.4); }
    // the ends stop at two thirds, the long sides climb in single bays
    const mid = lod > 1 ? saw(29, 15.2, 5, 3, 1.8) : saw(31.6, 15.4, 9, 4, 1.9); s.paint({ c: 0x4f4a45, rough: .95 }); s.flat(foot, 159.45); tower(mid, 159.4, 221.5); lid(mid, 221.5);
    const steps = [203, 211.5, 216, 220, 224.5, 220, 216, 211.5, 207], bays = lod > 1 ? 3 : 9, w = 61 / bays; for (const f of [1, -1]) for (let i = 0; i < bays; i++) { const h = steps[f > 0 ? i * (9 / bays) | 0 : 8 - (i * (9 / bays) | 0)], x = -30.5 + (i + .5) * w; const r: P2[] = [[x - w / 2, f * 14], [x + w / 2, f * 14], [x + w / 2, f * 20.1], [x, f * 21.9], [x - w / 2, f * 20.1]]; if (f < 0) r.reverse(); tower(r, 159.4, h); lid(r, h); }
    const core = saw(24, 9, lod > 1 ? 4 : 8, 3, 1.9); tower(core, 221.5, 235.5); lid(core, 235.5);
    if (lod < 2) { s.paint({ c: 0x4a4038, rough: .7 }); s.box(0, 235.6, 0, 26, 2.4, 10); s.box(-14, 238, 0, 5, 1.6, 5); s.paint({ c: 0x8a8a88, s: PLAIN, rough: .5, metal: .4 }); for (const [x, h] of [[8, 9], [10.5, 6], [-4, 4.5]]) s.rod([x, 238, 1], [x, 238 + h, 1], .09, 5, .04); }
  }
};
