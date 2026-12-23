/** HOW TO SHOW DOORS AND LAMPS (for traffic.ts and index.ts)
 *  fleet.add(kind, x, y, z, turn, q, look, steer, spin, lamps, here, sure, doors)
 *    doors  0 shut .. 1 open, any value between while they move (about 1.4 s from one to the other); only `bus`, `coach` and the driverless taxis have doors that open (KINDS[k].doors says where), others ignore it. All doors of a car move together. For ROBO it is the rear door at the kerb, 65 degrees round its front edge (CAB in kinds.ts), for CYBER the door at the kerb, up and away, for ZOOX the two leaves at the kerb (cabs/*.json).
 *    lamps  bits, see paint.ts: BRAKE 1, LEFT 2, RIGHT 4, LIT 8, RUNNING 16. The blinking is the caller's: set LEFT or RIGHT on and off (as traffic.ts does); hazard lamps = LEFT | RIGHT together (HAZARD), on and off at about 1.45 Hz.
 *           For driverless taxis also STILL 32 (its sensors stand still) and SLOW 64 (they turn slowly, for one that waits at the kerb). Without them they spin. HAIL 128: the dome shows the rider's letters and nobody sits inside. EMPTY 256: nobody sits inside.
 *  Draws any number of cars: collects, frame by frame, who is in view and at what level of detail, and hands each group to the GPU as one instanced mesh. */
import * as THREE from 'three/webgpu'; import { loadPacked } from '../../core/pack'; import { tier } from '../../core/tiers'; import type { Ctx } from '../../core/types'; import type { TileData } from '../../core/tile'; import { alone, KINDS } from './kinds'; import { STRIDE, SIDE, type Parked } from './build'; import { caster, gloss, materials, SLOW, STILL, under, WINDOW } from './paint'; import { picture } from '../../core/picture'; import { HEAD, put, TAIL } from '../../core/beams';
const N = 12;       // numbers per instance: at (4), turn (4), look (4)
/** One instanced mesh with room for more. */
class Group {
  n = 0; cap = 0; data!: Float32Array; private buf!: THREE.InstancedInterleavedBuffer; private range = { start: 0, count: 0 }; mesh: THREE.Mesh; private g: THREE.InstancedBufferGeometry;
  constructor(geo: THREE.BufferGeometry, mat: THREE.Material, start: number, count: number, cap: number, order = 0) { const g = this.g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setDrawRange(start, count); this.room(cap); this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = order; this.mesh.matrixAutoUpdate = false; }
  private room(cap: number) { const old = this.data; this.cap = cap; this.data = new Float32Array(cap * N); if (old) this.data.set(old); this.buf = new THREE.InstancedInterleavedBuffer(this.data, N, 1); ['at', 'turn', 'look'].forEach((k, i) => this.g.setAttribute(k, new THREE.InterleavedBufferAttribute(this.buf, 4, i * 4))); }
  /** Where the next car's numbers go. */
  next() { if (this.n === this.cap) this.room(this.cap * 2); return this.n++ * N; }
  done(o: THREE.Vector3) { const m = this.mesh; m.visible = this.n > 0; if (!this.n) return; this.g.instanceCount = this.n; this.range.count = this.n * N; const r = this.buf.updateRanges as any[]; r.length = 0; r.push(this.range); this.buf.needsUpdate = true; if (!m.matrix.elements || m.position.x !== o.x || m.position.z !== o.z) { m.position.copy(o); m.updateMatrix(); m.matrixWorldNeedsUpdate = true; } }
}
interface Body { sets: Group[]; pane: Group; shade: Group; big: number }
export interface Lot { x: number; z: number; p: Parked | null; data?: TileData }
const M = new THREE.Matrix4(), F = new THREE.Frustum(), S = new THREE.Sphere();
export class Fleet {
  root = new THREE.Group(); lots = new Map<any, Lot>(); private bodies: Body[] = []; private blob!: Group; private o = new THREE.Vector3(); private eye = new THREE.Vector3(); ready = false; /** Metres at which one model gives way to the next. */ far = [21, 78, 250, 900]; shadows = 105; count = { near: 0, all: 0 }; scale = 1;
  private band = .09; private tune(ctx: Ctx) { const q = tier(ctx); this.far = q.cars; this.shadows = q.carShade; this.band = ctx.quality === 'low' ? .012 : .09; gloss.value = ctx.quality === 'low' ? 0 : 1; }
  async load(ctx: Ctx) {
    const base = new URL('cars/', document.baseURI).href, [pack, tex] = await Promise.all([loadPacked(base + 'cars.bin'), picture(base + 'atlas.webp')]); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 8; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter;
    const { a, meta } = pack, mats = materials(tex, meta, ctx.u.time, ctx.u as any), sh = caster(ctx.u.sunDir); this.tune(ctx); ctx.on('quality', () => this.tune(ctx));
    meta.cars.forEach((car: any, i: number) => {
      const big = KINDS[i].len > 6 ? 1.35 : 1, geo = car.lods.map((l: number[], k: number) => {
        const [v, n, s, hard, soft] = l, g = new THREE.BufferGeometry(), pos = new Float32Array(n * 3), hub = new Float32Array(n * 4); for (let q = 0; q < n * 3; q++) pos[q] = a.pos[v * 3 + q] / 4000; g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(a.nrm.slice(v * 4, (v + n) * 4), 4, true)); g.setAttribute('mat', new THREE.BufferAttribute(a.mat.slice(v * 4, (v + n) * 4), 4, true));
        if (k < 2) { g.setAttribute('uv', new THREE.BufferAttribute(a.uv.slice(v * 2, (v + n) * 2), 2, true)); for (let q = 0; q < n; q++) { const w = a.mat[(v + q) * 4] >> 4; if (w) { const h = car.hubs[w - 1]; hub.set([h[0], h[1], h[2], h[4] ?? (w < 3 ? 1 : 2)], q * 4); } } g.setAttribute('hub', new THREE.BufferAttribute(hub, 4)); }
        else { const c = new Uint8Array(a.uv.buffer, a.uv.byteOffset + v * 4, n * 4).slice(), lin = (b: number) => Math.round(255 * Math.pow(b / 255, 2.2)); for (let q = 0; q < c.length; q++) if (q % 4 < 3) c[q] = lin(c[q]); g.setAttribute('col', new THREE.BufferAttribute(c, 4, true)); }
        if (!k) g.setAttribute('tint', new THREE.BufferAttribute(Float32Array.from({ length: n }, (_, q) => car.id === 'electric' ? .9 : car.id === 'bus' ? .42 : alone(i) ? a.mat[(v + q) * 4 + 2] / 255 : car.id === 'coach' ? (a.mat[(v + q) * 4] & 15) === WINDOW ? .86 : .4 : .7), 1));
        g.setIndex(new THREE.BufferAttribute(a.idx.slice(s, s + hard + soft), 1)); return { g, hard, soft };
      });
      const sets = [new Group(geo[0].g, mats.near, 0, geo[0].hard, 16), new Group(geo[1].g, mats.middle, 0, geo[1].hard, 48), new Group(geo[2].g, mats.far, 0, geo[2].hard, 128), new Group(geo[3].g, mats.far, 0, geo[3].hard, 512)], pane = new Group(geo[0].g, mats.pane, geo[0].hard, geo[0].soft, 16, 3), shade = new Group(geo[2].g, sh, 0, geo[2].hard, 48);
      for (const q of sets) q.mesh.receiveShadow = true; sets[3].mesh.receiveShadow = false; pane.mesh.receiveShadow = true; shade.mesh.castShadow = true; this.root.add(...sets.map(q => q.mesh), pane.mesh, shade.mesh); this.bodies.push({ sets, pane, shade, big });
    });
    const quad = new THREE.BufferGeometry(); quad.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, -1, -1, 0, 1, 1, 0, 1, 1, 0, -1]), 3)); quad.setIndex([0, 1, 2, 0, 2, 3]); this.blob = new Group(quad, under(), 0, 6, 256, 1); this.root.add(this.blob.mesh); this.root.name = 'cars'; ctx.scene.add(this.root); this.ready = true;
  }
  begin(cam: THREE.PerspectiveCamera) {
    this.eye.copy(cam.position); this.o.set(Math.round(cam.position.x / 128) * 128, 0, Math.round(cam.position.z / 128) * 128); cam.updateMatrixWorld(); M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); F.setFromProjectionMatrix(M, (cam as any).coordinateSystem, (cam as any).reversedDepth); this.scale = Math.min(1.6, Math.tan(.593) / Math.tan(cam.fov * Math.PI / 360)); this.count.all = this.count.near = 0;
    for (const b of this.bodies) { for (const s of b.sets) s.n = 0; b.pane.n = b.shade.n = 0; } this.blob.n = 0;
  }
  private write(g: Group, x: number, y: number, z: number, fade: number, d: ArrayLike<number>, q: number, look: number, steer: number, spin: number, lamps: number) { const o = g.next(), a = g.data; a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = fade; a[o + 4] = d[q]; a[o + 5] = d[q + 1]; a[o + 6] = d[q + 2]; a[o + 7] = d[q + 3]; a[o + 8] = look; a[o + 9] = steer; a[o + 10] = spin; a[o + 11] = lamps; }
  /** One car in world metres; its turn stands in d from place q on. here: 0..1 while it comes or goes. */
  add(kind: number, x: number, y: number, z: number, d: ArrayLike<number>, q: number, look: number, steer = 0, spin = 0, lamps = 0, here = 1, sure = false, doors = 0) {
    const b = this.bodies[kind], K = KINDS[kind], dx = x - this.eye.x, dy = y - this.eye.y, dz = z - this.eye.z, r = Math.sqrt(dx * dx + dy * dy + dz * dz) / (this.scale * b.big), T = this.far; if (r > T[3] || here <= 0) return; lamps += Math.min(.99, Math.max(0, doors)); /* how far the doors are open rides behind the point */ x -= this.o.x; z -= this.o.z;
    if (r < this.shadows && here > .5) this.write(b.shade, x, y, z, 1, d, q, look, 0, 0, 0);
    if (!sure && r < 200) { S.center.set(dx + this.eye.x, y + K.high * .5, dz + this.eye.z); S.radius = K.len * .56; if (!F.intersectsSphere(S)) return; }
    this.count.all++; if (r < T[2] * 1.1) { const o = this.blob.next(), a = this.blob.data; a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = here * Math.min(1, (T[2] * 1.1 - r) / 60); a[o + 4] = d[q]; a[o + 5] = d[q + 1]; a[o + 6] = d[q + 2]; a[o + 7] = d[q + 3]; a[o + 8] = K.wide / 2 + .22; a[o + 9] = K.len / 2 + .2; }
    let l = 0; while (l < 3 && r > T[l]) l++; const s = b.sets, edge = T[l], w = edge * this.band, k = Math.min(1, (edge - r) / w), out = Math.min(here, l === 3 ? Math.min(1, (edge - r) / 90) : 1);      // k < 1: the next model is coming in
    if (l < 3 && k < 1 && here >= 1) { this.write(s[l], x, y, z, k, d, q, look, steer, spin, lamps); if (!l) { this.count.near++; this.write(b.pane, x, y, z, k, d, q, look, steer, spin, lamps); } this.write(s[l + 1], x, y, z, k - 1 || -1e-3, d, q, look, steer, spin, lamps); }
    else { this.write(s[l], x, y, z, out, d, q, look, steer, spin, lamps); if (!l) { this.count.near++; this.write(b.pane, x, y, z, out, d, q, look, steer, spin, lamps); } }
  }
  /** What the head and tail lamps throw into the street (core/beams.ts). */
  beam(kind: number, x: number, y: number, z: number, d: ArrayLike<number>, much: number, brake: boolean) { const r = Math.hypot(x - this.eye.x, z - this.eye.z); if (r > 170) return; const s = much * Math.min(1, (170 - r) / 40), h = KINDS[kind].len / 2, fx = 2 * (d[0] * d[2] + d[3] * d[1]), fz = 1 - 2 * (d[0] * d[0] + d[1] * d[1]), l = Math.hypot(fx, fz) || 1, X = fx / l, Z = fz / l; put(HEAD, x + X * h, y, z + Z * h, X, Z, s); if (r < 90) put(TAIL, x - X * h, y, z - Z * h, -X, -Z, s * (brake ? 1 : .3)); }
  /** All parked cars around the camera. */
  parked() {
    const R = this.far[3] * this.scale, e = this.eye; for (const lot of this.lots.values()) {
      const px = lot.x, pz = lot.z, p = lot.p!, dx = Math.max(px - e.x, 0, e.x - px - 256), dz = Math.max(pz - e.z, 0, e.z - pz - 256); if (dx * dx + dz * dz > R * R) continue;
      for (let c = 0; c < SIDE * SIDE; c++) {
        const n = p.runs[c * 2 + 1]; if (!n) continue; const b = p.balls, x = px + b[c * 4], y = b[c * 4 + 1], z = pz + b[c * 4 + 2], r = b[c * 4 + 3], d = Math.hypot(x - e.x, y - e.y, z - e.z) - r; if (d > R) continue; S.center.set(x, y, z); S.radius = r; const seen = F.intersectsSphere(S); if (!seen && d > this.shadows * this.scale) continue;
        const a = p.cars; for (let i = p.runs[c * 2], q = i * STRIDE, end = i + n; i < end; i++, q += STRIDE) this.add(a[q + 9], px + a[q], a[q + 1], pz + a[q + 2], a, q + 3, a[q + 7], a[q + 8], a[q + 7] * 50, alone(a[q + 9]) ? a[q + 7] * 7.3 % 1 < .6 ? SLOW : STILL : 0, 1, false);
      }
    }
  }
  end() { for (const b of this.bodies) { for (const s of b.sets) s.done(this.o); b.pane.done(this.o); b.shade.done(this.o); } this.blob.done(this.o); }
}
