/** The route in the address of the page, if there is one: https://ridearoundsf.com/#ride=.. (made at https://ridearoundsf.com/routes/). And where a ride along it begins. */
import type { Ctx } from '../../core/types'; import { stand, type Stand } from '../journey/spots'; import { at, decode } from './way';
export const given = decode(/^#ride=(.+)$/.exec(location.hash)?.[1] ?? '');
/** Another route put into the address of a page that is open: from the beginning. */
if (typeof addEventListener === 'function') addEventListener('hashchange', () => { if (/^#ride=/.test(location.hash)) location.reload(); });
/** In the right-hand lane at the beginning of the route, looking along it; on a path just on the path. From a place on a bridge back to where the bridge begins. Null without a route, or if none of it lies in the city of the game. */
export function begin(ctx: Ctx): Stand | null {
  const w = given, G = ctx.graph; if (!w) return null;
  const bridge = (d: number) => { const p = at(w, Math.min(w.len, Math.max(0, d))); return G.around(p.x, p.z).some(q => { const e = G.edges[q], n = G.on(e, p.x, p.z); return e.bridge && n.dist < 14 && Math.abs(n.dx * p.dx + n.dz * p.dz) > .86; }); };
  /** Ordinary ground: no water, no bridge beside or below. Round the towers of the Golden Gate Bridge the walk swings away from the road: what has a bridge before and behind it is one too. */ const here = (d: number) => { const p = at(w, d); return ctx.world.have.has(`${Math.floor(p.x / 256)}_${Math.floor(p.z / 256)}`) && !bridge(d) && !((bridge(d - 20) || bridge(d - 40)) && (bridge(d + 20) || bridge(d + 40))); };
  let d = w.from; if (!here(d + 12)) { while (d > 0 && !here(d + 12)) d -= 20; if (d <= 0) { d = 0; while (d < w.len && !here(d)) d += 20; if (d >= w.len) return null; } } const s = Math.min(d + 12, w.len - 5), p = at(w, s), yaw = Math.atan2(p.dx, -p.dz), on = ctx.graph.nearest(p.x, p.z, 9, e => e.ride && !e.tunnel);
  if (on && Math.abs(on.dx * p.dx + on.dz * p.dz) > .85) { const l = stand(ctx, p.x, p.z, yaw, on.edge.name); if (l.edge === on.edge && Math.cos(l.yaw - yaw) > .7 && Math.hypot(l.x - p.x, l.z - p.z) < 26) return l; } return { x: p.x, z: p.z, yaw, s: 0, dir: 1, off: 0 };
}
/** The way down to one place, as a way down to another: turned to the street there and lifted to its height. */
export function carry(from: { x: number; z: number; look: number }, to: Stand, up: number) {
  const a = to.yaw - from.look, c = Math.cos(a), s = Math.sin(a); return { pose: <P extends { x: number; y: number; z: number; yaw: number }>(p: P): P => { const x = p.x - from.x, z = p.z - from.z; return { ...p, x: to.x + x * c - z * s, y: p.y + up, z: to.z + x * s + z * c, yaw: p.yaw + a }; }, speed: ([x, y, z]: [number, number, number]): [number, number, number] => [x * c - z * s, y, x * s + z * c] };
}
