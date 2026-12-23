/** What stands on the Golden Gate Bridge: railings, lamps, the movable barrier, the walkways round the towers, the toll plaza. Bridge frame unless it says otherwise. */
import { Shape, PAINT, add, mix3, unit, type P3, type Part, type Colour } from './shape'; import { GG, loop, LOOP, ring4, world, type Station } from './gg';
const O = PAINT.orange, O2 = PAINT.orange2, at = (q: Station, v: number, dy = 0): P3 => [q.x + q.rx * v, (v < 0 ? q.yw : q.ye) + dy, q.z + q.rz * v];
export const BAYLEN = 3.81, LAMP = 45.72;
const near = (u: number) => Math.min(Math.abs(u), Math.abs(u - GG.main));
/** Pickets from a to b, on a kerb; w: size of the outer corner posts. Lengths along are in metres. */
function pickets(s: Shape, a: P3, b: P3, n: number, x: P3, c: Colour = O) { const p = (f: number, h: number) => add(mix3(a, b, f), [0, h, 0]); s.tint(c, .95).beam(p(0, 1.22), p(1, 1.22), .11, .09); s.tint(O2, .85).beam(p(0, .2), p(1, .2), .07, .06); s.beam(p(0, 1.02), p(1, 1.02), .05, .045); s.tint(c, .88); for (let k = 1; k < n; k++) s.beam(p(k / n, .2), p(k / n, 1.18), .035, .035, x); }
/** One length of each railing, drawn many times. x runs 0..1 along, y up, z to the right. */
export function bays() {
  const L = BAYLEN, sq = (s: Shape): Part => { const p = s.done('steel')!, a = p.attrs.position.array as Float32Array; for (let k = 0; k < a.length; k += 3) a[k] /= L; return p; }, o = new Shape(), i = new Shape(); pickets(o, [0, 0, 0], [L, 0, 0], 24, [0, 0, 1]);
  o.tint(O, 1).block(-.07, 0, -.075, .07, 1.3, .075, 'v'); o.tint(O2, .8).block(-.1, 0, -.13, .1, .05, .13, 'v');
  i.tint(O, .95).block(-.06, 0, -.07, .06, .92, .07, 'v'); i.tint(O2, .8).block(-.1, 0, -.11, .1, .04, .11, 'v'); i.tint(O, .92); for (const h of [.24, .5, .84]) i.beam([0, h, 0], [L, h, 0], .07, h > .8 ? .1 : .07);
  return { outer: sq(o), inner: sq(i) };
}
/** Lamp post: stands at 0, its arm reaches along +x over the road. */
export function lamp() {
  const s = new Shape(), l = new Shape(), oct = (r: number, x = 0, z = 0) => Array.from({ length: 8 }, (_, k) => [x + Math.cos(-(k + .5) * Math.PI / 4) * r, z + Math.sin(-(k + .5) * Math.PI / 4) * r] as [number, number]); s.tint(O2, .9).column(ring4(-.2, .2, -.2, .2), 0, .9, ring4(-.17, .17, -.17, .17), 'top'); s.tint(O, .95).column(oct(.13), .9, 7.3, oct(.075), 'none');
  const arc: P3[] = []; for (let k = 0; k <= 7; k++) { const t = k / 7 * Math.PI * .5; arc.push([(1 - Math.cos(t)) * 1.7, 7.2 + Math.sin(t) * 1.15, 0]); } arc.push([2.15, 8.33, 0]); for (let k = 0; k < arc.length - 1; k++) s.beam(arc[k], arc[k + 1], .09, .1, [0, 0, 1]); s.beam([.02, 6.3, 0], [1.25, 8.1, 0], .05, .05, [0, 0, 1]);
  s.tint(O2, 1).column(ring4(1.78, 2.72, -.24, .24), 8.12, 8.3, ring4(1.95, 2.55, -.13, .13), 'top'); s.column(ring4(1.78, 2.72, -.24, .24), 8.06, 8.12, undefined, 'none'); l.tint([255, 232, 190]).column(ring4(1.95, 2.55, -.15, .15), 7.86, 8.08, ring4(1.84, 2.66, -.21, .21), 'both'); return { post: s.done('steel')!, lens: l.done('lens')! };
}
/** Plain street light of the freeways: pole on the barrier, arm along +x. */
export function mast() { const s = new Shape(), l = new Shape(), G = PAINT.silver2; const hex = (r: number) => Array.from({ length: 6 }, (_, k) => [Math.cos(-k * Math.PI / 3) * r, Math.sin(-k * Math.PI / 3) * r] as [number, number]); s.tint(G, .95).column(hex(.11), 0, 9.6, hex(.06)); s.beam([0, 9.5, 0], [1.6, 10.2, 0], .07, .07); s.beam([1.6, 10.2, 0], [3, 10.35, 0], .06, .06); s.block(2.7, 10.26, -.16, 3.5, 10.44, .16); l.tint([255, 244, 225]).block(2.85, 10.2, -.12, 3.4, 10.26, .12); return { post: s.done('steel')!, lens: l.done('lens')! }; }
export function furnish(st: Station[], deck: (u: number) => number) {
  const walk = new Shape([0, 0, 0]), steel = new Shape([0, 0, -640]), med = new Shape([0, 0, -640]), fence = new Shape([0, 0, 0], 4), rails: number[] = [], lamps: number[] = [], line = (a: P3, b: P3) => { const [x0, z0] = world(a[0], a[2]), [x1, z1] = world(b[0], b[2]); rails.push(x0, z0, x1, z1, a[1], b[1], 1.6); }, W = GG.walk + .11, K = GG.road + .15;
  for (let k = 0; k < st.length - 1; k++) {
    const a = st[k], b = st[k + 1], u = (a.u + b.u) / 2, tower = near(u) < LOOP.half, mid = (q: Station, v: number, dy: number): P3 => [q.x + q.rx * v, (q.yw + q.ye) / 2 + dy, q.z + q.rz * v];
    for (const g of [-1, 1]) {
      line(at(a, g * K), at(b, g * K)); const xs = (h: number) => [[a.s / BAYLEN, 0, 0, 0], [b.s / BAYLEN, 0, 0, 0], [b.s / BAYLEN, h, 0, 0], [a.s / BAYLEN, h, 0, 0]] as const; if (!tower) { line(at(a, g * W), at(b, g * W)); fence.tint(O, .9).quad(at(a, g * W, .16), at(b, g * W, .16), at(b, g * W, 1.42), at(a, g * W, 1.42), xs(1), [a.rx * g, 0, a.rz * g]); } for (const h of [.58, .84, 1.16]) steel.tint(O, .9).beam(at(a, g * K, h), at(b, g * K, h), .05, .06);
    }
    // the barrier between the two directions, moved sideways by a machine twice a day: a chain of short steel-clad blocks
    const foot = -.05 - Math.max(Math.abs(a.yw - a.ye), Math.abs(b.yw - b.ye)) / 2, P = [[-.3, foot], [-.3, .07], [-.13, .2], [-.13, .62], [-.21, .7], [-.21, .82], [.21, .82], [.21, .7], [.13, .62], [.13, .2], [.3, .07], [.3, foot]]; for (let i = 0; i < P.length - 1; i++) { const l = i > 5 ? i - 6 : 4 - i; med.tint(i === 5 ? PAINT.silver : [172, 168, 146], i === 5 ? 1 : l === 2 || l === 0 ? .72 : .9); med.quad(mid(a, P[i][0], P[i][1]), mid(b, P[i][0], P[i][1]), mid(b, P[i + 1][0], P[i + 1][1]), mid(a, P[i + 1][0], P[i + 1][1])); } line(mid(a, .1, 0), mid(b, .1, 0)); line(mid(a, -.1, 0), mid(b, -.1, 0));
  }
  for (let s = Math.ceil(st[0].s / LAMP) * LAMP; s < st[st.length - 1].s; s += LAMP) { let k = 1; while (k < st.length - 1 && st[k].s < s) k++; const a = st[k - 1], b = st[k], f = (s - a.s) / (b.s - a.s || 1), q: any = {}; for (const n of Object.keys(a)) q[n] = (a as any)[n] + ((b as any)[n] - (a as any)[n]) * f; if (near(q.u) < 18) continue; for (const g of [-1, 1]) { const p = at(q, g * (W + .02), .16); lamps.push(p[0], p[1], p[2], -g * q.rx, -g * q.rz); } }
  // walkways round the tower legs, on brackets
  for (const T of [0, GG.main]) for (const g of [-1, 1]) {
    const o = loop(-T), y = (z: number) => deck(-z), p = (x: number, z: number, dy = 0): P3 => [g * x, y(z) + dy, z]; for (let k = 0; k < o.length - 1; k++) {
      const [x0, z0] = o[k], [x1, z1] = o[k + 1], q = (sh: Shape, a: P3, b: P3, c: P3, d: P3) => g > 0 ? sh.quad(a, b, c, d) : sh.quad(d, c, b, a); walk.tint(PAINT.pale); q(walk, p(GG.walk - .02, z0), p(x0, z0), p(x1, z1), p(GG.walk - .02, z1)); walk.tint(O2, .4); q(walk, p(x0 + .12, z0, -.5), p(GG.walk, z0, -.5), p(GG.walk, z1, -.5), p(x1 + .12, z1, -.5));
      steel.tint(O, 1); q(steel, p(x0 + .12, z0, .16), p(x0 + .12, z0, -.6), p(x1 + .12, z1, -.6), p(x1 + .12, z1, .16)); q(steel, p(x0 - .1, z0, .16), p(x0 + .12, z0, .16), p(x1 + .12, z1, .16), p(x1 - .1, z1, .16)); q(steel, p(x0 - .1, z0, 0), p(x0 - .1, z0, .16), p(x1 - .1, z1, .16), p(x1 - .1, z1, 0));
      const L = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(L / BAYLEN)); for (let i = 0; i < n; i++) { const a = mix3(p(x0, z0, .16), p(x1, z1, .16), i / n), b = mix3(p(x0, z0, .16), p(x1, z1, .16), (i + 1) / n); pickets(steel, a, b, Math.max(3, Math.round(L / n / .16)), unit([b[2] - a[2], 0, a[0] - b[0]])); steel.tint(O).block(a[0] - .075, a[1], a[2] - .075, a[0] + .075, a[1] + 1.3, a[2] + .075, 'v'); } line(p(x0, z0), p(x1, z1));
    }
    for (const dz of [-13, -9.6, 9.6, 13]) steel.tint(O2, .7).beam(p(GG.walk, -T + dz, -2.6), p(dz * dz > 100 ? 16 : 19.4, -T + dz, -.6), .3, .4); for (const dz of [-5, 0, 5]) steel.beam(p(17.6, -T + dz, -3), p(20.4, -T + dz, -.6), .3, .4);
    const a = 9.2, b = 18.3, h = 7.4; for (const [m, n] of [[[a, h], [b, h]], [[b, h], [b, -h]], [[b, -h], [a, -h]], [[a, -h], [a, h]]] as const) line(p(m[0], m[1] - T), p(n[0], n[1] - T));
  }
  // the pavement's outer ends are open: people come and go there
  return { parts: [walk.done('concrete', 'walk'), steel.done('steel', 'rails'), med.done('silver', 'median'), fence.done('fence', 'far')] as Part[], rails, lamps };
}
/** Toll plaza, in world metres: a long low roof over a row of booths. y: height of the pavement there. */
export function plaza(y = 54.8) {
  const o: P3 = [-3356, y, -4122], s = new Shape(o), g = new Shape(o), c = new Shape(o), dx = -.753, dz = .658, A = (a: number, b: number, h: number): P3 => [o[0] + dx * a - dz * b, y + h, o[2] + dz * a + dx * b], cream: Colour = [206, 196, 172], posts: number[] = [];
  // b runs with the traffic, a along the row. Outline with round ends, anticlockwise from above
  const ring = (H: number, R: number, r: number) => { const n = 7, l: [number, number][] = []; for (const [sa, a0] of [[1, 0], [-1, 1]] as const) for (let k = 0; k <= n; k++) { const t = -Math.PI / 2 + k / n * Math.PI + a0 * Math.PI, p = A(sa * (H - R) + Math.cos(t) * r, Math.sin(t) * r, 0); l.push([p[0], p[2]]); } let ar = 0; for (let k = 0; k < l.length; k++) { const p = l[k], q = l[(k + 1) % l.length]; ar += p[0] * q[1] - q[0] * p[1]; } return ar > 0 ? l.reverse() : l; };
  const H = 21.4; for (const [h0, h1, r, col] of [[4.75, 4.95, 3.3, O], [4.95, 5.12, 3.16, O2], [5.12, 5.32, 3.3, O], [5.32, 5.46, 3.16, O2], [5.46, 5.72, 3.34, O]] as const) s.tint(col, 1).column(ring(H, 3.3, r), y + h0, y + h1, undefined, h0 < 4.8 ? 'both' : 'top'); s.tint(cream, .6).column(ring(H - .3, 3, 3), y + 4.7, y + 4.76, undefined, 'both'); s.tint(cream).column(ring(5, 2, 1.5), y + 5.72, y + 6.5, ring(4.6, 1.8, 1.3), 'top'); s.tint(O).column(ring(5.2, 2, 1.62), y + 6.5, y + 6.72, undefined, 'both');
  const seen = [[-3354.5, -4124.2], [-3340.2, -4136.3], [-3344.7, -4132.5], [-3348.0, -4129.7], [-3361.0, -4118.7], [-3351.3, -4126.9]].map(([x, z]) => (x - o[0]) * dx + (z - o[2]) * dz).sort((a, b) => a - b), all = seen;
  const box = (sh: Shape, a: number, b: number, h0: number, h1: number, wa: number, wb: number, skip = 'v') => sh.box(A(a, b, (h0 + h1) / 2), [dx * wa, 0, dz * wa], [0, (h1 - h0) / 2, 0], [-dz * wb, 0, dx * wb], skip);
  for (const a of all) {
    c.tint(PAINT.pale).column(((l: [number, number][]) => l)(((): [number, number][] => { const n = 6, l: [number, number][] = []; for (const [sb, q] of [[1, 0], [-1, 1]] as const) for (let k = 0; k <= n; k++) { const t = k / n * Math.PI + q * Math.PI, p = A(a + Math.cos(t) * .95, sb * 5.6 + Math.sin(t) * .95, 0); l.push([p[0], p[2]]); } let ar = 0; for (let k = 0; k < l.length; k++) { const p = l[k], q = l[(k + 1) % l.length]; ar += p[0] * q[1] - q[0] * p[1]; } return ar > 0 ? l.reverse() : l; })()), y - .3, y + .2, undefined, 'top');
    box(s.tint(O, .95), a, 0, .2, 1.05, .72, 1.45); box(s.tint(cream, .95), a, 0, 1.05, 1.14, .75, 1.48); box(g.tint([30, 38, 42], 1), a, 0, 1.14, 2.25, .68, 1.41); for (const [p, q] of [[-.68, -1.41], [.68, -1.41], [-.68, 1.41], [.68, 1.41], [.68, 0], [-.68, 0]]) box(s.tint(cream, 1), a + p, q, 1.14, 2.25, .05, .05); box(s.tint(cream), a, 0, 2.25, 2.6, .78, 1.51); box(s.tint(O), a, 0, 2.6, 2.7, .84, 1.6);
    for (const b of [-2.7, 2.7]) { box(s.tint(cream, .95), a, b, .2, 4.72, .16, .3); posts.push(...[A(a, b, 0)].flatMap(p => [p[0], p[2], .9, y - 1, y + 4])); } for (const b of [-5.6, 5.6]) { box(s.tint([214, 178, 40]), a, b, .2, 1.15, .11, .11); box(s.tint(PAINT.black), a, b, .5, .75, .12, .12); posts.push(...[A(a, b, 0)].flatMap(p => [p[0], p[2], .95, y - 1, y + 4])); } posts.push(...[A(a, 0, 0)].flatMap(p => [p[0], p[2], .95, y - 1, y + 4]));
    box(s.tint(PAINT.black), a + 2.4, 3.36, 4.98, 5.5, .28, .06, '');
  }
  return { parts: [s.done('steel', 'plaza'), c.done('concrete', 'plaza'), g.done('glass', 'plaza')] as Part[], posts };
}
