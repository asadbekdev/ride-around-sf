/** Lakes and ponds of a tile (runs in a worker): the ground leaves holes for them. Salt water is not here: the sea shows through. */
import { CELL, N, T, WATER, lift, type TileData } from '../../core/tile';
export function build(t: TileData) {
  const cell = t.a.cell as Uint8Array, P: number[] = [], I: number[] = [], at = new Map<number, number>(), y0 = lift(WATER);
  const v = (x: number, z: number) => { const k = Math.round(x * 50) * 20000 + Math.round(z * 50); let i = at.get(k); if (i === undefined) { i = P.length / 3; at.set(k, i); P.push(x, t.height(t.x0 + x, t.z0 + z) + y0, z); } return i; };
  // every piece of water with the one it hangs together with; where one part of a water lies below 3 m all of it is the bay (or else its higher corners stand in the sea as troughs), and so is a low one that goes on in the next tile
  const all: number[] = [], up: number[] = [], root = (a: number): number => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; }, put = (ax: number, az: number, bx: number, bz: number, cx: number, cz: number) => { const c = [v(ax, az), v(bx, bz), v(cx, cz)]; for (const k of c) up[k] ??= k; for (const k of c) up[root(k)] = root(c[0]); all.push(...c); };
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (cell[r * N + c] === WATER) { const x = c * CELL, z = r * CELL; put(x, z, x, z + CELL, x + CELL, z); put(x + CELL, z, x, z + CELL, x + CELL, z + CELL); }
  const p = t.a.gp as Uint16Array, ix = t.a.gi, q = T / 65535; for (const [c, s, n] of t.meta.groups) if (c === WATER) for (let k = s; k < s + n; k += 3) { const [ax, az, bx, bz, cx, cz] = [0, 1, 2].flatMap(o => [p[ix[k + o] * 2] * q, p[ix[k + o] * 2 + 1] * q]); (bx - ax) * (cz - az) - (bz - az) * (cx - ax) > 0 ? put(ax, az, cx, cz, bx, bz) : put(ax, az, bx, bz, cx, cz); }
  const low = new Set<number>(), top = new Map<number, number>(), edge = new Set<number>();
  for (let k = 0; k < all.length; k += 3) { const g = root(all[k]); let x = 0, z = 0; for (let o = 0; o < 3; o++) { const a = all[k + o] * 3; x += P[a] / 3; z += P[a + 2] / 3; if (P[a] < .02 || P[a + 2] < .02 || P[a] > T - .02 || P[a + 2] > T - .02) edge.add(g); } const h = t.height(t.x0 + x, t.z0 + z); if (h < 3) low.add(g); top.set(g, Math.max(top.get(g) ?? -99, h)); }
  for (const g of edge) if (top.get(g)! < 3.3) low.add(g);
  for (let k = 0; k < all.length; k += 3) if (!low.has(root(all[k]))) I.push(all[k], all[k + 1], all[k + 2]);
  // the bank: a strip of earth from the water up under the edge of the grass
  const e = new Map<number, number>(), M = 1 << 20, B: number[] = new Array(P.length / 3).fill(0); for (let k = 0; k < I.length; k += 3) for (let o = 0; o < 3; o++) { const a = I[k + o], b = I[k + (o + 1) % 3], back = b * M + a; if (e.has(back)) e.delete(back); else e.set(a * M + b, 1); }
  for (const key of e.keys()) { const a = Math.floor(key / M), b = key % M, x0 = P[a * 3], z0 = P[a * 3 + 2], x1 = P[b * 3], z1 = P[b * 3 + 2]; if (x0 === x1 && (x0 < .02 || x0 > T - .02) || z0 === z1 && (z0 < .02 || z0 > T - .02)) continue; const n = P.length / 3; for (const [q, up] of [[a, -.05], [b, -.05], [a, .5], [b, .5]]) { P.push(P[q * 3], P[q * 3 + 1] + up, P[q * 3 + 2]); B.push(1 + up); } I.push(n, n + 2, n + 1, n + 1, n + 2, n + 3); }
  return I.length ? { attrs: { position: { array: new Float32Array(P), size: 3 }, bank: { array: new Float32Array(B), size: 1 } }, index: P.length / 3 > 65535 ? new Uint32Array(I) : new Uint16Array(I) } : null;
}
