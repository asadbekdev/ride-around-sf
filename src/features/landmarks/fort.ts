/** Fort Point: three storeys of gun rooms in red brick under the south end of the Golden Gate Bridge, a yard with arcades inside, an iron light tower on the roof. */
import { BRICK, GRID, LAMP, PANE, TAU, type Landmark, type P2, type Paint, type Shape } from './kit';
import { hole, pierced } from './parts';
const X = -3480, Z = -4500, at = (p: number[][]): P2[] => p.map(([x, z]) => [x - X, z - Z]);
const OUT = at([[-3523.2, -4508.7], [-3519.8, -4515.7], [-3515.4, -4517], [-3505.7, -4512], [-3471.6, -4534.9], [-3466.8, -4535.6], [-3455.2, -4529.8], [-3446.5, -4535.7], [-3442.4, -4534.7], [-3437.9, -4528.4], [-3438.6, -4524.2], [-3447.4, -4518.3], [-3445.9, -4496.9], [-3505.4, -4456.6], [-3509.2, -4458.6], [-3512, -4499.7], [-3521.7, -4504.6]]);
const YARD = at([[-3500.5, -4499.5], [-3499.6, -4478.2], [-3456.3, -4506.4], [-3463.8, -4517.6], [-3471.2, -4523.4]]);
const BR: Paint = { c: 0x74402e, s: BRICK, win: [.22, .08], rough: .92, glow: .12 }, STONE: Paint = { c: 0xaaa291, rough: .85, glow: .1 }, DARK: Paint = { c: 0x14110f, rough: 1 }, GLASS: Paint = { c: 0x3f3b36, s: PANE, win: [.84, .9, .06], glow: .15 }, IRON: Paint = { c: 0xd9d6cc, rough: .5, metal: .2 };
export const fort: Landmark = {
  name: 'Fort Point', x: X, z: Z, yaw: 0, y: 3, r: 58, h: 24, near: 260, mid: 1300,
  build(s: Shape) {
    const lod = s.lod, G = -1.6, TOP = 14.3, F = 4.1, LOW = 1.4;
    /** Walks round a ring and gives every wall its own axes: x along it, z out of it (turn = -1: into the yard). */
    const walls = (ring: P2[], turn: number, f: (l: number, k: number) => void) => { let a = 0; ring.forEach((p, k) => { const q = ring[(k + 1) % ring.length]; a += p[0] * q[1] - p[1] * q[0]; }); const R = a * turn < 0 ? ring : [...ring].reverse(); R.forEach((p, k) => { const q = R[(k + 1) % R.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]); if (l > .3) s.at((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2, () => f(l, k), Math.atan2(-(q[1] - p[1]), q[0] - p[0])); }); };
    walls(OUT, 1, l => {
      const land = l > 65, m = l < 6 ? 0 : Math.max(1, Math.round(l / (land ? 4.6 : 5.6))), w = l / Math.max(1, m), door = land ? Math.floor(m / 2) : -1; s.paint(BR);
      if (lod > 1) { s.paint({ ...BR, s: m ? GRID : BRICK, win: m ? [.2, .3, 0, .4] : BR.win, glow: 0 }); s.quad([-l / 2, G, 0], [l / 2, G, 0], [l / 2, TOP, 0], [-l / 2, TOP, 0], [0, 0, m || 1, 3]); return; }
      const H: P2[][] = []; for (let i = 0; i < m; i++) for (let j = 0; j < 3; j++) { const x = (i + .5) * w - l / 2, y = LOW + j * F; if (i === door && j === 0) continue; H.push(land ? hole(x, .55, y + 1.3, y + 2.6, 0, 3) : hole(x, .62, y + 1.25, y + 2.0, 0, 3)); }
      pierced(s, [[-l / 2, G], [l / 2, G], [l / 2, TOP], [-l / 2, TOP]], H, .7, land ? GLASS : DARK);
      if (land) { const x = (door + .5) * w - l / 2; s.paint(STONE); s.box(x, G, .12, 4.6, 5.6, .5, 'b'); s.paint(DARK); s.at(x, 0, .4, () => pierced(s, hole(0, 1.35, G, 2, 0, 5), [], 0)); }
      s.paint(STONE); s.box(0, G, .1, l + .2, 1.5, .4, 'b'); s.box(0, TOP - 1.5, .08, l + .16, .42, .34, 'b'); s.box(0, TOP - .1, -.4, l + .3, .35, 1.3, '');
      if (!lod) for (const h of H) { const x = (h[0][0] + h[h.length - 1][0]) / 2, y0 = h[0][1], y1 = Math.max(...h.map(p => p[1])); s.paint(STONE); s.box(x, y0 - .3, .04, 1.9, .3, .2, 'b'); if (!land) { s.box(x - .85, y0, .03, .38, y1 - y0, .16, 'b'); s.box(x + .85, y0, .03, .38, y1 - y0, .16, 'b'); s.box(x, y1, .03, 2.08, .34, .16, 'b'); } }
      if (!lod && l > 12) { s.paint({ c: 0x3a3532, rough: .7 }); for (let q = -l / 2 + w; q < l / 2 - 1; q += w * 3) s.box(q, 0, .1, .14, TOP - 1.6, .14, 'b'); }
      s.fence([-l / 2, -1], [l / 2, -1], 1.4, undefined, 1.5);      // only for those down here: the bridge's road runs above
    });
    // roof: earth and grass over the vaults, the traverse stones of the guns
    s.paint({ c: 0x8f8162, rough: .97 }); s.flat(OUT, TOP - .3, true, lod > 1 ? [] : [YARD]);
    if (lod > 1) return;
    s.paint({ c: 0x8c877c, rough: .95 }); s.flat(YARD, 1.5);
    walls(YARD, -1, l => {
      const m = Math.max(1, Math.round(l / 4.9)), w = l / m; s.paint(BR); if (lod) { s.paint({ ...BR, s: GRID, win: [.66, .72, 0, .2], glow: .1 }); s.quad([-l / 2, -1, 0], [l / 2, -1, 0], [l / 2, TOP, 0], [-l / 2, TOP, 0], [0, 0, m, 3]); return; }
      const H: P2[][] = []; for (let i = 0; i < m; i++) for (let j = 0; j < 3; j++) H.push(hole((i + .5) * w - l / 2, Math.min(1.75, w * .36), LOW + j * F + .15, LOW + j * F + 1.55, 0, 6)); pierced(s, [[-l / 2, -1], [l / 2, -1], [l / 2, TOP], [-l / 2, TOP]], H, 1.6, DARK);
      for (let j = 1; j < 4; j++) { s.paint(STONE); s.box(0, LOW + j * F - .35, .5, l - 1.2, .22, 1.2); if (j < 3) { s.paint({ c: 0x4b4a48, rough: .6, metal: .4 }); s.bar([-l / 2 + .8, LOW + j * F + .95, 1], [l / 2 - .8, LOW + j * F + .95, 1], .06); for (let x = -l / 2 + .8; x < l / 2 - .7; x += 1.4) s.bar([x, LOW + j * F - .2, 1], [x, LOW + j * F + .95, 1], .05); } }
    });
    // heads of the three stairs, and the light of 1864 on one of them
    s.paint({ ...BR }); for (const [x, z] of [[-26, -3], [22, -19], [-23, 33]]) s.box(x, TOP - .4, z, 4.4, 2.6, 4.4); s.paint(STONE); for (const [x, z] of [[-26, -3], [22, -19], [-23, 33]]) s.box(x, TOP + 2.2, z, 4.8, .25, 4.8, '');
    s.at(-26, TOP + 2.4, -3, () => { const leg = (y: number, k: number): [number, number, number] => { const a = k / 6 * TAU, r = 1.7 - y * .15; return [Math.sin(a) * r, y, Math.cos(a) * r]; }; s.paint(IRON); for (let k = 0; k < 6; k++) { s.rod(leg(0, k), leg(5, k), .09, 6); for (const y of [0, 2.5]) { s.rod(leg(y, k), leg(y + 2.5, k + 1), .045, 4); s.rod(leg(y + 2.5, k), leg(y + 2.5, k + 1), .06, 4); } } s.lathe([[.42, 0], [.42, 5]], 8); s.lathe([[1.5, 5], [1.5, 5.15], [0, 5.15]], 12); s.lathe([[1.5, 6.1], [1.55, 6.15], [1.5, 6.2]], 12); s.lathe([[.85, 5.15], [.85, 5.7]], 8); s.paint({ c: 0xcfe0dc, s: LAMP, glow: .25, rough: .15 }); s.lathe([[.8, 5.7], [.8, 6.9]], 8, { flat: true }); s.paint({ c: 0x2f3330, rough: .5, metal: .4 }); s.lathe([[1, 6.9], [.5, 7.5], [.12, 7.8], [.12, 8.3], [0, 8.3]], 8); });
  }
};
