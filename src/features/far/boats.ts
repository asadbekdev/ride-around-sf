/** What sails on the bay: yachts between the Golden Gate, Alcatraz and Angel Island and off the south piers, the ferries on their lines, two container ships in the deep lane, each with its wake. Every kind is one drawing. Metres; a boat's bow points to +z, y = 0 is its waterline. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import * as shared from '../../core/uniform'; import type { Ctx } from '../../core/types'; import type { Land } from './land'; import { SEA } from './water';
const { Fn, If, attribute, varying, vec2, vec3, float, cos, sin, mix, max, abs, exp, smoothstep, select, fract, floor, step, transformNormalToView, normalize, positionWorld, cameraPosition, length, mx_noise_float } = TSL as any;
type C3 = [number, number, number]; type V = number[];
/** What a corner belongs to: painted (hull colour of each boat), sail (leans to the lee side), window (lit at night), lamp, stack of containers (each box its colour in the shader). */
const PLAIN = 0, HULL = 1, SAIL = 2, PANE = 3, LAMP = 4, CARGO = 5;
class Yard {
  p: number[] = []; n: number[] = []; c: number[] = []; i: number[] = []; col: C3 = [1, 1, 1]; kind = PLAIN;
  dot(v: V, n: V) { this.p.push(...v); this.n.push(...n); this.c.push(...this.col, this.kind); return this.p.length / 3 - 1; }
  /** Flat, corners in turn. */
  face(...v: V[]) { const [a, b, c] = v, u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]], n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1, q = v.map(e => this.dot(e, n.map(k => k / l))); for (let k = 2; k < q.length; k++) this.i.push(q[0], q[k - 1], q[k]); }
  /** x0..x1, y0..y1, z0..z1; `in`: how much shorter the top is at the front. */
  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, lean = 0) {
    const f = z1 - lean, A = [x0, y0, z0], B = [x1, y0, z0], C = [x1, y0, z1], D = [x0, y0, z1], E = [x0, y1, z0], F = [x1, y1, z0], G = [x1, y1, f], H = [x0, y1, f]; this.face(E, H, G, F); this.face(A, D, H, E); this.face(C, B, F, G); this.face(B, A, E, F); this.face(D, C, G, H);
  }
  /** A hull from slices [z, half width at the water, half width at the deck, height of the deck]. */
  hull(s: V[], deck: C3) {
    for (const m of [1, -1]) for (let k = 0; k + 1 < s.length; k++) { const [z, w, d, h] = s[k], [Z, W, D, H] = s[k + 1], a = [w * m, -.6, z], b = [W * m, -.6, Z], c = [D * m, H, Z], e = [d * m, h, z]; m > 0 ? this.face(a, e, c, b) : this.face(a, b, c, e); }
    const [z, w, d, h] = s[0]; this.face([-w, -.6, z], [-d, h, z], [d, h, z], [w, -.6, z]); const keep = this.col, kind = this.kind; this.col = deck; this.kind = PLAIN; for (let k = 0; k + 1 < s.length; k++) { const [z0, , d0, h0] = s[k], [z1, , d1, h1] = s[k + 1]; this.face([-d0, h0 - .05, z0], [-d1, h1 - .05, z1], [d1, h1 - .05, z1], [d0, h0 - .05, z0]); } this.col = keep; this.kind = kind;
  }
  /** A sail between foot (a to b) and head c, bellied out by `deep`. */
  sail(a: V, b: V, c: V, deep: number) {
    const N = 5, M = 3, at = (u: number, v: number) => { const x = [0, 1, 2].map(k => (a[k] * (1 - u) + b[k] * u) * (1 - v) + c[k] * v); x[0] += deep * Math.sin(Math.PI * Math.min(1, u * .85 + .08)) * Math.sin(Math.PI * Math.min(1, v * .75 + .2)) * (1 - v * .6); return x; }, rows: number[][] = [];
    for (let j = 0; j <= N; j++) { const r: number[] = []; for (let k = 0; k <= M; k++) { const p = at(k / M, j / N), e = .02, x = at(k / M + e, j / N), y = at(k / M, Math.min(1, j / N + e)), y0 = at(k / M, Math.min(1, j / N + e) - e), u = [x[0] - p[0], x[1] - p[1], x[2] - p[2]], w = [y[0] - y0[0], y[1] - y0[1], y[2] - y0[2]], n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], l = Math.hypot(...n) || 1; r.push(this.dot(p, [Math.abs(n[0] / l) + .01, n[1] / l, n[2] / l * Math.sign(n[0] || 1)])); } rows.push(r); }
    for (let j = 0; j < N; j++) for (let k = 0; k < M; k++) this.i.push(rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j][k], rows[j + 1][k + 1], rows[j + 1][k]);
  }
  done() { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(this.n), 3)); g.setAttribute('mark', new THREE.BufferAttribute(new Float32Array(this.c), 4)); g.setIndex(this.i); return g; }
}
const WHITE: C3 = [.8, .8, .78], TEAK: C3 = [.42, .32, .2], GREY: C3 = [.45, .47, .49], DARK: C3 = [.05, .06, .075];
/** A sloop of 11 metres under mainsail and jib. */
function yacht() {
  const y = new Yard(); y.col = [1, 1, 1]; y.kind = HULL; y.hull([[-5.3, 1.1, 1.35, 1.05], [-2.5, 1.5, 1.75, 1], [.5, 1.45, 1.75, 1.05], [3, .8, 1.15, 1.15], [5, .12, .38, 1.3], [5.7, .01, .04, 1.36]], [.62, .57, .47]);
  y.kind = PLAIN; y.col = WHITE; y.box(-.85, .85, .95, 1.55, -1.6, 2.3, .7); y.col = DARK; y.box(-.87, .87, 1.2, 1.4, -1.2, 1.5, .1); y.col = TEAK; y.box(-1, 1, .9, 1.12, -4.6, -2);
  y.col = [.6, .61, .63]; y.box(-.07, .07, 1, 15, .9, 1.05); y.box(-.06, .06, 2.2, 2.34, -4, .9); y.col = [.2, .22, .3]; y.box(-.35, .35, 1, 1.9, -3.4, -3.1); y.col = [.45, .1, .08]; y.box(.1, .5, 1, 1.85, -4.2, -3.9);
  y.kind = SAIL; y.col = [.86, .85, .81]; y.sail([.04, 2.4, .85], [1.1, 2.45, -3.9], [.04, 14.7, .85], .75); y.col = [.84, .84, .82]; y.sail([.03, 1.6, 5.5], [1.5, 1.7, .4], [.04, 12.6, 1.1], .8); y.kind = LAMP; y.col = [1, .95, .85]; y.box(-.12, .12, 15, 15.25, .85, 1.1); return y.done();
}
/** A ferry of 45 metres: two hulls, two decks, the bridge on top. */
function ferry() {
  const y = new Yard(); y.kind = HULL; y.col = [1, 1, 1]; for (const m of [-1, 1]) { const w = (z: number, k: number, h: number): V => [z, k, k + .25, h]; const n = y.p.length; y.hull([w(-22, 1.7, 2.3), w(8, 1.8, 2.4), w(17, 1.1, 2.7), w(22.5, .05, 3.1)], GREY); for (let k = n; k < y.p.length; k += 3) y.p[k] += m * 4.1; }
  y.kind = PLAIN; y.col = WHITE; y.box(-6, 6, 2.2, 5.2, -21, 17, 2.4); y.box(-5.6, 5.6, 5.2, 8, -17, 11, 2.2); y.box(-3.2, 3.2, 8, 10.4, 1, 8, 1.6); y.col = [.09, .19, .33]; y.box(-6.05, 6.05, 2.5, 2.95, -21.05, 16.8, .4); y.col = [.7, .71, .7]; y.box(-1, 1, 8, 12.5, -9, -6.5, .8); y.box(-.1, .1, 10.4, 15.5, 2.6, 2.9);
  y.kind = PANE; y.col = DARK; y.box(-6.06, 6.06, 3.6, 4.6, -19, 15.7, .75); y.box(-5.66, 5.66, 6.1, 7.2, -15.5, 10.35, .85); y.box(-3.26, 3.26, 8.9, 9.8, 2.5, 7.5, .6); y.kind = LAMP; y.col = [1, .95, .85]; y.box(-.25, .25, 15.5, 16, 2.5, 3); return y.done();
}
/** Two containers side by side; one container high. */
const W2 = 4.94, TALL = 2.62;
/** A container ship of 300 metres. */
function freighter() {
  const y = new Yard(); y.kind = HULL; y.col = [1, 1, 1]; y.hull([[-148, 13, 19, 14], [-120, 19.5, 20.5, 13.5], [95, 19.5, 20.5, 13.5], [125, 10, 17.5, 15.5], [145, 1.2, 8, 18], [152, .1, .6, 19]], [.23, .1, .075]); y.kind = PLAIN; y.col = [.28, .07, .05]; y.box(-19.7, 19.7, -.6, 1.6, -119, 94);
  let v = 77; const r = () => { v = Math.imul(v ^ v >>> 15, 2246822519) + 3266489917 | 0; return (v >>> 0) / 4294967296; }; y.kind = CARGO; y.col = [.2, .17, .15];
  for (let k = 0; k < 16; k++) { const z = -114 + k * 14.4 + (k > 3 ? 18 : 0); if (z > 122) break; const n = z > 95 ? 5 : 8, top = z > 95 ? 3 : 4 + (r() * 3 | 0); for (let q = -n / 2 * 1; q < n / 2; q++) { const h = Math.max(1, top - (r() * 2.4 | 0)); y.box(q * W2, (q + 1) * W2 - .06, 13.4, 13.4 + h * TALL, z, z + 12.3); } }
  y.kind = PLAIN;
  y.col = [.82, .81, .77]; y.box(-18, 18, 13, 41, -51.5, -40); y.box(-21, 21, 41, 45, -51, -41); y.col = [.08, .15, .3]; y.box(-5, 5, 13, 42, -66, -55, 1); y.kind = PANE; y.col = DARK; y.box(-20, 20, 42.2, 44, -50, -40.9); for (let k = 0; k < 8; k++) y.box(-16, 16, 16 + k * 3.1, 17 + k * 3.1, -50, -39.9); y.kind = LAMP; y.col = [1, .95, .85]; y.box(-.6, .6, 47, 48.4, -46, -44.8); y.box(-.6, .6, 30, 31.2, 143, 144.2); y.kind = PLAIN; y.col = GREY; y.box(-.4, .4, 18, 30, 143.2, 144); y.box(-.4, .4, 45, 47, -46, -45); return y.done();
}
interface Boat { /** closed or endless way: points and the length up to each */ way: Float32Array; len: number; speed: number; at: number; kind: number; seed: number; size: number; big: number }
/** A smooth line through points, one point every `step` metres. */
function way(pts: V[], step: number) { const out: number[] = [], n = pts.length; for (let k = 0; k < n; k++) { const [a, b, c, d] = [-1, 0, 1, 2].map(o => pts[(k + o + n) % n]), l = Math.max(1, Math.round(Math.hypot(c[0] - b[0], c[1] - b[1]) / step)); for (let q = 0; q < l; q++) { const t = q / l; for (const m of [0, 1]) out.push(.5 * (2 * b[m] + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * t * t * t)); } } return new Float32Array(out); }
/** There on one side, back on the other, `gap` apart. */
const lane = (p: V[], gap: number) => { const side = (k: number, s: number) => { const a = p[Math.max(0, k - 1)], b = p[Math.min(p.length - 1, k + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [p[k][0] - (b[1] - a[1]) / l * gap / 2 * s, p[k][1] + (b[0] - a[0]) / l * gap / 2 * s]; }; return [...p.map((_, k) => side(k, 1)), ...p.map((_, k) => side(p.length - 1 - k, -1))]; };
/** Lines of the ferries (world x, z), seconds of a head start as a share of the way. */
const LINES: [V[], number[]][] = [
  [[[4180, -3020], [3700, -4300], [2300, -5150], [300, -5700], [-1700, -7200], [-3250, -9450]], [.12, .62]],
  [[[4180, -3020], [3900, -4700], [3000, -6900], [2350, -9300], [-200, -14300], [-3700, -17100]], [.3, .8]],
  [[[3060, -4420], [2500, -5200], [1560, -6120]], [.35, .85]],
  [[[4230, -2900], [4700, -2300], [6300, -1700], [9400, -3050]], [.55]] ];
const SHIP: V[] = [[-19000, -2200], [-9500, -4300], [-5600, -5420], [-3600, -5560], [-1200, -5480], [1300, -5330], [3300, -5050], [4650, -4000], [5120, -3050], [5900, -1500], [7600, 900]];
export interface Fleet { group: THREE.Group; frame(ctx: Ctx, dt: number): void; count: number }
export function boats(hills: Land, u: any): Fleet {
  const group = new THREE.Group(); group.name = 'boats'; let v = 4711; const rnd = () => { v = Math.imul(v ^ v >>> 15, 2246822519) + 3266489917 | 0; return (v >>> 0) / 4294967296; }, all: Boat[] = [], wet = (x: number, z: number) => hills.height(x, z) < -2.5;
  const put = (pts: V[], kind: number, speed: number, at: number, size = 1) => { const w = way(pts, kind === 2 ? 120 : 30); let len = 0; for (let k = 0; k < w.length; k += 2) { const q = (k + 2) % w.length; len += Math.hypot(w[q] - w[k], w[q + 1] - w[k + 1]); } all.push({ way: w, len, speed, at: at * len, kind, seed: rnd(), size, big: 0 }); };
  // yachts: long loops where the water is deep enough all along
  for (const [x0, x1, z0, z1, n] of [[-3300, 700, -5900, -4650, 34], [-2600, 2600, -8800, -5400, 30], [-3000, 0, -9800, -8300, 10], [4900, 6700, -1800, 2600, 14], [-5200, -3800, -5600, -4700, 4]] as V[]) for (let k = 0, tries = 0; k < n && tries < n * 30; tries++) {
    const x = x0 + (x1 - x0) * rnd(), z = z0 + (z1 - z0) * rnd(), a = 220 + 480 * rnd(), b = 70 + 200 * rnd(), t = rnd() * Math.PI, pts = Array.from({ length: 10 }, (_, q) => { const f = q / 10 * Math.PI * 2, e = Math.cos(f) * a, g = Math.sin(f) * b * (1 + .3 * Math.sin(f * 2 + k)); return [x + e * Math.cos(t) - g * Math.sin(t), z + e * Math.sin(t) + g * Math.cos(t)]; }); if (!pts.every(p => wet(p[0], p[1]))) continue; if (rnd() < .5) pts.reverse(); put(pts, 0, 2.4 + 1.6 * rnd(), rnd(), .72 + .6 * rnd() ** 1.5); k++; }
  for (const [p, at] of LINES) for (const a of at) put(lane(p, 130), 1, 13, a, .8 + .3 * rnd());
  const back = SHIP.map(p => [p[0] - 60, p[1] - 330]).reverse(); put(SHIP, 2, 6.2, .345); put(back, 2, 6.2, .1, .86);
  // --- one drawing for each kind
  const night = u.night ?? shared.uniform(0), HULLS: C3[] = [[.78, .78, .76], [.78, .78, .76], [.76, .76, .74], [.05, .09, .2], [.3, .04, .04], [.05, .16, .13], [.62, .6, .5]], STEEL: C3[] = [[.02, .045, .1], [.03, .035, .04], [.025, .06, .055]];
  const A = attribute('at', 'vec4'), B = attribute('how', 'vec4'), tint = attribute('tint', 'vec3'), mark = attribute('mark', 'vec4'), P = attribute('position', 'vec3'), Nn = attribute('normal', 'vec3'), mat = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide, roughness: .55 });
  /** Leans over (B.x), lifts its bow (B.w), turns (A.w). Sails stand to lee: B.y = 1 or -1. */
  const pose = (p: any, k: any, dir = false) => { const x0 = select(k.equal(SAIL), p.x.mul(B.y), p.x), c = cos(B.x), s = sin(B.x), x = x0.mul(c).add(p.y.mul(s)), y0 = p.y.mul(c).sub(x0.mul(s)), y = y0.add(p.z.mul(B.w)), z = p.z.sub(y0.mul(B.w)), co = cos(A.w), si = sin(A.w), q = vec3(x.mul(co).add(z.mul(si)), y, z.mul(co).sub(x.mul(si))); return dir ? q : q.mul(B.z).add(A.xyz); };
  const kind = varying(mark.w).add(.5).floor(), turnedFlat = varying(Nn), turned = varying(pose(Nn, mark.w, true)); mat.positionNode = pose(P, mark.w); mat.normalNode = transformNormalToView(normalize(turned)); const base = varying(select(mark.w.equal(HULL), mark.xyz.mul(tint), mark.xyz)), L = varying(P);
  /** Containers: a colour for each box, dark gaps, ribs from close by; seams in the sails. Far off all of it runs together. */
  mat.colorNode = Fn(() => {
    const c = base.toVar(), px = length(positionWorld.sub(cameraPosition)).mul(.0009);
    If(kind.equal(CARGO), () => {
      const g = vec3(L.x.div(W2 / 2), L.y.sub(13.4).div(TALL), L.z.div(14.4)), e = floor(g.add(vec3(.002, -.002, .002))), h = fract(sin(e.dot(vec3(12.99, 78.23, 37.72))).mul(43758.55)).toVar(), h2 = fract(h.mul(57.3)), f = fract(g), n = abs(turnedFlat);
      const own = select(h.lessThan(.2), vec3(.3, .065, .045), select(h.lessThan(.38), vec3(.045, .1, .21), select(h.lessThan(.5), vec3(.36, .36, .34), select(h.lessThan(.64), vec3(.33, .14, .035), select(h.lessThan(.78), vec3(.05, .16, .13), select(h.lessThan(.9), vec3(.16, .045, .06), vec3(.2, .2, .19)))))));
      const gap = max(step(f.y, .05), step(f.x, .045).mul(step(n.x, .5))), rib = sin(select(n.x.greaterThan(.5), L.z, L.x).mul(22)).mul(.14).mul(step(n.y, .5)).mul(smoothstep(.09, .03, px)).add(1);
      c.assign(mix(mix(own.mul(h2.mul(.35).add(.75)), vec3(.02), gap.mul(.75)).mul(rib), vec3(.17, .125, .1), smoothstep(1.2, 5, px)));
    });
    If(kind.equal(SAIL), () => { c.mulAssign(float(1).sub(smoothstep(.06, .015, abs(fract(L.y.sub(L.z.mul(.22)).div(1.35)).sub(.5))).mul(.13).mul(smoothstep(.12, .03, px)))); });
    return c;
  })();
  mat.roughnessNode = select(kind.equal(PANE), float(.12), select(kind.equal(SAIL), float(.9), float(.5)));
  // light shines through a sail; windows and lamps at night
  mat.emissiveNode = select(kind.equal(SAIL), varying(mark.xyz).mul(u.sunColor ?? vec3(4)).mul(.055), select(kind.equal(PANE), vec3(1, .7, .38).mul(night).mul(1.1), select(kind.equal(LAMP), vec3(1, .9, .7).mul(night).mul(9), vec3(0))));
  const shapes = [yacht(), ferry(), freighter()], sets = shapes.map((g, k) => { const n = all.filter(b => b.kind === k).length, at = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), how = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), t = new Float32Array(n * 3); all.filter(b => b.kind === k).forEach((b, q) => { const l = k === 2 ? STEEL : k === 1 ? HULLS.slice(0, 1) : HULLS; t.set(l[b.seed * l.length | 0], q * 3); }); at.setUsage(THREE.StreamDrawUsage); how.setUsage(THREE.StreamDrawUsage); g.setAttribute('at', at); g.setAttribute('how', how); g.setAttribute('tint', new THREE.InstancedBufferAttribute(t, 3)); g.instanceCount = 0; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.name = `boats ${['sails', 'ferries', 'ships'][k]}`; m.renderOrder = 4; group.add(m); return { g, at, how, n }; });
  // --- wakes: foam astern and at the bow, two long arms of waves; lies just over the water
  const wg = new THREE.InstancedBufferGeometry(), wp: number[] = [], wi: number[] = []; for (let r = 0; r <= 12; r++) for (let c = 0; c <= 4; c++) { wp.push(c / 2 - 1, 0, r / 12); if (r < 12 && c < 4) { const k = r * 5 + c; wi.push(k, k + 5, k + 6, k, k + 6, k + 1); } } wg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(wp), 3)); wg.setIndex(wi); const wa = new THREE.InstancedBufferAttribute(new Float32Array(all.length * 4), 4), wh = new THREE.InstancedBufferAttribute(new Float32Array(all.length * 4), 4); for (const a of [wa, wh]) a.setUsage(THREE.StreamDrawUsage); wg.setAttribute('at', wa); wg.setAttribute('how', wh); wg.instanceCount = 0;
  const wm = new THREE.MeshStandardNodeMaterial({ transparent: true, depthWrite: false, roughness: 1, side: THREE.DoubleSide }), size = B.xy, /* half width at the far end, length */ hw = varying(B.xyz), q = varying(vec2(P.x, P.z)); wm.positionNode = (() => { const x = P.x.mul(size.x), z = P.z.negate().mul(size.y).add(B.z), co = cos(A.w), si = sin(A.w); return vec3(x.mul(co).add(z.mul(si)), 0, z.mul(co).sub(x.mul(si))).add(A.xyz); })(); wm.normalNode = transformNormalToView(vec3(0, 1, 0)); 
  const beam = varying(B.w), fore = varying(B.z), foam = (() => {
    const x = q.x.mul(hw.x), z = q.y.mul(hw.y), far = length(positionWorld.sub(cameraPosition)).mul(.0012), age = q.y, k = beam.clamp(2, 7).reciprocal(), n = mx_noise_float(vec2(x.mul(k.mul(1.6)), z.mul(k.mul(.8)))).mul(.6).add(mx_noise_float(vec2(x.mul(k.mul(4.4)).add(7), z.mul(k.mul(2.9)))).mul(.4)).mul(.9).add(.5).clamp(0, 1), blur = smoothstep(.12, 1.1, far.mul(k)), lace = (thick: any) => mix(smoothstep(thick.oneMinus(), thick.oneMinus().add(.32), n), thick.mul(.62), blur).mul(smoothstep(0, .12, thick));
    // the hull widens from the bow to its beam; foam stands along it, behind it comes churned water, and two thin arms run out
    const hull = beam.mul(smoothstep(0, 1, z.div(fore.mul(1.1))).pow(.7)), along = step(z, fore.mul(2)), skirt = smoothstep(beam.mul(.45).add(.25), 0, abs(x).sub(hull)).mul(along).mul(.62), stern = z.sub(fore.mul(1.95)).max(0), churn = smoothstep(beam.mul(age.mul(1.5).add(1.05)), beam.mul(.2), abs(x)).mul(exp(age.mul(-2.6))).mul(smoothstep(0, beam, stern)).mul(.98), arm = z.mul(.22).add(hull.mul(.9)), side = smoothstep(z.mul(.02).add(beam.mul(.28)), 0, abs(abs(x).sub(arm))).mul(exp(age.mul(-4.2))).mul(smoothstep(0, beam, z)).mul(smoothstep(24, 5, beam).mul(.34).add(.2));
    return { white: lace(max(skirt.mul(1.25), max(churn.mul(1.25), side.mul(1.45))).min(1)), dark: smoothstep(beam.mul(1.5), beam.mul(.1), abs(x).sub(hull)).mul(smoothstep(fore.mul(2).add(beam), fore.mul(1.9), z)).mul(.55) };
  })(), white = foam.white.toVar('wakeWhite'), veil = max(white.mul(.85), foam.dark).mul(smoothstep(0, .008, q.y)).mul(smoothstep(1, .8, q.y));
  wm.colorNode = mix(vec3(.012, .03, .032), vec3(.74, .78, .79), smoothstep(0, .5, white)); wm.opacityNode = veil;
  const wakes = new THREE.Mesh(wg, wm); wakes.frustumCulled = false; wakes.renderOrder = 3; wakes.name = 'boats wakes'; group.add(wakes); let time = 0;
  function frame(ctx: Ctx, dt: number) {
    time += Math.min(dt, .1); const eye = ctx.camera.position, dark = (ctx as any).night > .55, thin = ctx.quality === 'low' ? .5 : 1, fill = [0, 0, 0], reach = [6500, 11000, 24000]; let w = 0;
    for (const b of all) {
      if (b.kind === 0 && (b.seed > thin || dark && b.seed > .16)) continue; const W = b.way, n = W.length / 2, s = (b.at + time * b.speed) % b.len / b.len * n, k = s | 0, f = s - k, i = k * 2, j = (k + 1) % n * 2, h = (k + 2) % n * 2;
      const x = W[i] + (W[j] - W[i]) * f, z = W[i + 1] + (W[j + 1] - W[i + 1]) * f, d = Math.hypot(x - eye.x, z - eye.z); if (d > reach[b.kind]) continue; const dx = (W[j] - W[i]) * (1 - f) + (W[h] - W[j]) * f, dz = (W[j + 1] - W[i + 1]) * (1 - f) + (W[h + 1] - W[j + 1]) * f, yaw = Math.atan2(dx, dz), S = sets[b.kind], o = fill[b.kind]++ * 4, t = time * (b.kind ? .5 : 1.1) + b.seed * 50;
      // the wind blows from the west-south-west: which side it takes the sails, and how hard
      const wind = b.kind ? 0 : Math.sin(yaw - 1.25), lee = wind >= 0 ? -1 : 1, heel = b.kind ? .01 * Math.sin(t) : -lee * -1 * (.09 + .17 * Math.abs(wind)) + .025 * Math.sin(t); S.at.array.set([x, SEA + (b.kind === 2 ? 0 : .12 * Math.sin(t * 1.3)), z, yaw], o); S.how.array.set([heel, lee, b.size, (b.kind === 2 ? .0008 : b.kind ? .006 : .02) * Math.sin(t * .9)], o);
      const L = [52, 330, 900][b.kind] * b.size * (b.speed / [3.2, 13, 6.2][b.kind]), H = [6, 40, 132][b.kind] * .5 * b.size, beam = [1.6, 6.5, 21][b.kind] * b.size; if (d < [3000, 9000, 14000][b.kind]) { wa.array.set([x, SEA + .28 + Math.min(1.6, d * .0006), z, yaw], w * 4); wh.array.set([L * .23 + beam * 1.6, L, H, beam], w * 4); w++; }
    }
    sets.forEach((s, k) => { s.g.instanceCount = fill[k]; for (const a of [s.at, s.how]) { a.clearUpdateRanges(); a.addUpdateRange(0, Math.max(4, fill[k] * 4)); a.needsUpdate = true; } }); wg.instanceCount = w; for (const a of [wa, wh]) { a.clearUpdateRanges(); a.addUpdateRange(0, Math.max(4, w * 4)); a.needsUpdate = true; }
  }
  return { group, frame, count: all.length };
}
