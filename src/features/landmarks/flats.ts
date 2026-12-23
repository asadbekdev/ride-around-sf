/** A new apartment tower: two bars of flats joined in the middle, two open courts between them. The street front is a white skin folded into bays; the folds move sideways every three floors, and two dark glass slots cut it into three. Ends and backs are white panels and a chequer of brown, grey and charcoal.
 * Outline from OpenStreetMap; heights, courts, slots and roofs from the laser survey. */
import { ASHLAR, GRID, LAMP, LEAF, PANE, rnd, SHEET, type Landmark, type P2, type Paint, type Shape } from './kit';

/** Half the width; the front (valleys of the folds); the back of the front bar; the rear bar; the walls of the middle part. */
const W = 31.3, F = 24.5, FB = 3.8, RF = -4.6, RB = -26, MR = 10.2, ML = -11.2;
/** Street floor, a floor, floors that share one fold. */
const BASE = 5.3, FL = 2.9, G = 3, FLOORS = 15, REAR = 14, TOP = BASE + FL * FLOORS, BACK = BASE + FL * REAR, RIM = 1;
/** One bay: width, how far it stands out, where its ridge is. */
const SLOT = 1.8, PART = (W * 2 - SLOT * 2) / 3, BAY = PART / 5, OUT = .95, RIDGE = BAY * .64, SLIDE = [0, BAY - 1.3, .1, BAY - 1.2, 0];
const WHITE: Paint = { c: 0xcbd0d3, s: SHEET, win: [6, FL], rough: .5, glow: .05 }, EDGE: Paint = { c: 0xc6cbce, s: SHEET, win: [12, 12], rough: .55, glow: .05 }, FRAME: Paint = { c: 0x2b3034, rough: .4, metal: .4 }, SPANDREL: Paint = { c: 0x3c4449, rough: .35, metal: .3 }, DARK: Paint = { c: 0x4a4c50, s: SHEET, win: [1.3, 2.65], rough: .6, glow: .1 }, ROOF: Paint = { c: 0xa9a69e, rough: .95 }, METAL: Paint = { c: 0xb9bdbf, rough: .5, metal: .3 }, TIMBER: Paint = { c: 0x8a6a48, rough: .75 };
const glass = (k: number, sky = .5, glow = .34): Paint => ({ c: 0x39444a, s: PANE, win: [1, 1, sky, rnd(k, 3)], rough: .1, glow });
const CHEQUER = [0xbfc4c5, 0xbfc4c5, 0xaeb3b4, 0x969b9b, 0x7c705c, 0x6a5f4e, 0x8a7d66, 0x474b4d, 0x5b6062];

/** Draws f in the frame of a wall seen from outside: x from a to b, z out of it. */
const along = (s: Shape, a: P2, b: P2, f: (l: number) => void) => { const x = b[0] - a[0], z = b[1] - a[1]; s.at(a[0], 0, a[1], () => f(Math.hypot(x, z)), Math.atan2(-z, x)); };
const face = (s: Shape, x0: number, x1: number, y0: number, y1: number, z = 0, uv?: number[]) => { if (x1 - x0 > .005 && y1 - y0 > .005) s.quad([x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z], uv); };
/** White panels: two joints close together at every floor, none at the corners. */
const panels = (s: Shape, x0: number, x1: number, y0: number, y1: number, z = 0) => {
  if (s.lod) { face(s, x0, x1, y0, y1, z, [1 + x0, y0 - BASE, 1 + x1, y1 - BASE]); return; }
  for (let y = y0; y < y1 - .01;) { const k = (y - BASE) / FL, f = Math.floor(k + 1e-6), up = BASE + f * FL + (k - f > .1 - 1e-6 ? FL : FL * .1), t = Math.min(up, y1), at = y > y0 + .01 || Math.abs(k - f) < 1e-3; face(s, x0, x1, y, t, z, [1 + x0, at ? 0 : .5, 1 + x1, (at ? 0 : .5) + t - y]); y = t; }
};

/** The folded edge of a group of floors, seen from above: x and how far out. t runs from the north-east end of a part. */
const edge = (slide: number): P2[] => {
  const at = (t: number) => { const q = ((t - slide) % BAY + BAY) % BAY; return q < RIDGE ? q / RIDGE * OUT : (BAY - q) / (BAY - RIDGE) * OUT; }, ts = [0, PART];
  for (let k = -1; k < 6; k++) for (const t of [k * BAY + slide, k * BAY + slide + RIDGE]) if (t > .05 && t < PART - .05) ts.push(t);
  return ts.sort((a, b) => a - b).map(t => [t, at(t)]);
};
/** Side of a fold with the windows of three floors, one above the other: l wide, from y0 up, glass between a and b, in `panes` parts. */
function windows(s: Shape, l: number, y0: number, y1: number, a: number, b: number, panes: number, seed: number) {
  const lo = y0 + .32, hi = y1 - (y1 > TOP ? RIM + .3 : .34), d = -.14; s.paint(WHITE); panels(s, 0, a, y0, y1); panels(s, b, l, y0, y1); s.paint(EDGE); face(s, a, b, y0, lo); face(s, a, b, hi, y1);
  if (s.lod) { for (let k = 0; k < G; k++) { const y = lo + (hi - lo) * k / G, h = (hi - lo) / G; s.paint(glass(seed + k)); face(s, a, b, y, y + h * .87, 0, [0, 0, 1, 1]); s.paint(SPANDREL); face(s, a, b, y + h * .87, y + h); } return; }
  s.paint({ ...EDGE, ao: .8 }); s.quad([a, lo, 0], [a, lo, d], [a, hi, d], [a, hi, 0]); s.quad([b, lo, d], [b, lo, 0], [b, hi, 0], [b, hi, d]); s.quad([a, lo, 0], [b, lo, 0], [b, lo, d], [a, lo, d]); s.quad([a, hi, d], [b, hi, d], [b, hi, 0], [a, hi, 0]);
  for (let k = 0; k < G; k++) {
    const y = k ? y0 + FL * k + .12 : lo, top = k === G - 1 ? hi : y0 + FL * (k + 1) - .24, w = (b - a) / panes, m = (a + b) / 2, h = top - y;
    for (let i = 0; i < panes; i++) { s.paint(glass(seed + k)); face(s, a + w * i, a + w * (i + 1), y, top, d, [i / panes, 0, (i + 1) / panes, 1]); if (i) { s.paint(FRAME); s.box(a + w * i, y, d + .015, .045, h, .03, 'ubt'); } }
    const q = rnd(seed + k, 21); if (q < .32) { const part = panes > 1 && q > .2, low = top - h * [.2, .38, .97, .55][Math.floor(q * 40) % 4]; s.paint({ c: q < .12 ? 0x7f888d : 0x949c9f, rough: .35, glow: .16 }); face(s, a, part ? m : b, low, top, d + .008); }      // blinds, some of them down
    s.paint(FRAME); for (const x of [a + .025, b - .025]) s.box(x, y, d + .02, .05, h, .04, 'ubt'); s.box(m, y, d + .02, b - a, .05, .04, 'lrb'); s.box(m, top - .05, d + .02, b - a, .05, .04, 'lrbt');
    if (panes > 1 && rnd(seed, k + 5) < .3) { s.box(m, y + h * .36, d + .02, b - a, .05, .04, 'lrb'); s.box(m, y + h * .62, d + .02, b - a, .05, .04, 'lrb'); }      // a sash that opens
    if (k < G - 1) { s.paint(SPANDREL); face(s, a, b, top, top + .36, d + .02); }
  }
}
/** A third of the front. x0 = its north-east end. */
function part(s: Shape, x0: number, seed: number) {
  if (s.lod > 1) { s.paint({ c: 0xc9cdce, s: GRID, win: [.4, .74, .3, rnd(seed, 1)], rough: .5, glow: .5 }); face(s, x0, x0 + PART, BASE, TOP, F + .5, [0, 0, 5, FLOORS]); s.paint(EDGE); face(s, x0, x0 + PART, TOP, TOP + RIM, F + .5); return; }
  for (let g = 0; g < FLOORS / G; g++) {
    const y0 = BASE + FL * G * g, last = g === FLOORS / G - 1, y1 = y0 + FL * G + (last ? RIM : 0), e = edge(SLIDE[g]), p = e.map(q => [x0 + q[0], F + q[1]] as P2);
    for (let k = 0; k < p.length - 1; k++) { const rise = e[k + 1][1] > e[k][1], id = seed + g * 61 + k * 7; along(s, p[k], p[k + 1], l => { if (rise && l > 1.1) windows(s, l, y0, y1, .3, l - .3, l > 1.9 ? 2 : 1, id); else if (!rise && l > 1.5 && rnd(id, 8) < .66) windows(s, l, y0, y1, .62, 1.34, 1, id); else { s.paint(WHITE); panels(s, 0, l, y0, y1); } }); }
    // sides, and the ledges where one fold does not cover the next
    const a = p[0], b = p[p.length - 1], back = F - 1.5; s.paint(WHITE); along(s, [a[0], back], a, l => panels(s, 0, l, y0, y1)); along(s, b, [b[0], back], l => panels(s, 0, l, y0, y1));
    const lid: P2[] = [...p, [b[0], F - .25], [a[0], F - .25]]; s.paint({ ...EDGE, ao: .85 }); s.flat(g ? lid : [...p, [b[0], F - 1.2], [a[0], F - 1.2]], y0, false); s.paint(EDGE); s.flat(lid, y1);
    if (last) along(s, [b[0], F - .25], [a[0], F - .25], l => face(s, 0, l, TOP, y1));
  }
}
/** Tall dark glass with a band at every floor. */
function curtain(s: Shape, l: number, y0: number, floors: number, seed: number, w = 1.5) {
  const n = Math.max(1, Math.round(l / w)); if (s.lod) { s.paint({ ...SPANDREL, s: GRID, win: [.94, .8, .4, rnd(seed, 2)], glow: .45 }); face(s, 0, l, y0, y0 + floors * FL, 0, [0, 0, n, floors]); return; }
  for (let k = 0; k < floors; k++) { const y = y0 + k * FL; s.paint(SPANDREL); face(s, 0, l, y, y + .5); for (let i = 0; i < n; i++) { s.paint(glass(seed + k * 31 + i, .36, .42)); face(s, l * i / n, l * (i + 1) / n, y + .5, y + FL, -.03, [0, 0, 1, 1]); } s.paint(FRAME); s.box(l / 2, y + .47, 0, l, .06, .08, 'lrb'); s.box(l / 2, y + FL - .03, 0, l, .06, .08, 'lrb'); }
  s.paint(FRAME); for (let i = 1; i < n; i++) s.box(l * i / n, y0, 0, .07, floors * FL, .1, 'ubt');
}
/** Panels of many colours with windows between them. open = share of windows. */
function chequer(s: Shape, x0: number, x1: number, y0: number, floors: number, seed: number, open: number) {
  const l = x1 - x0;
  if (s.lod > 1) { s.paint({ c: 0xa3a5a3, s: GRID, win: [.5, .62, .3, rnd(seed, 2)], glow: .5 }); face(s, x0, x1, y0, y0 + floors * FL, 0, [0, 0, Math.round(l / 2.6), floors]); return; }
  if (s.lod) { const n = Math.max(1, Math.round(l / 3.6)), m = Math.ceil(floors / 2), h = floors / m; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { s.paint({ c: CHEQUER[Math.floor(rnd(seed + i * 13, j) * 6.9)], s: GRID, win: [open * 1.25, .62, .3, rnd(seed + i, j)], glow: .5 }); face(s, x0 + l * i / n, x0 + l * (i + 1) / n, y0 + j * h * FL, y0 + (j + 1) * h * FL, 0, [0, 0, 2, h]); } return; }
  const n = Math.max(2, Math.round(l / 1.04)), u = l / n;
  for (let j = 0; j < floors; j++) for (let i = 0; i < n; i++) {
    const y = y0 + j * FL, x = x0 + i * u, k = seed + i * 17 + j * 101;
    if (rnd(i + seed, j * 3 + 1) < open) {      // a window as high as the room
      const a = y + .42, b = y + FL - .42; s.paint(SPANDREL); face(s, x, x + u, y, a); face(s, x, x + u, b, y + FL); s.paint(glass(k)); face(s, x, x + u, a, b, -.1, [0, 0, 1, 1]);
      s.paint(FRAME); s.quad([x, a, 0], [x, a, -.1], [x, b, -.1], [x, b, 0]); s.quad([x + u, a, -.1], [x + u, a, 0], [x + u, b, 0], [x + u, b, -.1]); s.quad([x, a, 0], [x + u, a, 0], [x + u, a, -.1], [x, a, -.1]); s.box(x + u / 2, a + (b - a) * .28, -.08, u, .05, .05, 'lrb'); continue;
    }
    const m = rnd(k, 4) < .6 ? 1 : 2; for (let h = 0; h < m; h++) { s.paint({ ...EDGE, c: CHEQUER[Math.floor(rnd(k, h + 9) * CHEQUER.length)] }); face(s, x + .008, x + u - .008, y + h * FL / m + .008, y + (h + 1) * FL / m - .008); }
  }
  s.paint({ c: 0x8b8f91, rough: .8 }); face(s, x0, x1, y0, y0 + floors * FL, -.012);
}
/** The end of a bar: white panels, then the chequer. turn: seen from the north-east. */
function end(s: Shape, a: P2, b: P2, plain: number, floors: number, seed: number, turn: boolean) {
  along(s, a, b, l => { const cut = turn ? l - plain : plain, y1 = BASE + floors * FL; s.paint(DARK); face(s, 0, l, -1, BASE); s.paint({ ...WHITE, win: [2.45, FL] }); if (turn) face(s, cut, l, BASE, y1, 0, [0, 0, plain, floors * FL]); else face(s, 0, cut, BASE, y1, 0, [0, 0, plain, floors * FL]); turn ? chequer(s, 0, cut, BASE, floors, seed, .22) : chequer(s, cut, l, BASE, floors, seed, .22); s.paint(EDGE); face(s, 0, l, y1, y1 + RIM); });
}
/** Roof of a bar with its rim. */
function lid(s: Shape, x0: number, x1: number, z0: number, z1: number, y: number) {
  s.paint(ROOF); s.flat([[x0, z1], [x1, z1], [x1, z0], [x0, z0]], y); if (s.lod > 1) return; const t = .25; s.paint(EDGE);
  for (const [a, b] of [[[x0, z0], [x1, z0]], [[x1, z1], [x0, z1]], [[x1, z0], [x1, z1]], [[x0, z1], [x0, z0]]] as [P2, P2][]) along(s, b, a, l => { face(s, 0, l, y, y + RIM, -t); s.quad([0, y + RIM, -t], [l, y + RIM, -t], [l, y + RIM, 0], [0, y + RIM, 0]); });
}
/** The street floor: garage at the north-east end, the lobby in the middle, glass between dark fins at the other end. */
function street(s: Shape) {
  const z = F - 1.2, y = -1;
  if (s.lod > 1) { s.paint({ ...DARK, s: GRID, win: [.6, .6, .1, .3], glow: .5 }); face(s, -W, W, y, BASE, z, [0, 0, 14, 1]); return; }
  const wall = (x0: number, x1: number, y0 = y, y1 = BASE) => { s.paint(DARK); face(s, x0, x1, y0, y1, z); }, door = (x: number, w = 1) => { const g = s.ground(x, z + .6); s.paint({ c: 0x5d6064, rough: .5, metal: .2 }); s.box(x, g, z + .03, w, 2.2, .06, 'bu'); s.paint(METAL); s.box(x + w * .36, g + 1, z + .08, .04, .3, .05, 'b'); };
  const shop = (x0: number, x1: number, n: number, seed: number, lobby = false) => { const g = s.ground((x0 + x1) / 2, z + .6), t = 4.6; wall(x0, x1, t); wall(x0, x1, y, g + .25); for (let k = 0; k < n; k++) { const a = x0 + (x1 - x0) * k / n, b = x0 + (x1 - x0) * (k + 1) / n; s.paint(lobby ? { c: 0x322e2a, s: LAMP, glow: 1, rough: .15 } : glass(seed + k, .22, .8)); face(s, a, b, g + .25, 3, z - .12, [0, 0, 1, 1]); s.paint(glass(seed + k + 50, .3, .5)); face(s, a, b, 3, t, z - .12, [0, 0, 1, 1]); if (s.lod) continue; s.paint(FRAME); s.box(a, g + .25, z - .06, .08, t - g - .25, .14, 'ubt'); s.box((a + b) / 2, 2.96, z - .06, b - a, .08, .12, 'lrb'); } };
  // garage
  const g0 = -W + .7, g1 = -W + 10.2, deep = 5, h = 4.5, r = -W + 5.9; wall(-W, g0); wall(g0, g1, h); const floor = s.ground((g0 + g1) / 2, z);
  s.paint({ ...DARK, ao: .7 }); s.quad([g0, y, z], [g0, y, z - deep], [g0, h, z - deep], [g0, h, z]); s.quad([g1, y, z - deep], [g1, y, z], [g1, h, z], [g1, h, z - deep]); face(s, r, g1, y, h, z - deep); s.paint({ c: 0x77787a, rough: .95 }); s.quad([g0, floor + .02, z], [g1, floor + .02, z], [g1, floor + .02, z - deep], [g0, floor + .02, z - deep]); s.paint({ c: 0xd8d8d2, rough: .9, glow: .5 }); s.quad([g0, h, z - deep], [g1, h, z - deep], [g1, h, z], [g0, h, z]);
  s.paint({ c: 0xb4b7b8, s: ASHLAR, win: [12, .22], rough: .5, metal: .2 }); face(s, g0, r, floor, h, z - deep, [1, .1, r - g0 + 1, h - floor + .1]); if (!s.lod) { s.paint({ c: 0xfff0d8, s: LAMP, glow: .7 }); for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) s.box(g0 + 1.6 + i * 3.1, h - .03, z - 1.3 - j * 2.2, .9, .025, .32, 't'); s.paint({ c: 0x5d6064, rough: .5 }); s.box(g1 - 1.7, floor, z - deep + .03, 1, 2.2, .06, 'bu'); }
  // dark panels with doors, the lobby, a row of fins with glass between them
  wall(g1, -9.6); if (!s.lod) { door(-19.2, 1.8); door(-15.6); door(-12); } shop(-9.6, 1.6, 6, 40, true); wall(1.6, 4.2); if (!s.lod) door(2.9); shop(4.2, 27.6, 12, 70); wall(27.6, W); if (!s.lod) { door(28.8); door(30.2); }
  s.paint(DARK); for (let k = 0; k <= 6; k++) { const x = 4.2 + 3.9 * k; if (s.lod) { face(s, x - .22, x + .22, y, BASE, F + .1); continue; } s.box(x, y, F - .55, .44, BASE - y, 1.3, 'ubt'); if (k < 6 && k % 2 === 0) { s.paint(EDGE); s.box(x + 1.95, 2.95, F - .45, 3, .16, 1.5, 'b'); s.paint(DARK); } }
  if (!s.lod) { s.paint(EDGE); s.box(-4, 3.05, F - .4, 5, .18, 1.6, 'b'); s.paint({ c: 0xffe2b4, s: LAMP, glow: .5 }); for (let k = 0; k < 9; k++) s.box(-28 + k * 7, BASE - .03, F - .5, .22, .025, .22, 't'); }
}
/** What stands on the roofs: lifts and machines behind a screen, a terrace with a timber roof and plants. */
function roofs(s: Shape) {
  const tower = (x0: number, x1: number, z0: number, z1: number, y0: number, y1: number, c = 0xc4c8c9) => { s.paint(s.lod > 1 ? { c } : { c, s: ASHLAR, win: [1.2, 6], rough: .5, metal: .2 }); s.prism([[x0, z1], [x1, z1], [x1, z0], [x0, z0]], y0, y1); };
  lid(s, -W, W, FB, F - .25, TOP); lid(s, -W, W, RB, RF, BACK); s.paint(ROOF); s.flat([[ML, FB], [MR, FB], [MR, RF], [ML, RF]], TOP);
  tower(-12.4, 10.4, 5.2, 19.8, TOP, TOP + 4.2); tower(ML + 1, 6.5, -21, 5.2, BACK, TOP + 3.4, 0xb3b8ba); if (s.lod > 1) return;
  s.paint(METAL); for (const [x, z, w, d, h] of [[-22, 12, 3.2, 2.2, 1.7], [-26.5, 9, 1.8, 1.8, 1.2], [17, 14, 3.4, 2.2, 1.8], [22, 8, 2, 2, 1.3], [26.5, 13, 1.6, 1.6, 1.1]]) s.box(x, TOP + .2, z, w, h, d); for (const [x, z, w, d, h] of [[14, -10, 3, 2.2, 1.7], [20, -19, 2.4, 2.4, 1.5], [26, -9, 1.7, 1.7, 1.2]]) s.box(x, BACK + .2, z, w, h, d);
  // terrace
  const y = BACK + .12; s.paint({ ...TIMBER, s: ASHLAR, win: [12, .14] }); s.quad([-30.4, y, -6], [-13.5, y, -6], [-13.5, y, -24.6], [-30.4, y, -24.6]); s.paint({ c: 0x4b4238, rough: .7 }); for (const x of [-27, -21.5, -16]) for (const z of [-9, -14.5]) s.box(x, y, z, .16, 2.9, .16, 'ut'); for (const z of [-9, -14.5]) s.box(-21.5, y + 2.9, z, 12.4, .22, .14); if (s.lod) return;
  s.paint(TIMBER); for (let k = 0; k < 22; k++) s.box(-27.4 + k * .56, y + 3.12, -11.75, .06, .14, 6.6); for (const [x, z, w, d] of [[-29.4, -15, 1.1, 14], [-22, -23.6, 12, 1.1], [-21.5, -17.2, 6, .8]]) { s.paint({ c: 0xc9c5bb, rough: .8 }); s.box(x, y, z, w, .6, d); s.paint({ c: 0x4e6a3a, s: LEAF }); const n = Math.round(Math.max(w, d) / 1.1); for (let k = 0; k < n; k++) { const t = (k + .5) / n - .5, q = .8 + .5 * rnd(k, x | 0); s.at(w > d ? x + w * t : x, y + .55, w > d ? z : z + d * t, () => s.lathe([[.42, 0], [.5, .3 * q], [.36, .7 * q], [0, .95 * q]], 6, { soft: 80 }), k); } }
  s.paint(TIMBER); for (const [x, z] of [[-24, -11.5], [-19, -11.5]]) { s.box(x, y, z, 2, .42, .6); s.box(x, y + .7, z - 1.3, 1.3, .06, .8, ''); }
}

export const flats: Landmark = {
  name: 'Apartment Tower', x: 3562.15, z: -1090.55, yaw: -134.9, y: 4.2, r: 42, h: 54, near: 260, mid: 1300, land: 45,
  build(s) {
    const n = s.lod; for (let k = 0; k < 3; k++) part(s, -W + k * (PART + SLOT), 100 + k * 1000); street(s);
    for (let k = 0; k < 2; k++) { const x = -W + PART + k * (PART + SLOT); along(s, [x, F - 1.4], [x + SLOT, F - 1.4], l => { curtain(s, l, BASE, FLOORS, 500 + k * 99, .9); s.paint(EDGE); face(s, 0, l, TOP, TOP + RIM); }); s.paint({ ...EDGE, ao: .7 }); if (n < 2) s.flat([[x, F - .1], [x + SLOT, F - .1], [x + SLOT, F - 1.4], [x, F - 1.4]], BASE, false); }
    // ends of the front bar and of the rear bar
    end(s, [W, F], [W, FB], 14.2, FLOORS, 11, false); end(s, [W, RF], [W, RB], 13.6, REAR, 23, true); end(s, [-W, FB], [-W, F], 14.2, FLOORS, 37, true); end(s, [-W, RB], [-W, RF], 13.6, REAR, 41, false);
    // the courts: backs of the front bar, fronts of the rear bar, the glass sides of the middle part; and the back towards the alley
    const wall = (a: P2, b: P2, floors: number, seed: number, open: number, foot = BASE) => along(s, a, b, l => { chequer(s, 0, l, foot, floors, seed, open); s.paint(EDGE); face(s, 0, l, foot + floors * FL, foot + floors * FL + RIM); });
    wall([W, FB], [MR, FB], FLOORS, 53, .42); wall([ML, FB], [-W, FB], FLOORS, 59, .42); wall([MR, RF], [W, RF], REAR, 61, .55); wall([-W, RF], [ML, RF], REAR, 67, .55); wall([W, RB], [-W, RB], REAR, 71, .4); s.paint(DARK); along(s, [W, RB], [-W, RB], l => face(s, 0, l, -1, BASE));
    for (const [a, b, q] of [[[MR, FB], [MR, RF], 81], [[ML, RF], [ML, FB], 87]] as [P2, P2, number][]) along(s, a, b, l => { curtain(s, l, BASE, FLOORS, q); s.paint(EDGE); face(s, 0, l, TOP, TOP + RIM); });
    // gardens on the roof of the street floor, closed towards the neighbours
    for (const [x0, x1, x] of [[MR, W, W], [-W, ML, -W]]) { s.paint({ c: 0xb7b2a6, rough: .9 }); s.flat([[x0, FB], [x1, FB], [x1, RF], [x0, RF]], BASE); s.paint(DARK); along(s, x > 0 ? [x, FB] : [x, RF], x > 0 ? [x, RF] : [x, FB], l => { face(s, 0, l, -1, BASE + 1.1); s.quad([l, BASE, -.05], [0, BASE, -.05], [0, BASE + 1.1, -.05], [l, BASE + 1.1, -.05]); }); if (n) continue; s.paint({ c: 0x557240, s: LEAF }); for (let k = 0; k < 9; k++) { const q = .8 + .7 * rnd(k, 5); s.at(x0 + (x1 - x0) * (k + .5) / 9, BASE, k % 2 ? FB - 1.3 : RF + 1.3, () => s.lathe([[.5, 0], [.75, .5 * q], [.5, 1.1 * q], [0, 1.5 * q]], 7, { soft: 80 }), k); } }
    roofs(s);
  },
};
