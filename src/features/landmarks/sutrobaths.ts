/** The ruins of the Sutro Baths below Point Lobos: the pools behind the sea wall, the walls between them, the roofless boiler rooms, the walls on the slope, and the headland with its caves, its stairs and the platform on top; the islet before the beach.
 *  Plan: outlines of the map; heights from the laser survey (water 4.7 and 3.2 m, sea wall 5.2, platform 17.6); walls, caves and stairs from photographs. y is metres above the zero of the city, x east and z south of (-6715, -1130). */
import { PLAIN, rnd, type Landmark, type P2, type Paint, type Shape, type V } from './kit'; import { crag, plate, ridge, rock, soft, stone } from './rock'; import { inside } from './cliffhouse';
const X0 = -6715, Z0 = -1130, SEA = .6, POOL = 4.72, LOWER = 3.25, TOP = 17.7, W = (...a: number[]) => { const r: P2[] = []; for (let k = 0; k < a.length; k += 2) r.push([a[k] - X0, a[k + 1] - Z0]); return r; }, clamp = (v: number) => Math.min(1, Math.max(0, v));
const CONC: Paint = { c: 0x978b7a, s: PLAIN, rough: .95 }, HEAD: Paint = { c: 0xa69c8b, rough: .95 }, DAMP: Paint = { c: 0x564f43, rough: .7 }, PALE: Paint = { c: 0xc2bcae, rough: .9 }, OLD: Paint = { c: 0xa39b8c, rough: .95 }, STEP: Paint = { c: 0x8f8272, rough: .95 }, MURKY: Paint = { c: 0x1d2622, rough: .3 };
/** Shore of the lower pool, drawn a little into the ground; the water of the big one belongs to the tiles. */
const NORTH = W(-6741, -1171, -6740.6, -1162, -6735.4, -1155, -6727.5, -1152.4, -6712, -1151.4, -6714.2, -1161, -6714.8, -1172.4, -6727.2, -1172.6, -6737.4, -1178.4);
/** The platform on the headland; the cliff under it from west to east: foot and rim. */
const FLAT = W(-6756.5, -1196.8, -6750, -1194.8, -6741, -1195.6, -6732, -1197.4, -6721, -1199.4, -6719, -1204.5, -6726, -1207.6, -6734, -1210, -6742, -1213, -6743.5, -1221, -6744.5, -1235, -6748, -1242, -6756, -1243, -6763, -1238.5, -6766, -1230, -6765, -1219, -6761.5, -1211, -6758.6, -1204);
const FOOT = W(-6771, -1211, -6769.4, -1200, -6763.6, -1191.6, -6754.2, -1187, -6744, -1186, -6733.6, -1187.4, -6723.6, -1190.4, -6713.6, -1195, -6705, -1201), RIM = W(-6763, -1215, -6760, -1204, -6756.5, -1197, -6750, -1194.4, -6741, -1195.2, -6732, -1197, -6722, -1199.2, -6713, -1203.4, -6704.5, -1207);
const len = (a: P2, b: P2) => Math.hypot(b[0] - a[0], b[1] - a[1]);
/** Points along r every `step` metres, with the direction to the right of the way. */
const walk = (r: P2[], step: number) => { const o: { p: P2; n: P2; u: number }[] = []; let u = 0; for (let k = 0; k + 1 < r.length; k++) { const [a, b] = [r[k], r[k + 1]], l = len(a, b), m = Math.max(1, Math.round(l / step)); for (let i = k ? 1 : 0; i <= m; i++) { const t = i / m, q = i === m && k + 2 < r.length ? r[k + 2] : null, d: P2 = [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; if (q) { const e = len(b, q); d[0] += (q[0] - b[0]) / e; d[1] += (q[1] - b[1]) / e; const h = Math.hypot(d[0], d[1]); d[0] /= h; d[1] /= h; } o.push({ p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], n: [-d[1], d[0]], u: u + l * t }); } u += l; } return o; };
/** A broken wall along r, w thick: its head is chipped by up to `rag`; base and head are heights or follow the ground. bump: one cannot ride through. */
function ruin(s: Shape, r: P2[], w: number, base: number | null, top: number, o: { rag?: number; seed?: number; bump?: boolean; paint?: Paint; wet?: number; step?: number } = {}) {
  const near = !s.lod, P = walk(r, near ? o.step ?? 1.15 : 4.5), sd = o.seed ?? 1, rag = o.rag ?? .35, g = (x: number, z: number) => s.ground(x, z), R = P.map(({ p, n, u }, i) => { const e = w / 2 * (near ? .94 + rnd(i, sd) * .12 : 1), y = g(p[0], p[1]), b = base ?? y - .6, h = (base === null ? y : 0) + top - rag * (rnd(i, sd + 7) ** 2 * .6 + (rnd(i >> 1, sd + 9) > .8 ? .4 : 0)); void u; return { a: [p[0] - n[0] * e, p[1] - n[1] * e] as P2, c: [p[0] + n[0] * e, p[1] + n[1] * e] as P2, b, h: Math.max(b + .1, h), m: Math.min(h, o.wet ?? -99) }; });
  const v = (q: P2, y: number): V => [q[0], y, q[1]]; for (let i = 0; i + 1 < R.length; i++) { const p = R[i], q = R[i + 1]; for (const [A, B, y0, y1, z0, z1, wet] of [[p, q, p.b, Math.max(p.b, p.m), q.b, Math.max(q.b, q.m), true], [p, q, Math.max(p.b, p.m), p.h, Math.max(q.b, q.m), q.h, false]] as [typeof p, typeof p, number, number, number, number, boolean][]) { if (y1 - y0 < .02) continue; s.paint(wet ? DAMP : o.paint ?? CONC); s.quad(v(A.c, y0), v(B.c, z0), v(B.c, z1), v(A.c, y1)); s.quad(v(B.a, z0), v(A.a, y0), v(A.a, y1), v(B.a, z1)); } s.paint(o.paint ?? HEAD); s.quad(v(p.c, p.h), v(q.c, q.h), v(q.a, q.h), v(p.a, p.h)); }
  s.paint(o.paint ?? CONC); const f = R[0], e = R[R.length - 1]; s.quad(v(f.a, f.b), v(f.c, f.b), v(f.c, f.h), v(f.a, f.h)); s.quad(v(e.c, e.b), v(e.a, e.b), v(e.a, e.h), v(e.c, e.h));
  if (near && o.bump !== false) for (let k = 0; k + 1 < r.length; k++) s.fence(r[k], r[k + 1], w / 2 + .05);
}
function pools(s: Shape) {
  const near = !s.lod; s.paint(MURKY); s.flat(NORTH, LOWER);
  // the sea wall and the walls round the northern end of the big pool; the free wall in the water has lost its end
  ruin(s, W(-6735.9, -1076.6, -6736.2, -1110, -6736.6, -1151.2), 1.35, .2, 5.28, { rag: .14, seed: 3, wet: POOL + .1, bump: false }); ruin(s, W(-6735.6, -1141.2, -6720.8, -1141.2), 1.05, 3.6, 5.72, { rag: .5, seed: 11, wet: POOL + .2 }); ruin(s, W(-6736.8, -1151, -6720, -1151, -6703.6, -1150.9), 1.3, 2.6, 5.78, { rag: .22, seed: 5, wet: POOL + .1, bump: false });
  s.paint(CONC); s.prism(W(-6717.6, -1150.4, -6717.2, -1140.4, -6713.4, -1140.6, -6712.2, -1145, -6712.4, -1150.4), 3.6, 5.36); if (near) { s.paint(HEAD); s.box(1.2, 5.36, -12.4, 1, .5, .8, 'u'); s.box(-1.4, 5.36, -17.6, .7, .35, 1.2, 'u'); }
  // the round wall of the lower pool, taller towards the sea; the channel with its two walls; the old walls at the foot of the cliff
  ruin(s, W(-6735.6, -1151.4, -6736.2, -1156, -6740.2, -1162.4, -6741.4, -1168, -6741, -1173, -6738.4, -1178.2, -6736, -1181), .95, .4, 5.15, { rag: .3, seed: 21, wet: LOWER + .3 }); ruin(s, W(-6735, -1155.4, -6727.5, -1153, -6718.4, -1152.8), .7, 2.4, 4.7, { rag: .5, seed: 23, wet: LOWER + .3 });
  ruin(s, W(-6712.2, -1152, -6714.4, -1161, -6714.9, -1172.4), .6, 2.6, 5.2, { rag: .25, seed: 25, wet: LOWER + .2 }); ruin(s, W(-6709.2, -1166, -6711.2, -1173, -6714.9, -1172.8), .6, 3.4, 5.9, { rag: .3, seed: 27 }); for (const [r, h, k] of [[W(-6736.4, -1181.4, -6741.6, -1186.4, -6733, -1186.8, -6728.6, -1185.3), 1.3, 29], [W(-6726.4, -1184.6, -6719.4, -1178.6), .95, 30], [W(-6718.6, -1177.2, -6716.2, -1172.6), 1.4, 32]] as [P2[], number, number][]) ruin(s, r, .5, null, h, { rag: .95, seed: k, paint: OLD, step: .8 });
  if (near) { ruin(s, W(-6728, -1151.6, -6728, -1153), .5, 2.6, 5, { seed: 31 }); ruin(s, W(-6722, -1151.6, -6722, -1152.6), .5, 2.6, 4.9, { seed: 33 }); s.paint(MURKY); s.flat(W(-6714.2, -1161, -6709.6, -1165.8, -6711.2, -1172.8, -6714.8, -1172.6), 4.9); }
}
/** Boiler rooms without a roof: thick walls in layers, two rows of chambers. */
function boilers(s: Shape) {
  const A = W(-6710.4, -1164.7)[0], B = W(-6704.3, -1150.9)[0], C = W(-6696.9, -1150.9)[0], D = W(-6702.9, -1164.9)[0], at = (u: number, v: number): P2 => [A[0] + (B[0] - A[0]) * u + (D[0] - A[0]) * v, A[1] + (B[1] - A[1]) * u + (D[1] - A[1]) * v], y = 4.6, near = !s.lod; void C;
  ruin(s, [at(0, 0), at(1, 0), at(1, 1), at(0, 1), at(0, 0)], .85, y, 7.75, { rag: .75, seed: 41, step: .9 }); ruin(s, [at(-.03, -.05), at(1.03, -.05), at(1.03, 1.05), at(-.03, 1.05), at(-.03, -.05)], .5, y, 6.35, { rag: .4, seed: 43, bump: false }); ruin(s, [at(0, .5), at(1, .5)], .6, y, 7.45, { rag: .8, seed: 45 }); for (let k = 1; k < 5; k++) ruin(s, [at(k / 5, 0), at(k / 5, 1)], .55, y, 7.5, { rag: .9, seed: 47 + k });
  if (near) { s.paint({ ...DAMP, ao: .7 }); for (let k = 0; k < 5; k++) for (const v of [0, .5]) s.flat([at((k + .05) / 5, v + .04), at((k + .95) / 5, v + .04), at((k + .95) / 5, v + .46), at((k + .05) / 5, v + .46)].reverse(), 5.75 + rnd(k, v * 2) * .35); }
}
/** What is left on the slope under the road: retaining walls along it, some posts. */
function slope(s: Shape) {
  const near = !s.lod; for (const [r, h, k] of [[W(-6734, -1064.6, -6722, -1062.6, -6711, -1061.4), 1.15, 61], [W(-6729, -1055.4, -6716, -1054.6, -6703, -1056.4, -6694, -1058.6), 1.5, 63], [W(-6722, -1047.4, -6709, -1048.2, -6700, -1050.6), 1.3, 65], [W(-6698, -1066, -6689, -1068.8, -6684, -1074), .8, 67]] as [P2[], number, number][]) ruin(s, r, .6, null, h, { rag: 1, seed: k }); if (!near) return;
  for (const [x, z, h] of [[-6724.5, -1058, 2.6], [-6719, -1057.4, 3.1], [-6706, -1053.4, 2.2], [-6713.4, -1051, 1.6]]) { const [p] = W(x, z), y = s.ground(p[0], p[1]); s.paint(CONC); s.box(p[0], y - .5, p[1], .55, h + .5, .55, 'u'); s.solid(p[0], p[1], .4); }
}
/** The face of the headland towards the baths: a skin between foot and rim with ledges, clefts and two caves. */
const STAIR = W(-6756.2, -1197, -6768, -1198.4), LAND = 6.6, CAVES = [[...W(-6737.5, -1186.9)[0], 2.7, 3.4], [...W(-6750, -1186.6)[0], 1.8, 2.3]];
function bluff(s: Shape) {
  const near = !s.lod, st = near ? .7 : 2.6, F = walk(FOOT, st), nv = near ? 20 : 6, R = walk(RIM, 1), L = R[R.length - 1].u, l = F[F.length - 1].u, X: number[] = [], Y: number[] = [], Z: number[] = [], ao: number[] = [], grow: number[] = [], I: number[] = [], w = nv + 3;
  // rim points at the same share of the way as the foot
  const rim = (t: number): P2 => { const u = t * L; let k = 0; while (k + 2 < R.length && R[k + 1].u < u) k++; const f = clamp((u - R[k].u) / (R[k + 1].u - R[k].u || 1)); return [R[k].p[0] + (R[k + 1].p[0] - R[k].p[0]) * f, R[k].p[1] + (R[k + 1].p[1] - R[k].p[1]) * f]; };
  F.forEach(({ p, u }, i) => { const t = u / l, q = rim(t), d = len(p, q) || 1, dx = (q[0] - p[0]) / d, dz = (q[1] - p[1]) / d, y0 = Math.min(s.ground(p[0], p[1]) - .9, 9), y1 = Math.max(TOP - .05, s.ground(q[0], q[1]) + .1), ends = clamp(Math.min(t, 1 - t) * 9);
    for (let j = 0; j < w; j++) { const v = Math.min(1, j / nv), back = j > nv ? (j - nv) * 1.5 : 0, y = y0 + (y1 - y0) * v, b = (y + u * .24 + (soft(u / 13, v * 2, 5) - .5) * 3) / 2.7, a = Math.floor(b), led = a + clamp((b - a - .55) / .4) - b, c1 = ridge(u / 9, v * .6, 2) ** 8, c2 = ridge(u / 3.7, v * .8, 3) ** 6;
      let out = back ? 0 : (.4 + soft(u / 9, v * 1.6, 1) * 2.4 + plate(u / 5.5, y / 6, 21) * 1.5 + plate(u / 2.6, y / 1.9, 22) * .6 - led * 1.3 - c1 * 2.4 - c2 * .7) * ends * (1 - v ** 6 * .8), h = Math.min(1, v ** 1.7), dark = 1 - .55 * Math.max(c1, c2 * .6), x = p[0], z = p[1], cave = false;
      x += dx * d * h; z += dz * d * h; for (const [cx, cz, cr, ch] of CAVES) { const e = Math.hypot(p[0] - cx, p[1] - cz) / cr, g = (y - y0 - .9) / ch, m = e * e * (.8 + .4 * soft(u, y / 2, 31)) + (g > 0 ? g * g : 0); if (m < 1.25) { const k = clamp((1.25 - m) / .45); out = out * (1 - k) - 4.2 * k * Math.sqrt(clamp(1.3 - m)); dark *= 1 - .88 * k; cave = true; } }
      { const [ax, az] = STAIR[0], [bx, bz] = STAIR[1], q = clamp(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)), e = Math.hypot(x - ax - (bx - ax) * q, z - az - (bz - az) * q), k = clamp((3 - e) / 1.6); out = out * (1 - k) - .5 * k; }
      if (cave) while (out < -.4 && s.ground(x - dx * out, z - dz * out) > y - .25) out += .3;
      X.push(x - dx * out + dx * back); Z.push(z - dz * out + dz * back); Y.push(back ? y1 - .02 * (j - nv) : y); ao.push(Math.max(.08, dark)); grow.push(clamp((v - .8) * 4) * soft(u / 5, 3, 8)); } });
  for (let i = 0; i + 1 < F.length; i++) for (let j = 0; j + 1 < w; j++) { const a = i * w + j, b = a + w; I.push(a, b, a + 1, b, b + 1, a + 1); }
  stone(s, X, Y, Z, I, SEA, { ao, grow });
  // the caves go on into the dark
  s.paint({ c: 0x0b0a09, rough: 1 }); for (const [cx, cz, cr, ch] of CAVES) { const y = s.ground(cx, cz) - .4, z = cz + (near ? -1.3 : 1.1), n = near ? 9 : 4, P = Array.from({ length: n + 1 }, (_, k): V => { const a = k / n * Math.PI; return [cx + Math.cos(a) * cr * 1.02, y + Math.sin(a) ** .8 * (ch + .5), z]; }); for (let k = 0; k < n; k++) s.tri([cx, y, z], P[k], P[k + 1]); }
}
function headland(s: Shape) {
  const near = !s.lod, wall = (x: number, z: number) => inside(BAND, x, z); crag(s, -85, 22, -134, -48, near ? 1.15 : s.lod > 1 ? 9 : 3.4, SEA, (x, z) => inside(FLAT, x, z) || wall(x, z) ? 0 : x > 8 ? clamp((20 - x) / 8) : z > -58 && x > -48 ? 0 : 1, { from: .5 });
  if (s.lod > 1) { s.paint({ c: 0x82786a }); s.prism(FLAT, 3, TOP); return; } bluff(s);
  // floor and white breast walls of the platform, the way up to it, the stairs in the cliff
  s.paint({ c: 0xa9a497, rough: .95 }); s.flat([...FLAT].reverse(), TOP); s.paint(CONC); const n = FLAT.length; for (let k = 4; k < n; k++) { const a = FLAT[k], b = FLAT[(k + 1) % n]; s.quad([b[0], TOP - 5, b[1]], [a[0], TOP - 5, a[1]], [a[0], TOP, a[1]], [b[0], TOP, b[1]]); s.quad([a[0], TOP - 5, a[1]], [b[0], TOP - 5, b[1]], [b[0], TOP, b[1]], [a[0], TOP, a[1]]); }
  const inn = ([x, z]: P2): P2 => { const c = W(-6753, -1218)[0], d = Math.hypot(x - c[0], z - c[1]); return [x + (c[0] - x) / d * .5, z + (c[1] - z) / d * .5]; }, [g, h] = [inn([STAIR[0][0] - .5, STAIR[0][1] - 1.2]), inn([STAIR[0][0] + 1.1, STAIR[0][1] + .5])]; for (const r of [[...FLAT.slice(9).map(inn), g], [h, ...FLAT.slice(1, 5).map(inn)]]) ruin(s, r, .32, TOP - .3, TOP + .95, { rag: .08, seed: 71, paint: PALE, step: 2.4 });
  // the stairs run down the nose of the rock, between low walls, on a rib of rock of their own
  const [[ax, az], [bx, bz]] = STAIR, run = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / run, uz = (bz - az) / run, m = near ? 32 : 6, line = (t: number) => TOP + (LAND - TOP) * t, q = Math.atan2(-uz, ux);
  crag(s, Math.min(ax, bx) - 6, Math.max(ax, bx) - 1, Math.min(az, bz) - 7, Math.max(az, bz) + 7, near ? .9 : 2.6, SEA, () => 2, { high: .3, grow: 0, ground: (x, z) => { const t = ((x - ax) * ux + (z - az) * uz) / run, o = Math.abs((x - ax) * uz - (z - az) * ux), over = Math.max(0, t - 1) * run; return Math.max(SEA - 3, line(clamp(t)) - 1.7 - Math.max(0, o - 1.1) * (2.1 + soft(x / 3, z / 3, 61)) - over * 2.4); } });
  s.paint(STEP); for (let k = 0; k < m; k++) { const t = (k + .5) / m; s.at(ax + (bx - ax) * t, 0, az + (bz - az) * t, () => s.box(0, line((k + 1) / m) - 1.5, 0, run / m + .03, 1.5, 1.6, 'u'), q); }
  s.paint(CONC); for (const e of [-1, 1]) { const ox = -uz * e * .92, oz = ux * e * .92; s.bar([ax + ox, TOP - .25, az + oz], [bx + ox, LAND - .25, bz + oz], .26, 1.5); }
}
const BAND: P2[] = [...FOOT.slice(0, 8).map(([x, z]) => [x, z + 1.5] as P2), ...RIM.slice(0, 8).reverse().map(([x, z]) => [x, z - 2] as P2)];
/** Boulders heaped against the sea wall, bigger ones under the headland. */
function riprap(s: Shape) {
  const near = !s.lod, put = (r: P2[], n: number, wide: number, lo: number, hi: number, seed: number) => { const P = walk(r, 1); for (let i = 0; i < n; i++) { const q = P[Math.floor((i + rnd(i, seed)) / n * (P.length - 1))], o = (rnd(i, seed + 1) - .5) * wide, x = q.p[0] + q.n[0] * o, z = q.p[1] + q.n[1] * o, a = (lo + rnd(i, seed + 2) ** 2 * (hi - lo)) * (near ? 1 : 1.5), g = Math.max(SEA - .5, s.ground(x, z)); rock(s, x, g - a * .15, z, a * (1 + rnd(i, seed + 3) * .5), a * (.65 + rnd(i, seed + 4) * .45), a, rnd(i, seed + 5) * 6, seed * 50 + i, SEA, near ? a > 1.4 ? 12 : 8 : 5, near ? a > 1.4 ? 6 : 4 : 3); } };
  put(W(-6741.5, -1078, -6741.5, -1110, -6742.4, -1152), near ? 100 : 30, 8.5, .5, 1.25, 81); put(W(-6744.5, -1152, -6747, -1168, -6745, -1184), near ? 40 : 14, 9, .7, 1.7, 83); put(W(-6748, -1187, -6758, -1188, -6768, -1194, -6776, -1206), near ? 26 : 10, 7, 1, 2.8, 85); put(W(-6744, -1074, -6754, -1067, -6762, -1058), near ? 26 : 8, 8, .7, 1.8, 87);
  const [p] = W(-6715.8, -1153.4); rock(s, p[0], 3.4, p[1], 2, 2.7, 1.6, .5, 7, SEA - 3, near ? 16 : 7, near ? 7 : 3);
}
/** Height of a rock in the sea: steep sides inside the ring r, h high at a place. */
export const islet = (r: P2[], h: (x: number, z: number) => number, steep: number) => (x: number, z: number) => { let d = 1e9; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [a, b] = r[j], [c, e] = r[i], u = c - a, v = e - b, t = clamp(((x - a) * u + (z - b) * v) / (u * u + v * v)), p = x - a - u * t, q = z - b - v * t; d = Math.min(d, p * p + q * q); } d = Math.sqrt(d) * (inside(r, x, z) ? 1 : -1); return d < 0 ? SEA - 1.2 + Math.max(-3, d * .5) : SEA - 1.2 + (h(x, z) + 1.2 - SEA) * (1 - (1 - clamp(d / steep)) ** 2.2); };
const ISLET = W(-6811, -1065, -6806, -1060, -6801, -1052, -6795, -1047, -6789, -1058, -6789, -1075, -6791, -1087, -6797, -1097, -6811, -1096, -6807, -1086, -6808, -1078, -6812, -1073);
export const sutrobaths: Landmark = {
  name: 'Sutro Baths', x: X0, z: Z0, yaw: 0, y: 0, r: 105, h: 26, near: 340, mid: 1600, land: 150,
  floor: (x, z) => inside(FLAT, x, z) ? TOP : x > -22 && x < -20.3 && z > -21.6 && z < 53.4 ? 5.26 : z > -21.6 && z < -20.4 && x > -21.6 && x < 11.4 ? 5.7 : inside(PIER, x, z) ? 5.36 : null,
  build(s) {
    const f = s.lod; headland(s); crag(s, -99, -72, 31, 85, f ? f > 1 ? 7 : 3 : 1, SEA, () => 2, { ground: islet(ISLET, (x, z) => 8.6 - Math.abs(z - 56) * .13 + (x + 86) * .12, 6.5), white: .12, grow: 0 });
    if (f > 1) { s.paint(CONC); s.box(-21.3, 1, 16, 1.6, 4.3, 74, 'u'); s.box(11.4, 4.6, -28, 8, 3, 14, 'u'); return; }
    pools(s); boilers(s); slope(s); riprap(s);
  }
};
const PIER = W(-6717.6, -1150.4, -6717.2, -1140.4, -6713.4, -1140.6, -6712.2, -1145, -6712.4, -1150.4);
