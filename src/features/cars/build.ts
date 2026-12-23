/** Parked cars of a tile, set down on the slope they stand on. Runs in a worker. */
import { T, ROAD, type TileData } from '../../core/tile'; import { rnd } from '../../core/shapes'; import { KINDS, ROBO, atKerb, colour, robot, roboKerb } from './kinds'; import { inTheWay } from '../cablecar/clear'; import { inTheWay as onTrack } from '../streetcar/clear';
/** Numbers per car: x y z (from the tile's corner), turn x y z w, colour + dust (whole part, fraction), front wheels' angle, kind. */
export const STRIDE = 10; /** The cars of a tile are sorted into SIDE x SIDE squares. */ export const SIDE = 4;
export interface Parked { n: number; cars: Float32Array; /** Per square: first car, how many; and the middle and radius of the ball around them. */ runs: Uint16Array; balls: Float32Array }
export function build(t: TileData): Parked | null {
  const a = t.a; if (!a.c_seed?.length) return null; const all: number = a.c_seed.length, cable = inTheWay(t.x0, t.z0), track = onTrack(t.x0, t.z0), rails = cable || track ? (x: number, z: number, yaw: number) => !!cable?.(x, z, yaw) || !!track?.(x, z, yaw) : null, list: number[] = [], cell = new Uint8Array(all), id0 = (t.i + 100) * 7919 + (t.j + 100) * 104729;
  const X = (k: number) => a.c_pos[k * 2] / 50, Z = (k: number) => a.c_pos[k * 2 + 1] / 50;
  for (let k = 0; k < all; k++) { if (!rails?.(t.x0 + X(k), t.z0 + Z(k), a.c_yaw[k] / 65536 * Math.PI * 2)) list.push(k); cell[k] = Math.min(SIDE - 1, X(k) / T * SIDE | 0) + SIDE * Math.min(SIDE - 1, Z(k) / T * SIDE | 0); } const n = list.length, order = new Uint16Array(list), cars = new Float32Array(n * STRIDE); if (!n) return null; order.sort((p, q) => cell[p] - cell[q] || p - q);
  const runs = new Uint16Array(SIDE * SIDE * 2), balls = new Float32Array(SIDE * SIDE * 4); for (let i = 0; i < n; i++) runs[cell[order[i]] * 2 + 1]++; for (let c = 1; c < SIDE * SIDE; c++) runs[c * 2] = runs[c * 2 - 2] + runs[c * 2 - 1];
  // Which body and which paint: the next cars along the kerb are never twins.
  const kinds = new Uint8Array(all), coats = new Uint8Array(all).fill(255); for (let k = 0; k < all; k++) {
    const id = id0 + k * 131 + a.c_seed[k], x = X(k), z = Z(k), yaw = a.c_yaw[k] / 65536 * Math.PI * 2, s = Math.sin(yaw), c = Math.cos(yaw); let room = 99; for (let q = Math.max(0, k - 40); q < Math.min(all, k + 40); q++) if (q !== k) { const dx = X(q) - x, dz = Z(q) - z; if (Math.abs(dx * c - dz * s) < 2) room = Math.min(room, Math.abs(dx * s + dz * c)); }
    let kind = 0, coat = 0; for (let q = 0; q < 9; q++) { kind = atKerb(rnd(id, 1 + q * 7)); coat = colour(kind, rnd(id, 2 + q * 7)); if (KINDS[kind].len > 5.05 && room - 2.75 < KINDS[kind].len / 2 + .3) { kind = 0; continue; } if (q > 6) break; if (k && (kinds[k - 1] === kind || coats[k - 1] === coat && q < 3) || k > 1 && kinds[k - 2] === kind || k > 2 && kinds[k - 3] === kind && coats[k - 3] === coat) continue; break; }
    if (ROBO >= 0 && KINDS[kind].len < 5.05 && rnd(id, 97) < roboKerb(t.x0 + x, t.z0 + z)) { kind = robot(t.x0 + x, t.z0 + z, rnd(id, 98)); coat = colour(kind, .5); }      // now and then a driverless taxi waits here; a draw of its own, so that all others stay what they were
    kinds[k] = kind; coats[k] = coat;
  }
  for (let i = 0; i < n; i++) {
    const k = order[i], x = X(k), z = Z(k), wx = t.x0 + x, wz = t.z0 + z, id = id0 + k * 131 + a.c_seed[k], yaw = a.c_yaw[k] / 65536 * Math.PI * 2, s = Math.sin(yaw), c = Math.cos(yaw), kind = kinds[k];
    const K = KINDS[kind], h = (f: number, l: number) => t.height(wx + s * f + c * l, wz + c * f - s * l), fl = h(K.front, K.track), fr = h(K.front, -K.track), rl = h(K.rear, K.track), rr = h(K.rear, -K.track), base = K.front - K.rear;
    // axes of the car: forward, left, up
    let fy = (fl + fr - rl - rr) / 2 / base, ly = (fl + rl - fr - rr) / 4 / K.track; const fn = 1 / Math.hypot(1, fy), F = [s * fn, fy * fn, c * fn]; let L = [c, ly, -s]; const d = L[0] * F[0] + L[1] * F[1] + L[2] * F[2]; L = [L[0] - F[0] * d, L[1] - F[1] * d, L[2] - F[2] * d]; const ln = 1 / Math.hypot(L[0], L[1], L[2]); L[0] *= ln; L[1] *= ln; L[2] *= ln; const U = [F[1] * L[2] - F[2] * L[1], F[2] * L[0] - F[0] * L[2], F[0] * L[1] - F[1] * L[0]];
    const o = i * STRIDE; cars[o] = x; cars[o + 1] = (fl + fr + rl + rr) / 4 - F[1] * (K.front + K.rear) / 2; cars[o + 2] = z; quat(L, U, F, cars, o + 3); cars[o + 7] = coats[k] + Math.min(.998, rnd(id, 3));
    // On a hill the law wants the front wheels turned: to the kerb when the car looks down, away from it when it looks up. Most people do.
    let turn = (rnd(id, 4) - .5) * .06; if (Math.abs(fy) > .035 && rnd(id, 5) < .9) { const w = K.wide / 2 + 1.5, left = t.surface(wx + c * w, wz - s * w) !== ROAD ? 1 : t.surface(wx - c * w, wz + s * w) !== ROAD ? -1 : 0; turn = left * (fy < 0 ? 1 : -1) * (.36 + rnd(id, 6) * .22); }
    cars[o + 8] = turn; cars[o + 9] = kind; const b = cell[k] * 4, m = runs[cell[k] * 2 + 1]; balls[b] += x / m; balls[b + 1] += cars[o + 1] / m; balls[b + 2] += z / m;
  }
  for (let i = 0; i < n; i++) { const b = cell[order[i]] * 4, o = i * STRIDE; balls[b + 3] = Math.max(balls[b + 3], Math.hypot(cars[o] - balls[b], cars[o + 1] - balls[b + 1], cars[o + 2] - balls[b + 2]) + 4); }
  return { n, cars, runs, balls };
}
/** Turn made of three axes (columns x, y, z of the matrix). */
export function quat(X: ArrayLike<number>, Y: ArrayLike<number>, Z: ArrayLike<number>, out: Float32Array | number[], o: number) {
  const a = X[0], b = Y[1], c = Z[2], t = a + b + c; let x, y, z, w;
  if (t > 0) { const s = .5 / Math.sqrt(t + 1); w = .25 / s; x = (Y[2] - Z[1]) * s; y = (Z[0] - X[2]) * s; z = (X[1] - Y[0]) * s; } else if (a > b && a > c) { const s = 2 * Math.sqrt(1 + a - b - c); w = (Y[2] - Z[1]) / s; x = .25 * s; y = (Y[0] + X[1]) / s; z = (Z[0] + X[2]) / s; } else if (b > c) { const s = 2 * Math.sqrt(1 + b - a - c); w = (Z[0] - X[2]) / s; x = (Y[0] + X[1]) / s; y = .25 * s; z = (Z[1] + Y[2]) / s; } else { const s = 2 * Math.sqrt(1 + c - a - b); w = (X[1] - Y[0]) / s; x = (Z[0] + X[2]) / s; y = (Z[1] + Y[2]) / s; z = .25 * s; }
  out[o] = x; out[o + 1] = y; out[o + 2] = z; out[o + 3] = w;
}
