/** Sutro Tower: three legs that lean in to a waist and out again, belts of red girders, three masts; 298 m, bands of red and white. */
import { add, cross, len, mid, sub, unit, type Landmark, type Paint, type V } from './kit';
const RED: Paint = { c: 0xb4452f, rough: .6 }, WHITE: Paint = { c: 0xe4e2d9, rough: .6 }, BANDS: [number, Paint][] = [[52, WHITE], [78, RED], [104, WHITE], [130, RED], [156, WHITE], [182, RED], [208, WHITE], [232, RED]];
const R = (y: number) => y < 169.8 ? 27.75 - y * .1015 : 10.52 + (y - 169.8) * .136, DIR = [[-1, 0], [.5, -.866], [.5, .866]], P = (k: number, y: number, r = R(y)): V => [DIR[k][0] * r, y, DIR[k][1] * r];
export const sutro: Landmark = {
  name: 'Sutro Tower', x: -1343.9, z: 1638.1, yaw: 0, y: 255.1, r: 30, h: 298, mid: 3200,
  build(s) {
    const lod = s.lod, fat = lod > 1 ? 1.25 : 1;
    // legs: six-sided and clad, 3 m across
    for (let k = 0; k < 3; k++) { let y0 = -3; for (const [y1, p] of BANDS) { s.paint(p); const cuts = y0 < 169.8 && y1 > 169.8 ? [y0, 169.8, y1] : [y0, y1]; for (let q = 0; q < cuts.length - 1; q++) { const a = P(k, cuts[q]), b = P(k, cuts[q + 1]), n = lod > 1 ? 4 : 6, w = 1.55 * fat, ring = (c: V, g = w): V[] => Array.from({ length: n }, (_, i) => { const t = i / n * Math.PI * 2 + Math.atan2(DIR[k][0], DIR[k][1]); return [c[0] + Math.sin(t) * g, c[1], c[2] + Math.cos(t) * g]; }); s.loft([ring(a), ring(b)]);
      if (lod < 1) { // plates, ladder and cables on the outside
        s.paint({ ...p, ao: .8 }); const m = Math.round((cuts[q + 1] - cuts[q]) / 6.5); for (let j = 0; j < m; j++) { const c = mid(a, b, (j + .5) / m); s.loft([ring([c[0], c[1] - .12, c[2]], w + .08), ring([c[0], c[1] + .12, c[2]], w + .08)]); } s.paint({ c: 0x6b6a66, rough: .7, metal: .4 }); const out = (c: V, o: number, t: number): V => [c[0] + DIR[k][0] * o + DIR[k][1] * t, c[1], c[2] + DIR[k][1] * o - DIR[k][0] * t]; for (const t of [-.22, .22]) s.bar(out(a, w + .1, t), out(b, w + .1, t), .06); const L = Math.round((cuts[q + 1] - cuts[q]) / .9); for (let j = 0; j < L; j++) { const c = mid(a, b, j / L); s.bar(out(c, w + .1, -.22), out(c, w + .1, .22), .04); } s.paint(p); }
      } y0 = y1; } }
    /** Girder between two places: two belts and zigzag, or a closed one. */
    const girder = (a: V, b: V, h: number, w: number, open: boolean, p: Paint) => {
      s.paint(p); const up: V = [0, h / 2, 0], f = unit(sub(b, a)), sd = unit(cross(f, [0, 1, 0])), l = len(sub(b, a)); if (lod > 1) { s.bar(a, b, w, h * (open ? .55 : .85)); return; }
      if (!open) { s.bar(a, b, w * .86, h); } const t = open ? .34 : .5; for (const q of [-1, 1]) for (const e of [-1, 1]) { const o = add([0, 0, 0], sd, e * w / 2), g = (c: V): V => add(add(c, up, q), o); s.bar(g(a), g(b), t); } if (lod && !open) return;
      const n = Math.max(2, Math.round(l / (h * 1.05))); for (const e of [-1, 1]) for (let i = 0; i < n; i++) { const o = add([0, 0, 0], sd, e * w / 2 * 1.02), c0 = add(mid(a, b, i / n), o), c1 = add(mid(a, b, (i + .5) / n), o), c2 = add(mid(a, b, (i + 1) / n), o); s.bar(add(c0, up, -1), add(c1, up, 1), .26); s.bar(add(c1, up, 1), add(c2, up, -1), .26); }
      if (open) for (let i = 0; i <= n; i++) { const c = mid(a, b, i / n); s.bar(add(add(c, sd, -w / 2), up), add(add(c, sd, w / 2), up), .2); s.bar(add(add(c, sd, -w / 2), up, -1), add(add(c, sd, w / 2), up, -1), .2); }
    };
    for (const [y, h, open, p] of [[55, 4, false, RED], [114.5, 4, false, RED], [167.8, 4, false, RED], [198.2, 3.6, true, WHITE], [230.2, 4, true, RED]] as [number, number, boolean, Paint][]) for (let k = 0; k < 3; k++) girder(P(k, y), P((k + 1) % 3, y), h, 2.6, open, p);
    // the top belt sticks out beyond the legs
    for (let k = 0; k < 3; k++) { const a = P(k, 230.2), b = P((k + 1) % 3, 230.2), d = unit(sub(b, a)); girder(add(a, d, -11.5), a, 4, 2.6, true, RED); girder(b, add(b, d, 11.5), 4, 2.6, true, RED); if (lod < 2) { s.paint(RED); girder([0, 230.2, 0], a, 3, 1.6, true, RED); } }
    if (lod < 2) { // stays between the belts
      s.paint({ c: 0x55524e, rough: .6, metal: .4 }); const L = [2, 53, 57, 112.5, 116.5, 165.8, 169.8, 196.4, 200, 228.2]; for (let i = 0; i < L.length; i += 2) for (let k = 0; k < 3; k++) { const j = (k + 1) % 3, r = lod ? .09 : .055; s.rod(P(k, L[i]), P(j, L[i + 1]), r, 4); s.rod(P(j, L[i]), P(k, L[i + 1]), r, 4); }
      for (const [y, h] of [[2, 51], [57, 55], [116.5, 49]]) for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; s.rod([Math.sin(a) * 1.4, y, Math.cos(a) * 1.4], [Math.sin(a) * 1.4, y + h, Math.cos(a) * 1.4], .09, 4); } s.paint({ c: 0xcfcdc6, rough: .5 }); if (!lod) for (let k = 0; k < 3; k++) for (const [y, o] of [[62, 2.6], [66, 2.4], [121, 2.6], [172, 2.4], [204, 2.4]]) { const c = P(k, y, R(y) + o); s.at(c[0], c[1], c[2], () => s.lathe([[0, 0], [1.1, .1], [1.25, .5], [0, .8]], 14, { soft: 40 }), Math.atan2(DIR[k][0], DIR[k][1]), 1, Math.PI / 2); s.bar(P(k, y), c, .14); } }
    // masts: a lattice foot, then bands of thinner tube
    [298, 291, 294].forEach((top, k) => { const c = P(k, 232), at = (y: number): V => [c[0], y, c[2]], cut = [232, 246, 258, 270, 281, top], w = [1.25, 1.05, .8, .55, .3]; for (let i = 0; i < 5; i++) { s.paint(i % 2 ? WHITE : RED); s.rod(at(cut[i]), at(cut[i + 1]), w[i] * fat, lod > 1 ? 4 : 8, w[i] * .92 * fat); if (!lod && i < 3) for (let y = cut[i] + 1; y < cut[i + 1]; y += 2.2) s.at(c[0], y, c[2], () => s.lathe([[w[i] + .02, 0], [w[i] + .32, .06], [w[i] + .32, .22], [w[i] + .02, .28]], 8, { soft: 5 })); } if (lod < 2) { s.paint({ c: 0x55524e, rough: .6 }); for (let q = 0; q < 3; q++) { const a = Math.atan2(DIR[k][0], DIR[k][1]) + q * 2.094; s.rod(at(266), [c[0] + Math.sin(a) * 7, 232, c[2] + Math.cos(a) * 7], .05, 3); } } });
    // red lamps for the aeroplanes
    if (lod < 2) { s.paint({ c: 0xff2a14, s: 6, glow: .9 }); for (let k = 0; k < 3; k++) for (const y of [116, 169, 232.5]) { const c = P(k, y, R(y) + 2); s.box(c[0], c[1], c[2], .5, .6, .5, ''); } }
  }
};
