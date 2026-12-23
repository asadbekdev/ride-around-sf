/** The big wheel at Fisherman's Wharf: 45 m of white steel, 36 closed cabins that stay upright, lamps in running colours at night. It turns. */
import { GRID, PLAIN, TAU, type Landmark, type P2, type Paint, type Shape, type V } from './kit';
import { rail } from './parts';
const STEEL: Paint = { c: 0xe4e6e6, rough: .5, glow: .12 }, LAMPS: Paint = { c: 0xdfe3ea, rough: .4, glow: 1, win: [0, 0, 1] }, GREY: Paint = { c: 0x8f9498, rough: .6, metal: .2 };
export const wheel: Landmark = {
  name: 'Fisherman’s Wharf Ferris wheel', x: 2131, z: -4296.5, yaw: 0, y: 3.5, r: 24, h: 46, near: 320, mid: 1700,
  build(s: Shape) {
    const lod = s.lod, H = 24.6, R = 20.2, W = 1.25, N = 36, SPEED = .084, on = (a: number, r: number, z: number): V => [Math.sin(a) * r, H + Math.cos(a) * r, z], M = lod > 1 ? 18 : N, t = lod > 1 ? 2 : lod ? 1.4 : 1;
    s.turn(0, H, SPEED, () => {
      for (const q of lod > 1 ? [0] : [-1, 1]) for (let k = 0; k < M; k++) {
        const a = k / M * TAU, b = (k + 1) / M * TAU, z = q * W; s.paint(STEEL); s.bar(on(a, R, z), on(b, R, z), .24 * t, .24 * t, [0, 0, 1]); if (lod < 2) { s.bar(on(a, R - 1.7, z), on(b, R - 1.7, z), .16 * t, .16 * t, [0, 0, 1]); s.bar(on(k % 2 ? a : b, R, z), on(k % 2 ? b : a, R - 1.7, z), .09 * t, .09 * t, [0, 0, 1]); }
        if (k % 2 && lod < 2) continue; s.paint(STEEL); s.bar(on(a, .9, z * 1.5), on(a, R, z), .15 * t, .2 * t, [0, 0, 1]); if (!lod) { s.bar(on(a, 1, z * 1.5), on(b, R - 1.7, z), .035, .035, [0, 0, 1]); s.bar(on(a, 1, z * 1.5), on(a - TAU / M, R - 1.7, z), .035, .035, [0, 0, 1]); }
        s.paint(LAMPS); s.bar(on(a, 1.6, z * 1.5 + (q || 1) * .14 * t), on(a, R - .2, z + (q || 1) * .14 * t), .13 * t, .06, [0, 0, 1]); if (!q) s.bar(on(a, 1.6, -.28), on(a, R - .2, -.28), .26, .06, [0, 0, 1]);
      }
      if (lod < 2) for (let k = 0; k < N; k++) { const a = k / N * TAU, b = (k + 1) / N * TAU; s.paint(STEEL); if (!lod) s.bar(on(a, R - 1.7, -W), on(a, R - 1.7, W), .12, .12); s.bar(on(a, R, -W), on(a, R, W), .14, .14); s.paint(LAMPS); for (const q of [-1, 1]) s.bar(on(a, R, q * (W + .16)), on(b, R, q * (W + .16)), .12 * t, .05, [0, 0, 1]); }
      s.paint(STEEL); s.at(0, H, 0, () => { s.at(0, 0, 0, () => s.lathe([[0, -2.35], [.75, -2.35], [.95, -2.1], [.95, 2.1], [.75, 2.35], [0, 2.35]], lod > 1 ? 6 : 16, { soft: 20 }), 0, 1, Math.PI / 2); s.paint(LAMPS); if (lod < 2) for (const q of [-1, 1]) for (let k = 0; k < 9; k++) { const a = k / 9 * TAU; s.box(Math.sin(a) * .55 - .08, Math.cos(a) * .55 - .08, q * 2.37 - .03, .16, .16, .06, ''); } });
    });
    // cabins
    const eight = (w: number, d: number, c: number): P2[] => [[-w + c, d], [w - c, d], [w, d - c], [w, -d + c], [w - c, -d], [-w + c, -d], [-w, -d + c], [-w, d - c]], at = (r: P2[], x: number, y: number) => r.map(p => [x + p[0], y, p[1]] as V);
    for (let k = 0; k < N; k++) { if (lod > 1 && k % 2) continue; const a = k / N * TAU, x = Math.sin(a) * R, y = H + Math.cos(a) * R; s.turn(0, H, SPEED, () => {
      if (lod) { s.paint({ ...STEEL, c: 0xdadddd }); const f = lod > 1 ? 1.25 : 1; s.box(x, y - 2.05, 0, 1.5 * f, 1.95, 1.5 * f, ''); if (lod < 2) { s.paint({ c: 0x2a3338, rough: .15 }); s.box(x, y - 1.35, 0, 1.54, .7, 1.54, 'tu'); } return; }
      const e = eight(.78, .82, .22), i = eight(.7, .74, .2); s.paint({ c: 0xe9ebea, rough: .35, glow: .12 }); s.loft([at(i, x, y - 2.3), at(e, x, y - 2.12), at(e, x, y - 1.42)], {}); s.at(x, 0, 0, () => s.flat(i, y - 2.3, false)); s.paint({ c: 0x26343b, rough: .1, metal: .2, glow: .28 }); s.loft([at(eight(.76, .8, .22), x, y - 1.42), at(eight(.72, .76, .2), x, y - .52)]);
      s.paint({ c: 0xe9ebea, rough: .35, glow: .12 }); for (const [ex, ez] of e) s.bar([x + ex, y - 1.44, ez], [x + ex * .95, y - .5, ez * .95], .07, .07); s.loft([at(eight(.8, .84, .22), x, y - .54), at(eight(.78, .82, .22), x, y - .4), at(eight(.4, .5, .12), x, y - .2)]); s.at(x, 0, 0, () => s.flat(eight(.4, .5, .12), y - .2)); s.bar([x, y - .25, 0], [x, y + .06, 0], .2, .3); s.paint(GREY); s.bar([x, y, -W], [x, y, W], .1, .1);
    }, [x, y]); }
    // four legs, stays between them, the deck
    s.paint(STEEL); for (const q of [-1, 1]) { for (const e of [-1, 1]) s.bar([e * .5, H + .2, q * 2.75], [e * 9.8, 1, q * 5.2], .62, .5); if (lod < 2) { s.bar([-6.6, 7.9, q * 4.43], [6.6, 7.9, q * 4.43], .34, .34); s.bar([-3.5, 16, q * 3.62], [3.5, 16, q * 3.62], .26, .26); s.bar([-9.8, 1.4, q * 5.2], [9.8, 1.4, q * 5.2], .3, .3); s.bar([-6.6, 7.9, q * 4.43], [9.2, 2.2, q * 5.1], .09, .09); s.bar([6.6, 7.9, q * 4.43], [-9.2, 2.2, q * 5.1], .09, .09); s.paint({ ...LAMPS, s: PLAIN, win: [0, 0, 0] }); s.paint(STEEL); } s.at(0, H, q * 2.75, () => s.box(-.9, -.8, -.35, 1.8, 1.6, .7, '')); s.box(0, H - .8, q * 2.75, 1.7, 1.7, .7, ''); }
    s.paint(GREY); s.box(0, -1, 0, 23, 2, 12.6); if (lod > 1) return;
    s.paint({ c: 0x6b6f72, rough: .85 }); s.box(0, 1, 0, 22.6, .04, 12.2); s.paint({ c: 0x4a5a66, rough: .7 }); s.box(0, -.6, 0, 23.1, 1.35, 12.7, 'tu'); s.box(0, 1.04, 0, 9, .35, 3.4); s.paint(STEEL);
    const E: [P2, P2][] = [[[-11.4, 6.2], [-3.4, 6.2]], [[3.4, 6.2], [11.4, 6.2]], [[11.4, 6.2], [11.4, -6.2]], [[11.4, -6.2], [-11.4, -6.2]], [[-11.4, -6.2], [-11.4, 6.2]]]; for (const [a, b] of E) { const l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(l / 1.6); for (let k = 0; k <= n; k++) { const x = a[0] + (b[0] - a[0]) * k / n, z = a[1] + (b[1] - a[1]) * k / n; s.box(x, 1, z, .07, 1.1, .07, 'u'); } for (const y of [1.35, 1.7, 2.06]) s.bar([a[0], y, a[1]], [b[0], y, b[1]], .05, .05); }
    for (let k = 0; k < 6; k++) { s.paint({ c: 0x7c8286, rough: .7, metal: .2 }); s.box(0, -.4, 6.4 + (5 - k) * .34, 6.2, .57 + k * .165, .36); } for (const q of [-3.15, 3.15]) { s.paint(STEEL); s.bar([q, 2, 6.2], [q, 1, 8.4], .06, .06); s.bar([q, 0, 8.4], [q, 1.02, 8.4], .07, .07); }
    // ticket hut under a striped awning, chains for the queue
    s.at(-14.6, 0, 7.6, () => { s.paint({ c: 0xdfe3e2, rough: .6 }); s.box(0, 0, 0, 3.2, 2.6, 2.4); s.paint({ c: 0x39454b, s: GRID, win: [.86, .8, .2, .4], glow: .95 }); s.quad([-1.3, 1.05, 1.22], [1.3, 1.05, 1.22], [1.3, 2.2, 1.22], [-1.3, 2.2, 1.22], [0, 0, 2, 1]); s.paint({ c: 0x8a8f92, rough: .5 }); s.box(0, .95, 1.35, 2.9, .07, .4, ''); for (let k = 0; k < 10; k++) { s.paint({ c: k % 2 ? 0x2d6f9a : 0xe8e8e2, rough: .85, glow: .2 }); const a = -1.9 + k * .38, b = a + .38; s.quad([a, 2.35, 2.2], [b, 2.35, 2.2], [b, 3, .9], [a, 3, .9]); s.quad([a, 2.1, 2.2], [b, 2.1, 2.2], [b, 2.35, 2.2], [a, 2.35, 2.2]); s.quad([a, 3, .9], [b, 3, .9], [b, 2.75, -1.35], [a, 2.75, -1.35]); } s.solid(0, 0, 2); });
    if (!lod) { rail(s, [-3.2, 9], [-3.2, 9.05], 0, .01); s.paint({ c: 0x3b3f42, rough: .5, metal: .4 }); for (let r = 0; r < 3; r++) for (let k = 0; k < 6; k++) { const x = -11 + k * 1.5, z = 7.6 + r * 1.2; s.rod([x, -.05, z], [x, .98, z], .035, 6); if (k < 5) for (let q = 0; q < 4; q++) { const f = (t: number): V => [x + 1.5 * t, .9 - Math.sin(t * Math.PI) * .16, z]; s.bar(f(q / 4), f((q + 1) / 4), .03, .03); } } }
    s.fence([-11.2, 6.2], [11.2, 6.2], .7); s.fence([-11.2, -6.2], [11.2, -6.2], .7); s.fence([-11.4, -5], [-11.4, 5], .7); s.fence([11.4, -5], [11.4, 5], .7);
  }
};
