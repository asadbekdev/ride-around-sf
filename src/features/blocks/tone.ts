/** The colour of the wall over a shop, for the front below: in most streets the paint simply goes on down to the pavement. Same dice as those who draw the wall (apart.ts, build.ts, houses/house.ts). */
import { scheme } from '../houses/house'; import { coat } from './apart'; import { css, ground } from './build'; import { tones, type Real } from './seen'; import type { RGB } from './pen';
/** (nx, nz) way out, x, z: place in the world. null = a big house, dressed by base() in shops/look.ts. */
export function tone(b: Real, nx: number, nz: number, x: number, z: number): { c: RGB; brick: boolean } | null {
  const L = b.look; if (L && b.seen) { const q = tones(L, nx, nz), c = css(q.w); if (c) return { c, brick: q.mt === 'brick' }; }
  if (L?.m === 'a') { const q = coat(L, b.id); return { c: q.col, brick: q.brick }; } if (b.kind < 4) return { c: scheme(b, x, z), brick: false };
  return b.kind === 4 || b.kind === 6 ? ground(b, b.id) : null;
}
