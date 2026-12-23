/** Trees. Near ones are whole models, one draw for each model in view; further off all of them share one draw of light models; beyond that pictures (far.ts). See docs/trees.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { hire } from '../../core/net'; import { MODELS } from './models'; import { lean } from '../../core/image'; import { F, type Placed } from './place'; import { treeMaterial, maps, twice, type Maps } from './material'; import type { Loaded } from './load.worker'; import { Brush, Under } from './under'; import { tier } from '../../core/tiers'; import { bake, crowd, farMaterial, keep, type Sheet } from './far';
/** Metres (for a tree 9 m high; taller ones reach further) at which a whole model gives way to a light one, and a light one to a picture; each over a band where the next one comes in whole before the last one goes (no holes, no pops). */
export const TUNE = { near: 27, nearBand: 5, light: 88, lightBand: 12, shadow: 48 };
const CAP0 = 220, CAP1 = 3000, live = new Map<Placed, THREE.Mesh | null>(), planes: number[] = new Array(24).fill(0), m4 = new THREE.Matrix4();
let ctx: Ctx, data: Loaded | null = null, map: Maps, root: THREE.Group, near: (Batch | null)[] = [], light: Batch, shade: Batch, nearMat: any, sheet: Sheet, farMat: any, under: InstanceType<typeof Under>[] = [];
export const stats = { near: 0, light: 0, shade: 0, far: 0, ms: 0 };
/** A growing list of trees for one draw. */
class Batch {
  n = 0; a: Float32Array; b: Float32Array; c: Float32Array; at: THREE.InstancedBufferAttribute[]; mesh: THREE.Mesh; /** its shapes, drawn before */ first: THREE.Mesh | null = null; g: THREE.InstancedBufferGeometry;
  constructor(g: THREE.InstancedBufferGeometry, mat: any, private cap: number, name: string) {
    this.g = g; this.a = new Float32Array(cap * 4); this.b = new Float32Array(cap * 4); this.c = new Float32Array(cap * 4); this.at = [this.a, this.b, this.c].map((v, k) => { const q = new THREE.InstancedBufferAttribute(v, 4); q.setUsage(THREE.StreamDrawUsage); g.setAttribute('i' + 'ABC'[k], q); return q; });
    g.instanceCount = 0; this.mesh = new THREE.Mesh(g, mat); this.mesh.name = name; this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.visible = false; root.add(this.mesh); if (mat.userData.first) { this.first = twice(this.mesh, mat.userData.first); this.first.visible = false; root.add(this.first); }
  }
  put(s: Float32Array, o: number, fade: number) { if (this.n >= this.cap) return; const k = this.n++ * 4, { a, b, c } = this; a[k] = s[o]; a[k + 1] = s[o + 1]; a[k + 2] = s[o + 2]; a[k + 3] = s[o + 3]; b[k] = s[o + 4]; b[k + 1] = s[o + 5]; b[k + 2] = s[o + 6]; b[k + 3] = s[o + 7]; c[k] = s[o + 8]; c[k + 1] = s[o + 9]; c[k + 2] = s[o + 10]; c[k + 3] = fade; }
  done(two: boolean) { this.mesh.visible = this.n > 0; if (this.first) { this.first.visible = two && this.n > 0; const m = this.mesh.material as THREE.Material; if (m.depthWrite === two) m.depthWrite = !two; } this.g.instanceCount = this.n; if (this.n) for (const q of this.at) { q.clearUpdateRanges(); q.addUpdateRange(0, this.n * 4); q.needsUpdate = true; } }
}
function whole(m: number): Batch {
  const v = data!.near[m], g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(v.pos, 3)); g.setAttribute('nor', new THREE.BufferAttribute(v.nor, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(v.uv, 2)); g.setAttribute('misc', new THREE.BufferAttribute(v.misc, 4, true)); g.setIndex(new THREE.BufferAttribute(v.index, 1)); const b = new Batch(g, nearMat, CAP0, `tree ${MODELS[m].name}`); b.mesh.receiveShadow = true; return b;
}
async function start(l: Loaded) {
  data = l; map = maps(l); l.color = l.normal = new Uint8Array(0); l.table = new Float32Array(0); /* the textures have them, and let go of them later */ nearMat = treeMaterial(ctx, map, false); const four = () => { const g = new THREE.InstancedBufferGeometry(), n = l.stride, ix = new Uint16Array(n / 4 * 6); for (let q = 0; q < n / 4; q++) ix.set([q * 4, q * 4 + 1, q * 4 + 2, q * 4 + 1, q * 4 + 3, q * 4 + 2], q * 6); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setIndex(new THREE.BufferAttribute(ix, 1)); return g; };
  light = new Batch(four(), treeMaterial(ctx, map, true), CAP1, 'trees, light'); light.mesh.receiveShadow = true; shade = new Batch(four(), treeMaterial(ctx, map, true, true), CAP1, 'trees, shadow'); shade.mesh.castShadow = true;
  // drawn only while a shadow map is being drawn
  shade.mesh.layers.test = () => !!(ctx.scene.overrideMaterial as any)?.isShadowPassMaterial; near = MODELS.map(() => null);
  // phones: all near trees share one shader; made now, not when the first one comes near in the middle of a ride. `done` first: writing depth or not is part of what makes a shader another one
  if (lean.on) { const b = near[0] = whole(0), o = new THREE.Mesh(b.g, nearMat); b.done(tier(ctx).twice); o.name = 'tree, early'; o.receiveShadow = true; o.frustumCulled = false; (ctx as any).warm.early(o); }
  { const c = ctx as any; if (c.staged && !c.curtain) for (const t of [map.color, map.normal]) await c.warm.bring(t); }
  sheet = await bake(ctx, map, l, () => { const c = ctx as any; if (c.staged && !c.curtain) return new Promise(ok => requestAnimationFrame(ok)); }); farMat = farMaterial(ctx, sheet, TUNE); for (const p of live.keys()) far(p); if (ctx.quality !== 'low') { under = [new Under(ctx, map, live), new Brush(ctx, map, live)]; root.add(...under.map(u => u.mesh)); }
}
function far(p: Placed) { const m = crowd(p, farMat); root.add(m); live.set(p, m); }
function drop(p: Placed) { const m = live.get(p); if (m) { root.remove(m); m.geometry.dispose(); } live.delete(p); }
function sort() {
  const t0 = performance.now(), cam = ctx.camera, e = cam.position; cam.updateMatrixWorld(); const v = m4.multiplyMatrices(cam.projectionMatrix, m4.copy(cam.matrixWorld).invert()).elements;
  for (let k = 0; k < 4; k++) { const s = k & 1 ? -1 : 1, r = k >> 1, x = v[3] + s * v[r], y = v[7] + s * v[4 + r], z = v[11] + s * v[8 + r], w = v[15] + s * v[12 + r], l = Math.hypot(x, y, z); planes[k * 4] = x / l; planes[k * 4 + 1] = y / l; planes[k * 4 + 2] = z / l; planes[k * 4 + 3] = w / l; }
  light.n = shade.n = 0; stats.far = 0; for (const b of near) if (b) b.n = 0; const far = (TUNE.light + TUNE.lightBand) * 1.9;
  for (const [t, m] of live) {
    const s = t.at, x0 = Math.floor(s[0] / 256) * 256, z0 = Math.floor(s[2] / 256) * 256, d0 = Math.hypot(Math.max(x0 - e.x, 0, e.x - x0 - 256), Math.max(z0 - e.z, 0, e.z - z0 - 256));
    if (m) { m.visible = d0 > TUNE.light * .8 - 362 || e.y - t.lo > 60; m.castShadow = d0 < 470; const g = m.geometry as THREE.InstancedBufferGeometry, k = Math.max(keep(d0), .05); g.instanceCount = Math.min(t.n, t.fixed + Math.ceil((t.n - t.fixed) * Math.min(1, (k - .05) / .95) * 1.03 + 4)); if (m.visible) stats.far += g.instanceCount; }
    if (d0 > far) continue;
    for (let o = 0, end = t.n * F; o < end; o += F) {
      const dx = s[o] - e.x, dz = s[o + 2] - e.z, h2 = dx * dx + dz * dz; if (h2 > far * far) continue; const M = MODELS[s[o + 6]], H = M.h * s[o + 4], R = Math.max(M.r * s[o + 5], H / 2) + 1, dy = Math.max(0, Math.abs(s[o + 1] + H / 2 - e.y) - H / 2), d = Math.sqrt(h2 + dy * dy), k = reach(H), D1 = TUNE.light * k, D0 = TUNE.near * (.7 + .3 * k); if (d > D1 + TUNE.lightBand * k) continue;
      if (d < TUNE.shadow * k) shade.put(s, o, 1);
      const cy = s[o + 1] + H / 2; let seen = true; for (let q = 0; q < 16 && seen; q += 4) if (planes[q] * s[o] + planes[q + 1] * cy + planes[q + 2] * s[o + 2] + planes[q + 3] < -R) seen = false; if (!seen) continue;
      const f0 = 1 - Math.min(1, Math.max(0, (d - D0) / TUNE.nearBand)); if (f0 > 0) (near[s[o + 6]] ??= whole(s[o + 6])).put(s, o, Math.min(1, f0 * 2)); if (f0 < 1) light.put(s, o, Math.min(1, f0 > 0 ? (1 - f0) * 2 : 2 - 2 * Math.max(0, (d - D1) / (TUNE.lightBand * k))));
    }
  }
  const two = tier(ctx).twice; stats.near = 0; for (const b of near) if (b) { b.done(two); stats.near += b.n; } light.done(two); shade.done(two); stats.light = light.n; stats.shade = shade.n; stats.ms = stats.ms * .95 + (performance.now() - t0) * .05;
}
/** Tall trees stay whole for longer. */
export const reach = (H: number) => Math.min(1.9, Math.max(.8, H / 9));
export const feature: Feature = {
  name: 'trees', init(c) {
    ctx = c; Object.assign(TUNE, tier(c).trees); c.on('quality', () => { Object.assign(TUNE, tier(c).trees); farMat?.userData.set(); }); root = new THREE.Group(); root.name = 'trees'; ctx.scene.add(root);
    ctx.wait(new Promise<void>((ok, no) => { const w = hire(() => new Worker(new URL('./load.worker.ts', import.meta.url), { type: 'module' })); w.onmessage = e => { w.terminate(); if (e.data.error) return no(e.data.error); start(e.data.ok).then(ok, no); }; w.onerror = e => no(e.message); w.postMessage({ base: new URL('trees/', document.baseURI).href, small: lean.on }); })); Object.assign(feature, { stats, TUNE, live, MODELS, far, drop, sheet: () => sheet, farMat: () => farMat, under: () => under });
  },
  tile(t) { const p: Placed | null = t.built.trees; if (!p) return; live.set(p, null); if (farMat) far(p); return { dispose() { drop(p); } }; },
  frame() { if (!data) return; sort(); for (const u of under) if (tier(ctx).under) u.frame(); else u.mesh.visible = false; }
};
