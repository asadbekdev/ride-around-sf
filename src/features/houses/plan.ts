/** From a footprint to fronts: which stretches of wall look onto a street, where bays stand out, how the floors lie. */
import type { Building } from '../../core/shapes'; import type { TileData } from '../../core/tile';
/** A straight front. Seen from the street: starts at the left end (x, z), runs (ux, uz) to the right for `len`. */
export interface Run { x: number; z: number; ux: number; uz: number; len: number; main: boolean; piece: boolean; wall: number; /** Bays the survey shows: from, to, how far out, slant (4 numbers each). */ bays: number[]; /** Where the survey shows a recess for the entrance. */ entry: number }
/** The outline with every front straightened. Wall k runs from point k to k + 1, outside on the side of (dz, -dx). */
export interface Plan { n: number; x: number[]; z: number[]; face: number[]; /** How high the neighbour covers a party wall, metres above the ground. */ cover: number[]; run: (Run | null)[]; runs: Run[]; main: Run | null }
export function plan(b: Building, straighten: boolean): Plan {
  const r = b.rings[0], P = r.pts, x: number[] = [], z: number[] = [], f: number[] = [], cv: number[] = [], m = P.length / 2;
  for (let k = 0; k < m; k++) { const q = (k + 1) % m, l = Math.hypot(P[q * 2] - P[k * 2], P[q * 2 + 1] - P[k * 2 + 1]); if (l < .06 && m > 4) continue; x.push(P[k * 2]); z.push(P[k * 2 + 1]); f.push(r.face[k]); cv.push(r.cover[k]); }
  const n = x.length, X = x.slice(), Z = z.slice(), of = new Array<number>(n).fill(-1), found: { s: number; c: number; bays: number[]; entry: number }[] = [], len = (k: number) => Math.hypot(x[(k + 1) % n] - x[k], z[(k + 1) % n] - z[k]);
  if (straighten) for (;;) {
    let k0 = -1, best = 2.2; for (let k = 0; k < n; k++) if (f[k] === 1 && of[k] < 0) { const l = len(k); if (l > best) { best = l; k0 = k; } } if (k0 < 0) break;
    const ax = x[k0], az = z[k0], dx = (x[(k0 + 1) % n] - ax) / best, dz = (z[(k0 + 1) % n] - az) / best, W = (k: number) => (x[k] - ax) * dz - (z[k] - az) * dx, U = (k: number) => (x[k] - ax) * dx + (z[k] - az) * dz; let s = k0, e = k0;
    for (let c = 1; c < 13 && c < n - 1; c++) { const j = (k0 + c) % n, q = (j + 1) % n; if (of[j] >= 0) break; const l = len(j), dot = (U(q) - U(j)) / l, w = W(q); if (Math.abs(w) > 1.75 || dot < -.15 || (f[j] === 2 && l > .5)) break; if (f[j] === 1 && ((dot > .97 && l > .35) || (dot > .5 && Math.abs(w) < .15))) e = j; }
    for (let c = 1; c < 13 && c < n - 1; c++) { const j = (k0 - c + n * 2) % n, q = (j + 1) % n; if (of[j] >= 0 || j === e) break; const l = len(j), dot = (U(q) - U(j)) / l, w = W(j); if (Math.abs(w) > 1.75 || dot < -.15 || (f[j] === 2 && l > .5)) break; if (f[j] === 1 && ((dot > .97 && l > .35) || (dot > .5 && Math.abs(w) < .15))) s = j; }
    const c = (e - s + n) % n + 1, id = found.length; let lo = 0, hi = 0, top = 0, all = U((e + 1) % n) - U(s); for (let i = 0; i < c; i++) { const j = (s + i) % n, q = (j + 1) % n, l = len(j); if ((U(q) - U(j)) / l > .97 && l > .45) { const w = (W(j) + W(q)) / 2; if (w < lo) lo = w; if (w > hi) hi = w; } }
    for (let i = 0; i < c; i++) { const j = (s + i) % n, q = (j + 1) % n; if (W(j) > hi - .2 && W(q) > hi - .2) top += U(q) - U(j); }
    const bays: number[] = []; let base = lo, entry = -1;
    if (hi - lo > .25) {
      if (top > all * .56) { base = hi; for (let i = 0; i < c; i++) { const j = (s + i) % n, q = (j + 1) % n; if (W(j) < hi - .3 && W(q) < hi - .3) { entry = all - ((U(j) + U(q)) / 2 - U(s)); } } }       // mostly standing forward: the rest is a recess for the door
      else { let i = 0; while (i < c) { const j = (s + i) % n, q = (j + 1) % n; if (Math.max(W(j), W(q)) < lo + .22) { i++; continue; } let i1 = i, d = 0, a = U(j), t0 = 1e9, t1 = -1e9; while (i1 < c) { const p = (s + i1) % n, g = (p + 1) % n; if (Math.max(W(p), W(g)) < lo + .22) break; d = Math.max(d, W(p) - lo, W(g) - lo); i1++; } const z1 = U((s + i1) % n); for (let i2 = i; i2 <= i1; i2++) { const p = (s + i2) % n; if (W(p) - lo > d - .15) { t0 = Math.min(t0, U(p)); t1 = Math.max(t1, U(p)); } } if (z1 - a > 1.1 && z1 - a < 5.2 && d > .3) bays.push(all - (z1 - U(s)), all - (a - U(s)), Math.min(d, 1.15), Math.max(0, Math.min((t0 - a + z1 - t1) / 2, 1))); i = i1; } }
    }
    for (let i = 0; i < c; i++) of[(s + i) % n] = id;
    const mv = (k: number) => { const w = (X[k] - ax) * dz - (Z[k] - az) * dx - base; X[k] -= dz * w; Z[k] += dx * w; }; mv(s); mv((e + 1) % n); found.push({ s, c, bays, entry });
  }
  const out: Plan = { n: 0, x: [], z: [], face: [], cover: [], run: [], runs: [], main: null };
  let k = 0; if (n && of[0] >= 0) k = (found[of[0]].s + found[of[0]].c) % n; const start = k; let left = n;
  while (left > 0) { const g = of[k] >= 0 ? found[of[k]] : null, c = g ? g.c : 1; out.x.push(X[k]); out.z.push(Z[k]); out.face.push(f[k]); out.cover.push(cv[k]); out.run.push(g ? { bays: g.bays, entry: g.entry } as any : null); k = (k + c) % n; left -= c; if (k === start) break; }
  out.n = out.x.length; let score = -1e9;
  for (let j = 0; j < out.n; j++) {
    const q = (j + 1) % out.n, l = Math.hypot(out.x[q] - out.x[j], out.z[q] - out.z[j]), g = out.run[j] as any; if (out.face[j] !== 1 || l < .3) { out.run[j] = null; continue; }
    const r: Run = { x: out.x[q], z: out.z[q], ux: (out.x[j] - out.x[q]) / l, uz: (out.z[j] - out.z[q]) / l, len: l, main: false, piece: l < 3.2, wall: j, bays: g?.bays ?? [], entry: g?.entry ?? -1 }; out.run[j] = r; out.runs.push(r);
    const s = l < 3.2 ? l - 30 : l > 12 ? 5 + Math.min(l, 40) * .02 : 10 - Math.abs(l - 7.6) * .3; if (s > score) { score = s; out.main = r; }
  }
  if (out.main) out.main.main = true; return out;
}
/** Height of the pavement: the land plus the kerb. Reads on past the edge of the tile, inside what the building's own corners say. */
export function pavement(t: TileData, b: Building) {
  const lo = b.lo - .3, hi = b.hi + .3;
  return (x: number, z: number) => {
    const X = x < -3 ? -3 : x > 259 ? 259 : x, Z = z < -3 ? -3 : z > 259 ? 259 : z; let h = t.height(t.x0 + X, t.z0 + Z);
    if (X !== x || Z !== z) { const gx = X !== x ? (h - t.height(t.x0 + X - Math.sign(x - X) * 10, t.z0 + Z)) / 10 : 0, gz = Z !== z ? (h - t.height(t.x0 + X, t.z0 + Z - Math.sign(z - Z) * 10)) / 10 : 0; h += gx * Math.abs(x - X) + gz * Math.abs(z - Z); h = Math.min(Math.max(h, lo), hi); }
    return h + .14;
  };
}
/** Floors above the ground floor: how many, how high, and where the first one lies. */
export function floors(F: number, known: number, kind: number): { n: number; h: number; y: number } {
  const [hw, h0, h1, bw, b0, b1] = [[3.3, 2.75, 4.0, 1.9, .5, 3.1], [2.95, 2.6, 3.5, 2.45, 2.2, 3.3], [2.7, 2.45, 3.1, 2.5, 2.2, 3.1], [3, 2.7, 3.6, 2.9, 2.3, 3.8]][kind]; let best = 1e9, n = 1, h = 0, y = 0;
  for (let c = 1; c < 16; c++) { if (c * h0 > F && c > 1) break; for (let q = 0; q < 5; q++) { const H = h0 + (h1 - h0) * q / 4, B = F - c * H; if (B < 0) continue; const cost = Math.abs(H - hw) * 1.4 + Math.abs(B - bw) * .7 + (B < b0 ? (b0 - B) * 3 : B > b1 ? (B - b1) * 3 : 0) + (known ? Math.abs(c - known) * (c > known ? .35 : .7) : 0); if (cost < best) { best = cost; n = c; h = H; y = B; } } }
  if (!h) { h = Math.max(F - .3, 2); y = Math.min(.3, F * .1); } return { n, h, y };
}
