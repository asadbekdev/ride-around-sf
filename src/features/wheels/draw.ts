/** Draws all bicycles and scooters that somebody rides or has locked up: one draw for each class of detail, one more for their shadows. */
import * as THREE from 'three/webgpu'; import { loadPacked } from '../../core/pack'; import type { Ctx } from '../../core/types'; import { onlyShadow } from '../rider/stuff'; import { materials, night } from './paint';
export const TOWN = 0, ROAD = 1, ELECTRIC = 2, SCOOTER = 3;
/** Something to draw. rx, rz: rotation.x and .z (order 'YXZ'), like the people on it. steer > 0: to the left. */
export interface Machine { kind: number; x: number; y: number; z: number; yaw: number; rx: number; rz: number; steer: number; /** Radians turned. */ spin: number; crank: number; fade: number; /** Colour + bits, see paint.ts. */ look: number; dust: number; speed: number }
interface Kind { id: string; lods: number[][]; front: number[]; rear: number[]; steer: number[] }
const S = 20, { sin, cos, min, hypot, PI } = Math, TAU = PI * 2;
class List {
  n = 0; data: Float32Array; private buf: THREE.InstancedInterleavedBuffer; private range = { start: 0, count: 0 }; mesh: THREE.Mesh; private g = new THREE.InstancedBufferGeometry();
  constructor(count: number, mat: THREE.Material, private cap: number, name: string) {
    const g = this.g, ix = new Uint16Array(count); for (let k = 0; k < count; k++) ix[k] = k; g.setIndex(new THREE.BufferAttribute(ix, 1)); this.data = new Float32Array(cap * S); this.buf = new THREE.InstancedInterleavedBuffer(this.data, S, 1); this.buf.setUsage(THREE.StreamDrawUsage);
    ['at', 'turn', 'look', 'mesh', 'more'].forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(this.buf, 4, i * 4))); g.setAttribute('position', new THREE.InterleavedBufferAttribute(this.buf, 3, 0)); /* there has to be one; nothing reads it */ this.mesh = new THREE.Mesh(g, mat); this.mesh.name = name; this.mesh.frustumCulled = false; this.mesh.visible = false; g.instanceCount = 0;
  }
  put(m: Machine, x: number, y: number, z: number, l: number[], front: number, d: number) {
    if (this.n === this.cap) return; const o = this.n++ * S, t = this.data, a = m.rx / 2, b = m.yaw / 2, c = m.rz / 2, c1 = cos(a), c2 = cos(b), c3 = cos(c), s1 = sin(a), s2 = sin(b), s3 = sin(c); t[o] = x; t[o + 1] = y; t[o + 2] = z; t[o + 3] = m.fade;
    t[o + 4] = s1 * c2 * c3 + c1 * s2 * s3; t[o + 5] = c1 * s2 * c3 - s1 * c2 * s3; t[o + 6] = c1 * c2 * s3 - s1 * s2 * c3; t[o + 7] = c1 * c2 * c3 + s1 * s2 * s3; // 'YXZ'
    t[o + 8] = m.steer; t[o + 9] = m.spin % TAU; t[o + 10] = m.crank % TAU; t[o + 11] = m.spin * front % TAU; t[o + 12] = l[0]; t[o + 13] = l[1]; t[o + 14] = l[2]; t[o + 15] = m.kind; t[o + 16] = m.look; t[o + 17] = min(1, Math.max(0, m.speed - .8) / 3); t[o + 18] = d; t[o + 19] = m.dust;
  }
  done() { const m = this.mesh; m.visible = this.n > 0; this.g.instanceCount = this.n; if (!this.n) return; this.range.count = this.n * S; const r = this.buf.updateRanges as any[]; r.length = 0; r.push(this.range); this.buf.needsUpdate = true; }
}
const data = (a: any, w: number, h: number, f: any) => { const x = new THREE.DataTexture(a, w, h, f, THREE.FloatType); x.minFilter = x.magFilter = THREE.NearestFilter; x.generateMipmaps = false; x.flipY = false; x.unpackAlignment = 1; x.needsUpdate = true; return x; };
export class Show {
  root = new THREE.Group(); ready = false; kinds: Kind[] = []; /** Metres at which one model gives way to the next, metres of their shadows. */ far = [11, 40]; shade = 48; shown = [0, 0, 0, 0]; private lists: List[] = []; private dark!: List; private ox = 0; private oz = 0; private e!: ArrayLike<number>; private cam!: THREE.PerspectiveCamera; private tx = 1; private ty = 1; private kx = 1; private ky = 1;
  async load(ctx: Ctx) {
    this.root.name = 'wheels'; const { meta, a } = await loadPacked(new URL('wheels/wheels.bin', document.baseURI).href), W = 2048, nv = a.info.length / 2, V = new Float32Array(W * Math.ceil(nv * 2 / W) * 4), I = new Float32Array(W * Math.ceil(a.idx.length / W)); I.set(a.idx); this.kinds = meta.kinds;
    for (let v = 0; v < nv; v++) { const o = v * 8; for (let k = 0; k < 3; k++) V[o + k] = a.pos[v * 3 + k] * meta.scale; V[o + 3] = a.info[v * 2]; let x = a.nor[v * 2] / 127, y = a.nor[v * 2 + 1] / 127; const z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const t = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1); y = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1); x = t; } const l = hypot(x, y, z) || 1; V[o + 4] = x / l; V[o + 5] = y / l; V[o + 6] = z / l; V[o + 7] = a.info[v * 2 + 1] / 255; }
    const mats = materials({ verts: data(V, W, V.length / 4 / W, THREE.RGBAFormat), index: data(I, W, I.length / W, THREE.RedFormat), axles: this.kinds.map(k => new THREE.Vector4(...k.front, ...k.rear)), steer: this.kinds.map(k => new THREE.Vector4(...k.steer, 0)) }, ctx.u.time, ctx.u.sunDir);
    const most = (l: number) => Math.max(...this.kinds.map(k => k.lods[l][2])); this.lists = [new List(most(0), mats.body, 20, 'wheels near'), new List(most(1), mats.body, 48, 'wheels middle'), new List(most(2), mats.body, 80, 'wheels far')]; this.dark = new List(most(1), mats.shade, 40, 'wheels shadow');
    for (const l of this.lists) { l.mesh.receiveShadow = true; this.root.add(l.mesh); } onlyShadow(this.dark.mesh, ctx.scene); this.root.add(this.dark.mesh); this.reach(ctx); ctx.scene.add(this.root); this.ready = true;
  }
  reach(ctx: Ctx) { const q = ctx.quality; this.far = q === 'high' ? [11, 40] : q === 'mid' ? [7, 26] : [4.5, 18]; this.shade = q === 'high' ? 48 : q === 'mid' ? 32 : 15; }
  begin(ctx: Ctx) {
    const c = this.cam = ctx.camera, p = c.position, r = this.root.position, x = Math.round(p.x / 16) * 16, z = Math.round(p.z / 16) * 16; if (r.x !== x || r.z !== z) { r.set(x, 0, z); } this.ox = x; this.oz = z; this.e = c.matrixWorldInverse.elements; this.ty = Math.tan(c.fov * PI / 360); this.tx = this.ty * c.aspect; this.kx = hypot(1, this.tx); this.ky = hypot(1, this.ty); night.value = ctx.night ?? 0; for (const l of this.lists) l.n = 0; this.dark.n = 0;
  }
  add(m: Machine) {
    if (m.fade <= 0) return; const p = this.cam.position, e = this.e, y = m.y + .55, d = hypot(m.x - p.x, y - p.y, m.z - p.z), vx = e[0] * m.x + e[4] * y + e[8] * m.z + e[12], vy = e[1] * m.x + e[5] * y + e[9] * m.z + e[13], vz = -(e[2] * m.x + e[6] * y + e[10] * m.z + e[14]), R = 1.15, seen = vz > -R && Math.abs(vx) < vz * this.tx + R * this.kx && Math.abs(vy) < vz * this.ty + R * this.ky, k = this.kinds[m.kind], x = m.x - this.ox, z = m.z - this.oz, front = k.rear[0] / k.front[0];
    if (d < this.shade && m.fade > .5) this.dark.put(m, x, m.y, z, k.lods[d < 14 ? 1 : 2], front, d); if (seen) this.lists[d < this.far[0] ? 0 : d < this.far[1] ? 1 : 2].put(m, x, m.y, z, k.lods[d < this.far[0] ? 0 : d < this.far[1] ? 1 : 2], front, d);
  }
  end() { this.lists.forEach((l, k) => { this.shown[k] = l.n; l.done(); }); this.shown[3] = this.dark.n; this.dark.done(); }
}
