/** The Golden Gate Bridge, member by member. Everything in the bridge's own frame: x = metres to the right (east) of the middle line, y up, z = -u, where u runs north from the middle of the south tower. */
import { Shape, PAINT, add, mix3, unit, sub, cross, type P3, type Part, type Colour } from './shape';
export const GG = { x: -3549.8, z: -4885.6, ux: -.09246, uz: -.99572, main: 1280.2, plane: 13.72, top: 225.4, s1: -336.4, s2: -460, n1: 1620, n2: 1730, panel: 7.62, hang: 15.24, road: 9.55, walk: 13.3 };
export const local = (x: number, z: number): [number, number] => { const a = x - GG.x, b = z - GG.z; return [-a * GG.uz + b * GG.ux, -(a * GG.ux + b * GG.uz)]; };       // x east, z = -u
export const world = (x: number, z: number): [number, number] => [GG.x - x * GG.uz - z * GG.ux, GG.z + x * GG.ux - z * GG.uz];
/** One cross section of the deck: middle, unit vector to the right, height of the road on the west and the east side, metres along. */
export interface Station { x: number; z: number; rx: number; rz: number; yw: number; ye: number; s: number; u: number }
const at = (q: Station, v: number, dy = 0): P3 => [q.x + q.rx * v, (v < 0 ? q.yw : q.ye) + dy, q.z + q.rz * v];
/** What the road shader reads in lane[3]: lanes, yellow line left 16 or right 32, asphalt 64, both ways 128, lit by the Golden Gate's lamps 256. */ const W3 = 3 + 32 + 64 + 256, E3 = 3 + 16 + 64 + 256;
const O = PAINT.orange, O2 = PAINT.orange2, D = PAINT.dark, C = PAINT.concrete;

/** The cables' height above the water at u. deck(u): height of the road there. */
export function cable(u: number, deck: (u: number) => number) {
  const { main, top, s1, n1 } = GG, lo = deck(main / 2) + 3.4, sag = top - lo; if (u >= 0 && u <= main) { const t = u / main * 2 - 1; return lo + sag * t * t; }
  const [L, e] = u < 0 ? [-s1, -u] : [n1 - main, u - main], end = deck(u < 0 ? s1 : n1) - 3.2, f = e / L; return f <= 1 ? top + (end - top) * f - 4 * 10.6 * f * (1 - f) : end - (e - L) * Math.max(.2, (top - end) / L - 4 * 10.6 / L);
}
export function goldenGate(st: Station[], groundAt: (s: Station, side: number) => number) {
  const parts: Part[] = [], rails: number[] = [], near: Part[] = [], far: Part[] = [], deck = (u: number) => { let k = 1; while (k < st.length - 1 && st[k].u < u) k++; const a = st[k - 1], b = st[k], f = Math.min(1, Math.max(0, (u - a.u) / (b.u - a.u || 1))); return ((a.yw + a.ye) * (1 - f) + (b.yw + b.ye) * f) / 2; };
  const push = (l: Part[], p: Part | null) => { if (p) l.push(p); };
  // ---- the deck, in lengths of about 240 m
  const N = 32; for (let c = 0; c < st.length - 1; c += N) {
    const S = st.slice(c, Math.min(st.length, c + N + 1)), m = S[S.length >> 1], o: P3 = [Math.round(m.x), Math.round(m.ye), Math.round(m.z)], road = new Shape(o, 4), walk = new Shape(o), steel = new Shape(o), fine = new Shape(o), lat = new Shape(o, 4);
    for (let k = 0; k < S.length - 1; k++) {
      const a = S[k], b = S[k + 1], i = c + k, R = GG.road, W = GG.walk, susp = a.u >= GG.s1 - 1 && a.u < GG.n1, arch = a.u >= GG.s2 && a.u < GG.s1 - 1, north = a.u >= GG.n2;
      const q = (sh: Shape, v0: number, y0: number, v1: number, y1: number, xs?: any) => sh.quad(at(a, v0, y0), at(a, v1, y1), at(b, v1, y1), at(b, v0, y0), xs);      // seen from above when v0 < v1
      road.tint([255, 255, 255]); q(road, -R, 0, -.001, 0, [[0, a.s, R, W3], [R, a.s, R, W3], [R, b.s, R, W3], [0, b.s, R, W3]]); q(road, .001, 0, R, 0, [[0, a.s, R, E3], [R, a.s, R, E3], [R, b.s, R, E3], [0, b.s, R, E3]]);
      if (Math.max(Math.abs(a.yw - a.ye), Math.abs(b.yw - b.ye)) > .02) { const p = (k: Station, y: number, v: number): P3 => [k.x + k.rx * v, y, k.z + k.rz * v], lo = (k: Station) => Math.min(k.yw, k.ye) - 1.15, hi = (k: Station) => Math.max(k.yw, k.ye); walk.tint(PAINT.old, .8); walk.quad(p(a, lo(a), .02), p(b, lo(b), .02), p(b, hi(b), .02), p(a, hi(a), .02)); walk.quad(p(b, lo(b), -.02), p(a, lo(a), -.02), p(a, hi(a), -.02), p(b, hi(b), -.02)); } // the directions lie at two heights: close the step
      walk.tint(PAINT.pale); q(walk, -W, 0, -R - .3, 0); q(walk, R + .3, 0, W, 0);
      for (const g of [-1, 1]) {      // kerb beam between road and pavement, outer edge beam; quads turn round on the west side
        const s = (v0: number, y0: number, v1: number, y1: number, sh = steel) => g > 0 ? q(sh, v0, y0, v1, y1) : q(sh, -v1, y1, -v0, y0);
        steel.tint(O, .95); s(R, 0, R + .04, .34); s(R + .04, .34, R + .26, .34); s(R + .26, .34, R + .3, 0); if (Math.min(Math.abs(a.u + 3.81), Math.abs(a.u + 3.81 - GG.main)) > LOOP.half) { steel.tint(north ? C : O, 1); s(W, .16, W + .22, .16); s(W, 0, W, .16); s(W + .22, .16, W + .22, -.62); } steel.tint(O2, .8); s(W + .22, -.62, W + .02, -.62); s(W + .02, -.62, W + .02, -1.15);
      }
      steel.tint(D, .3); q(steel, W, -1.15, -W, -1.15);                                    // the dark underside
      if (susp || arch || north || a.u < GG.s2) {
        const TP = GG.plane - .25, dt = susp ? 7.62 : arch ? 5.5 : 5.2, y0 = -1.55, y1 = -1.15 - dt, up = i % 2 === 0;
        for (const g of [-1, 1]) {
          const v = g * TP; steel.tint(O, .92).beam(at(a, v, y0), at(b, v, y0), .62, .82); steel.tint(O2, .86).beam(at(a, v, y1), at(b, v, y1), .62, .74);
          fine.tint(O, .85).beam(at(a, v, y0), at(a, v, y1), .4, .46, [a.rx, 0, a.rz]); fine.tint(O, .8); if (up) fine.beam(at(a, v, y1), at(b, v, y0), .44, .5, [a.rx, 0, a.rz]); else fine.beam(at(a, v, y0), at(b, v, y1), .44, .5, [a.rx, 0, a.rz]);
          for (const [p, h] of [[y0, .55], [y1, .5]] as const) if (up === (p === y1)) fine.box(at(a, v, p), [a.rx * .36, 0, a.rz * .36], [0, h + .35, 0], [-a.rz * .95, 0, a.rx * .95], 'vV');      // gusset plates
          lat.tint(O, .8); const e = i * .5, f = e + .5, A = at(a, v, y0), B = at(b, v, y0), E = at(b, v, y1), F = at(a, v, y1), xa = [[e, 1, 0, 0], [f, 1, 0, 0], [f, 0, 0, 0], [e, 0, 0, 0]] as const; lat.quad(F, E, B, A, [xa[3], xa[2], xa[1], xa[0]], [a.rx * g, 0, a.rz * g]);
        }
        fine.tint(D, .5).beam(at(a, -TP, -2.1), at(a, TP, -2.1), .4, 1.7, [0, 1, 0]);                                                                         // floor beam
        for (const v of [-10.5, -7, -3.5, 0, 3.5, 7, 10.5]) fine.tint(D, .4).beam([a.x + a.rx * v, a.ye - 1.45, a.z + a.rz * v], [b.x + b.rx * v, b.ye - 1.45, b.z + b.rz * v], .3, .6);
        if (up) { fine.tint(O2, .62).beam(at(a, -TP, y1), at(a, TP, y1), .5, .5); const n = S[k + 2]; if (n) { const M: P3 = [n.x, (n.yw + n.ye) / 2 + y1, n.z]; fine.beam(at(a, -TP, y1), M, .42, .38); fine.beam(at(a, TP, y1), M, .42, .38); fine.beam(M, at(n, TP, y1), .42, .38); fine.beam(at(n, -TP, y1), M, .42, .38); fine.beam([a.x, a.ye - 2.8, a.z], at(a, -TP * .5, y1), .3, .3); fine.beam([a.x, a.ye - 2.8, a.z], at(a, TP * .5, y1), .3, .3); } }
      }
    }
    push(parts, road.done('road')); push(parts, walk.done('concrete')); push(parts, steel.done('steel', 'deck')); push(near, fine.done('steel')); push(far, lat.done('lattice'));
  }
  // ---- ropes: main cables as chains of rings, hangers and hand lines as ribbons. lane = [radius, side, .., ..] and the direction in `run`
  const rope = new Rope(), hang = new Rope(), bands = new Shape(), P = GG.plane, us: number[] = []; for (let u = GG.s2 - 24; u <= GG.n2 + 6; u += u < GG.s1 || u > GG.n1 ? 12 : 7.62) us.push(u);
  for (const g of [-1, 1]) rope.tube(us.map(u => [g * P, cable(u, deck), -u] as P3), .47, 10, O);
  const T = GG.main, hu: number[] = []; for (let u = GG.hang; u < T - 3; u += GG.hang) hu.push(u); for (let u = -GG.hang; u > GG.s1 + 14; u -= GG.hang) hu.push(u); for (let u = T + GG.hang; u < GG.n1 - 14; u += GG.hang) hu.push(u);
  for (const u of hu) for (const g of [-1, 1]) {
    const y = cable(u, deck), e = .5, d = unit([0, cable(u + e, deck) - cable(u - e, deck), -2 * e]), yb = deck(u) - .7, n: P3 = [0, -d[2], d[1]]; for (const a of [-1, 1]) for (const b of [-1, 1]) hang.ribbon([g * P + a * .5, y - .05, -u + b * .17], [g * P + a * .3, yb, -u + b * .24], .036, O2);
    const ring = (r: number, h: number, s: number) => { const K = 10, c: P3 = [g * P, y, -u]; for (let k = 0; k < K; k++) { const p = (q: number, w: number): P3 => { const t = q / K * Math.PI * 2; return add(add(add(c, [1, 0, 0], Math.cos(t) * r), n, Math.sin(t) * r), d, w); }; bands.quad(p(k, h + s), p(k + 1, h + s), p(k + 1, -h + s), p(k, -h + s)); for (const w of [1, -1]) { const A = add(c, d, w * h + s); w > 0 ? bands.fan([A, p(k + 1, h + s), p(k, h + s)]) : bands.fan([A, p(k, -h + s), p(k + 1, -h + s)]); } } };
    bands.tint(O2, .9); ring(.56, .5, 0); bands.tint(O, .9).box([g * P, yb - .3, -u], [.42, 0, 0], [0, .35, 0], [0, 0, .5]);
    for (const a of [-1, 1]) bands.beam([g * P + a * .42, y + .3, -u], [g * P + a * .46, y + 1.45, -u], .05, .05, [0, 0, 1]);
  }
  for (const g of [-1, 1]) for (const a of [-1, 1]) for (let k = 0; k < us.length - 1; k++) if (us[k] >= GG.s1 && us[k + 1] <= GG.n1) for (const h of [1.45, .9]) hang.ribbon([g * P + a * .46, cable(us[k], deck) + h, -us[k]], [g * P + a * .46, cable(us[k + 1], deck) + h, -us[k + 1]], .011, O2);
  push(near, bands.done('steel', 'bands')); parts.push(rope.done('rope', 'cable'), hang.done('rope', 'hangers'));
  // ---- concrete and approaches
  const con = new Shape([0, 0, 200]), nor = new Shape([0, 0, -1750]), leg = new Shape([0, 0, 200]), legn = new Shape([0, 0, -1750]);
  pylons(con, GG.s1 - 4.8, deck, -4); pylons(con, -455, deck, -2); pylons(nor, 1625, deck, 20); pylons(nor, 1725, deck, 14); arch(leg, deck);
  con.tint(C); { // south anchorage: a terrace over the rock, walls battered
    const y = 29.5; con.column(ring4(-22, 19, 459, 562), -4, y, ring4(-21, 18, 460, 560), 'top', .8); con.tint(PAINT.old, .9); for (const [x0, x1, z0, z1] of [[-21, 18, 460, 460.5], [-21, 18, 559.5, 560], [-21, -20.5, 460, 560], [17.5, 18, 460, 560]] as const) con.block(x0, y, z0, x1, y + 1.1, z1); }
  { const y = deck(1675) - 9; nor.tint(C); nor.column(ring4(-24, 22.5, -1729, -1621), 2, y, ring4(-22.6, 21.2, -1729, -1621), 'top', .7); nor.tint(PAINT.old, .85); for (const x of [-22.7, 20.7]) for (let z = -1712; z < -1630; z += 14) nor.block(x, y - 14, z, x + .6 * Math.sign(x) + (x < 0 ? -.3 : .3), y - 1.6, z + 8); }
  for (const [k, u0, u1] of [[0, -482, -500], [0, -532, -550], [0, -588, -604], [0, -628, -640], [1, 1768, 1788], [1, 1826, 1846], [1, 1886, 1904], [1, 1938, 1952]] as const) trestle(k ? legn : leg, k ? nor : con, st, u0, u1, k ? groundAt : (s, g) => s.u > -562 && s.u < -459 ? 29.5 : groundAt(s, g));
  push(parts, con.done('concrete')); push(parts, nor.done('concrete')); push(parts, leg.done('steel')); push(parts, legn.done('steel'));
  // ---- the towers: same steel twice, the south one in its ring in the water
  const yd = Math.min(deck(0), deck(GG.main)), t = tower(false, yd), tl = tower(true, yd), pier = new Shape(), pn = new Shape(); piers(pier, true); piers(pn, false);
  return { parts, near, far, tower: t, towerFar: tl, pier: pier.done('concrete')!, pierNorth: pn.done('concrete')!, rails, deck };
}
export const ring4 = (x0: number, x1: number, z0: number, z1: number) => [[x0, z1], [x1, z1], [x1, z0], [x0, z0]] as [number, number][];

/** Ropes: position, radius and direction, so that the vertex shader can keep them at least a pixel wide. */
class Rope {
  p: number[] = []; e: number[] = []; c: number[] = []; ix: number[] = [];
  private v(p: P3, d: P3, kind: number, r: number, c: Colour) { this.p.push(...p); this.e.push(d[0], d[1], d[2], kind * 4 + r); this.c.push(...c, 255); return this.p.length / 3 - 1; }
  /** Round, with corners pushed out along `out`. */
  tube(l: P3[], r: number, K: number, c: Colour) { let last: number[] = []; l.forEach((p, i) => { const d = unit(sub(l[Math.min(i + 1, l.length - 1)], l[Math.max(i - 1, 0)])), s = unit(cross(d, [0, 1, 0])), n = cross(s, d), now: number[] = []; for (let k = 0; k <= K; k++) { const t = k / K * Math.PI * 2, o = add([s[0] * Math.cos(t), s[1] * Math.cos(t), s[2] * Math.cos(t)], n, Math.sin(t)); now.push(this.v(p, o, 1, r, c)); } if (i) for (let k = 0; k < K; k++) this.ix.push(last[k], last[k + 1], now[k + 1], last[k], now[k + 1], now[k]); last = now; }); }
  /** Flat band that turns to face the eye. Its two edges carry the direction, the sign of the side sits in the first number of `side`. */
  ribbon(a: P3, b: P3, r: number, c: Colour) { const d = unit(sub(b, a)), i = this.v(a, d, 2, r, c), j = this.v(a, d, 3, r, c), k = this.v(b, d, 3, r, c), l = this.v(b, d, 2, r, c); this.ix.push(i, j, k, i, k, l); }
  done(name: string, tag?: any): Part { return { name, at: [0, 0, 0], tag, index: new Uint32Array(this.ix), attrs: { position: { array: new Float32Array(this.p), size: 3 }, run: { array: new Float32Array(this.e), size: 4 }, tone: { array: new Uint8Array(this.c), size: 4, norm: true } } }; }
}
export { Rope };

/** Plan of a tower leg: a cross with stepped corners. a, b: half widths across and along the bridge; t: size of a step. */
export const plan = (cx: number, a: number, b: number, t: number, flat = false): [number, number][] => { const q: [number, number][] = flat ? [[a, b]] : [[a, b - 2.6 * t], [a - .8 * t, b - 2.6 * t], [a - .8 * t, b - 1.2 * t], [a - 1.9 * t, b - 1.2 * t], [a - 1.9 * t, b]], o: [number, number][] = []; for (const [x, z] of q) o.push([x, z]); const r = [...o], out: [number, number][] = [];
  // anticlockwise from above: +x+z corner backwards to +x-z, round to -x
  for (const [x, z] of [...r].reverse()) out.push([cx + x, z]); for (const [x, z] of r) out.push([cx + x, -z]); for (const [x, z] of [...r].reverse()) out.push([cx - x, -z]); for (const [x, z] of r) out.push([cx - x, z]); return out; };
export const lid = (s: Shape, o: [number, number][], y: number, cx: number) => { for (let k = 0; k < o.length; k++) { const a = o[k], b = o[(k + 1) % o.length]; s.fan([[cx, y, 0], [a[0], y, a[1]], [b[0], y, b[1]]], [0, 1, 0]); } };
/** Steps of the legs: height, half width across, half width along, size of the corner steps. */
const TIERS = [[13, 5.3, 8.3, .62], [21, 4.7, 7.7, .62], [73, 4.45, 7.3, .62], [122.6, 3.85, 6.75, .58], [162.6, 3.45, 6.05, .52], [194.4, 3.05, 5.3, .46], [225, 2.6, 4.55, .4]] as const;
const STRUTS = [[110.6, 121.4, 2.75], [150.6, 161.2, 2.5], [184.6, 193.4, 2.25], [214.6, 223.4, 2]] as const;
function tower(plain = false, yd = 75): Part {
  const s = new Shape(), P = GG.plane;
  for (const g of [-1, 1]) {
    const c = g * P; for (let i = 0; i < TIERS.length - 1; i++) {
      const [y0, a, b, t] = TIERS[i], [y1, a1, b1, t1] = TIERS[i + 1], o = plan(c, a, b, t, plain), o1 = plan(c, i === 0 ? a1 : a - .16, i === 0 ? b1 : b - .22, t, plain), n = plan(c, a1, b1, t1, plain), sh = i === 0 ? 0 : i === TIERS.length - 2 ? 0 : 1.9;
      if (i === 1) { s.tint(O, .92).column(o, y0, y1 - 8, plan(c, a - .1, b - .15, t, plain)); s.tint(O).column(plan(c, a - .1, b - .15, t, plain), y1 - 8, y1, n); } else { s.tint(O).column(o, y0, y1, o1, 'none', i === 0 ? .8 : 1); if (sh) s.tint(O, 1).column(o1, y1, y1 + sh, n); }
      if (i === TIERS.length - 2) lid(s, o1, y1, c);
      if (!plain && i >= 2) { // a working platform with a railing round the leg, some way above every setback
        const y = y0 + (i === 2 ? 41 : 12), A = a + .75, B = b + .75; s.tint(O2, .85).column(plan(c, A, B, .3, true), y, y + .16, plan(c, A, B, .3, true), 'both'); s.tint(O2, .9); for (const h of [.6, 1.1]) { for (const z of [-B, B]) s.beam([c - A, y + h, z], [c + A, y + h, z], .05, .06); for (const x of [-A, A]) s.beam([c + x, y + h, -B], [c + x, y + h, B], .05, .06); } for (let k = 0; k <= 4; k++) for (const z of [-B, B]) s.beam([c - A + k * A / 2, y, z], [c - A + k * A / 2, y + 1.1, z], .05, .05, [1, 0, 0]); for (let k = 1; k < 6; k++) for (const x of [-A, A]) s.beam([c + x, y, -B + k * B / 3], [c + x, y + 1.1, -B + k * B / 3], .05, .05, [1, 0, 0]);
        for (const x of [-A + .5, A - .5]) for (const z of [-B + .4, B - .4]) s.beam([c + x * .8, y - 1.1, z * .8], [c + x, y, z], .1, .1);
      }
    }
    // saddle housing and the lantern on it
    const y = 225; s.tint(O2, .95); s.block(c - 1.75, y, -3.7, c + 1.75, y + 1.1, 3.7, 'v'); s.tint(O); s.column(ring4(c - 1.35, c + 1.35, -2.7, 2.7), y + 1.1, y + 2.5, ring4(c - .7, c + .7, -1.7, 1.7), 'top'); s.column(ring4(c - .45, c + .45, -.45, .45), y + 2.5, y + 3.9, ring4(c - .3, c + .3, -.3, .3), 'top');
    if (!plain) { for (const z of [-4.3, 4.3]) for (const h of [.6, 1.1]) s.beam([c - 2.4, y + h, z], [c + 2.4, y + h, z], .05, .06); for (const x of [-2.4, 2.4]) for (const h of [.6, 1.1]) s.beam([c + x, y + h, -4.3], [c + x, y + h, 4.3], .05, .06); for (const x of [-2.4, 0, 2.4]) for (const z of [-4.3, 4.3]) s.beam([c + x, y, z], [c + x, y + 1.1, z], .05, .05, [1, 0, 0]); }
    // brackets: steps that grow out of the leg under every strut, shallow ones above it
    STRUTS.forEach(([y0, y1, d], i) => {
      const inner = P - TIERS[i + 2][1] + .1, X = (w: number) => g * (inner - w), bk = (w: number, h: number, z: number, up = false) => { const a = X(0), b = X(w), lo = Math.min(a, b), hi = Math.max(a, b); s.block(lo, up ? y1 : y0 - h, -z, hi, up ? y1 + h : y0, z, up ? 'v' : 'V'); };
      const k = 1 - i * .1; if (plain) { s.tint(O, .85); bk(2.2 * k, 2.6 * k, d * .8); return; } s.tint(O, .93); bk(3.9 * k, 1 * k, d * .96); s.tint(O, .9); bk(2.9 * k, 2.1 * k, d * .84); s.tint(O, .86); bk(1.95 * k, 3.7 * k, d * .7); s.tint(O, .82); bk(1.1 * k, 6 * k, d * .56); s.tint(O, .8); bk(.5 * k, 9 * k, d * .42); s.tint(O, .95); bk(1.5 * k, .8 * k, d * .8, true); bk(.7 * k, 1.9 * k, d * .6, true);
    });
  }
  STRUTS.forEach(([y0, y1, d], i) => {
    const x = P - TIERS[i + 2][1] + .15, z = d; s.tint(O, .8).quad([-x, y0, -z], [x, y0, -z], [x, y0, z], [-x, y0, z], undefined, [0, -1, 0]); s.tint(O).quad([-x, y1, z], [x, y1, z], [x, y1, -z], [-x, y1, -z], undefined, [0, 1, 0]);
    const h = y1 - y0, f = [.17 * h, .13 * h, 1.15], a = y0 + f[0], b = y1 - f[1], w = x - f[2], n = [10, 10, 9, 9][i], deep = .62;
    for (const g of [-1, 1]) { const q = (x0: number, Y0: number, x1: number, Y1: number, z0: number = z, z1: number = z) => g > 0 ? s.quad([x0, Y0, z0], [x1, Y0, z1], [x1, Y1, z1], [x0, Y1, z0]) : s.quad([x1, Y0, -z1], [x0, Y0, -z0], [x0, Y1, -z0], [x1, Y1, -z1]);
      if (plain) { s.tint(O, .94); q(-x, y0, x, y1); continue; }
      s.tint(O); q(-x, y0, x, a); q(-x, b, x, y1); q(-x, a, -w, b); q(w, a, x, b);      // the frame round the fluted field
      s.tint(O, .9); for (let k = 0; k < n; k++) { const x0 = -w + 2 * w * k / n, x1 = x0 + 2 * w / n, m = (x0 + x1) / 2; q(x0, a, m, b, z - deep, z); q(m, a, x1, b, z, z - deep); // prisms, points outward
        for (const [Y, up] of [[a, 1], [b, -1]] as const) { s.tint(O, .7); const A: P3 = [x0, Y, g * z], B: P3 = [m, Y, g * z], C1: P3 = [x1, Y, g * z], A2: P3 = [x0, Y, g * (z - deep)], C2: P3 = [x1, Y, g * (z - deep)]; const flip = g * up > 0; s.fan(flip ? [A2, A, B] : [A2, B, A], [0, up, 0]); s.fan(flip ? [C2, B, C1] : [C2, C1, B], [0, up, 0]); s.tint(O, .9); } }
    }
    if (!plain && i === 3) { s.tint(O2, .9); for (const g of [-1, 1]) for (const h of [.6, 1.1]) s.beam([-x, y1 + h, g * (z - .1)], [x, y1 + h, g * (z - .1)], .05, .06); for (let k = 0; k <= 10; k++) for (const g of [-1, 1]) s.beam([-x + k * x / 5, y1, g * (z - .1)], [-x + k * x / 5, y1 + 1.1, g * (z - .1)], .05, .05, [1, 0, 0]); s.column(Array.from({ length: 10 }, (_, k) => [Math.cos(-k * Math.PI / 5) * .55, Math.sin(-k * Math.PI / 5) * .55] as [number, number]), y1, y1 + 2.2, undefined, 'top'); }
  });
  // under the deck: two crosses between flat struts
  const x = P - 4.4, bar = (y0: number, y1: number, d: number) => s.tint(O2, .8).block(-x, y0, -d, x, y1, d, 'uU'), m = (yd - 32.8) / 42.2, h1 = 25.8 + 20.4 * m, h2 = h1 + 3.8, h3 = yd - 6.8; bar(21.4, 25.8, 2.6); bar(h1, h2, 2.3); bar(h3, yd - 2.8, 2.4); // hung from the deck, however high the graph lays it
  for (const [a, b] of [[25.8, h1], [h2, h3]] as const) { s.tint(O, .78); for (const d of plain ? [0] : [-1.9, 1.9]) { s.beam([-x, a, d], [x, b, d], plain ? 3.4 : .5, 1.7, [0, 1, 0]); s.beam([-x, b, d], [x, a, d], plain ? 3.4 : .5, 1.7, [0, 1, 0]); } if (!plain) { s.box([0, (a + b) / 2, 0], [2.1, 0, 0], [0, 1.9, 0], [0, 0, 2.3]); for (const e of [-1, 1]) for (const Y of [a, b]) s.box([e * (x - 1), Y + (Y === a ? 1.2 : -1.2), 0], [1.2, 0, 0], [0, 1.4, 0], [0, 0, 2.3]); } }
  return s.done('steel', plain ? 'towerFar' : 'tower')!;
}
/** Walkway round the outside of a leg. out: middle line to the outer rail, half: how far along the bridge it begins. */
export const LOOP = { out: 20.8, half: 15.24 };
/** Outline of the outer rail beside a tower at z0: points (x, z) for the east side, from south to north. */
export const loop = (z0: number): [number, number][] => { const o = LOOP.out, h = LOOP.half, l: [number, number][] = [[GG.walk + .1, h], [GG.walk + 2.6, h - .7], [o - .9, 9], [o, 7.8]]; return [...l, ...[...l].reverse().map(([x, z]) => [x, -z] as [number, number])].map(([x, z]) => [x, z + z0]); };

function piers(s: Shape, fender: boolean) {
  s.tint(C, 1); const a = 20.6, b = 11.6, o: [number, number][] = [], n = 10; // sides with upright flutes
  const side = (x0: number, z0: number, x1: number, z1: number, k: number) => { const nx = (z1 - z0), nz = -(x1 - x0), l = Math.hypot(nx, nz); for (let i = 0; i < k; i++) { const f = i / k, g = (i + .5) / k, h = (i + .78) / k, p = (t: number, d: number): [number, number] => [x0 + (x1 - x0) * t - nx / l * d, z0 + (z1 - z0) * t - nz / l * d]; o.push(p(f, 0), p(g, 0), p(g, .5), p(h, .5)); } };
  side(a, b, a, -b, 6); side(a, -b, -a, -b, n); side(-a, -b, -a, b, 6); side(-a, b, a, b, n); s.column(o, -6, 12.2, o, 'none', .55); s.tint(PAINT.pale); s.column(ring4(-a - .3, a + .3, -b - .3, b + .3), 12.2, 13.2, undefined, 'both');
  for (const g of [-1, 1]) s.tint(PAINT.pale).column(ring4(g * GG.plane - 6.2, g * GG.plane + 6.2, -9.2, 9.2), 13.2, 13.9, ring4(g * GG.plane - 5.8, g * GG.plane + 5.8, -8.8, 8.8), 'top');
  if (!fender) return; const K = 56, ov = (k: number, A: number, B: number): [number, number] => { const t = -k / K * Math.PI * 2; return [Math.sign(Math.cos(t)) * Math.abs(Math.cos(t)) ** .8 * A, Math.sign(Math.sin(t)) * Math.abs(Math.sin(t)) ** .8 * B]; }, A = 47, B = 25.5, T = 5;
  for (let k = 0; k < K; k++) { const p = ov(k, A, B), q = ov(k + 1, A, B), r = ov(k + 1, A - T, B - T), t = ov(k, A - T, B - T), y = 4.9; s.tint(PAINT.old, .85); s.quad([p[0], -6, p[1]], [q[0], -6, q[1]], [q[0], y, q[1]], [p[0], y, p[1]]); s.tint(PAINT.pale); s.quad([p[0], y, p[1]], [q[0], y, q[1]], [r[0], y, r[1]], [t[0], y, t[1]]); s.tint(PAINT.old, .5); s.quad([t[0], y, t[1]], [r[0], y, r[1]], [r[0], -3, r[1]], [t[0], -3, t[1]]);
    s.tint(PAINT.old, .7); if (k % 2 === 0) { const m = ov(k + .5, A, B); s.block(m[0] - .5, .2, m[1] - .5, m[0] + .5, y + .5, m[1] + .5, 'v'); } }
}
/** Pairs of concrete pylons beside the deck, joined under it. */
function pylons(s: Shape, u: number, deck: (u: number) => number, foot: number) {
  const y = deck(u), z = -u, L = 4.8, top = y + 8.2;
  for (const g of [-1, 1]) {
    const x0 = 13.55, x1 = 18.9, X = (v: number) => g * v, rect = (a: number, b: number, h: number): [number, number][] => { const p = [X(a), X(b)].sort((m, n) => m - n); return ring4(p[0], p[1], z - h, z + h); };
    s.tint(C).column(rect(12.6, 20.6, L + 1.6), foot, y - 9, rect(12.9, 19.6, L + .6), 'top', .7); s.tint(C).column(rect(x0, x1 + .3, L), y - 9, y - .3, rect(x0, x1, L - .1), 'none', .9);
    // above the road: a body with three upright fins on the long faces, each pointed; stepped crown
    s.tint(PAINT.pale); s.column(rect(x0 + .5, x1 - .5, L - .5), y - .3, top - 1.4, undefined, 'top');
    for (const [c, h, w] of [[-3.05, -.6, 1.2], [0, 1.5, 1.35], [3.05, -.6, 1.2]] as const) for (const side of [0, 1]) { const f = side ? x1 - .5 : x0 + .5, e = side ? x1 + .25 : x0 - .1, o: [number, number][] = [[X(f), z + c + w], [X(e), z + c + w * .55], [X(e), z + c - w * .55], [X(f), z + c - w]], q = g * (side ? 1 : -1) > 0 ? o : [...o].reverse(); s.column([...q, [X(side ? f - 1.6 : f + 1.6), z + c]] as any, y - .3, top + h, undefined, 'top'); }
    for (const e of [-1, 1]) { const o: [number, number][] = [[X(14.6), z + e * (L - .5)], [X(16.2), z + e * (L + .25)], [X(17.8), z + e * (L - .5)]]; const m = g * e > 0 ? [...o].reverse() : o; const q = g * e > 0 ? o : m; const cw = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0; s.column(cw ? [...q].reverse() : q, y - .3, top - .2, undefined, 'top'); }
    s.tint(C); s.column(rect(x0 + 1.3, x1 - 1.3, 2.2), top - 1.4, top + 2.4, rect(x0 + 1.5, x1 - 1.5, 2), 'top');
  }
  s.tint(C, .75); s.block(-13, foot, z - 2.4, 13, foot + (y - foot) * .34, z + 2.4); s.block(-13, y - 14.5, z - 2.2, 13, y - 10, z + 2.2); for (const g of [-1, 1]) for (const [w, h] of [[2.2, 3.4], [4, 1.6]] as const) s.block(g > 0 ? 13 - w : -13, y - 14.5 - h, z - 2.1, g > 0 ? 13 : -13 + w, y - 14.5, z + 2.1, 'V');
}
/** The steel arch over Fort Point, between the pylons S1 and S2. */
function arch(s: Shape, deck: (u: number) => number) {
  const u0 = -449.5, u1 = -346.5, m = (u0 + u1) / 2, H = (u1 - u0) / 2, n = 16, lo = (t: number) => 32.4 - 25.4 * t * t, hi = (t: number) => 37.6 - 17.5 * t * t, X = GG.plane - .25, p = (g: number, t: number, y: number): P3 => [g * X, y, -(m + t * H)], top = (t: number) => deck(m + t * H) - 6.6;
  for (let k = 0; k < n; k++) {
    const t = k / n * 2 - 1, q = (k + 1) / n * 2 - 1;
    for (const g of [-1, 1]) {
      s.tint(O, .9).beam(p(g, t, hi(t)), p(g, q, hi(q)), .8, .95); s.beam(p(g, t, lo(t)), p(g, q, lo(q)), .8, .95); s.tint(O, .8); s.beam(p(g, t, lo(t)), p(g, t, hi(t)), .5, .45, [1, 0, 0]); if (t < 0) s.beam(p(g, t, hi(t)), p(g, q, lo(q)), .45, .45, [1, 0, 0]); else s.beam(p(g, t, lo(t)), p(g, q, hi(q)), .45, .45, [1, 0, 0]);
      // posts up to the deck, with ties and crosses between them
      if (k) s.tint(O, .85).beam(p(g, t, hi(t)), p(g, t, top(t)), .62, .55, [1, 0, 0]); const a = Math.max(hi(t), hi(q)), T = Math.min(top(t), top(q)); for (const y of [27, 36, 45, 54]) if (y > a + 2.5 && y < T - 1) { const Y = Math.min(y + 9, T); s.tint(O, .75).beam(p(g, t, y), p(g, q, y), .32, .36); (k + y) % 2 ? s.beam(p(g, t, y), p(g, q, Y), .28, .32) : s.beam(p(g, t, Y), p(g, q, y), .28, .32); }
    }
    if (k) { s.tint(O2, .65); s.beam(p(-1, t, lo(t)), p(1, t, lo(t)), .45, .5); s.beam(p(-1, t, hi(t)), p(1, t, hi(t)), .45, .5); s.beam(p(-1, t, lo(t)), p(1, q, lo(q)), .34, .34); s.beam(p(1, t, lo(t)), p(-1, q, lo(q)), .34, .34); if (k % 2 === 0) for (const y of [36, 45, 54]) if (y > hi(t) + 2 && y < top(t) - 1) { s.beam(p(-1, t, y), p(1, t, y), .4, .45); s.beam(p(-1, t, y), p(1, t, Math.min(y + 9, top(t))), .3, .32); s.beam(p(1, t, y), p(-1, t, Math.min(y + 9, top(t))), .3, .32); } }
  }
}
/** Four-legged steel tower on concrete feet, under the approach. */
function trestle(s: Shape, c: Shape, st: Station[], u0: number, u1: number, ground: (s: Station, side: number) => number) {
  const near = (u: number) => st.reduce((a, b) => Math.abs(b.u - u) < Math.abs(a.u - u) ? b : a), S = [near(u0), near(u1)], V = 9.4, leg = S.map(q => [-1, 1].map(g => { const y1 = (g < 0 ? q.yw : q.ye) - 6.4, y0 = Math.min(ground(q, g) + 1.3, y1 - 2), w = Math.min(1.6, (y1 - y0) * .05); return [[q.x + q.rx * g * (V + w), y0, q.z + q.rz * g * (V + w)], [q.x + q.rx * g * V, y1, q.z + q.rz * g * V]] as [P3, P3]; }));
  for (const f of leg) for (const [a, b] of f) { s.tint(O, .85).beam(a, b, .72, .72, [1, 0, 0]); c.tint(PAINT.pale, .9).column(ring4(a[0] - 1.3, a[0] + 1.3, a[2] - 1.3, a[2] + 1.3), a[1] - 5, a[1], ring4(a[0] - .8, a[0] + .8, a[2] - .8, a[2] + .8), 'top', .7); }
  for (const [A, B] of [[leg[0][0], leg[0][1]], [leg[1][0], leg[1][1]], [leg[0][0], leg[1][0]], [leg[0][1], leg[1][1]]] as const) { const h = Math.min(A[1][1] - A[0][1], B[1][1] - B[0][1]), n = Math.max(1, Math.round(h / 10)), at = (l: readonly [P3, P3], f: number) => mix3(l[0], l[1], f); s.tint(O, .75); for (let k = 0; k <= n; k++) s.beam(at(A, k / n), at(B, k / n), .4, .46); for (let k = 0; k < n; k++) { s.beam(at(A, k / n), at(B, (k + 1) / n), .32, .34); s.beam(at(B, k / n), at(A, (k + 1) / n), .32, .34); } }
}
