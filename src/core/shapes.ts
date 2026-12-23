/** Buildings of a tile, unpacked one at a time. Used by workers. */
import type { TileData } from './tile'; import { taken } from './taken';
export interface Building { n: number; id: number; /** First ring is the outline, the rest are courtyards. Metres from the tile's corner; walls run so that outside is on the side of (dz, -dx). */ rings: { pts: Float32Array; face: Uint8Array; cover: Float32Array }[]; lo: number; hi: number; /** Height above lo's mean ground. */ h: number; min: number; base: number; top: number; kind: number; year: number; trade: number; levels: number; part: boolean; name?: string; colour?: string; roof?: [string, number] }
export function* buildings(t: TileData): Generator<Building> {
  const a = t.a; if (!a.b_h) return; let p = 0, r = 0;
  for (let n = 0; n < a.b_h.length; n++) {
    const rings: Building['rings'] = []; for (let q = 0; q < a.b_rings[n]; q++) { const c = a.b_ring[r++], pts = new Float32Array(c * 2), face = a.b_face.slice(p, p + c), cover = new Float32Array(c); for (let k = 0; k < c; k++) { pts[k * 2] = a.b_pts[(p + k) * 2] / 50; pts[k * 2 + 1] = a.b_pts[(p + k) * 2 + 1] / 50; cover[k] = a.b_cover[p + k] / 50; } rings.push({ pts, face, cover }); p += c; }
    { const q = rings[0].pts; let x = 0, z = 0; for (let k = 0; k < q.length; k += 2) { x += q[k]; z += q[k + 1]; } if (taken(t.x0 + x * 2 / q.length, t.z0 + z * 2 / q.length)) continue; }
    const lo = a.b_lo[n] / 50, hi = a.b_hi[n] / 50, h = a.b_h[n] / 50, min = a.b_min[n] / 50, mid = (lo + hi) / 2; yield { n, id: a.b_id[n], rings, lo, hi, h, min, base: min > 1 ? mid + min : lo - .4, top: mid + h, kind: a.b_kind[n], year: a.b_year[n], trade: a.b_trade[n], levels: a.b_levels[n], part: !!a.b_part[n], name: t.meta.b_names?.[n], colour: t.meta.b_colours?.[n], roof: t.meta.b_roofs?.[n] };
  }
}
/** Same number for the same building every time: rnd(b.id, 3) in 0..1. */
export const rnd = (id: number, k = 0) => { let h = Math.imul(id + 1, 374761393) ^ Math.imul(k + 7, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
