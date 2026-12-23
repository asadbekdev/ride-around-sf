/** Natural rock for cliffs, surf rocks and stacks: shape only, with shared corners and round normals; beds, cracks and grain come from the ROCK surface of the material.
 *  Its corners carry in uv.x how much may grow there and in uv.y the metres above the sea (the wet band), win.x = how white the birds have made it. */
import { ROCK, TAU, rnd, type P2, type Shape } from './kit';
const clamp = (v: number) => v < 0 ? 0 : v > 1 ? 1 : v, ease = (v: number) => { const t = clamp(v); return t * t * (3 - 2 * t); };
/** Smooth noise 0..1 on a grid of 1. */
export const soft = (x: number, z: number, k = 0) => { const i = Math.floor(x), j = Math.floor(z), a = x - i, b = z - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b), p = k * 57, q = k * 31; return (rnd(i + p, j - q) * (1 - u) + rnd(i + 1 + p, j - q) * u) * (1 - v) + (rnd(i + p, j + 1 - q) * (1 - u) + rnd(i + 1 + p, j + 1 - q) * u) * v; };
/** 1 along winding lines, 0 between them. */
export const ridge = (x: number, z: number, k = 0) => 1 - Math.abs(soft(x, z, k) * 2 - 1);
/** Like soft, but in plates: level inside, with steep edges between them. */
export const plate = (x: number, z: number, k: number) => { const i = Math.floor(x), j = Math.floor(z), u = ease((x - i - .36) / .28), v = ease((z - j - .36) / .28), p = k * 57, q = k * 31; return (rnd(i + p, j - q) * (1 - u) + rnd(i + 1 + p, j - q) * u) * (1 - v) + (rnd(i + p, j + 1 - q) * (1 - u) + rnd(i + 1 + p, j + 1 - q) * u) * v; };
/** The beds of the rock lean: metres across them at a place. The material uses the same slope. */
export const bed = (x: number, y: number, z: number) => y + x * .31 - z * .17;
const TONES = [[126, 117, 105], [116, 112, 105], [98, 90, 81], [134, 124, 109]];
/** Corners and faces of a piece of rock, with normals averaged over the faces that meet. ao, grow: per corner 0..1. */
export function stone(s: Shape, X: ArrayLike<number>, Y: ArrayLike<number>, Z: ArrayLike<number>, I: number[], sea: number, o: { ao?: ArrayLike<number>; grow?: ArrayLike<number>; white?: number } = {}) {
  const n = X.length, N = new Float32Array(n * 3), at = new Int32Array(n).fill(-1);
  for (let k = 0; k < I.length; k += 3) { const a = I[k], b = I[k + 1], c = I[k + 2], ux = X[b] - X[a], uy = Y[b] - Y[a], uz = Z[b] - Z[a], vx = X[c] - X[a], vy = Y[c] - Y[a], vz = Z[c] - Z[a], p = uy * vz - uz * vy, q = uz * vx - ux * vz, r = ux * vy - uy * vx; for (const i of [a, b, c]) { N[i * 3] += p; N[i * 3 + 1] += q; N[i * 3 + 2] += r; } }
  const put = (i: number) => { if (at[i] >= 0) return at[i]; const x = X[i], y = Y[i], z = Z[i], t = soft(x / 19 + 3, (z + y) / 19, 6) * 2.99, j = Math.floor(t), f = t - j, A = TONES[j], B = TONES[j + 1], m = (q: number) => Math.round(A[q] + (B[q] - A[q]) * f); s.paint({ c: m(0) << 16 | m(1) << 8 | m(2), s: ROCK, win: [o.white ?? 0, 0], rough: .95, ao: o.ao ? o.ao[i] : 1 }); return at[i] = s.vert(x, y, z, N[i * 3], N[i * 3 + 1], N[i * 3 + 2], o.grow ? o.grow[i] : 0, y - sea); };
  for (let k = 0; k < I.length; k += 3) s.face(put(I[k]), put(I[k + 1]), put(I[k + 2]));
}
/** Rock that breaks out of the ground wherever it is steep: a skin with ledges and clefts over the slopes of the tiles between x0..x1 and z0..z1.
 *  free: 0 where no rock may lie, 1 where it may, 2 where it lies on level ground too; sea: local height of the water; shelf: 0..1, a low platform of rock in the shallows and over the sand there;
 *  pools: places on it with standing water [x, z, radius]. */
export function crag(s: Shape, x0: number, x1: number, z0: number, z1: number, step: number, sea: number, free: (x: number, z: number) => number, o: { from?: number; high?: number; shelf?: (x: number, z: number) => number; pools?: [number, number, number][]; white?: number; grow?: number; /** a shape of its own instead of the ground of the tiles */ ground?: (x: number, z: number) => number } = {}) {
  const nx = Math.ceil((x1 - x0) / step), nz = Math.ceil((z1 - z0) / step), w = nx + 1, m = w * (nz + 1), from = o.from ?? .5, high = o.high ?? 1, fine = step < 2, D = Math.max(1, Math.round(3 / step)), G = new Float32Array(m), X = new Float32Array(m), Y = new Float32Array(m), Z = new Float32Array(m), ao = new Float32Array(m), grow = new Float32Array(m), on = new Uint8Array(m);
  for (let j = 0, k = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, k++) G[k] = (o.ground ?? s.ground)(x0 + i * step, z0 + j * step);
  const pools = (o.pools ?? []).map(([x, z, r]) => [x, z, r, Math.max(sea + .5, .95 + Math.max(s.ground(x, z), s.ground(x + r, z), s.ground(x - r, z), s.ground(x, z + r), s.ground(x, z - r)))]), brim = (r: number, a: number, k: number) => r * (.72 + .5 * soft(Math.sin(a) * 1.6 + k * 3, Math.cos(a) * 1.6, 9));
  for (let j = 0, k = 0; j <= nz; j++) for (let i = 0; i <= nx; i++, k++) {
    let x = x0 + i * step, z = z0 + j * step; const l = Math.max(0, i - D), r = Math.min(nx, i + D), u = Math.max(0, j - D), d = Math.min(nz, j + D), gx = (G[k - i + r] - G[k - i + l]) / ((r - l) * step), gz = (G[d * w + i] - G[u * w + i]) / ((d - u) * step), sl = Math.hypot(gx, gz), low = o.shelf && G[k] < sea + 4.5 ? o.shelf(x, z) : 0;
    const f = free(x, z); if (f <= 0) { on[k] = 2; continue; } if (f < 2 && sl < from * .7 && low <= 0) continue;
    x += (rnd(i, j) - .5) * .35 * step; z += (rnd(j, i + 7) - .5) * .35 * step; const g = G[k] + gx * (x - x0 - i * step) + gz * (z - z0 - j * step), t = f > 1 ? 1 : ease((sl - from * .7) / .3) * f, L = Math.hypot(gx, 1, gz);
    // the foot of the fall line through this place: clefts run straight down the slope
    const q = Math.min(1, 1 / (sl * sl + .15)) * Math.max(-16, Math.min(16, g - sea - 8)), px = x - gx * q, pz = z - gz * q, wall = soft(px / 15, pz / 15, 1), c1 = ridge(px / 8, pz / 8, 2) ** 7, c2 = fine ? ridge(px / 3.1, pz / 3.1, 3) ** 5 : 0, cut = c1 * (1.1 + 1.6 * soft(px / 11, pz / 11, 4)) + c2 * .55;
    // ledges: treads and risers along the leaning beds
    const fold = (soft(x / 21, z / 21, 5) - .5) * 5, ledge = (h: number) => { const b = (bed(x, g, z) + fold) / h, a = Math.floor(b), e = b - a; return (a + ease((e - .42) / .5) - b) * h * (.6 + .5 * rnd(a, 77 + h)); }, st = step < 5 ? ledge(3.6) + (fine ? ledge(1.25) * .75 : 0) : 0;
    const slab = fine ? plate(px / 7, pz / 7, 21) * 1.7 + plate((px + pz) / 3.2, (bed(x, g, z) + fold) / 2.1, 22) * .8 : wall * 1.2, out = t * Math.max(f > 1 ? 1 : .3, high * (.5 + wall * 1.5 + slab - cut)) - .9 * (1 - t); let y = g + (t * st * Math.min(1, sl * 1.3) + out / L); x -= gx / L * out; z -= gz / L * out; let dark = 1 - .55 * Math.min(1, c1 + c2 * .5) * t;
    if (low > 0) { // the platform the waves have cut: low steps, gullies out to sea
      const gully = ridge(x / 12, z / 17, 11) ** 9, lump = soft(x / 9, z / 9, 12) * 1.1 + plate(x / 4.2, z / 4.2, 13) * .7, b = (lump + x * .06) / .6, a = Math.floor(b), stepped = (a + ease((b - a - .5) / .45)) * .6 - x * .06; let p = Math.max(sea - .35, G[k] + .4) + stepped - (G[k] < sea + .1 ? gully * 2.6 : gully * .5) - .25; for (let n = 0; n < pools.length; n++) { const [cx, cz, cr, lv] = pools[n], e = Math.hypot(x - cx, z - cz); if (e > cr * 1.3 + 4) continue; const R = brim(cr, Math.atan2(x - cx, z - cz), n), v = e / R; if (v < 1) p = Math.min(p, lv - .12 - .5 * (1 - v * v)); else p = p + (Math.max(p, lv + .22 + .3 * soft(x / 1.7, z / 1.7, 15)) - p) * (1 - ease((e - R - .9) / 2.6)); }
      const e = ease(low * 1.6); p = G[k] - .7 + (p - G[k] + .7) * e; if (p > y || t < .02) { y = p; dark = 1 - gully * .45; } }
    X[k] = x; Y[k] = y; Z[k] = z; on[k] = 1; ao[k] = dark; grow[k] = (o.grow ?? 1) * clamp((y - sea - 7) / 4) * clamp(soft(x / 7, z / 7, 8) * 2.2 - .55); }
  // the rim of the skin goes into the ground; hollows are darker than edges
  for (let k = 0; k < m; k++) if (on[k] === 1) { const i = k % w, l = i ? k - 1 : k, r = i < nx ? k + 1 : k, u = k >= w ? k - w : k, d = k + w < m ? k + w : k; if (G[k] > sea + .3 && (!on[l] || !on[r] || !on[u] || !on[d])) Y[k] = Math.min(Y[k], G[k] - .5); else if (on[l] === 1 && on[r] === 1 && on[u] === 1 && on[d] === 1) ao[k] = Math.max(.42, Math.min(1, ao[k] + (Y[k] - (Y[l] + Y[r] + Y[u] + Y[d]) / 4) * .55 / step)); }
  const I: number[] = [], f = (a: number, b: number, c: number) => { if (on[a] === 1 && on[b] === 1 && on[c] === 1 && Math.max(Y[a], Y[b], Y[c]) > sea - 1) I.push(a, b, c); };
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * w + i, b = a + 1, d = a + w, c = d + 1; if (Math.abs(Y[a] - Y[c]) < Math.abs(Y[b] - Y[d])) { f(a, d, c); f(a, c, b); } else { f(a, d, b); f(b, d, c); } }
  stone(s, X, Y, Z, I, sea, { ao, grow, white: o.white });
  if (fine) pools.forEach(([x, z, r, y], n) => { s.paint({ c: 0x1b211c, rough: .6 }); s.flat(Array.from({ length: 18 }, (_, i) => { const a = i / 18 * TAU, R = brim(r, a, n) + .7; return [x + Math.sin(a) * R, z + Math.cos(a) * R] as P2; }), y); });
}
/** Hollows for `pools` between x0..x1 and z0..z1, where the platform lies on ground a little above the sea. */
export function tidepools(s: Shape, x0: number, x1: number, z0: number, z1: number, sea: number, shelf: (x: number, z: number) => number, tries = 70) {
  const P: [number, number, number][] = []; for (let k = 0; k < tries; k++) { const x = x0 + rnd(k, 3) * (x1 - x0), z = z0 + rnd(k, 4) * (z1 - z0), r = 1.5 + rnd(k, 5) ** 2 * 3.2, g = s.ground(x, z) - sea; if (g < .05 || g > .9 || shelf(x, z) < .9 || Math.abs(s.ground(x + r, z) - s.ground(x - r, z)) + Math.abs(s.ground(x, z + r) - s.ground(x, z - r)) > .5 * r || P.some(q => Math.hypot(q[0] - x, q[1] - z) < q[2] + r + 3.5)) continue; P.push([x, z, r]); } return P;
}
/** One rock standing free: half axes a and b, h high, turned by yaw; a block with worn edges, n corners round and m rows. */
export function rock(s: Shape, x: number, y: number, z: number, a: number, h: number, b: number, yaw: number, seed: number, sea: number, n = 12, m = 5, white = 0) {
  const c = Math.cos(yaw), q = Math.sin(yaw), X: number[] = [], Y: number[] = [], Z: number[] = [], ao: number[] = [], I: number[] = [], F = Array.from({ length: 11 }, (_, k) => { const u = k * 2.4 + rnd(seed, k) * 1.6, v = k < 2 ? .85 + rnd(seed + k, 9) * .15 : rnd(seed + 5, k) * .75 - .05, e = Math.sqrt(1 - v * v); return [Math.sin(u) * e, v, Math.cos(u) * e, .66 + rnd(seed + 3, k + 20) * .34]; });
  for (let k = 0; k <= m; k++) for (let i = 0; i < n; i++) { if (!k && i) break; const p = k / m * 1.75, u = (i + (k % 2) * .5) / n * TAU, dx = Math.sin(p) * Math.sin(u), dy = Math.cos(p), dz = Math.sin(p) * Math.cos(u); let r = 1.25; for (const [fx, fy, fz, d] of F) { const e = dx * fx + dy * fy + dz * fz; if (e > .1) r = Math.min(r, d / e); } r *= .93 + .16 * soft(dx * 2.3 + seed, dz * 2.3 + dy * 1.9, seed & 7); const vx = dx * r * a, vz = dz * r * b; X.push(x + vx * c + vz * q); Y.push(y + dy * r * h); Z.push(z - vx * q + vz * c); ao.push(k > m - 2 ? .7 : 1); }
  for (let i = 0; i < n; i++) I.push(0, 1 + i, 1 + (i + 1) % n); for (let k = 1; k < m; k++) for (let i = 0; i < n; i++) { const j = (i + 1) % n, A = 1 + (k - 1) * n + i, B = 1 + (k - 1) * n + j, C = 1 + k * n + i, E = 1 + k * n + j; if (k % 2) I.push(A, C, B, B, C, E); else I.push(A, C, E, A, E, B); }
  stone(s, X, Y, Z, I, sea, { ao, white });
}
