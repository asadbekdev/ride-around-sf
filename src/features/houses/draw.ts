/** Draws the houses that house.ts has decided on: `detail` for close by (D solid, K see-through things such as railings), `plain` for further off and for shadows. */
import earcut from 'earcut'; import { CASE, CELL, CLAP, CONC, DARK, DOOR, FIXED, GARAGE, GLASS, GRAVEL, HUNG, LITES, METAL, Out, PAINT, ASPH, BRICK, SCALE, SLAT, SLIDER, STUCCO, TILE, TRIPLE, holes, wall } from './emit';
import { DECO, EDW, House, ITAL, MARINA, NEW, QUEEN, STICK, SUNSET, type Col, type Front } from './house'; import { blend, dim, paint } from './paint';
/** Patterns of the see-through sheets. */
export const BARS = 0, SPINDLE = 1, LADDER = 2, LACE = 3, GLASSRAIL = 4;
let H: House, D: Out, K: Out, near = true;
const byte = (v: number) => v < 0 ? 0 : v > 255 ? 255 : v | 0, word = (id: number, a = 0, b = 0, s = 0) => id | byte(a) << 8 | byte(b) << 16 | byte(s) << 24;
const seed = (k: number) => H.seed(k) * 255;
const lum = (p: number) => (p & 255) * .3 + (p >> 8 & 255) * .59 + (p >> 16 & 255) * .11;
const BLACK = paint([44, 44, 46]), IRON = paint([58, 58, 60]), GREY = paint([150, 149, 145]), PALE = paint([206, 203, 194]), CLAY = [paint([176, 104, 74]), paint([160, 90, 62]), paint([186, 120, 88])];
// ---------------------------------------------------------------- windows
let count = 0;
/** One window with everything round it, in the wall at w. The hole for it must have been cut with `cut`. */
function cut(a: number, b: number, s: number, t: number) { const c = H.cw; holes.add(a - c, b + c, s - .09, t + (c ? c * 1.25 : 0)); }
function pane(o: Out, a: number, b: number, s: number, t: number, w: number, pat: number, sash = H.sash) { o.col = sash; o.mat = word(GLASS + pat, (b - a) * 50, (t - s) * 50, H.seed(200 + count++) * 255); o.rect(a, b, s, t, w); }
function win(o: Out, a: number, b: number, s: number, t: number, w: number, pat: number, hood: number, arched = false) {
  const c = H.cw, d = H.cd, r = H.rd, t1 = t + c * 1.25, a0 = a - c, b1 = b + c, m = word(PAINT, 0, 0, seed(3)); o.room(200);
  pane(o, a, b, s, t, w - r, pat);
  if (c) {
    o.paint(H.trim, m); o.rect(a0, a, s, t1, w + d); o.rect(b, b1, s, t1, w + d); o.rect(a, b, t, t1, w + d); o.side(-1, a0, s, t1, w, w + d); o.side(1, b1, s, t1, w, w + d); if (!hood) o.flat(1, t1, a0, b1, w, w + d);
    o.light(.62); o.side(1, a, s, t, w - r, w + d); o.side(-1, b, s, t, w - r, w + d); o.light(.5); o.flat(-1, t, a, b, w - r, w + d); o.light(1); o.box(a0 - .035, b1 + .035, s - .09, s, w - r, w + d + .06, 61);
    if (hood) { const q = t1 + (hood === 3 ? .13 : .02); if (hood === 3) { o.rect(a0, b1, t1, q, w + d); o.side(-1, a0, t1, q, w, w + d); o.side(1, b1, t1, q, w, w + d); } o.box(a0 - .06, b1 + .06, q, q + .075, w, w + d + .1, 61); if (hood === 3) for (const u of [a0 + .04, b1 - .04]) o.box(u - .035, u + .035, q - .15, q, w + d, w + d + .08, 45); if (hood === 2) { const u = (a0 + b1) / 2, v = q + .075, z = w + d + .08; o.tri(a0 - .05, v, z, b1 + .05, v, z, u, v + .2, z); o.quad(b1 + .06, v, z, b1 + .06, v, w, u, v + .22, w, u, v + .22, z); o.quad(a0 - .06, v, w, a0 - .06, v, z, u, v + .22, z, u, v + .22, w); } }
  } else {
    o.paint(H.body, word(H.mBody === CLAP ? PAINT : H.mBody, 0, 0, seed(3))); o.light(.62); o.side(1, a, s, t, w - r, w); o.side(-1, b, s, t, w - r, w); o.light(.5); o.flat(-1, t, a, b, w - r, w); o.light(1); o.paint(H.trim, m); o.box(a - .05, b + .05, s - .09, s, w - r, w + (H.kind > 1 ? .025 : .06), 61);
  }
  if (arched) arch(o, a, b, t, w, .5, c ? H.trim : H.body, c ? PAINT : H.mBody, c ? d : 0);
}
/** Fills the upper corners of an opening so that it ends in a round arch (flat: 0..1, how round). */
function arch(o: Out, a: number, b: number, t: number, w: number, round: number, col: number, mat: number, d = 0) {
  const h = (b - a) / 2, u = (a + b) / 2, r = h * (round > .9 ? 1 : .62), n = 5; o.paint(col, word(mat, 0, 0, seed(3))); o.room(120); let pu = 1, pv = 0;
  for (let k = 1; k <= n; k++) { const g = k / n * Math.PI / 2, qu = Math.cos(g), qv = Math.sin(g), y0 = t - r + pv * r, y1 = t - r + qv * r; o.light(1); o.poly4(u - h * pu, y0, u - h * qu, y1, u - h * qu, t, u - h * pu, t, w + d); o.poly4(u + h * qu, y1, u + h * pu, y0, u + h * pu, t, u + h * qu, t, w + d); o.light(.5); o.quad(u - h * pu, y0, w + d, u - h * pu, y0, w - .12, u - h * qu, y1, w - .12, u - h * qu, y1, w + d); o.quad(u + h * qu, y1, w + d, u + h * qu, y1, w - .12, u + h * pu, y0, w - .12, u + h * pu, y0, w + d); pu = qu; pv = qv; } o.light(1);
}
/** A row of k windows between a and b on one floor, wall and all. */
function row(o: Out, a: number, b: number, v0: number, v1: number, y: number, k: number, wide: boolean, f: number, small = false) {
  const L = b - a, s = y + (small ? Math.max(H.sill, H.fh - H.head - 1.25) : H.sill), t = y + H.fh - H.head; o.paint(H.body, word(H.mBody, 0, 0, seed(3))); if (!k || L < .6 || t - s < .5) { holes.n = 0; o.room(8); o.rect(a, b, v0, v1, 0); return; }
  const c = H.cw, room = L / k - c * 2 - .16; let w = wide ? Math.min(room - .1, H.kind === 1 ? 2.6 : H.kind === 2 ? 2.4 : 2.9) : small ? Math.min(H.kind > 1 ? 1.1 : .72, room) : Math.min(H.ww, room); const trio = wide && H.trio && w > 1.9; if (trio) { k = 3; w = Math.min(.68, w / 3.4); } if (w < .34) { o.room(8); o.rect(a, b, v0, v1, 0); return; } const pat = trio ? CASE : wide && H.kind === 1 && w > 1.7 ? TRIPLE : wide && H.kind === 2 && w > 2 ? SLIDER : H.pat, step = trio ? w + .2 : L / k, first = trio ? (a + b) / 2 - step * 1.5 : a; holes.n = 0;
  for (let i = 0; i < k; i++) { const u = first + step * (i + .5); cut(u - w / 2, u + w / 2, s, t); } wall(o, a, b, v0, v1); for (let i = 0; i < k; i++) { const u = first + step * (i + .5); win(o, u - w / 2, u + w / 2, s, t, 0, pat, f === H.n - 1 && H.hood === 2 && H.style === QUEEN ? 1 : H.hood, !!H.arch && (trio || wide || H.style === MARINA) && (trio || f === H.n - 1)); } if (wide && H.iron && f >= (H.n > 1 ? 1 : 0)) { const m = (a + b) / 2, q = Math.min(L / 2 - .1, trio ? step * 1.5 + .1 : w / 2 + .15); o.paint(H.trim, word(PAINT, 0, 0, seed(3))); o.room(40); o.box(m - q, m + q, s - .2, s - .1, 0, .3, 61); K.frame(o.ox, o.oz, o.ux, o.uz); K.room(24); K.paint(IRON, word(BARS, 0, 0, seed(3))); K.uvs(m - q, m + q, s - .1, s + .55, .28, q * 18, 1); sheet(m - q, .28, s - .1, m - q, 0, s - .1, .65, .3); sheet(m + q, 0, s - .1, m + q, .28, s - .1, .65, .3); }
}
// ---------------------------------------------------------------- bays
const EX = new Float64Array(4), EW = new Float64Array(4);
/** Corner points of a bay, left to right. */
function shape(c: Col) { EX[0] = c.a; EW[0] = 0; EX[1] = c.a + c.s; EW[1] = c.d; EX[2] = c.b - c.s; EW[2] = c.d; EX[3] = c.b; EW[3] = 0; }
function seat(o: Out, f: Front) { const r = f.run; o.frame(r.x, r.z, r.ux, r.uz); }
function facet(o: Out, f: Front, i: number) { const r = f.run, du = EX[i + 1] - EX[i], dw = EW[i + 1] - EW[i], l = Math.sqrt(du * du + dw * dw), ux = (r.ux * du - r.uz * dw) / l, uz = (r.uz * du + r.ux * dw) / l; o.frame(r.x + r.ux * EX[i] - r.uz * EW[i], r.z + r.uz * EX[i] + r.ux * EW[i], ux, uz); return l; }
const lowTop = (y: number) => y + H.fh - H.head + .34;
function bay(o: Out, f: Front, c: Col, cap: number) {
  shape(c); const r = f.run, n = H.n, ground = c.down ? H.b.base : H.y1 - .14, last = c.low ? n - 1 : n; let y1 = cap;
  if (c.low) y1 = lowTop(H.y1 + (n - 1) * H.fh);
  for (let i = 0; i < 3; i++) {
    shape(c); const l = facet(o, f, i), front = i === 1, k = front ? (c.wide ? 1 : Math.max(1, Math.round(l / 1.32))) : c.s > .3 && l > .7 ? 1 : H.kind === 3 && c.d > .7 && l > .65 ? 0 : 0;
    if (c.down) { const g = H.pave(r.x + r.ux * (c.a + c.b) / 2 - r.uz * c.d, r.z + r.uz * (c.a + c.b) / 2 + r.ux * c.d), h = H.y1 - g; o.paint(H.base, word(H.mBase, 0, 0, seed(3))); if (h > 1.5 && k) { const w = Math.min(.8, l - .4), t = H.y1 - .35, s = Math.max(t - 1.1, g + .35); holes.n = 0; cut(l / 2 - w / 2, l / 2 + w / 2, s, t); wall(o, 0, l, ground, H.y1); win(o, l / 2 - w / 2, l / 2 + w / 2, s, t, 0, HUNG, 0); } else { o.room(8); o.rect(0, l, ground, H.y1, 0); } }
    for (let q = 0; q < n; q++) { const y = H.y1 + q * H.fh; row(o, 0, l, q ? y : c.down ? y : ground, q === n - 1 ? y1 : y + H.fh, y, k, c.wide && front, q); if (H.kind === 0 && front && q < n && H.style !== EDW) { const p = H.sill - .3; if (p > .25) { o.paint(H.accent, word(PAINT, 0, 0, seed(3))); o.room(60); const e = .16; o.box(e, l - e, y + .16, y + .16 + p, 0, .025, 61); } } }
  }
  if (H.kind === 0) for (let i = 0; i < 3; i++) { shape(c); const l = facet(o, f, i), w = .1; if (l < .4) continue; o.room(16); o.paint(H.trim, word(PAINT, 0, 0, seed(3))); o.rect(i ? 0 : .0, w, ground, y1, .028); o.rect(l - w, l, ground, y1, .028); o.side(1, w, ground, y1, 0, .028); o.side(-1, l - w, ground, y1, 0, .028); }
  seat(o, f); o.room(60); const s = c.s, d = c.d, a = c.a, b = c.b;
  if (!c.down) { o.paint(H.trim, word(PAINT, 0, 0, seed(3))); o.light(.5); o.quad(b - s, ground, d, a + s, ground, d, a, ground, 0, b, ground, 0); o.light(1); }
  if (!c.low) { o.paint(H.roof, word(GRAVEL, 0, 0, seed(3))); o.quad(a + s, y1, d, b - s, y1, d, b, y1, 0, a, y1, 0); }
  else { const e = .16, tile = H.corn === 3 || H.seed(70) < .5, h = tile ? .55 : .12; o.paint(H.trim, word(PAINT, 0, 0, seed(3))); lip(o, c, y1, .1, e); if (tile) o.paint(CLAY[H.seed(71) * 3 | 0], word(TILE, 0, 0, seed(3))); const v = y1 + .1, S = s * 1.1, A = a - e, B = b + e, W = d + e; o.quad(A + S, v, W, B - S, v, W, B - S - .1, v + h, 0, A + S + .1, v + h, 0); if (s) { o.tri(A, v, 0, A + S, v, W, A + S + .1, v + h, 0); o.tri(B - S, v, W, B, v, 0, B - S - .1, v + h, 0); } else { o.quad(A, v, 0, A, v, W, A + .1, v + h, 0, A + .1, v + h, 0); o.quad(B, v, W, B, v, 0, B - .1, v + h, 0, B - .1, v + h, 0); } }
}
/** A flat edge round the top of a low bay. */
function lip(o: Out, c: Col, y: number, h: number, e: number) { const a = c.a - e, b = c.b + e, s = c.s * 1.1, d = c.d + e; o.quad(a, y, 0, a + s, y, d, a + s, y + h, d, a, y + h, 0); o.quad(a + s, y, d, b - s, y, d, b - s, y + h, d, a + s, y + h, d); o.quad(b - s, y, d, b, y, 0, b, y + h, 0, b - s, y + h, d); o.light(.5); o.quad(b - s, y, d, a + s, y, d, a, y, 0, b, y, 0); o.light(1); }
// ---------------------------------------------------------------- the line of a chain of fronts, bays and all
const X = new Float64Array(400), path = new Float64Array(800); let pn = 0;
function put(x: number, z: number) { if (pn && Math.abs(X[pn * 2 - 2] - x) + Math.abs(X[pn * 2 - 1] - z) < .03) return; if (pn < 198) { X[pn * 2] = x; X[pn * 2 + 1] = z; pn++; } }
function along(list: Front[], bays: boolean, closed: boolean) {
  pn = 0; for (const f of list) { const r = f.run, at = (u: number, w: number) => put(r.x + r.ux * u - r.uz * w, r.z + r.uz * u + r.ux * w); at(r.len, 0); if (bays) for (let i = f.cols.length - 1; i >= 0; i--) { const c = f.cols[i]; if ((c.up !== 2 && c.up !== 3) || c.low) continue; at(c.b, 0); at(c.b - c.s, c.d); at(c.a + c.s, c.d); at(c.a, 0); } at(0, 0); }
  for (let i = 0; i < pn; i++) {
    let p = i - 1, q = i + 1; if (closed) { if (p < 0) p = pn - 2; if (q >= pn) q = 1; } let nx = 0, nz = 0, k = 0, ax = 0, az = 0; if (p >= 0) { const dx = X[i * 2] - X[p * 2], dz = X[i * 2 + 1] - X[p * 2 + 1], l = Math.sqrt(dx * dx + dz * dz) || 1; ax = dz / l; az = -dx / l; nx += ax; nz += az; k++; } let dt = 1; if (q < pn) { const dx = X[q * 2] - X[i * 2], dz = X[q * 2 + 1] - X[i * 2 + 1], l = Math.sqrt(dx * dx + dz * dz) || 1, bx = dz / l, bz = -dx / l; if (k) dt = ax * bx + az * bz; nx += bx; nz += bz; k++; }
    const m = k === 2 ? 1 / Math.max(1 + dt, .42) : 1; path[i * 4] = X[i * 2]; path[i * 4 + 1] = X[i * 2 + 1]; path[i * 4 + 2] = nx * m; path[i * 4 + 3] = nz * m;
  }
}
const CORNICE: number[][] = [
  [.02, -.14, .1, -.08, .1, 0, .5, .03, .5, .12, .6, .24, .6, .29, 0, .36],            // heavy, with brackets under it
  [.03, -.12, .12, -.06, .12, -.02, .52, 0, .52, .1, .6, .2, .6, .24, 0, .31],                                // Edwardian
  [0, -.1, .05, -.08, .12, 0, .12, .05, 0, .09],                                                                                // a plain moulding
  [0, -.06, .4, -.02, .4, .05], [0, -.02, .05, -.02, .05, .1, 0, .12], [0, -.01, .03, -.01, .03, .12, 0, .125], [0, -.18, .05, -.18, .05, -.05, .16, 0, .16, .06, 0, .12], [0, -.08, .05, -.08, .05, 0, 0, .03]];
const FAR: number[][] = [[0, -.5, .08, -.12, .55, .03, .6, .29, 0, .36], [0, -.3, .08, -.08, .55, .05, .6, .24, 0, .31], [0, -.06, .12, 0, .12, .05, 0, .09], [0, -.06, .4, -.02, .4, .05], [0, 0, .05, 0, .05, .1, 0, .12], [0, 0, .03, 0, .03, .12, 0, .125], [0, -.12, .16, 0, .16, .06, 0, .12], [0, 0, .05, 0, 0, .03]];
const BELT = [0, -.1, .05, -.08, .09, 0, .09, .05, 0, .08], SKIRT = [0, -.16, .06, -.16, .06, .02, .1, .05, 0, .1];
function crown(o: Out, list: Front[], closed: boolean, full: boolean) {
  const caps = closed ? 0 : 3, m = word(PAINT, 0, 0, seed(3)), q = H.corn, prof = (full ? CORNICE : FAR)[q]; along(list, true, closed); if (pn < 2) return; o.paint(H.trim, m); o.sweep(path, pn, prof, H.yc, caps); if (full && q < 2) { o.sweep(path, pn, q ? [0, -.46, .06, -.46, .06, -.36, .03, -.35] : [0, -.66, .06, -.66, .06, -.52, .02, -.5], H.yc, caps); o.paint(H.frieze, m); o.sweep(path, pn, q ? [.03, -.35, .03, -.12] : [.02, -.5, .02, -.14], H.yc, caps); }
  if (q === 3) { o.paint(CLAY[H.seed(71) * 3 | 0], word(TILE, 0, 0, seed(3))); o.sweep(path, pn, [.42, .04, .42, .1, 0, .56], H.yc, caps); }
  if (!full) return;
  if (q < 2) for (let i = 0; i < pn - 1; i++) {      // brackets, or small blocks
    const x0 = X[i * 2 + 2], z0 = X[i * 2 + 3], dx = X[i * 2] - x0, dz = X[i * 2 + 1] - z0, l = Math.sqrt(dx * dx + dz * dz); if (l < .5) continue; o.frame(x0, z0, dx / l, dz / l); const sp = q ? .38 : H.style === ITAL ? .62 : .8, n = Math.max(1, Math.round((l - .2) / sp)); if (n > 60) continue; o.room(n * 30); o.paint(q ? H.trim : H.seed(72) < .5 ? H.accent : H.trim, m);
    for (let k = 0; k <= n; k++) { const u = n ? .1 + (l - .2) * k / n : l / 2, y = H.yc; if (q) o.box(u - .05, u + .05, y - .14, y, .04, .42, 45); else { o.side(-1, u - .05, y - .42, y + .02, .02, .2); o.side(1, u + .05, y - .42, y + .02, .02, .2); o.box(u - .05, u + .05, y - .17, y + .02, .2, .42, 45); o.rect(u - .05, u + .05, y - .42, y - .17, .2); } }
  }
  if (H.belt || H.kind === 0) { o.paint(H.trim, m); for (let f = H.belt ? 0 : 1; f < H.n; f++) { if (!f) { if (H.shop) continue; along(list, false, closed); } else if (f === 1 || !H.belt) along(list, true, closed); if (f) o.sweep(path, pn, BELT, H.y1 + f * H.fh, caps); } }
}
// ---------------------------------------------------------------- the ground floor
function garage(o: Out, f: Front, a: number, b: number, base: number) {
  const r = f.run, g = (u: number) => H.pave(r.x + r.ux * u - r.uz * .3, r.z + r.uz * u + r.ux * .3), ga = g(a), gb = g(b), lo = Math.min(ga, gb) - .06, top = Math.min((ga + gb) / 2 + 2.14, H.y1 - .22), d = H.kind === 0 ? .16 : .24; o.room(120); const twin = b - a > 3.4 && H.kind === 2 && H.seed(73) < .5;
  const m = (a + b) / 2, s = word(GARAGE, (twin ? m - a - .1 : b - a) * 50, (top - lo) * 50, seed(74)); o.paint(H.garage, s); if (twin) { o.rect(a, m - .1, lo, top, -d); o.rect(m + .1, b, lo, top, -d); o.paint(H.base, word(H.mBase, 0, 0, seed(3))); o.box(m - .1, m + .1, lo, top, -d, 0, 13); } else o.rect(a, b, lo, top, -d);
  o.paint(H.base, word(H.mBase === CLAP ? PAINT : H.mBase, 0, 0, seed(3))); o.light(.55); o.side(1, a, lo, top, -d, 0); o.side(-1, b, lo, top, -d, 0); o.light(.4); o.flat(-1, top, a, b, -d, 0); o.light(1);
  if (H.kind === 0 || (H.kind === 1 && H.cw)) { o.paint(H.trim, word(PAINT, 0, 0, seed(3))); o.box(a - .11, a, lo, top + .13, 0, .03, 29); o.box(b, b + .11, lo, top + .13, 0, .03, 29); o.box(a, b, top, top + .13, 0, .03, 49); }
  return [lo, top];
}
function ground(o: Out, f: Front, base: number) {
  const r = f.run, L = r.len, y1 = H.y1; const list = f.gaps, G: number[] = []; const tops: number[] = []; const col = H.base, mat = word(H.mBase, 0, 0, seed(3));
  for (const g of list) {
    if (g.t === 1) { const q = garage(o, f, g.a, g.b, base); G.push(g.a, g.b, q[0], q[1]); } else if (g.t === 2) { const e = entry(o, f, g.a, g.b); G.push(g.a, g.b, e[0], Math.min(e[1], y1)); tops.push(g.a, g.b, e[1]); }
    else if (g.t === 3) { const gy = H.pave(r.x + r.ux * g.a - r.uz * .3, r.z + r.uz * g.a + r.ux * .3), t = Math.min(y1 - .4, gy + 2.1), s = Math.max(t - 1.05, gy + .5); if (t - s > .4) { const c = H.cw; G.push(g.a - c, g.b + c, s - .09, t + c * 1.25); win(o, g.a, g.b, s, t, 0, H.kind > 1 ? SLIDER : HUNG, 0); } }
    else { const gy = H.pave(r.x + r.ux * g.a - r.uz * .3, r.z + r.uz * g.a + r.ux * .3); o.room(8); o.paint(H.door, word(DOOR, (g.b - g.a) * 50, 105, seed(75))); o.rect(g.a, g.b, gy - .1, gy + 2, -.0); G.push(g.a, g.b, gy - .1, gy + 2); }
  }
  seat(o, f); o.paint(col, mat); holes.n = 0; for (let k = 0; k < G.length; k += 4) holes.add(G[k], G[k + 1], G[k + 2], G[k + 3]); wall(o, 0, L, base, y1); return tops;
}
/** Stairs that stand out of the front, for the scooter to bump into: x0 z0 x1 z1 along the wall, how far out. */
export const stairs: number[] = [];
/** The entrance between a and b. Gives back the foot and the head of the hole it needs. */
function entry(o: Out, f: Front, a: number, b: number): [number, number] {
  const r = f.run, u = (a + b) / 2, near = H.pave(r.x + r.ux * u - r.uz * .3, r.z + r.uz * u + r.ux * .3), out = Math.max(0, H.setback - .15), far = H.pave(r.x + r.ux * u - r.uz * out, r.z + r.uz * u + r.ux * out); let rise = H.y1 - near, vic = H.kind === 0, S = H.kind; o.room(1500);
  let steps = rise > .1 && rise < 3.35 && S < 3 && !H.shop, a1 = 0, b1 = 0; const slope = .62; if (steps && S === 2 && rise > 1.2) steps = false; if (steps && S === 1 && rise > 2 && H.seed(76) < .45) steps = false; if (steps) { const need = rise / slope; a1 = Math.min(out, need); if (a1 < .8) a1 = 0; b1 = need - a1; if (b1 > 3.3) steps = false; }
  const yp = steps ? H.y1 : near, foot = Math.min(near, H.pave(r.x + r.ux * a - r.uz * .3, r.z + r.uz * a + r.ux * .3), H.pave(r.x + r.ux * b - r.uz * .3, r.z + r.uz * b + r.ux * .3)) - .05, top = steps ? Math.min(yp + 2.62, H.y1 + H.fh - .3) : rise > 2.35 ? Math.min(near + 2.45, H.y1 - .25) : Math.min(near + 2.45, H.y1 + H.fh - .3), deep = steps ? b1 + (vic ? 1.05 : .9) : vic ? .95 : S === 1 ? 1.7 : .8, sd = seed(3), trim = word(PAINT, 0, 0, sd), side = vic ? H.body : S === 1 ? H.body : H.base, sm = word(vic ? CLAP : S === 1 ? STUCCO : H.mBase, 0, 0, sd), y0 = steps && b1 > 0 ? foot : steps ? yp : foot;
  // the recess
  seat(o, f); o.paint(side, sm); o.light(.5); o.side(1, a, y0, top, -deep, 0); o.side(-1, b, y0, top, -deep, 0); o.light(.36); o.flat(-1, top, a, b, -deep, 0); o.light(.5);
  const two = b - a > 1.62 && vic, dw = Math.min(two ? .78 : .96, b - a - .2), dh = Math.min(2.08, top - yp - .1), lamp = top - yp - dh > .42; holes.n = 0; const hs: number[] = two ? [u - dw - .06, u + .06] : [u - dw / 2]; 
  { // back wall by hand: the list of holes belongs to the wall outside
    let x = a; for (const h of hs) { o.paint(side, sm); o.rect(x, h, yp, top, -deep); x = h + dw; o.rect(h, x, yp + dh + (lamp ? .4 : 0), top, -deep); o.light(.72); o.paint(H.door, word(DOOR, dw * 50, dh * 50, seed(75))); o.rect(h, x, yp, yp + dh, -deep); if (lamp) pane(o, h, x, yp + dh, yp + dh + .4, -deep, FIXED, H.trim); o.light(.5); o.paint(H.trim, trim); o.box(h - .07, h, yp, yp + dh + (lamp ? .45 : .06), -deep, -deep + .04, 13); o.box(x, x + .07, yp, yp + dh + (lamp ? .45 : .06), -deep, -deep + .04, 13); }
    o.paint(side, sm); o.rect(x, b, yp, top, -deep);
  }
  const stone = paint(S === 1 ? (H.seed(77) < .55 ? [146, 98, 80] : [178, 168, 152]) : vic && H.seed(77) < .45 ? [142, 138, 132] : [176, 170, 160]), sw = word(CONC, 0, 0, sd); o.light(.62); o.paint(stone, sw); o.flat(1, yp, a, b, -deep, steps ? -b1 : 0); o.light(1);
  if (steps) {
    const y = a1 > 0 ? far : near, R = yp - y, n = Math.max(1, Math.round(R / .185)), t = (a1 + b1) / n, h = R / n, riser = vic ? blend(H.trim, stone, .25) : stone;
    for (let i = 0; i < n; i++) { const w = a1 - i * t; o.light(w > .1 ? 1 : .7); o.paint(riser, vic ? trim : sw); o.rect(a, b, i ? y + i * h : y - .4, y + (i + 1) * h, w); o.paint(stone, sw); o.flat(1, y + (i + 1) * h, a, b, w - t, w); } o.light(1);
    if (a1 > 0) { // outside: solid sides, then a rail or a low wall
      stairs.push(r.x + r.ux * a, r.z + r.uz * a, r.x + r.ux * b, r.z + r.uz * b, a1);
      const solid = S === 1 || H.seed(79) < .35, hgt = solid ? .72 : .06, yo = y + h, slope1 = (yp - y) / (a1 + b1), yAt = (w: number) => y + (a1 - w) * slope1 + h * .5, c = S === 1 ? H.body : H.base, cm = word(S === 1 ? STUCCO : H.mBase, 0, 0, sd), g = Math.min(far, near) - .4; void yo;
      for (const s of [-1, 1]) {
        const e = s < 0 ? a : b, i0 = s < 0 ? e - .13 : e, i1 = i0 + .13, v0 = yAt(a1) + hgt, v1 = yAt(0) + hgt; o.paint(c, cm);
        o.quad(i0, g, 0, i0, g, a1, i0, v0, a1, i0, v1, 0); o.quad(i1, g, a1, i1, g, 0, i1, v1, 0, i1, v0, a1); o.rect(i0, i1, g, v0, a1); o.paint(H.trim, trim); o.quad(i0 - .02, v0, a1 + .03, i1 + .02, v0, a1 + .03, i1 + .02, v1, 0, i0 - .02, v1, 0);
        if (!solid) { const q = (i0 + i1) / 2, rail = .84; K.frame(o.ox, o.oz, o.ux, o.uz); K.paint(vic ? H.trim : IRON, word(vic ? SPINDLE : BARS, 0, 0, sd)); K.room(40); sheet(q, a1 - .05, yAt(a1) + .05, q, 0, yAt(0) + .05, rail - .02, a1 * 1.17); o.paint(vic ? H.trim : IRON, trim); for (const z of [-.035, .035]) o.quad(q + z, yAt(a1) + rail, a1, q + z, yAt(0) + rail, 0, q + z, yAt(0) + rail + .06, 0, q + z, yAt(a1) + rail + .06, a1); o.quad(q + .035, yAt(a1) + rail, a1, q + .035, yAt(0) + rail, 0, q + .035, yAt(0) + rail + .06, 0, q + .035, yAt(a1) + rail + .06, a1); o.quad(q - .035, yAt(0) + rail, 0, q - .035, yAt(a1) + rail, a1, q - .035, yAt(a1) + rail + .06, a1, q - .035, yAt(0) + rail + .06, 0); o.quad(q - .035, yAt(a1) + rail + .06, a1, q + .035, yAt(a1) + rail + .06, a1, q + .035, yAt(0) + rail + .06, 0, q - .035, yAt(0) + rail + .06, 0); if (vic) { o.box(q - .08, q + .08, g, yAt(a1) + 1.02, a1 - .08, a1 + .08, 31); o.box(q - .1, q + .1, yAt(a1) + 1.02, yAt(a1) + 1.1, a1 - .1, a1 + .1, 63); } }
      }
    }
  } else if (S === 1 && H.seed(80) < .6) { K.frame(o.ox, o.oz, o.ux, o.uz); K.paint(IRON, word(BARS, 0, 0, sd)); K.room(8); K.uvs(a, b, foot, top, -.22, (b - a) * 8, 1); }
  // what frames it
  if (vic) {
    o.paint(H.trim, trim); const p = .15, z = H.style === QUEEN ? .32 : .1; o.room(200); const yb = steps ? yp : foot;
    if (H.style === EDW || H.style === ITAL) { for (const x of [a - p - .02, b + .02]) { o.box(x, x + p, yb, top - .02, 0, z, 13); o.box(x - .03, x + p + .03, yb, yb + .16, 0, z + .03, 29); o.box(x - .03, x + p + .03, top - .16, top, 0, z + .03, 61); } o.box(a - .28, b + .28, top, top + .2, 0, z + .06, 45); o.box(a - .34, b + .34, top + .2, top + .3, 0, z + .24, 61); if (H.seed(81) < .4) { const v = top + .3, w = z + .2; o.tri(a - .3, v, w, b + .3, v, w, u, v + .42, w); o.quad(b + .34, v, w + .03, b + .34, v, 0, u, v + .46, 0, u, v + .46, w + .03); o.quad(a - .34, v, 0, a - .34, v, w + .03, u, v + .46, w + .03, u, v + .46, 0); } }
    else { for (const x of [a - .13, b + .01]) o.box(x, x + .12, yb, top + .02, 0, .05, 13); o.box(a - .18, b + .18, top, top + .16, 0, .08, 61); if (H.style === QUEEN || H.seed(82) < .5) { K.frame(o.ox, o.oz, o.ux, o.uz); K.paint(H.trim, word(LACE, 0, 0, sd)); K.room(8); K.uvs(a, b, top - .5, top, -.03, (b - a) / .5, 1); } }
    if (!steps && b1 === 0 && false) arch(o, a, b, top, 0, 1, H.body, H.mBody);
  } else if (S === 1) { if (H.arch || H.style === MARINA) arch(o, a, b, top, 0, 1, steps || rise < 2.35 ? H.body : H.base, steps || rise < 2.35 ? H.mBody : H.mBase); }
  else { o.paint(H.trim, word(METAL, 0, 0, sd)); if (S === 2 || H.seed(83) < .6) o.box(a - .25, b + .25, top + .04, top + .16, 0, S === 2 ? .8 : .95, 61); }
  return [y0, top];
}
/** A see-through sheet along a slope: from (u, w, v) to (u, w, v), h high, pattern repeats n times. */
function sheet(u0: number, w0: number, v0: number, u1: number, w1: number, v1: number, h: number, len: number) { const n = len * 8; K.free(u0, v0, w0, u1, v1, w1, u1, v1 + h, w1, u0, v0 + h, w0, n, 1); }
// ---------------------------------------------------------------- balconies, fire escapes
function balcony(o: Out, a: number, b: number, d: number, y: number) {
  const sd = seed(3); o.room(80); o.paint(H.kind === 3 ? H.trim : H.body, word(H.kind === 3 ? METAL : STUCCO, 0, 0, sd)); o.box(a, b, y - .16, y, 0, d, 61); const glass = H.kind === 3 && H.seed(84) < .6, solid = H.kind === 2 && H.seed(84) < .3;
  if (solid) { for (const [u0, u1, w0, w1] of [[a, b, d - .1, d], [a, a + .1, 0, d - .1], [b - .1, b, 0, d - .1]]) o.box(u0, u1, y, y + .95, w0, w1, 31); return; }
  K.frame(o.ox, o.oz, o.ux, o.uz); K.paint(glass ? paint([170, 190, 188]) : H.kind === 3 ? BLACK : H.trim, word(glass ? GLASSRAIL : BARS, 0, 0, sd)); K.room(24); const n = (b - a) * 8; K.uvs(a + .03, b - .03, y, y + 1, d - .04, n, 1); sheet(a + .04, d - .04, y, a + .04, 0, y, 1, d); sheet(b - .04, 0, y, b - .04, d - .04, y, 1, d); o.paint(H.kind === 3 ? BLACK : H.trim, word(METAL, 0, 0, sd)); o.box(a, b, y + 1, y + 1.05, d - .07, d, 61); o.box(a, a + .06, y + 1, y + 1.05, 0, d - .07, 61); o.box(b - .06, b, y + 1, y + 1.05, 0, d - .07, 61);
}
function escape(o: Out, u: number) {
  const c = H.seed(85) < .5 ? IRON : dim(H.body, .8), sd = seed(3), w = 1.35, d = .95; for (let f = 1; f < H.n + (H.shop ? 0 : 0); f++) { const y = H.y1 + f * H.fh + .06; o.room(80); o.paint(c, word(METAL, 0, 0, sd)); o.box(u - w, u + w, y - .05, y, .02, d, 61); o.box(u - w, u + w, y + .92, y + .96, d - .03, d, 61); K.frame(o.ox, o.oz, o.ux, o.uz); K.room(40); K.paint(c, word(BARS, 0, 0, sd)); K.uvs(u - w, u + w, y, y + .94, d - .02, w * 14, 1); sheet(u - w, d, y, u - w, 0, y, .94, d); sheet(u + w, 0, y, u + w, d, y, .94, d); K.paint(c, word(LADDER, 0, 0, sd)); if (f < H.n - 1) K.free(u - w + .3, y, d * .62, u - w + .75, y, d * .62, u + w - .4, y + H.fh, d * .62, u + w - .85, y + H.fh, d * .62, 1, H.fh * 3.4); }
  K.paint(c, word(LADDER, 0, 0, sd)); K.free(u + w - .5, H.y1 + .2, d + .03, u + w - .05, H.y1 + .2, d + .03, u + w - .05, H.y1 + H.fh + .9, d + .03, u + w - .5, H.y1 + H.fh + .9, d + .03, 1, H.fh * 3.6);
}
// ---------------------------------------------------------------- one front, close by
function front(o: Out, f: Front, wallTop: number) {
  const r = f.run, base = H.b.base, L = r.len; seat(o, f); let porch: number[] = []; if (H.shop) { o.paint(H.base, word(H.mBase, 0, 0, seed(3))); o.room(8); o.rect(0, L, base, H.y1, 0); } else porch = ground(o, f, base);
  if (!H.n) { o.room(8); o.paint(H.body, word(H.mBody, 0, 0, seed(3))); o.rect(0, L, H.y1, wallTop, 0); return; }
  for (const c of f.cols) {
    if (c.b - c.a < .003) continue; const isBay = c.up === 2 || c.up === 3;
    if (isBay && !c.low) { const cy = H.yc + (H.corn < 2 ? .3 : .06); if (wallTop > cy) { seat(o, f); o.room(8); o.paint(H.body, word(H.mBody, 0, 0, seed(3))); o.rect(c.a, c.b, cy - .02, wallTop, 0); } bay(o, f, c, cy); continue; }
    let e = -1; for (let q = 0; q < porch.length; q += 3) if (porch[q] >= c.a - .4 && porch[q + 1] <= c.b + .4) e = q;
    for (let q = 0; q < H.n; q++) {
      const y = H.y1 + q * H.fh, v1 = q === H.n - 1 ? wallTop : y + H.fh; seat(o, f);
      if (isBay) { if (q < H.n - 1) continue; o.room(8); o.paint(H.body, word(H.mBody, 0, 0, seed(3))); o.rect(c.a, c.b, lowTop(y), wallTop, 0); continue; }
      if (e >= 0 && q === 0 && porch[e + 2] > H.y1 + .05) { holes.n = 0; holes.add(porch[e], porch[e + 1], y, porch[e + 2]); o.paint(H.body, word(H.mBody, 0, 0, seed(3))); wall(o, c.a, c.b, y, v1); continue; }
      const lone = c.k === 1 && c.b - c.a < 2.6 && !c.wide; row(o, c.a, c.b, y, v1, y, c.up ? c.k : 0, c.wide, q, lone && H.kind > 0 && e >= 0); if (c.up === 4) { seat(o, f); balcony(o, c.a + .2, c.b - .2, c.d, y); }
    }
    if (isBay) bay(o, f, c, 0);
  }
  seat(o, f); if (f.fire >= 0 && H.n > 1) escape(o, f.fire); const pm = word(PAINT, 0, 0, seed(3)); o.room(300);
  if (H.kind === 0 && !r.piece) { o.paint(H.trim, pm); const y0 = H.shop ? H.y1 : base, y2 = H.rise ? H.eave : H.yc - .4; o.box(0, .13, y0, y2, 0, .03, 5); o.box(L - .13, L, y0, y2, 0, .03, 9); }
  if (!r.main || H.shop) return;
  if (H.style === QUEEN && porch.length && H.n > 1) { // a balustrade over the porch
    const a = Math.max(.14, porch[0] - .25), b = Math.min(L - .14, porch[1] + .25), y = H.y1 + H.fh; o.paint(H.trim, pm); o.box(a, b, y - .12, y + .02, 0, .42, 61); o.box(a, b, y + .55, y + .62, .3, .42, 61); K.frame(o.ox, o.oz, o.ux, o.uz); K.room(8); K.paint(H.trim, word(SPINDLE, 0, 0, seed(3))); K.uvs(a, b, y + .02, y + .56, .37, (b - a) * 8, 1); }
  if (H.timber) { // half-timbering
    o.paint(H.accent, pm); const y0 = H.y1 - .1, y2 = H.eave, z = .035; o.box(0, L, y0, y0 + .2, 0, z, 49); o.rect(0, L, y0, y0 + .2, z); o.box(0, L, y2 - .1, y2 + .1, 0, z, 49); o.rect(0, L, y2 - .1, y2 + .1, z); for (const c of f.cols) for (const u of [c.a, c.b]) if (c.b - c.a > .5) o.box(Math.max(0, u - .08), Math.min(L, u + .08), y0 + .2, y2 - .1, 0, z, 13); for (let k = 1; k < 8; k++) { const u = L * k / 8, v = H.eave + H.rise * (1 - Math.abs(u - L / 2) / (L / 2)) - .28; if (Math.abs(u - L / 2) > .55 && v > y2 + .15) o.box(u - .06, u + .06, y2 + .1, v, 0, z, 13); } }
  if (H.crest === 1 || H.crest === 2) { // the parapet rises over the big window
    let m: Col | null = null; for (const c of f.cols) if (c.wide || c.up > 1) if (!m || c.b - c.a > m.b - m.a) m = c; if (m) { const a = Math.max(0, m.a - .25), b = Math.min(L, m.b + .25), u = (a + b) / 2, h = H.crest === 1 ? (b - a) * .3 : (b - a) * .2, y = H.ftop - .02, bm = word(H.mBody, 0, 0, seed(3)), n = H.crest === 1 ? 1 : 5; let pu = b, pv = y;
      for (let k = 1; k <= n * 2; k++) { const g = k / (n * 2), qu = b + (a - b) * g, qv = y + (H.crest === 1 ? h * (1 - Math.abs(g * 2 - 1)) : h * Math.sin(g * Math.PI)); o.paint(H.body, bm); o.poly4(qu, y - .3, pu, y - .3, pu, pv, qu, qv, .012); o.quad(pu, y - .3, -.22, qu, y - .3, -.22, qu, qv, -.22, pu, pv, -.22); const tile = H.crest === 1; o.paint(tile ? CLAY[H.seed(71) * 3 | 0] : H.trim, word(tile ? TILE : PAINT, 0, 0, seed(3))); const t = tile ? .14 : .06, e = tile ? .16 : .06; o.quad(pu, pv + t, e, pu, pv + t, -.3, qu, qv + t, -.3, qu, qv + t, e); o.poly4(qu, qv, pu, pv, pu, pv + t, qu, qv + t, e); o.light(.5); o.quad(pu, pv, 0, qu, qv, 0, qu, qv, e, pu, pv, e); o.light(1); pu = qu; pv = qv; } } }
  if (H.style === DECO) { // fins and a raised middle
    const a = L * .28, b = L * .72, y = H.ftop; o.paint(H.body, word(H.mBody, 0, 0, seed(3))); o.box(a, b, y, y + .32, -.22, .05, 31); o.box(a + .5, b - .5, y + .32, y + .55, -.22, .05, 31); o.paint(H.accent, pm); for (let k = 0; k < 3; k++) o.box(L / 2 - .3 + k * .26, L / 2 - .22 + k * .26, y - .75, y + .45, 0, .11, 61); o.paint(H.trim, pm); if (H.belt) for (let k = 0; k < 3; k++) o.box(0, L, H.yc - .16 - k * .11, H.yc - .11 - k * .11, 0, .035, 49 + 1); }
}
// ---------------------------------------------------------------- roofs
const flatten = (rings: { pts: ArrayLike<number> }[], first: number[]) => { const xz = first, hol: number[] = []; for (let i = 1; i < rings.length; i++) { hol.push(xz.length / 2); const p = rings[i].pts; for (let k = 0; k < p.length; k++) xz.push(p[k]); } return hol; };
/** How high the roof stands over a place, for a gable that runs back from the main front. */
function over(x: number, z: number) { const r = H.plan.main!, u = (x - r.x) * r.ux + (z - r.z) * r.uz, h = r.len / 2; return H.eave + H.rise * Math.max(0, 1 - Math.abs(u - h) / h); }
function gabled(o: Out, full: boolean) {
  const p = H.plan, r = p.main!, h = r.len / 2, side = (x: number, z: number) => (x - r.x) * r.ux + (z - r.z) * r.uz - h, m = word(ASPH, 0, 0, seed(3)), sh = H.seed(86) < .7 ? paint([92, 90, 90], .8 + H.seed(87) * .5) : paint([118, 92, 78]);
  for (const s of [-1, 1]) { const xz: number[] = []; for (let k = 0; k < p.n; k++) { const q = (k + 1) % p.n, a = side(p.x[k], p.z[k]) * s, b = side(p.x[q], p.z[q]) * s; if (a >= 0) xz.push(p.x[k], p.z[k]); if ((a > 0 && b < 0) || (a < 0 && b > 0)) { const t = a / (a - b); xz.push(p.x[k] + (p.x[q] - p.x[k]) * t, p.z[k] + (p.z[q] - p.z[k]) * t); } } if (xz.length < 6) continue; const y: number[] = []; for (let k = 0; k < xz.length; k += 2) y.push(over(xz[k], xz[k + 1])); o.paint(sh, m); o.plate(xz, earcut(xz), y); }
  // the wedge of wall over each eave line
  for (let k = 0; k < p.n; k++) { const q = (k + 1) % p.n, xa = p.x[q], za = p.z[q], xb = p.x[k], zb = p.z[k], l = Math.hypot(xb - xa, zb - za); if (l < .05) continue; const ya = over(xa, za), yb = over(xb, zb), a = side(xa, za), b = side(xb, zb); o.frame(xa, za, (xb - xa) / l, (zb - za) / l); o.room(20); const fr = !!p.run[k]; o.paint(fr ? H.gable : H.flank, word(fr && H.kind === 0 ? H.mGable : fr ? H.mBody : H.mFlank, 0, 0, seed(3))); const E = H.eave;
    if (a * b < 0) { const t = a / (a - b) * l, top = E + H.rise; if (ya > E + .01) o.quad(0, E, 0, t, E, 0, t, top, 0, 0, ya, 0); else o.tri(0, E, 0, t, E, 0, t, top, 0); if (yb > E + .01) o.quad(t, E, 0, l, E, 0, l, yb, 0, t, top, 0); else o.tri(t, E, 0, l, E, 0, t, top, 0); } else if (ya > E + .02 || yb > E + .02) o.quad(0, E, 0, l, E, 0, l, yb, 0, 0, ya, 0); }
  // boards along the slopes, a window and a rosette in the gable
  o.frame(r.x, r.z, r.ux, r.uz); const E = H.eave, L = r.len, R = H.rise, e = .34, dn = .26, t = word(PAINT, 0, 0, seed(3)); o.room(200); o.paint(H.trim, t);
  for (const s of [0, 1]) { const u0 = s ? L + .12 : -.12, u1 = h, v0 = E - .12 * R / h, v1 = E + R; if (s) { o.poly4(u1, v1 - dn, u0, v0 - dn, u0, v0 + .06, u1, v1 + .06, e); o.light(.5); o.quad(u1, v1 - dn, 0, u0, v0 - dn, 0, u0, v0 - dn, e, u1, v1 - dn, e); o.light(1); o.paint(sh, m); o.quad(u0, v0 + .06, e, u0, v0 + .06, -.4, u1, v1 + .06, -.4, u1, v1 + .06, e); } else { o.poly4(u0, v0 - dn, u1, v1 - dn, u1, v1 + .06, u0, v0 + .06, e); o.light(.5); o.quad(u0, v0 - dn, 0, u1, v1 - dn, 0, u1, v1 - dn, e, u0, v0 - dn, e); o.light(1); o.paint(sh, m); o.quad(u1, v1 + .06, e, u1, v1 + .06, -.4, u0, v0 + .06, -.4, u0, v0 + .06, e); } o.paint(H.trim, t); }
  if (!full) return; if (R > 1.7) { const w = .42, s = E + R * .14, q = E + R * .52; win0(o, h - w, h + w, s, q); if (H.timber) return; if (H.kind === 0) { o.paint(H.accent, t); const p0 = E + R * .16, p1 = E + R * .46, z = .03, k1 = (v: number) => h * (1 - (v - E) / R) - .5; if (k1(p0) > w + .5) { o.tri(h - k1(p0), p0, z, h - w - .3, p0, z, h - w - .3, p1, z); o.tri(h + w + .3, p0, z, h + k1(p0), p0, z, h + w + .3, p1, z); } o.paint(H.trim, t); o.box(0, L, E - .02, E + .1, 0, .08, 49); o.rect(0, L, E - .02, E + .1, .08); o.paint(H.accent, t); const n = 9, y = q + .28, rr = Math.min(R * .2, .5); for (let k = 0; k < n; k++) { const a = k / n * Math.PI, b = (k + .72) / n * Math.PI; o.tri(h, y, .03, h + Math.cos(a) * rr, y + Math.sin(a) * rr, .03, h + Math.cos(b) * rr, y + Math.sin(b) * rr, .03); } o.paint(H.trim, t); o.box(h - .05, h + .05, E + R, E + R + .55, e - .1, e, 63); } }
}
/** Four slopes over the whole house, a board and a soffit round the eaves, a chimney. */
function hipped(o: Out) {
  const h = H.hip!, e = .5, A = h.a + e, B = h.b + e, sd = seed(3), k = H.rise / h.b, y0 = H.eave - e * k + .05, y1 = y0 + B * k, r = A - B, at = (u: number, v: number): [number, number] => [h.x + u * h.ux - v * h.uz, h.z + u * h.uz + v * h.ux], up = (a: [number, number], b: [number, number], c: [number, number], d: [number, number]) => o.quad(a[0], y0, a[1], b[0], y0, b[1], c[0], y1, c[1], d[0], y1, d[1]);
  o.frame(0, 0, 1, 0); o.room(120); const q = H.seed(86); o.paint(h.tile ? CLAY[H.seed(71) * 3 | 0] : q < .6 ? paint([96, 94, 92], .8 + H.seed(87) * .5) : q < .85 ? paint([116, 92, 76]) : paint([92, 104, 92]), word(h.tile ? TILE : ASPH, 0, 0, sd));
  const P = [at(-A, B), at(A, B), at(A, -B), at(-A, -B)], R0 = at(-r, 0), R1 = at(r, 0); up(P[0], P[1], R1, R0); up(P[1], P[2], R1, R1); up(P[2], P[3], R0, R1); up(P[3], P[0], R0, R0);
  o.paint(H.trim, word(PAINT, 0, 0, sd)); const d = .2; for (let i = 0; i < 4; i++) { const a = P[i], b = P[(i + 1) % 4]; o.quad(a[0], y0 - d, a[1], b[0], y0 - d, b[1], b[0], y0 + .03, b[1], a[0], y0 + .03, a[1]); } o.light(.45); o.quad(P[3][0], y0 - d, P[3][1], P[2][0], y0 - d, P[2][1], P[1][0], y0 - d, P[1][1], P[0][0], y0 - d, P[0][1]); o.light(1);
  if (H.seed(88) < .7) { const u = (H.seed(89) - .5) * h.a, c = at(u, h.b * .45), s = H.mBody === CLAP || H.seed(90) < .5; o.frame(c[0], c[1], h.ux, h.uz); o.paint(s ? paint([124, 84, 70]) : H.body, word(s ? BRICK : STUCCO, 0, 0, sd)); o.box(-.35, .35, H.eave, y1 + .7, -.4, .4, 15); o.paint(GREY, word(CONC, 0, 0, sd)); o.box(-.42, .42, y1 + .7, y1 + .82, -.47, .47, 63); }
}
/** A window that stands proud of the wall: no hole to cut. */
function win0(o: Out, a: number, b: number, s: number, t: number) { o.room(80); pane(o, a, b, s, t, .02, HUNG); o.paint(H.trim, word(PAINT, 0, 0, seed(3))); const c = .11; o.box(a - c, a, s - c, t + c, 0, .06, 29); o.box(b, b + c, s - c, t + c, 0, .06, 29); o.box(a, b, t, t + c, 0, .06, 49); o.box(a - .04, b + .04, s - c, s, 0, .09, 49); }
function flatRoof(o: Out, full: boolean) {
  const p = H.plan, n = p.n, y = H.b.top, xz: number[] = [], cap = H.kind === 0 ? H.trim : blend(H.trim, GREY, .4), m = word(GRAVEL, 0, 0, seed(3));
  if (!full || n > 60) { for (let k = 0; k < n; k++) xz.push(p.x[k], p.z[k]); const hol = flatten(H.b.rings, xz); o.paint(H.roof, m); o.plate(xz, earcut(xz, hol), y); return; }
  const t = .17; for (let k = 0; k < n; k++) { const a = (k + n - 1) % n, b = (k + 1) % n; let ax = p.x[k] - p.x[a], az = p.z[k] - p.z[a], bx = p.x[b] - p.x[k], bz = p.z[b] - p.z[k]; const la = Math.hypot(ax, az) || 1, lb = Math.hypot(bx, bz) || 1; ax /= la; az /= la; bx /= lb; bz /= lb; const d = 1 + ax * bx + az * bz, q = t / Math.max(d, .5); xz.push(p.x[k] - (az + bz) * q, p.z[k] + (ax + bx) * q); }
  const inner = xz.slice(), hol = flatten(H.b.rings, xz); o.paint(H.roof, m); o.plate(xz, earcut(xz, hol), y); o.paint(cap, word(METAL, 0, 0, seed(3))); o.room(n * 8 + 8); o.frame(0, 0, 1, 0);
  for (let k = 0; k < n; k++) { const b = (k + 1) % n, x0 = inner[k * 2], z0 = inner[k * 2 + 1], x1 = inner[b * 2], z1 = inner[b * 2 + 1]; o.quad(p.x[k], H.rim, p.z[k], x0, H.rim, z0, x1, H.rim, z1, p.x[b], H.rim, p.z[b]); o.light(.7); o.quad(x0, y, z0, x1, y, z1, x1, H.rim, z1, x0, H.rim, z0); o.light(1); }
}
/** Things on a flat roof: skylights, vents, a chimney, a stair house. */
function rooftop(o: Out, full: boolean) {
  const p = H.plan, r = p.main; if (!r || H.area < 45) return; const y = H.b.top, R = (k: number) => H.seed(100 + k), depth = Math.min(22, H.area / r.len); o.frame(r.x, r.z, r.ux, r.uz); o.room(400); const L = r.len, sd = seed(3); if (H.stack) { const u = H.stack > 0 ? .3 : L - .3, w = -1.1 - R(80) * 2, h = H.ftop + .9 + R(81) * .7; o.paint(H.body, word(H.mBody, 0, 0, sd)); o.box(u - .3, u + .3, y, h, w - .55, w + .55, 15); o.paint(H.trim, word(PAINT, 0, 0, sd)); o.box(u - .37, u + .37, h, h + .1, w - .62, w + .62, 63); if (full) { o.paint(paint([120, 84, 70]), word(CONC, 0, 0, sd)); o.box(u - .15, u + .15, h + .1, h + .5, w - .15, w + .15, 31); } } const n = full ? Math.min(9, 2 + H.area / 60 | 0) : 1;
  for (let k = 0; k < n; k++) { const u = L * (.16 + .68 * R(k * 5)), w = -depth * (.2 + .7 * R(k * 5 + 1)), q = R(k * 5 + 2); if (!within(r.x + r.ux * u - r.uz * w, r.z + r.uz * u + r.ux * w)) continue;
    if (k === 0 && H.area > 90 && R(90) < .3) { o.paint(H.flank, word(H.mFlank, 0, 0, sd)); o.box(u - 1.1, u + 1.1, y, y + 2.3, w - 1.4, w + 1.2, 15); o.paint(H.roof, word(GRAVEL, 0, 0, sd)); o.flat(1, y + 2.3, u - 1.1, u + 1.1, w - 1.4, w + 1.2); }
    else if (k === 0 ? R(91) < .5 : q < .12) { const old = H.kind < 2, h = y + .8 + R(k * 5 + 4) * .8; if (old) { const bare = R(k * 5 + 3) < .5; o.paint(bare ? paint([112, 86, 76], .8 + R(k * 5 + 4) * .3) : blend(H.flank, GREY, .35), word(bare ? BRICK : STUCCO, 0, 0, sd)); o.box(u - .27, u + .27, y, h, w - .22, w + .22, 15); o.paint(GREY, word(CONC, 0, 0, sd)); o.box(u - .32, u + .32, h, h + .08, w - .27, w + .27, 63); if (full) { o.paint(BLACK, word(METAL, 0, 0, sd)); o.box(u - .09, u + .09, h + .08, h + .34, w - .09, w + .09, 31); } } else { o.paint(GREY, word(METAL, 0, 0, sd)); o.box(u - .5, u + .5, y + .2, y + 1.1, w - .4, w + .4, 31); } }
    else if (q < .6) { const a = .45 + R(k * 5 + 3) * .5; o.paint(PALE, word(METAL, 0, 0, sd)); o.box(u - a, u + a, y, y + .28, w - .6, w + .6, 15); o.paint(PALE, word(GLASS + FIXED, a * 100, 60, sd)); o.quad(u - a, y + .28, w + .6, u + a, y + .28, w + .6, u + a, y + .42, w - .6, u - a, y + .42, w - .6); }
    else { o.paint(GREY, word(METAL, 0, 0, sd)); o.box(u - .07, u + .07, y, y + .75, w - .07, w + .07, 31); o.box(u - .13, u + .13, y + .75, y + .87, w - .13, w + .13, 63); } }
}
function within(x: number, z: number) { const p = H.plan; let c = false; for (let i = 0, j = p.n - 1; i < p.n; j = i++) if ((p.z[i] > z) !== (p.z[j] > z) && x < (p.x[j] - p.x[i]) * (z - p.z[i]) / (p.z[j] - p.z[i]) + p.x[i]) c = !c; return c; }
// ---------------------------------------------------------------- a round corner tower
function tower(o: Out, full: boolean) {
  const p = H.plan, j = H.tower, a = p.run[(j + p.n - 1) % p.n]!, c = p.run[j]!, x = p.x[j], z = p.z[j], R = 1.55, nx = -(a.uz + c.uz), nz = a.ux + c.ux, l = Math.hypot(nx, nz) || 1, cx = x - nx / l * .55, cz = z - nz / l * .55, n = 12, y0 = H.y1 - .14, y1 = H.ftop + .35, mid = Math.atan2(nz, nx), body = word(H.mBody, 0, 0, seed(3));
  for (let k = 0; k < n; k++) { const g0 = mid + (k - n / 2) / n * Math.PI * 2, g1 = mid + (k + 1 - n / 2) / n * Math.PI * 2, xa = cx + Math.cos(g1) * R, za = cz + Math.sin(g1) * R, xb = cx + Math.cos(g0) * R, zb = cz + Math.sin(g0) * R, w = Math.hypot(xb - xa, zb - za), front = Math.abs(k + .5 - n / 2) < 4; o.frame(xa, za, (xb - xa) / w, (zb - za) / w); o.room(80);
    if (front && full) for (let q = 0; q < H.n; q++) { const y = H.y1 + q * H.fh; row(o, 0, w, q ? y : y0, q === H.n - 1 ? y1 : y + H.fh, y, k % 2, false, q); } else { o.paint(H.body, body); o.rect(0, w, front ? y0 : H.b.top, y1, 0); }
    o.paint(H.trim, word(PAINT, 0, 0, seed(3))); { const e = .4 / R, q0 = Math.cos(g0) * R, q1 = Math.sin(g0) * R, r0 = Math.cos(g1) * R, r1 = Math.sin(g1) * R, ln = w * (1 + e); if (front) { o.frame(cx, cz, 1, 0); o.light(.45); o.quad(q0, y0, q1, r0, y0, r1, 0, y0 - .5, 0, 0, y0 - .5, 0); o.light(1); } o.frame(cx + r0 * (1 + e), cz + r1 * (1 + e), (q0 - r0) * (1 + e) / ln, (q1 - r1) * (1 + e) / ln); o.rect(0, ln, y1 - .06, y1 + .13, 0); o.light(.5); const i = (ln - w) / 2; o.quad(ln, y1 - .06, 0, 0, y1 - .06, 0, i, y1 - .06, -.386, ln - i, y1 - .06, -.386); o.light(1); o.frame(xa, za, (xb - xa) / w, (zb - za) / w); } if (front && full) for (let q = 0; q < H.n; q++) o.rect(0, w, H.y1 + q * H.fh - .1, H.y1 + q * H.fh + .06, .05);
    // the witch's hat
    o.paint(paint([88, 86, 88]), word(ASPH, 0, 0, seed(3))); const e = .4, k0 = 1 + e / R, ax = cx + Math.cos(g1) * R * k0, az = cz + Math.sin(g1) * R * k0, bx = cx + Math.cos(g0) * R * k0, bz = cz + Math.sin(g0) * R * k0, m = Math.hypot(bx - ax, bz - az); o.frame(ax, az, (bx - ax) / m, (bz - az) / m); o.tri(0, y1 + .12, 0, m, y1 + .12, 0, m / 2, y1 + 3.3, -R * k0); }
  if (full) { o.frame(cx, cz, 1, 0); o.paint(H.trim, word(METAL, 0, 0, 0)); o.box(-.04, .04, y1 + 3.1, y1 + 4, -.04, .04, 31); }
}
// ---------------------------------------------------------------- sides and backs
function side(o: Out, k: number, top: number) {
  const p = H.plan, q = (k + 1) % p.n, x0 = p.x[q], z0 = p.z[q], l = Math.hypot(p.x[k] - x0, p.z[k] - z0); if (l < .004) return; o.frame(x0, z0, (p.x[k] - x0) / l, (p.z[k] - z0) / l); plainWall(o, l, p.face[k], top, k, p.face[k] === 2 ? H.b.lo + p.cover[k] : -1e3);
}
/** A wall nobody designed, bare from v0 up: a few small windows, vents, patches and a pipe, by the wall's own number. */
function odd(o: Out, l: number, v0: number, top: number, k: number) {
  const strip = .45, E = top - strip - v0 - .45; if (l < 2.6 || E < .8 || H.kind === 9) { o.rect(0, l, v0, top, 0); return; } const m = o.mat; o.spare(0, l, v0, top, H.mFlank, 1 + H.seed(160 + k) * 254 | 0, Math.min(30, Math.max(1, Math.round(l / (3.2 + H.seed(170 + k) * 2)))), Math.min(14, Math.max(1, Math.round(E / 3))), strip); o.mat = m;
}
/** roof: how high the neighbour's roof reaches on a party wall. What stands well above it has windows, as on tall flats. */
function plainWall(o: Out, l: number, face: number, top: number, k: number, roof = -1e3) {
  const m = H.mFlank, sd = seed(3), base = H.b.base; o.room(16); o.paint(H.flank, word(m, 0, 0, sd)); const high = H.n * H.fh; if (face === 2 && l > 4.5 && H.kind !== 9 && high > 2 && H.y1 + high < top + .2) {
    const i = Math.max(0, Math.ceil((roof + 1 - H.y1) / H.fh)), n = H.n - i, y = H.y1 + i * H.fh; if (n > 0 && H.seed(140 + k) < (n > 2 ? .6 : n > 1 ? .4 : .12)) { const c = Math.max(1, Math.round(l / (3.6 + H.seed(150 + k) * 1.8))); o.rect(0, l, base, y, 0); if (top > y + n * H.fh) o.rect(0, l, y + n * H.fh, top, 0); o.mat = word(CELL + m, 1.05 / (l / c) * 255, 5 | 12 << 4, H.seed(120 + k) * 255); o.cells(0, l, y, y + n * H.fh, 0, c, n); return; }
  }
  if (l < 2.2 || H.kind === 9) { o.rect(0, l, base, top, 0); return; }
  if (face === 2 || high < 2 || H.y1 + high > top + .2) { const at = (u: number) => H.pave(o.ox + o.ux * u + o.nx * .3, o.oz + o.uz * u + o.nz * .3), v = Math.max(base, roof + .15, Math.max(at(0), at(l / 2), at(l)) + .1); if (v > top - 1.4) { o.rect(0, l, base, top, 0); return; } o.rect(0, l, base, v, 0); odd(o, l, v, top, k); return; }
  const c = Math.max(1, Math.round(l / 3)), y = Math.max(base, H.y1), foot = (u: number) => H.pave(o.ox + o.ux * u + o.nx * .3, o.oz + o.uz * u + o.nz * .3), g0 = foot(0), g1 = foot(l), g = Math.max(g0, g1), even = Math.abs(g0 - g1) < .06;      // the ground floor has windows as well, where it is high enough: seen across a car park these walls were blank up to the first floor
  if (y - g > 2.2 && g > base && (near || even)) { if (!even) o.rect(0, l, base, g, 0); o.mat = word(CELL + m, 92, 5 | 12 << 4, H.seed(125 + k) * 255); o.cells(0, l, g - .02, y, 0, c, 1); o.mat = word(m, 0, 0, sd); } else o.rect(0, l, base, y, 0); if (top > y + high) o.rect(0, l, y + high, top, 0); o.mat = word(CELL + m, 92, 5 | 12 << 4, H.seed(120 + k) * 255); o.cells(0, l, y, y + high, 0, c, H.n);
  if (!near || l < 3.6) return; const R = H.seed(130 + k), u = R < .5 ? .35 + R : l - .35 - (R - .5), lo = base + .45, pm = word(PAINT, 0, 0, sd); o.room(60);      // a downpipe, the gas meters, a vent of the bathroom, boards at the corners
  o.paint(R * 7 % 1 < .6 ? dim(H.flank, .88) : H.trim, pm); o.box(u - .045, u + .045, lo, top - .1, .02, .11, 13); if (R * 13 % 1 < .5) { const g = l - u + (u > l / 2 ? .5 : -.5); o.paint(GREY, word(METAL, 0, 0, sd)); o.box(g - .28, g + .28, y + .25, y + .85, 0, .2, 29); o.box(g - .02, g + .02, lo, y + .25, .06, .1, 1); }
  if (m === CLAP) { o.paint(lum(H.trim) < lum(H.flank) * .8 ? dim(H.flank, .94) : H.trim, pm); o.box(0, .1, lo, top, 0, .025, 1); o.box(l - .1, l, lo, top, 0, .025, 1); } // only their faces: nobody sees an edge of 2 cm
}
// ---------------------------------------------------------------- further off
/** The simple mesh casts the shadows, pulled in a little: walls that meet in an inner corner run on past it, or the sun would shine through the crack. */
const TUCK = .22;
function tuck(o: Out) {
  const p = H.plan, n = p.n, turn = (a: number, b: number, c: number) => { const x0 = p.x[b] - p.x[a], z0 = p.z[b] - p.z[a], x1 = p.x[c] - p.x[b], z1 = p.z[c] - p.z[b]; return (x0 * z1 - z0 * x1) / (Math.hypot(x0, z0) * Math.hypot(x1, z1) || 1) < -.08; };
  for (let k = 0; k < n; k++) { const q = (k + 1) % n, l = Math.hypot(p.x[k] - p.x[q], p.z[k] - p.z[q]); if (l < .05) continue; const a = turn(k, q, (q + 1) % n), b = turn((k + n - 1) % n, k, q); if (!a && !b) continue; const top = p.run[k] ? H.ftop : H.rise ? H.eave : H.rim; o.frame(p.x[q], p.z[q], (p.x[k] - p.x[q]) / l, (p.z[k] - p.z[q]) / l); o.room(8); o.paint(H.flank, word(H.mFlank, 0, 0, 0)); if (a) o.rect(-TUCK, 0, H.b.base, top, 0); if (b) o.rect(l, l + TUCK, H.b.base, top, 0); }
}
function plainFront(o: Out, f: Front, wallTop: number) {
  const r = f.run, L = r.len, base = H.b.base, sd = seed(3), y1 = H.y1, high = H.n * H.fh, cell = (k: number, w: number, l: number) => word(CELL + H.mBody, Math.min(230, w * k / l * 255), (H.sill / H.fh * 16 | 0) | Math.min(15, (1 - H.head / H.fh) * 16 | 0) << 4, seed(3)); seat(o, f); o.room(200); holes.n = 0; const list = f.gaps; let u = 0; const bm = word(H.mBase, 0, 0, sd);
  for (const g of list) { if (g.a < u) continue; if (g.t === 3) continue; o.paint(H.base, bm); if (g.a > u) o.rect(u, g.a, base, y1, 0); const gy = H.pave(r.x + r.ux * g.a - r.uz * .3, r.z + r.uz * g.a + r.ux * .3), t = Math.min(gy + 2.2, y1 - .1); o.rect(g.a, g.b, t, y1, 0); if (g.t === 1) o.paint(H.garage, word(GARAGE, (g.b - g.a) * 50, 110, seed(74))); else { o.paint(g.t === 2 ? dim(H.body, .45) : H.door, word(g.t === 2 ? DARK : DOOR, 50, 110, sd)); } o.rect(g.a, g.b, base, t, 0); u = g.b; }
  o.paint(H.base, bm); if (L > u) o.rect(u, L, base, y1, 0); if (!H.n) { o.paint(H.body, word(H.mBody, 0, 0, sd)); o.rect(0, L, y1, wallTop, 0); return; }
  o.paint(H.body, word(H.mBody, 0, 0, sd)); if (wallTop > y1 + high) o.rect(0, L, y1 + high, wallTop, 0);
  for (const c of f.cols) { const l = c.b - c.a; if (l < .003) continue;
    if (c.up !== 2 && c.up !== 3) { if (c.up && l > .9) { o.col = H.body; o.mat = cell(c.k, c.wide ? Math.min(l - .5, 2.4) : H.ww, l); o.cells(c.a, c.b, y1, y1 + high, 0, c.k, H.n); } else { o.paint(H.body, word(H.mBody, 0, 0, sd)); o.rect(c.a, c.b, y1, y1 + high, 0); } if (c.up === 4) { o.paint(H.trim, word(METAL, 0, 0, sd)); for (let q = 0; q < H.n; q++) o.box(c.a + .2, c.b - .2, y1 + q * H.fh - .16, y1 + q * H.fh, 0, c.d, 49); } continue; }
    const y0 = c.down ? base : y1 - .14, top = c.low ? lowTop(y1 + high - H.fh) : H.yc + .06; for (let i = 0; i < 3; i++) { shape(c); const w = facet(o, f, i), k = i === 1 ? (c.wide ? 1 : Math.max(1, Math.round(w / 1.32))) : c.s > .3 && w > .7 ? 1 : 0; if (k) { o.col = H.body; o.mat = cell(k, c.wide && i === 1 ? Math.min(w - .4, 2.6) : Math.min(H.ww, w / k - .35), w); o.cells(0, w, y1, Math.min(top, y1 + high), 0, k, H.n); o.mat = word(H.mBody, 0, 0, sd); o.rect(0, w, y0, y1, 0); if (top > y1 + high) o.rect(0, w, y1 + high, top, 0); } else { o.paint(H.body, word(H.mBody, 0, 0, sd)); o.rect(0, w, y0, top, 0); } if (i === 0) o.rect(-TUCK, 0, y0, top, 0); else if (i === 2) o.rect(w, w + TUCK, y0, top, 0); }
    seat(o, f); const s = c.s, d = c.d; if (!c.down) { o.light(.5); o.quad(c.b - s, y0, d, c.a + s, y0, d, c.a, y0, 0, c.b, y0, 0); o.light(1); } o.paint(c.low ? H.trim : H.roof, word(c.low ? METAL : GRAVEL, 0, 0, sd)); o.quad(c.a + s, top, d, c.b - s, top, d, c.b, top + (c.low ? .3 : 0), 0, c.a, top + (c.low ? .3 : 0), 0); if (c.low) { o.rect(c.a, c.b, y1 + high - .01, y1 + high, 0); } }
}
// ---------------------------------------------------------------- a whole house
/** Fronts that touch each other, in the order the walls run. */
function chains(): { list: Front[]; closed: boolean }[] {
  const p = H.plan, by = new Map(H.fronts.map(f => [f.run.wall, f])), out: { list: Front[]; closed: boolean }[] = []; if (!H.fronts.length) return out; let s = 0; while (s < p.n && (p.run[s] || !p.run[(s + 1) % p.n])) s++; if (s >= p.n) { if (p.run[0]) out.push({ list: [...by.values()].sort((a, b) => a.run.wall - b.run.wall), closed: true }); return out; }
  let cur: Front[] = []; for (let c = 1; c <= p.n; c++) { const k = (s + c) % p.n, f = by.get(k); if (f) cur.push(f); else { if (cur.length) out.push({ list: cur, closed: false }); cur = []; } } if (cur.length) out.push({ list: cur, closed: false }); return out;
}
export function draw(h: House, o: Out, cut: Out, full: boolean) {
  H = h; D = o; K = cut; near = full; void D; void near; count = 0; o.light(1); const b = h.b, p = h.plan;
  if (b.min > 1 || (!h.fronts.length && !p.main)) {      // hangs in the air, or no street in sight: plain walls all round
    for (let k = 0; k < p.n; k++) side(o, k, h.rise ? h.eave : h.rim); h.rise = 0; if (b.min > 1) { const xz: number[] = []; for (let k = 0; k < p.n; k++) xz.push(p.x[k], p.z[k]); o.paint(h.body, word(PAINT)); o.light(.5); o.plate(xz, earcut(xz), b.base, false); o.light(1); } flatRoof(o, full); courts(o); return;
  }
  for (const f of h.fronts) { h.wear(-f.run.uz, f.run.ux); if (full) front(o, f, h.ftop); else plainFront(o, f, h.ftop); if (h.ftop > h.rim + .05 && f.run.len > .3) { seat(o, f); const L = f.run.len; o.room(24); o.paint(H.flank, word(H.mFlank, 0, 0, seed(3))); o.back(0, L, h.rim - (full ? .3 : 0), h.ftop, -.22); o.side(1, L, h.rim, h.ftop, -.22, 0); o.side(-1, 0, h.rim, h.ftop, -.22, 0); o.paint(H.trim, word(METAL, 0, 0, seed(3))); o.flat(1, h.ftop, 0, L, -.22, 0); } } h.wear();
  for (let k = 0; k < p.n; k++) if (!p.run[k]) side(o, k, h.rise ? h.eave : h.rim); courts(o); if (!full) tuck(o); if (h.kind !== 9 || h.b.top - h.gy > 4) for (const c of chains()) crown(o, c.list, c.closed, full);
  if (h.hip) hipped(o); else if (h.rise) gabled(o, full); else { flatRoof(o, full); if (h.kind !== 9) rooftop(o, full); } if (h.tower >= 0) tower(o, full);
}
function courts(o: Out) { for (let q = 1; q < H.b.rings.length; q++) { const r = H.b.rings[q].pts, n = r.length / 2; for (let k = 0; k < n; k++) { const j = (k + 1) % n, l = Math.hypot(r[k * 2] - r[j * 2], r[k * 2 + 1] - r[j * 2 + 1]); if (l < .1) continue; o.frame(r[j * 2], r[j * 2 + 1], (r[k * 2] - r[j * 2]) / l, (r[k * 2 + 1] - r[j * 2 + 1]) / l); plainWall(o, l, 0, H.b.top, 40 + k); } } }
