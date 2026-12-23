/** The club house of 1909 at California and Powell on Nob Hill: dark red brick, two rows of round arches, a deep cornice. With it the low brick house below it, across the drive, and the small yellow house further up California Street.
 *  Outlines from the city's footprints, heights from the laser survey, the club's fronts from a photograph (9 arches on Powell Street in groups of 2-5-2, 4 on California Street). The low house and the yellow house are free in the details.
 *  x runs to the right along California Street, z out of it (south), y = 0 is the pavement at the corner, 72.6 m above the sea. The street falls 3 m along the front and 1.7 m along Powell Street. */
import { ASHLAR, BRICK, CARVE, GRID, LAMP, LEAF, PLAIN, rnd, TAU, type Landmark, type P2, type Paint, type Shape, type V } from './kit';
import { bush, column, figure, mould, offset, rail, twigs } from './parts';
import { arcade, archivolt, bars, lantern, WARM } from './opera';
import { banner, blocks, dist, far, irons, IRON, lid, on, plain, quoins, rows, type Col, type Look } from './nobneighbours';

const RED: Paint = { c: 0x6f463e, s: BRICK, win: [.4, .1], rough: .9, glow: .1 }, BARE: Paint = { ...RED, s: PLAIN, c: 0x67423b }, ROSE: Paint = { c: 0x84594e, rough: .85, glow: .12 }, CLAY: Paint = { c: 0xcbb58f, rough: .75, glow: .3 }, CLAYWORK: Paint = { ...CLAY, s: CARVE, c: 0xbca67f };
const DARK: Paint = { c: 0x554a40, rough: .8, glow: .12 }, EDGE: Paint = { c: 0xd2bf9a, rough: .7, glow: .2 }, SASH: Paint = { c: 0xb79d90, rough: .6 }, GLASS: Paint = { c: 0x33353a, s: GRID, win: [.97, .97, .2, .1], glow: .7 }, BLIND: Paint = { c: 0xb68d83, rough: .8, glow: .1 }, TAR: Paint = { c: 0x8f8b82, rough: .95 };
const X = 9.8, Z = 18.2, HALF = .78, LOW = 7.08, UP = 11.16, SPRING = 2.16, STRING = 10.95, TOP = 15.4, EAVE = 17.15, ROOF = 16.9, FRIEZE = 5.7;
const SMALL: Look = { wall: RED, sash: { c: 0x4a4c4c, s: GRID, win: [.8, .86, .15], glow: .6 }, deep: .28, sill: ROSE, trim: { c: 0xcbb9a8, rough: .7 }, cut: [1, 1], head: .5 };

/** What sits round one arch: the smooth inner ring, bricks standing on end round it in turn long and short, the sashes. y = sill. */
function dress(s: Shape, c: number, y: number, blind: boolean, fine: boolean) {
  const sp = y + SPRING, deep = .5; if (s.lod) return;
  s.paint(ROSE); archivolt(s, c, HALF, HALF + .15, sp, .03, 12); for (const q of [-1, 1]) s.box(c + q * (HALF + .075), y, .015, .15, SPRING, .03, 'btu'); s.box(c, y - .12, .06, HALF * 2 + .3, .12, .16, 'bu');
  s.paint(BARE); const tooth = (p: V, u: P2, r: number, w: number) => { const n: P2 = [-u[1], u[0]], a = (i: number, j: number, z: number): V => [p[0] + u[0] * i + n[0] * j, p[1] + u[1] * i + n[1] * j, z], o = .07, h = w / 2; s.quad(a(0, h, o), a(0, -h, o), a(r, -h, o), a(r, h, o)); s.quad(a(r, h, o), a(r, -h, o), a(r, -h, 0), a(r, h, 0)); s.quad(a(0, -h, o), a(0, -h, 0), a(r, -h, 0), a(r, -h, o)); s.quad(a(0, h, 0), a(0, h, o), a(r, h, o), a(r, h, 0)); };
  const r0 = HALF + .17, n = 19; for (let k = 0; k <= n; k++) { const a = Math.PI * k / n, u: P2 = [Math.cos(a), Math.sin(a)]; tooth([c + u[0] * r0, sp + u[1] * r0, 0], u, k % 2 ? .3 : .21, .1); }
  for (const q of [-1, 1]) for (let k = 0; k < 11; k++) { const v = y + .06 + k * .195, w = k % 2 ? .24 : .13; s.quad([c + q * r0 - (q < 0 ? w : 0), v, .06], [c + q * r0 + (q > 0 ? w : 0), v, .06], [c + q * r0 + (q > 0 ? w : 0), v + .11, .06], [c + q * r0 - (q < 0 ? w : 0), v + .11, .06]); s.quad([c + q * r0 - (q < 0 ? w : 0), v, 0], [c + q * r0 + (q > 0 ? w : 0), v, 0], [c + q * r0 + (q > 0 ? w : 0), v, .06], [c + q * r0 - (q < 0 ? w : 0), v, .06]); }
  s.at(0, 0, -deep + .02, () => { s.paint(blind ? { c: 0x3a2622 } : SASH); s.box(c, sp - .16, .03, HALF * 2, .1, .06, 'b'); if (blind) return; archivolt(s, c, HALF - .1, HALF, sp, .09, 12); for (const q of [-1, 1]) s.box(c + q * (HALF - .05), y, .045, .1, SPRING, .09, 'btu'); s.box(c, y, .05, HALF * 2, .12, .1, 'bu'); bars(s, c, HALF - .05, sp - .1, sp, .03, fine ? 4 : 2, 1, .035); if (fine) bars(s, c, HALF, y, sp - .8, .03, 2, 1, .035); });
}
/** A stretch of wall with both rows of arches, from the frieze to the corbels. */
function storeys(s: Shape, x0: number, x1: number, c: number[], blind = 0) {
  const row = (y: number, y0: number, y1: number, up: boolean) => { s.paint(RED); arcade(s, x0, x1, y0, y1, c.map((v, k) => ({ c: v, half: HALF, sill: y, spring: y + SPRING, deep: .5, ao: up && k < blind ? 1 : .7, pane: up && k < blind ? BLIND : rnd(Math.round(v * 9), up ? 5 : 2) < (up ? .3 : .55) ? WARM : GLASS, uv: [1, 1] as P2 }))); c.forEach((v, k) => dress(s, v, y, up && k < blind, up)); };
  row(LOW, FRIEZE, STRING, false); row(UP, STRING, TOP, true);
}
const diamond = (s: Shape, x: number, y: number) => { if (s.lod) return; s.at(x, y, 0, () => { s.paint({ c: 0xb9a184, rough: .7 }); s.box(0, -.25, .02, .5, .5, .05, 'b'); s.paint({ c: 0x6f8a78, s: CARVE, rough: .5 }); s.box(0, -.17, .04, .34, .34, .05, 'b'); }, 0, 1, 0, Math.PI / 4); };
/** Ivy on a wall from x0 to x1, from the ground up to about top, thinning out at both ends; wins: what stays free (x0, x1, y0, y1). */
function ivy(s: Shape, x0: number, x1: number, foot: (x: number) => number, top0: (x: number) => number, wins: number[][], seed: number) {
  if (s.lod > 1) return; const step = s.lod ? 1.2 : .3, n = Math.round((x1 - x0) / step), rag = (x: number) => s.lod ? 0 : (rnd(Math.round(x * 20), seed) - .5) * .5, top = (x: number) => { const e = Math.min(1, (x - x0) / 1.6, (x1 - x) / 1.6), f = foot(x); return f + Math.max(.12, (top0(x) + rag(x) - f) * Math.sqrt(Math.max(0, e))); };
  s.paint({ c: 0x34481f, s: LEAF, rough: .95 }); for (let i = 0; i < n; i++) { const a = x0 + (x1 - x0) * i / n, b = x0 + (x1 - x0) * (i + 1) / n, ta = top(a), tb = top(b), h = Math.max(ta, tb); let y = Math.min(foot(a), foot(b)) - .2;
    for (const w of wins.filter(w => b > w[0] + .02 && a < w[1] - .02 && w[2] < h).sort((p, q) => p[2] - q[2])) { if (w[2] > y) s.quad([a, y, .07], [b, y, .07], [b, w[2], .07], [a, w[2], .07]); y = w[3]; } if (h > y + .05) s.quad([a, y, .07], [b, y, .07], [b, Math.max(y, tb), .07], [a, Math.max(y, ta), .07]); }
  if (s.lod) return; const p = Math.max(1, Math.round((x1 - x0) / 1.7)), w = (x1 - x0) / p; for (let i = 0; i < p; i++) { const a = x0 + w * i, f = foot(a + w / 2), h = top0(a + w / 2) - f, m = Math.max(1, Math.round(h / 1.8)); for (let j = 0; j < m; j++) twigs(s, (q, t) => {
    let x = a + w * q / TAU; const r = rnd(Math.round(q * 1e4), 7), g = foot(x), k = top(x) + .12 - g; let y = g + k * Math.min(1, (j + (t ** 1.18 - .1) * 1.12) / m); for (const v of wins) if (x > v[0] - .03 && x < v[1] + .03 && y > v[2] - .05 && y < v[3] + .05) { if (r < .5) x = r < .25 ? v[0] - .06 : v[1] + .06; else y = v[2] - .08; } return [[x, y, .09 + .16 * r], [.5 * Math.sin(q * 29), .3 + .3 * r, .85]]; }, w * h / m * .85, seed + i * 31 + j, 0x5f7d38); }
}
/** Big bird of terracotta over the middle arch, wings hanging down on both sides. */
function eagle(s: Shape) {
  s.paint(CLAY); if (s.lod) { s.box(0, 0, .2, 1.5, 1.5, .4, 'b'); return; }
  s.at(0, 0, .2, () => { s.lathe([[.05, -.25], [.2, 0], [.33, .45], [.34, .85], [.24, 1.2], [.15, 1.36]], 10, { soft: 70 }); s.lathe([[.14, 1.3], [.19, 1.45], [.17, 1.62], [.06, 1.72], [0, 1.73]], 9, { soft: 80 }); }, 0, [1, 1, .85]); s.at(.12, 1.5, .3, () => s.lathe([[.08, 0], [.06, .12], [0, .24]], 5), .7, 1, 1.9);
  for (const q of [-1, 1]) { s.at(q * .32, 1.12, .16, () => s.lathe([[0, -.24], [.2, -.1], [.22, .08], [0, .24]], 8, { soft: 70 }), 0, [1.3, 1, .8]); for (let k = 0; k < 7; k++) { const t = k / 6; s.paint({ ...CLAY, ao: k % 2 ? .82 : 1 }); s.bar([q * (.3 + t * .5), 1.12 - t * .12, .16 + (k % 2) * .03], [q * (.42 + t * .82), -.42 + t * .3, .1 + (k % 2) * .03], .17, .1, [0, 0, 1], true); } s.paint(CLAY); s.bar([q * .14, .05, .3], [q * .18, -.3, .22], .1, .1); }
}
/** Dark blue awning over the entrance, half a barrel, lit from below in the evening. */
function awning(s: Shape, w: number, y0: number, y1: number, d: number) {
  const n = s.lod ? 3 : 9, blue: Paint = { c: 0x25304e, rough: .8 }, p = (k: number): P2 => { const a = k / n * Math.PI / 2; return [Math.sin(a) * d, y0 + (y1 - y0) * Math.cos(a)]; };
  s.paint(blue); s.loft(Array.from({ length: n + 1 }, (_, k) => { const [z, y] = p(n - k); return [[-w / 2, y, z], [w / 2, y, z]] as V[]; }), { closed: false, smooth: true });
  for (const q of [-1, 1]) for (let k = 0; k < n; k++) { const a = p(k), b = p(k + 1), v: V[] = [[q * w / 2, y0, 0], [q * w / 2, b[1], b[0]], [q * w / 2, a[1], a[0]]]; s.sheet(v[0], v[1], v[2], v[2]); }
  const m = s.lod ? 1 : 26; for (let k = 0; k < m; k++) { const a = -w / 2 + w * k / m, b = a + w / m, h = s.lod ? .2 : .24; s.sheet([a, y0 - h * .55, d], [b, y0 - h * .55, d], [b, y0, d], [a, y0, d]); if (!s.lod) s.sheet([a + w / m * .2, y0 - h, d], [b - w / m * .2, y0 - h, d], [b, y0 - h * .55, d], [a, y0 - h * .55, d]); }
  if (s.lod) return; s.paint({ c: 0xcab58c, s: LAMP, glow: .7, ao: .5 }); s.box(0, y0 + .5, d * .45, w * .5, .05, .12, ''); s.paint(IRON); for (const q of [-1, 0, 1]) s.rod([q * (w / 2 - .05), y0, 0], [q * (w / 2 - .05), y0, d], .03, 5);
}
/** The entrance: arch of cream stone with rope columns, a dark door, lanterns. Middle at x = 0, y = 0 the pavement. */
function door(s: Shape) {
  s.paint(RED); arcade(s, -2.2, 2.2, -2, 6.5, [{ c: 0, half: 1.1, sill: .12, spring: 3.05, deep: .95, pane: { c: 0x2a211c, rough: .5 }, ao: .7 }]); if (s.lod) { s.paint(CLAY); for (const q of [-1, 1]) s.box(q * 1.35, 0, .08, .5, 3.1, .16, 'bu'); return; }
  s.paint(CLAY); archivolt(s, 0, 1.1, 1.62, 3.05, .14, 14); s.paint({ ...CLAY, ao: .86 }); archivolt(s, 0, 1.62, 1.8, 3.05, .2, 14); s.paint(CLAY);
  for (const q of [-1, 1]) { s.box(q * 1.45, -.3, .1, .74, .75, .3); s.box(q * 1.45, 2.85, .1, .74, .22, .3, ''); s.paint(CLAYWORK); s.box(q * 1.62, .45, .06, .36, 2.4, .14, 'btu'); s.paint(CLAY); s.at(q * 1.24, .45, .1, () => { s.lathe([[.13, 0], [.13, 2.4]], 9); for (let k = 0; k < 26; k++) { const a = k * .8, b = a + .8, f = (t: number, y: number): V => [Math.sin(t) * .14, y, Math.cos(t) * .14]; s.rod(f(a, k * .092), f(b, (k + 1) * .092), .035, 4); } }); }
  s.at(0, 0, -.9, () => { s.paint({ c: 0x3b2a1f, rough: .45 }); for (const q of [-1, 1]) { s.box(q * .52, .12, .03, .98, 2.5, .08, 'b'); for (const y of [.35, 1.05, 1.75]) { s.paint({ c: 0x2c1f17, rough: .5 }); s.box(q * .52, y, .08, .66, .55, .03, 'b'); s.paint({ c: 0x3b2a1f, rough: .45 }); } } s.paint(DARK); s.box(0, 2.62, .08, 2.2, .22, .16, 'b'); s.paint(WARM); s.pane(0, 1, 2.84, 3.05, .04, [1, 1], 12); s.paint(IRON); bars(s, 0, 1, 2.84, 3.05, .08, 6, 2, .04); });
  s.paint({ c: 0x9b958a, rough: .9 }); s.box(0, -.4, .15, 2.4, .5, .9); s.paint({ c: 0xb5913f, metal: .8, rough: .3 }); for (const q of [-1, 1]) s.rod([q * .1, 1, -.78], [q * .1, 1.45, -.78], .02, 5);
  for (const q of [-1, 1]) { s.paint(IRON); s.bar([q * 2.35, 2.7, 0], [q * 2.35, 2.62, .42], .06); lantern(s, q * 2.35, 2.62, .42, 1); for (let k = 0; k < 1; k++) { s.paint({ c: 0x8a5a40, rough: .9 }); s.at(q * 2.35, -.02, .5, () => s.lathe([[.24, 0], [.33, .5], [.36, .5], [.36, .56], [.28, .56]], 10, { soft: 30 })); s.paint({ c: 0x3f5a2a, s: LEAF, rough: .95 }); bush(s, q * 2.35, .5, .5, .36, .75, 41 + q); } }
}
const RING: P2[] = [[-X, Z], [X, Z], [X, -Z], [-X, -Z]], CLOTHS = [[0x6e2c38, 0xcfc8ba], [0x2f4068], [0x3a6049, 0xcfc8ba], [0xb4793f], [0x55779a, 0xd2cbbb], [0xcfc8ba, 0x6e2c38], [0x2f4068, 0xbd9c4c], [0xd2cdc2], [0x48548a, 0xd2cdc2], [0x82464f, 0xd4cdc0]];

function house(s: Shape) {
  const lod = s.lod, WALK = -.82, path: P2[] = [[-6.6, -Z], [-X, -Z], [-X, Z], [X, Z], [X, Z - 3.2]];
  if (lod > 1) { s.paint(RED); s.prism(RING, -6, 5.7, { top: false }); far(s, RING, FRIEZE, TOP, 4.2, 4.2, { ...RED, s: PLAIN }, [.36, .66], .5); s.paint(CLAY); s.at(0, 0, 0, () => mould(s, path.slice(1, 4), 6.1, [[.12, 0], [.12, .9]], false)); s.paint(DARK); s.prism(offset(RING, .3), TOP, 16.9, { top: false }); s.paint(EDGE); s.prism(offset(RING, 1.35), 17.1, 17.65, { bottom: true }); s.paint({ c: 0x25304e }); s.box(-X - 1, 4.6, 0, 2, 1.9, 6, ''); return; }
  // ---- Powell Street: two arches, five in the middle, which stands forward a little, two arches
  on(s, [-X, -Z], [-X, Z], l => {
    const m = l / 2, A = [2.65, 6.1], M = [-7.1, -3.55, 0, 3.55, 7.1].map(v => v + m), B = [l - 6.1, l - 2.65], a = 8.4, b = l - 8.4, small: Col[] = [[2.1, .7], [4.4, .7], [6.8, .75, 9.0, 11.0], [12.1, .75], [l - 12.1, .75], [l - 6.8, .75], [l - 3, .75]];
    storeys(s, 0, a, A); storeys(s, b, l, B); s.at(0, 0, .12, () => storeys(s, a, b, M)); s.paint(RED); for (const [x, q] of [[a, -1], [b, 1]]) s.quad([x, -6, q < 0 ? 0 : .12], [x, -6, q < 0 ? .12 : 0], [x, TOP, q < 0 ? .12 : 0], [x, TOP, q < 0 ? 0 : .12]);
    rows(s, 0, a, -6, 11.7, 1, small, 9.0, 11.1, SMALL); rows(s, b, l, -6, 11.7, 1, small, 9.0, 11.1, SMALL); s.at(0, 0, .12, () => { rows(s, a, m - 2.2, -6, 11.7, 1, small, 9.0, 11.1, SMALL); rows(s, m + 2.2, b, -6, 11.7, 1, small, 9.0, 11.1, SMALL); });
    s.at(m, WALK, .12, () => door(s)); s.at(m, 0, .12, () => { awning(s, 6.4, 4.75, 6.75, 2.1); s.at(0, 10.35, 0, () => eagle(s)); if (!lod) { s.paint(CLAY); s.at(0, 14.75, .1, () => { s.lathe([[0, -.55], [.26, -.25], [.34, .15], [.24, .5], [0, .62]], 9, { soft: 70 }); s.at(0, .5, .1, () => s.lathe([[.2, 0], [.26, .1], [.1, .28], [0, .3]], 7, { soft: 60 })); }, 0, [1, 1, .5]); } });
    for (const x of [(A[0] + A[1]) / 2, m - 5.3, m - 1.8, m + 1.8, m + 5.3, (B[0] + B[1]) / 2]) s.at(0, 0, x > a && x < b ? .12 : 0, () => diamond(s, x, UP + SPRING + .75));
    ivy(s, .3, m - 3.4, x => -1.75 + x * .047, x => 3.3 + Math.sin(x * 1.3) * .35 + Math.sin(x * .47 + 2) * .5, [[1.65, 2.55, 2.85, 5.25], [3.95, 4.85, 2.85, 5.25], [6.35, 7.25, 2.85, 5.25], [11.6, 12.6, 2.85, 5.25]], 3); if (!lod) for (let k = 0; k < 6; k++) { s.paint({ c: 0x4a6a2c, s: LEAF, rough: .95 }); bush(s, 1.6 + k * 2.1, -1.75 + (1.6 + k * 2.1) * .047 - .1, .42, .5, .95, 60 + k); }
    for (let k = 0; k < 11; k++) { if (k === 5) continue; const x = m + (k - 5) * 3.05 + (k < 5 ? -.6 : .6); banner(s, x, 6.65, .15, CLOTHS[(k * 3 + 1) % CLOTHS.length]); } for (const [x, c] of [[-4.9, [0x2f4068]], [2.1, undefined]] as [number, number[] | undefined][]) if (!lod) s.at(m + x, 7.6, .15, () => banner(s, 0, 0, 0, c), 0, 1.4);
  });
  // ---- California Street: four arches; the two upper ones by the corner are walled up
  on(s, [-X, Z], [X, Z], l => {
    storeys(s, 0, l, [3.12, 7.58, 12.02, 16.48], 2); const up: Col[] = [[3, .95], [7.6, .85], [9.8, .6], [11.9, .6], [16.4, .85]], low: Col[] = [[7.6, .8], [10, .8], [12.2, .8], [16.5, .8]]; rows(s, 0, l, 3.3, 2.4, 1, up, .75, 2.2, SMALL); rows(s, 0, l, -.3, 3.6, 1, low, 1.35, 2.95, SMALL); s.paint(RED); plain(s, 0, l, -7, -.3);
    for (const x of [5.35, 9.8, 14.25]) diamond(s, x, UP + SPRING + .75);
    ivy(s, .9, l - .3, x => -.1 - x * .14, x => 2.6 + Math.sin(x * 1.1) * .4 + Math.sin(x * .39 + 4) * .9 + x * .045, [...up.map(c => [c[0] - c[1] / 2 - .15, c[0] + c[1] / 2 + .15, 3.95, 5.7]), ...low.map(c => [c[0] - c[1] / 2 - .12, c[0] + c[1] / 2 + .12, .95, 2.85])], 9);
  });
  // ---- the drive between the houses, and the back
  on(s, [X, Z], [X, -Z], l => { const c: Col[] = Array.from({ length: 9 }, (_, k) => [2.4 + k * 3.95, k % 4 === 2 ? .9 : 1.35]), W: Look = { ...SMALL, trim: undefined }; rows(s, 0, l, -7, 3.7, 1, c, 9, 9, W); rows(s, 0, l, -3.3, 4.4, 1, c.filter((_, k) => k % 2), 1, 2.8, W); rows(s, 0, l, 1.1, 4.9, 1, c, 1.6, 3.6, W); rows(s, 0, l, 6, 4.9, 1, c, 1.3, 3.5, W); rows(s, 0, l, 10.9, 6.7, 1, c, .7, 2.9, W); });
  s.paint(RED); on(s, [X, -Z], [-X, -Z], l => plain(s, 0, l, -7, 17.6));
  // ---- bands: carved frieze, sill, bricks on end under the upper row, corbels, the cornice on its brackets
  const c = path.slice(1, 4); s.paint(CLAYWORK); mould(s, c, FRIEZE, [[.13, 0], [.13, .46]], false); s.paint(CLAY); mould(s, c, FRIEZE, [[.0, -.1], [.17, -.06], [.17, 0], [.13, 0]], false); mould(s, c, FRIEZE + .46, [[.13, 0], [.19, .03], [.19, .1], [0, .12]], false); mould(s, c, LOW - .3, [[0, 0], [.14, .04], [.14, .12], [.24, .16], [.24, .24], [0, .28]], false);
  if (!lod) { s.paint(BARE); for (const [a, b] of [[c[0], c[1]], [c[1], c[2]]]) on(s, a, b, l => { s.at(0, 0, .12, () => { s.box(l / 2, STRING, .02, l - 2, .06, .1, 'b'); const n = Math.floor((l - 2) / .22); for (let k = 0; k < n; k++) s.box(1 + (k + .5) * (l - 2) / n, STRING - .13, .02, .11, .13, .08, 'btu'); }); }); s.paint({ c: 0xc6b190, rough: .8, glow: .2 }); on(s, c[0], c[1], l => quoins(s, l, LOW, STRING - .1, -1, .15, .5)); on(s, c[1], c[2], () => quoins(s, 0, LOW, STRING - .1, 1, .15, .5)); s.paint(BARE); blocks(s, c, TOP - .1, .2, .5, .14, .4, false); }
  s.paint(RED); mould(s, path, TOP - .02, [[.002, 0], [.002, .55]], false); s.paint(BARE); mould(s, path, TOP + .4, [[.0, 0], [.2, 0], [.2, .12]], false); s.paint(DARK); mould(s, path, TOP + .5, lod ? [[.2, 0], [.34, .3], [.34, .85], [1.3, .9]] : [[.2, 0], [.27, .06], [.27, .42], [.36, .46], [.36, 1.02], [1.32, 1.08]], false);
  if (!lod) { s.paint({ ...DARK, c: 0x66594c }); blocks(s, path, TOP + .6, .13, .3, .4, .24, false); path.slice(1).forEach((b, k) => on(s, path[k], b, l => { const out = k === 0 || k === 3 ? 0 : 1, n = Math.max(2, Math.round((l + out) / .98)); for (let i = 0; i <= n; i++) { const x = (i / n) * (l + out) - out / 2; s.paint(DARK); s.box(x, EAVE - .48, .72, .17, .42, .95, 'bt'); s.box(x, EAVE - .72, .5, .17, .25, .42, 'bt'); s.paint({ c: 0x9c8a70, rough: .8 }); s.box(x, EAVE - .4, 1.2, .2, .2, .06, 'b'); } })); }
  s.paint(EDGE); mould(s, path, EAVE - .07, [[1.32, 0], [1.38, .03], [1.38, .24], [1.46, .3], [1.46, .42]], false); s.paint({ c: 0xb9bab4, rough: .6, metal: .3 }); mould(s, path, EAVE + .35, [[1.46, 0], [1.46, .08], [-.5, .3], [-.5, -.7]], false);
  // ends of the cornice
  for (const [p, n, q] of [[path[0], [0, -1], 1], [path[4], [1, 0], -1]] as [P2, P2, number][]) { const f = (o: number, y: number): V => [p[0] + n[0] * o, y, p[1] + n[1] * o]; s.paint(DARK); s.sheet(f(0, TOP + .5), f(.34, TOP + .5), f(.36, EAVE - .1), f(0, EAVE - .1)); s.paint(EDGE); s.sheet(f(0, EAVE - .12), f(1.38, EAVE - .1), f(1.46, EAVE + .43), f(0, EAVE + .55)); void q; }
  lid(s, RING, ROOF, EAVE + .5, .5, RED, TAR);
  s.paint({ ...RED, c: 0x8b6a5e }); s.box(5.6, ROOF, 11.6, 4.2, 3.4, 4, 'u'); s.paint({ c: 0xa6a49b, rough: .8 }); s.box(6.8, ROOF, 1.5, 2.2, 2.6, 5.5, 'u'); s.box(-5.4, ROOF, -6, 2.4, 2.8, 2.6, 'u'); s.box(0, ROOF, 2.4, 1.6, 2.1, 1.6, 'u'); if (!lod) { s.paint({ c: 0x82827d, rough: .7, metal: .3 }); for (const [x, z] of [[-3, -12], [2, -10], [4, -4], [-2, 8]]) { s.box(x, ROOF, z, 1.1, .9, 1.1); s.rod([x + 1.6, ROOF, z], [x + 1.6, ROOF + 1.2, z], .14, 8); } }
  for (let k = 0; k < 4; k++) { const a = offset(RING, -.7)[k], b = offset(RING, -.7)[(k + 1) % 4]; s.fence(a, b, .8); }
}
/** The low house below: brick, two storeys over the falling street, a bronze resting in front of its middle. x from its own middle. */
function annex(s: Shape) {
  const lod = s.lod, W = 8.55, F = 15.6, D = -21, H = 5.3, R: P2[] = [[-W, F], [W, F], [W, D], [-W, D]], P: Paint = { ...RED, c: 0x7a5247 };
  if (lod > 1) { far(s, R, -13, H, 3.4, 4.5, { ...P, s: PLAIN }, [.4, .4], .4); s.paint(TAR); s.flat(R, H); return; }
  const L: Look = { ...SMALL, wall: P, trim: undefined, sill: CLAY, sash: { c: 0x41454a, s: GRID, win: [.84, .9, .2], glow: .6 }, cut: [3, 2], head: .3 };
  on(s, R[0], R[1], l => {
    const m = l / 2; rows(s, 0, l, .5, 4.8, 1, [[2.2, 1.9], [5.3, 1.9], [m, 1.9], [l - 5.3, 1.9], [l - 2.2, 1.9]], .9, 3.1, L); rows(s, 0, m - 2, -4, 4.5, 1, [[2.2, 1.5], [5.1, 1.5]], 1.2, 3.1, L); s.paint(P); plain(s, 0, m - 2, -12, -4); plain(s, m + 2, l, -12, -6.6); s.at(m, 0, 0, () => { s.paint(P); s.arch(-2, 2, -4.1, .5, 0, 1.25, -1.6, .8, lod ? 5 : 12); s.paint({ ...P, ao: .7 }); s.quad([-2, -4.1, -.8], [2, -4.1, -.8], [2, .5, -.8], [-2, .5, -.8]); s.paint(P); plain(s, -2, 2, -12, -4.1); s.paint(CLAY); if (!lod) archivolt(s, 0, 1.25, 1.55, -1.6, .08, 12); });
    // the way into the garage at the low end
    const g0 = l - 5.4, g1 = l - 1; s.paint(P); plain(s, m + 2, g0, -6.6, .5); plain(s, g1, l, -6.6, .5); plain(s, g0, g1, -2.9, .5); s.paint({ ...P, ao: .6 }); s.box((g0 + g1) / 2, -6.7, -.3, g1 - g0, 3.8, .02, 'bu'); s.paint({ c: 0x4e4a45, rough: .6, metal: .3 }); for (let k = 0; k < (lod ? 1 : 8); k++) s.box((g0 + g1) / 2, -6.7 + k * .475, -.26, g1 - g0, lod ? 3.8 : .45, .05, 'bu'); s.paint(CLAY); s.box((g0 + g1) / 2, -2.95, .06, g1 - g0 + .5, .28, .14, 'b');
    if (!lod) { lantern(s, m - 2.6, -2.2, .35, .8); lantern(s, m + 2.6, -2.2, .35, .8); ivy(s, .2, 1.3, () => -3.6, x => -1 + x, [], 71); }
  });
  on(s, R[1], R[2], l => { s.paint(P); plain(s, 0, l, -14, -4); rows(s, 0, l, -4, 4.5, 1, Array.from({ length: 8 }, (_, k) => [3 + k * 4.4, 1.5] as Col), 1.3, 3, L); rows(s, 0, l, .5, 4.8, 1, Array.from({ length: 8 }, (_, k) => [3 + k * 4.4, 1.5] as Col), .9, 3, L); });
  on(s, R[2], R[3], l => { s.paint(P); plain(s, 0, l, -14, H); }); on(s, R[3], R[0], l => { s.paint(P); plain(s, 0, l, -12, .5); rows(s, 0, l, .5, 4.8, 1, Array.from({ length: 6 }, (_, k) => [4 + k * 5.7, 1.4] as Col), 1.4, 3, L); });
  s.paint(CLAY); mould(s, [R[3], R[0], R[1], R[2]], .5, [[0, 0], [.1, .04], [.1, .26], [0, .3]], false); mould(s, R, H - .32, [[0, 0], [.16, .05], [.16, .32], [0, .33]]); if (!lod) { s.paint({ ...P, s: PLAIN, c: 0x6c483f }); blocks(s, [R[0], R[1]], H - .75, .2, .36, .12, .42, false); }
  lid(s, R, H - .75, H, .35, P, TAR); s.paint({ c: 0xa9a79e, rough: .8 }); s.box(3, H - .75, -4, 3, 1.9, 4, 'u'); s.box(-4, H - .75, -13, 2.2, 1.5, 2.2, 'u');
  // the bronze on its block (own figure, sitting on a rock)
  if (!lod) s.at(-.35, -4.55, F + .55, () => {
    s.paint({ c: 0xa39d90, rough: .9 }); s.box(0, -.6, 0, 1.1, 1.55, .9); s.box(0, .95, 0, 1.2, .1, 1, ''); s.paint({ c: 0x3f4a3f, rough: .5, metal: .5 }); s.at(-.1, 1.05, -.12, () => s.lathe([[.42, 0], [.36, .2], [.3, .42], [.12, .5], [0, .5]], 7, { flat: true }));
    const j = (p: V, q: V, a: number, b: number) => s.rod(p, q, a, 7, b); j([-.1, 1.52, -.05], [-.02, 2.05, .1], .17, .19); j([-.02, 2.02, .1], [.02, 2.14, .13], .08, .06); s.at(.04, 2.13, .17, () => s.lathe([[0, 0], [.09, .06], [.105, .14], [.07, .23], [0, .26]], 8, { soft: 70 })); j([-.02, 1.55, 0], [.2, 1.5, .4], .11, .08); j([.2, 1.5, .4], [.16, 1.08, .42], .08, .05); j([-.18, 1.55, 0], [-.18, 1.35, .45], .11, .08); j([-.18, 1.35, .45], [-.28, 1.06, .22], .08, .05); j([.15, 1.97, .1], [.3, 1.65, .15], .065, .05); j([.3, 1.65, .15], [.2, 1.53, .38], .05, .04); j([-.2, 1.97, .08], [-.38, 1.68, -.08], .065, .05); j([-.38, 1.68, -.08], [-.32, 1.42, -.05], .05, .04); s.bar([.16, 1.08, .4], [.17, 1.06, .56], .08, .07); s.bar([-.28, 1.06, .22], [-.26, 1.06, .38], .08, .07);
  }); if (!lod) s.solid(-.35, F + .55, .7);
  const f = offset(R, -.7); for (let k = 0; k < 4; k++) s.fence(f[k], f[(k + 1) % 4], .8);
}
export const club: Landmark = { name: 'Powell Street Club', x: 2516.75, z: -2479.4, y: 72.6, yaw: 9.2, r: 30, h: 21, near: 260, mid: 1500, build(s) { house(s); s.at(24.75, 0, 0, () => annex(s)); } };

/* ---------- The small yellow house. y = 0 is the pavement on California Street, z looks north. ---------- */
const YELLOW: Paint = { c: 0xcdb67c, rough: .85, glow: .2 }, WHITE: Paint = { c: 0xe7dfcd, rough: .75, glow: .3 }, STONE: Paint = { c: 0xc6ae74, s: ASHLAR, win: [1.1, .42], rough: .85, glow: .2 };
const YL: Look = { wall: YELLOW, sash: { c: 0x3c4147, s: GRID, win: [.84, .9, .2], glow: .7 }, deep: .22, sill: WHITE, trim: WHITE, cut: [2, 1], head: .5 };
export const yellowhouse: Landmark = {
  name: 'California Street House', x: 2325.5, z: -2397, y: 87.3, yaw: 189.2, r: 12, h: 14, near: 200, mid: 900,
  build(s) {
    const lod = s.lod, W = 3.33, F = 9.65, E = 10.4, H = 13.3, R: P2[] = [[-W, F], [W, F], [W, -F], [-W, -F]], S: P2[] = [[-W, F - 1.6], [W, F - 1.6], [W, -F], [-W, -F]];
    if (lod > 1) { far(s, R, -7, E, 2.2, 3.4, { ...YELLOW, s: PLAIN }, [.42, .5]); far(s, S, E, H, 2.2, 3, { ...YELLOW, s: PLAIN }, [.4, .5]); s.paint(TAR); s.flat(S, H); s.flat(R, E); return; }
    on(s, R[0], R[1], l => {
      const m = l / 2, c: Col[] = [[1.25, 1.05], [m, 1.15], [l - 1.25, 1.05]], g = (x: number, w: number): Col => [x, w]; s.paint(STONE); plain(s, 0, l, -7, 0); rows(s, 0, m - .85, 0, 3.6, 1, [g(1.3, 1.15)], .9, 2.8, { ...YL, wall: STONE }); rows(s, m + .85, l, 0, 3.6, 1, [g(l - 1.3, 1.15)], .9, 2.8, { ...YL, wall: STONE });
      s.at(m, 0, 0, () => { s.paint(STONE); s.arch(-.85, .85, .1, 3.6, 0, .6, 2.2, .7, lod ? 4 : 10); plain(s, -.85, .85, 0, .1); s.paint({ c: 0x2d4238, rough: .45 }); s.quad([-.6, .1, -.7], [.6, .1, -.7], [.6, 2.2, -.7], [-.6, 2.2, -.7]); s.paint(WARM); s.pane(0, .6, 2.2, 2.2, -.7, [1, 1], lod ? 4 : 10); if (lod) return; for (const q of [-1, 1]) for (const y of [.35, 1.15]) { s.paint({ c: 0x243730, rough: .5 }); s.box(q * .29, y, -.68, .4, .65, .04, 'b'); } s.paint(WHITE); for (const q of [-1, 1]) column(s, q * .86, .1, .32, .13, 2.75); s.box(0, 2.85, .3, 2.1, .3, .62, 'b'); s.box(0, 3.15, .3, 2.3, .1, .74, ''); rail(s, [-1.05, .56], [1.05, .56], 3.25, .62, .16); s.paint({ c: 0xaaa498, rough: .9 }); s.box(0, -.5, .35, 1.6, .6, 1.1); lantern(s, -.42, 2.35, .3, .5); });
      rows(s, 0, l, 3.6, 3.5, 1, c, .85, 2.75, YL); rows(s, 0, l, 7.1, 3.3, 1, c, .75, 2.4, YL); s.paint(WHITE); s.box(m, 3.5, .07, l, .22, .14, 'b');
      if (!lod) { for (const [x, w] of c as P2[]) { s.box(x, 6.5, .1, w + .45, .12, .24, 'b'); s.quad([x - w / 2 - .22, 6.62, .2], [x + w / 2 + .22, 6.62, .2], [x, 6.98, .2], [x, 6.98, .2]); s.box(x, 6.62, .08, w * .5, .14, .14, 'b'); } for (const x of [.24, l - .24, m - 1.03, m + 1.03]) { s.box(x, 9.75, .1, .44, .26, .2, 'b'); s.box(x, 3.72, .1, .4, .24, .2, 'b'); } } for (const x of [.24, l - .24, m - 1.03, m + 1.03]) s.box(x, 3.72, .06, .3, 6.3, .12, 'bu');
    });
    s.paint(WHITE); const p: P2[] = [[-W, F - 1.5], [-W, F], [W, F], [W, F - 1.5]]; mould(s, p, 10, [[0, 0], [.12, .04], [.12, .3], [.5, .4], [.5, .55], [.62, .68], [0, .76]], false); if (!lod) blocks(s, [p[1], p[2]], 10.2, .13, .18, .3, .28, false); rail(s, [-W + .1, F - .1], [W - .1, F - .1], 10.74, .75, .2); s.paint(TAR); s.flat([[-W, F], [W, F], [W, F - 1.6], [-W, F - 1.6]], 10.7);
    on(s, S[0], S[1], l => rows(s, 0, l, 10.7, 2.6, 1, [[1.3, 1.1], [l / 2, 1.1], [l - 1.3, 1.1]], .4, 1.9, YL)); on(s, S[2], S[3], l => { s.paint(YELLOW); plain(s, 0, l, -7, -.4); rows(s, 0, l, -4, 3.42, 5, [[1.7, 1.3], [l - 1.7, 1.3]], .9, 2.5, { ...YL, trim: undefined }); });
    for (const q of [0, 1]) { const a = q ? S[3] : S[1], b = q ? S[0] : S[2]; s.paint({ ...YELLOW, c: 0xb9a678 }); on(s, a, b, l => plain(s, 0, l, -7, H)); on(s, q ? S[0] : R[1], q ? R[0] : S[1], l => plain(s, 0, l, -7, 10.7)); }
    s.paint(WHITE); mould(s, S, H - .35, [[0, 0], [.2, .1], [.24, .35], [0, .36]]); lid(s, S, H - .3, H, .25, YELLOW, TAR); s.paint({ c: 0x9b6a50, rough: .9 }); s.box(-2.3, H - .3, -3, .8, 1.7, 1.2); s.paint({ c: 0x9aa0a2, s: GRID, win: [.9, .9, .4], glow: .3 }); s.box(1.2, H - .3, 0, 1.3, .5, 1.8);
    if (!lod) irons(s, [[-W + .2, F + .28], [-1.15, F + .28]], 0, .9); if (!lod) irons(s, [[1.15, F + .28], [W - .2, F + .28]], 0, .9);
    const f = offset(R, -.7); for (let k = 0; k < 4; k++) s.fence(f[k], f[(k + 1) % 4], .8); void dist; void figure;
  }
};
