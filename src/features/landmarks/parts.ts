/** Things several landmarks are made of: columns, mouldings, balustrades, flags. */
import { add, cross, FLAG, LEAF, len, mid, rnd, Shape, sub, TAU, unit, type P2, type Paint, type V } from './kit';
/** The outline moved outwards by d (corners mitred). Ring as in prism(): x = sin, z = cos going round. */
export function offset(p: P2[], d: number, closed = true): P2[] {
  const n = p.length; return p.map((c, k) => { const a = p[(k + n - 1) % n], b = p[(k + 1) % n], first = !closed && k === 0, last = !closed && k === n - 1, e = first ? null : [c[0] - a[0], c[1] - a[1]], f = last ? null : [b[0] - c[0], b[1] - c[1]], N = (v: number[] | null) => { if (!v) return null; const l = Math.hypot(v[0], v[1]) || 1; return [-v[1] / l, v[0] / l]; }, u = N(e) ?? N(f)!, w = N(f) ?? u, m = [u[0] + w[0], u[1] + w[1]], q = m[0] * u[0] + m[1] * u[1]; return [c[0] + m[0] / q * d, c[1] + m[1] / q * d] as P2; });
}
/** A moulding round a building: profile of [out, up] from the bottom, relative to height y. */
export function mould(s: Shape, ring: P2[], y: number, pr: P2[], closed = true) { const r = pr.map(q => offset(ring, q[0], closed)), n = ring.length; for (let k = 0; k < pr.length - 1; k++) for (let i = 0; i < (closed ? n : n - 1); i++) { const j = (i + 1) % n, a = r[k], b = r[k + 1]; s.quad([a[i][0], y + pr[k][1], a[i][1]], [a[j][0], y + pr[k][1], a[j][1]], [b[j][0], y + pr[k + 1][1], b[j][1]], [b[i][0], y + pr[k + 1][1], b[i][1]]); } }
/** A cornice h high that stands out by o, simpler from afar. */
export const cornice = (s: Shape, ring: P2[], y: number, h: number, o: number, closed = true) => mould(s, ring, y, s.lod > 1 ? [[0, 0], [o, h * .5], [o, h], [0, h + .01]] : [[0, 0], [o * .16, h * .04], [o * .16, h * .22], [o * .34, h * .3], [o * .42, h * .5], [o * .9, h * .56], [o * .9, h * .76], [o, h * .86], [o, h], [0, h + .02]], closed);
/** Round column on a base, capital on top. */
export function column(s: Shape, x: number, y: number, z: number, r: number, h: number, o: { flat?: boolean; base?: boolean } = {}) {
  if (s.lod > 1) { s.box(x, y, z, r * 1.8, h, r * 1.8, 'tu'); return; } const n = s.lod ? 8 : 16; if (s.lod) { s.at(x, y, z, () => s.lathe([[r, 0], [r * .86, h * .9], [r * 1.25, h]], n, { soft: 60 })); return; }
  s.at(x, y, z, () => { s.lathe([[r * 1.35, 0], [r * 1.35, r * .3], [r * 1.18, r * .42], [r * 1.02, r * .62], [r, h * .33], [r * .85, h - r * 2], [r * .85, h - r * 1.95], [r * 1.0, h - r * 1.9], [r * .9, h - r * 1.75], [r * (o.flat ? 1 : 1.28), h - r * .4]], n, { soft: 40 }); s.box(0, h - r * .4, 0, r * 2.7, r * .4, r * 2.7, ''); });
}
/** Balustrade between two places at height y. */
export function rail(s: Shape, a: P2, b: P2, y: number, h: number, w = .3) {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1]), yaw = Math.atan2(-(b[1] - a[1]), b[0] - a[0]); if (l < .1) return;
  s.at((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2, () => { if (s.lod) { s.box(0, 0, 0, l, h, w * .7); return; } s.box(0, 0, 0, l, h * .16, w); s.box(0, h * .86, 0, l, h * .14, w, ''); const n = Math.max(1, Math.round(l / .42)), posts = Math.max(1, Math.round(l / 4.2)); for (let k = 0; k < n; k++) s.box(-l / 2 + (k + .5) * l / n, h * .16, 0, .17, h * .7, .17, 'tu'); for (let k = 0; k <= posts; k++) s.box(-l / 2 + k * l / posts, 0, 0, .42, h, w * 1.15); }, yaw);
}
export const rails = (s: Shape, ring: P2[], y: number, h: number, w?: number) => ring.forEach((p, k) => rail(s, p, ring[(k + 1) % ring.length], y, h, w));
/** Flag of coloured stripes on a pole at (x, y, z), flying along +x of the present frame, already in waves. */
export function flag(s: Shape, x: number, y: number, z: number, w: number, h: number, stripes: number[], n = 10) {
  const f = (u: number, v: number): V => [x + u * w * .97, y - v * h - u * u * h * .1, z + Math.sin(u * 7 + v * .9) * w * .055 * Math.min(1, u * 3)]; const N = (u: number, v: number): V => unit(cross(sub(f(u + .01, v), f(u - .01, v)), sub(f(u, v - .01), f(u, v + .01)))); stripes.forEach((c, k) => { const v0 = (k + 1) / stripes.length, v1 = k / stripes.length; for (const back of [0, 1]) { s.paint({ c, s: FLAG, win: [Math.min(1, w * .045), 0, back] }); const o = s.n; for (let i = 0; i <= n; i++) for (const v of [v0, v1]) { const q = N(i / n, v), e = back ? -1 : 1; s.vert(...f(i / n, v), q[0] * e, q[1] * e, q[2] * e, i / n, 1 - v); } for (let i = 0; i < n; i++) { const a = o + i * 2; if (back) { s.face(a + 2, a, a + 1); s.face(a + 2, a + 1, a + 3); } else { s.face(a, a + 2, a + 3); s.face(a, a + 3, a + 1); } } } });
}
export const pole = (s: Shape, x: number, y: number, z: number, h: number, r: number, c = 0xdad8d0) => { s.paint({ c, rough: .4, metal: .3 }); s.rod([x, y, z], [x, y + h, z], r, s.lod ? 4 : 8, r * .55); if (!s.lod) { s.paint({ c: 0xc79a3a, metal: .8, rough: .3 }); s.at(x, y + h, z, () => s.lathe([[0, 0], [r * 1.5, r * 1.2], [r * 1.5, r * 2.4], [0, r * 3.6]], 8)); } };
/** Clipped bush, a little uneven. Close by its skin is a cloud of small twigs that all look outwards, so that it is no green rock. */
export function bush(s: Shape, x: number, y: number, z: number, r: number, h: number, seed: number) {
  const n = s.lod ? 5 : 8, m = s.lod ? 3 : 5, rows: V[][] = [], was = s.paintNow, leafy = !s.lod && was.s === LEAF && r < 6, k0 = leafy ? .93 : 1; for (let k = 0; k <= m; k++) { const t = k / m, q = Math.sin(Math.min(1, t * 1.04 + .16) * Math.PI) ** .6; rows.push(Array.from({ length: n }, (_, i) => { const a = i / n * TAU, w = r * q * k0 * (.86 + rnd(seed * 31 + i, k) * .28); return [x + Math.sin(a) * w, y + t * h * k0, z + Math.cos(a) * w] as V; })); }
  if (leafy) s.paint({ ...was, c: tone(was.c, .72) }); s.loft(rows, { smooth: true }); if (!leafy) return;
  twigs(s, (a, t) => { const w = Math.sin(Math.min(1, t * 1.04 + .16) * Math.PI) ** .6, i = a / TAU * n, j = Math.floor(i), f = i - j, row = Math.min(m, Math.round(t * m)), fat = .86 + .28 * (rnd(seed * 31 + j % n, row) * (1 - f) + rnd(seed * 31 + (j + 1) % n, row) * f); return [[x + Math.sin(a) * r * w * fat, y + t * h * .97, z + Math.cos(a) * r * w * fat], unit([Math.sin(a) * w, (t - .42) * 1.5 * r / Math.max(h, r) + Math.max(0, t - .9) * 12, Math.cos(a) * w])]; }, TAU * r * (h + r * .5), seed, was.c); s.paint(was);
}
/** Twigs all over a round thing. skin: place and outward way for an angle and a height 0..1; area: square metres; petals: colour of some of them. */
export function twigs(s: Shape, skin: (a: number, t: number) => [V, V], area: number, seed: number, c: number, petals = 0) {
  const n = Math.round(Math.min(400, 64 * area ** .8)), size = Math.min(.13, Math.max(.08, Math.sqrt(area / n) * .5)); for (let k = 0; k < n; k++) {
    const q = (i: number) => rnd(seed * 53 + k * 7, i + 11), t = q(1) ** .85, [o0, o] = skin(q(0) * TAU, t), p = add(o0, o, q(2) * size * .7 + size * .1), d = unit([o[0] + (q(4) - .5) * 1.1, o[1] + (q(5) - .35) * 1.1, o[2] + (q(6) - .5) * 1.1]), u = unit(cross(d, [q(7) - .5, 1, q(8) - .5])), v = cross(d, u), l = size * (.7 + q(9) * .7), g = l * (.42 + q(10) * .25), f = petals && q(14) < .4 ? petals : 0; s.paint({ c: tone(f || c, (f ? .9 : .56) + q(12) * .46, f ? .2 : q(13) * .7), rough: .72, ao: .62 + .38 * t });
    const e = s.n; for (const w of [add(p, v, l * .5), add(p, u, -g * .5), add(p, v, -l * .5), add(p, u, g * .5)]) s.vert(w[0], w[1], w[2], o[0], o[1], o[2], 0, 0); s.face(e, e + 1, e + 2); s.face(e, e + 2, e + 3);
  }
}
/** A colour lighter or darker, and a little warmer (w near 1). */
const tone = (c: number, k: number, w = .3) => { const f = (v: number, m: number) => Math.max(0, Math.min(255, Math.round(v * k * m))); return f(c >> 16 & 255, .94 + w * .24) << 16 | f(c >> 8 & 255, 1) << 8 | f(c & 255, 1.06 - w * .3); };
export const STONE: Paint = { c: 0xcfc6b2, rough: .85 };
export const rnd2 = (a: number, b: number) => rnd(a * 13 + 5, b);
/** Corinthian column r wide at the foot, h high: hollow flutes, two rows of leaves. Give the shaft its own paint, the capital another. */
export function corinthian(s: Shape, r: number, h: number, shaft: Paint, cap: Paint, flutes = 20) {
  const lod = s.lod, hb = r * .75, hc = r * 2.3, y0 = hb, y1 = h - hc, R = (t: number) => r * (1 - .14 * t * t); if (lod > 1) { s.paint(shaft); s.lathe([[r, 0], [r * .9, y1], [r * 1.3, h]], 5); return; }
  s.paint(cap); if (lod) s.lathe([[r * 1.35, 0], [r * 1.35, hb * .5], [r * 1.05, hb]], 8); else { s.box(0, 0, 0, r * 2.9, hb * .35, r * 2.9); s.lathe([[r * 1.4, hb * .35], [r * 1.45, hb * .5], [r * 1.36, hb * .66], [r * 1.12, hb * .74], [r * 1.22, hb * .88], [r * 1.05, hb]], 18, { soft: 50 }); }
  s.paint(shaft); if (lod) s.lathe([[r, y0], [r * .86, y1]], 9, { uv: undefined }); else { const n = flutes * 2, ts = [0, .5, 1], f = (i: number, t: number): V => { const a = i / n * TAU, q = R(t) * (i % 2 ? .925 : 1); return [Math.sin(a) * q, y0 + (y1 - y0) * t, Math.cos(a) * q]; }; for (let i = 0; i < n; i++) { s.paint({ ...shaft, ao: i % 2 ? 1 : .74 }); for (let k = 0; k < 2; k++) { const u = i / n * TAU * r, w = (y1 - y0); s.quad(f(i, ts[k]), f(i + 1, ts[k]), f(i + 1, ts[k + 1]), f(i, ts[k + 1]), [u, y0 + w * ts[k], u + TAU * r / n, y0 + w * ts[k + 1]]); } } }
  s.paint({ ...cap, ao: .86 }); s.lathe([[r * .86, y1], [r * .98, y1 + r * .08], [r * .86, y1 + r * .18], [r * .84, y1 + hc * .5], [r * 1.12, h - r * .3]], lod ? 8 : 16, { soft: 60 }); s.paint(cap); const w = r * 1.28; if (lod) { s.box(0, h - r * .3, 0, w * 2, r * .3, w * 2, ''); return; }
  s.flat([[-w, w], [0, w * .86], [w, w], [w * .86, 0], [w, -w], [0, -w * .86], [-w, -w], [-w * .86, 0]], h - r * .32, false); s.prism([[-w, w], [0, w * .86], [w, w], [w * .86, 0], [w, -w], [0, -w * .86], [-w, -w], [-w * .86, 0]], h - r * .32, h);
  for (const [row, m, y, l, q] of [[0, 8, y1 + r * .16, hc * .4, r * .3], [1, 8, y1 + r * .2 + hc * .28, hc * .42, r * .3], [2, 4, y1 + hc * .52, hc * .36, r * .2]]) for (let k = 0; k < m; k++) s.at(0, 0, 0, () => { const a = r * (row === 2 ? 1 : .88), out = r * (row === 2 ? 1.62 : 1.3 + row * .08); s.quad([-q, y, a], [q, y, a], [q, y + l * .75, a * 1.12], [-q, y + l * .75, a * 1.12]); s.quad([-q, y + l * .75, a * 1.12], [q, y + l * .75, a * 1.12], [q * .8, y + l, out], [-q * .8, y + l, out]); s.quad([-q * .8, y + l, out], [q * .8, y + l, out], [q * .8, y + l * .74, out * .98], [-q * .8, y + l * .74, out * .98]); }, (k + (row === 1 ? .5 : row === 2 ? .5 : 0)) / m * TAU);
}
/** A robed figure h tall, looking along +z; bent = head bowed. */
export function figure(s: Shape, h: number, bent = 0) {
  if (s.lod) { s.lathe([[h * .15, 0], [h * .12, h * .8], [h * .05, h]], 5); return; } s.at(0, 0, 0, () => s.lathe([[.17, 0], [.155, .12], [.13, .4], [.12, .55], [.145, .68], [.15, .78], [.1, .845], [.045, .86]].map(p => [p[0] * h, p[1] * h] as P2), 10, { soft: 60 }), 0, [1, 1, .78]); for (const q of [-1, 1]) s.bar([q * h * .14, h * .8, 0], [q * h * .15, h * .56, h * .07], h * .06, h * .07); for (let i = 0; i < 7; i++) { const a = (i - 3) * .42; s.bar([Math.sin(a) * h * .16, 0, Math.cos(a) * h * .125], [Math.sin(a) * h * .115, h * .52, Math.cos(a) * h * .085], h * .018, h * .03, [0, 0, 1]); }
  s.at(0, h * .85, bent * h * .06, () => s.lathe([[.03, 0], [.062, .05], [.066, .09], [.045, .135], [0, .15]].map(p => [p[0] * h, p[1] * h] as P2), 8, { soft: 70 }), 0, 1, bent * .6);
}
/** Stone vase. */
export const urn = (s: Shape, h: number) => s.lathe([[.22, 0], [.22, .06], [.1, .12], [.1, .18], [.3, .4], [.34, .6], [.24, .74], [.2, .78], [.28, .84], [.28, .88], [.1, .93], [0, 1]].map(p => [p[0] * h, p[1] * h] as P2), s.lod ? 6 : 12, { soft: 45 });
/** Points of an opening from bottom left over the arch to bottom right. pointed: 0 round, 1 equilateral, more = steeper; -1 = straight top. */
export function hole(cx: number, half: number, foot: number, spring: number, pointed = 1, n = 5): P2[] {
  if (pointed < 0) return [[cx - half, foot], [cx - half, spring], [cx + half, spring], [cx + half, foot]]; const r: P2[] = [[cx - half, foot]];
  if (!pointed) for (let k = 0; k <= n * 2; k++) { const a = Math.PI * (1 - k / n / 2); r.push([cx + Math.cos(a) * half, spring + Math.sin(a) * half]); }
  else { const R = half * (1 + pointed), top = Math.acos((R - half) / R); for (let k = 0; k <= n; k++) { const a = top * k / n; r.push([cx - half + R - Math.cos(a) * R, spring + Math.sin(a) * R]); } for (let k = n - 1; k >= 0; k--) { const a = top * k / n; r.push([cx + half - R + Math.cos(a) * R, spring + Math.sin(a) * R]); } }
  r.push([cx + half, foot]); return r;
}
export const disc = (cx: number, cy: number, r: number, n = 24): P2[] => Array.from({ length: n }, (_, k) => [cx + Math.sin(k / n * TAU) * r, cy + Math.cos(k / n * TAU) * r]);
/** A wall of any outline in the x-y plane (looking to +z) with holes `deep` metres deep. pane: what closes them (none: open). From afar the panes are only laid on. */
export function pierced(s: Shape, out: P2[], holes: P2[][], deep: number, pane?: Paint, o: { lit?: (k: number) => Partial<Paint>; ao?: number } = {}) {
  const wall = s.paintNow, flat = (p: P2[], z: number, h: P2[][] = []) => s.at(0, 0, z, () => s.flat(p.map(q => [q[0], -q[1]] as P2), 0, true, h.map(r => r.map(q => [q[0], -q[1]] as P2))), 0, 1, Math.PI / 2), cut = s.lod === 0 || !pane; flat(out, 0, cut ? holes : []);
  holes.forEach((h, k) => { if (pane) { s.paint({ ...pane, ...(o.lit?.(k) ?? {}), win: [pane.win?.[0] ?? .9, pane.win?.[1] ?? .9, pane.win?.[2] ?? 0, rnd(Math.round(h[0][0] * 31) + k * 7, Math.round(h[0][1] * 17))] }); flat(h, cut ? -deep : .12); } if (!cut || deep <= 0) { s.paint(wall); return; } s.paint({ ...wall, ao: (wall.ao ?? 1) * (o.ao ?? .72) }); let a = 0; h.forEach((p, i) => { const q = h[(i + 1) % h.length]; a += p[0] * q[1] - p[1] * q[0]; }); const r = a < 0 ? h : [...h].reverse(); r.forEach((p, i) => { const q = r[(i + 1) % r.length]; s.quad([p[0], p[1], 0], [p[0], p[1], -deep], [q[0], q[1], -deep], [q[0], q[1], 0]); }); s.paint(wall); });
}
/** Stepped buttress standing out from a wall at z = 0: [depth, top] from the bottom up, w wide; its weatherings slope. */
export function buttress(s: Shape, x: number, y: number, w: number, st: P2[]) {
  let b = y; st.forEach(([d, t], k) => { const e = st[k + 1]?.[0] ?? 0, r = (d - e) * 1.5; s.quad([x - w / 2, b, d], [x + w / 2, b, d], [x + w / 2, t, d], [x - w / 2, t, d]); s.quad([x + w / 2, b, d], [x + w / 2, b, 0], [x + w / 2, t, 0], [x + w / 2, t, d]); s.quad([x - w / 2, b, 0], [x - w / 2, b, d], [x - w / 2, t, d], [x - w / 2, t, 0]); s.quad([x - w / 2, t, d], [x + w / 2, t, d], [x + w / 2, t + r, e], [x - w / 2, t + r, e]); s.tri([x + w / 2, t, d], [x + w / 2, t, e], [x + w / 2, t + r, e]); s.tri([x - w / 2, t, e], [x - w / 2, t, d], [x - w / 2, t + r, e]); b = t; });
}
/** Gothic pinnacle: a small square shaft and a spirelet. */
export const pinnacle = (s: Shape, x: number, y: number, z: number, w: number, h: number) => { s.box(x, y, z, w, h * .42, w, 'ut'); if (!s.lod) { s.box(x, y + h * .4, z, w * 1.25, h * .05, w * 1.25, ''); } s.at(x, y + h * .44, z, () => { s.lathe([[w * .62, 0], [w * .1, h * .5], [w * .22, h * .52], [0, h * .57]], 4, { a0: Math.PI / 4, a1: Math.PI / 4 + TAU, flat: true }); }); };
/** Hipped or gabled roof over a rectangle: ridge along z. hip = how far the ridge ends stand in. */
export function roof(s: Shape, x0: number, x1: number, z0: number, z1: number, y: number, h: number, hip0 = 0, hip1 = 0) { const m = (x0 + x1) / 2; s.quad([x1, y, z1], [x1, y, z0], [m, y + h, z0 + hip0], [m, y + h, z1 - hip1]); s.quad([x0, y, z0], [x0, y, z1], [m, y + h, z1 - hip1], [m, y + h, z0 + hip0]); if (hip1) s.tri([x0, y, z1], [x1, y, z1], [m, y + h, z1 - hip1]); if (hip0) s.tri([x1, y, z0], [x0, y, z0], [m, y + h, z0 + hip0]); }
/** Four corner posts with braces between p and q (steel mast or truss), w and d across. */
export function lattice(s: Shape, p: V, q: V, w: number, d: number, t = .2, step = Math.max(w, d) * 1.1, side: V = [1, 0, 0]) {
  const f = unit(sub(q, p)), u = unit(cross(f, side)), r = cross(u, f), l = len(sub(q, p)), n = Math.max(1, Math.round(l / step)), at = (k: number, a: number, b: number): V => add(add(mid(p, q, k), r, a * w / 2), u, b * d / 2); if (s.lod > 1) { s.bar(p, q, w * .55, d * .55); return; }
  const C: P2[] = [[-1, -1], [1, -1], [1, 1], [-1, 1]]; for (const [a, b] of C) s.bar(at(0, a, b), at(1, a, b), t * (s.lod ? 1.5 : 1)); C.forEach(([a, b], k) => { const [c, e] = C[(k + 1) % 4]; for (let i = 0; i < n; i++) { const z = (i + k) % 2; s.bar(at(i / n, z ? c : a, z ? e : b), at((i + 1) / n, z ? a : c, z ? b : e), t * (s.lod ? 1 : .6)); if (!s.lod) s.bar(at(i / n, a, b), at(i / n, c, e), t * .6); } });
}
