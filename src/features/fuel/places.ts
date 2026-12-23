/** Reads public/fuel/fuel.json (pipeline/x_fuel.py): every gas station of the city, laid out from its real canopies and houses. No three.js here: workers read it too. All lengths in metres, from the middle of the station; yaw: facing (sin yaw, cos yaw). */
import { json } from '../../core/net';
export interface Canopy { /** Outline; outside is on the side of (dz, -dx). */ p: number[]; /** Room underneath. */ h: number }
/** x z yaw (the way the lanes run), half length, pumps, metres from one to the next, number of the canopy. */ export type Island = [number, number, number, number, number, number, number];
export interface House { p: number[]; /** For each wall: 0 blank, 1 windows, 2 the front with the door. */ f: number[]; k: 'kiosk' | 'mart' | 'bays' | 'shed' | 'wash'; h: number }
export interface Station {
  x: number; z: number; /** 0..65535 */ s: number; /** Which of the invented chains. */ n: number; r: number; c: Canopy[]; i: Island[]; b: House[]; sign: [number, number, number];
  /** Ways in: place at the kerb, the way into the lot, half width, how far in the lot begins. */ w: [number, number, number, number, number, number][]; e: [string, number, number, number][]; /** Lids of the tanks. */ l: [number, number] | null; /** The floor: kind (0 asphalt, 1 concrete, 2 across the pavement) and three corners. */ t: number[][];
}
export const T = 256; export let stations: Station[] = [];
const page = typeof document !== 'undefined', url = page ? new URL('fuel/fuel.json', document.baseURI) : import.meta.env.DEV ? new URL('/fuel/fuel.json', self.location.origin) : new URL('../fuel/fuel.json', self.location.href);
const m = (a: number[], but: number[] = []) => a.map((v, k) => but.includes(k) ? v : v / 100) as any;
export const ready: Promise<void> = json(url.href).then((l: any[]) => {
  stations = l.map(s => ({ ...s, c: s.c.map((c: any) => ({ p: m(c.p), h: c.h / 100 })), i: s.i.map((i: number[]) => m(i, [2, 4, 6])), b: s.b.map((b: any) => ({ ...b, p: m(b.p), h: b.h / 100 })), sign: m(s.sign, [2]), w: s.w.map((w: number[]) => m(w, [2, 3])), e: s.e.map((e: any[]) => [e[0], e[1] / 100, e[2] / 100, e[3]]), l: s.l && m(s.l), t: s.t.map((t: number[]) => m(t, [0])) }));
}).catch(e => console.error('fuel: no stations', e));
/** Those whose middle lies in a tile; with `wide` also those that reach into it. */
export const inTile = (i: number, j: number, wide = false) => stations.filter(s => { const r = wide ? s.r + 8 : 0, x = s.x - i * T, z = s.z - j * T; return x >= -r && z >= -r && x < T + r && z < T + r; });
/** Main and second colour of each chain. All invented (tools/fuel/atlas.py has the names). */
export const COATS: [number, number][] = [[0x4a6472, 0xe8e0cc], [0x6e2a35, 0xe9dcc2], [0x5f6b3a, 0xefe9da], [0x8f5f38, 0xe6cda2], [0x2f3236, 0xd98e2b], [0x5c8db0, 0x2f3538], [0x1f5a5a, 0xb86b42], [0x5b3f68, 0xe6dfea]];
export const inside = (p: number[], x: number, z: number) => { let odd = false; for (let k = 0, n = p.length, q = n - 2; k < n; q = k, k += 2) if (p[k + 1] > z !== p[q + 1] > z && x < p[k] + (p[q] - p[k]) * (z - p[k + 1]) / (p[q + 1] - p[k + 1])) odd = !odd; return odd; };
/** The outline moved inwards by d (negative: outwards), corners mitred. */
export function inset(p: number[], d: number): number[] {
  const n = p.length / 2, o: number[] = []; for (let k = 0; k < n; k++) { const a = (k + n - 1) % n, b = (k + 1) % n, ux = p[k * 2] - p[a * 2], uz = p[k * 2 + 1] - p[a * 2 + 1], vx = p[b * 2] - p[k * 2], vz = p[b * 2 + 1] - p[k * 2 + 1], lu = Math.hypot(ux, uz) || 1, lv = Math.hypot(vx, vz) || 1, nx = -uz / lu, nz = ux / lu, mx = -vz / lv, mz = vx / lv, q = Math.max(.35, 1 + nx * mx + nz * mz); o.push(p[k * 2] + (nx + mx) / q * d, p[k * 2 + 1] + (nz + mz) / q * d); } return o;
}
/** Triangles of an outline without holes: numbers of corners, in the order of the outline. */
export function ears(p: number[]): number[] {
  const v = Array.from({ length: p.length / 2 }, (_, k) => k), out: number[] = [], X = (k: number) => p[k * 2], Z = (k: number) => p[k * 2 + 1], cr = (a: number, b: number, c: number) => (X(b) - X(a)) * (Z(c) - Z(a)) - (Z(b) - Z(a)) * (X(c) - X(a)); let area = 0; for (let k = 0; k < v.length; k++) { const q = (k + 1) % v.length; area += X(k) * Z(q) - X(q) * Z(k); } const s = Math.sign(area) || 1;
  for (let guard = 0; v.length > 2 && guard < 999; guard++) { let cut = false; for (let k = 0; k < v.length; k++) { const a = v[(k + v.length - 1) % v.length], b = v[k], c = v[(k + 1) % v.length]; if (cr(a, b, c) * s < 0) continue; if (v.some(q => q !== a && q !== b && q !== c && cr(a, b, q) * s > 0 && cr(b, c, q) * s > 0 && cr(c, a, q) * s > 0)) continue; out.push(a, b, c); v.splice(k, 1); cut = true; break; } if (!cut) break; }
  return out;
}
