/** Every other deck: freeways, ramps, overpasses, foot bridges, and the lines a scooter may not cross. World coordinates; runs in the worker.
 *  A deck is a string of cross sections at every height sample and every bend, so its top is exactly where graph.deck() puts the wheels. */
import { Shape, PAINT, unit, type P3, type Part, type Colour } from './shape'; import { level, type Way } from './chain';
export interface Sect { x: number; z: number; y: number; rx: number; rz: number; s: number; gl: number; gr: number }
export interface Extra { c_e: number[]; c_s: number[]; c_o: number[]; c_g: number[]; c_r: number[]; c_n: number[]; f_n: number[]; f_p: number[]; f_y: number[]; f_g: number[]; f_w: number[]; f_k: number[]; ids: number[]; /** Ends of tunnels, see pipeline/x_bridges.py. */ mouth?: ArrayLike<number> }
/** Lines nobody rides through: x0 z0 x1 z1, height of the deck at both ends, how far down the wall reaches. */ export const RAIL = 7; /** x z radius bottom top */ export const POST = 5;
const SLAB = 4.2, CELL = 2048, C = PAINT.concrete, OLD = PAINT.old, PALE = PAINT.pale, rnd = (a: number, b = 0) => { let h = Math.imul(a ^ b * 7919, 2654435761); h = Math.imul(h ^ h >>> 15, 2246822519); return ((h ^ h >>> 13) >>> 0) / 4294967296; };
const at = (q: Sect, v: number, dy = 0): P3 => [q.x + q.rx * v, q.y + dy, q.z + q.rz * v], lerp = (a: number, b: number, f: number) => a + (b - a) * f;
const g01 = (a: Float32Array | undefined, f: number) => { if (!a) return -3; const t = Math.min(Math.max(f, 0), 1) * (a.length - 1), k = Math.min(t | 0, a.length - 2); return a[k] + (a[k + 1] - a[k]) * (t - k); };
const motor = (w: Way) => w.cls.startsWith('motorway') || w.cls === 'trunk' || w.cls === 'busway' || w.walk < .8, RANK: Record<string, number> = { motorway: 6, trunk: 5, primary: 4, secondary: 3, tertiary: 2, motorway_link: 1 };
/** Piers with a railing: height of the deck, the line of the railing (x, z), a hand's width inside the edge. Pier 14, from the promenade round its head and back. */
const PIERS: { y: number; p: [number, number][] }[] = [{ y: 3.14, p: [[4058.8, -2599.6], [4214.35, -2714.5], [4217.7, -2714.3], [4219.8, -2715.5], [4221.2, -2717.7], [4221.3, -2719.6], [4219.85, -2722.6], [4217.2, -2723.7], [4214.5, -2723.1], [4212.8, -2721.6], [4211.45, -2718.1], [4059.8, -2606.4]] }];
/** Cross sections of a way; t0, t1: directions to share with the neighbours at its ends. */
export function sections(w: Way, t0: readonly number[] | null, t1: readonly number[] | null): Sect[] {
  const n = w.ys.length - 1, ss = [...w.at]; for (let k = 0; k <= n; k++) { const s = k / n * w.len; if (!ss.some(q => Math.abs(q - s) < .35)) ss.push(s); } ss.sort((a, b) => a - b); const out: Sect[] = []; let k = 0; const m = w.at.length, dir = (j: number) => { const x = w.pts[j * 2 + 2] - w.pts[j * 2], z = w.pts[j * 2 + 3] - w.pts[j * 2 + 1], l = Math.hypot(x, z) || 1; return [x / l, z / l]; };
  for (const s of ss) {
    while (k < m - 2 && w.at[k + 1] <= s + 1e-4) k++; const d = dir(k), e = s - w.at[k]; let a = d, b = d; if (e < 1e-3 && k > 0) a = dir(k - 1); if (s < 1e-3 && t0) a = t0 as number[]; if (s > w.len - 1e-3 && t1) b = t1 as number[];
    let x = a[0] + b[0], z = a[1] + b[1]; const l = Math.hypot(x, z) || 1; x /= l; z /= l; const c = 1 / Math.max(.7, x * d[0] + z * d[1]); out.push({ x: w.pts[k * 2] + d[0] * e, z: w.pts[k * 2 + 1] + d[1] * e, y: level(w, s), rx: -z * c, rz: x * c, s, gl: g01(w.gl, s / w.len), gr: g01(w.gr, s / w.len) });
  }
  return out;
}
const between = (S: Sect[], s: number): Sect => { let k = 0; while (k < S.length - 2 && S[k + 1].s < s) k++; const a = S[k], b = S[k + 1], f = Math.min(1, Math.max(0, (s - a.s) / (b.s - a.s || 1))); return { x: lerp(a.x, b.x, f), z: lerp(a.z, b.z, f), y: lerp(a.y, b.y, f), rx: lerp(a.rx, b.rx, f), rz: lerp(a.rz, b.rz, f), s, gl: lerp(a.gl, b.gl, f), gr: lerp(a.gr, b.gr, f) }; };
export function roads(ways: Way[], x: Extra, o: { lift: number; pave: number; bay: Set<number>; sky: Set<number> }) {
  const D = ways.map(w => ({ w, S: [] as Sect[], e0: [0, 0] as number[], e1: [0, 0] as number[], j0: false, j1: false, m: motor(w), rank: (RANK[w.cls] ?? 0) * 1e5 - w.id })), byNode = new Map<number, { d: typeof D[0]; end: 0 | 1 }[]>();
  for (const d of D) { const p = d.w.pts, n = p.length, u = (a: number, b: number) => { const l = Math.hypot(a, b) || 1; return [a / l, b / l]; }; d.e0 = u(p[2] - p[0], p[3] - p[1]); d.e1 = u(p[n - 2] - p[n - 4], p[n - 1] - p[n - 3]); for (const [k, e] of [[d.w.a, 0], [d.w.b, 1]] as const) { let l = byNode.get(k); if (!l) byNode.set(k, l = []); l.push({ d, end: e }); } }
  for (const d of D) {
    const t: (number[] | null)[] = [null, null]; for (const e of [0, 1] as const) { const me = e ? d.e1 : d.e0; let best = .82; for (const q of byNode.get(e ? d.w.b : d.w.a)!) { if (q.d === d) continue; if (e) d.j1 = true; else d.j0 = true; const o = q.end ? q.d.e1 : q.d.e0, sg = q.end === e ? -1 : 1, c = (o[0] * me[0] + o[1] * me[1]) * sg; if (c > best) { best = c; t[e] = [o[0] * sg, o[1] * sg]; } } } d.S = sections(d.w, t[0], t[1]);
  }
  // which strips lie next to or on each other
  const grid = new Map<number, number[]>(), key = (i: number, j: number) => (i + 2048) * 4096 + j + 2048; D.forEach((d, k) => { for (let q = 0; q < d.S.length - 1; q++) { const a = d.S[q], b = d.S[q + 1], r = Math.max(d.w.wl, d.w.wr) + 1; for (let i = Math.floor((Math.min(a.x, b.x) - r) / 16); i <= Math.floor((Math.max(a.x, b.x) + r) / 16); i++) for (let j = Math.floor((Math.min(a.z, b.z) - r) / 16); j <= Math.floor((Math.max(a.z, b.z) + r) / 16); j++) { const c = key(i, j); let l = grid.get(c); if (!l) grid.set(c, l = []); l.push(k * 4096 + q); } } });
  const covered = (p: P3, me: number, dy: number, pad: number, higher = false) => { const l = grid.get(key(Math.floor(p[0] / 16), Math.floor(p[2] / 16))); if (l) for (const c of l) { const k = Math.floor(c / 4096), q = c % 4096; if (k === me) continue; const d = D[k]; if (higher && d.rank < D[me].rank) continue; const a = d.S[q], b = d.S[q + 1], ux = b.x - a.x, uz = b.z - a.z, L = ux * ux + uz * uz || 1, t = ((p[0] - a.x) * ux + (p[2] - a.z) * uz) / L; if (t < -.002 || t > 1.002) continue; const v = ((p[2] - a.z) * ux - (p[0] - a.x) * uz) / Math.sqrt(L); if (v > d.w.wr + pad || -v > d.w.wl + pad) continue; const o = D[me].w, kin = dy > .5 && (d.w.a === o.a || d.w.a === o.b || d.w.b === o.a || d.w.b === o.b); if (Math.abs(lerp(a.y, b.y, t) - p[1]) < (kin ? 2.6 : dy)) return true; } return false; };
  const doors = new Map<number, number[][]>(); for (const w of ways) for (let q = 0, l = w.doors ?? []; q < l.length; q += 6) { const v = l.slice(q, q + 6), r = v[4] + 1; for (let i = Math.floor((Math.min(v[0], v[2]) - r) / 16); i <= Math.floor((Math.max(v[0], v[2]) + r) / 16); i++) for (let j = Math.floor((Math.min(v[1], v[3]) - r) / 16); j <= Math.floor((Math.max(v[1], v[3]) + r) / 16); j++) { const c = key(i, j), m = doors.get(c); m ? m.push(v) : doors.set(c, [v]); } }
  /** Does a street of the ground come up to the deck here? */ const mouth = (p: P3) => !!doors.get(key(Math.floor(p[0] / 16), Math.floor(p[2] / 16)))?.some(v => { const x = v[2] - v[0], z = v[3] - v[1], L = Math.hypot(x, z) || 1, t = ((p[0] - v[0]) * x + (p[2] - v[1]) * z) / L; return t > .5 && t < L && Math.abs((p[2] - v[1]) * x - (p[0] - v[0]) * z) / L < v[4] && Math.abs(p[1] - v[5]) < 1; });
  const cells = new Map<number, { road: Shape; con: Shape; net: Shape }>(), cell = (px: number, pz: number) => { const i = Math.floor(px / CELL), j = Math.floor(pz / CELL), k = key(i, j); let c = cells.get(k); if (!c) { const p: P3 = [(i + .5) * CELL, 0, (j + .5) * CELL]; cells.set(k, c = { road: new Shape(p, 4), con: new Shape(p), net: new Shape(p, 4) }); } return c; }, rails: number[] = [], posts: number[] = [];
  const q4 = (sh: Shape, a: Sect, b: Sect, v0: number, y0: number, v1: number, y1: number, xs?: any) => sh.quad(at(a, v0, y0), at(a, v1, y1), at(b, v1, y1), at(b, v0, y0), xs), side = (sh: Shape, a: Sect, b: Sect, g: number, E: number, p: readonly (readonly [number, number])[], tint: (k: number) => void) => { for (let k = 0; k < p.length - 1; k++) { tint(k); const [v0, y0] = p[k], [v1, y1] = p[k + 1]; g > 0 ? q4(sh, a, b, E + v0, y0, E + v1, y1) : q4(sh, a, b, -E - v1, y1, -E - v0, y0); } };
  const skew = (w: Way) => (w.wr - w.wl) / 2, deep = (d: typeof D[0]) => o.sky.has(d.w.id) ? 4.6 : d.w.len < 45 && !(d.j0 && d.j1) ? 1.15 : d.m ? 1.75 : 1.3;
  D.forEach((d, k) => {
    const { w, S } = d, bay = o.bay.has(w.id), sky = o.sky.has(w.id), W = w.wl + w.wr, two = !w.oneway, lanes = Math.max(1, Math.min(15, w.lanes || Math.round(W / 3.6))), code = lanes + (two ? 128 : 16) + (d.m && !bay ? 0 : 64), base: Colour = sky ? PAINT.white : bay ? PAINT.silver : rnd(w.id) < .3 ? OLD : rnd(w.id) > .75 ? PALE : C, sag = deep(d);
    const drop = S.map(q => [-w.wl + .3, 0, w.wr - .3].some(v => covered(at(q, v), k, .3, 0, true)) ? -.012 : 0), low = S.map(q => !bay && Math.min(q.y - q.gl, q.y - q.gr) < 2.3), tall = S.map(q => Math.max(q.y - q.gl, q.y - q.gr) > 4.6), fill = S.slice(1).map((q, i) => !tall[i] && !tall[i + 1] && (low[i] && low[i + 1] || (low[i] || low[i + 1]) && q.s - S[i].s > 7));      // fill: solid down to the ground between two sections, not across a street that runs under, be it only on one side
    for (let i = 0; i < S.length - 1; i++) {
      const a = S[i], b = S[i + 1], c = cell((a.x + b.x) / 2, (a.z + b.z) / 2); c.road.tint([255, 255, 255]); q4(c.road, { ...a, y: a.y + drop[i] }, { ...b, y: b.y + drop[i + 1] }, -w.wl, 0, w.wr, 0, [[0, a.s, W, code], [W, a.s, W, code], [W, b.s, W, code], [0, b.s, W, code]]);
      if (bay) { c.con.tint(PAINT.silver2, .3); q4(c.con, a, b, w.wr + .4, -.5, -w.wl - .4, -.5); continue; }
      if (fill[i]) continue;                                     // box girder under the slab
      c.con.tint(base, .4); const l = w.wl, r = w.wr, h = sag, i1 = Math.min(1.5, W * .16), i2 = i1 + (sky ? 3 : .75); if (W < 5) { q4(c.con, a, b, r + .1, -.5, -l - .1, -.5); continue; }
      q4(c.con, a, b, r + .1, -.5, r - i1, -.62); c.con.tint(base, .55); q4(c.con, a, b, r - i1, -.62, r - i2, -.5 - h); c.con.tint(OLD, .42); q4(c.con, a, b, r - i2, -.5 - h, -l + i2, -.5 - h); c.con.tint(base, .55); q4(c.con, a, b, -l + i2, -.5 - h, -l + i1, -.62); c.con.tint(base, .4); q4(c.con, a, b, -l + i1, -.62, -l - .1, -.5);
    }
    // a wall across, where the box girder meets the filled ramp, and at open ends
    const cross = (q: Sect, f: number) => { const c = cell(q.x, q.z).con, A = at(q, -w.wl - .4, -.3), B = at(q, w.wr + .4, -.3), g0 = Math.min(q.gl, A[1]) - .6, g1 = Math.min(q.gr, B[1]) - .6; c.tint(OLD, .5); const n: P3[] = [[A[0], g0, A[2]], [B[0], g1, B[2]], B, A]; c.fan(f > 0 ? n.reverse() : n); };
    if (!bay) { for (let i = 1; i < S.length - 1; i++) { const p = fill[i - 1], n = fill[i]; if (p !== n) cross(S[i], p ? 1 : -1); } if (!d.j0 && !fill[0]) cross(S[0], 1); if (!d.j1 && !fill[S.length - 2]) cross(S[S.length - 1], -1); }
    // where a street goes on, the deck reaches out over its first metres, a hand below it: the land of the tiles cannot hold the edge beside a wall
    if (!bay && w.slab) for (const e of [0, 1]) if (!Number.isNaN(w.slab[e])) {
      const q = S[e ? S.length - 1 : 0], n = S[e ? S.length - 2 : 1], l = Math.hypot(q.x - n.x, q.z - n.z) || 1, u: Sect = { ...q, x: q.x + (q.x - n.x) / l * SLAB, z: q.z + (q.z - n.z) / l * SLAB, y: w.slab[e] - .06, s: e ? q.s + SLAB : q.s - SLAB }, m = e ? { ...q, y: q.y - .012 } : u, o2 = e ? u : { ...q, y: q.y - .012 }, c = cell(q.x, q.z);
      c.road.tint([255, 255, 255]); q4(c.road, m, o2, -w.wl, 0, w.wr, 0, [[0, m.s, W, code], [W, m.s, W, code], [W, o2.s, W, code], [0, o2.s, W, code]]); c.con.tint(OLD, .6); for (const g of [-1, 1]) side(c.con, m, o2, g, g > 0 ? w.wr : w.wl, [[0, 0], [0, -2.6]], () => c.con.tint(OLD, .6));
    }
    // the land beside a freeway falls away behind such an end as well: a wing wall on each side, back into the bank, or the wall across hangs there like a sheet of paper
    if (!bay && !sky && d.m) for (const [q, n, open] of [[S[0], S[1], !d.j0], [S[S.length - 1], S[S.length - 2], !d.j1]] as const) if (open) for (const g of [-1, 1]) {
      const v = g * ((g > 0 ? w.wr : w.wl) + .4), A = at(q, v), drop = A[1] - (g > 0 ? q.gr : q.gl); if (drop < .5 || drop > 5) continue; const l = Math.hypot(q.x - n.x, q.z - n.z) || 1, L = Math.min(7, 1.5 + drop * 2), up = Math.max(-.08, Math.min(.08, (q.y - n.y) / l)), B: P3 = [A[0] + (q.x - n.x) / l * L, A[1] + up * L, A[2] + (q.z - n.z) / l * L]; if (mouth(B) || covered(B, k, .8, .3)) continue;
      const c = cell(q.x, q.z).con, r: P3 = [-(B[2] - A[2]) / L * .16, 0, (B[0] - A[0]) / L * .16], h = (drop + 1.4) / 2, m: P3 = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2 + .5 - h, (A[2] + B[2]) / 2]; c.tint(base, .78).box(m, [(B[0] - A[0]) / 2, (B[1] - A[1]) / 2, (B[2] - A[2]) / 2], [0, h, 0], r, 'v'); rails.push(A[0], A[2], B[0], B[2], A[1], B[1], drop + .8);
    }
    // edges: where no other road lies beside, there is a barrier
    const base3: Sect[] = []; for (let i = 0; i < S.length - 1; i++) { const n = Math.max(1, Math.ceil((S[i + 1].s - S[i].s) / 3)); for (let j = 0; j < n; j++) base3.push(j ? between(S, lerp(S[i].s, S[i + 1].s, j / n)) : S[i]); } base3.push(S[S.length - 1]);
    for (const g of [-1, 1]) {
      const E = g > 0 ? w.wr : w.wl, pave = d.m ? 0 : Math.min(w.walk, o.pave), out = d.m ? .2 : pave + .15, ok = (q: Sect) => !covered(at(q, g * (E + out)), k, .8, d.m ? .2 : .3) && !mouth(at(q, g * (E + out))), fine: Sect[] = [], free: boolean[] = []; let i = 0;
      for (const q of base3) { const f = ok(q); if (fine.length && f !== free[free.length - 1]) { let a = fine[fine.length - 1].s, b = q.s; for (let n = 0; n < 5; n++) { const m = (a + b) / 2; if (ok(between(S, m)) === f) b = m; else a = m; } fine.push(between(S, f ? b : a)); free.push(true); } fine.push(q); free.push(f); }      // the very place where the other road begins
      while (i < fine.length - 1) {
        if (!(free[i] && free[i + 1])) { const a = fine[i], b = fine[i + 1], c = cell(a.x, a.z).con; side(c, a, b, g, E, [[0, -.02], [0, -.5], [-1.5, -.6]], j => c.tint(base, j ? .4 : .8)); i++; continue; } let j = i + 1; while (j < fine.length - 1 && free[j + 1] && !S.includes(fine[j])) j++;
        const a = fine[i], b = fine[j], c = cell((a.x + b.x) / 2, (a.z + b.z) / 2).con, wallA = a.y - (g > 0 ? a.gr : a.gl), wallB = b.y - (g > 0 ? b.gr : b.gl), filled = fill[Math.max(0, S.findIndex(q => q.s > a.s + .01) - 1)];
        if (d.m) side(c, a, b, g, E, bay ? [[0, 0], [.08, .5], [.1, .92], [.3, .92], [.34, -.55]] : [[0, 0], [.06, .09], [.2, .34], [.25, .88], [.42, .88], [.44, -.5]], n => c.tint(n < 2 ? OLD : base, n < 2 ? .8 : n === 3 ? 1 : .92));
        else {
          const L = o.lift; side(c, a, b, g, E, [[0, -.02], [.02, L], [.16, L]], () => c.tint(PALE, .9)); side(c, a, b, g, E, [[.16, L], [pave, L]], () => c.tint(C, .95)); side(c, a, b, g, E, [[pave, L], [pave, L + .62], [pave + .28, L + .62], [pave + .28, -.55]], n => c.tint(n === 1 ? PALE : base, n ? 1 : .88));
          for (const h of [.86, 1.1]) c.tint(PAINT.silver2, .9).beam(at(a, g * (E + pave + .14), L + h), at(b, g * (E + pave + .14), L + h), .07, .07); c.beam(at(a, g * (E + pave + .14), L + .6), at(a, g * (E + pave + .14), L + 1.1), .08, .08, [a.rx, 0, a.rz]);
        }
        const X = d.m ? .44 : pave + .28; if (filled) { const v = g * (E + X), A = at(a, v, -.5), B = at(b, v, -.5), A0: P3 = [A[0], Math.min(A[1], a.y - wallA) - .7, A[2]], B0: P3 = [B[0], Math.min(B[1], b.y - wallB) - .7, B[2]]; c.tint(base, .8); g > 0 ? c.quad(A, A0, B0, B) : c.quad(B, B0, A0, A); }
        else side(c, a, b, g, E, [[X, -.5], [-.1, -.56]], () => c.tint(base, .42));
        const v = g * (E + (d.m ? .05 : pave)), P = at(a, v), Q = at(b, v); rails.push(P[0], P[2], Q[0], Q[2], P[1], Q[1], filled ? Math.max(wallA, wallB) + 1 : 1.4); i = j;
      }
      if (!d.m && o.pave > 1.7) for (let i = 0; i < fine.length - 1; i++) if (!(free[i] && free[i + 1])) { const a = fine[i], b = fine[i + 1]; side(cell(a.x, a.z).con, a, b, g, E, [[0, 0], [Math.min(.6, pave), .005]], () => cell(a.x, a.z).con.tint(OLD, .9)); }
    }
    // where this strip is wider than what follows it, a barrier stands across the piece that leads nowhere
    for (const e of [0, 1]) if (e ? d.j1 : d.j0) {
      const q = S[e ? S.length - 1 : 0], n = S[e ? S.length - 2 : 1], l = Math.hypot(q.x - n.x, q.z - n.z) || 1, fx = (q.x - n.x) / l, fz = (q.z - n.z) / l, N = Math.ceil(W / .4); let from = NaN; for (let i = 0; i <= N + 1; i++) {
        const v = -w.wl + W * i / N, p = at(q, v), open = i <= N && q.y - lerp(q.gl, q.gr, i / N) > 1 && !covered([p[0] + fx * 1.1, p[1], p[2] + fz * 1.1], k, 1.2, .35) && !mouth([p[0] + fx * 1.1, p[1], p[2] + fz * 1.1]); if (open && Number.isNaN(from)) from = v; if (open || Number.isNaN(from)) continue;
        const v0 = from - .45, v1 = v - W / N + .45; from = NaN; if (v1 - v0 < 1.4) continue; const A = at(q, v0), B = at(q, v1), c = cell(q.x, q.z).con; rails.push(A[0], A[2], B[0], B[2], A[1], B[1], 1.4); const m: P3 = [(A[0] + B[0]) / 2 + fx * .2, q.y + .2, (A[2] + B[2]) / 2 + fz * .2]; c.tint(base, .95).box(m, [(B[0] - A[0]) / 2, 0, (B[2] - A[2]) / 2], [0, .68, 0], [-(B[2] - A[2]) / (v1 - v0) * .2, 0, (B[0] - A[0]) / (v1 - v0) * .2], 'v');
      }
    }
  });
  // ---- portals of tunnels: walls, a lid, and the dark behind; shallow, else the hill shows inside
  const M = x.mouth ?? []; for (let k = 0; k + 5 < M.length; k += 6) {
    const px = M[k] / 100, pz = M[k + 1] / 100, ux = M[k + 2] / 1000, uz = M[k + 3] / 1000, w = M[k + 4] / 100 + .9, y = M[k + 5] / 100, c = cell(px, pz).con, p = (s: number, v: number, h: number): P3 => [px + ux * s - uz * v, y + h, pz + uz * s + ux * v], H = 5.6, L = 5.5, ax = (l: number): P3 => [ux * l, 0, uz * l], rt = (l: number): P3 => [-uz * l, 0, ux * l];
    c.tint(PAINT.black, .12).quad(p(1.4, -w, -.5), p(1.4, w, -.5), p(1.4, w, H), p(1.4, -w, H)); c.quad(p(1.4, w, -.5), p(1.4, -w, -.5), p(1.4, -w, H), p(1.4, w, H));
    for (const g of [-1, 1]) c.tint(PAINT.concrete, .85).box(p(L - .4, g * (w + .45), H / 2 - .6), ax(L), [0, H / 2 + .6, 0], rt(.45)); c.tint(PALE, .95).box(p(L - .8, 0, H + .75), ax(L + .4), [0, .75, 0], rt(w + 1.3));
  }
  // ---- columns
  const index = new Map(D.map((d, k) => [d.w.id, k])), ring = (p: P3, r: readonly number[], a: number, b: number, n = 12) => { const o: [number, number][] = []; for (let k = 0; k < n; k++) { const t = (k + .5) / n * Math.PI * 2, c = Math.cos(t) * a, s = Math.sin(t) * b; o.push([p[0] + r[0] * c + r[1] * s, p[2] + r[1] * c - r[0] * s]); } return o; };
  for (let i = 0; i < x.c_e.length;) {
    const n = Math.max(1, x.c_n[i]), k = index.get(x.ids[x.c_e[i]]); if (k === undefined) { i += n; continue; } const d = D[k], s = x.c_s[i] / 10, q = between(d.S, s), l = Math.hypot(q.rx, q.rz), r = [q.rx / l, q.rz / l], under = q.y - .5 - (d.w.wl + d.w.wr < 5 ? 0 : deep(d)), os = Array.from({ length: n }, (_, j) => x.c_o[i + j] / 10), mid = skew(d.w), w = (d.w.wl + d.w.wr) / 2, beam = n > 1 || Math.abs(os[0] - mid) > w * .35, c = cell(q.x, q.z).con, th = beam ? 1.45 : 0, tone = rnd(d.w.id, 3) < .4 ? OLD : C;
    if (beam) { const lo = Math.min(...os, mid - w * .45) - 1.15, hi = Math.max(...os, mid + w * .45) + 1.15, m = (lo + hi) / 2, p = at(q, m / l, under - q.y - th / 2 + .02); c.tint(tone, .55).box(p, [r[0] * (hi - lo) / 2, 0, r[1] * (hi - lo) / 2], [0, th / 2, 0], [r[1] * -.95, 0, r[0] * .95]); }
    os.forEach((v, j) => {
      const p = at(q, v / l), R = x.c_r[i + j] / 100, g = x.c_g[i + j] / 100, top = under - th, cap = Math.min(beam ? 1.5 : 2.8, (top - g) * .4), y1 = top - cap; c.tint(tone, .78); const o0 = ring(p, r, R, R * .92), o1 = ring(p, r, R * (beam ? 1.25 : 1.5), R * 1), o2 = ring(p, r, R * (beam ? 1.6 : 2.5), R * 1.08), pt = Math.min(g + 2.6, y1);
      const t2: Colour = rnd(d.w.id * 31 + i, 5) < .45 ? [168, 160, 146] : tone; c.tint(t2, .9).column(o0, g - .8, pt, o0, 'none', .6); c.tint(tone, .75).column(o0, pt, y1, o0, 'none', .92); c.tint(tone, .6).column(o0, y1, y1 + cap * .55, o1, 'none', .72); c.tint(tone, .5).column(o1, y1 + cap * .55, top + .05, o2, 'none', .6); posts.push(p[0], p[2], R + .05, g, top);
    }); i += n;
  }
  // the long low viaduct of the Bay Bridge's east half stands on pairs of piers in the water
  for (const d of D) if (o.sky.has(d.w.id)) for (const q0 of d.S) if (Math.floor(q0.x / 150) !== Math.floor((d.S[d.S.indexOf(q0) + 1]?.x ?? q0.x) / 150) && q0.x > 7400) { const p = at(q0, 0), l = Math.hypot(q0.rx, q0.rz), r = [q0.rx / l, q0.rz / l], c = cell(q0.x, q0.z).con; c.tint(PALE, .9).column(ring(p, r, 3.6, 2, 8), -5, q0.y - 5, ring(p, r, 4.6, 2.2, 8), 'none', .8); c.tint(C, .8).column(ring(p, r, 9, 6, 10), -5, 2.4, undefined, 'top'); }
  // ---- foot bridges
  let f0 = 0; const steps: number[] = []; for (let k = 0; k < x.f_n.length; k++) {
    const n = x.f_n[k], w = x.f_w[k] / 20, stair = x.f_k[k] & 1, wood = x.f_k[k] & 2, S: Sect[] = []; let s = 0; for (let j = 0; j < n; j++) { const q = f0 + j, X = x.f_p[q * 2] / 10, Z = x.f_p[q * 2 + 1] / 10; if (j) s += Math.hypot(X - S[j - 1].x, Z - S[j - 1].z); S.push({ x: X, z: Z, y: x.f_y[q] / 100, rx: 1, rz: 0, s, gl: x.f_g[q] / 100, gr: x.f_g[q] / 100 }); } f0 += n; if (n < 2) continue;
    S.forEach((q, j) => { const a = S[Math.max(0, j - 1)], b = S[Math.min(n - 1, j + 1)], l = Math.hypot(b.x - a.x, b.z - a.z) || 1; q.rx = -(b.z - a.z) / l; q.rz = (b.x - a.x) / l; }); const base: Colour = wood ? PAINT.wood : rnd(k, 9) < .5 ? PALE : PAINT.silver, top: Colour = wood ? PAINT.wood : C;
    for (let j = 0; j < n - 1; j++) {
      const a = S[j], b = S[j + 1], c = cell(a.x, a.z), th = stair ? .35 : .55; const m = stair ? Math.max(1, Math.round(Math.abs(b.y - a.y) / .17)) : 1;
      for (let i = 0; i < m; i++) { const A = between(S, lerp(a.s, b.s, i / m)), B = between(S, lerp(a.s, b.s, (i + 1) / m)), y = stair ? Math.max(A.y, B.y) : 0, P = { ...A, y: stair ? y : A.y }, Q = { ...B, y: stair ? y : B.y }; c.con.tint(top, .95); q4(c.con, P, Q, -w, 0, w, 0); if (stair) { const up = B.y > A.y ? A : B, lo = y - .17, L = at({ ...up, y: lo }, -w), R = at({ ...up, y: lo }, w), L1 = at({ ...up, y }, -w), R1 = at({ ...up, y }, w); c.con.tint(top, .7); c.con.fan(B.y > A.y ? [L, R, R1, L1] : [R, L, L1, R1]); } }
      for (const g of [-1, 1]) { side(c.con, a, b, g, w, [[-.02, .1], [.1, .1], [.1, -th], [-.1, -th]], i => c.con.tint(base, i === 1 ? .85 : .5)); const v = g * (w + .04), xs = [[a.s / 2.4, 0, 0, 0], [b.s / 2.4, 0, 0, 0], [b.s / 2.4, 1, 0, 0], [a.s / 2.4, 1, 0, 0]] as const; c.net.tint(wood ? PAINT.wood : rnd(k, 9) < .5 ? PAINT.silver2 : PAINT.green, .9); c.net.quad(at(a, v, .05), at(b, v, .05), at(b, v, 1.12), at(a, v, 1.12), xs, [a.rx * g, 0, a.rz * g]); c.con.tint(base, .9).beam(at(a, v, 1.12), at(b, v, 1.12), .07, .06); const P = at(a, g * w), Q = at(b, g * w); if (a.y - a.gl > .4 || b.y - b.gl > .4) rails.push(P[0], P[2], Q[0], Q[2], P[1], Q[1], 1); }
      c.con.tint(base, .4); q4(c.con, a, b, w + .1, -th, -w - .1, -th); if (o.lift > .1) steps.push(a.x, a.z, b.x, b.z, a.y, b.y, w);
    }
    for (let s1 = Math.min(9, S[n - 1].s / 2); s1 < S[n - 1].s - 2; s1 += 18) { const q = between(S, s1); if (q.y - q.gl > 2.6 && q.gl > -2) { const c = cell(q.x, q.z).con, p = at(q, 0); c.tint(base, .8).column(ring(p, [q.rx, q.rz], .28, .28, 8), q.gl - .4, q.y - .5, undefined, 'none', .6); posts.push(p[0], p[2], .3, q.gl, q.y - .5); } }
  }
  // ---- railings round piers that are ground (the map's, not a deck of ours) and would let one walk off the edge
  for (const { y, p } of PIERS) for (let k = 0; k < p.length - 1; k++) {
    const [ax, az] = p[k], [bx, bz] = p[k + 1], l = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.round(l / 2.4)), nx = -(bz - az) / l, nz = (bx - ax) / l, to = (j: number, h: number): P3 => [lerp(ax, bx, j / n), y + h, lerp(az, bz, j / n)]; rails.push(ax, az, bx, bz, y, y, 1);
    for (let j = 0; j < n; j++) { const a = to(j, 0), c = cell(a[0], a[2]); c.con.tint(PAINT.silver, .95).beam(to(j, 1.1), to(j + 1, 1.1), .09, .05); for (const h of [.16, .34, .52, .7, .88]) c.con.tint(PAINT.silver2, .85).beam(to(j, h), to(j + 1, h), .022, .022); c.con.tint(PAINT.silver2, .9).beam(a, to(j, 1.1), .05, .07, [nx, 0, nz]); if (j === n - 1) c.con.beam(to(n, 0), to(n, 1.1), .05, .07, [nx, 0, nz]); }
  }
  const parts: Part[] = []; for (const c of cells.values()) for (const [s, n] of [[c.road, 'road'], [c.con, 'concrete'], [c.net, 'fence']] as const) { const p = s.done(n, 'cell'); if (p) parts.push(p); }
  return { parts, rails, posts, floors: steps };
}
