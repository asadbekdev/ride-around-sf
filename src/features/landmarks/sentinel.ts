/** Sentinel Building (Columbus Tower), 1907: a wedge between Columbus Avenue and Kearny Street. Pale tiled walls, bays and a round corner tower of weathered green copper, a dome with a gilt cap, a red awning round a black cafe front. */
import { ASHLAR, GRID, PANE, PLAIN, rnd, TAU, type Landmark, type P2, type Paint, type Shape, type V } from './kit';
import { hole, mould, pierced } from './parts';

const D = Math.PI / 180;
/** Height of a floor, the lowest sill, the height of a window. */
const FLOOR = 3.465, SILL = 5.38, WIN = 1.92, sill = (i: number) => SILL + FLOOR * i;
/** Radius of the round tower; half the angle of the wedge is 90 - LEAN. */
const R = 2.1, LEAN = 70.07 * D;
const TILES: Paint = { c: 0xe6e1d6, s: ASHLAR, win: [1.2, .45], rough: .55, glow: .22 }, PLASTER: Paint = { c: 0xb9b4a8, rough: .92 }, WOOD: Paint = { c: 0x8f6238, rough: .6, glow: .1 }, GILT: Paint = { c: 0xd9a63c, metal: .55, rough: .32, glow: .9 }, IRON: Paint = { c: 0x26241f, rough: .6, metal: .4 }, BLACK: Paint = { c: 0x24282a, rough: .45, glow: .05 }, RED: Paint = { c: 0x5a1c1f, rough: .85, glow: .3 };
const tone = (c: number, k: number) => [16, 8, 0].reduce((o, b) => o | Math.min(255, (c >> b & 255) * k) << b, 0);
const blend = (a: number, b: number, t: number) => [16, 8, 0].reduce((o, k) => o | Math.round((a >> k & 255) * (1 - t) + (b >> k & 255) * t) << k, 0);
/** Copper: 0 deep and dark, 1 the plain sheet, 2 the edges the rain washes light. */
const copper = (k: number, seed = 0): Paint => ({ c: blend(tone([0x2a463d, 0x4a7265, 0x779d8e][k], .84 + .32 * rnd(seed, 77)), 0x4c4a3a, .4 * rnd(seed, 41) ** 2), rough: [.85, .72, .62][k], metal: .08, glow: .1 });

/** A stretch of a front: p gives the place t metres along and d metres out. */
interface Run { p: (t: number, d: number) => P2; a: number; b: number; wins: [number, number][] }
interface Plan { runs: Run[]; ring: (pr: P2[]) => void }
const line = (p: P2, q: P2, wins: [number, number][]): Run => { const l = Math.hypot(q[0] - p[0], q[1] - p[1]), x = (q[0] - p[0]) / l, z = (q[1] - p[1]) / l, m: P2 = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; return { p: (t, d) => [m[0] + x * t - z * d, m[1] + z * t + x * d], a: -l / 2, b: l / 2, wins }; };
const arc = (r: number, z: number, a0: number, a1: number, at: number[], w: number): Run => ({ p: (t, d) => [Math.sin(t / r) * (r + d), z + Math.cos(t / r) * (r + d)], a: a0 * r, b: a1 * r, wins: at.map(a => [a * r, w]) });

/** A sash window in its copper opening; x along, z out. */
function sash(s: Shape, w: number, h: number, k: number) {
  const lit: Paint = { c: 0x39444a, s: PANE, win: [1, 1, .55, rnd(k, 3)], rough: .12, glow: .6 }, pane = (y0: number, y1: number, z: number) => { s.paint(lit); s.quad([-w / 2, y0, z], [w / 2, y0, z], [w / 2, y1, z], [-w / 2, y1, z], [0, 0, 1, 1]); };
  if (s.lod) { s.paint(WOOD); s.quad([-w / 2, 0, -.06], [w / 2, 0, -.06], [w / 2, h, -.06], [-w / 2, h, -.06]); const u = w / 2 - .09; s.paint(lit); s.quad([-u, .1, -.03], [u, .1, -.03], [u, h - .1, -.03], [-u, h - .1, -.03], [0, 0, 1, 1]); const b = rnd(k, 5), y = h * (b < .2 ? .06 : b < .38 ? .5 : .72); if (b < .55) { s.paint({ c: b < .28 ? 0xa58c6c : 0xc6bfaf, rough: .9, glow: .12 }); s.quad([-u, y, -.01], [u, y, -.01], [u, h - .1, -.01], [-u, h - .1, -.01]); } return; }
  const e = .2, t = .085; s.paint(copper(0, k)); s.quad([-w / 2, 0, -e], [-w / 2, 0, 0], [-w / 2, h, 0], [-w / 2, h, -e]); s.quad([w / 2, 0, 0], [w / 2, 0, -e], [w / 2, h, -e], [w / 2, h, 0]); s.quad([-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, 0, -e], [-w / 2, 0, -e]);
  pane(h / 2, h, -.12); pane(0, h / 2, -.17);
  const b = rnd(k, 5); if (b < .55) { const y = h * (b < .2 ? .06 : b < .38 ? .5 : .72); s.paint({ c: b < .28 ? 0xa58c6c : 0xc6bfaf, rough: .9, glow: .12 }); for (const [y0, y1, z] of y < h / 2 ? [[y, h / 2, -.165], [h / 2, h, -.115]] : [[y, h, -.115]]) s.quad([-w / 2, y0, z], [w / 2, y0, z], [w / 2, y1, z], [-w / 2, y1, z]); }
  s.paint({ ...WOOD, c: tone(WOOD.c, .8 + .4 * rnd(k, 8)) }); for (const q of [-1, 1]) s.box(q * (w - t) / 2, 0, -.11, t, h, .1, q < 0 ? 'lbut' : 'rbut'); s.box(0, 0, -.12, w - t * 2, t * 1.3, .1, 'lrbu'); s.box(0, h - t, -.1, w - t * 2, t, .1, 'lrbt'); s.box(0, h / 2 - .035, -.11, w - t * 2, .07, .1, 'lrb');
}
/** Sheet copper from t0 to t1, with thin shafts standing on it. */
function pier(s: Shape, r: Run, t0: number, t1: number, y0: number, y1: number, k: number, bend: boolean) {
  const w = t1 - t0, put = (a: P2, b: P2) => s.quad([a[0], y0, a[1]], [b[0], y0, b[1]], [b[0], y1, b[1]], [a[0], y1, a[1]]), n = bend ? Math.max(1, Math.round(w / (s.lod ? .6 : .24))) : 1;
  s.paint(copper(1, k)); for (let i = 0; i < n; i++) put(r.p(t0 + w * i / n, 0), r.p(t0 + w * (i + 1) / n, 0)); if (s.lod) return;
  const at = w > .7 ? [.09, .25, .5, .75, .91] : w > .38 ? [.14, .5, .86] : w > .2 ? [.3, .7] : [.5];
  at.forEach((f, i) => { const wide = at.length > 2 && f === .5 ? .1 : .035, c = t0 + w * f, a = c - wide, b = c + wide, d = f === .5 && at.length > 2 ? .04 : .07; s.paint(copper(2, k * 7 + i)); put(r.p(a, d), r.p(b, d)); s.paint(copper(0, k)); put(r.p(a, 0), r.p(a, d)); put(r.p(b, d), r.p(b, 0)); });
}
/** Pointed drops side by side under the sills, or little rosettes and tassels on the two lowest rings. */
function drops(s: Shape, r: Run, y0: number, y1: number, plain: boolean, k: number) {
  const n = Math.max(1, Math.round((r.b - r.a - .1) / (plain ? .52 : .4))), u = (r.b - r.a - .1) / n, P = (t: number, y: number, d: number): V => { const q = r.p(t, d); return [q[0], y, q[1]]; };
  for (let i = 0; i < n; i++) { const t = r.a + .05 + u * (i + .5), a = r.p(t, 0), b = r.p(t, 1), up: V = [b[0] - a[0], 0, b[1] - a[1]]; s.paint(copper(i % 3 ? 1 : 2, k + i));
    if (plain) { const h = y1 - y0, c = r.p(t, 0); s.at(c[0], y1 - h * .32, c[1], () => s.at(0, 0, 0, () => s.lathe([[.115, 0], [.1, .05], [.04, .07], [0, .1]], 7, { soft: 50 }), 0, 1, Math.PI / 2), Math.atan2(up[0], up[2])); for (const q of [-1, 1]) s.bar(P(t + q * .1, y1 - h * .34, .03), P(t + q * u / 2, y1 - h * .56, .03), .05, .06, up); if (i < n - 1) s.bar(P(t + u / 2, y1 - h * .5, .04), P(t + u / 2, y0 + h * .16, .04), .09, .07, up); }
    else { const lo = y0 + .08, hi = y1 - .02; for (const q of [-1, 1]) { s.bar(P(t, lo, .05), P(t + q * u * .4, lo + (hi - lo) * .55, .05), .07, .09, up); s.bar(P(t + q * u * .4, lo + (hi - lo) * .5, .05), P(t + q * u * .5, hi, .05), .07, .09, up); } } }
}
/** Floors of windows between copper piers, with the rings that part them. top: closes with a small cornice and a lid. */
function copperwork(s: Shape, pl: Plan, floors: number, seed: number, top: boolean, bend = false) {
  const near = !s.lod;
  // the foot curls in under the lowest floor
  s.paint(copper(1, seed)); pl.ring(near ? [[-.8, 4.12], [-.1, 4.16], [.03, 4.3], [.1, 4.38], [.02, 4.46], [.02, 5]] : [[-.8, 4.12], [.04, 4.3], [.02, 5]]); s.paint(copper(2, seed)); pl.ring(near ? [[.02, 5], [.1, 5.05], [.12, 5.14], [.2, 5.22], [.2, 5.32], [0, SILL], [-.24, SILL + .01]] : [[.02, 5], [.2, 5.25], [0, SILL], [-.1, SILL]]);
  if (near) for (const r of pl.runs) drops(s, r, 4.46, 5, true, seed);
  for (let i = 0; i < floors; i++) { const y = sill(i), h = y + WIN, last = i === floors - 1;
    pl.runs.forEach((r, j) => { let t = r.a; const id = seed + i * 31 + j * 7; [...r.wins, [r.b, 0] as [number, number]].forEach(([c, w], n) => { if (c - w / 2 - t > .02) pier(s, r, t, c - w / 2, y, h, id + n, bend); t = c + w / 2; if (!w) return; const a = r.p(c - w / 2, 0), b = r.p(c + w / 2, 0); s.at((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2, () => sash(s, w, WIN, id * 3 + n), Math.atan2(-(b[1] - a[1]), b[0] - a[0])); }); });
    s.paint(copper(2, seed + i)); if (near) pl.ring([[-.2, h - .01], [.04, h], [.05, h + .1], [.13, h + .16], [.17, h + .26], [.05, h + .32], [0, h + .34]]); else pl.ring([[-.06, h - .01], [.16, h + .2], [0, h + .34]]);
    if (last && !top) return; const z0 = h + .34, z1 = last ? h + .5 : y + FLOOR - .46; s.paint(near ? copper(0, seed + i) : { ...copper(0), c: 0x3d6054 }); pl.ring([[0, z0], [0, z1]]); if (near && !last) for (const r of pl.runs) drops(s, r, z0, z1, i === 0, seed + i * 13);
    s.paint(copper(2, seed + i + 9)); if (last) { pl.ring(near ? [[0, z1], [.08, z1 + .04], [.12, z1 + .16], [.26, z1 + .24], [.28, z1 + .36], [0, z1 + .42], [-.5, z1 + .5]] : [[0, z1], [.28, z1 + .3], [-.5, z1 + .48]]); s.paint({ ...copper(0), c: 0x4a6a5e }); pl.ring([[-.45, z1 + .49], [-1.1, z1 + .62]]); } else pl.ring(near ? [[0, z1], [.09, z1 + .05], [.11, z1 + .14], [.2, z1 + .22], [.21, z1 + .34], [.06, z1 + .4], [0, z1 + .46], [-.24, z1 + .47]] : [[0, z1], [.21, z1 + .25], [0, z1 + .46], [-.1, z1 + .46]]); }
}

export const sentinel: Landmark = {
  name: 'Sentinel Building', x: 2863.7, z: -2953.65, yaw: 209.5, y: 10.85, r: 16, h: 36, near: 260, mid: 1300, land: 24,
  build(s) {
    const lod = s.lod, near = !lod, far = lod > 1;
    // Kearny Street is the side q = 1, Columbus Avenue q = -1; u runs back from the tower along either
    const out = { 1: 1.2, [-1]: 1.35 } as Record<number, number>, long = { 1: 15.2, [-1]: 20 } as Record<number, number>;
    const side = (q: number, f: () => void) => s.at(Math.sin(q * LEAN) * out[q], 0, Math.cos(LEAN) * out[q], f, q * LEAN);
    const put = (q: number, u: number, d: number): P2 => { const a = q * LEAN, o = out[q] + d; return [Math.sin(a) * o + q * u * Math.cos(a), Math.cos(a) * o - q * u * Math.sin(a)]; };
    const span = (q: number, u0: number, u1: number) => q > 0 ? [u0, u1] : [-u1, -u0];
    /** The outline of walls and round point, from the back on Columbus to the back on Kearny. */
    const m = near ? 10 : far ? 3 : 6, around: P2[] = [put(-1, long[-1], 0), ...Array.from({ length: m + 1 }, (_, i) => { const t = i / m, a = (t * 2 - 1) * LEAN, o = out[-1] + (out[1] - out[-1]) * t; return [Math.sin(a) * o, Math.cos(a) * o] as P2; }), put(1, long[1], 0)];
    const inset = (d: number): P2[] => [put(-1, long[-1], -d), put(-1, 1.5, -d), put(1, 1.5, -d), put(1, long[1], -d)], ATTIC = 28.1;

    // ---- the round tower's crown: flared cornice, attic with small windows, ribbed dome, gilt cap, spike
    const n = near ? 48 : far ? 8 : 20, ring = (pr: P2[], soft = 32) => s.lathe(pr, n, { soft }), WHITE = (p: Paint, g = .95): Paint => ({ ...p, glow: g });
    s.paint(copper(1, 3)); if (far) ring([[R, 4.2], [R, 25], [2.8, 26.4], [1.95, 27.2], [1.95, 28.3], [2.2, 28.6], [1.8, 28.9]]); else {
      ring([[R, 24.62], [R + .02, 25.05]]); s.paint({ ...copper(2, 1), glow: .26 }); ring([[R, 25.05], [R + .1, 25.1], [R + .12, 25.25], [R + .13, 25.42], [R + .22, 25.48], [R + .28, 25.66], [R + .42, 25.84], [R + .43, 25.94], [R + .54, 25.97], [R + .7, 26.13], [R + .79, 26.17], [R + .81, 26.45], [R + .75, 26.48], [R + .75, 26.57], [R + .58, 26.65], [R + .56, 26.76], [R + .24, 26.94], [R + .2, 27.05], [1.95, 27.14]], 18);
      s.paint({ ...copper(1, 5), glow: .45 }); ring([[1.98, 27.1], [1.98, 27.32]]); ring([[1.98, 28.02], [1.98, 28.2]]); s.paint(WHITE(copper(2, 7), .7)); ring([[1.98, 28.2], [2.05, 28.24], [2.08, 28.4], [2.2, 28.5], [2.24, 28.68], [2.14, 28.82], [1.8, 28.9]]);
      const attic = arc(1.98, 0, -180 * D, 180 * D, [-153.5, -100, -80 + 26.75, -26.75, 26.75, 80 - 26.75, 100, 153.5].map(a => a * D), .62); let t = attic.a; [...attic.wins, [attic.b, 0] as [number, number]].forEach(([c, w], i) => { pier(s, attic, t, c - w / 2, 27.32, 28.02, i + 60, true); t = c + w / 2; if (w) { const p = attic.p(c, -.03); s.at(p[0], 27.32, p[1], () => sash(s, w, .7, i + 90), c / 1.98); } });
    }
    const dome: P2[] = [[1.8, 28.9], [1.76, 29.25], [1.6, 29.7], [1.36, 30.1], [1.06, 30.5], [.76, 30.9]]; s.paint({ c: 0x44726c, rough: .5, metal: .15, glow: .95 }); ring(far ? dome.filter((_, i) => i % 2 < 1 || i > 4) : dome, 60);
    if (near) { s.paint(WHITE(copper(2, 2))); for (let k = 0; k < 12; k++) { const a = k / 12 * TAU; for (let i = 0; i < 5; i++) { const [r0, y0] = dome[i], [r1, y1] = dome[i + 1]; s.bar([Math.sin(a) * r0, y0, Math.cos(a) * r0], [Math.sin(a) * r1, y1, Math.cos(a) * r1], .06, .1, [Math.sin(a), 0, Math.cos(a)]); } } }
    const k2 = near ? 28 : far ? 5 : 10; s.paint(WHITE(copper(2, 4))); s.lathe(far ? [[.76, 30.9], [1, 31.5], [.64, 32], [.76, 32.5], [0, 32.55]] : [[.76, 30.86], [.7, 31.05], [.74, 31.18], [.94, 31.34], [1, 31.48], [.94, 31.64], [.72, 31.76], [.64, 31.9], [.62, 32.2], [.76, 32.32], [.78, 32.44], [.72, 32.55], [.5, 32.58]], k2, { soft: 40 });
    s.paint(GILT); s.lathe(far ? [[.6, 32.55], [.5, 33.1], [0, 34.1]] : [[.58, 32.56], [.6, 32.7], [.57, 32.92], [.44, 33.18], [.24, 33.4], [.16, 33.6], [.18, 33.76], [.3, 33.84], [.29, 33.94], [.12, 34.02], [.08, 34.16], [0, 34.2]], k2, { soft: 40 }); if (!far) { s.paint({ c: 0x8c8f8c, metal: .6, rough: .35 }); s.rod([0, 34.1, 0], [0, 35.7, 0], .045, near ? 6 : 3, .02); if (near) s.at(0, 35.72, 0, () => s.lathe([[0, -.06], [.06, 0], [0, .06]], 6, { soft: 80 })); }

    // ---- far away: the wedge, its bays as plain blocks
    if (far) {
      const w: Paint = { c: 0x4b8d76, s: GRID, win: [.5, .55, .5, .3], rough: .7, glow: .6 }; s.paint(TILES); for (const q of [-1, 1]) { const [a, b] = span(q, 0, long[q]); side(q, () => { s.paint(TILES); s.quad([a, 4.2, 0], [b, 4.2, 0], [b, 25.2, 0], [a, 25.2, 0]); s.paint({ ...copper(2), glow: .25 }); mould(s, q > 0 ? [[a, 0], [b, 0]] : [[a, 0], [b, 0]], 25.2, [[0, 0], [1, .9], [1, 1.2], [-.3, 1.4]], false); }); }
      for (const [q, u, h] of [[1, 4.1, 1.8], [1, 8.5, 1.6], [1, 12.7, 1.7], [-1, 3.9, 1.9], [-1, 7.7, 1.8], [-1, 14.6, 1.8]]) side(q, () => { const x = q * u, d = u === 3.9 ? .15 : 1, y0 = 4.2, y1 = d < 1 ? 25.2 : 22; s.paint(w); s.quad([x - h + .25, y0, d], [x + h - .25, y0, d], [x + h - .25, y1, d], [x - h + .25, y1, d], [0, 0, 2, d < 1 ? 6 : 5]); s.paint(copper(1)); s.quad([x - h, y0, 0], [x - h + .25, y0, d], [x - h + .25, y1, d], [x - h, y1, 0]); s.quad([x + h - .25, y0, d], [x + h, y0, 0], [x + h, y1, 0], [x + h - .25, y1, d]); s.quad([x - h + .25, y1, d], [x + h - .25, y1, d], [x + h, y1, 0], [x - h, y1, 0]); });
    }

    // ---- ground floor: black panels, big panes, doors; the awning runs round it all
    const front = (q: number) => side(q, () => { const L = long[q], k = q > 0 ? 5 : 7, w = (L - .2) / k, [a, b] = span(q, 0, L); s.paint(BLACK); const holes = Array.from({ length: k }, (_, i) => { const x = q * (.1 + w * (i + .5)), door = q > 0 ? i === 1 || i === 4 : i === 2 || i === 6; return hole(x, door ? .72 : w / 2 - .34, door ? -.02 : .78, 2.95, -1); });
      pierced(s, [[a, -1.6], [b, -1.6], [b, 4.2], [a, 4.2]], holes, .22, { c: 0x43372a, s: PANE, win: [.97, .97, .25], rough: .15, glow: 1 }, { lit: i => ({ win: [.97, .97, .25, .15 + .1 * i] }) }); if (!near) return;
      for (let i = 0; i < k; i++) { const x = q * (.1 + w * (i + .5)), door = q > 0 ? i === 1 || i === 4 : i === 2 || i === 6, h = door ? .72 : w / 2 - .34; s.paint({ ...BLACK, c: 0x33393a }); s.box(q * (.1 + w * i), -1.2, .05, .2, 5.4, .12, 'btu'); s.box(x, 2.32, -.15, h * 2, .07, .1, 'lrb'); if (door) { s.box(x, 0, -.16, .08, 2.32, .1, 'btu'); s.box(x, -.02, -.16, h * 2, .34, .08, 'lrbu'); s.paint({ c: 0xc9a24a, metal: .7, rough: .3 }); s.box(x + .12, .95, -.08, .03, .5, .04, 'b'); } else { for (const e of [-1, 1]) s.box(x + e * h / 3, .78, -.17, .05, 1.54, .07, 'btu'); s.box(x, .7, .06, h * 2 + .12, .08, .16, 'lrbu'); for (const e of [-1, 1]) { const c = x + e * h / 2, v = h / 2 - .1; s.box(c, .52, .03, v * 2, .05, .05, 'b'); s.box(c, .1, .03, v * 2, .05, .05, 'b'); s.box(c - v, .1, .03, .05, .47, .05, 'btu'); s.box(c + v, .1, .03, .05, .47, .05, 'btu'); } } } });
    if (!far) { front(1); front(-1); const tip = around.slice(1, -1); s.paint(BLACK); mould(s, tip, 0, [[0, -1.6], [0, 4.2]], false); if (near) { s.paint({ ...BLACK, c: 0x33393a }); mould(s, tip, 0, [[.0, .5], [.07, .52], [.07, .66], [0, .7]], false); mould(s, tip, 0, [[0, 2.5], [.07, 2.52], [.07, 2.66], [0, 2.7]], false); for (const a of [-1, 1]) s.at(0, 0, 0, () => s.at(0, .8, 1.3, () => { s.paint({ ...RED, c: 0x481518, rough: .5, glow: .1 }); s.box(0, 0, 0, .5, 1.6, .08, 'bu'); s.paint({ ...RED, c: 0x35100f, glow: .1 }); for (let i = 0; i < 9; i++) s.box(0, .12 + i * .16, .05, .38, .05, .03, 'b'); }), a * .36); } }
    else { s.paint(BLACK); mould(s, around, 0, [[0, -1.6], [0, 4.2]], false); }
    s.paint(RED); mould(s, around, 0, [[1.6, 2.62], [.05, 4.02]].reverse() as P2[], false); mould(s, around, 0, [[1.6, 2.62], [.05, 4.02]] as P2[], false); if (!far) { for (const y of [[2.34, 2.62], [2.62, 2.34]]) mould(s, around, 0, [[1.6, y[0]], [1.6, y[1]]], false); }
    if (near) { s.paint({ c: 0xc9a24a, rough: .6, glow: .3 }); mould(s, around, 0, [[1.605, 2.4], [1.615, 2.4], [1.615, 2.43], [1.605, 2.43]], false); s.paint(IRON); for (const q of [-1, 1]) { const E = put(q, long[q], 0), F = put(q, long[q], 1.6); s.paint(RED); s.sheet([E[0], 2.62, E[1]], [F[0], 2.62, F[1]], [F[0], 2.62, F[1]], [E[0], 4.02, E[1]]); s.paint(IRON); for (let u = 1.2; u < long[q]; u += 2.8) { const a = put(q, u, .02), b = put(q, u, 1.57); s.bar([a[0], 2.7, a[1]], [b[0], 2.6, b[1]], .035); } } }
    if (far) return void roofs();

    // ---- walls of pale tile with the top floor's windows, the cornice
    const pairs = (x: number, w: number) => [-1, 1].map(e => hole(x + e * w * .27, w * .2, sill(5), sill(5) + 1.95, -1)), bow = (x: number) => hole(x, 1.05, sill(5) - .2, sill(5) + .95, 0, near ? 8 : 3);
    const top: Record<number, [number, 'pair' | 'bow'][]> = { 1: [[4.1, 'pair'], [8.5, 'bow'], [12.7, 'pair']], [-1]: [[7.7, 'bow'], [14.6, 'bow']] };
    for (const q of [-1, 1]) side(q, () => {
      const [a, b] = span(q, .6, long[q]), y5 = sill(5);
      if (near) { s.paint(TILES); for (let i = 0; i < 142; i++) { const y = 4 + i * .15, m = y + .075, c = i % 2 * .6; let t = a; // courses .15 m high, open where the top windows are
        for (const [l, r] of [...top[q].map(([u, k]) => { const x = q * u, v = m < y5 - .3 || m > y5 + 2.35 ? 0 : k === 'pair' ? 1.36 : m < y5 + .95 ? 1.18 : Math.sqrt(Math.max(0, 1.18 ** 2 - (m - y5 - .95) ** 2)); return [x - v, x + v]; }).filter(e => e[1] > e[0]).sort((e, f) => e[0] - f[0]), [b, b]]) { /* uv three times too big: joints a third as wide */ s.quad([t, y, 0], [l, y, 0], [l, y + .15, 0], [t, y + .15, 0], [t * 3 + c, i * .45, l * 3 + c, i * .45 + .45]); t = r; } } }
      else { s.paint({ ...TILES, s: PLAIN }); s.quad([a, 4.1, 0], [b, 4.1, 0], [b, 25.3, 0], [a, 25.3, 0]); }
      top[q].forEach(([u, k], i) => { const x = q * u, glass: Paint = { c: 0x39444a, s: PANE, win: [.96, .96, .5, rnd(i + q * 5, 4)], rough: .12, glow: .6 }; s.paint(copper(1, i + 20)); s.at(0, 0, near ? .02 : -.06, () => k === 'pair' ? pierced(s, [[x - 1.37, y5 - .32], [x + 1.37, y5 - .32], [x + 1.37, y5 + 2.36], [x - 1.37, y5 + 2.36]], pairs(x, 2.5), .22, glass) : pierced(s, hole(x, 1.2, y5 - .32, y5 + .95, 0, near ? 8 : 3), [bow(x)], .22, glass)); });
      for (const [u, k] of top[q]) { const x = q * u, y = sill(5); s.paint(copper(1, u)); if (k === 'pair') { const w = 1.36; for (const e of [-1, 1]) { s.box(x + e * w, y - .3, .06, .2, 2.5, .16, 'b'); if (near) s.bar([x + e * w, y + 2.1, .06], [x + e * (w - .34), y + 2.36, .06], .2, .16, [0, 0, 1], true); } s.box(x, y + 2.24, .06, w * 1.6, .2, .16, 'b'); s.box(x, y - .3, .06, .18, 2.6, .12, 'b'); s.box(x, y - .3, .08, w * 2 + .3, .16, .22, 'b'); } else { const N = near ? 14 : 6, p = (i: number, r: number): P2 => [x - Math.cos(i / N * Math.PI) * r, y + .95 + Math.sin(i / N * Math.PI) * r]; for (let i = 0; i < N; i++) { const A = p(i, 1.05), B = p(i + 1, 1.05), C = p(i + 1, 1.3), E = p(i, 1.3); s.quad([A[0], A[1], .12], [B[0], B[1], .12], [C[0], C[1], .12], [E[0], E[1], .12].slice() as V); s.quad([E[0], E[1], .12], [C[0], C[1], .12], [C[0], C[1], 0], [E[0], E[1], 0]); s.quad([B[0], B[1], .12], [A[0], A[1], .12], [A[0], A[1], -.1], [B[0], B[1], -.1]); } for (const e of [-1, 1]) s.box(x + e * 1.175, y - .3, .04, .25, 1.25, .16, 'bt'); }
        if (near) { s.paint(WOOD); if (k === 'bow') { for (const e of [-.38, .38]) s.box(x + e, y - .2, -.16, .08, 2.05, .1, 'btu'); s.box(x, y + .72, -.16, 2.1, .08, .1, 'lrb'); for (const e of [-1, 1]) s.box(x + e * 1.01, y - .2, -.15, .08, 1.15, .12, 'btu'); } else for (const e of [-1, 1]) { const c = x + e * 2.5 * .27, h = .5; for (const g of [-1, 1]) s.box(c + g * (h - .04), y, -.15, .08, 1.95, .12, 'btu'); s.box(c, y + .95, -.15, h * 2, .07, .1, 'lrb'); s.box(c, y, -.15, h * 2, .1, .1, 'lrbu'); s.box(c, y + 1.87, -.15, h * 2, .08, .1, 'lrbt'); } } }
      const path: P2[] = q > 0 ? [[a, 0], [b, 0], [b, -1.2]] : [[a, -1.2], [a, 0], [b, 0]]; s.paint({ ...copper(2, 11), glow: .2 }); mould(s, path, 25.05, near ? [[0, 0], [.06, .02], [.07, .26], [.16, .34], [.2, .5], [.42, .62], [.5, .78], [.84, .92], [.98, 1.06], [1.02, 1.34], [.94, 1.42], [.92, 1.5], [.2, 1.6], [-.35, 1.62]] : [[0, 0], [.2, .5], [.9, .95], [1, 1.4], [-.35, 1.62]], false);
      if (near) { s.paint(copper(0, 4)); for (let x = a + 1.4; x < b - .1; x += .42) s.box(x, 25.33, .13, .16, .2, .14, 'bu'); s.paint({ c: 0xb79d8f, rough: .8 }); const x = q > 0 ? b - .35 : b - 1.28; s.rod([x, 4.1, .12], [x, 25, .12], .075, 6); if (q > 0) s.box(x, 24.7, .16, .3, .5, .28, ''); s.paint(IRON); for (let i = 0; i < 6; i++) { const u = q * (3 + i * 2.05), z = i % 2 ? .5 : .8; if (Math.abs(u) > long[q] - .5) break; s.bar([u, 4.02, .1], [u, 4.1, z], .03); s.at(u, 4.16, z, () => s.box(0, -.07, 0, .2, .17, .15, ''), 0, 1, -.7); } }
      // dormers behind the cornice, one over each bay
      for (const u of q > 0 ? [4.1, 8.5, 12.7] : [3.9, 7.7, 14.6]) s.at(q * u, 26.5, -.55, () => { s.paint(copper(1, u * 3)); s.box(0, 0, -.6, 1.8, 1.25, 1.7, 'bu'); s.paint(copper(2, u)); s.box(0, 1.2, -.55, 2.25, .16, 2, ''); if (near) { s.box(0, 1.08, -.58, 2, .13, 1.86, 't'); s.box(0, 1.36, -.7, 1.45, .24, 1.3, 'u'); s.box(0, 1.58, -.7, 1.7, .1, 1.5, ''); for (const e of [-1, 1]) s.box(e * .72, .1, .28, .2, 1, .08, 'b'); } s.at(0, .46, .47, () => sash(s, 1, .58, u * 9 | 0)); });
    });
    // ---- copper: tower, bays
    const tower: Plan = { runs: [arc(R, 0, -122 * D, 126 * D, [-80 * D, -26.75 * D, 26.75 * D, 80 * D], .9)], ring: pr => s.lathe(pr.map(p => [R + p[0], p[1]] as P2), near ? 40 : 14, { a0: -124 * D, a1: 128 * D, soft: 32 }) }; copperwork(s, tower, 6, 100, false, true);
    const round = (w: number, d: number): Plan => { const r = (w * w / 4 + d * d) / 2 / d, z = d - r, A = Math.acos(-z / r); return { runs: [arc(r, z, -A, A, [-29 * D, 29 * D], .86)], ring: pr => s.at(0, 0, z, () => s.lathe(pr.map(p => [r + p[0], p[1]] as P2), near ? 18 : 7, { a0: -A - .06, a1: A + .06, soft: 32 })) }; };
    const square = (w: number, d: number): Plan => { const h = w / 2, p: P2[] = [[-h, 0], [-h + .22, d], [h - .22, d], [h, 0]]; return { runs: [line(p[0], p[1], [[.03, .5]]), line(p[1], p[2], [[-w * .2, .92], [w * .2, .92]]), line(p[2], p[3], [[-.03, .5]])], ring: pr => mould(s, p, 0, pr, false) }; };
    side(1, () => { s.at(4.1, 0, 0, () => copperwork(s, square(3.6, 1), 5, 300, true)); s.at(8.5, 0, 0, () => copperwork(s, round(3.2, 1), 5, 500, true, true)); s.at(12.7, 0, 0, () => copperwork(s, square(3.4, 1), 5, 700, true)); });
    side(-1, () => { s.at(-7.7, 0, 0, () => copperwork(s, round(3.6, 1), 5, 900, true, true)); s.at(-14.6, 0, 0, () => copperwork(s, round(3.6, 1), 5, 1100, true, true)); const p: P2[] = [[-5.95, .12], [-1.75, .12]]; copperwork(s, { runs: [line(p[0], p[1], [[-.75, .92], [.95, .92]])], ring: pr => mould(s, p, 0, pr.map(e => [Math.max(e[0], -.24), e[1]] as P2), false) }, 6, 1300, false); s.paint(copper(1, 2)); s.box(-3.85, 4.12, .02, 4.2, 20.95, .1, 'bfu'); escape_(); });

    /** The iron fire escape on Columbus Avenue, with a caged ladder over the cornice. */
    function escape_() {
      const x0 = -7.1, x1 = -1.9, z0 = .3, z1 = 1.45; for (let i = 0; i < 6; i++) { const y = sill(i) - .12; s.paint(IRON); if (near) { for (let k = 0; k < 10; k++) s.box((x0 + x1) / 2, y, z0 + (z1 - z0) * (k + .5) / 10, x1 - x0, .05, .07, 'lr'); for (const x of [x0, x0 + 1.75, x0 + 3.5, x1]) s.box(x, y - .06, (z0 + z1) / 2, .06, .1, z1 - z0, ''); } else s.box((x0 + x1) / 2, y, (z0 + z1) / 2, x1 - x0, .07, z1 - z0, ''); if (!near) { s.box((x0 + x1) / 2, y + .95, z1, x1 - x0, .06, .05, ''); if (i < 5) s.bar([-5.9, y, 1], [-3.6, y + FLOOR, 1], .3, .1); continue; }
        for (const h of [.5, 1]) { s.box((x0 + x1) / 2, y + h, z1, x1 - x0, .045, .045, ''); for (const x of [x0, x1]) s.box(x, y + h, (z0 + z1) / 2, .045, .045, z1 - z0, ''); } for (let x = x0; x < x1 + .01; x += (x1 - x0) / 20) s.box(x, y, z1, .025, 1, .025, 'tu'); for (const x of [x0, x1]) for (let k = 1; k < 5; k++) s.box(x, y, z0 + (z1 - z0) * k / 5, .025, 1, .025, 'tu'); for (const x of [x0 + .5, x1 - .15]) s.bar([x, y - .95, .1], [x, y, z1 - .1], .06, .09);
        if (i < 5) for (const e of [0, .5]) s.bar([-5.9, y, .75 + e], [-3.6, y + FLOOR, .75 + e], .05, .12); if (i < 5) for (let k = 1; k < 13; k++) s.box(-5.9 + 2.3 * k / 13, y + FLOOR * k / 13, 1, .13, .03, .5, 'lrb'); }
      if (!near) return; s.paint(IRON); for (const e of [-.22, .22]) s.rod([-3.1 + e, sill(5) - .1, 1.25], [-3.1 + e, 28.3, 1.25], .03, 4); for (let y = sill(5) + .2; y < 28.2; y += .32) s.box(-3.1, y, 1.25, .44, .03, .03, 'lr'); const h = Array.from({ length: 9 }, (_, k) => [-3.1 + Math.cos(k / 8 * Math.PI) * .38, 1.25 + Math.sin(k / 8 * Math.PI) * .72] as P2); for (let y = 25; y < 28.4; y += .8) for (let k = 0; k < 8; k++) s.bar([h[k][0], y, h[k][1]], [h[k + 1][0], y, h[k + 1][1]], .035); for (const k of [2, 4, 6]) s.bar([h[k][0], 25, h[k][1]], [h[k][0], 28.2, h[k][1]], .025);
    }
    roofs();
    /** Sloping attic behind the cornice, flat roof, the house on it, the plain wall at the back. */
    function roofs() {
      const a = inset(.3), b = inset(1.3); s.paint({ c: 0x55625c, rough: .9 }); for (const i of [0, 2]) s.quad([a[i][0], 26.6, a[i][1]], [a[i + 1][0], 26.6, a[i + 1][1]], [b[i + 1][0], ATTIC, b[i + 1][1]], [b[i][0], ATTIC, b[i][1]]); s.paint({ c: 0x8f8b82, rough: .95 }); s.flat([b[0], b[1], b[2], b[3]], ATTIC); const w0 = put(1, long[1], 0), w1 = put(-1, long[-1], 0); s.paint({ ...TILES, c: 0xc9c3b6, glow: .05 }); s.quad([w0[0], -1.5, w0[1]], [w1[0], -1.5, w1[1]], [w1[0], 26.6, w1[1]], [w0[0], 26.6, w0[1]]); s.quad([a[3][0], 26.6, a[3][1]], [a[0][0], 26.6, a[0][1]], [b[0][0], ATTIC, b[0][1]], [b[3][0], ATTIC, b[3][1]]);
      s.paint(PLASTER); s.box(1.3, ATTIC, -13, 4.6, 3.7, 4.4); if (far) return; s.box(.3, ATTIC, -8.6, 2.6, 2.2, 3.4); s.paint({ c: 0x7c7f7d, rough: .7, metal: .2 }); s.box(-4.6, ATTIC, -14.2, 1.6, 1.1, 1.3); s.box(-4.2, ATTIC, -11, .8, .8, .8);
    }
    for (const q of [-1, 1]) s.fence(put(q, .4, -.4), put(q, long[q] - .4, -.4), .5, .55); s.solid(0, 0, 1.28); s.solid(-.1, -4.6, 2.6); s.solid(-.1, -8.8, 4); s.solid(-.8, -12.4, 4);
  }
};
