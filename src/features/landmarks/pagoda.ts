/** Peace Pagoda in Japantown: five thin round roofs on twenty concrete fins, a spire of rings, a gold flame and ball; 30 m. */
import { LAMP, TAU, type Landmark, type P2, type Paint, type Shape } from './kit';
const CON: Paint = { c: 0xc4bba4, rough: .88, glow: .42 }, SHELL: Paint = { c: 0xa9a08a, rough: .92, glow: .55, ao: .8 }, TOP: Paint = { c: 0x4b4f47, rough: .6, metal: .35 }, COP: Paint = { c: 0x74806e, rough: .6, metal: .35, glow: .4 }, GOLD: Paint = { c: 0xd9a53c, metal: .85, rough: .28, glow: .5 }, DARK: Paint = { c: 0x5e5b57, rough: .85 };
/** Underside at the rim, radius of the roof, radius of the ring of fins below it. */
const T: [number, number, number][] = [[5.3, 6.8, 2.4], [9.5, 6.25, 2.22], [13.2, 5.85, 2.06], [16.8, 5.45, 1.9], [20.2, 5.1, 1.76]];
export const pagoda: Landmark = {
  name: 'Peace Pagoda', x: 682.4, z: -1672.6, yaw: 9, y: 47, r: 9, h: 30, near: 260, mid: 1100, land: 12,
  build(s: Shape) {
    const lod = s.lod, n = lod ? (lod > 1 ? 10 : 20) : 60, rise = (k: number) => k ? .95 : 1.25;
    /** A plate in the plane of the spoke, t thick: points [out, up]. */
    const plate = (p: P2[], z: number, t: number) => s.at(0, 0, z, () => s.prism(p.map(q => [q[0], -q[1]] as P2), -t / 2, t / 2, { bottom: true }), 0, 1, Math.PI / 2);
    s.paint(DARK); s.lathe([[8.6, -.8], [8.6, .16], [8.25, .16], [8.25, .32], [0, .32]], n, { soft: 5 }); s.lathe([[6.2, .3], [6.2, .72], [5.6, .72], [5.6, 1.12], [0, 1.12]], n, { soft: 5 }); if (!lod) s.solid(0, 0, 8.7);
    T.forEach(([u, R, c], k) => {
      const foot = k ? T[k - 1][0] + rise(k - 1) + .2 : 1.1, y = u + .24, h = rise(k), c1 = T[k + 1]?.[2] ?? 1.1;
      if (lod > 1) { s.paint(CON); s.lathe([[c * .8, foot], [c * .8, u + .3]], 8); s.paint(SHELL); s.lathe([[c * .8, u + .2], [R, u]].reverse() as P2[], n); s.paint(TOP); s.lathe([[R, u], [R, y], [c1 + .3, y + h], [0, y + h]], n); return; }
      // the thin shell: ribs below, copper with standing seams above
      s.paint(SHELL); s.lathe([[c - .8, u + .3], [R, u]], n, { soft: 60 }); s.paint(CON); s.lathe([[R, u], [R + .05, u + .03], [R + .05, y], [R - .22, y + .03]], n, { soft: 30 });
      const pr: P2[] = [[R - .22, y], [c1 + (R - c1) * .62, y + h * .2], [c1 + (R - c1) * .3, y + h * .52], [c1 + .32, y + h]]; s.paint(TOP); s.lathe(pr, n, { soft: 60 });
      if (!lod) for (let q = 0; q < 40; q++) s.at(0, 0, 0, () => { for (let e = 0; e < 3; e++) s.bar([pr[e][0], pr[e][1] + .03, 0], [pr[e + 1][0], pr[e + 1][1] + .03, 0], .05, .08); }, q / 40 * TAU);
      if (k < 4) { s.paint(CON); s.lathe([[c1 + .36, y + h - .12], [c1 + .36, y + h + .17], [0, y + h + .17]], n, { soft: 5 }); }
      for (let q = 0; q < 10; q++) s.at(0, 0, 0, () => {
        s.paint({ ...CON, ao: .96 }); if (lod) { plate([[c - .7, foot], [c, foot], [c, u - 1], [c + .7, u - .4], [R, u], [c - .7, u + .3]], 0, .62); return; }
        for (const z of [-.21, .21]) plate([[c - .58, foot], [c, foot], [c, u - .95], [c + .14, u - .62], [c + .5, u - .38], [R - .5, u - .16], [R + .16, u - .1], [R + .16, y + .13], [R - .34, y + .13], [R - .34, u + .04], [c - .58, u + .28]], z, .13);
        s.paint({ ...CON, ao: .6 }); s.box(c - .42, foot, 0, .08, u - foot + .2, .3, 'tu'); if (k === 0 && q === 7) { s.paint({ c: 0x2a2724, rough: .4 }); s.box(c + .02, 2.4, .21, .05, .5, .34); }
      }, q / 10 * TAU);
      if (!lod) for (let q = 0; q < 10; q++) s.at(0, 0, 0, () => { s.paint(SHELL); plate([[c + .5, u - .06], [R - .1, u - .14], [R - .1, u + .05], [c + .5, u + .22]], 0, .12); }, (q + .5) / 10 * TAU);
    });
    s.paint({ ...CON, ao: .7 }); s.box(0, 1, 0, .5, 20.4, .5, 'tu'); if (lod < 2) for (let k = 0; k < 5; k++) { s.paint({ c: 0xffc98a, s: LAMP, glow: .55 }); s.lathe([[.55, (k ? T[k - 1][0] + rise(k - 1) + .42 : 1.13)], [.55, (k ? T[k - 1][0] + rise(k - 1) + .5 : 1.21)], [.42, (k ? T[k - 1][0] + rise(k - 1) + .5 : 1.21)]], 10); }
    // spire
    const b = 21.35, r = (k: number) => .78 - .016 * k; s.paint({ ...CON, c: 0xa8a78f }); s.lathe([[1.42, b - .1], [1.42, b + .1], [1.0, b + .16], [.92, b + .75], [.72, b + .82], [.9, b + 1.12], [.92, b + 1.3], [.3, b + 1.34]], lod ? 8 : 24, { soft: 25 }); s.paint(COP);
    if (lod > 1) { s.lathe([[.7, b + 1.2], [.55, b + 6.9]], 6); s.paint(GOLD); s.lathe([[.35, b + 6.9], [.4, b + 8], [0, b + 8.6]], 5); return; }
    s.rod([0, b + 1.3, 0], [0, b + 7, 0], .17, 8); for (let k = 0; k < 10; k++) { const y = b + 1.75 + k * .52, q = r(k); s.lathe([[q - .24, y], [q, y + .02], [q + .03, y + .1], [q, y + .19], [q - .24, y + .2], [q - .24, y]], lod ? 10 : 24, { soft: 20 }); if (!lod) for (const a of [0, 1]) s.at(0, y + .04, 0, () => s.box(0, 0, 0, q * 1.7, .1, .1), a * Math.PI / 2 + k * .1); }
    if (!lod) for (let k = 0; k < 4; k++) s.at(0, 0, 0, () => s.bar([r(0) - .12, b + 1.7, 0], [r(9) - .12, b + 6.6, 0], .05, .05), (k + .5) * Math.PI / 2);
    s.paint(GOLD); for (let k = 0; k < 2; k++) s.at(0, b + 6.75, 0, () => plate([[-.4, 0], [.4, 0], [.44, .5], [.4, .95], [.34, 1.2], [.24, .95], [.17, 1.35], [.08, 1.05], [0, 1.55], [-.08, 1.05], [-.17, 1.35], [-.24, .95], [-.34, 1.2], [-.4, .95], [-.44, .5]], 0, .08), k * Math.PI / 2);
    s.at(0, b + 8.2, 0, () => s.lathe([[0, 0], [.13, .06], [.22, .2], [.2, .34], [.1, .44], [0, .56]], lod ? 6 : 14, { soft: 60 }));
  }
};
