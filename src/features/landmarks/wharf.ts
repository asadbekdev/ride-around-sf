/** Fisherman's Wharf: the great ship's wheel on its post at Jefferson and Taylor. A crab in the middle and a ring of fish where the words would be. */
import { ASHLAR, LAMP, TAU, type Landmark, type Paint, type Shape, type V } from './kit';
const WOOD: Paint = { c: 0x5a4231, rough: .8, glow: .12 }, ROPE: Paint = { c: 0x7a644a, s: ASHLAR, win: [.16, .11], rough: .95, glow: .15 }, FACE: Paint = { c: 0xe9dcb0, s: LAMP, glow: .2, rough: .6 }, INK: Paint = { c: 0x4a2d1c, rough: .7 }, CRAB: Paint = { c: 0xe2571f, s: LAMP, glow: .13, rough: .5 };
/** Crab about two metres across, lying on z = 0. */
function crab(s: Shape) {
  s.paint(CRAB); const e = (x: number, y: number, a: number, b: number, c: number, n = 14) => s.at(x, y, 0, () => s.lathe([[1, 0], [.9, .4], [.6, .75], [0, 1]], n, { soft: 70 }), 0, [a, c, b], Math.PI / 2), leg = (p: [number, number][], r: number) => { for (let k = 0; k < p.length - 1; k++) s.rod([p[k][0], p[k][1], .06], [p[k + 1][0], p[k + 1][1], .06], r * (1 - k * .22), 6, r * (.78 - k * .22)); };
  e(0, -.05, .6, .4, .2, s.lod ? 8 : 18); e(0, .16, .42, .24, .22);
  for (const q of [-1, 1]) { for (let k = 0; k < 4; k++) { const a = -.28 - k * .33, c = Math.cos(a), d = Math.sin(a); leg([[q * .45, -.1 - k * .07], [q * (.5 + c * .42), .06 + d * .34 + .1], [q * (.42 + c * .72), -.12 + d * .82]], .07); } leg([[q * .42, .12], [q * .78, .3], [q * .72, .62]], .1); e(q * .66, .78, .17, .26, .14, 10); s.paint(CRAB); s.bar([q * .6, .9, .06], [q * .42, 1.16, .06], .1, .08, [0, 0, 1], true); s.bar([q * .74, .92, .06], [q * .64, 1.2, .06], .09, .08, [0, 0, 1], true); s.paint(INK); if (!s.lod) e(q * .14, .36, .045, .06, .26, 8); s.paint(CRAB); }
  if (!s.lod) { s.paint({ ...CRAB, c: 0xa83a12 }); for (const [x, y] of [[-.25, -.1], [.25, -.1], [0, .02], [-.1, -.25], [.1, -.25]]) s.at(x, y, .16, () => s.lathe([[.05, 0], [0, .03]], 8), 0, 1, Math.PI / 2); }
}
export const wharf: Landmark = {
  name: "Fisherman's Wharf", x: 1932, z: -4257.5, yaw: -35, y: 3.45, r: 4, h: 14.5, near: 230, mid: 900,
  build(s: Shape) {
    const lod = s.lod, cy = 7.6, R = 2.65, n = lod > 1 ? 10 : lod ? 18 : 40; if (!lod) s.solid(0, 0, 1.25);
    // foot, rope-bound post, piles standing out at the top
    s.paint({ c: 0x8c867b, rough: .92 }); s.lathe([[1.5, -.5], [1.5, .5], [1.42, .58], [.6, .6]], lod ? 6 : 8, { flat: true }); s.paint(ROPE); s.at(0, .55, 0, () => s.lathe([[.68, 0], [.62, 10.6], [.66, 10.7]], lod ? 7 : 18), 0, [1, 1, .8]); if (!lod) { s.paint({ ...ROPE, c: 0x8d7657 }); for (const y of [1.1, 3.9, 10.7]) s.at(0, y, 0, () => s.lathe([[.66, 0], [.76, .1], [.76, .3], [.66, .4]], 18, { soft: 60 }), 0, [1, 1, .82]); }
    s.paint({ c: 0x4e3a2b, rough: .85 }); for (const [x, z, r, h] of [[0, 0, .25, 14.4], [.42, .12, .2, 12.9], [-.4, .1, .22, 11.9], [.1, -.32, .2, 12.2]]) s.rod([x, 10.6, z], [x, h, z], r, lod ? 5 : 9, r * .92); for (const [x, z, r, h] of [[0, 0, .23, 14.4], [.42, .12, .184, 12.9], [-.4, .1, .2, 11.9]]) s.at(x, h, z, () => s.lathe([[r, 0], [0, .05]], 9));
    // the wheel: a drum with a rim, seen from both sides
    s.at(0, cy, 0, () => {
      s.at(0, 0, 0, () => { s.paint({ c: 0xd8d0bc, rough: .7, glow: .2 }); s.lathe([[R, -.62], [R, .62]], n); s.paint(WOOD); s.lathe([[R - .05, .56], [R + .3, .56], [R + .3, .86], [R - .05, .86], [R - .05, .7]], n, { soft: 20 }); s.lathe([[R - .05, -.7], [R - .05, -.86], [R + .3, -.86], [R + .3, -.56], [R - .05, -.56]], n, { soft: 20 }); }, 0, 1, Math.PI / 2);
      for (const f of [0, 1]) s.at(0, 0, 0, () => {
        s.at(0, 0, .72, () => { s.paint(FACE); s.at(0, 0, 0, () => s.lathe([[R - .1, 0], [0, .001]], n), 0, 1, Math.PI / 2); if (lod > 1) { s.paint(CRAB); s.at(0, 0, .05, () => s.lathe([[1, 0], [0, .1]], 6), 0, 1, Math.PI / 2); return; }
          s.paint(INK); for (const [a, b] of [[1.62, 1.56], [1.5, 1.47], [2.5, 2.44]]) s.at(0, 0, .015, () => s.lathe([[a, 0], [b, .001]], n), 0, 1, Math.PI / 2); s.at(0, .02, .02, () => crab(s), 0, 1.02);
          if (lod) return; for (let k = 0; k < 14; k++) { const a = (k + .5) / 14 * TAU; s.at(Math.sin(a) * 2.03, Math.cos(a) * 2.03, .02, () => { s.paint(INK); const P = (x: number, y: number): V => [x, y, .02]; s.quad(P(-.24, 0), P(-.02, -.13), P(.22, 0), P(-.02, .13)); s.tri(P(.16, 0), P(.36, -.13), P(.36, .13)); s.paint(FACE); s.at(-.13, .025, .025, () => s.lathe([[.022, 0], [0, .002]], 6), 0, 1, Math.PI / 2); }, 0, 1, 0, -a); } });
      }, f * Math.PI);
      s.paint(WOOD); for (let k = 0; k < 12; k++) { const a = (k + .5) / 12 * TAU, x = Math.sin(a), y = Math.cos(a), P = (r: number): V => [x * r, y * r, 0]; if (lod) { s.rod(P(R), P(R + 1.05), .07, 4); continue; } const st = [[R + .2, .06], [R + .42, .055], [R + .5, .1], [R + .72, .115], [R + .95, .075], [R + 1.04, .09], [R + 1.12, .03]]; for (let i = 0; i < st.length - 1; i++) s.rod(P(st[i][0]), P(st[i + 1][0]), st[i][1], 8, st[i + 1][1]); }
    });
    // an anchor on the post
    if (!lod) for (const f of [0, Math.PI]) s.at(0, 2.2, 0, () => { s.paint({ c: 0x2f2b28, rough: .6, metal: .4 }); const z = .58; s.bar([0, .1, z], [0, 1.35, z], .08); s.bar([-.24, 1.12, z], [.24, 1.12, z], .07); s.bar([0, .1, z], [-.38, .42, z], .08); s.bar([0, .1, z], [.38, .42, z], .08); s.bar([-.38, .42, z], [-.28, .5, z], .1); s.bar([.38, .42, z], [.28, .5, z], .1); }, f);
  }
};
