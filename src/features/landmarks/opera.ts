/** The War Memorial on Van Ness Avenue (1932): the Opera House, its near twin the Veterans Building, and the Memorial Court between them.
 *  Both buildings are drawn by twin(). Heights from the laser survey: cornice 19.5 m, roof 29 m, the stage tower 46 m; plan 70 x 86 m. */
import { ASHLAR, CARVE, GRID, LAMP, LEAF, PANE, rnd, WATER, rect, ring, TAU, type Landmark, type P2, type Paint, type Shape, type V } from './kit'; import { bush, cornice, flag, mould, offset, pole, rail } from './parts';
const S: Paint = { c: 0xc9c5b8, rough: .88, glow: .25 }, J: Paint = { ...S, s: ASHLAR, win: [1.4, .62] }, RUST: Paint = { ...S, s: ASHLAR, win: [1.5, .62], c: 0xc2beb1 }, BACK: Paint = { ...RUST, ao: .55 }, CARVED: Paint = { ...S, s: CARVE, c: 0xcdc9bc };
/** The wall behind the columns is lit up at night. */ const HALL: Paint = { ...S, s: ASHLAR, win: [1.4, .62], glow: .55, ao: .84 };
const GLASS: Paint = { c: 0x3a3a38, s: GRID, win: [.9, .93, .12, .1], glow: .75 }, DOOR: Paint = { c: 0x4a3a26, s: GRID, win: [.86, .92, .1, .4], glow: 1.4, metal: .3, rough: .5 }, BRONZE: Paint = { c: 0x3c4a43, rough: .6, metal: .4 }, LIGHT: Paint = { c: 0xffe3b8, s: LAMP, glow: .36 };
/** Glass with the lamps on behind it: dark by day, warm at night. */ export const WARM: Paint = { c: 0x6e5236, s: LAMP, rough: .14, glow: 1, ao: .22 };
export const IRON: Paint = { c: 0x24364d, rough: .5, metal: .25 }, GILT: Paint = { c: 0xc99c43, rough: .36, metal: .75, glow: .25 };

/** Draws f in front of the stretch of wall from a to b (seen from outside: left to right): x along it from its middle, z out of it. */
export const on = (s: Shape, a: P2, b: P2, f: (l: number) => void) => { s.at((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2, () => f(Math.hypot(b[0] - a[0], b[1] - a[1])), Math.atan2(a[1] - b[1], b[0] - a[0])); };
/** The other half of an outline, mirrored; h runs from the front to the back on the right. */
export const sym = (h: P2[]): P2[] => [...h.map(p => [-p[0], p[1]] as P2).reverse(), ...h];
/** Moulding round the head of an arch, standing out of the wall by o. */
export function archivolt(s: Shape, cx: number, r0: number, r1: number, spring: number, o: number, n = 12) {
  const p = (k: number, r: number, z: number): V => { const a = Math.PI * (1 - k / n); return [cx + Math.cos(a) * r, spring + Math.sin(a) * r, z]; };
  for (let k = 0; k < n; k++) { s.quad(p(k, r0, o), p(k + 1, r0, o), p(k + 1, r1, o), p(k, r1, o)); s.quad(p(k, r1, o), p(k + 1, r1, o), p(k + 1, r1, 0), p(k, r1, 0)); s.quad(p(k, r0, 0), p(k + 1, r0, 0), p(k + 1, r0, o), p(k, r0, o)); }
}
/** Little blocks under a cornice, along an outline. */
export function dentils(s: Shape, r: P2[], y: number, w: number, h: number, o: number, step: number, closed = true) {
  for (let k = 0; k < r.length - (closed ? 0 : 1); k++) on(s, r[k], r[(k + 1) % r.length], l => { const n = Math.floor(l / step); for (let i = 0; i < n; i++) { const x = (i + .5 - n / 2) * step; s.quad([x - w / 2, y, o], [x + w / 2, y, o], [x + w / 2, y + h, o], [x - w / 2, y + h, o]); s.quad([x - w / 2, y, 0], [x + w / 2, y, 0], [x + w / 2, y, o], [x - w / 2, y, o]); s.quad([x - w / 2, y, 0], [x - w / 2, y, o], [x - w / 2, y + h, o], [x - w / 2, y + h, 0]); s.quad([x + w / 2, y, o], [x + w / 2, y, 0], [x + w / 2, y + h, 0], [x + w / 2, y + h, o]); } });
}
/** Sheet-metal roof: four slopes from the rectangle x0..x1, z0..z1 at y up to X0..X1, Z0..Z1 at Y, with standing seams, and a flat top. */
export function hip(s: Shape, [x0, x1, z0, z1, y]: number[], [X0, X1, Z0, Z1, Y]: number[], p: Paint, seam = 1.05, flat: Paint = { c: 0x7f7d75, rough: .95 }) {
  const a: V[] = [[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], b: V[] = [[X0, Y, Z1], [X1, Y, Z1], [X1, Y, Z0], [X0, Y, Z0]];
  for (let k = 0; k < 4; k++) {
    const j = (k + 1) % 4, l = Math.hypot(a[j][0] - a[k][0], a[j][2] - a[k][2]), e = [(a[j][0] - a[k][0]) / l, (a[j][2] - a[k][2]) / l], along = (q: V) => (q[0] - a[k][0]) * e[0] + (q[2] - a[k][2]) * e[1], d = along(b[k]), c = along(b[j]), n: V = [b[k][0] - a[k][0] - e[0] * d, Y - y, b[k][2] - a[k][2] - e[1] * d];
    if (Math.hypot(n[0], n[2]) < .02 && Math.abs(n[1]) < .02) continue; s.paint(s.lod === 1 ? { ...p, s: ASHLAR, win: [seam, 12.5] } : p); s.quad(a[k], a[j], b[j], b[k]); if (s.lod) continue;
    s.paint({ ...p, ao: .82 }); for (let i = 1, m = Math.round(l / seam); i < m; i++) { const u = i / m * l, t = u < d ? u / d : u > c ? (l - u) / (l - c) : 1; if (t < .06) continue; const f: V = [a[k][0] + e[0] * u, y, a[k][2] + e[1] * u]; s.bar(f, [f[0] + n[0] * t, y + n[1] * t, f[2] + n[2] * t], .07, .16, [-n[0], Math.hypot(n[0], n[2]), -n[2]]); }
  }
  s.paint(flat); s.flat([[X0, Z1], [X1, Z1], [X1, Z0], [X0, Z0]], Y); if (!s.lod) { s.paint({ ...p, c: 0xa9aaa4 }); mould(s, [[X0, Z1], [X1, Z1], [X1, Z0], [X0, Z0]], Y - .12, [[0, 0], [.16, .02], [.16, .3], [-.25, .32]]); for (let k = 0; k < 4; k++) s.bar(a[k], b[k], .2, .22); }
}
/** Lantern as tall as h, hanging or standing: y is its foot. */
export function lantern(s: Shape, x: number, y: number, z: number, h: number, iron = BRONZE) {
  if (s.lod) { s.paint(LIGHT); s.box(x, y + h * .25, z, h * .3, h * .4, h * .3, 'tu'); return; }
  s.at(x, y, z, () => { s.paint(iron); s.lathe([[0, 0], [h * .07, h * .06], [h * .05, h * .1], [h * .16, h * .22]], 6, { flat: true }); s.lathe([[h * .29, h * .66], [h * .31, h * .7], [h * .15, h * .8], [h * .12, h * .88], [h * .04, h * .92], [0, h]], 6, { flat: true }); s.at(0, 0, 0, () => s.lathe([[0, 0], [h * .29, 0]], 6, { flat: true }), 0, 1, 0); for (let k = 0; k < 6; k++) { const a = k / 6 * TAU, q = Math.sin(a), c = Math.cos(a); s.bar([q * h * .165, h * .2, c * h * .165], [q * h * .27, h * .68, c * h * .27], h * .035); } s.paint(LIGHT); s.lathe([[h * .15, h * .22], [h * .25, h * .66]], 6, { flat: true }); });
}
interface Arch { c: number; half: number; sill: number; spring: number; deep: number; pane?: Paint; uv?: P2; ao?: number }
/** A wall from x0 to x1 and y0 to y1 with arches cut in, each with its own pane at the back. */
export function arcade(s: Shape, x0: number, x1: number, y0: number, y1: number, A: Arch[]) {
  const p = s.paintNow, n = s.lod ? 5 : 12; A.forEach((a, k) => { const l = k ? (A[k - 1].c + a.c) / 2 : x0, r = k < A.length - 1 ? (a.c + A[k + 1].c) / 2 : x1; s.paint(p); if (a.sill > y0) s.quad([l, y0, 0], [r, y0, 0], [r, a.sill, 0], [l, a.sill, 0]); s.arch(l, r, a.sill, y1, a.c, a.half, a.spring, a.deep, n); s.quad([a.c - a.half, a.sill, 0], [a.c + a.half, a.sill, 0], [a.c + a.half, a.sill, -a.deep], [a.c - a.half, a.sill, -a.deep]); s.paint(a.pane ?? { ...p, ao: a.ao ?? .7 }); s.pane(a.c, a.half, a.sill, a.spring, -a.deep, a.uv ?? [a.half * 2, a.spring - a.sill + a.half], n); }); s.paint(p);
}
/** Glazing bars just before the glass of an arch: nx by ny fields. */
export function bars(s: Shape, c: number, half: number, y0: number, spring: number, z: number, nx: number, ny: number, t = .05) {
  if (s.lod) return; const h = spring + half - y0, reach = (d: number) => Math.sqrt(Math.max(0, half * half - d * d));
  for (let i = 1; i < nx; i++) { const x = (i / nx * 2 - 1) * half, y = spring + reach(x); s.quad([c + x - t / 2, y0, z], [c + x + t / 2, y0, z], [c + x + t / 2, y, z], [c + x - t / 2, y, z]); }
  for (let j = 1; j < ny; j++) { const y = y0 + j / ny * h, w = y < spring ? half : reach(y - spring); s.quad([c - w, y - t / 2, z + .005], [c + w, y - t / 2, z + .005], [c + w, y + t / 2, z + .005], [c - w, y + t / 2, z + .005]); }
}
/** A square window or door set into the present wall: middle x, width, foot, head. */
export function light(s: Shape, x: number, w: number, y0: number, y1: number, deep: number, pane: Paint, cut: P2) {
  const p = s.paintNow, a = x - w / 2, b = x + w / 2; s.paint(pane.s === LAMP ? pane : { ...pane, s: PANE, win: [pane.win![0], pane.win![1], pane.win![2] ?? 0, rnd(Math.round(x * 13) + s.n, Math.round(y0 * 7))] }); s.quad([a, y0, .02], [b, y0, .02], [b, y1, .02], [a, y1, .02], [0, 0, cut[0], cut[1]]); s.paint(p); if (s.lod || deep <= 0) return;
  // the frame stands out instead of the glass standing in: the wall stays whole
  for (const q of [-1, 1]) s.box(x + q * (w / 2 + .11), y0, deep / 2, .22, y1 - y0, deep, 'bu'); s.box(x, y1, deep / 2, w + .56, .24, deep * 1.25, 'b'); s.box(x, y0 - .2, deep / 2, w + .56, .2, deep * 1.4, 'b');
}
/** Raised courses of blocks between the arches, wedge stones round them; b = length of a block (0: whole courses). */
function blocks(s: Shape, x0: number, x1: number, y0: number, y1: number, A: Arch[], b: number, o = .075) {
  if (s.lod) return; const h = (y1 - y0) / Math.round((y1 - y0) / .62), gap = .055, ro = .78;
  for (let k = 0; k * h < y1 - y0 - .01; k++) {
    const u = y0 + k * h + gap / 2, v = u + h - gap, m = (u + v) / 2, e: number[] = [x0]; for (const a of A) { if (v < a.sill || m > a.spring + a.half + ro) continue; const w = m < a.spring ? a.half : Math.sqrt(Math.max(0, (a.half + ro) ** 2 - (m - a.spring) ** 2)) + .03; e.push(a.c - w, a.c + w); } e.push(x1);
    for (let i = 0; i < e.length; i += 2) { const l = e[i + 1] - e[i]; if (l < .12) continue; const n = b ? Math.max(1, Math.round(l / b)) : 1, odd = k % 2 && n > 1 ? .5 : 0; for (let j = 0; j < n + (odd ? 1 : 0); j++) { const p = e[i] + Math.max(0, j - odd) * l / n + (j ? gap / 2 : 0), q = e[i] + Math.min(n, j + 1 - odd) * l / n - (j < n + (odd ? 1 : 0) - 1 ? gap / 2 : 0); s.quad([p, u, o], [q, u, o], [q, v, o], [p, v, o]); s.quad([p, v, o], [q, v, o], [q, v, 0], [p, v, 0]); s.quad([p, u, 0], [q, u, 0], [q, u, o], [p, u, o]); s.quad([p, u, 0], [p, u, o], [p, v, o], [p, v, 0]); s.quad([q, u, o], [q, u, 0], [q, v, 0], [q, v, o]); } }
  }
  for (const a of A) { if (a.spring + a.half > y1) continue; const n = 11, g = .022; for (let k = 0; k < n; k++) { const key = k === 5, r0 = a.half, r1 = key ? Math.min(a.half + ro + .25, y1 - a.spring) : a.half + ro - (k % 2 ? 0 : .02), d = key ? .24 : o + .015, t0 = Math.PI * (1 - k / n) - g, t1 = Math.PI * (1 - (k + 1) / n) + g, P = (t: number, r: number, z: number): V => [a.c + Math.cos(t) * r, a.spring + Math.sin(t) * r, z]; s.quad(P(t0, r0, d), P(t1, r0, d), P(t1, r1, d), P(t0, r1, d)); s.quad(P(t0, r1, d), P(t1, r1, d), P(t1, r1, 0), P(t0, r1, 0)); s.quad(P(t0, r0, 0), P(t1, r0, 0), P(t1, r0, d), P(t0, r0, d)); s.quad(P(t0, r0, 0), P(t0, r0, d), P(t0, r1, d), P(t0, r1, 0)); s.quad(P(t1, r0, d), P(t1, r0, 0), P(t1, r1, 0), P(t1, r1, d)); } }
}
/** Scrolled bracket under a balcony, top at y. */
const console_ = (s: Shape, x: number, y: number) => { if (s.lod) { s.box(x, y - 1.1, .35, .6, 1.1, .7, 'bt'); return; } s.box(x, y - .3, .5, .8, .3, 1, 'b'); s.box(x, y - 1.35, .22, .62, 1.05, .44, 'bt'); for (const [dy, z, r] of [[-.52, .62, .24], [-1.2, .36, .17]]) s.rod([x - .36, y + dy, z], [x + .36, y + dy, z], r, 10); s.box(x, y - .62, .4, .5, .4, .5, 'b'); s.box(x, y - 1.75, .2, .5, .34, .34, 'b'); };
/** Fluted Doric column. */
const doric = (s: Shape, r: number, h: number) => s.part(p => {
  p.paint(S); if (p.lod) { p.lathe([[r, 0], [r * .84, h * .94], [r * 1.25, h]], 7, { soft: 60 }); return; }
  p.lathe([[r * 1.3, 0], [r * 1.34, r * .16], [r * 1.3, r * .32], [r * 1.1, r * .38], [r * 1.1, r * .5], [r, r * .6]], 20, { soft: 40 }); const n = 40, y0 = r * .6, y1 = h - r * 1.25, y = [y0, y0 + (y1 - y0) * .35, y1], R = [r, r * .97, r * .83], f = (i: number, k: number): V => { const a = i / n * TAU, q = R[k] * (i % 2 ? .93 : 1); return [Math.sin(a) * q, y[k], Math.cos(a) * q]; };
  for (let i = 0; i < n; i++) { p.paint({ ...S, ao: i % 2 ? 1 : .8 }); for (let k = 0; k < 2; k++) p.quad(f(i, k), f(i + 1, k), f(i + 1, k + 1), f(i, k + 1)); } p.paint(S); p.lathe([[r * .83, y1], [r * .9, y1 + r * .06], [r * .84, y1 + r * .14], [r * .84, y1 + r * .45], [r * .92, y1 + r * .5], [r * 1.18, y1 + r * .84]], 20, { soft: 40 }); p.box(0, y1 + r * .84, 0, r * 2.5, r * .41, r * 2.5, '');
});

// Heights both share, above the pavement in front of the Opera House
const SILL = 1.7, FLOOR = 9.1, FOOT = 10.1, HEAD = 18, TOP = 19.9, BAND = 21.6, EAVE = 22.9, RIDGE = 29.4, LOW = { band: 8, head: 16, top: 17.3, band2: 18.9, eave: 20.2, ridge: 28.9 }, B = 27.2, LONG = 86.6, BAY = 6.45;
/** Outline of the front from the colonnade back to where the long body begins (right half). */
const FRONT: P2[] = [[24.1, 0], [24.1, -1.8], [26.2, -1.8], [26.2, -4.4], [28.7, -4.4], [28.7, -7], [32.6, -7], [35.2, -9.6], [35.2, -21.4], [33.7, -22.9], [29, -22.9], [29, -25.2], [B, -25.2]];
interface Way { /** z of the front. */ f: number; /** Niches instead of windows on the sides of the front. */ niche: boolean; roof: Paint; /** The body goes on behind. */ rear?: boolean; sill: number }
function twin(s: Shape, o: Way) {
  const lod = s.lod, under = lod ? { ...RUST, ao: .93 } : BACK, E = sym(FRONT), body = rect(B * 2, LONG - 24, 0, -(LONG + 24) / 2);
  if (lod > 1) {
    const far = (r: P2[], y: number, h: number) => { s.paint({ ...S, s: GRID, win: [.42, .5, .1, .3] }); s.prism(r, y, h, { uv: [5.2, 7], top: false }); };
    const e: P2[] = sym([[24.1, 0], [28.7, -5], [35.2, -8.5], [35.2, -22.5], [B, -25]]); far(e, -2, HEAD); s.paint(S); s.prism(e.map(p => [p[0] * 1.02, p[1] + .5] as P2), HEAD, TOP, { bottom: true }); s.prism(offset(e, -1.2), TOP, EAVE); far(body, -2, LOW.head); s.paint(S); s.prism(offset(body, .5), LOW.head, LOW.top); s.prism(offset(body, -.8), LOW.top, LOW.eave);
    s.paint({ ...HALL, c: 0x8d897d }); s.quad([-23, FOOT, .1], [23, FOOT, .1], [23, HEAD, .1], [-23, HEAD, .1]); s.paint(S); for (let k = 0; k < 8; k++) s.box((k - 3.5) * BAY, FOOT, .1, 2.2, HEAD - FOOT, .8, 'btu'); hip(s, [-22, 22, -26, -2.4, EAVE], [-17.5, 17.5, -26, -8, RIDGE], o.roof); for (const q of [-1, 1]) s.at(0, 0, 0, () => hip(s, [20, 33.4, -21.4, -8.6, EAVE], [20, 26, -17, -13, 28.2], o.roof), 0, [q, 1, 1]); hip(s, [-26, 26, -LONG + 1.2, -20, LOW.eave], [-19.8, 19.8, -LONG + 7, -20, LOW.ridge], o.roof); return;
  }
  // ---- the front: seven arches below, eight pairs of columns above
  const doors: Arch[] = Array.from({ length: 7 }, (_, k) => ({ c: (k - 3) * BAY, half: 1.55, sill: SILL, spring: 5.95, deep: 1.05, pane: k % 6 ? { ...WARM, glow: .75 } : undefined, ao: .82 }));
  s.at(0, 0, -.45, () => {
    s.paint(under); arcade(s, -24.2, 24.2, -3, FLOOR - .8, doors); s.paint({ c: 0x4a3a26, rough: .5, metal: .3 }); for (let k = 1; k < 6; k++) { bars(s, doors[k].c, 1.55, SILL, 5.95, -1.02, 4, 5, .07); if (!lod) s.box(doors[k].c, SILL + 2.7, -1, 3.1, .22, .12, 'b'); } s.paint(RUST); blocks(s, -24.2, 24.2, SILL + 1.25, FLOOR - .8, doors, 1.45); s.paint(S);
    for (let k = 0; k <= 7; k++) { const a = k ? (k - 3.5) * BAY + BAY / 2 - (BAY - 1.6) : -24.32, b = k < 7 ? (k - 3.5) * BAY + (BAY / 2 - 1.6) : 24.32; s.box((a + b) / 2, -3, .06, b - a, SILL + 4.2, .3, 'bu'); }
    for (const c of [-3, 3]) { s.paint({ ...S, ao: .9 }); s.at(c * BAY, 0, -1.02, () => { s.box(0, SILL + 2.75, .08, 3.05, .3, .3, 'b'); s.paint(DOOR); light(s, 0, 1.5, SILL, SILL + 2.6, 0, DOOR, [2, 4]); light(s, 0, 1.6, SILL + 3.4, SILL + 4.6, 0, GLASS, [2, 1]); }); }
    // balconies in the middle and at both ends, on brackets; lamps between the arches
    s.paint(S); s.box(0, FLOOR - .8, .1, 48.6, .8, .5, 'b'); for (const c of [-3, 0, 3]) { s.box(c * BAY, FLOOR - .34, .55, 5.9, .34, 1.1, 'b'); for (const q of [-1, 1]) console_(s, c * BAY + q * 2.35, FLOOR - .34); }
    for (let k = 0; k < 8; k++) { const x = (k - 3.5) * BAY; if (!lod) { s.paint(BRONZE); s.bar([x, 3.7, .1], [x, 4.15, .5], .09); s.rod([x, 4.1, .46], [x, 4.75, .62], .06, 6); s.rod([x, 4.45, .1], [x, 4.5, .5], .05, 6); s.at(x, 3.65, .13, () => s.lathe([[.13, -.1], [.15, 0], [.13, .1]], 8, { soft: 50 })); } lantern(s, x, 4.7, .64, 1.75); }
  });
  // the hall behind the columns, bright at night
  s.paint(S); s.quad([-26.2, FLOOR, -.12], [26.2, FLOOR, -.12], [26.2, FLOOR, -5], [-26.2, FLOOR, -5]); s.paint({ ...HALL, ao: .7 }); s.quad([-26, HEAD - .02, -4.6], [26, HEAD - .02, -4.6], [26, HEAD - .02, -.1], [-26, HEAD - .02, -.1]);
  s.at(0, 0, -4.4, () => { s.paint(HALL); arcade(s, -26.2, 26.2, FLOOR, HEAD, Array.from({ length: 7 }, (_, k) => ({ c: (k - 3) * BAY, half: 1.72, sill: FLOOR, spring: 14.5, deep: 1.7, pane: WARM }))); if (!lod) { s.paint({ c: 0x35332f, rough: .6 }); for (let k = 0; k < 7; k++) bars(s, (k - 3) * BAY, 1.72, FLOOR, 14.5, -1.67, 4, 7); s.paint(HALL); for (let k = 0; k < 7; k++) { archivolt(s, (k - 3) * BAY, 1.72, 2.1, 14.5, .12); s.box((k - 3) * BAY, 16.1, .14, .7, 1.1, .4, 'b'); s.paint({ ...CARVED, glow: .55 }); for (const q of [-1, 1]) s.quad([(k - 3) * BAY + q * 1.25 - .75, 16.55, .06], [(k - 3) * BAY + q * 1.25 + .75, 16.55, .06], [(k - 3) * BAY + q * 1.25 + .75, 17.4, .06], [(k - 3) * BAY + q * 1.25 - .75, 17.4, .06], [-.8, 0, .8, .85]); s.paint(HALL); } for (let k = 0; k < 8; k++) s.box((k - 3.5) * BAY, 14.2, .05, BAY - 4.2, .32, .3, 'b'); } });
  // columns on their blocks, a balustrade between two pairs
  const col = doric(s, .62, HEAD - FOOT); s.paint(S); for (let k = 0; k < 8; k++) { const x = (k - 3.5) * BAY; s.box(x, FLOOR, -.98, 3.0, FOOT - FLOOR, 1.75, 'u'); for (const q of [-1, 1]) s.at(x + q * .78, FOOT, -.98, () => s.stamp(col)); if (k < 7) { const c = x + BAY / 2, out = k % 3 === 0 ? .55 : -.3; s.paint(S); rail(s, [c - 1.75, out], [c + 1.75, out], FLOOR, FOOT - FLOOR, .3); if (out > 0) for (const q of [-1, 1]) rail(s, [c + q * 2.6, -.1], [c + q * 2.6, out], FLOOR, FOOT - FLOOR, .3); } }
  for (const q of [-1, 1]) { s.paint(S); s.box(q * 25, FLOOR, -3.1, 1.9, FOOT - FLOOR, 1.9, 'u'); s.at(q * 25, FOOT, -3.1, () => s.stamp(col)); }
  // ---- both sides alike
  const side = () => {
    const W: P2[] = [[24.2, -.45], [24.2, -1.9], [26.3, -1.9], ...FRONT.slice(3)], n = W.length;
    for (let k = 0; k < n - 1; k++) on(s, W[k], W[k + 1], l => {
      const big = k === 7, wide = l > 3, A: Arch[] = big ? [{ c: 0, half: 1.35, sill: 2.4, spring: 5.3, deep: .9, pane: o.niche ? undefined : GLASS, uv: o.niche ? undefined : [3, 5], ao: .72 }] : [];
      s.paint(under); if (big) arcade(s, -l / 2, l / 2, -3, FLOOR - .8, A); else s.quad([-l / 2, -3, 0], [l / 2, -3, 0], [l / 2, FLOOR - .8, 0], [-l / 2, FLOOR - .8, 0]); s.paint(RUST); blocks(s, -l / 2, l / 2, SILL + 1.25, FLOOR - .8, A, wide ? 1.45 : 0); s.paint(S); s.box(0, -3, .06, l + .2, SILL + 4.2, .3, 'bu'); s.box(0, FLOOR - .8, .02, l + .4, .8, .44, 'b'); if (!lod) s.box(0, FLOOR - .28, .1, l + .7, .28, .7, 'b');
      if (k < 3) return; // behind the columns the hall is open
      s.paint(J); if (big) { // window or niche between flat pilasters, on a balcony
        arcade(s, -l / 2, l / 2, FLOOR, HEAD, [{ c: 0, half: 1.45, sill: FOOT, spring: 14.6, deep: o.niche ? 1.3 : .7, pane: o.niche ? undefined : GLASS, uv: o.niche ? undefined : [3, 6], ao: .78 }]); s.paint(S); for (const q of [-1, 1]) for (const x of [2.75, 4.35]) s.box(q * x, FOOT, .09, 1.05, HEAD - FOOT - .5, .26, 'bu'); s.box(0, HEAD - .55, .1, 10, .3, .4, 'b'); s.box(0, FLOOR - .1, .75, 5.6, .4, 1.6, 'b'); for (const q of [-1, 1]) { console_(s, q * 2.2, FLOOR - .1); rail(s, [q * 2.6, .1], [q * 2.6, 1.35], FLOOR + .3, .95, .28); } rail(s, [-2.6, 1.35], [2.6, 1.35], FLOOR + .3, .95, .28);
        if (!lod) { archivolt(s, 0, 1.45, 1.8, 14.6, .16); s.paint(CARVED); s.quad([-2, 16.25, .2], [2, 16.25, .2], [2, 17.3, .2], [-2, 17.3, .2]); s.paint(S); s.box(0, 15.9, .2, .8, 1.3, .5, 'b'); if (o.niche) { s.paint({ ...J, ao: .72 }); light(s, 0, .9, FOOT + .4, FOOT + 2.2, 0, GLASS, [2, 2]); } }
      } else { s.quad([-l / 2, FLOOR, 0], [l / 2, FLOOR, 0], [l / 2, HEAD, 0], [-l / 2, HEAD, 0]); s.paint(S); if (k === 5) light(s, .3, .95, 13.4, 15.3, .12, GLASS, [2, 3]); if (k === 9) for (const [a, b, z] of [[4.2, 6, .07], [11, 12.9, 0], [14.6, 16.4, 0]]) s.at(0, 0, z, () => light(s, 0, 1, a, b, .14, GLASS, [2, 3])); }
    });
    // ---- the long body: two rows of arches
    on(s, [B, -25.2], [B, -LONG], l => {
      const w = 5.05, a = -l / 2 + .9, m = a + w * 11, c = (k: number) => a + (k + .5) * w, L: Arch[] = Array.from({ length: 11 }, (_, k) => ({ c: c(k), half: 1.15, sill: o.sill, spring: 4.7, deep: .8, pane: GLASS, uv: [2, 5] as P2 })), U: Arch[] = Array.from({ length: 11 }, (_, k) => ({ c: c(k), half: 1.28, sill: LOW.band + .5, spring: 13.3, deep: .85, pane: { ...GLASS, glow: 1 }, uv: [3, 6] as P2 }));
      s.paint(under); arcade(s, -l / 2, m, -4, LOW.band, L); s.paint(RUST); blocks(s, -l / 2, m, 1, LOW.band, L, 0, .06); s.paint(J); arcade(s, -l / 2, m, LOW.band, LOW.head, U); s.paint(S); s.box(-l / 4 + m / 2, LOW.band - .1, .08, m + l / 2, .55, .4, 'b'); s.box(-l / 4 + m / 2, -4, .05, m + l / 2, 5, .2, 'bu');
      if (!lod) { for (let k = 0; k < 11; k++) { archivolt(s, c(k), 1.28, 1.68, 13.3, .13, 10); rail(s, [c(k) - 1.28, .02], [c(k) + 1.28, .02], LOW.band + .45, .85, .22); s.box(c(k), 6.0, .1, .42, .95, .4, 'b'); } for (let k = 0; k <= 11; k++) { const x0 = k ? c(k - 1) + 1.3 : -l / 2, x1 = k < 11 ? c(k) - 1.3 : m; s.box((x0 + x1) / 2, 12.95, .04, x1 - x0, .35, .24, 'b'); } }
      // the block at the end stands out a little
      const e = l / 2 - m, x = (m + l / 2) / 2; s.at(x, 0, .45, () => { s.paint(under); s.quad([-e / 2, -4, 0], [e / 2, -4, 0], [e / 2, LOW.band, 0], [-e / 2, LOW.band, 0]); s.paint(RUST); blocks(s, -e / 2, e / 2, 1, LOW.band, [], 1.45, .06); s.paint(J); s.quad([-e / 2, LOW.band, 0], [e / 2, LOW.band, 0], [e / 2, LOW.head, 0], [-e / 2, LOW.head, 0]); for (const q of [-1, 1]) s.at(q * e / 2, 0, -.25, () => s.quad([-.25, -4, 0], [.25, -4, 0], [.25, LOW.head, 0], [-.25, LOW.head, 0]), q * Math.PI / 2); s.paint(S); s.box(0, LOW.band - .1, .05, e + .3, .55, .35, 'b'); s.box(0, -4, .05, e + .2, 5, .2, 'bu'); s.at(0, 0, .07, () => light(s, 0, 1.3, 1.6, 4.4, .16, GLASS, [2, 3])); light(s, 0, 1.3, 10.2, 13.6, .16, GLASS, [2, 4]); });
    });
    // roof over the corner of the front
    hip(s, [18, 33.2, -21, -8.9, EAVE], [18, 26.4, -17.4, -12.6, 28.2], o.roof);
  };
  s.at(0, 0, 0, side); s.at(0, 0, 0, side, 0, [-1, 1, 1]);
  // ---- cornices, the low storey above them, a band of scrolls, the roofs
  const crown = (r: P2[], h: number, t: number, b2: number, e: number, closed = true) => {
    s.paint(S); mould(s, r, h, [[0, 0], [0, .62], [.1, .66], [.1, .78], [0, .8], [0, t - h - .68]], closed); cornice(s, r, t - .7, .7, .85, closed); if (!lod) dentils(s, r, t - .82, .2, .22, .24, .42, closed); s.paint(S); const a = offset(r, -.85, closed), c = offset(r, -1.45, closed); s.paint(J); mould(s, a, t, [[0, 0], [0, b2 - t]], closed); s.paint(S); mould(s, a, b2 - .16, [[0, 0], [.14, .04], [.14, .16], [-.6, .17]], closed);
    if (lod) { mould(s, c, b2, [[0, 0], [0, e - b2]], closed); } else { s.paint(CARVED); for (let k = 0; k < c.length - (closed ? 0 : 1); k++) on(s, c[k], c[(k + 1) % c.length], l => s.quad([-l / 2, b2, 0], [l / 2, b2, 0], [l / 2, e - .14, 0], [-l / 2, e - .14, 0], [-l / 2, 0, l / 2, e - b2 - .14])); s.paint(S); } mould(s, c, e - .14, [[0, 0], [.14, .03], [.14, .16], [-.9, .18]], closed);
  };
  crown(E, HEAD, TOP, BAND, EAVE); s.flat(E, HEAD + .01, false, []); s.flat(offset(E, -1), EAVE - .02); const long: P2[] = [[B, -23], [B, -LONG]], open = [...long, ...long.map(p => [-p[0], p[1]] as P2).reverse()]; crown(open, LOW.head, LOW.top, LOW.band2, LOW.eave, false); s.flat(offset(rect(B * 2, LONG - 22, 0, -(LONG + 22) / 2), -1), LOW.eave - .02);
  // openings with balusters in the low storey
  const gaps = (a: P2, b: P2, n: number, w: number, y: number, h: number, wins: boolean) => on(s, a, b, l => { for (let k = 0; k < n; k++) { const x = (k + .5 - n / 2) * l / n; s.paint({ ...S, ao: .5 }); s.quad([x - w / 2, y, .015], [x + w / 2, y, .015], [x + w / 2, y + h, .015], [x - w / 2, y + h, .015]); if (wins) for (const q of [-1, 1]) light(s, x + q * .85, 1.15, y + h * .55, y + h + .28, 0, GLASS, [1, 1]); s.paint(S); if (!lod) { s.box(x, y - .06, .1, w + .2, .14, .2, 'b'); s.box(x, y + h - .1, .1, w + .2, .16, .2, 'b'); for (let i = 0, m = Math.round(w / .3); i < m; i++) s.box(x + (i + .5 - m / 2) * w / m, y + .08, .09, .14, h - .18, .12, 'btu'); } } });
  gaps([-7 * BAY / 2, -.85], [7 * BAY / 2, -.85], 7, 3.3, TOP + .35, .8, true); for (const q of [-1, 1]) { const z = q * (B - .85); gaps(q > 0 ? [z, -26.1] : [z, -26.1 - 55.5], q > 0 ? [z, -26.1 - 55.5] : [z, -26.1], 11, 2.4, LOW.top + .4, .75, false); const x = q * 34.35; gaps([x, q > 0 ? -12.5 : -18.5], [x, q > 0 ? -18.5 : -12.5], 1, 4, TOP + .35, .8, false); }
  hip(s, [-22.6, 22.6, -26, -2.5, EAVE], [-17.6, 17.6, -26, -8.2, RIDGE], o.roof); hip(s, [-25.6, 25.6, -LONG + 1.6, -20, LOW.eave], [-19.7, 19.7, -LONG + (o.rear ? .2 : 7.4), -20, LOW.ridge], o.roof);
  // back of the body; where the house goes on, only its corners show
  s.at(0, 0, -LONG, () => { s.paint(RUST); s.quad([-B, -4, 0], [B, -4, 0], [B, LOW.band, 0], [-B, LOW.band, 0]); s.paint(J); s.quad([-B, LOW.band, 0], [B, LOW.band, 0], [B, LOW.head, 0], [-B, LOW.head, 0]); s.paint(S); s.box(0, LOW.band - .1, .08, B * 2, .55, .4, 'b'); if (!o.rear) for (let k = -4; k <= 4; k++) for (const [a, b] of [[1.6, 4.4], [9.8, 13.6]]) light(s, k * 5.4, 1.4, a, b, .16, GLASS, [2, 4]); }, Math.PI);
  { pole(s, 0, EAVE - 1.5, -1.9, 11.5, .11); flag(s, .08, EAVE + 9.6, -1.9, 2.6, 1.6, [0xb03a3a, 0xe6e2d8, 0xb03a3a, 0xe6e2d8, 0xb03a3a, 0xe6e2d8, 0xb03a3a], lod ? 3 : 9); }
}
/** Stairs all along the front, from the sill down into the ground, between two low walls. half = half their width. */
function stairs(s: Shape, f: number, half: number, top: number, n: number, rise = .16, tread = .38, land = 2.2) {
  const c: Paint = { c: 0xb3afa4, rough: .92, glow: .3 };
  for (let k = 0; k < n; k++) { const y = top - k * rise, z = f + land + k * tread, back = k ? z - tread : f - 1.6; s.paint(c); s.quad([-half, y, z], [half, y, z], [half, y, back], [-half, y, back]); s.paint({ ...c, ao: .84 }); s.quad([-half, y - rise, z], [half, y - rise, z], [half, y, z], [-half, y, z]); } s.paint(c);
  for (const q of [-1, 1]) s.box(q * (half + .45), top - n * rise - 1, f + land * .5 + .7, .9, n * rise + 1.55, land + 3, 'u');
  if (!s.lod) { s.paint(BRONZE); for (const x of [-half * .62, -half * .2, half * .2, half * .62]) { const a: V = [x, top + .92, f + land - .1], b: V = [x, top - 9 * rise + .92, f + land + 9 * tread]; s.rod(a, b, .028, 6); s.rod([a[0], a[1] - .92, a[2]], a, .028, 6); s.rod([b[0], b[1] - .92, b[2]], b, .028, 6); } }
}
/** Closes the foot of the stairs, where they come out of the ground. */
function foot(s: Shape, f: number, half: number, top: number, land = 2.2) { for (let x = -half; x <= half; x += .9) { let z = f + land; while (z < f + 9 && s.ground(x, z) < top - (z - f - land) / .38 * .16 - .3) z += .2; s.solid(x, z - .5, .6); } }

const SLATE: Paint = { c: 0x646b70, rough: .62, metal: .2 }, PATINA: Paint = { c: 0x74827d, rough: .55, metal: .2 };
export const opera: Landmark = {
  name: 'War Memorial Opera House', x: 1468.3, z: -951.4, yaw: 98.9, y: 20, r: 60, h: 46, near: 420, land: 75,
  build(s) {
    const lod = s.lod, F = 52.6; s.at(0, 0, F, () => twin(s, { f: F, niche: true, roof: SLATE, rear: true, sill: .1 })); if (lod < 2) { stairs(s, F, 24, SILL, lod ? 12 : 20); if (lod === 1) { s.paint({ ...S, c: 0xb3afa4 }); s.box(0, -3, F + 6.2, 48, 2.8, 1.2, 'u'); } } if (!lod) foot(s, F, 25, SILL);
    // stage tower with blank panels, behind it the lower back of the house
    s.at(0, 0, 0, () => {
      const T = rect(43, 24.6, 0, -16.3), W: Paint = { ...J, win: [1.6, .7], glow: .22 }; s.paint(W); s.prism(T, 18, 37.4, { top: false }); s.paint({ ...S, glow: .22 }); cornice(s, T, 37.4, 1.2, .8); s.prism(offset(T, -.7), 38.6, 40.1); if (lod < 2) { mould(s, T, 31.6, [[0, 0], [.2, .05], [.2, .4], [0, .45]]); s.paint({ ...W, ao: .96 }); for (let k = 0; k < 4; k++) on(s, T[k], T[(k + 1) % 4], l => { const n = k % 2 ? 3 : 5; for (let i = 0; i <= n; i++) s.box((i / n - .5) * (l - 1.4), 27, .06, 1.2, 10.3, .3, 'btu'); }); }
      hip(s, [-20.4, 20.4, -27.6, -5, 40.1], [-14, 14, -21.2, -11.4, 45.6], SLATE);
      const K = rect(48, 17.6, 0, -43.1), low = K[2][1]; if (lod > 1) { s.paint({ ...S, s: GRID, win: [.34, .4, .1, .3] }); s.prism(K, -3, LOW.head, { uv: [5, 4], top: false }); } else on(s, K[2], K[3], l => { s.paint(RUST); s.quad([-l / 2, -4, 0], [l / 2, -4, 0], [l / 2, LOW.band, 0], [-l / 2, LOW.band, 0]); s.paint(J); s.quad([-l / 2, LOW.band, 0], [l / 2, LOW.band, 0], [l / 2, LOW.head, 0], [-l / 2, LOW.head, 0]); s.paint(S); for (let k = -4; k <= 4; k++) for (const [a, b] of [[1.8, 4.2], [9, 11], [12.6, 14.6]]) light(s, k * 5.2, 1.4, a, b, .16, GLASS, [2, 3]); });
      if (lod < 2) for (const q of [-1, 1]) on(s, q > 0 ? K[1] : K[3], q > 0 ? K[2] : K[0], l => { s.paint(RUST); s.quad([-l / 2, -4, 0], [l / 2, -4, 0], [l / 2, LOW.band, 0], [-l / 2, LOW.band, 0]); s.paint(J); s.quad([-l / 2, LOW.band, 0], [l / 2, LOW.band, 0], [l / 2, LOW.head, 0], [-l / 2, LOW.head, 0]); s.paint(S); for (const x of [-4.5, 0, 4.5]) for (const [a, b] of [[1.8, 4.2], [9, 11], [12.6, 14.6]]) light(s, x, 1.3, a, b, .16, GLASS, [2, 3]); });
      s.paint(S); cornice(s, K, LOW.head, LOW.top - LOW.head, .85); s.prism(offset(K, -.85), LOW.top, LOW.eave); hip(s, [-22.4, 22.4, low + 1.6, -35, LOW.eave], [-15.5, 15.5, low + 9.5, -35, 28], SLATE);
    });
    // the long canopy over the carriage drive on Grove Street
    if (lod < 2) { s.paint({ c: 0x4c372a, rough: .6, metal: .2 }); s.box(-30.3, 4.75, -5.5, 6, .5, 54, ''); s.paint({ c: 0x70665a, rough: .9, ao: .8 }); s.quad([-33.1, 4.73, -32.3], [-27.5, 4.73, -32.3], [-27.5, 4.73, 21.3], [-33.1, 4.73, 21.3]); if (!lod) { s.paint({ ...LIGHT, glow: .3 }); for (let k = 0; k < 11; k++) s.box(-30.4, 4.66, 17.6 - k * 5.05, .5, .06, .5, 't'); s.paint({ c: 0x3a2b22, rough: .6, metal: .3 }); for (let k = 0; k < 12; k++) s.bar([-33, 5.3, 20.1 - k * 5.05], [-27.3, 7.6, 20.1 - k * 5.05], .07); } }
  }
};
export const veterans: Landmark = {
  name: 'War Memorial Veterans Building', x: 1459.5, z: -1059.3, yaw: 98.9, y: 19.6, r: 54, h: 31, near: 420, land: 65,
  build(s) {
    const F = 44, lod = s.lod; s.at(0, 0, F, () => twin(s, { f: F, niche: false, roof: PATINA, sill: 1.1 })); if (lod < 2) stairs(s, F, 24, SILL, lod ? 6 : 9, .15, .38, 1.4); if (!lod) { for (const q of [-1, 1]) { s.fence([q * 24, F], [q * 35, F - 7.6], .5); s.fence([q * 35.2, F - 9], [q * 35.2, F - 22.4], .5); } }
    // rows of rooflights on the flat top
    s.at(0, LOW.ridge, -6, () => { s.paint({ c: 0x8f9a96, s: GRID, win: [.9, .9, .35, .2], glow: .5 }); if (lod > 1) { s.box(0, 0, 0, 13, 2.6, 34); return; } s.quad([6.5, .4, 17], [6.5, .4, -17], [0, 3.2, -17], [0, 3.2, 17], [0, 0, 16, 3]); s.quad([-6.5, .4, -17], [-6.5, .4, 17], [0, 3.2, 17], [0, 3.2, -17], [0, 0, 16, 3]); s.paint(PATINA); s.box(0, 0, 0, 13, .4, 34, 'tu'); s.tri([-6.5, .4, 17], [6.5, .4, 17], [0, 3.2, 17]); s.tri([6.5, .4, -17], [-6.5, .4, -17], [0, 3.2, -17]); });
  }
};

/** Between the two: lawn inside clipped hedges, closed towards both streets by blue and gold ironwork. */
export const court: Landmark = {
  name: 'War Memorial Court', x: 1470.7, z: -1006.4, yaw: 98.9, y: 20.3, r: 52, h: 6, near: 190, mid: 620, land: 70,
  build(s) {
    const lod = s.lod, a = 98.9 * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), here = (x: number, z: number): P2 => [(x - 1470.7) * ca - (z + 1006.4) * sa, (x - 1470.7) * sa + (z + 1006.4) * ca], G = (x: number, z: number) => s.ground(x, z);
    // hedges, from the map (world places)
    const hedge = (P: number[], w = .95, h = .78) => { const q: P2[] = []; for (let k = 0; k < P.length; k += 2) q.push(here(P[k], P[k + 1])); s.paint({ c: 0x445c29, s: LEAF, rough: .95 }); for (let k = 0; k < q.length - 1; k++) on(s, q[k], q[k + 1], l => { const n = lod ? 1 : Math.max(1, Math.round(l / 2.4)), m: P2 = [(q[k][0] + q[k + 1][0]) / 2, (q[k][1] + q[k + 1][1]) / 2], e = [(q[k + 1][0] - q[k][0]) / l, (q[k + 1][1] - q[k][1]) / l], g = (t: number) => G(m[0] + e[0] * t, m[1] + e[1] * t), L = l + w * .4; for (let i = 0; i < n; i++) { const x0 = -L / 2 + i / n * L, x1 = x0 + L / n, y0 = g(x0), y1 = g(x1), t = (x: number) => w / 2 * (.97 + rnd(Math.round(x * 5), k) * .1); s.quad([x0, y0 - .2, t(x0)], [x1, y1 - .2, t(x1)], [x1, y1 + h, t(x1) * .92], [x0, y0 + h, t(x0) * .92]); s.quad([x1, y1 - .2, -t(x1)], [x0, y0 - .2, -t(x0)], [x0, y0 + h, -t(x0) * .92], [x1, y1 + h, -t(x1) * .92]); s.quad([x0, y0 + h, t(x0) * .92], [x1, y1 + h, t(x1) * .92], [x1, y1 + h, -t(x1) * .92], [x0, y0 + h, -t(x0) * .92]); } const y0 = g(-L / 2), y1 = g(L / 2); s.quad([-L / 2, y0 - .2, -w / 2], [-L / 2, y0 - .2, w / 2], [-L / 2, y0 + h, w / 2.2], [-L / 2, y0 + h, -w / 2.2]); s.quad([L / 2, y1 - .2, w / 2], [L / 2, y1 - .2, -w / 2], [L / 2, y1 + h, -w / 2.2], [L / 2, y1 + h, w / 2.2]); }); if (!lod) for (let k = 0; k < q.length - 1; k++) s.fence(q[k], q[k + 1], .5, .9); };
    if (lod < 2) {
      hedge([1472.9, -1015.8, 1434.4, -1009.3]); hedge([1475.2, -998.2, 1439.2, -992.4]); hedge([1486.2, -1015, 1484.8, -1017.4, 1482.8, -1019, 1479.9, -1020.8, 1477.2, -1021.9, 1474.5, -1022.4, 1472.2, -1022.4, 1433, -1016.3]); hedge([1487.4, -1000.8, 1486.7, -999.3, 1485.6, -997.5, 1484.3, -995.8, 1482.6, -994.1, 1479.9, -992.4, 1477.4, -991.5, 1470.4, -990.2, 1439, -985.4]);
      hedge([1490.4, -1027, 1492.3, -1024.7, 1494.3, -1022.4, 1495.8, -1019.9, 1499.2, -1020.2]); hedge([1495.3, -993.3, 1496.6, -996, 1497.8, -999, 1498.6, -1001.8, 1501.9, -1002.2]);
    }
    // memorial of 2014: an eight-sided stone basin in the lawn
    { const [x, z] = here(1476.4, -1007.4), y = G(x, z); s.at(x, y, z, () => { const o = (r: number) => ring(r, 8, Math.PI / 8); s.paint({ c: 0x8e8a81, rough: .9 }); s.prism(o(6), -.3, .12); s.paint({ c: 0x3c3b3a, rough: .35, glow: .3 }); s.prism(o(4.3), 0, .62, { top: false }); s.flat(o(4.3), .62, true, [o(3.7).reverse()]); if (lod < 2) { mould(s, o(3.7).reverse(), .3, [[0, 0], [0, .32]]); s.paint({ c: 0x2c3a40, s: WATER }); s.flat(o(3.7), .46); } }); if (!lod) for (let k = 0; k < 8; k++) s.solid(x + Math.sin(k / 8 * TAU) * 3, z + Math.cos(k / 8 * TAU) * 3, 1.7); }
    // ---- ironwork
    const crownlet = (h: number) => {
      s.paint(GILT); if (!lod) { s.lathe([[h * .22, 0], [h * .3, h * .06], [h * .24, h * .14], [h * .28, h * .22]], 10, { soft: 40 }); for (let k = 0; k < 8; k++) { const a = k / 8 * TAU, p = (r: number, y: number): V => [Math.sin(a) * r * h, y * h, Math.cos(a) * r * h], q = [p(.26, .2), p(.4, .42), p(.38, .56), p(.2, .68), p(.05, .72)]; for (let i = 0; i < 4; i++) s.bar(q[i], q[i + 1], h * .055); s.at(...p(.31, .27), () => s.lathe([[0, -h * .04], [h * .05, 0], [0, h * .09]], 5)); } s.lathe([[h * .05, h * .66], [h * .12, h * .78], [h * .11, h * .86], [h * .03, h * .92], [0, h]], 8, { soft: 50 }); return; }
      s.lathe([[h * .24, 0], [h * .3, h * .1], [h * .22, h * .2], [h * .4, h * .48], [h * .34, h * .62], [h * .1, h * .72], [h * .13, h * .84], [0, h]], lod ? 5 : 8, { flat: true }); };
    const post = (x: number, z: number) => { const y = G(x, z); s.paint(IRON); s.box(x, y, z, .24, 3.75, .24, 'u'); if (!lod) { s.paint(GILT); s.box(x, y + 3.05, z, .3, .16, .3, ''); s.box(x, y + 1.7, z, .1, .5, .3); s.box(x, y + 1.7, z, .3, .5, .1); } s.at(x, y + 3.75, z, () => crownlet(.55)); };
    /** Tall pier with a lamp hung out to one side. */
    const pier = (x: number, z: number, arm: number) => {
      const y = Math.min(G(x - .6, z), G(x + .6, z)); s.at(x, y, z, () => {
        s.paint({ ...S, c: 0xb9b5a9 }); s.box(0, -.5, 0, 1.25, 1, 1.25); s.paint({ ...IRON, ao: .6 }); s.box(0, .5, 0, .5, 3.8, .5, 'tu'); s.paint(IRON); if (!lod) for (const u of [-.31, .31]) for (const v of [-.31, .31]) s.box(u, .5, v, .11, 3.8, .11, 'tu'); s.box(0, .5, 0, .82, .4, .82, 'u'); s.box(0, 4.3, 0, .86, .16, .86, ''); s.box(0, 4.46, 0, 1.0, .16, 1.0, ''); s.paint(GILT); s.box(0, 3.95, 0, .72, .34, .72, ''); s.at(0, 4.62, 0, () => crownlet(1.15));
        if (lod) { lantern(s, arm * 1.05, 2.7, 0, 1.2, IRON); return; } for (let k = 0; k < 4; k++) s.at(0, 0, 0, () => { s.paint(GILT); for (const h of [1.25, 2.05, 2.85]) { s.at(0, h, .27, () => s.lathe([[0, 0], [.13, 0], [.15, .04], [.06, .08], [0, .1]], 8), 0, 1, Math.PI / 2); s.bar([-.18, h - .32, .28], [.18, h + .32, .28], .035); s.bar([.18, h - .32, .28], [-.18, h + .32, .28], .035); } }, k * Math.PI / 2);
        s.paint(BRONZE); let p: V = [arm * .36, 3.35, 0]; for (let k = 1; k <= 8; k++) { const t = k / 8, n: V = [arm * (.36 + .72 * Math.sin(t * Math.PI / 2)), 3.35 + Math.sin(t * Math.PI) * .75 + t * .5, 0]; s.rod(p, n, .055, 6); p = n; } s.rod(p, [p[0], 3.65, 0], .025, 5); s.bar([arm * .36, 3.2, 0], [arm * .9, 4.05, 0], .05); lantern(s, arm * 1.08, 2.3, 0, 1.4);
        for (const w of [1]) { s.paint(IRON); let q: V = [arm * .4, 1.5, 0]; for (let k = 1; k <= 7; k++) { const t = k / 7, n: V = [arm * (.4 + .75 * t * t), 1.5 - 1.05 * Math.sin(t * Math.PI / 2), 0]; s.rod(q, n, .045, 5); q = n; } void w; }
      }); if (!lod) s.solid(x, z, .75);
    };
    const fence = (x0: number, x1: number, z: number) => {
      const l = Math.abs(x1 - x0), n = Math.max(1, Math.round(l / 5.6)), y = (t: number) => G(x0 + (x1 - x0) * t, z); for (let k = 1; k < n; k++) post(x0 + (x1 - x0) * k / n, z); if (!lod) s.fence([x0, z], [x1, z], .35, .6);
      const m = Math.round(l / (lod ? 1.1 : .17)), at = (t: number, h: number): V => [x0 + (x1 - x0) * t, y(t) + h, z]; for (let i = 0; i < n; i++) { const a = i / n, b = (i + 1) / n; s.paint({ ...S, c: 0xb3afa3 }); s.bar(at(a, -.1), at(b, -.1), .5, .9, [0, 1, 0]); s.paint(IRON); for (const h of [.55, .8, 2.75, 3.0]) s.bar(at(a, h), at(b, h), .05, .05); s.paint(GILT); s.bar(at(a, 2.875), at(b, 2.875), .03, .1); s.bar(at(a, .67), at(b, .67), .02, .08); }
      for (let k = 0; k < m; k++) { const t = (k + .5) / m, p = at(t, .4), tall = k % 2 ? 3.12 : 3.26; s.paint(IRON); s.box(p[0], p[1], z, lod ? .06 : .032, tall - .4, .032, 'tu'); s.paint(GILT); s.at(p[0], p[1] + tall - .4, z, () => s.lathe([[.02, 0], [.045, .07], [0, .26]], 4, { flat: true })); }
    };
    if (lod < 2) {
      const V1 = 43.6, F1 = -41.6; // towards Van Ness Avenue: one wide gateway; towards Franklin Street: one for each drive
      for (const q of [-1, 1]) { pier(q * 7.6, V1, -q); fence(q * 8.3, q * 19.6, V1); post(q * 19.8, V1); pier(q * 14.6, F1, q); pier(q * 24.9, F1, -q); } fence(-13.9, 13.9, F1);
      for (const q of [-1, 1]) for (const x of [10.6, 15.4]) { s.paint({ c: 0x2f4426, s: LEAF, rough: .95 }); bush(s, q * x, G(q * x, V1 - 2.6) - .1, V1 - 2.6, .75, 2.9, x * 3 + q); }
      // globe lamps along the drive
      for (const [x, z] of [[1496.5, -1014.6], [1496.6, -1005], [1483.5, -1029.4], [1480.5, -986.2], [1455, -1025.4], [1453, -982.9]]) { const [u, v] = here(x, z), y = G(u, v); s.paint(IRON); s.at(u, y, v, () => { s.lathe([[.2, 0], [.2, .35], [.09, .5], [.06, 3], [.14, 3.1], [.12, 3.2]], lod ? 5 : 8, { soft: 40 }); s.paint({ c: 0xfff0d0, s: LAMP, glow: .3 }); s.lathe([[.1, 3.2], [.22, 3.36], [.24, 3.5], [.16, 3.68], [0, 3.76]], lod ? 5 : 10, { soft: 60 }); }); if (!lod) s.solid(u, v, .3); }
    } else { s.paint(IRON); for (const q of [-1, 1]) s.box(q * 7.6, 0, 43.6, .8, 5.6, .8, 'u'); }
  }
};
