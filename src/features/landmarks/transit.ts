/** Transit Center, 425 Mission St (2018): 427 m long and up on columns, so that First and Fremont run through under it. A white pierced metal screen waves round the bus deck; on the roof, 21 m up, lies a park with trees, a path and glass domes.
 *  Local x runs along the house to Second Street, z out to Mission Street; y = 0 is 5.3 m above the sea. Under it everything stays free that is a street or a bus lane in the graph. */
import { GRID, LAMP, LEAF, PLAIN, rnd, TAU, type Landmark, type P2, type Shape, type V } from './kit';
const L = 213.5, W = 23.4, R = 9, SOFFIT = 8.7, PARK = 20.3, CX = 3587.6, CZ = -2121.7, WHITE = { c: 0xe2e3e1, rough: .55 }, STEEL = { c: 0xd3d5d4, rough: .5 };
/** The outline at the length u round it: place and way out. It runs as ring() does: along the front to +x, then round the back. */
const Q = Math.PI / 2 * R, A = 2 * (L - R), B = 2 * (W - R), ROUND = 2 * (A + B) + 4 * Q;
function edge(u: number): [number, number, number, number] {
  u = (u % ROUND + ROUND) % ROUND; const turn = (x: number, z: number, a: number): [number, number, number, number] => [x + Math.sin(a) * R, z + Math.cos(a) * R, Math.sin(a), Math.cos(a)];
  if (u < A) return [-L + R + u, W, 0, 1]; u -= A; if (u < Q) return turn(L - R, W - R, u / R); u -= Q; if (u < B) return [L, W - R - u, 1, 0]; u -= B; if (u < Q) return turn(L - R, -W + R, Math.PI / 2 + u / R); u -= Q;
  if (u < A) return [L - R - u, -W, 0, -1]; u -= A; if (u < Q) return turn(-L + R, -W + R, Math.PI + u / R); u -= Q; if (u < B) return [-L, -W + R + u, -1, 0]; return turn(-L + R, W - R, Math.PI * 1.5 + (u - B) / R);
}
const ring = (n: number, out: number): P2[] => Array.from({ length: n }, (_, k) => { const [x, z, a, b] = edge(k / n * ROUND); return [x + a * out, z + b * out]; });
const wave = (u: number, long: number, at = 0) => Math.sin((u / ROUND * Math.round(ROUND / long) + at) * TAU);
/** The buses leave by a ramp of their own, through the screen at the back. */
const gate = (x: number, z: number) => z < 0 && x > 183 && x < 210;
/** Where the two streets cross under the house. */
const street = (x: number, r = 9.5) => Math.abs(x + 8.4) < r || Math.abs(x + 117) < r;
const HALLS: [number, number][] = [[6.3, 51.5], [64.6, 103.2], [116.3, 180.9], [-101.3, -21.8]], DOMES: [number, number, number][] = [[-77, 0, 10.5], [-142.4, -.6, 6.6], [83.3, -.5, 6.6]];
export const transit: Landmark = {
  name: 'Transit Center', x: CX, z: CZ, yaw: 225, y: 5.3, r: 150, h: 30, near: 260, mid: 1100, land: 240,
  build(s) {
    const far = s.lod > 1, n = far ? 72 : s.lod ? 150 : 312, land = (x: number, z: number) => far ? (x + 60) * .0082 : s.ground(x, z);
    // ---- the screen: it bellies out, and every bay a little differently
    const T = far ? [0, .5, 1] : s.lod ? [0, .3, .7, 1] : [0, .14, .32, .52, .72, .88, 1], low = (u: number) => 8.2 + wave(u, 26) * .4 + wave(u, 71, .3) * .3, top = (u: number) => 21.2 + wave(u, 47, .1) * 1.1 + wave(u, 21, .4) * .35;
    const skin = (u: number, t: number): V => { const [x, z, a, b] = edge(u), y0 = gate(x, z) ? 16.2 : low(u), y = y0 + (top(u) - y0) * t, h = (y - 8) / 13, o = .7 + Math.sin(Math.PI * Math.min(1, h * .82 + .1)) * (1.9 + wave(u, 26, .2) * .75) + (1 - h) * wave(u, 19, .6) * .25; return [x + a * o, y, z + b * o]; };
    const rows = T.map(t => Array.from({ length: n }, (_, k) => skin(k / n * ROUND, t))), cells = Math.round(ROUND / .44), uv = (k: number, r: number): P2 => { const u = k / n; return [u * cells, (rows[r][k % n][1] - 8) / .44 + wave(u * ROUND, 34) * 1.2]; };
    s.paint({ c: 0xe9eae8, s: GRID, win: [.58, .58, .42, .2], glow: .34, rough: .5, metal: .15 }); s.loft(rows, { smooth: true, uv }); if (!far) { s.paint({ c: 0xb9bcbc, s: GRID, win: [.56, .56, .5, .6], rough: .6 }); s.loft([...rows].reverse().slice(0, 3).map(r => r.map(p => [p[0], p[1], p[2]] as V)), { smooth: true, uv: (k, r) => uv(k, T.length - 1 - r) }); }
    // ---- the underside with its lamps, the wall behind the buses' gate
    const m = Math.min(n, 156), under = ring(m, .9); s.paint({ ...WHITE, ao: .8, glow: .1 }); s.flat(under, SOFFIT - .35, false); s.loft([Array.from({ length: n }, (_, k): V => { const [x, z, a, b] = edge(k / n * ROUND), p = rows[0][k]; return p[1] > 12 ? p : [x + a * .5, SOFFIT - .34, z + b * .5]; }), rows[0]], { smooth: true });
    if (!far) {
      // the bus deck behind the gate, 14.65 m above the sea like the end of the ramp, and a boom across: a scooter goes no further
      const D = 9.35, a = 183, b = 210, z0 = -24.2, z1 = -16; s.paint({ c: 0x4a4f52, s: GRID, win: [.9, .8, .3, .5], glow: .5 }); s.quad([b, D, z1], [a, D, z1], [a, PARK, z1], [b, PARK, z1], [0, 0, 8, 3]); s.paint({ c: 0x6f7375, rough: .9 }); s.quad([a, D, z1], [b, D, z1], [b, D, z0], [a, D, z0]); s.paint({ ...STEEL, ao: .7 }); s.quad([a, D, z0], [a, D, z1], [a, PARK, z1], [a, PARK, z0]); s.quad([b, D, z1], [b, D, z0], [b, PARK, z0], [b, PARK, z1]); s.quad([b, SOFFIT - .4, z0], [a, SOFFIT - .4, z0], [a, D, z0], [b, D, z0]);
      for (let k = 0; k < 18; k++) { s.paint({ c: k % 2 ? 0xf0f0ec : 0xb8322a, rough: .5 }); s.box(a + 1 + (k + .5) * 1.4, D + .85, -25.4, 1.4, .16, .1, ''); } s.paint(STEEL); for (const x of [a + 1, 196.6, b - 1]) s.box(x, D, -25.4, .22, 1.15, .22); for (const x of [187.9, 200.4, 209.5]) { s.box(x, D - .4, -25.7, .3, 1.5, 3.2); if (!s.lod) s.fence([x, -25.4], [x, -28.2], .45, .5, D); } if (!s.lod) s.fence([a, -25.4], [b, -25.4], .5, .8, D);
    }
    if (!s.lod) { s.paint({ c: 0xfff1d8, s: LAMP, glow: .5 }); for (let x = -204; x <= 206; x += 8.2) for (const z of [-19.5, -7, 7, 19.5]) s.box(x, SOFFIT - .43, z, 1.5, .08, .16, 't'); }
    // ---- the halls at street level: glass between slim posts, two floors high
    for (const [a, b] of HALLS) {
      const w = b - a, x = (a + b) / 2, f = Math.min(land(a, 15), land(b, 15), land(a, -15), land(b, -15)) - .5, z0 = -16, z1 = 15.4, nx = Math.round(w / 2.7), nz = 12, side = (p: V, q: V, k: number) => s.quad(p, q, [q[0], SOFFIT, q[2]], [p[0], SOFFIT, p[2]], [0, .1, k, 2.05]);
      s.paint({ c: 0xc9cfd0, s: GRID, win: [.95, .93, .2, .35], glow: .85, rough: .35, metal: .3 }); side([a, f, z1], [b, f, z1], nx); side([b, f, z1], [b, f, z0], nz); side([b, f, z0], [a, f, z0], nx); side([a, f, z0], [a, f, z1], nz);
      if (far) continue; s.paint(STEEL); for (const z of [z0 - .15, z1 + .15]) { s.box(x, 4.4, z, w + .5, .7, .3, ''); s.box(x, SOFFIT - .75, z, w + .5, .4, .24, 't'); } if (s.lod) continue;
      // doors under a flat canopy
      for (let d = a + 9; d < b - 6; d += 18) for (const q of [-1, 1]) { const z = q > 0 ? z1 : z0, g = land(d, z + q * 1.5); s.paint(STEEL); s.box(d, g + 2.75, z + q * .9, 7.4, .22, 1.9, ''); s.paint({ c: 0x23292c, s: GRID, win: [.86, .92, .1, .7], glow: .95, rough: .3 }); s.at(d, g, z + q * .12, () => s.quad([-3.4, 0, 0], [3.4, 0, 0], [3.4, 2.75, 0], [-3.4, 2.75, 0], [0, .04, 4, 1]), q > 0 ? 0 : Math.PI); }
      for (const z of [z0, z1]) s.fence([a, z], [b, z], .5, 1.4); for (const q of [a, b]) s.fence([q, z0], [q, z1], .5, 1.4);
    }
    // ---- the leaning columns: pairs along both sides; between Fremont and Beale in the middle, clear of the bus lanes
    const post = (x: number, z: number, to: P2[], r: number) => { const g = land(x, z) - .4; s.paint(WHITE); for (const [a, b] of to) s.rod([x, g, z], [a, SOFFIT, b], r, s.lod ? 5 : 10, r * .8); if (!s.lod) s.solid(x, z, .62); };
    if (!far) {
      for (const q of [-1, 1]) for (let k = 0; k < 23; k++) { const x = -99 + k * 13.6, z = q * 20.6; if (x > 209 || street(x, 11.5) || gate(x, z) || gate(x + 4, z) || gate(x - 4, z)) continue; const reach = [-3.9, 3.9].filter(d => !street(x + d, 8)); post(x, z, reach.map(d => [x + d, z + q * 1.7] as P2), .4); if (k % 2) post(x, z, [[x, z]], .5); }
      for (let x = -205; x < -127; x += 13) post(x, -.4, [[x - 2.6, -9], [x + 2.6, 8.2]], .46);
    }
    // ---- the park
    const inner = ring(m, -.5), kerb = ring(m, .35); s.paint(STEEL); for (let k = 0; k < m; k++) { const a = kerb[k], b = kerb[(k + 1) % m], c = inner[k], d = inner[(k + 1) % m]; s.quad([a[0], 21.1, a[1]], [b[0], 21.1, b[1]], [d[0], 21.1, d[1]], [c[0], 21.1, c[1]]); if (!far) s.quad([d[0], PARK, d[1]], [c[0], PARK, c[1]], [c[0], 21.1, c[1]], [d[0], 21.1, d[1]]); }
    s.paint({ c: 0x4d6d31, s: LEAF }); s.flat(inner, PARK);
    const way = (u: number, o: number): V => { const [x, z, a, b] = edge(u), i = -6.6 + wave(u, 58) * 1.5 + o; return [x + a * i, PARK + .06, z + b * i]; }, w = far ? 48 : 140;
    if (!far) { s.paint({ c: 0xaeb0b4, rough: .9 }); for (let k = 0; k < w; k++) { const u = k / w * ROUND, v = (k + 1) / w * ROUND; s.quad(way(u, 1.9), way(v, 1.9), way(v, -1.9), way(u, -1.9)); } for (const [x, z, r] of [[-77, 0, 14.5], [83.3, -.5, 10], [135, 0, 9]]) s.flat(Array.from({ length: 24 }, (_, k) => [x + Math.sin(k / 24 * TAU) * r, z + Math.cos(k / 24 * TAU) * r] as P2), PARK + .04); }
    // plants that hang over the edge
    s.paint({ c: 0x40582d, s: LEAF }); const tall = (k: number, seed: number) => 21.2 + rnd(k, seed) * (far ? 3.4 : 1.1), hedge = far ? 72 : s.lod ? 150 : 260; for (let k = 0; k < hedge; k++) { const at = (j: number, i: number, y: number): V => { const [x, z, a, b] = edge(j / hedge * ROUND); return [x + a * i, y, z + b * i]; }, p = k, q = (k + 1) % hedge; s.quad(at(p, -.3, 20.9), at(p + 1, -.3, 20.9), at(p + 1, -1, tall(q, 3)), at(p, -1, tall(p, 3))); s.quad(at(p, -1, tall(p, 3)), at(p + 1, -1, tall(q, 3)), at(p + 1, -3.2, PARK), at(p, -3.2, PARK)); }
    // domes over the halls, the café at the end of Second Street, lifts
    for (const [x, z, r] of DOMES) s.at(x, PARK, z, () => { s.paint(STEEL); s.lathe([[r + .7, 0], [r + .7, .9], [r, .9]], far ? 10 : 28); s.paint({ c: 0xcfd8d8, s: GRID, win: [.94, .92, .72, .4], glow: .6, rough: .25, metal: .3 }); s.lathe([[r, .9], [r * .86, 1.9], [r * .6, 2.8], [r * .3, 3.3], [0, 3.45]], far ? 10 : 28, { soft: 60, uv: [18, .55] }); });
    s.paint({ c: 0x8d9698, s: GRID, win: [.93, .9, .35, .3], glow: .8, rough: .4 }); s.prism([[150, 9], [178, 9], [178, -9], [150, -9]], PARK, PARK + 4.6, { uv: [2.4, 4.6], top: false }); s.paint(WHITE); s.box(164, PARK + 4.6, 0, 32, .7, 22, ''); if (!far) s.box(166, PARK + 5.3, 0, 18, 1.8, 10);
    for (const x of [-27, 17, 119, -106]) { s.paint({ c: 0xaab4b6, s: GRID, win: [.92, .9, .5, .2], glow: .7, rough: .3 }); s.box(x, PARK, -.5, 6.5, 4, 5, 'ut'); s.paint(WHITE); s.box(x, PARK + 4, -.5, 7.4, .3, 6, ''); }
    // the bridge over to the tower next door
    s.paint(STEEL); s.box(-49, PARK - .5, 25.6, 4.6, .5, 5.2, ''); if (!far) for (const x of [-51.2, -46.8]) s.box(x, PARK, 25.6, .1, 1.1, 5.2, '');
    // ---- trees: firs and pines to Beale, broad crowns in the middle, palms towards Second
    const G = [0x2f4527, 0x3a5228, 0x465f2e, 0x34492f], lump = (o: Shape, x: number, y: number, z: number, r: number, h: number, k: number, m: number) => { const q = m > 6 ? 4 : 3; o.loft(Array.from({ length: q + 1 }, (_, i) => Array.from({ length: m }, (_, j): V => { const a = j / m * TAU, t = i / q, w = Math.sin(Math.PI * (t * .94 + .05)) ** .7 * r * (.72 + rnd(j + i * 13, k) * .5); return [x + Math.sin(a) * w, y + h * t + (rnd(j, k + i * 7) - .5) * h * .14, z + Math.cos(a) * w]; }))); }, N = far ? 4 : s.lod ? 5 : 7, kinds = Array.from({ length: 9 }, (_, k) => s.part(o => {
      const kind = k % 3, g = G[(k * 5 + 1) % 4], j = (a: number) => .85 + rnd(k * 31 + a, 5) * .3;
      if (kind === 2) { // palm
        const h = 6.4 * j(1); o.paint({ c: 0x8a7a63, rough: .95 }); o.rod([0, 0, 0], [.2, h, .1], .24, far ? 3 : 5, .17); o.paint({ c: 0x5d7d3a, s: LEAF }); if (far) { o.at(0, h - 1.6, 0, () => o.lathe([[1.8, 0], [1.5, 1.6], [0, 2.3]], 4)); return; }
        const f = s.lod ? 5 : 9; for (let i = 0; i < f; i++) { const a = i / f * TAU + rnd(i, k) * .4, up = .35 + rnd(i, k + 9) * .8, q = (r: number, y: number, b: number): V => [.2 + Math.sin(a + b) * r, h + y, .1 + Math.cos(a + b) * r]; o.sheet(q(.1, 0, -.6), q(.1, 0, .6), q(1.3, up, .3), q(1.3, up, -.3)); o.sheet(q(1.3, up, -.3), q(1.3, up, .3), q(2.5, up - 1.1, .06), q(2.5, up - 1.1, -.06)); } return;
      }
      o.paint({ c: 0x5d5043, rough: .95 }); o.rod([0, 0, 0], [0, 2.4, 0], .17, far ? 3 : 5, .13); o.paint({ c: kind ? g : 0x2c4430, s: LEAF });
      if (kind === 0) { const h = 9 * j(2), r = 2.1 * j(3), t = s.lod ? 2 : 4, p: P2[] = []; for (let i = 0; i < t; i++) { const y = 1.1 + (h - 1.1) * i / t, q = r * (1 - i / t * .86); p.push([q, y], [q * .5, y + (h - 1.1) / t * .9]); } p.push([0, h]); o.lathe(p, N, { flat: !s.lod, a0: k, a1: k + TAU }); }
      else { const r = 2.3 * j(5), h = 3.4 * j(4); lump(o, 0, 1.9, 0, r, h, k, far ? 5 : 8); if (!far) { lump(o, r * .55, 2.6, -r * .4, r * .7, h * .9, k + 20, s.lod ? 5 : 7); if (!s.lod) lump(o, -r * .5, 2.4, r * .45, r * .66, h * .75, k + 40, 6); } }
    })), count = far ? 90 : s.lod ? 130 : 190;
    for (let k = 0; k < count; k++) {
      const x = -208 + rnd(k, 41) * 416, q = rnd(k, 42) < .5 ? -1 : 1, z = q * (rnd(k, 43) < .62 ? 18.2 + rnd(k, 44) * 2.6 : 5 + rnd(k, 44) * 9); if (Math.abs(x) > 203 && Math.abs(z) > 14) continue; if (x > 146 && x < 182 && Math.abs(z) < 13 || DOMES.some(d => Math.hypot(x - d[0], z - d[1]) < d[2] + 3.4) || Math.abs(x - 135) < 10 && Math.abs(z) < 10 || Math.abs(x + 49) < 4 && z > 0) continue;
      // the path stays clear
      const u = z > 0 ? x + L - R : A + Q + B + Q + (L - R - x), p = way(u, 0); if (Math.abs(z - p[2]) < 2.6) continue; const kind = x < -60 ? (rnd(k, 45) < .7 ? 0 : 1) : x < 60 ? (rnd(k, 45) < .75 ? 1 : 0) : rnd(k, 45) < .55 ? 2 : 1, v = .75 + rnd(k, 46) * .5;
      s.at(x, PARK - .1, z, () => s.stamp(kinds[kind + 3 * Math.floor(rnd(k, 47) * 3)]), rnd(k, 48) * TAU, [v, v * (.85 + rnd(k, 49) * .3), v]);
    }
    s.paint({ c: 0x5b5f61, s: PLAIN, rough: .5 }); if (!s.lod) for (let k = 0; k < 44; k++) { const p = way(k / 44 * ROUND, 2.3); s.rod([p[0], PARK, p[2]], [p[0], PARK + 4.2, p[2]], .07, 5); s.paint({ c: 0xfff0d6, s: LAMP, glow: .5 }); s.box(p[0], PARK + 4.2, p[2], .16, .5, .16, 'u'); s.paint({ c: 0x5b5f61, s: PLAIN, rough: .5 }); }
  }
};
