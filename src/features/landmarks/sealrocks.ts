/** The Seal Rocks off the Cliff House: a pointed one, the big dome that the birds have whitened, low ledges between them; and the long rock with two humps farther out, north-west of the Sutro Baths.
 *  Outlines of the map, drawn a little wider so that they cover the ground of the tiles; heights estimated from photographs. x east, z south, y above the zero of the city. */
import { type Landmark, type P2, type Shape } from './kit'; import { crag, ridge, rock, soft } from './rock'; import { islet } from './sutrobaths';
const SEA = .6, local = (X: number, Z: number, ...a: number[]) => { const r: P2[] = []; for (let k = 0; k < a.length; k += 2) r.push([a[k] - X, a[k + 1] - Z]); return r; };
/** A round hump: 1 at its top, 0 at the half axes a and b. */
const hump = (x: number, z: number, cx: number, cz: number, a: number, b: number, p = .6) => Math.max(0, 1 - ((x - cx) / a) ** 2 - ((z - cz) / b) ** 2) ** p;
/** Steps and clefts that make a hump into a crag. */
const rough = (x: number, z: number, k: number) => (soft(x / 7, z / 7, k) - .5) * 4.2 + (soft(x / 3.4, z / 3.4, k + 1) - .5) * 1.8 - ridge(x / 13, z / 13, k + 2) ** 7 * 4.5;
const X = -6918, Z = -925, BIG = local(X, Z, -6981, -933, -6975, -944, -6963, -951, -6953, -959, -6938, -959, -6930, -950, -6927, -934, -6928, -919, -6936, -910, -6940, -900, -6952, -898, -6964, -901, -6970, -912, -6979, -920), TIP = local(X, Z, -6898, -904, -6895, -915, -6886, -925, -6874, -928, -6865, -921, -6860, -909, -6863, -897, -6873, -888, -6885, -886, -6894, -893);
const stones = (s: Shape, L: number[][], white: number) => L.forEach(([x, z, a, h, b, yaw], k) => { if (s.lod > 1 && a < 5) return; const n = s.lod ? 7 : 14; rock(s, x, SEA - 1, z, a, h + 1, b, yaw, k + 3, SEA, n, s.lod ? 3 : 6, white); });
export const sealrocks: Landmark = {
  name: 'Seal Rocks', x: X, z: Z, yaw: 0, y: 0, r: 68, h: 24, near: 420, mid: 1700,
  build(s) {
    const f = s.lod, st = f ? f > 1 ? 9 : 3.6 : 1.35;
    crag(s, -66, -6, -37, 30, st, SEA, () => 2, { ground: islet(BIG, (x, z) => 3.6 + 15.5 * hump(x, z, -36, -4, 25, 28, .75) + 3.4 * hump(x, z, -41, -8, 11, 10) + rough(x, z, 31) * hump(x, z, -35, -2, 32, 34, .5), 5), white: .72, grow: 0 });
    crag(s, 17, 61, -6, 41, st, SEA, () => 2, { ground: islet(TIP, (x, z) => 3.2 + 9.6 * hump(x, z, 36, 16, 16, 19, 1.3) + 2.6 * hump(x, z, 43, 25, 9, 9) + .8 * rough(x, z, 41) * hump(x, z, 38, 18, 24, 26, .5), 4), white: .4, grow: 0 });
    stones(s, [[14, -31, 9, 2.6, 5, .5], [4, -12, 6, 2.1, 4, 1.1], [6, 8, 7.5, 1.7, 4.5, 2.2], [-4, 22, 4, 1.5, 3, .3], [24, -12, 4.2, 1.9, 2.8, 2.6], [-58, -30, 4.5, 2, 3, .8], [-72, -6, 5, 2.4, 3.2, 1.7], [13, 24, 3, 1.3, 2.2, .1]], .25);
  }
};
const NX = -7036, NZ = -1148, LONG = local(NX, NZ, -7071, -1168, -7067, -1182, -7051, -1192, -7036, -1183, -7025, -1172, -7024, -1154, -7013, -1147, -7006, -1136, -7000, -1121, -7008, -1111, -7024, -1104, -7038, -1106, -7047, -1120, -7053, -1131, -7058, -1144, -7069, -1154);
export const sealrocksnorth: Landmark = {
  name: 'Seal Rocks north', x: NX, z: NZ, yaw: 0, y: 0, r: 58, h: 18, near: 420, mid: 1700,
  build(s) {
    const f = s.lod; crag(s, -39, 40, -48, 48, f ? f > 1 ? 9 : 3.8 : 1.5, SEA, () => 2, { ground: islet(LONG, (x, z) => 3.8 + 11.6 * hump(x, z, -13, -15, 22, 26, .75) + 5.6 * hump(x, z, 12, 22, 19, 20, .7) + .7 * rough(x, z, 51), 5), white: .6, grow: 0 });
    stones(s, [[42, 6, 5.5, 2, 3.4, 1], [-34, 22, 6, 2.2, 3.8, 2.2], [22, -30, 4, 1.6, 3, .4]], .25);
  }
};
