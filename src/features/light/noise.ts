/** The noise of grain.ts as pictures for the graphics card. Until the worker has it, it is an even grey: no fog banks, no heaps. */
import * as THREE from 'three/webgpu'; import { hire } from '../../core/net'; import { cube, grain } from './grain';
/** deep: also the cube for the heaps of clouds.ts. */
export function noise(N = 256, deep = false) {
  const t = new THREE.DataTexture(new Uint8Array(N * N * 4).fill(127), N, N, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; t.name = 'noise'; t.userData.open = true; /* core/shed.ts: the real one is still to come */
  const got: Record<string, (d: Uint8Array<ArrayBuffer>) => void> = {}, flat = new Promise<void>(ok => { got.flat = d => { t.image.data = d; t.userData.open = false; t.needsUpdate = true; ok(); }; }), space = new Promise<Uint8Array<ArrayBuffer>>(ok => { got.deep = ok; });
  try { const w = hire(() => new Worker(new URL('./noise.worker.ts', import.meta.url), { type: 'module' })); w.onmessage = ({ data: { what, d } }) => got[what](d); w.onerror = e => { console.error('light: noise', e.message); got.flat(grain(N)); if (deep) got.deep(cube()); }; w.postMessage({ N, deep }); } catch { got.flat(grain(N)); if (deep) got.deep(cube()); }
  return { grain: t, flat, space };
}
