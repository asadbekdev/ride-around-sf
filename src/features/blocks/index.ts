/** Offices, towers, shops, workshops, churches, schools and canopies: one mesh a tile, one material for all. See docs/blocks.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { hire } from '../../core/net'; import { geometry } from '../../core/mesh'; import { light, material } from './material'; import { TEX } from './styles'; import { lean } from '../../core/image';
let made: ReturnType<typeof material> | undefined; /** Pixels of a layer; half on a phone. */ const size = () => lean.on ? 512 : 1024;
/** Loads the five wall textures into the layers of one texture. */
async function skins(ctx: Ctx) {
  const w = hire(() => new Worker(new URL('./skins.worker.ts', import.meta.url), { type: 'module' })), urls = Object.keys(TEX).map(n => new URL(`blocks/${n}.webp`, document.baseURI).href), data = await new Promise<Uint8Array>((ok, no) => { w.onmessage = e => ok(e.data); w.onerror = no; w.postMessage({ urls, size: size(), small: lean.on }); }); w.terminate();
  const t = new THREE.DataArrayTexture(data as any, size(), size(), urls.length); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; made!.skins.value = t; const r = ctx.renderer as any; r.era = (r.era | 0) + 1; /* walls that stand already look at it at once (core/warm.ts). The few bytes of the blank one stay: a frame on its way may still hold it */
}
export const feature: Feature = {
  name: 'blocks', init(ctx) { made = material(ctx.u.sunDir); ctx.wait(skins(ctx)); },
  tile(t) { const b = t.built.blocks; if (!b || !made) return; const m = new THREE.Mesh(geometry(b.walls), made.mat); m.name = 'blocks'; m.position.set(t.data.x0, 0, t.data.z0); m.receiveShadow = true; m.castShadow = t.lod === 0 || b.high > 24; return { object: m, dispose() { m.geometry.dispose(); } }; },
  frame(_, ctx) { const u = ctx.u as any, s = u.sunColor?.value, k = u.skyColor?.value; if (s) light.sun.value.setRGB(s.x, s.y, s.z); if (k) light.sky.value.setRGB(k.x, k.y, k.z); const night = u.night?.value ?? 0; light.lamp.value = 3 + 6.5 * night; light.eve.value = 1 + 2.4 * night; /* rooms stand out more once the eye is used to the dark */ }
};
