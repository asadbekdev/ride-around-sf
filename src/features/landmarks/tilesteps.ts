/** The tiled steps on Moraga Street: 163 steps in twelve flights between two avenues, their fronts a mosaic from the sea floor over hills of flowers up to the night sky, gardens on both sides. The picture is our own; the flights stand where the city's do. */
import { ASHLAR, BLOOM, LEAF, rnd, TAU, type Landmark, type Paint, type V } from './kit';
/** Flights: from, to (metres uphill from the lower avenue), steps, level reached at the top. The first starts at LOW. */
const LOW = .25, MID = 33.4, W = 1.85, FLIGHTS: [number, number, number, number][] = [[0, 3.5, 13, 2.15], [4.9, 7.4, 9, 3.7], [9.7, 12.3, 9, 5.25], [14.6, 17.2, 9, 6.8], [19.4, 22.1, 10, 8.45], [24.3, 26.8, 10, 10.1], [29.1, 31.8, 10, 11.75], [34, 36.6, 11, 13.65], [38.5, 44.6, 23, 17.42], [45.8, 52, 24, 21.42], [53.2, 59.3, 22, 25.07], [60.7, 64.9, 13, 27]];
const LAST = 67.2, STONE: Paint = { c: 0xb3ada0, rough: .9 }, WALL: Paint = { c: 0xa9a294, rough: .92 }, CAP: Paint = { c: 0xc4bdae, rough: .88 }, EDGE: Paint = { c: 0x7c766b, rough: .95 }, IRON: Paint = { c: 0x26312d, rough: .45, metal: .5 };
/** Height of the stair, taken as a slope, u metres uphill. */
const line = (u: number) => { let y = LOW; for (const [a, b, , t] of FLIGHTS) { if (u <= a) return y; if (u < b) return y + (t - y) * (u - a) / (b - a); y = t; } return y; };
type C3 = [number, number, number]; const hex = (c: number): C3 => [c >> 16 & 255, c >> 8 & 255, c & 255], mix = (a: C3, b: C3, t: number): C3 => { const k = Math.max(0, Math.min(1, t)); return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]; }, pick = (l: number[], r: number) => hex(l[Math.min(l.length - 1, Math.floor(r * l.length))]);
const SEA = [0x16415f, 0x1d5f80, 0x2a83a0, 0x1a4d74, 0x3a9fae], SHORE = [0xe4c98a, 0xd9b36a, 0xf0dfb0, 0xe9e4d2], HILL = [0x4f7a35, 0x7b9c3c, 0x2f6240, 0xa6b84c, 0x3f8052], DUSK = [0xe98b3a, 0xf0b24a, 0xd9583f, 0xc2446a, 0xf3c96b], NIGHT = [0x1b2459, 0x2a3480, 0x3b2f78, 0x16204a, 0x3f58a8], BROOK = [0x5fb7d4, 0x9ad7e4, 0x3d93c4, 0xe6f4f4], PETAL = [0xf06a2a, 0xe33d5e, 0xf4c338, 0xf2efe6, 0xb35fc0, 0xff9a3c];
/** The mosaic: colour of the chip at x (-W..W across) and y metres of step front from the lowest one up (27 in all). */
function art(x: number, y: number, i: number, j: number): C3 {
  const r = rnd(i, j), r2 = rnd(j + 91, i), swirl = (a: number, b: number) => Math.sin(x * a + Math.sin(y * 1.1) * 1.6 + y * b), tone = (l: number[], a: number, b: number) => pick(l, (swirl(a, b) * .42 + .5) * .82 + r * .18); let c: C3;
  const y1 = y + (r2 - .5) * .5; c = y1 < 6.2 ? tone(SEA, .9, 2.6) : y1 < 7.3 ? tone(SHORE, 1.4, 3) : y1 < 17.6 ? tone(HILL, 1.7, 1.9) : y1 < 20.8 ? tone(DUSK, .8, 2.4) : tone(NIGHT, 1.5, 2.1);
  // foam on the crests of the waves
  if (y > 1 && y < 6.6) { const w = (y + Math.sin(x * 2.3 + Math.floor(y / 1.1) * 1.7) * .22) % 1.1; if (w < .12) c = hex(r < .5 ? 0xcfe9ea : 0x8fcfd6); }
  // a brook that winds from the sunset down to the sea
  if (y > 6.6 && y < 18.4) { const m = Math.sin(y * .62) * 1.05, h = .2 + (18.4 - y) * .022, d = Math.abs(x - m); if (d < h) c = pick(BROOK, r * .6 + (Math.sin(y * 7 + x * 5) * .5 + .5) * .4); else if (d < h + .1) c = hex(0x24507a); }
  // fish
  if (y < 6.2) for (let k = 0; k < 9; k++) { if (Math.abs(y - .7 - k * .58) > .3) continue; const fx = (rnd(k, 3) - .5) * 2.6, fy = .7 + k * .58, s = k % 2 ? 1 : -1, u = (x - fx) * s, v = y - fy; if ((u / .34) ** 2 + (v / .17) ** 2 < 1) c = u > .2 && Math.abs(v) < .06 ? hex(0x10202c) : Math.sin(u * 22) > .55 ? hex(0xf6efdc) : pick([0xf28a2e, 0xf4c53c, 0xe2574a, 0xf0a0b0], rnd(k, 8)); else if (u < -.28 && u > -.52 && Math.abs(v) < (-.24 - u) * .75) c = pick([0xf28a2e, 0xf4c53c, 0xe2574a, 0xf0a0b0], rnd(k, 8)); }
  // flowers on their stems
  if (y > 6.9 && y < 17.8) for (let k = 0; k < 26; k++) { if (y - 7.9 - k * .37 > .5 || y - 7.9 - k * .37 < -.85) continue; const fx = (rnd(k, 21) - .5) * 3.2, fy = 7.9 + k * .37, R = .24 + rnd(k, 23) * .22, dx = x - fx, dy = y - fy, d = Math.hypot(dx, dy); if (d < R) { const n = 5 + k % 3, a = Math.atan2(dx, dy); if (d < R * .3) c = hex(k % 2 ? 0x5b2f1e : 0xf6d24a); else if (d < R * (.68 + .32 * Math.cos(a * n))) c = mix(pick(PETAL, rnd(k, 27)), hex(0xffffff), r * .22); } else if (Math.abs(dx - Math.sin(dy * 3) * .06) < .055 && dy < 0 && dy > -.8) c = hex(0x23512e); }
  // the sun, half gone
  { const dx = x + .35, dy = y - 19.1, d = Math.hypot(dx, dy); if (d < .82) c = pick([0xfbd44a, 0xf8b62e, 0xfde48a], r); else if (d < 1.5 && Math.cos(Math.atan2(dx, dy) * 13) > .25 + (d - .82) * .9) c = hex(0xf6a62c); }
  // moon and stars
  { const dx = x - .55, dy = y - 24.6; if (Math.hypot(dx, dy) < .72) c = Math.hypot(dx + .34, dy - .16) > .6 ? pick([0xf7f1dc, 0xe9dfbd, 0xfffbea], r) : c; }
  if (y > 20.8) for (let k = 0; k < 22; k++) { const dx = Math.abs(x - (rnd(k, 41) - .5) * 3.4), dy = Math.abs(y - (21.2 + rnd(k, 43) * 5.6)), R = .14 + rnd(k, 45) * .2; if (Math.sqrt(dx) + Math.sqrt(dy) < Math.sqrt(R) * 1.12) c = hex(k % 3 ? 0xf8df7a : 0xf4f2ea); }
  const l = .84 + rnd(i + 17, j + 5) * .3; return [c[0] * l, c[1] * l, c[2] * l].map(v => Math.min(250, v)) as C3;
}
const num = (c: C3) => (Math.round(c[0]) << 16) + (Math.round(c[1]) << 8) + Math.round(c[2]);
export const tilesteps: Landmark = {
  name: 'Tiled Steps', x: -3134.1, z: 1524.95, yaw: -86.83, y: 140, r: 38, h: 30, near: 95, mid: 520, land: 45,
  floor: (x, z) => { const u = MID - z; return Math.abs(x) < W + .1 && u > -.1 && u < LAST ? line(u) : null; },
  build(s) {
    const lod = s.lod, g = s.ground, Z = (u: number) => MID - u; let y = LOW, up = 0;
    if (lod > 1) { FLIGHTS.forEach(([a, b, , t], k) => { for (let q = 0; q < 2; q++) { const y0 = y + (t - y) * q / 2, y1 = y + (t - y) * (q + 1) / 2, u0 = a + (b - a) * q / 2, u1 = a + (b - a) * (q + 1) / 2; let m: C3 = [0, 0, 0]; for (let i = 0; i < 12; i++) { const c = art((i % 4 - 1.5) * .9, y0 + (Math.floor(i / 4) + .5) * (y1 - y0) / 3, i, k); m = [m[0] + c[0] / 12, m[1] + c[1] / 12, m[2] + c[2] / 12]; } s.paint({ c: num(mix(m, hex(0xb3ada0), .45)), rough: .8 }); s.quad([-W, y0, Z(u0)], [W, y0, Z(u0)], [W, y1, Z(u1)], [-W, y1, Z(u1)]); } const n = FLIGHTS[k + 1]?.[0] ?? LAST; s.paint(STONE); s.quad([-W, t, Z(b)], [W, t, Z(b)], [W, t, Z(n)], [-W, t, Z(n)]); y = t; }); }
    else FLIGHTS.forEach(([a, b, n, t], f) => {
      const h = (t - y) / n, run = (b - a) / n, nx = lod ? 12 : 37, ny = lod ? 1 : 2, w = W * 2 / nx;
      for (let k = 0; k < n; k++) {
        const z = Z(a + k * run), y0 = y + k * h, end = k === n - 1 ? (FLIGHTS[f + 1]?.[0] ?? LAST) : a + (k + 1) * run;
        for (let q = 0; q < ny; q++) for (let i = 0; i < nx; i++) { const x = -W + i * w, j = up * ny + q; s.paint({ c: num(art(x + w / 2, (up + (q + .5) / ny) * .1656, i, j)), rough: .3, ...(lod ? {} : { s: ASHLAR, win: [.1, .1] as [number, number] }) }); s.quad([x, y0 + h * q / ny, z], [x + w, y0 + h * q / ny, z], [x + w, y0 + h * (q + 1) / ny, z], [x, y0 + h * (q + 1) / ny, z], [i * .1, j * .1, i * .1 + .1, j * .1 + .1]); }
        /* the edge of the step is darker, or else one sees a ramp from above */ s.paint(EDGE); s.quad([-W, y0 + h, z + .012], [W, y0 + h, z + .012], [W, y0 + h, z - .055], [-W, y0 + h, z - .055]); s.paint(STONE); s.quad([-W, y0 + h, z - .055], [W, y0 + h, z - .055], [W, y0 + h, Z(end)], [-W, y0 + h, Z(end)]); up++;
      } y = t;
    });
    if (lod < 2) { s.paint(STONE); s.quad([-W, line(LAST) - .5, Z(LAST) - .001], [-W, line(LAST), Z(LAST)], [W, line(LAST), Z(LAST)], [W, line(LAST) - .5, Z(LAST)]); }
    // low walls along both sides, with a rail on them
    const at: number[] = [-.3, ...FLIGHTS.flatMap(([a, b]) => [a, b]).slice(1), LAST], top = (u: number) => line(Math.max(0, Math.min(u, LAST))) + .32;
    for (const q of [-1, 1]) {
      const x0 = q * W, x1 = q * (W + .24); for (let k = 0; k + 1 < at.length; k++) { const [u, v] = [at[k], at[k + 1]], a = top(u), b = top(v), da = Math.min(g(x1, Z(u)), a) - .4, db = Math.min(g(x1, Z(v)), b) - .4; if (lod > 1 && k % 2) continue;
        s.paint(WALL); const inner: [V, V, V, V] = [[x0, a - .9, Z(u)], [x0, b - .9, Z(v)], [x0, b, Z(v)], [x0, a, Z(u)]], outer: [V, V, V, V] = [[x1, db, Z(v)], [x1, da, Z(u)], [x1, a, Z(u)], [x1, b, Z(v)]]; if (q < 0) { s.quad(...inner); s.quad(...outer); } else { s.quad(inner[1], inner[0], inner[3], inner[2]); s.quad(outer[1], outer[0], outer[3], outer[2]); }
        s.paint(CAP); const c0 = q < 0 ? x1 - .03 : x0 - .03, c1 = q < 0 ? x0 + .03 : x1 + .03; s.quad([c0, a + .06, Z(u)], [c1, a + .06, Z(u)], [c1, b + .06, Z(v)], [c0, b + .06, Z(v)]); if (!lod) { s.quad([c0, a, Z(u)], [c0, a + .06, Z(u)], [c0, b + .06, Z(v)], [c0, b, Z(v)]); s.quad([c1, a + .06, Z(u)], [c1, a, Z(u)], [c1, b, Z(v)], [c1, b + .06, Z(v)]); } }
      s.paint(WALL); s.quad([Math.min(x0, x1), g(x0, Z(-.3)) - .3, Z(-.3)], [Math.max(x0, x1), g(x0, Z(-.3)) - .3, Z(-.3)], [Math.max(x0, x1), top(-.3), Z(-.3)], [Math.min(x0, x1), top(-.3), Z(-.3)]);
      if (lod) continue; const m = q * (W + .12), rail = (u: number) => top(u) + .72; s.paint(IRON);
      for (let k = 0; k + 1 < at.length; k++) { const u = Math.max(at[k], 0), v = at[k + 1], n = Math.max(1, Math.round((v - u) / 1.5)); s.rod([m, rail(u), Z(u)], [m, rail(v), Z(v)], .024, 6); for (let i = 0; i < n; i++) { const p = u + (v - u) * i / n; s.rod([m, top(p), Z(p)], [m, rail(p), Z(p)], .018, 5); } }
      s.fence([m, Z(.4)], [m, Z(LAST - .4)], .16, .42);
    }
    // the gardens: from the walls down (or up) to the ground beside them
    const D = lod > 1 ? 2.4 : lod ? 1.2 : .45, GREEN = [0x5f7a3e, 0x7f8f56, 0x4c6b34, 0x8aa08c, 0x6b8450, 0x93a36a], GAY = [0xb77fc0, 0xe08a3a, 0xd9b94a, 0xc7607f], X0 = W + .22, X1 = 6.1, nu = Math.round(62.5 / D), nx = Math.round((X1 - X0) / D), bed = (q: number, x: number, u: number) => { const t = Math.min(1, (x - X0) / 2.6), e = t * t * (3 - 2 * t), G = g(q * x, Z(u)) + .05, a = Math.min(line(Math.max(0, u)) + .16, G + 2.2); return Math.max(G, a * (1 - e) + G * e) + (rnd(Math.round(u * 3), Math.round(x * 3) + q) * .16 + .02) * Math.min(1, (X1 - x) * 1.5) * Math.min(1, Math.max(0, u - 1.3) * 1.5); };
    for (const q of [-1, 1]) { const id: number[] = []; for (let j = 0; j <= nu; j++) for (let i = 0; i <= nx; i++) { const u = 1.4 + 62.5 * j / nu, x = X0 + (X1 - X0) * i / nx, Y = bed(q, x, u), e = .4, dx = (bed(q, x + e, u) - bed(q, x - e, u)) / (2 * e) * q, dz = -(bed(q, x, u + e) - bed(q, x, u - e)) / (2 * e), p = rnd(Math.floor(u / 2.3 + rnd(Math.floor(x / 1.7), 5) * 3), Math.floor(x / 1.7) + q * 9), gay = p > .72; s.paint({ c: gay ? GAY[Math.floor(p * 97) % 4] : GREEN[Math.floor(p * 83) % 6], s: gay ? BLOOM : LEAF, rough: .9 }); id.push(s.vert(q * x, Y, Z(u), -dx * .6, 1, -dz * .6, x, u)); }
      for (let j = 0; j < nu; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 2, d = a + nx + 1; if (q > 0) { s.face(id[a], id[b], id[c]); s.face(id[a], id[c], id[d]); } else { s.face(id[b], id[a], id[d]); s.face(id[b], id[d], id[c]); } } }
    if (lod) return;
    const agave = s.part(p => { for (let k = 0; k < 13; k++) { const a = k * 2.4, l = .5 + rnd(k, 2) * .22, r = k < 6 ? .35 : .8, c = Math.cos(a), d = Math.sin(a), w = .055, tip: V = [d * l * r, l * (1.15 - r * .75), c * l * r], m: V = [d * l * r * .5, l * (.66 - r * .34), c * l * r * .5]; p.paint({ c: [0x7f9a86, 0x8fa98e, 0x6d8a72][k % 3], rough: .7 }); p.sheet([-c * w, .02, d * w], [c * w, .02, -d * w], [m[0] + c * w, m[1], m[2] - d * w], [m[0] - c * w, m[1], m[2] + d * w]); p.sheet([m[0] - c * w, m[1], m[2] + d * w], [m[0] + c * w, m[1], m[2] - d * w], tip, tip); } });
    for (let k = 0; k < 300; k++) { const q = k % 2 ? 1 : -1, x = X0 + .35 + rnd(k, 1) * (X1 - X0 - .7), u = 2 + rnd(k, 2) * 60.5, r = rnd(k, 3), Y = bed(q, x, u) - .04; s.at(q * x, Y, Z(u), () => { if (r < .4) s.stamp(agave); else if (r < .75) { s.paint({ c: [0x5c7a3c, 0x7d9450, 0x47683a, 0x8c9c5e][k % 4], s: LEAF, rough: .9 }); s.lathe([[.1, 0], [.3, .16], [.22, .38], [0, .5]], 7, { soft: 80 }); } else { s.paint({ c: [0xe8812c, 0xf0b43a, 0xb04a86, 0xe8e2d0, 0xd4486a][k % 5], s: LEAF, rough: .8 }); for (let i = 0; i < 5; i++) s.at((rnd(k, i + 5) - .5) * .5, .12 + rnd(k, i + 11) * .16, (rnd(k, i + 17) - .5) * .5, () => s.lathe([[.075, -.02], [.05, .05], [0, .06]], 5, { soft: 80 })); } }, r * 40 % TAU, .7 + rnd(k, 4) * .7); }
  }
};
