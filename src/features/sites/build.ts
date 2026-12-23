/** The building sites of a tile (worker). What stands where: public/sites/sites.json from pipeline/x_sites.py; the house: frame.ts; the yard: yard.ts; small jobs before standing houses: here. See docs/sites.md. */
import { json } from '../../core/net'; import { KERB, type Mesh, type TileData } from '../../core/tile'; import { rnd } from '../../core/shapes'; import { house, type Sinks } from './frame'; import * as K from './kit'; import { Pen, Sink } from './pen'; import type { Big, Small } from './plan'; import { scaffold } from './scaffold'; import { yard, type Solids } from './yard';
const url = import.meta.env.DEV ? new URL('/sites/sites.json', self.location.origin) : new URL('../sites/sites.json', self.location.href), all: { big: Big[]; small: Small[] } = await json(url).catch(() => ({ big: [], small: [] }));
const tiles = new Map<string, { big: Big[]; small: Small[] }>(), of = (t: [number, number]) => { const k = t.join('_'); let l = tiles.get(k); if (!l) tiles.set(k, l = { big: [], small: [] }); return l; }; for (const s of all.big) of(s.tile).big.push(s); for (const s of all.small) of(s.tile).small.push(s);
export interface Built { main: Mesh | null; fine: Mesh | null; veil: Mesh | null; move: Mesh | null; /** Lines to bump into (world.solid) and round posts (x z r in the world). */ walls: Float32Array; posts: Float32Array; /** Places for workers: x y z yaw kind, in the world. */ crew: Float32Array; /** Vans: x z yaw seed. */ vans: Float32Array }
/** The same site in metres from the tile's corner. */
const local = (s: Big, x: number, z: number): Big => { const f = (p: number[]) => p.map((v, k) => v - (k & 1 ? z : x)), q = <A extends number[]>(p: A | undefined) => p && [p[0] - x, p[1] - z, ...p.slice(2)] as unknown as A; return { ...s, lot: f(s.lot), foot: f(s.foot), hole: s.hole && f(s.hole), spots: f(s.spots), pit: q(s.pit), dig: q(s.dig), rig: q(s.rig), crane: s.crane?.map(c => q(c)!), hg: [s.hg[0] - x / 4, s.hg[1] - z / 4, ...s.hg.slice(2)] }; };
export function build(t: TileData, lod: 0 | 1): Built | null {
  const mine = tiles.get(`${t.i}_${t.j}`); if (!mine) return null; const S: Sinks = { main: new Sink(), fine: lod ? null : new Sink(), veil: new Sink(), move: lod ? null : new Sink(true) }, p = new Pen(S.main), hard: Solids = { walls: [], posts: [] }, crew: number[] = [], vans: number[] = [];
  for (const s of mine.big) { const q = local(s, t.x0, t.z0); yard(p, S, q, t.x0, t.z0, lod, hard, crew); house(p, S, q, lod, crew); }
  for (const s of mine.small) job(p, S, s, t, lod, hard, crew, vans);
  for (let k = 0; k < crew.length; k += 5) { crew[k] += t.x0; crew[k + 2] += t.z0; }
  return { main: S.main.mesh(), fine: S.fine?.mesh() ?? null, veil: S.veil.mesh(), move: S.move?.mesh(true) ?? null, walls: new Float32Array(hard.walls), posts: new Float32Array(hard.posts), crew: new Float32Array(crew), vans: new Float32Array(vans) };
}
/** Scaffold, skip, van, toilet, timber before a house that stands. */
function job(p: Pen, S: Sinks, s: Small, t: TileData, lod: number, hard: Solids, crew: number[], vans: number[]) {
  const near = !lod, h = (x: number, z: number) => t.height(x + t.x0, z + t.z0), corners = (x: number, z: number, c: number, q: number, w: number, l: number) => { for (const [u, v, a, b] of [[-w, l, w, l], [w, l, w, -l], [w, -l, -w, -l], [-w, -l, -w, l]]) hard.walls.push(x + u * c + v * q, z - u * q + v * c, x + a * c + b * q, z - a * q + b * c, .02); };
  s.things.forEach((v, i) => {
    const kind = v[0], x = v[1] - t.x0, z = v[2] - t.z0, seed = s.seed + i; p.to = S.main; p.glow = 0; p.shade = 1;
    if (kind === 0) { const [, , , L, gap, depth, top, net] = v, [ux, uz] = s.u, ax = -ux, az = -uz, X = x + ux * L, Z = z + uz * L; p.at(X, 0, Z, ax, az); const foot = (a: number, b: number) => h(X + ax * a - az * b, Z + az * a + ax * b) + KERB; scaffold(p, S, L, gap, depth, foot, top, net, s.seed, near, (a, b) => { if (near) hard.posts.push(X + ax * a - az * b + t.x0, Z + az * a + ax * b + t.z0, .07); });
      if (near) for (let k = 0; k < 2; k++) { const a = 1 + rnd(seed, 30 + k) * Math.max(.1, L - 2), y0 = Math.max(foot(0, gap + depth), foot(L / 2, gap + depth), foot(L, gap + depth)) + 2.35, n = Math.max(1, Math.floor((top - y0) / 2)), b = gap + depth * .6; if (!net || k === 0) crew.push(X + ax * a - az * b, y0 + Math.floor(rnd(seed, 32 + k) * Math.min(4, n)) * 2 + .03, Z + az * a + ax * b, Math.atan2(-az, ax) + Math.PI, 2); } return; }
    const yaw = v[3], c = Math.cos(yaw), q = Math.sin(yaw), slope = (r: number) => { p.sa = (h(x + c * r, z - q * r) - h(x - c * r, z + q * r)) / 2 / r; p.sb = (h(x + q * r, z + c * r) - h(x - q * r, z - c * r)) / 2 / r; }, up = kind === 1 ? .01 : KERB;
    if (kind === 2) { if (near) vans.push(v[1], v[2], yaw, seed); return; } p.yaw(x, h(x, z) + up, z, yaw); slope(kind === 1 ? 2.4 : .6);
    if (kind === 1) { K.skip(p, seed, near); if (near) { corners(x, z, c, q, 1.15, 2.8); crew.push(x + c * 0 - s.o[0] * 1.9, h(x - s.o[0] * 1.9, z - s.o[1] * 1.9) + KERB, z - s.o[1] * 1.9, Math.atan2(s.o[0], s.o[1]), 3); } }
    else if (kind === 3) { p.sa = p.sb = 0; p.oy = Math.max(h(x + c * .5, z - q * .5), h(x - c * .5, z + q * .5), h(x, z)) + KERB; p.shade = .5; if (near) p.paint(0x8a6f4d, 5).box(-.5, -.3, -.5, .5, 0, .5, 51); K.toilet(p, seed, near); if (near) corners(x, z, c, q, .55, .6); }
    else if (kind === 4) { K.timber(p, 2.44, .55 + rnd(seed, 1) * .4, seed); if (near) { corners(x, z, c, q, 1.22, .52); crew.push(x + s.u[0] * 1.9, h(x + s.u[0] * 1.9, z + s.u[1] * 1.9) + KERB, z + s.u[1] * 1.9, Math.atan2(-s.u[0], -s.u[1]), 3); } }
    else if (kind === 5) { if (near) for (const a of [-.9, 0, .9]) { p.yaw(x + c * a, h(x + c * a, z - q * a) + KERB, z - q * a, yaw); K.cone(p); } }
    else if (kind === 6) { K.bags(p, seed); if (near) corners(x, z, c, q, .9, .45); }
  });
}
