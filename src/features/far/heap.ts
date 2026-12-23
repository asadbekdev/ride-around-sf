/** A heap of small things in one draw call: all their numbers lie in textures, and a short list, made anew whenever the view changes, names the ones that can be seen. They lie sorted by tile, so the list is made of whole runs, nearest first: out of the picture, behind the houses of the street, behind a hill, or replaced by a standing tile = not drawn at all. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { T } from '../../core/tile'; import type { Mask } from './shared'; import type { Unseen } from '../../core/unseen';
const { attribute, textureLoad, ivec2, int } = TSL as any, WIDE = 1024;
export interface Run { /** first and number in the list */ from: number; n: number; /** tile */ i: number; j: number; x0: number; z0: number; x1: number; z1: number; lo: number; top: number; /** Drawn over a standing tile too, from this distance on. */ over?: number }
/** Numbers of all things, four each, as a texture for the vertex shader. */
export function table(a: Float32Array | Uint8Array): THREE.DataTexture {
  const h = Math.ceil(a.length / 4 / WIDE), d = new (a.constructor as any)(WIDE * h * 4); d.set(a); const t = new THREE.DataTexture(d, WIDE, h, THREE.RGBAFormat, a instanceof Float32Array ? THREE.FloatType : THREE.UnsignedByteType); t.needsUpdate = true; return t;
}
const ID = () => attribute('id', 'float'), PLACE = () => { const k = int(ID().abs().sub(.5)); return ivec2(k.bitAnd(WIDE - 1), k.shiftRight(10)); };
/** For the vertex shader: this thing's four numbers from a table; 1 when a tile stands where it is. */
export const read = (t: THREE.Texture) => textureLoad(t, PLACE()), stands = () => ID().lessThan(0);
const MARGIN = 7, STEP = 9;
export class Heap {
  mesh: THREE.Mesh; drawn = 0; /** Fewer of them all, 0..1, where `share` thins them out anyway. */ less = 1; private geo = new THREE.InstancedBufferGeometry(); private ids: THREE.InstancedBufferAttribute; private F = new THREE.Frustum(); private M = new THREE.Matrix4(); private wide = new THREE.PerspectiveCamera(); private box = new THREE.Box3(); private q = new THREE.Quaternion(0, 0, 0, 0); private p = new THREE.Vector3(1e9, 0, 0); private was = ''; private order: Int32Array; private far: Float32Array;
  /** share: how many of a run's things are drawn, by distance. */
  constructor(base: THREE.BufferGeometry, mat: THREE.Material, private runs: Run[], count: number, private mask: Mask, private share: ((d: number) => number) | null = null, private reach = 1e9) {
    this.geo.index = base.index; for (const k in base.attributes) this.geo.setAttribute(k, base.attributes[k]); this.ids = new THREE.InstancedBufferAttribute(new Float32Array(count), 1); this.ids.setUsage(THREE.StreamDrawUsage); this.geo.setAttribute('id', this.ids); this.geo.instanceCount = 0;
    this.mesh = new THREE.Mesh(this.geo, mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.renderOrder = 1; this.order = new Int32Array(runs.length); this.far = new Float32Array(runs.length);
  }
  look(cam: THREE.PerspectiveCamera, unseen?: Unseen) {
    const key = `${this.less} ${this.mask.tex.version} ${unseen?.version} ${cam.fov} ${cam.aspect}`; if (key === this.was && cam.position.distanceToSquared(this.p) < STEP * STEP && cam.quaternion.angleTo(this.q) < MARGIN * .8 * Math.PI / 180) return; this.was = key; this.p.copy(cam.position); this.q.copy(cam.quaternion);
    const w = this.wide, tan = (a: number) => Math.tan(a), half = cam.fov * Math.PI / 360, m = MARGIN * Math.PI / 180, side = Math.atan(tan(half) * cam.aspect); w.fov = (half + m * 1.4) * 360 / Math.PI; w.aspect = tan(Math.min(1.5, side + m * 1.4)) / tan(half + m * 1.4); w.near = .1; w.far = 1e5; w.position.copy(cam.position); w.quaternion.copy(cam.quaternion); w.updateMatrixWorld(); w.updateProjectionMatrix(); const { F, box } = this; F.setFromProjectionMatrix(this.M.multiplyMatrices(w.projectionMatrix, w.matrixWorldInverse));
    const { x, y, z } = cam.position, { order, far, runs, reach } = this; let c = 0; for (let k = 0; k < runs.length; k++) {
      const r = runs[k], dx = Math.max(r.x0 - x, 0, x - r.x1), dz = Math.max(r.z0 - z, 0, z - r.z1), d = Math.sqrt(dx * dx + dz * dz); if (d > reach) continue; if (this.mask.has(r.i, r.j) && (r.over === undefined || Math.max(d, y - r.top) + T * 1.5 < r.over)) continue;
      box.min.set(r.x0 - STEP, r.lo - 4 - STEP, r.z0 - STEP); box.max.set(r.x1 + STEP, r.top + STEP, r.z1 + STEP); if (d < 20000 && !F.intersectsBox(box) || unseen?.behind(r.x0, r.z0, r.x1, r.z1, r.top)) continue; far[k] = d; order[c++] = k;
    }
    const list = order.subarray(0, c).sort((a, b) => far[a] - far[b]), a = this.ids.array as Float32Array; let n = 0; for (const k of list) { const r = runs[k], s = this.mask.has(r.i, r.j) ? -1 : 1, e = this.share ? Math.floor(r.n * this.share(Math.max(far[k], y * .7)) * this.less + r.from * .618 % 1 * .999) : r.n; for (let q = 0; q < e; q++) a[n++] = (r.from + q + 1) * s; }
    this.geo.instanceCount = this.drawn = n; this.mesh.visible = n > 0; this.ids.clearUpdateRanges(); this.ids.addUpdateRange(0, n); this.ids.needsUpdate = true;
  }
}
