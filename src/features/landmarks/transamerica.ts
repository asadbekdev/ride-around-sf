/** Transamerica Pyramid, 600 Montgomery St: 260 m, 48 floors of white quartz panels, two wings from the 29th floor, a hollow spire. */
import { ASHLAR, GRID, LAMP, type Landmark, type Paint, type V } from './kit';
const H = 262, W = 52.6, half = (y: number) => W * (1 - y / H) / 2, WALL: Paint = { c: 0xd9d4ca, rough: .8 }, PANEL: Paint = { ...WALL, s: ASHLAR, win: [3, 3.7] }, GLASS: Paint = { c: 0x4a4642, s: GRID, win: [.94, .95, .12], glow: .34, rough: .5 };
const B0 = 13.4, F0 = 17, FN = 48, FH = (195 - F0) / FN, WING = 13.6, WT = 211;
export const transamerica: Landmark = {
  name: 'Transamerica Pyramid', x: 3067.35, z: -2793.2, yaw: 9.1, y: 5.45, r: 28, h: 260,
  build(s) {
    const lod = s.lod, side = (k: number, f: () => void) => s.at(0, 0, 0, f, k * Math.PI / 2);
    for (let k = 0; k < 4; k++) side(k, () => {
      // the floors
      for (let j = 0; j < FN; j++) {
        const y = F0 + j * FH, a = half(y), b = half(y + FH), post = Math.max(.9, 1.9 - j * .02), nx = Math.max(3, Math.round((a - post) * 2 / 1.48)), l: V = [-a + post, y, a], r: V = [a - post, y, a], R: V = [b - post, y + FH, b], L: V = [-b + post, y + FH, b];
        s.paint(PANEL); s.quad([-a, y, a], l, L, [-b, y + FH, b]); s.quad(r, [a, y, a], [b, y + FH, b], R); s.paint(WALL); s.facade(l, r, R, L, nx, 1, { w: .86, h: .66, w2: .68, h2: .54, deep: .55, y: .06, pane: GLASS, reveal: .72 });
      }
      // beam with its long slits, then the legs: six four-legged trestles along each side, the corner ones shared
      const y0 = B0, a = half(y0), b = half(F0); s.paint(WALL); s.facade([-a, y0, a], [a, y0, a], [b, F0, b], [-b, F0, b], 5, 1, { w: .82, h: .34, deep: .8, y: .12, pane: { ...GLASS, glow: 0 } });
      const g = half(0), n = 5; for (let i = 0; i < n + (lod < 2 ? 1 : 0); i++) { const u = -1 + 2 * i / n, p: V = [u * (a - .8), y0 + .5, a - .8], o = g / n * .88; for (const q of [-1, 1]) { const x = u * (g - .8) + q * o; if (Math.abs(x) > g) continue; s.bar(p, [x, -.3, g - .8], 1.5, 1.5, [0, 0, 1]); } if (i === 0) s.bar([-a + .8, y0 + .5, a - .8], [-g + .8, -.3, g - .8], 1.7, 1.7, [1, 0, 1]); if (lod < 2 && i > 0 && i < n) for (const q of [-1, 1]) s.bar([p[0], y0 + .5, a - 1], [u * (g - 9) + q * o * .5, -.3, g - 9.5], 1, 1); }
      // glass lobby, set back
      s.paint({ c: 0x6b665f, s: GRID, win: [.94, .9, .25], glow: .8, rough: .4 }); s.quad([-15, 0, 15], [15, 0, 15], [15, y0, 15], [-15, y0, 15], [0, 0, 10, 3]);
      // spire: smooth panels
      const c = half(195), t = 1.05; s.paint({ c: 0xcfcdc8, rough: .5, metal: .25, s: ASHLAR, win: [2.1, 1.9] }); s.quad([-c, 195, c], [c, 195, c], [t, 256.6, t], [-t, 256.6, t]); s.paint({ c: 0xe8e2d2, s: LAMP, glow: .7 }); s.quad([-t, 256.6, t], [t, 256.6, t], [.8, 259, .8], [-.8, 259, .8]); s.paint(WALL); s.tri([-.8, 259, .8], [.8, 259, .8], [0, 260, 0]);
    });
    s.paint({ ...WALL, ao: .55 }); const a = half(B0); s.flat([[-a, a], [a, a], [a, -a], [-a, -a]], B0, false);
    // the wings, lifts in the east one and stairs in the west one: outer faces upright, roofs falling outwards
    for (const q of [-1, 1]) s.at(0, 0, 0, () => {
      const h = 3.3, y0 = H * (1 - WING * 2 / W) - 3, y1 = WT - 4.5, iy = half(WT) - .5; s.paint({ ...PANEL, win: [3.3, 3.7] });
      s.quad([-h, y0, WING], [h, y0, WING], [h, y1, WING], [-h, y1, WING]); const zi = half(y0) - 1;
      s.quad([h, y0, WING], [h, y0, zi], [h, WT, iy], [h, y1, WING]); s.quad([-h, y0, zi], [-h, y0, WING], [-h, y1, WING], [-h, WT, iy]); s.quad([-h, y1, WING], [h, y1, WING], [h, WT, iy], [-h, WT, iy]);
      if (lod < 1) { s.paint({ ...WALL, ao: .5 }); for (const x of [-1.1, 1.1]) s.box(x, y0 + 4, WING + .01, .12, y1 - y0 - 6, .06, 'b'); }
    }, q * Math.PI / 2);
  }
};
