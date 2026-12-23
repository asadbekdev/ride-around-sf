/** Coit Tower on Telegraph Hill: 64 m of fluted concrete, a crown of eight deep niches, small windows by threes, and eight arches open to the sky. */
import { ASHLAR, GRID, rad, TAU, type Landmark, type P2, type Paint, type V } from './kit'; import { flag, pole, rail } from './parts';
const C: Paint = { c: 0xc2b6a1, rough: .9, glow: .4 }, DARK: Paint = { c: 0x4d463c, s: GRID, win: [.9, .92, 0, .2], glow: .5 };
export const coit: Landmark = {
  name: 'Coit Tower', x: 2798.7, z: -3593.2, yaw: -165.5, y: 91.1, r: 14, h: 64,
  build(s) {
    const lod = s.lod, R = (y: number) => 5.75 - .55 * (y / 47) ** 1.15, FL = 24, ys = lod > 1 ? [4, 47] : [4, 14, 25, 36, 47];
    // shaft: every flute hollow, a sharp edge between two; lines of the pours
    s.paint({ ...C, s: ASHLAR, win: [12.7, 1.95] }); if (lod > 1) s.lathe(ys.map(y => [R(y) * .985, y] as P2), 16); else for (let f = 0; f < FL; f++) { const m = lod ? 2 : 5; s.loft(ys.map(y => Array.from({ length: m + 1 }, (_, i) => { const t = i / m, a = (f + t) / FL * TAU, r = R(y) * (1 - .034 * Math.sin(t * Math.PI)); return [Math.sin(a) * r, y, Math.cos(a) * r] as V; })), { closed: false, smooth: true, uv: (i, k) => [f * 1.4 + i / m * 1.4, ys[k]] }); }
    // crown
    const r1 = 4.95, y1 = 47, y2 = 59.6, r2 = 4.2, y3 = 64; s.paint(C); s.lathe([[R(47), 47], [5.3, 47.5], [r1, 47.55]], 48, { soft: 5 });
    if (lod > 1) { s.lathe([[r1, y1], [r1, y2], [r2, y2], [r2, y3], [r2 - .5, y3]], 16, { soft: 5 }); s.paint({ c: 0x6f675a, rough: 1 }); for (let k = 0; k < 8; k++) s.at(0, 0, 0, () => { s.quad([-1.1, 48.5, r1 + .03], [1.1, 48.5, r1 + .03], [1.1, 54, r1 + .03], [-1.1, 54, r1 + .03]); }, k * TAU / 8); }
    else for (let k = 0; k < 8; k++) s.at(0, 0, 0, () => {
      const w = r1 * Math.tan(TAU / 16) * .78, z = r1 * .985, n = lod ? 6 : 12; // the wide face with its niche, then the pier beside it
      s.at(0, 0, z, () => { s.paint(C); s.arch(-w, w, 47.5, 55.6, 0, 1.16, 53.2, 1.5, n); s.paint({ ...C, ao: .72, c: 0xb5a78f }); s.pane(0, 1.16, 47.5, 53.2, -1.5, [2.3, 6.8], n); s.paint({ ...C, ao: .6 }); s.quad([-1.16, 48.3, 0], [1.16, 48.3, 0], [1.16, 48.3, -1.5], [-1.16, 48.3, -1.5]); s.quad([-1.16, 47.5, -.02], [1.16, 47.5, -.02], [1.16, 48.3, -.02], [-1.16, 48.3, -.02]); s.paint(DARK); s.at(0, 52.2, -1.47, () => { s.pane(0, .55, 0, 0, 0, [3, 3], 14); s.at(0, 0, 0, () => s.pane(0, .55, 0, 0, 0, [3, 3], 14), 0, 1, 0, Math.PI); }); s.pane(.72, .3, 48.3, 49.6, -1.46, [1, 2], 6);
        s.paint(C); rail(s, [-1.16, -.12], [1.16, -.12], 48.3, .95, .16);
        // three little windows
        const q = .42; for (let i = -1; i <= 1; i++) { s.paint(C); s.arch(i * .82 - .41, i * .82 + .41, 55.6, y2, i * .82, q * .62, 57, .35, 5); s.paint(DARK); s.pane(i * .82, q * .62, 55.6, 57, -.35, [1, 1], 5); } s.paint(C); s.quad([-w, 55.6, 0], [-1.23, 55.6, 0], [-1.23, y2, 0], [-w, y2, 0]); s.quad([1.23, 55.6, 0], [w, 55.6, 0], [w, y2, 0], [1.23, y2, 0]); if (!lod) s.box(0, 55.42, .05, 2.6, .18, .16); });
      const a = Math.atan2(w, z), b = TAU / 8 - a, p = (t: number, y: number, r: number): V => [Math.sin(t) * r, y, Math.cos(t) * r], rr = Math.hypot(w, z), top = y2 + .35, o = rr + .16; s.paint(C); s.quad(p(a, 47.5, o), p(b, 47.5, o), p(b, top, o), p(a, top, o)); s.quad(p(a, 47.5, rr - .1), p(a, 47.5, o), p(a, top, o), p(a, top, rr - .1)); s.quad(p(b, 47.5, o), p(b, 47.5, rr - .1), p(b, top, rr - .1), p(b, top, o)); s.quad(p(a, top, o), p(b, top, o), p(b, top, rr - .8), p(a, top, rr - .8));
      // upper ring: arches with the sky behind
      const W = r2 * Math.tan(TAU / 16), h = .78, v = 61.9; s.at(0, 0, r2, () => { s.arch(-W, W, y2, y3, 0, h, v, .55, n); s.at(0, 0, -.55, () => s.arch(-W * .87, W * .87, y2, y3, 0, h, v, 0, n), Math.PI); s.quad([-W, y3, 0], [W, y3, 0], [W * .87, y3, -.55], [-W * .87, y3, -.55]); }); s.quad(p(a, y2, rr), p(b, y2, rr), p(b, y2, 3), p(a, y2, 3)); s.box(W, y2, r2 - .02, .5, 3.9, .3);
    }, k * TAU / 8);
    s.paint(C); s.lathe([[5.2, y2], [0, y2]], 24, { soft: 1 }); s.lathe([[r1 * 1.02, 47.5], [0, 47.5]], 16, { soft: 1 });
    // foot: stepped blocks and the door
    s.box(0, -1.6, 0, 21.6, 6.2, 15); s.box(0, -1.6, 0, 15, 6.2, 21.6); s.box(0, 4.6, 0, 12.4, 5.4, 12.4); if (lod < 2) { s.box(0, 10, 0, 11.2, .6, 11.2); for (const q of [-1, 1]) { s.box(q * 9.4, 4.6, 0, 2.4, 1.1, 11.5); s.box(0, 4.6, q * 9.4, 11.5, 1.1, 2.4); } }
    s.at(0, 0, 8.6, () => { s.box(-2.75, 0, 1.4, 1.5, 9.4, 3); s.box(2.75, 0, 1.4, 1.5, 9.4, 3); s.box(0, 4.6, 1.4, 4, 4.8, 3, ''); s.box(0, 9.4, 1, 5.2, .6, 2.6); s.paint({ c: 0x2f2a25, s: GRID, win: [.86, .94, .1, .4], glow: .9 }); s.quad([-2, 0, .4], [2, 0, .4], [2, 4.6, .4], [-2, 4.6, .4], [0, 0, 3, 2]); s.paint(C); if (lod < 2) { for (const x of [-1.35, 1.35]) s.rod([x, 0, 2.3], [x, 4.6, 2.3], .38, 12); s.at(0, 7.3, 2.92, () => s.lathe([[.95, 0], [.95, .12], [.72, .16], [.6, .1], [0, .2]], 20, { soft: 30 }), 0, 1, Math.PI / 2); for (const x of [-1.9, 1.9]) s.box(x, 6.2, 2.95, .34, 2.2, .16);
      for (let k = 0; k < 8; k++) s.box(0, -1.2 + k * .15, 5.4 - k * .33, 7 - k * .1, .16, 4.6 - k * .5); for (const x of [-1, 1]) { s.box(x * 4.8, -1.4, 4.2, 2.2, 2.5, 6); s.box(x * 7.4, -1.4, 2.8, 3.2, 3.4, 3.2); } } });
    if (!lod) { pole(s, 0, 10, 10.9, 9, .07); flag(s, .05, 18.7, 10.9, 2.4, 1.5, [0xb03a3a, 0xe6e2d8, 0xb03a3a, 0xe6e2d8, 0xb03a3a], 8); } void rad;
  }
};
