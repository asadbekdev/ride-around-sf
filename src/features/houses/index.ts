/** The houses of San Francisco. house.ts decides, draw.ts draws (both in a worker), material.ts paints; here they are put on the page. */
import * as THREE from 'three/webgpu'; import { uniform } from '../../core/uniform'; import type { Ctx, Feature } from '../../core/types'; import { geometry } from '../../core/mesh'; import { T } from '../../core/tile'; import { SQUARE } from '../../core/parts'; import { materials, skins } from './material';
import { tier } from '../../core/tiers';
/** near, far: 1 for every square (parts.ts) where the full, the simple houses are drawn. */
interface Pair { x: number; z: number; detail: THREE.Object3D; plain: THREE.Mesh; near: Uint8Array; far: Uint8Array }
let m: ReturnType<typeof materials>, whole = false; const pairs = new Set<Pair>();
function swap(p: Pair, c: THREE.Vector3, r: number) {
  let any = 0; for (let k = 0; k < 16; k++) { const x = whole ? p.x : p.x + (k & 3) * SQUARE, z = whole ? p.z : p.z + (k >> 2) * SQUARE, s = whole ? T : SQUARE, d = Math.hypot(Math.max(x - c.x, 0, c.x - x - s), Math.max(z - c.z, 0, c.z - z - s)); if (p.near[k] ? d > r + 25 : d < r) { p.near[k] ^= 1; p.far[k] ^= 1; } any += p.near[k]; }
  p.detail.visible = any > 0; if (whole) p.plain.material = any ? m.ghost : m.mat;
}
export const feature: Feature = {
  name: 'houses',
  async init(ctx: Ctx) { const tex = await skins(document.baseURI); const u = ctx.u as any; m = materials(tex, { sunDir: u.sunDir, sunColor: u.sunColor ?? uniform(new THREE.Vector3(4, 3.5, 3)), skyColor: u.skyColor ?? uniform(new THREE.Vector3(.3, .4, .6)), night: u.night ?? uniform(0) }); m.ghost.userData.shadowOnly = true; whole = !(ctx.renderer as any).backend.isWebGPUBackend; },
  tile(t, ctx) {
    const b = t.built.houses; if (!b) return; ctx.world.solid(t, 'stairs', b.stairs); const g = new THREE.Group(); g.position.set(t.data.x0, 0, t.data.z0); const plain = new THREE.Mesh(geometry(b.plain), m.mat); plain.receiveShadow = true; g.add(plain); let pair: Pair | null = null;
    if (b.detail) { const d = new THREE.Group(), a = new THREE.Mesh(geometry(b.detail), m.mat); a.receiveShadow = true; d.add(a); if (b.cut) { const c = new THREE.Mesh(geometry(b.cut), m.cut); c.receiveShadow = true; d.add(c); } g.add(d); plain.castShadow = true; pair = { x: t.data.x0, z: t.data.z0, detail: d, plain, near: new Uint8Array(16), far: new Uint8Array(16).fill(1) }; for (const q of d.children) q.userData.want = pair.near; if (!whole) plain.userData.want = pair.far; swap(pair, ctx.camera.position, tier(ctx).houses); pairs.add(pair); }
    return { object: g, dispose() { if (pair) pairs.delete(pair); g.traverse((o: any) => o.geometry?.dispose()); } };
  },
  /** Up to `houses` metres from the camera (to the edge of a square of 64 m, or of the tile without WebGPU) the full houses stand; beyond, the simple ones. */
  frame(_, ctx) { const r = tier(ctx).houses; for (const p of pairs) swap(p, ctx.camera.position, r); }
};
