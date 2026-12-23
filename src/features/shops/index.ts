/** Shops: fronts, windows with rooms behind them, signs with invented names, things on the pavement. plan.ts decides, look.ts chooses, front.ts draws (worker), material.ts paints. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { json } from '../../core/net'; import type { Solid } from '../../core/world'; import { geometry } from '../../core/mesh'; import { T } from '../../core/tile'; import { maps, materials } from './material'; import { away, evening } from './clock'; import { NEVER, RUN } from './turns';
let m: ReturnType<typeof materials>; interface Near { x: number; z: number; solids: Solid[]; /** For each solid the turn at which it is taken in, -1 = stays. */ turns: Int8Array; body: THREE.Mesh } const near = new Set<Near>(), held: Solid[] = []; let tick = 0;
import { tier } from '../../core/tiers';
/** Tables, planters and crates close to the rider can be bumped into. */
function hold(ctx: Ctx) { for (const s of held) ctx.world.moving.delete(s); held.length = 0; const { x, z } = ctx.ride; for (const n of near) { if (x < n.x - 24 || x > n.x + T + 24 || z < n.z - 24 || z > n.z + T + 24) continue; for (let k = 0; k < n.solids.length; k++) { const s = n.solids[k]; if ((n.turns[k] < 0 || !away(n.turns[k])) && Math.abs(s.x - x) < 16 && Math.abs(s.z - z) < 16) { held.push(s); ctx.world.moving.add(s); } } } }
/** Fruit stands of the market feature (x, z of their back, way out x z, half width). Where one stands the shop leaves its own crates away. Without that feature there are none. */
let stands: number[][] = [];
async function market(ctx: Ctx) { const only = ctx.params.get('only')?.split(','), skip = ctx.params.get('skip')?.split(','); if ((only && !only.includes('market')) || skip?.includes('market')) return; try { const m = await json(new URL('market/market.json', document.baseURI)), kind = m.kinds.indexOf('stand'); stands = Object.values<number[][]>(m.tiles).flat().filter(s => s[0] === kind).map(([, x, z, yaw, w]) => [x, z, Math.sin(yaw), Math.cos(yaw), w / 2]); } catch { /* no market */ } }
const taken = (x: number, z: number, nx: number, nz: number, half: number) => stands.some(([X, Z, sx, sz, w]) => { const dx = x - X, dz = z - Z; return sx * nx + sz * nz > .8 && Math.abs(dx * sx + dz * sz) < 1.6 && Math.abs(dx * sz - dz * sx) < w + half - .1; });
/** Gives every run of crates its turn; those behind a stand get the one that never comes. Before the corners go to the card. */
function runs(b: any): Int8Array {
  const R: Float32Array = b.crates, turns = new Int8Array(b.solids.length / 3).fill(-1); for (let k = 0; k < R.length; k += RUN) { let t = R[k]; if (stands.length && taken(R[k + 7], R[k + 8], R[k + 9], R[k + 10], R[k + 11])) { t = NEVER; const N = b.joinery.attrs.normal.array, X = b.letters?.attrs.fx.array; for (let v = R[k + 1]; v < R[k + 2]; v++) N[v * 4 + 3] |= NEVER; if (X) for (let v = R[k + 3]; v < R[k + 4]; v++) X[v * 4 + 3] = NEVER + 1; } turns.fill(t, R[k + 5], R[k + 6]); } return turns;
}
export const feature: Feature = {
  name: 'shops',
  async init(ctx) { const [p] = await Promise.all([maps(), market(ctx)]); m = materials(p, ctx.u as any); (feature as any).m = m; },
  tile(t, ctx) {
    const b = t.built.shops; if (!b?.joinery) return; const turns = b.crates && b.solids ? runs(b) : new Int8Array(0), g = new THREE.Group(); g.position.set(t.data.x0, 0, t.data.z0); const body = new THREE.Mesh(geometry(b.joinery), m.joinery); body.receiveShadow = true; g.add(body); let n: Near | null = null;
    if (b.glass) { const a = new THREE.Mesh(geometry(b.glass), m.glass); a.receiveShadow = true; g.add(a); } if (b.letters) { const a = new THREE.Mesh(geometry(b.letters), m.letters); a.receiveShadow = true; a.renderOrder = 2; g.add(a); }
    if (b.solids) { const a = b.solids, solids: Solid[] = []; for (let k = 0; k < a.length; k += 3) solids.push({ x: a[k], z: a[k + 1], r: a[k + 2], kind: 'cafe' }); near.add(n = { x: t.data.x0, z: t.data.z0, solids, turns, body }); } void ctx; return { object: g, dispose() { if (n) near.delete(n); g.traverse((o: any) => o.geometry?.dispose()); } };
  },
  frame(dt, ctx) { const c = ctx.camera; evening(ctx, dt); m.pix.value = 2 * Math.tan(c.fov * Math.PI / 360) / ctx.renderer.domElement.height; if (tick++ % 12) return; hold(ctx); const r = tier(ctx).shops; for (const n of near) n.body.castShadow = Math.hypot(Math.max(n.x - c.position.x, 0, c.position.x - n.x - T), Math.max(n.z - c.position.z, 0, c.position.z - n.z - T)) < r; }
};
