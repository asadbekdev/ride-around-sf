/** Paint on the city's walls: tags, throw-ups, stickers, rolled-over patches and the murals of the Mission's alleys. Where each piece goes was worked out beforehand (pipeline/x_tags.py), so all of it is one draw and the page does nothing but choose how far it is seen. See docs/tags.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { loadPacked } from '../../core/pack'; import { material, pictures, planks } from './material'; import { T } from '../../core/tile'; import atlas from './atlas.json';
const REACH = { high: 190, mid: 115, low: 60 }, C = 64; let mesh: THREE.Mesh | undefined, near = new Set<number>(), tick = 0, reach: { value: number };
/** Board fences: one mesh; what of them is solid, by tile; the squares from where they may be seen. */
let fence: THREE.Mesh | undefined; const stops = new Map<string, number[]>(), yards = new Set<number>(), WOOD = [[.2, .17, .14], [.26, .23, .19], [.17, .11, .075], [.05, .1, .08], [.42, .4, .36], [.25, .15, .085]];
function fences(f: Float32Array, wood: Uint8Array) {
  const P: number[] = [], N: number[] = [], U: number[] = [], K: number[] = [], I: number[] = [];
  for (let k = 0; k < wood.length; k++) {
    const [x0, z0, x1, z1, y0, y1] = f.subarray(k * 6, k * 6 + 6), l = Math.hypot(x1 - x0, z1 - z0), dx = (x1 - x0) / l, dz = (z1 - z0) / l, nx = -dz, nz = dx, c = WOOD[wood[k]], H = y1 - y0; // to the left of its line lies the alley
    const quad = (n: number[], q: number[][], uv: number[][]) => { const o = P.length / 3; q.forEach(([u, y, d], i) => { P.push(x0 + dx * u + nx * d, y0 + y, z0 + dz * u + nz * d); N.push(...n); U.push(...uv[i]); K.push(c[0], c[1], c[2]); }); I.push(o, o + 1, o + 2, o, o + 2, o + 3); };
    const box = (u0: number, u1: number, a: number, b: number, d0: number, d1: number) => { quad([nx, 0, nz], [[u0, a, d1], [u1, a, d1], [u1, b, d1], [u0, b, d1]], [[u0, a], [u1, a], [u1, b], [u0, b]]); quad([-nx, 0, -nz], [[u1, a, d0], [u0, a, d0], [u0, b, d0], [u1, b, d0]], [[u1, a], [u0, a], [u0, b], [u1, b]]); quad([0, 1, 0], [[u0, b, d1], [u1, b, d1], [u1, b, d0], [u0, b, d0]], [[.03, b], [.05, b], [.05, b], [.03, b]]); quad([dx, 0, dz], [[u1, a, d1], [u1, a, d0], [u1, b, d0], [u1, b, d1]], [[.03, a], [.1, a], [.1, b], [.03, b]]); quad([-dx, 0, -dz], [[u0, a, d0], [u0, a, d1], [u0, b, d1], [u0, b, d0]], [[.03, a], [.1, a], [.1, b], [.03, b]]); };
    box(0, l, 0, H, -.05, 0); box(-.03, l + .03, H, H + .035, -.08, .04); if (k && f[k * 6 - 4] === x0 && f[k * 6 - 3] === z0) box(-.05, .05, 0, H + .01, -.15, -.05);
    const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2, i = Math.floor(mx / T), j = Math.floor(mz / T), key = `${i}_${j}`; if (!stops.has(key)) stops.set(key, []); stops.get(key)!.push(x0 - i * T, z0 - j * T, x1 - i * T, z1 - j * T, .1); for (let p = -4; p <= 4; p++) for (let q = -4; q <= 4; q++) yards.add((Math.floor(mx / C) + p) * 4096 + Math.floor(mz / C) + q);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('wood', new THREE.Float32BufferAttribute(K, 3)); g.setIndex(I); return g;
}
const cell = (x: number, z: number) => Math.floor(x / C) * 4096 + Math.floor(z / C);
export const feature: Feature = {
  name: 'tags',
  async init(ctx: Ctx) {
    const [d, pics] = await Promise.all([loadPacked(new URL('tags/tags.bin', document.baseURI).href), pictures(ctx.quality === 'low')]), a = d.a as Record<string, any>, n = d.meta.n as number, F = new Float32Array(n * 16), [W, H] = atlas.size;
    for (let k = 0; k < n; k++) {
      const o = k * 16, bits = a.slat[k], pic = a.pic[k], big = pic >= 128, flip = bits & 4; F[o] = a.pos[k * 3]; F[o + 1] = a.pos[k * 3 + 1]; F[o + 2] = a.pos[k * 3 + 2]; F[o + 3] = a.yaw[k] / 32767 * Math.PI; F[o + 4] = a.size[k * 2] / 1000; F[o + 5] = a.size[k * 2 + 1] / 1000; F[o + 6] = a.tilt[k] / 1000; F[o + 7] = bits;
      if (big) { F[o + 8] = a.crop[k * 4] / 255; F[o + 9] = a.crop[k * 4 + 3] / 255; F[o + 10] = a.crop[k * 4 + 2] / 255; F[o + 11] = a.crop[k * 4 + 1] / 255; } else { const [x, y, w, h] = atlas.at[pic]; F[o + 8] = (flip ? x + w : x) / W; F[o + 9] = (y + h) / H; F[o + 10] = (flip ? x : x + w) / W; F[o + 11] = y / H; }
      F[o + 12] = a.c1[k]; F[o + 13] = a.c2[k]; F[o + 14] = a.phase[k] / 127; F[o + 15] = big ? -1 - (pic - 128) : a.roll[k] / 1000; const i = Math.floor(F[o] / C), j = Math.floor(F[o + 2] / C); for (let p = -3; p <= 3; p++) for (let q = -3; q <= 3; q++) near.add((i + p) * 4096 + j + q);
    }
    const g = new THREE.InstancedBufferGeometry(), b = new THREE.InstancedInterleavedBuffer(F, 16, 1); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0]), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); 'abcd'.split('').forEach((s, k) => g.setAttribute(s, new THREE.InterleavedBufferAttribute(b, 4, k * 4))); g.instanceCount = n;
    const M = material(pics); reach = M.reach; reach.value = REACH[ctx.quality]; mesh = new THREE.Mesh(g, M.m); mesh.name = 'tags'; mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.renderOrder = 1; mesh.matrixAutoUpdate = false; ctx.scene.add(mesh); ctx.on('quality', () => { reach.value = REACH[ctx.quality]; });
    fence = new THREE.Mesh(fences(a.fence, a.wood), planks()); fence.name = 'yard fences'; fence.receiveShadow = fence.castShadow = true; fence.frustumCulled = false; fence.matrixAutoUpdate = false; ctx.scene.add(fence);
  },
  tile(t, ctx) { const s = stops.get(`${t.i}_${t.j}`); if (s) ctx.world.solid(t, 'yard fences', new Float32Array(s)); },
  frame(_, ctx) { if (!mesh || tick++ % 20) return; const c = cell(ctx.camera.position.x, ctx.camera.position.z); mesh.visible = near.has(c); if (fence) fence.visible = yards.has(c); }
};
