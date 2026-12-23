/** The Dutch (north) Windmill at the ocean end of Golden Gate Park: shingled tower on a concrete foot, gallery on struts, copper cap, slowly turning sails and a fan at the back; tulip beds round it. */
import { BLOOM, PLAIN, TAU, TILE, rad, type Landmark, type P2, type Paint, type Shape, type V } from './kit';
import { disc, pierced } from './parts';
const WOOD: Paint = { c: 0x7a6b57, rough: .9 }, PALE: Paint = { c: 0xa89a80, rough: .85, glow: .1 }, FOOT: Paint = { c: 0x6f6557, rough: .95, glow: .12 }, SHINGLE: Paint = { c: 0x7a6e61, s: TILE, win: [.26, .19], rough: .92, glow: .1 }, CAP: Paint = { c: 0x84917f, s: TILE, win: [.8, .62], rough: .6, metal: .3, glow: .08 }, DARK: Paint = { c: 0x26221e, rough: .9 };
export const windmill: Landmark = {
  name: 'Dutch Windmill', x: -6326.5, z: -48.9, yaw: -85, y: 8.8, r: 13, h: 34, near: 300, mid: 1600, land: 26,
  build(s: Shape) {
    const lod = s.lod, n = lod > 1 ? 10 : lod ? 18 : 40, D = 8.3, R = 8.55, HY = 21.5, HZ = 4.7;
    s.paint(FOOT); s.lathe([[5.05, -1.6], [4.85, 0], [4.45, 4.2], [4.15, D]], n, { soft: 60 }); s.paint(SHINGLE); s.lathe([[4.12, D], [3.72, 12.4], [3.32, 16.4], [2.92, 20.4]], n, { soft: 60 });
    s.paint({ ...CAP, c: 0x5f7a69 }); s.lathe([[2.95, 20.2], [3.15, 20.28], [3.15, 20.55], [2.9, 20.6]], n, { soft: 10 }); s.paint(CAP); s.lathe([[2.6, 20.62], [3.42, 20.7], [3.45, 21.2], [3.22, 22.1], [2.7, 22.95], [1.8, 23.65], [.8, 23.98], [0, 24.05]], n, { soft: 50 });
    if (lod < 2) { s.solid(0, 0, 5.1); s.paint(WOOD); s.lathe([[3.9, D - .28], [R, D - .28], [R, D], [3.9, D]], n, { soft: 5 }); }
    else { s.paint(WOOD); s.lathe([[4, D - .3], [R, D - .3], [R, D], [4, D]], n, { soft: 5 }); }
    if (lod < 2) {
      // struts, planks and the rail
      for (let k = 0; k < 14; k++) s.at(0, 0, 0, () => { s.paint(WOOD); s.bar([0, 4.1, 4.4], [k % 2 ? .75 : -.75, D - .3, 7.7], .24, .3); if (!lod) { s.bar([0, D - .42, 4], [0, D - .42, R - .1], .2, .3); s.box(0, 3.9, 4.45, .5, .35, .3); } }, k / 14 * TAU);
      const P = lod ? 14 : 28; for (let k = 0; k < P; k++) { const f = (a: number, y: number): V => [Math.sin(a / P * TAU) * (R - .12), y, Math.cos(a / P * TAU) * (R - .12)]; s.paint(PALE); s.bar(f(k, D), f(k, D + 1.08), .1, .1); for (const y of lod ? [1.05] : [.55, 1.05]) s.bar(f(k, D + y), f(k + 1, D + y), .08, .12); }
      // louvres, portholes, the door
      for (const a of [-1.1, 1.75, 3.6]) for (let k = 0; k < 3; k++) s.at(0, 0, 0, () => { const y = 10.3 + k * 3.7, r = 4.12 - (y - D) * .098; s.paint(PALE); s.box(0, y, r - .02, .62, 1.25, .2); s.paint(DARK); s.box(0, y + .1, r + .02, .42, 1.05, .2); if (!lod) { s.paint(WOOD); for (let q = 0; q < 6; q++) s.box(0, y + .16 + q * .17, r + .08, .42, .05, .12); } }, a + k * .04);
      for (const a of [.35, 2.35, 3.5, 4.6]) s.at(0, 1.9, 0, () => { s.paint(DARK); s.at(0, 0, 4.66, () => s.flat(disc(0, 0, .44, 16).map(p => [p[0], -p[1]] as P2), 0), 0, 1, Math.PI / 2 - .09); s.paint(FOOT); s.at(0, 0, 4.6, () => s.lathe([[.44, 0], [.44, .12], [.58, .1], [.58, -.05]], 16, { soft: 5 }), 0, 1, Math.PI / 2 - .09); }, a);
      s.at(0, 0, 0, () => { s.at(0, 0, 4.86, () => { s.paint(FOOT); pierced(s, [[-1.1, -.6], [1.1, -.6], [1.1, 2.7], [-1.1, 2.7]], [[[-.7, .05], [.7, .05], [.7, 2.3], [-.7, 2.3]]], .3, { c: 0x3f5a45, rough: .7 }); for (const q of [-1, 1]) s.box(q * 1.05, -.6, -.4, .12, 3.3, .84); s.box(0, 2.65, -.4, 2.2, .12, .9); }); }, Math.PI / 2);
    }
    // fan on its platform at the back
    s.paint(WOOD); s.box(0, 20.35, -5.2, 2.2, .3, 4.2, ''); if (lod < 2) {
      s.paint(PALE); for (const q of [-1, 1]) { s.bar([q * 1.05, 21.5, -3.1], [q * 1.05, 21.5, -7.2], .1, .1); s.bar([q * 1.05, 20.6, -7.2], [q * 1.05, 21.55, -7.2], .1, .1); s.bar([q * .5, 20.6, -6.6], [q * .3, 23.7, -6.6], .18, .18); s.bar([q * .5, 20.9, -3.6], [q * .3, 23.4, -6.5], .14, .14); }
      s.at(0, 23.7, -6.6, () => { s.rod([-.45, 0, 0], [.45, 0, 0], .16, 8); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU, b = (k + 1) / 8 * TAU, f = (t: number, r: number): V => [0, Math.cos(t) * r, Math.sin(t) * r]; s.paint(PALE); s.bar(f(a, .1), f(a, 1.62), .1, .1); s.bar(f(a, 1.42), f(b, 1.42), .08, .08); s.bar(f(a, .62), f(b, .62), .06, .06); s.paint({ ...WOOD, c: 0x978a70 }); const m = lod ? 1 : 6; for (let q = 0; q < m; q++) { const t = a + (b - a) * (q + .5) / m, w = (b - a) / m * .36; s.sheet([.1, Math.cos(t - w) * .55, Math.sin(t - w) * .55], [-.1, Math.cos(t + w) * .55, Math.sin(t + w) * .55], [-.1, Math.cos(t + w) * 1.66, Math.sin(t + w) * 1.66], [.1, Math.cos(t - w) * 1.66, Math.sin(t - w) * 1.66]); } } });
    }
    // sails: a spar, a board along the front edge and a lattice behind it
    s.paint({ c: 0x8a7a63, rough: .8 }); s.rod([0, HY, 2.6], [0, HY, HZ + .2], .34, lod ? 6 : 12); s.turn(0, HY, .3, () => {
      s.paint({ c: 0x9a8b70, s: PLAIN, rough: .85, glow: .12 }); s.at(0, HY, HZ, () => { s.box(0, -.45, 0, .9, .9, .7, ''); s.rod([0, 0, .2], [0, 0, .75], .3, 8); });
      for (let k = 0; k < 4; k++) s.at(0, HY, HZ, () => {
        const L = 12.6, a: V[] = [[-.2, 0, -.16], [.2, 0, -.16], [.2, 0, .16], [-.2, 0, .16]]; s.loft([a, a.map(p => [p[0] * .4, L, p[2] * .5] as V)]); if (lod > 1) { s.sheet([0, 2.3, 0], [1.5, 2.3, -.3], [1.5, 12.3, -.3], [0, 12.3, 0]); return; }
        s.sheet([-.62, 2.1, .16], [-.1, 2.1, 0], [-.06, 12.2, 0], [-.5, 12.2, .12]); const m = lod ? 9 : 27, g = (x: number): number => -.16 * x; for (let q = 0; q <= m; q++) { const y = 2.4 + 9.8 * q / m; s.bar([0, y, 0], [1.62, y, g(1.62)], .06, .06); } for (const x of [.55, 1.1, 1.62]) s.bar([x, 2.4, g(x)], [x, 12.2, g(x)], .06, .06); if (!lod) for (let q = 0; q < 14; q++) s.bar([-.1, 2.3 + q * .73, .02], [-.6, 2.3 + q * .73, .2], .05, .05);
      }, 0, 1, 0, k * Math.PI / 2);
    });
    s.at(-10, 0, 14.5, () => { s.paint({ c: 0x6b6050, rough: .9 }); s.box(0, -.8, 0, 6, 3.3, 7); s.paint({ c: 0x45523f, s: TILE, win: [.3, .25], rough: .85 }); s.box(0, 2.42, 0, 7.4, .16, 8.4, ''); s.quad([-3.7, 2.58, 4.2], [3.7, 2.58, 4.2], [0, 4.4, 1], [0, 4.4, 1]); s.quad([3.7, 2.58, -4.2], [-3.7, 2.58, -4.2], [0, 4.4, -1], [0, 4.4, -1]); s.quad([3.7, 2.58, 4.2], [3.7, 2.58, -4.2], [0, 4.4, -1], [0, 4.4, 1]); s.quad([-3.7, 2.58, -4.2], [-3.7, 2.58, 4.2], [0, 4.4, 1], [0, 4.4, -1]); });
    if (lod > 1) return;
    // tulips, a low bed each, and benches
    const g = (x: number, z: number) => s.ground(x, z), bed = (a0: number, a1: number, r0: number, r1: number, cs: number[]) => { const m = lod ? 4 : 10, w = (r1 - r0) / cs.length; cs.forEach((c, i) => { s.paint({ c, s: BLOOM }); for (let k = 0; k < m; k++) { const f = (t: number, r: number, up: number): V => { const a = rad(a0 + (a1 - a0) * t), x = Math.sin(a) * r, z = Math.cos(a) * r; return [x, g(x, z) + up, z]; }, t0 = k / m, t1 = (k + 1) / m, A = r0 + i * w, B = A + w, uv = (t: number, r: number) => [rad(a1 - a0) * t * r1, r]; s.quad(f(t0, B, .34), f(t1, B, .34), f(t1, A, .34), f(t0, A, .34), [...uv(t0, B), ...uv(t1, B), ...uv(t1, A), ...uv(t0, A)]); if (i === cs.length - 1) s.quad(f(t0, B, -.2), f(t1, B, -.2), f(t1, B, .34), f(t0, B, .34)); if (!i) s.quad(f(t1, A, -.2), f(t0, A, -.2), f(t0, A, .34), f(t1, A, .34)); if (!k) s.quad(f(0, A, -.2), f(0, B, -.2), f(0, B, .34), f(0, A, .34)); if (k === m - 1) s.quad(f(1, B, -.2), f(1, A, -.2), f(1, A, .34), f(1, B, .34)); } }); };
    bed(128, 160, 14.6, 18.6, [0xc22a26, 0xc22a26, 0xe3b92c]); bed(168, 204, 14.6, 19, [0xe3b92c, 0xd5742a, 0xc22a26]); bed(212, 240, 14.6, 18.4, [0xd98ba0, 0xe8e2d6, 0xb0486e]); bed(8, 48, 14.6, 18.8, [0xc22a26, 0xe3b92c, 0xc22a26]);
    if (!lod) for (const a of [146, 186, 226, 28]) s.at(Math.sin(rad(a)) * 13.4, g(Math.sin(rad(a)) * 13.4, Math.cos(rad(a)) * 13.4), Math.cos(rad(a)) * 13.4, () => { s.paint({ c: 0x2f6a45, rough: .55 }); for (let k = 0; k < 4; k++) s.box(0, .42, -.2 + k * .14, 1.8, .04, .11, ''); for (let k = 0; k < 3; k++) s.box(0, .55 + k * .14, .3 + k * .04, 1.8, .1, .04, ''); for (const q of [-.75, .75]) { s.box(q, 0, 0, .07, .42, .5); s.box(q, .4, .3, .07, .48, .07); } }, rad(a));
  }
};
