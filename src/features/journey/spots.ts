/** Finds the place on a street where the rider will stand, and the way the camera comes down to it. */
import type { Ctx } from '../../core/types'; import type { Edge } from '../../core/graph'; import { ROAD, WATER } from '../../core/tile';
export interface Stand { x: number; z: number; yaw: number; edge?: Edge; s: number; dir: 1 | -1; /** How far to the right of the middle line of the edge. */ off: number }
const ANY = (e: Edge) => e.ride && !e.tunnel && !/motorway/.test(e.cls);
/** On the right-hand side of the nearest street, clear of the crossing. look (radians) picks the direction when the street has two. on: the street it has to be, if that is near; back: so many metres before the place, to see it ahead. */
export function stand(ctx: Ctx, x: number, z: number, look?: number, on?: string, back = 0): Stand {
  const G = ctx.graph; let best = null as ReturnType<typeof G.nearest>; const ok = (e: Edge) => ANY(e) && !/path|cycleway|pedestrian/.test(e.cls); for (const test of on ? [(e: Edge) => ok(e) && e.name === on, ok, ANY] : [ok, ANY]) for (const r of [0, 60, 130, 260]) { if (best) break; const n = r ? Math.ceil(r / 60) : 0; for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) { const s = G.nearest(x + i * 60, z + j * 60, 60, test); if (!s) continue; s.dist = Math.hypot(s.x - x, s.z - z); if (!best || s.dist < best.dist) best = s; } }
  if (!best) return { x, z, yaw: look ?? ctx.ride.yaw, s: 0, dir: 1, off: 0 }; const e = best.edge; const fair = (s: number) => e.len > e.sa + e.sb + 14 ? Math.min(Math.max(s, e.sa + 7), e.len - e.sb - 7) : e.len / 2; let s = fair(best.s), p = G.along(e, s), way = Math.atan2(p.dx, -p.dz); const side = (z - best.z) * p.dx - (x - best.x) * p.dz; let dir: 1 | -1 = 1; if (!e.oneway) dir = look !== undefined ? (Math.cos(way - look) >= 0 ? 1 : -1) : side >= 0 ? 1 : -1; if (back) { s = fair(best.s - back * dir); p = G.along(e, s); way = Math.atan2(p.dx, -p.dz); } const off = e.oneway ? (e.wr - e.wl) / 2 : (dir > 0 ? e.wr : -e.wl) * .45;
  return { x: p.x - p.dz * off, z: p.z + p.dx * off, yaw: way + (dir < 0 ? Math.PI : 0), edge: e, s, dir, off };
}
/** The place d metres back along the streets behind a rider, always taking the straightest way. */
export function behind(ctx: Ctx, at: Stand, d: number): { x: number; z: number; yaw: number; /** Metres past the end of the last street. */ past?: number } {
  const G = ctx.graph; let e = at.edge, s = at.s, dir = at.dir; if (!e) return { x: at.x - Math.sin(at.yaw) * d, z: at.z + Math.cos(at.yaw) * d, yaw: at.yaw, past: d };
  for (let hop = 0; hop < 12; hop++) {
    const room = dir > 0 ? s : e!.len - s; if (room >= d) { const p = G.along(e!, dir > 0 ? s - d : s + d); return { x: p.x, z: p.z, yaw: Math.atan2(p.dx * dir, -p.dz * dir) }; } d -= room; const node: number = dir > 0 ? e!.a : e!.b, p = G.along(e!, dir > 0 ? 0 : e!.len), yaw = Math.atan2(p.dx * dir, -p.dz * dir); let next: Edge | null = null, nd: 1 | -1 = 1, c = .75;
    for (const k of G.out[node]) { const o = G.edges[k]; if (o === e || o.tunnel) continue; const od: 1 | -1 = o.b === node ? 1 : -1, q = G.along(o, od > 0 ? o.len : 0), v = Math.cos(Math.atan2(q.dx * od, -q.dz * od) - yaw); if (v > c) { c = v; next = o; nd = od; } }
    if (!next) return { x: p.x - Math.sin(yaw) * d, z: p.z + Math.cos(yaw) * d, yaw, past: d }; e = next; dir = nd; s = nd > 0 ? e.len : 0;
  }
  return { x: at.x, z: at.z, yaw: at.yaw };
}
/** Once the ground is there: on the road, clear of parked cars, trees and walls, as near as can be to where it was meant. */
export function settle(ctx: Ctx, at: Stand): Stand {
  const W = ctx.world, f = Math.sin(at.yaw), g = -Math.cos(at.yaw), good = (x: number, z: number, road: boolean) => { for (const o of [-.7, 0, .8, 1.8, 3.2, 5]) if (W.collide(x + f * o, z + g * o, .55).hit) return false; const s = W.ground(x, z); return s.cls === ROAD || s.deck || !road && s.cls !== WATER; }, e = at.edge; if (good(at.x, at.z, true)) return at;
  if (e) for (const road of [true, false]) for (const a of [0, 3, -3, 6, -6, 10, -10, 15, -15, 22, -22, 30, -30]) { const s = at.s + a * at.dir; if (s < 2 || s > e.len - 2) continue; const p = ctx.graph.along(e, s); for (const l of [1, .75, .5, .25, 0, -.3]) { const x = p.x - p.dz * at.off * l, z = p.z + p.dx * at.off * l; if (good(x, z, road)) return { ...at, x, z, s, yaw: Math.atan2(p.dx * at.dir, -p.dz * at.dir) }; } }
  return at;
}
