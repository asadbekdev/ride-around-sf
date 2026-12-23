/** Dragon Gate, Grant Avenue at Bush: three portals of stone under green glazed roofs, two dragons after a pearl, stone lions; the road runs through the middle. */
import { add, ASHLAR, LAMP, type Landmark, type Paint, type Shape, type V } from './kit';
const GLAZE: Paint = { c: 0x33735b, rough: .3 }, STONE: Paint = { c: 0xaaa79e, s: ASHLAR, win: [2, .62], rough: .88, glow: .25 }, WOOD: Paint = { c: 0x70452a, rough: .6, glow: .3 }, GOLD: Paint = { c: 0xc4802e, rough: .42, metal: .25, glow: .4 }, GREY: Paint = { c: 0x8d8b85, rough: .9, glow: .1 };
const r0 = .062;
/** Chinese roof over a rectangle: hollow slopes, corners that turn up, rows of round tiles, a tall ridge. hw, hd = half the eaves, rw = half the ridge. */
export function tiled(s: Shape, hw: number, hd: number, rw: number, y: number, h: number, up: number, p: Paint, o: { gable?: number; under?: Paint } = {}) {
  const lod = s.lod, T = lod > 1 ? 1 : lod ? 2 : 5, S = lod > 1 ? 1 : lod ? 4 : 12, at = (q: number, u: number, t: number, lift = 0): V => { // side q, u along it -1..1, t from the eaves to the ridge
    const W = hw + (rw - hw) * t, D = hd * (1 - t) + .06, c = Math.abs(u) ** 5 * up * (1 - t) ** 2, Y = y + h * (.62 * t + .38 * t * t) + c + lift; return q === 0 ? [u * W, Y, D] : q === 1 ? [W, Y, -u * D] : q === 2 ? [-u * W, Y, -D] : [-W, Y, u * D]; };
  for (let q = 0; q < 4; q++) {
    s.paint(p); const rows = Array.from({ length: T + 1 }, (_, k) => Array.from({ length: S + 1 }, (_, i) => at(q, i / S * 2 - 1, k / T))); s.loft(rows, { closed: false, smooth: lod < 2 });
    if (lod < 2) { s.paint(o.under ?? WOOD); for (let i = 0; i < S; i++) { const a = at(q, i / S * 2 - 1, 0), b = at(q, (i + 1) / S * 2 - 1, 0), f = (v: V, k: number, d: number): V => [v[0] * k, v[1] - d, v[2] * k]; s.quad(f(b, 1, .02), f(a, 1, .02), f(a, .62, -h * .12), f(b, .62, -h * .12)); s.paint({ ...p, ao: .8 }); s.quad(f(a, 1, .16), f(b, 1, .16), b, a); s.paint(o.under ?? WOOD); s.quad(f(b, 1, .16), f(a, 1, .16), f(a, .97, .02), f(b, .97, .02)); } }
    if (!lod) { // round tiles down the slope, a disc at the end of each
      const L = q % 2 ? hd : hw, n = Math.round(L * 2 / .3); for (let i = 0; i <= n; i++) { const x = (i / n * 2 - 1) * L; let t1 = 1; const end = q % 2 ? 0 : rw; if (Math.abs(x) > end) t1 = Math.min(1, (L - Math.abs(x)) / (L - end + 1e-6)); if (t1 < .06) continue; const m = t1 > .5 ? 4 : 2, P = (t: number): V => { const W = q % 2 ? hd * (1 - t) + .06 : hw + (rw - hw) * t, v = at(q, Math.max(-1, Math.min(1, x / W)), t); return v; }; const dir: V = q === 0 ? [1, 0, 0] : q === 1 ? [0, 0, -1] : q === 2 ? [-1, 0, 0] : [0, 0, 1]; s.paint(p); for (let k = 0; k < m; k++) { const a = P(t1 * k / m), b = P(t1 * (k + 1) / m), r = .062, top = (v: V): V => [v[0], v[1] + .085, v[2]]; s.quad(add(a, dir, -r), top(a), top(b), add(b, dir, -r)); s.quad(top(a), add(a, dir, r), add(b, dir, r), top(b)); } const e = P(0); s.paint({ ...p, ao: .7 }); s.quad(add(e, dir, -r0, ), add(e, dir, r0), add([e[0], e[1] + .1, e[2]], dir, r0 * .7), add([e[0], e[1] + .1, e[2]], dir, -r0 * .7)); }
    }
  }
  if (lod < 2) { s.paint({ ...(o.under ?? WOOD), ao: .7 }); const a = hw * .63, b = hd * .63; s.flat([[-a, b], [a, b], [a, -b], [-a, -b]], y + h * .115, false); }
  s.paint({ ...p, c: 0x3d7f69 }); if (lod < 2) { // ridges down the corners, the main ridge and its tails
    for (const a of [-1, 1]) for (const q of [0, 2]) { const m = lod ? 2 : 6; for (let k = 0; k < m; k++) s.bar(at(q, a, k / m, .1), at(q, a, (k + 1) / m, .1), .15, .24); if (!lod) for (let k = 0; k < 4; k++) { const c = at(q, a, .06 + k * .1, .2); s.at(c[0], c[1], c[2], () => { s.lathe([[.07, 0], [.05, .12], [.075, .2], [0, .3]], 5); }); } }
  }
  const ry = y + h; s.box(0, ry - .1, 0, rw * 2 + .1, .42, .2, 'u'); if (!lod) { s.box(0, ry + .3, 0, rw * 2 + .1, .07, .3, ''); s.paint({ ...p, c: 0x24664f }); const n = Math.round(rw * 2 / .55); for (let k = 0; k < n; k++) s.box((k + .5) / n * rw * 2 - rw, ry - .02, 0, .3, .24, .25, 'u'); }
}

/** Curved horn at the end of a ridge, a fish tail turned inwards. */
function horn(s: Shape, x: number, y: number, dir: number, k: number) { const P: [number, number, number][] = [[0, 0, .3], [.14, .22, .27], [.17, .46, .2], [.06, .68, .14], [-.12, .8, .08], [-.26, .78, .02]]; for (let i = 0; i < P.length - 1; i++) { const [a, b, w] = P[i], [c, d, v] = P[i + 1]; s.bar([x + dir * a * k, y + b * k, 0], [x + dir * c * k, y + d * k, 0], .12 * k, (w + v) / 2 * k * 1.5); } }
/** A dragon along the ridge, its head at `to`. */
function dragon(s: Shape, from: number, to: number, y: number) { const n = s.lod ? 7 : 22, P = (t: number): V => [from + (to - from) * t, y + .3 + Math.sin(t * 13) * .15 * (1 - t * .3) + t * t * .3, Math.cos(t * 9) * .05], R = (t: number) => .035 + Math.sin(Math.min(1, t * 1.15) * 2.6) * .085; s.paint(GOLD); for (let k = 0; k < n; k++) s.rod(P(k / n), P((k + 1) / n), R(k / n), s.lod ? 4 : 7, R((k + 1) / n)); if (s.lod) return; const d = Math.sign(to - from), h = P(1); s.paint({ ...GOLD, c: 0xb06a22 }); for (let k = 2; k < n; k += 1) { const a = P(k / n), r = R(k / n); s.bar([a[0], a[1] + r * .8, 0], [a[0] - d * .05, a[1] + r + .07, 0], .02, .06); } s.paint(GOLD); s.at(h[0], h[1], 0, () => { s.lathe([[0, -.1], [.13, -.02], [.14, .1], [.08, .22], [0, .26]], 8, { soft: 70 }); }, 0, 1, 0, -d * 1.25); s.bar([h[0] + d * .12, h[1] - .09, 0], [h[0] + d * .28, h[1] - .12, 0], .09, .05); for (const q of [-1, 1]) { s.bar([h[0], h[1] + .08, q * .06], [h[0] - d * .2, h[1] + .28, q * .1], .025); } for (const t of [.25, .5, .74]) for (const q of [-1, 1]) { const a = P(t); s.bar([a[0], a[1], q * .08], [a[0] + d * .1, y + .02, q * .15], .05); } }
/** Seated guardian, 1.5 m with its block, looking along +z. */
function lion(s: Shape, ball: number) { s.paint(GREY); s.box(0, 0, 0, .74, .5, .95); if (!s.lod) { s.box(0, .44, 0, .82, .09, 1.02, ''); s.box(0, 0, 0, .84, .1, 1.05); } if (s.lod) { s.lathe([[.3, .5], [.32, .9], [.3, 1.4], [0, 1.6]], 6); return; } const e = (x: number, y: number, z: number, a: number, b: number, c: number, n = 9) => s.at(x, y, z, () => s.lathe([[0, -1], [.6, -.8], [.95, -.3], [.95, .3], [.6, .8], [0, 1]], n, { soft: 80 }), 0, [a, b, c]); e(0, .74, -.16, .29, .26, .34); e(0, .92, .02, .24, .36, .22); e(0, 1.32, .12, .29, .26, .27, 11); e(0, 1.26, .33, .17, .13, .13); s.paint({ ...GREY, ao: .5 }); s.box(0, 1.17, .4, .2, .035, .09, ''); s.paint(GREY); for (const q of [-1, 1]) { s.rod([q * .17, 1, .2], [q * .2, .56, .3], .075, 7, .07); s.box(q * .2, .52, .37, .16, .11, .2); e(q * .27, .66, -.1, .12, .17, .22); e(q * .09, 1.42, .36, .045, .045, .04, 6); for (let k = 0; k < 5; k++) { const a = k * .5 + .2; e(q * Math.sin(a) * .29, 1.32 + Math.cos(a) * .24, .02, .085, .085, .085, 6); e(q * .25, 1.42 - k * .13, -.12, .08, .08, .08, 6); } } e(ball * .2, .62, .42, .11, .11, .11, 8); }
/** The four signs over the road, written in strokes on a square (0..1): a saying of Sun Yat-sen. */
const SIGNS: number[][][] = [
  [[.4, .95, .1, .5], [.62, .95, .93, .5], [.5, .52, .22, .1], [.22, .1, .74, .17], [.62, .34, .82, .02]],
  [[.26, .98, .36, .88], [.1, .84, .74, .84], [.74, .84, .66, .64], [.48, .98, .1, .3], [.24, .64, .82, .64], [.82, .64, .77, .44], [.16, .44, .9, .44], [.9, .44, .84, .04], [.84, .04, .72, .1], [.16, .26, .1, .08], [.34, .26, .34, .1], [.5, .26, .53, .12], [.64, .27, .7, .14]],
  [[.05, .88, .95, .88], [.46, .88, .46, .02], [.52, .62, .8, .42]],
  [[.16, .86, .84, .86], [.06, .56, .94, .56], [.5, .86, .48, .5], [.48, .52, .08, .04], [.52, .52, .93, .04]]
];
export const gate: Landmark = {
  name: 'Dragon Gate', x: 2821.5, z: -2296.4, yaw: 9, y: 23.7, r: 8, h: 11, near: 420, mid: 1100, land: 14,
  build(s: Shape) {
    const lod = s.lod, eave = 4.35;
    for (const q of [-1, 1]) {
      const c = q * 5.72;
      for (const x of [4.72, 6.75]) { const g = s.ground(q * x, 0); s.solid(q * x, 0, .55); s.paint(STONE); s.box(q * x, g - 1, 0, .62, 4.2 - g, .92); if (lod < 2) { s.box(q * x, g - .5, 0, .84, .95, 1.14, 'u'); if (!lod) { s.box(q * x, 3.05, 0, .74, .16, 1.04, ''); } } }
      s.paint(STONE); s.box(c, 3.2, 0, 3.3, .58, .8, ''); if (!lod) { s.paint({ ...STONE, ao: .8 }); for (const f of [-1, 1]) { s.box(c, 3.28, f * .41, 1.75, .42, .05, ''); } }
      s.paint(WOOD); s.box(c, 3.78, 0, 2.7, .3, .7, ''); if (lod < 2) { for (const x of [-1.02, 1.02]) for (const f of [-1, 1]) { s.box(c + x, 3.85, f * .4, .3, .22, .55, ''); s.box(c + x, 4.05, f * .62, .36, .24, .8, ''); } for (const f of [-.8, .8]) s.bar([c - 2, 4.32, f], [c + 2, 4.32, f], .16); }
      s.at(c, 0, 0, () => { tiled(s, 2.3, 1.75, 1.15, eave, 1.35, .38, GLAZE); if (!lod) for (const e of [-1, 1]) { s.paint({ ...GLAZE, c: 0x3b9070 }); horn(s, e * 1.1, eave + 1.65, e, .75); } });
      // posts that carry the middle roof
      s.paint(WOOD); s.box(q * 4.72, 3.7, 0, .42, 3.2, .5); if (lod < 2) for (const f of [-1, 1]) { s.box(q * 4.72, 6.4, f * .5, .34, .26, .9, ''); s.box(q * 4.72, 6.66, f * .75, .42, .28, 1.1, ''); }
    }
    s.paint(WOOD); s.box(0, 6.3, 0, 9.9, .42, .5, ''); if (lod < 2) for (const f of [-1.1, 1.1]) s.bar([-5.4, 6.95, f], [5.4, 6.95, f], .2); if (!lod) for (let k = 0; k <= 26; k++) for (const f of [-1, 1]) s.bar([-5.4 + k * 10.8 / 26, 7.02, f * .2], [-5.4 + k * 10.8 / 26, 6.98, f * 2.05], .09);
    tiled(s, 6.1, 2.35, 4.35, 7, 1.95, .55, GLAZE); s.paint({ ...GLAZE, c: 0x3b9070 }); if (lod < 2) for (const e of [-1, 1]) horn(s, e * 4.3, 9.2, e, 1.15);
    if (lod < 2) { dragon(s, -2.9, -.6, 9.25); dragon(s, 2.9, .6, 9.25); s.paint({ c: 0x9a3a24, rough: .4, glow: .4 }); s.at(0, 9.2, 0, () => s.lathe([[.16, 0], [.1, .12], [.24, .3], [.1, .45], [.2, .6], [.08, .74], [.12, .85], [0, 1.05]], lod ? 6 : 12, { soft: 50 })); }
    // board with the saying, both sides
    s.paint({ c: 0x23344e, rough: .5, glow: .4 }); s.box(0, 5.05, 0, 2.5, .82, .12, ''); s.paint({ c: 0x8a4a26, rough: .5 }); if (lod < 2) { for (const y of [4.98, 5.83]) s.box(0, y, 0, 2.7, .1, .22, ''); for (const x of [-1.3, 1.3]) s.box(x, 5, 0, .1, .9, .22, ''); for (const x of [-1, 1]) s.box(x, 5.9, 0, .05, .5, .05); }
    if (!lod) { s.paint({ ...GOLD, glow: .8 }); for (const f of [0, Math.PI]) s.at(0, 5.18, 0, () => SIGNS.forEach((S, k) => S.forEach(([a, b, c, d]) => { const o = (k - 1.5) * .58 - .24, P = (x: number, y: number): V => [o + x * .48, y * .54, .075]; s.bar(P(a, b), P(c, d), .055, .03, [0, 0, 1], true); })), f); }
    if (lod < 2) { for (const [x, y, z] of [[-4.4, 3.2, 1.55], [-7, 3.2, 1.55], [4.4, 3.2, 1.55], [7, 3.2, 1.55], [-5.2, 5.7, 2.05], [5.2, 5.7, 2.05], [-2.6, 5.7, 2.05], [2.6, 5.7, 2.05]] as V[]) { s.paint({ c: 0xc02a1c, s: LAMP, glow: .22, rough: .5 }); s.at(x, y, z, () => { s.lathe([[.1, 0], [.25, .1], [.31, .25], [.25, .4], [.1, .5]], lod ? 6 : 14, { soft: 60 }); s.paint(GOLD); if (!lod) { s.lathe([[.11, -.04], [.11, .03]], 10); s.lathe([[.11, .48], [.11, .55]], 10); s.paint({ c: 0xb03020, rough: .7 }); s.box(0, -.34, 0, .06, .3, .06, ''); s.rod([0, .5, 0], [0, y > 5 ? 1.32 : 1.1, 0], .012, 4); } }); } }
    for (const q of [-1, 1]) { const g = s.ground(q * 6.75, 1.5); s.solid(q * 6.75, 1.5, .5); s.at(q * 6.75, g, 1.5, () => lion(s, q)); }
   
  }
};
