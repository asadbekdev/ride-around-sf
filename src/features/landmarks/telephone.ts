/** The telephone tower of 1925 on New Montgomery Street: 26 storeys of speckled pale terracotta, L-shaped, all in upright piers, stepping back at 75, 94, 112 and 117 m; each step ends in a row of fluted shafts with round heads, eight eagles of four metres look out from the top.
 *  Plan: the outline of the map (fronts 48.8 and 44.8 m, wings 18.8 and 14.7 m deep); steps and heights from the laser survey; bays counted on photographs. x = 0 is the middle of the front, z = 0 the front wall. */
import { ASHLAR, GRID, LAMP, SHEET, TAU, rnd, type Landmark, type P2, type Paint, type Shape, type V } from './kit'; import { mould, figure, offset, pole } from './parts'; import { archivolt, on, WARM } from './opera'; import { punched, type Hole } from './library'; import { banner } from './statebuilding'; import { sash } from './palacehotel';
const S: Paint = { c: 0xbab7ae, rough: .74, glow: .1 }, J: Paint = { ...S, s: ASHLAR, win: [1.15, .56] }, DEEP: Paint = { ...S, ao: .7 }, BACK: Paint = { ...J, c: 0xb2afa6, ao: .9 }, CROWN: Paint = { ...S, c: 0xc3c0b6, glow: .42 }, HIGH: Paint = { ...J, c: 0xbebbb2, glow: .2 }, YARD: Paint = { ...J, c: 0xaeaba2, win: [2.3, 1.1] }, ROOF: Paint = { c: 0x86847d, rough: .96 };
const SASH: Paint = { c: 0x4b4e4a, s: GRID, win: [.92, .93, .2, .1], glow: .6, rough: .5 }, SLIT: Paint = { c: 0x34362f, s: GRID, win: [.94, .97, .1, .1], glow: .45, rough: .5 }, SHOW: Paint = { c: 0x2c2e2a, s: GRID, win: [1, 1, .16, .2], glow: 1, rough: .3 }, BRONZE: Paint = { c: 0x4d3a26, rough: .45, metal: .5 }, STEEL: Paint = { c: 0x4a4b43, rough: .5, metal: .3 }, HALL: Paint = { ...WARM, c: 0x84602f, glow: .62, ao: .14 };
/** Near by the glass itself stays dark and the lit windows are laid over it, k and j the number of the place; from afar the material lights them. */
const dark = (s: Shape, p: Paint): Paint => s.lod ? p : { ...p, glow: 0 }, LIT = .36, BAR: Paint = { c: 0x4b4e4a, rough: .5 }, lamp = (k: number, j: number): Paint => ({ c: 0x403322, s: LAMP, rough: .12, glow: .7 + rnd(j, k) * .3 });
const lit = (s: Shape, x: number, w: number, a: number, b: number, z: number, k: number, j: number, o: Parameters<typeof sash>[8] = {}) => { if (!s.lod && rnd(k, j) < LIT) sash(s, x, w, a, b, z, k, j, { frame: BAR, nx: 3, ny: 2, t: .06, ...o, lit: 1, office: true }); };
const slit = (s: Shape, k: number, j: number): Paint => !s.lod && rnd(k, j) < LIT ? lamp(k, j) : dark(s, SLIT);
/** Tops of the four steps and of the lantern; foot of the ordinary storeys and their height. */
const T0 = 75.2, T1 = 94.2, T2 = 111.7, T3 = 116.7, TP = 127.2, F0 = 17.7, FH = (T0 - F0) / 13, FOOT = -1.4;
const FL: P2 = [-24.4, 0], FR: P2 = [24.4, 0], MR: P2 = [24.66, -44.83], ME: P2 = [9.95, -44.92], NB: P2 = [-24.29, -18.81], INNER: P2[] = [[9.76, -13.24], [5, -13.26], [5, -24.6], [-6.4, -24.6], [-6.4, -15.4], [-8.5, -15.4], [-8.5, -18.8]];
/** Half a window opening, half the distance of the two windows of a bay, width of the glass. */
const HW = 1.74, D = 1.06, GL = 1.3;
/** Each corner towards a street is cut out in steps from the first setback on: [along one wall, along the other], from the corner. */
const CUT: P2[][] = [[[0, 0]], [[6.55, 0], [6.55, 3.2], [4.4, 3.2], [4.4, 4.4], [3.2, 4.4], [3.2, 6.55], [0, 6.55]], [[6.3, 1.3], [6.3, 3.2], [4.4, 3.2], [4.4, 4.4], [3.2, 4.4], [3.2, 6.3], [1.3, 6.3]], [[6.3, 2.5], [6.3, 6.3], [2.5, 6.3]]], INSET = [0, 0, 1.3, 2.5];
const toward = (a: P2, b: P2): P2 => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
const notch = (p: P2, c: P2, n: P2, k: number): P2[] => { const e = toward(c, p), f = toward(c, n); return CUT[k].map(([a, b]) => [c[0] + e[0] * a + f[0] * b, c[1] + e[1] * a + f[1] * b]); };
/** Outline of step k. */
const plan = (k: number): P2[] => { const i = INSET[k]; return [...notch(NB, FL, FR, k), ...notch(FL, FR, MR, k), ...notch(FR, MR, ME, k), [ME[0], ME[1] + i], ...INNER, [NB[0] + i, NB[1]]]; };
const RINGS = [0, 1, 2, 3].map(plan);

/** Round head of a shaft. */
const head = (s: Shape) => s.part(p => { p.paint(CROWN); if (p.lod) { p.lathe([[.2, 0], [.55, 1.1], [.5, 1.55], [0, 1.75]], 5, { soft: 60 }); return; } p.lathe([[.22, 0], [.24, .6], [.52, 1.1], [.62, 1.35], [.5, 1.62], [0, 1.78]], 5, { soft: 60 }); });
/** Shaft wound with leaves, h high. */
const wound = (s: Shape, h: number) => s.part(p => { p.paint(CROWN); if (p.lod) { p.box(0, 0, 0, .4, h, .4, 'btu'); return; } const n = Math.round(h / 1); p.lathe(Array.from({ length: n * 2 + 1 }, (_, k) => [k % 2 ? .33 : .19, k / n / 2 * h] as P2), 5, { soft: 60 }); });
/** Fluted plume on a pier, standing out of the wall. */
const plume = (s: Shape, h: number) => s.part(p => { if (p.lod) return; p.paint({ ...S, ao: .55 }); p.quad([-.66, .1, .01], [.66, .1, .01], [.66, h * .9, .01], [-.66, h * .9, .01]); p.paint({ ...S, c: 0xc3c0b6 }); for (const [x, a, b, o] of [[0, 0, 1, .16], [-.26, .06, .86, .13], [.26, .06, .86, .13], [-.52, .2, .98, .1], [.52, .2, .98, .1]]) { p.box(x, a * h, o / 2, .17, (b - a) * h, o, 'bu'); p.box(x * 1.05, b * h, o / 2, .25, .2, o * 1.25, 'b'); } });
/** Little half-round drum below a window of the second row, with leaves at its sides. */
const drum = (s: Shape) => s.part(p => { p.paint(S); if (p.lod) return; p.lathe([[0, -.95], [.31, -.55], [.24, -.45], [.24, .8], [.35, .9], [0, 1.1]], 5, { a0: -Math.PI / 2, a1: Math.PI / 2, soft: 50 }); for (const q of [-1, 1]) for (const y of [-.25, .2]) p.box(q * .38, y, .1, .24, .32, .2, 'bu'); });
/** Eagle with wings half raised, looking along +z, four metres high. */
const eagle = (s: Shape) => s.part(p => {
  p.paint(CROWN); const n = p.lod ? 5 : 8; p.at(0, 0, .1, () => p.lathe([[.12, 0], [.36, .35], [.62, 1.1], [.7, 1.75], [.52, 2.4], [.32, 2.8], [.3, 3], [.36, 3.3], [.28, 3.65], [0, 3.82]], n, { soft: 60 }), 0, [1, 1, .9]); p.bar([0, 3.42, .3], [0, 3.22, .82], .2, .22, [0, 1, 0], true);
  for (const q of [-1, 1]) { const w: V[][] = [[.2, -.1], [1.5, .3], [2.6, .3], [3.35, .05]].map(([y, z], k) => { const x = [.62, .86, .92, 1.02][k], t = [.1, .2, .2, .1][k], d = [.3, .62, .58, .24][k]; return [[q * (x - t), y, z - d - .2], [q * (x + t), y, z - d - .2], [q * (x + t), y, z + d - .2], [q * (x - t), y, z + d - .2]].map(v => v as V).sort(() => 0) as V[]; }); p.loft(q > 0 ? w.map(r => [...r].reverse()) : w); p.box(q * .26, -.3, .3, .26, .5, .44, ''); }
  if (!p.lod) { for (const q of [-1, 1]) for (let k = 0; k < 4; k++) p.bar([q * (1.02 + k * .01), .5 + k * .1, -.55 + k * .26], [q * 1.12, 2.9 - k * .12, -.45 + k * .2], .07, .2); for (let k = 0; k < 4; k++) p.box((k - 1.5) * .22, .9 + (k % 2) * .5, .72, .2, .5, .1, 'b'); }
});

interface Recess { a: number; b: number; w: number[] }
const both = (x: number): Recess => ({ a: x - HW, b: x + HW, w: [x - D, x + D] });
/** Solid piers between the recesses R of a wall l long, from y0 to y1, on the plane of the wall. */
function piers(s: Shape, l: number, y0: number, y1: number, R: Recess[], p: Paint, rib = true) {
  const e = [-l / 2, ...R.flatMap(r => [r.a, r.b]), l / 2]; for (let i = 0; i < e.length; i += 2) { const a = e[i], b = e[i + 1]; if (b - a < .05) continue; s.paint(p); s.quad([a, y0, 0], [b, y0, 0], [b, y1, 0], [a, y1, 0]); if (s.lod > 1) continue; s.paint(DEEP); if (i) s.quad([a, y0, -.4], [a, y0, 0], [a, y1, 0], [a, y1, -.4]); if (i < e.length - 2) s.quad([b, y0, 0], [b, y0, -.4], [b, y1, -.4], [b, y1, 0]);
    if (!s.lod && rib && b - a > 1.2) { s.paint(p); const c = a + (i ? .3 : .55), d = b - (i < e.length - 2 ? .3 : .55); s.quad([c, y0, .13], [d, y0, .13], [d, y1, .13], [c, y1, .13]); s.quad([c, y0, 0], [c, y0, .13], [c, y1, .13], [c, y1, 0]); s.quad([d, y0, .13], [d, y0, 0], [d, y1, 0], [d, y1, .13]); s.quad([c, y1, .13], [d, y1, .13], [d, y1, 0], [c, y1, 0]); } }
}
/** Slim shaft between the two windows of a bay. */
const mullion = (s: Shape, x: number, y0: number, y1: number, w = .62) => { s.paint(S); if (s.lod) { s.quad([x - w / 2, y0, -.2], [x + w / 2, y0, -.2], [x + w / 2, y1, -.2], [x - w / 2, y1, -.2]); return; } s.at(x, 0, -.4, () => s.lathe([[w / 2, y0], [w / 2, y1]], 4, { a0: -Math.PI / 2, a1: Math.PI / 2, soft: 20 }), 0, [1, 1, .9]); };
/** The three lowest storeys: tall windows of the hall, a carved panel, the third storey. g = height of the pavement. */
function low(s: Shape, l: number, R: Recess[], g: (x: number) => number, seed: number) {
  const near = !s.lod; s.paint(J); piers(s, l, FOOT, F0, R, J, false);
  for (const r of R) { if (!r.w.length) continue;
    const f = Math.max(g(r.a), g(r.b)) + 1, H: Hole[] = r.w.flatMap(x => [{ x, w: GL, a: f, b: 9.3, d: .4, p: near ? { ...lamp(seed, Math.round(x * 9)), glow: .85 } : SHOW, cut: [1, 1] as P2 }, { x, w: GL, a: 11.9, b: 15.6, d: .3, p: dark(s, SASH), cut: [3, 2] as P2 }]);
    s.at(0, 0, -.4, () => { s.paint(J); punched(s, r.a, r.b, FOOT, F0, H); if (!near) return; for (const x of r.w) { lit(s, x, GL, 11.9, 15.6, -.25, seed + Math.round(x * 9), 90); s.paint(STEEL); for (const q of [-.5, -1 / 6, 1 / 6, .5]) s.box(x + q * (GL - .06), f, -.33, .06, 9.3 - f, .1, 'btu'); for (let k = 0; k <= 5; k++) s.box(x, f + (9.24 - f) * k / 5, -.32, GL, k === 2 ? .3 : .07, .12, 'blr'); s.paint(S); s.box(x, 9.75, .06, 1.02, 1.6, .12, 'b'); s.box(x, 11.62, .1, GL + .2, .2, .2, 'b'); s.box(x, f - .24, .1, GL + .2, .24, .2, 'b'); s.paint(DEEP); s.box(x, 10, .13, .62, 1.1, .05, 'b'); } });
    if (r.w.length > 1) mullion(s, (r.a + r.b) / 2, f, F0);
  }
}
/** Thirteen storeys of paired windows. */
function shaft(s: Shape, x: number, seed: number) {
  const y0 = F0, n = 13; s.paint(BACK); s.at(0, 0, -.4, () => { s.facade([x - D * 2, y0, 0], [x + D * 2, y0, 0], [x + D * 2, T0, 0], [x - D * 2, T0, 0], 2, n, { w: GL / D / 2, h: .6, y: .03, deep: .22, pane: dark(s, SASH), cut: [3, 2] }); if (s.lod) return; for (let k = 0; k < 13; k++) for (const q of [-D, D]) { const y = F0 + k * FH; lit(s, x + q, GL, y + FH * .23, y + FH * .83, -.17, seed + Math.round((x + q) * 9), k); s.paint(S); s.box(x + q, y + FH * .23 - .13, .07, GL + .12, .13, .14, 'blrt'); if (k) s.box(x + q, y - FH * .13, .03, .86, FH * .25, .06, 'blrut'); } });
  mullion(s, x, y0, T0);
}
/** Two round-headed windows. */
function arches(s: Shape, x: number, y0: number, y1: number, seed: number) { s.at(0, 0, -.4, () => { s.paint(HIGH); if (s.lod) { s.facade([x - HW, y0, 0], [x + HW, y0, 0], [x + HW, y1, 0], [x - HW, y1, 0], 2, 1, { w: .7, h: .64, deep: 0, pane: SASH }); return; } const y = y0 + (y1 - y0) * .2, c = y1 - 1.35; for (const q of [-1, 1]) { const m = x + q * D, a = q < 0 ? x - HW : x, b = q < 0 ? x : x + HW; s.paint(HIGH); s.quad([a, y0, 0], [b, y0, 0], [b, y, 0], [a, y, 0]); s.arch(a, b, y, y1, m, GL / 2, c, .22, 6); s.paint(dark(s, SASH)); s.pane(m, GL / 2, y, c, -.22, [3, 2], 6); lit(s, m, GL, y, c, -.17, seed + Math.round(m * 9), 91, { round: true }); s.paint(S); s.box(m, y - .13, .07, GL + .1, .13, .14, 'b'); } }); }
const FOUR: P2[] = [[-1.44, .4], [-.68, .4], [.68, .4], [1.44, .4]];
/** Slits (middle, width) of the heights H between shafts at the places u, which end in round heads. */
function top(s: Shape, x: number, y0: number, y1: number, H: P2[], m: P2[], u: number[], shaft: Shape, hd: Shape, foot: number, seed: number) {
  s.at(0, 0, -.4, () => { s.paint(HIGH); const Q: Hole[] = m.flatMap(([c, w]) => H.map(([a, b]) => ({ x: x + c, w, a, b, d: .35, p: slit(s, seed + Math.round((x + c) * 9), Math.round(a)), cut: [1, Math.max(1, Math.round((b - a) / 1.3))] as P2 }))); punched(s, x - HW, x + HW, y0, y1, Q); });
  for (const q of u) { s.at(x + q, foot, -.18, () => s.stamp(shaft)); s.at(x + q, y1 - 1.1, -.05, () => s.stamp(hd)); }
}
/** One wall towards a street on step k (0 .. 3), bays in the middles B. */
function face(s: Shape, a: P2, b: P2, k: number, B: number[], K: { hd: Shape; w1: Shape; w2: Shape; w3: Shape; pl: Shape; dr: Shape }, g?: (x: number, z: number) => number, gate = false) {
  on(s, a, b, l => {
    const R = B.map(both), near = !s.lod, seed = Math.round(a[0] * 31 + a[1] * 57) + k * 1000;
    if (k === 0) {
      const yaw = Math.atan2(a[1] - b[1], b[0] - a[0]), h = (x: number) => g!((a[0] + b[0]) / 2 + Math.cos(yaw) * x + Math.sin(yaw) * 1.2, (a[1] + b[1]) / 2 - Math.sin(yaw) * x + Math.cos(yaw) * 1.2), L = gate ? [...R.filter(r => r.b < -7), { a: -6.9, b: -5.42, w: [-6.16] }, { a: 5.42, b: 6.9, w: [6.16] }, ...R.filter(r => r.a > 7)] : R;
      if (gate) { low(s, l, [...L.slice(0, L.length / 2), { a: -5.2, b: 5.2, w: [] }, ...L.slice(L.length / 2)], h, seed); portal(s, h(0)); } else low(s, l, L, h, seed);
      piers(s, l, F0, T0, R, J); for (const x of B) shaft(s, x, seed);
      if (near) { const e = [...R.slice(1).map((r, i) => (R[i].b + r.a) / 2)]; for (const x of e) s.at(x, F0, .13, () => s.stamp(K.pl)); for (const r of L) for (const x of r.w) s.at(x, 16.9, -.2, () => s.stamp(K.dr)); }
    } else {
      const y0 = [0, T0, T1, T2][k], y1 = [0, T1, T2, T3][k]; piers(s, l, y0, y1 + .5, R, HIGH); if (near) for (const r of R.slice(1)) s.at(r.a - (B[1] - B[0]) / 2 + HW, y1 - 3.6, .1, () => s.stamp(K.pl));
      for (const x of B) {
        if (k === 1) { s.paint(BACK); s.at(0, 0, -.4, () => { s.facade([x - D * 2, T0, 0], [x + D * 2, T0, 0], [x + D * 2, 84.3, 0], [x - D * 2, 84.3, 0], 2, 2, { w: GL / D / 2, h: .58, deep: .22, pane: dark(s, SASH), cut: [3, 2] }); if (near) { for (const y of [T0, 79.75]) for (const q of [-D, D]) { lit(s, x + q, GL, y + .21 * 4.55, y + .79 * 4.55, -.17, seed + Math.round((x + q) * 9), Math.round(y)); s.paint(S); s.box(x + q, y + .84, .07, GL + .12, .13, .14, 'b'); s.box(x + q, y - .4, .03, .86, .9, .06, 'b'); } } }); mullion(s, x, T0, 88.9); arches(s, x, 84.3, 89, seed); top(s, x, 89, T1, [[89.7, 92.5]], [[-1.18, .46], [0, .56], [1.18, .46]], [-.6, .6], K.w1, K.hd, 88.6, seed); }
        if (k === 2) { arches(s, x, T1, 99.6, seed); mullion(s, x, T1, T2); top(s, x, 99.6, T2, [[100.2, 105], [106, 108.6]], FOUR, [-D, D], K.w2, K.hd, 99.8, seed); }
        if (k === 3) mullion(s, x, T2, T3); if (k === 3) top(s, x, T2, T3, [[112.4, 114.9]], FOUR, [-D, D], K.w3, K.hd, T2, seed);
      }
    }
  });
}
/** The great arch of the entrance with its screen, the wreath and the figure above it. f = height of the pavement. */
function portal(s: Shape, f0: number) {
  const f = f0 + .02, H = 3.05, c = 9.75, near = !s.lod; s.paint(J); s.quad([-5.2, FOOT, 0], [5.2, FOOT, 0], [5.2, f, 0], [-5.2, f, 0]); s.arch(-5.2, 5.2, f, F0, 0, H, c, near ? 1.9 : 0, near ? 18 : 8);
  if (!near) { s.paint({ ...SASH, c: 0x8b8a80, win: [.7, .9, .1], glow: 1 }); s.pane(0, H, f, c, .02, [6, 5], 8); s.paint(S); s.box(0, 18.3, .2, 2.4, 2.4, .5, 'b'); return; }
  s.paint({ ...S, c: 0x8d8a82, rough: .9 }); s.quad([-H, f, 0], [H, f, 0], [H, f, -1.9], [-H, f, -1.9]); s.at(0, 0, -1.9, () => { const h = 2.35, q = 9.3; s.paint(DEEP); s.arch(-H, H, f, 13.4, 0, h, q, .35, 16); s.paint(HALL); s.pane(0, h, f, q, -.34, [6, 6], 16); s.paint(CROWN); archivolt(s, 0, h, h + .26, q, .16, 16); for (const e of [-1, 1]) for (let k = 0; k < 15; k++) s.box(e * (h + .13), f + .3 + k * .6, .06, .24, .34, .12, 'b');
    // stone tracery: upright rods, garlands between them, scrolls under the arch
    const wide = (y: number) => y < q ? h : Math.sqrt(Math.max(0, h * h - (y - q) ** 2)); s.paint(CROWN); for (let k = -3; k <= 3; k++) { const x = k * .59, y = q + Math.sqrt(h * h - x * x); s.box(x, f + 2.9, -.06, k % 3 ? .07 : .15, y - f - 2.9, .16, 'btu'); } for (let j = 0; j < 7; j++) { const y = f + 4 + j * 1.05; for (let k = -4; k < 4; k++) { const x = k * .59, w = wide(y + .15); if (Math.abs(x) > w || Math.abs(x + .59) > w) continue; const m = k % 2 ? 1 : -1; s.bar([x, y + (m > 0 ? .2 : 0), -.02], [x + .59, y + (m > 0 ? 0 : .2), -.02], .13, .1); } } for (const y of [9.2, 10, 10.7]) for (let k = -3; k <= 2; k++) { const x = (k + .5) * .59; if (Math.hypot(x, Math.max(0, y - q)) < h - .3) s.at(x, y, -.03, () => s.lathe([[.24, 0], [.24, .1], [.13, .1], [.13, 0]], 8, { soft: 50 }), 0, 1, Math.PI / 2); }
    // doors
    s.paint(BRONZE); s.box(0, f + 2.75, .1, h * 2, .3, .55, ''); s.box(0, f + 2.75, .4, 2.1, .42, .9, ''); for (const x of [-h + .1, -1.05, 1.05, h - .1]) s.box(x, f, .08, .18, 2.8, .4, 'bu'); s.at(0, f, .42, () => { s.lathe([[1.02, 0], [1.02, .28]], 14); s.paint({ ...HALL, glow: .8 }); s.lathe([[.98, .28], [.98, 2.75]], 14); s.paint(BRONZE); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU; s.box(Math.sin(a) * 1, 0, Math.cos(a) * 1, .09, 2.75, .09, 'tu'); } }); for (const e of [-1, 1]) { s.box(e * 1.66, f, .02, 1.06, .32, .1, 'bu'); s.box(e * 1.66, f + 1.15, .02, 1.06, .08, .1, 'b'); s.paint({ c: 0xc09a50, metal: .8, rough: .3 }); s.box(e * 1.3, f + .9, .14, .05, .7, .06, ''); s.paint(BRONZE); } });
  // coffers of the deep reveal, mouldings, hanging shafts
  s.paint(S); archivolt(s, 0, H, H + .42, c, .16, 20); for (const e of [-1, 1]) { s.box(e * (H + .21), f, .08, .42, c - f, .16, 'bu'); for (const y of [2.9, 5, 7.1]) { s.at(e * H, f + y, -.95, () => { s.box(0, 0, 0, 1.2, 1.7, .06, 'b'); s.paint(DEEP); s.box(0, .2, .03, .8, 1.3, .05, 'b'); s.paint(S); }, -e * Math.PI / 2); } s.paint(S); s.at(e * 4.15, 0, .02, () => s.lathe([[0, 8.3], [.22, 8.45], [.42, 8.9], [.32, 9], [.3, 15.6], [.42, 15.75], [.42, 16], [.3, 16.1], [.3, 17.4], [.42, 17.5], [.3, 17.9], [0, 18]], 10, { soft: 45 }), 0, 1); s.bar([e * 2.9, 14.3, .05], [e * 2.1, 13.6, .05], .2, .12); s.bar([e * 1.3, 14.3, .05], [e * 2.1, 13.6, .05], .2, .12); s.box(e * 2.1, 14.2, .08, 1.1, 3.2, .16, 'b'); }
  for (let k = 1; k < 8; k++) { const a = Math.PI * (k / 8); s.paint(S); s.at(Math.cos(a) * (H - .02), c + Math.sin(a) * (H - .02), -.95, () => s.box(0, -.05, 0, .72, .06, 1.2, ''), 0, 1, 0, a - Math.PI / 2); }
  // figure under a wreath with wings
  s.paint(CROWN); s.at(0, 13.55, .25, () => { s.lathe([[0, 0], [.2, .12], [.42, .6], [.62, .8], [.62, 1]], 9, { soft: 45 }); }); s.at(0, 14.5, .4, () => figure(s, 2.35)); s.paint(S); s.box(0, 14.4, .06, 1.7, 2.6, .12, 'b'); for (const e of [-1, 1]) { s.at(e * 1.05, 0, .1, () => s.lathe([[0, 13.7], [.3, 14], [.24, 14.2], [.24, 16.7], [.36, 16.8], [.36, 17.1], [0, 17.2]], 8, { soft: 45 })); }
  s.paint(CROWN); s.at(0, 18.9, .2, () => { s.lathe([[1.3, 0], [1.36, .16], [1.14, .34], [.92, .26], [.86, .12], [0, .12]], 20, { soft: 50 }); s.lathe([[.55, .1], [.5, .3], [.2, .42], [0, .42]], 5, { flat: true }); }, 0, 1, Math.PI / 2); for (let k = 0; k < 14; k++) { const a = k / 14 * TAU; s.at(Math.sin(a) * 1.13, 18.9 + Math.cos(a) * 1.13, .48, () => s.box(0, -.12, 0, .26, .24, .14, 'b')); } for (const e of [-1, 1]) for (let k = 0; k < 4; k++) s.bar([e * 1.1, 19.4 + k * .16, .3], [e * (1.95 - k * .16), 20.1 + k * .2, .22], .2, .16, [0, 0, 1], true);
}
/** The room on the roof with two eagles on each side. */
function lantern(s: Shape, ea: Shape) {
  const x = -.7, z = -15.9, w = 5.4, y0 = T3 - 1, near = !s.lod; s.at(x, 0, z, () => {
    for (let k = 0; k < 4; k++) s.at(0, 0, 0, () => s.at(0, 0, w, () => {
      s.paint(HIGH); if (near) punched(s, -w, w, y0, TP - 1.4, [-1.75, 0, 1.75].flatMap(q => [-.38, .38].map(e => ({ x: q + e, w: .42, a: 118.4, b: 122.6, d: .4, p: slit(s, k * 50 + Math.round((q + e) * 9), 92), cut: [1, 3] as P2 })))); else s.quad([-w, y0, 0], [w, y0, 0], [w, TP - 1.4, 0], [-w, TP - 1.4, 0]);
      for (const q of [-.88, .88]) { s.paint(CROWN); if (near) { s.at(q, 0, .16, () => s.lathe([[.26, y0], [.26, 122.4], [.36, 122.5], [.36, 122.7], [.3, 122.8], [.62, 123.4], [.62, 123.55], [0, 123.56]], 8, { soft: 40 })); } s.at(q * 1.12, 123.5, .55, () => s.stamp(ea), 0, .98); }
      s.paint(HIGH); for (const [q, d, t, o] of [[2.75, .9, TP - .5, .22], [3.8, 1, TP, .34], [4.85, 1.1, TP - .6, .2]]) for (const e of [-1, 1]) { s.box(e * q, y0, o / 2 - .1, d, t - y0, o + .2, 'bu'); if (near) { s.paint(CROWN); for (let i = 0; i < 6; i++) s.box(e * q, t - 3.6 + i * .6, o + .1, .34 - i % 2 * .1, .36, .2, 'b'); s.paint(HIGH); } }
    }), k * Math.PI / 2);
    s.paint(HIGH); s.box(0, TP - 2, 0, w * 2 - .4, .7, w * 2 - .4); s.paint(CROWN); s.box(0, TP - 1.4, 0, 4.4, 1.9, 4.4); s.box(0, TP + .5, 0, 3, .9, 3); if (near) for (let k = 0; k < 4; k++) s.at(0, 0, 0, () => { for (const q of [-1.5, -.5, .5, 1.5]) s.box(q, TP - 1.2, 2.25, .3, 2.1, .3, 'bu'); }, k * Math.PI / 2);
  }); pole(s, x, TP + 1.2, z, 13, .11, 0xcfcdc6); banner(s, x + .1, TP + 14, z, 3.4, 2, true);
}
export const telephone: Landmark = {
  name: 'Telephone Tower', x: 3326.15, z: -1860.75, yaw: 135.33, y: 7.8, r: 46, h: 141, near: 330, mid: 1900, land: 56,
  build(s) {
    const lod = s.lod, tops = [T0, T1, T2, T3], foot = [FOOT, T0 - .1, T1 - .1, T2 - .1];
    if (lod > 1) {
      for (let k = 0; k < 4; k++) { s.paint({ ...S, s: GRID, win: [k > 1 ? .36 : .5, k > 1 ? .7 : .58, .2, .3], glow: .5 }); s.prism(RINGS[k], k ? foot[k] : F0, tops[k] - (k ? 1.4 : 0), { top: false, uv: [2.5, 4.42] }); s.paint(S); if (!k) s.prism(RINGS[0], FOOT, F0, { top: false }); s.prism(RINGS[k], tops[k] - (k ? 1.5 : .1), tops[k] + .5); }
      s.at(-.7, 0, -15.9, () => { s.paint({ ...S, glow: .3 }); s.box(0, T3, 0, 10.8, TP - T3 - 1, 10.8); s.box(0, TP - 1, 0, 7.4, 1.6, 7.4); s.box(0, TP, 0, 3, 1.5, 3); }); return;
    }
    const K = { hd: head(s), w1: wound(s, 4.7), w2: s.part(p => { p.paint(CROWN); if (p.lod) p.box(0, 0, 0, .36, 10.9, .36, 'btu'); else p.lathe([[.2, 0], [.2, 4.9], [.29, 5.3], [.2, 5.8], [.18, 8.8], [.34, 9.2], [.2, 9.6], [.2, 10.9]], 5, { soft: 60 }); }), w3: s.part(p => { p.paint(CROWN); if (p.lod) p.box(0, 0, 0, .36, 4, .36, 'btu'); else p.lathe([[.19, 0], [.19, 1.9], [.3, 2.3], [.2, 2.6], [.2, 4]], 5, { soft: 60 }); }), pl: plume(s, 4.2), dr: drum(s) };
    const six = (l: number) => Array.from({ length: 6 }, (_, k) => (k - 2.5) * (l - 13.1) / 6), seven = [-3, -2, -1, 0, 1, 2, 3].map(k => k * 5.1), g = s.ground, L = Math.hypot(MR[0] - FR[0], MR[1] - FR[1]);
    face(s, FL, FR, 0, [-21.1, ...seven, 21.1], K, g, true); face(s, FR, MR, 0, [-L / 2 + 3.3, ...six(L), L / 2 - 3.3], K, g); face(s, NB, FL, 0, [-6.3, -.4, 6.1], K, g); face(s, MR, ME, 0, [-4.05, 3.3], K, g);
    for (let k = 1; k < 4; k++) {
      const r = RINGS[k], n = CUT[k].length, f = (i: number) => r[(i + r.length) % r.length]; face(s, f(n - 1), f(n), k, seven, K); face(s, f(n * 2 - 1), f(n * 2), k, six(L), K); face(s, f(-1), f(0), k, [-3, 2.9], K); face(s, f(n * 3 - 1), f(n * 3), k, [0], K);
      // the hollow corners
      s.paint(HIGH); for (let q = 0; q < 3; q++) for (let i = 0; i < n - 1; i++) { const a = r[q * n + i], b = r[q * n + i + 1]; s.quad([a[0], foot[k], a[1]], [b[0], foot[k], b[1]], [b[0], tops[k] + .5, b[1]], [a[0], tops[k] + .5, a[1]]); if (!lod) on(s, a, b, l => { if (l > 1.6) for (const u of [-l * .22, l * .22]) s.box(u, foot[k], .05, .4, tops[k] - foot[k] + .7, .1, 'bu'); }); }
    }
    // sides towards the court, plain with single windows
    { const c: P2[] = [ME, ...INNER, NB]; for (let i = 0; i < c.length - 1; i++) { const a = c[i], b = c[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.round(l / 3.9); s.paint(YARD); if (n < 2) { s.quad([a[0], FOOT, a[1]], [b[0], FOOT, b[1]], [b[0], T3, b[1]], [a[0], T3, a[1]]); continue; } s.quad([a[0], FOOT, a[1]], [b[0], FOOT, b[1]], [b[0], 8.8, b[1]], [a[0], 8.8, a[1]]); const court = (p: P2, y: number, q: P2, z: number, m: number) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]); s.paint({ ...YARD, s: GRID, win: [.34, .47, .2, .1], glow: lod ? .6 : 0 }); s.quad([p[0], y, p[1]], [q[0], y, q[1]], [q[0], z, q[1]], [p[0], z, p[1]], [0, 0, n, m]); if (!lod) on(s, p, q, () => { for (let u = 0; u < n; u++) for (let v = 0; v < m; v++) { const h = (z - y) / m, w = L / n, x = (u + .5) * w - L / 2, e = .165 * w, K = i * 40 + u, J = Math.round(y) + v; if (rnd(K, J) > LIT) continue; s.paint(lamp(K, J)); s.quad([x - e, y + (v + .27) * h, .05], [x + e, y + (v + .27) * h, .05], [x + e, y + (v + .73) * h, .05], [x - e, y + (v + .73) * h, .05]); } }); }, A = (k: number): P2 => i ? a : [ME[0], ME[1] + INSET[k]], B = (k: number): P2 => i < c.length - 2 ? b : [NB[0] + INSET[k], NB[1]]; court(a, 8.8, b, T1, 19); for (const k of [2, 3]) { const p = A(k), q = B(k), y = [T1, T2][k - 2], z = [T2, T3 + .5][k - 2]; court(p, y, q, z, k === 2 ? 4 : 1); } } }
    // ledges and the roof
    for (let k = 0; k < 4; k++) { s.paint(k < 3 ? { ...S, c: 0xa9a69d } : ROOF); s.flat(offset(RINGS[k], k < 3 ? 0 : -.3), k < 3 ? tops[k] : T3 - .8); } s.paint(HIGH); mould(s, RINGS[3], 0, [[0, T3 + .5], [-.45, T3 + .5], [-.45, T3 - .8]]); 
    // top of the corner blocks at the first step: merlons
    const street = [NB, FL, FR, MR, ME]; s.paint(S); mould(s, street, 0, lod ? [[0, 16.3], [.3, 16.6], [0, 17.1]] : [[0, 16.2], [.16, 16.25], [.16, 16.5], [.32, 16.6], [.32, 16.85], [0, 17]], false); if (!lod) { for (const path of [[NB, FL, [-3.5, 0]], [[3.5, 0], FR, MR, ME]] as P2[][]) mould(s, path, 0, [[.16, -1.1], [.16, .75], [0, .95]], false); for (const q of [-3.5, 3.5]) s.box(q, -1, .08, .02, 1.75, .16, 'bu'); }
    for (const [p, c, n] of [[NB, FL, FR], [FL, FR, MR], [FR, MR, ME]] as P2[][]) { const e = toward(c, p), f = toward(c, n), at = (a: number, b: number): P2 => [c[0] + e[0] * a + f[0] * b, c[1] + e[1] * a + f[1] * b]; for (const [a, b] of [[at(6.5, 0), at(0, 0)], [at(0, 0), at(0, 6.5)]]) on(s, a, b, l => { s.paint(CROWN); s.box(0, T0 - .1, -.25, l, .6, .5); if (!lod) for (let k = 0; k < 7; k++) { const x = (k - 3) * l / 7.4, h = k % 3 ? .9 : 1.5; s.box(x, T0 - 1.2, .02, .42, h + 1.2, .4, 'u'); } }); }
    lantern(s, eagle(s));
    if (!lod) { for (const q of [-1, 1]) { const a: V = [q * 7.7, 9.6, .1], b: V = [q * 7.9, 13.2, 2.3]; s.paint(STEEL); s.rod(a, b, .07, 6, .05); s.at(q * 7.9, 13, 2.2, () => banner(s, 0, 0, 0, 1.9, 1.3, false, 0xe4dfd0), -Math.PI / 2 + .5); s.box(q * 7.7, 9.3, .1, .3, .6, .2, 'b'); }
      s.paint({ c: 0x8e918f, s: SHEET, win: [1.5, 1.5], rough: .6, metal: .2 }); for (const [x, z, w, h, d] of [[15.8, -30, 5, 2.6, 8], [16.5, -14, 6, 2.2, 5], [-16, -10.5, 6, 2.4, 5]]) s.box(x, T3 - .8, z, w, h, d); }
    // low house in the court
    s.paint(YARD); s.box(-14.8, -1, -22.4, 15.2, 5.4, 7); 
  }
};
