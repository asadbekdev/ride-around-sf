/** What the page knows and the worker needs: the streets of a tile, and what already stands on its pavements. And the way back: what we put there is solid. */
import type { Ctx } from '../../core/types'; import type { Solid } from '../../core/world'; import { json } from '../../core/net'; import { T } from '../../core/tile'; import { BAGS, CART, HEAPED } from './data';
const HOMES = new Set(['residential', 'unclassified', 'living_street', 'tertiary']);
/** Streets on the ground that pass through a tile, packed as data.ts says. */
export function streets(ctx: Ctx, x0: number, z0: number): Float32Array {
  const G = ctx.graph, all = new Set<number>(), out: number[] = []; for (let x = x0 + 1; x <= x0 + T; x += 51) for (let z = z0 + 1; z <= z0 + T; z += 51) for (const k of G.around(x, z)) all.add(k);
  for (const k of [...all].sort((a, b) => a - b)) { const e = G.edges[k], c = e.cls; if (e.bridge || e.tunnel || !e.ride || /motorway|trunk|service|cycleway|path|pedestrian/.test(c)) continue; const n = e.pts.length / 2; out.push(k, e.len, e.wl, e.wr, e.lanes, (e.oneway ? 1 : 0) | (G.kerb(e, 1) ? 2 : 0) | (G.kerb(e, -1) ? 4 : 0) | (HOMES.has(c) ? 8 : 0) | (e.bike ? 16 : 0) | (e.rail ? 32 : 0), e.sa, e.sb, G.ctl[e.a], G.ctl[e.b], e.walk, n); for (let q = 0; q < n; q++) out.push(e.pts[q * 2] - x0, e.pts[q * 2 + 1] - z0); }
  return new Float32Array(out);
}
const furniture = import.meta.glob('../furniture/index.ts'); let poles: any = null, stands: number[][] = [];
export const standing = {
  /** Poles are the business of features/furniture, stands that of features/market; without them we only know the rest. */
  async load() { await Promise.all([...Object.values(furniture).map(f => f().then((m: any) => { poles = m.feature; }, () => {})), json(new URL('market/market.json', document.baseURI).href).then((m: any) => { stands = (Object.values(m.tiles ?? {}) as number[][][]).flat(); }, () => {})]); },
  /** Discs in and around a tile, metres from its corner: x z radius kind. */
  near(ctx: Ctx, x0: number, z0: number): Float32Array {
    const out: number[] = [], add = (x: number, z: number, r: number, what: number) => { if (x > -4 && z > -4 && x < T + 4 && z < T + 4) out.push(x, z, r, what); };
    for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const s of ((ctx.world.slot(x0 + 1 + i * T, z0 + 1 + j * T) as any)?.near?.round ?? []) as (Solid & { wear?: boolean })[]) if (!s.wear) add(s.x - x0, s.z - z0, s.kind === 'bus_stop' ? 3 : s.kind === 'hydrant' ? 1.2 : Math.max(s.r, .2), s.kind === 'bin' ? 3 : 0);
    for (const p of (poles?.parts ?? []) as Iterable<any>) if (p.x === x0 && p.z === z0) { const s = p.solids; for (let k = 0; k < s.length; k += 3) add(s[k] - x0, s[k + 1] - z0, s[k + 2], Math.abs(s[k + 2] - .13) < .001 ? 1 : Math.abs(s[k + 2] - .15) < .001 ? 2 : 0); }
    for (const m of stands) add(m[1] - x0, m[2] - z0, (m[4] || 1) / 2 + .5, 0); return new Float32Array(out);
  }
};
const known = new WeakSet<object>();
/** Our things join the round bodies of their tile, as market stands and parked scooters do: riders and walkers go round them. */
export function hold(ctx: Ctx, x0: number, z0: number, s: Float32Array) {
  const near = (ctx.world.slot(x0 + 1, z0 + 1) as any)?.near; if (!near || known.has(near)) return; known.add(near);
  for (let k = 0; k < s.length; k += 4) { const x = s[k] + x0, z = s[k + 1] + z0, q = (Math.floor(x / 8) + 4096) * 8192 + Math.floor(z / 8) + 4096, l = near.rcell.get(q), w = s[k + 3]; if (l) l.push(near.round.length); else near.rcell.set(q, [near.round.length]); near.round.push({ x, z, r: s[k + 2], kind: w === CART || w === HEAPED || w === BAGS ? 'bin' : 'bench', wear: true }); }
}
