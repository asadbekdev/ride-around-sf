/** What grows on the floor of the woods around the rider (ferns, ivy, long grass, bushes) and the leaves that lie under planes, ginkgos and gums. One draw; plants sit on a grid that moves with the rider, so only the edge changes. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { GRASS, WALK, WATER, WOOD, lift } from '../../core/tile'; import { rnd } from '../../core/shapes'; import { UNDER } from './grow'; import { MODELS } from './models'; import { F, type Placed } from './place'; import { LeafMaterial, blow, bump, coverage, type Maps } from './material';
const { Fn, attribute, cameraViewMatrix, cos, diffuseColor, Discard, float, fwidth, int, length, mix, normalize, positionGeometry, sin, smoothstep, texture, varyingProperty, vec2, vec3, vec4 } = TSL as any;
/** Soft noise 0..1 with bumps s metres wide. */
const hum = (x: number, z: number, s: number, k: number) => { x /= s; z /= s; const i = Math.floor(x), j = Math.floor(z), h = (a: number, b: number) => rnd(Math.imul(i + a, 7919) ^ Math.imul(j + b, 104729), k), f = (t: number) => t * t * (3 - 2 * t), u = f(x - i), v = f(z - j); return (h(0, 0) * (1 - u) + h(1, 0) * u) * (1 - v) + (h(0, 1) * (1 - u) + h(1, 1) * u) * v; };
/** N x N plants, G metres apart. wide: only the big bushes of the wild hills, as far as 120 m, so that a hill is no smooth dune; nothing is drawn where there are none. */
const plot = (N: number, G: number, wide: boolean) => { const R = N * G / 2 - G, LIE = wide ? 0 : 560, CAP = N * N + LIE; return class Under {
  mesh: THREE.Mesh; count = 0; some = true; a = new Float32Array(CAP * 4); b = new Float32Array(CAP * 4); c = new Float32Array(CAP * 4); at: THREE.InstancedBufferAttribute[]; who = new Int32Array(N * N * 2).fill(0x7fffffff); ci = 1e9; cj = 1e9; lx = 1e9; lz = 1e9; stale = false;
  constructor(public ctx: Ctx, m: Maps, public live: Map<Placed, unknown>) {
    const g = new THREE.InstancedBufferGeometry(), p: number[] = [], ix: number[] = []; for (let k = 0; k < 3; k++) { for (const [u, t] of [[-.5, 0], [.5, 0], [-.5, 1], [.5, 1]]) p.push(u, t, k); ix.push(k * 4, k * 4 + 1, k * 4 + 2, k * 4 + 1, k * 4 + 3, k * 4 + 2); }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); this.at = [this.a, this.b, this.c].map((v, k) => { const q = new THREE.InstancedBufferAttribute(v, 4); q.setUsage(THREE.StreamDrawUsage); g.setAttribute('i' + 'ABC'[k], q); return q; }); g.instanceCount = CAP;
    this.mesh = new THREE.Mesh(g, this.stuff(m)); this.mesh.name = wide ? 'brush' : 'undergrowth'; this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.matrixAutoUpdate = false; const near = (t: any) => { if (Math.abs(t.i * 256 + 128 - ctx.camera.position.x) < 170 && Math.abs(t.j * 256 + 128 - ctx.camera.position.z) < 170) this.stale = true; }; ctx.on('tile', near); ctx.on('tile-gone', near);
  }
  stuff(m: Maps) {
    const mat = new LeafMaterial({ side: THREE.DoubleSide, roughness: .8, metalness: 0 }), A = attribute('iA', 'vec4'), B = attribute('iB', 'vec4'), C = attribute('iC', 'vec4'), ctx = this.ctx, vN = varyingProperty('vec3', 'undN'), vU = varyingProperty('vec2', 'undU'), vS = varyingProperty('vec4', 'undS');      // S: sky, layer, hue, light
    mat.positionNode = Fn(() => {
      const g = positionGeometry, kind = B.y.add(.5).floor(), lies = kind.greaterThan(3.5), flat = lies.or(kind.equal(1)), d = length(A.xz.sub(ctx.u.eye.xz)), s = B.x.mul(smoothstep(R, R * .72, d)).toVar(), turn = A.w.add(g.z.mul(flat.select(2.1, 1.0472))), x = vec3(cos(turn), 0, sin(turn)), y = vec3(sin(turn).negate(), 0, cos(turn));
      const up = normalize(vec3(B.z, 1, B.w)), low = x.mul(g.x).add(y.mul(g.y.sub(.5))).add(lies.select(vec3(0), y.mul(.5))), climb = lies.select(float(.02), float(.06).add(g.z.mul(.035)).add(g.x.mul(C.z.sub(.5)).mul(.12))), pf = low.sub(vec3(0, low.x.mul(B.z).add(low.z.mul(B.w)), 0)).mul(s).add(vec3(0, climb.mul(lies.select(1, s)), 0)), mound = kind.equal(3), ps = x.mul(g.x.mul(mound.select(1.4, 1))).add(vec3(0, g.y.sub(.03).mul(mound.select(.82, 1)), 0)).add(y.mul(g.y.mul(g.z.sub(1)).mul(.16))).mul(s), p = flat.select(pf, ps).toVar();
      const layer = lies.select(UNDER + 1, UNDER), q = kind.mod(4); vU.assign(vec2(q.mod(2).mul(.5).add(.003).add(g.x.add(.5).mul(.494)), q.div(2).floor().mul(.5).add(.003).add(float(1).sub(g.y).mul(.494)))); vS.assign(vec4(flat.select(lies.select(1, g.y.mul(.4).add(.5)), g.y.mul(.5).add(.5)), layer, C.x, C.y));
      vN.assign(normalize(flat.select(up.add(lies.select(vec3(0), y.mul(-.25))), up.add(x.mul(g.x.mul(1.1))).add(y.mul(.25))))); p.addAssign(flat.select(vec3(0), blow(ctx, A.xyz, p, g.y, C.z).mul(1.6))); return A.xyz.add(p.mul(lies.and(g.z.greaterThan(.5)).select(0, 1)));
    })();
    const tex = texture(m.color, vU).depth(int(vS.y.add(.5))), nm = texture(m.normal, vU).depth(int(vS.y.add(.5))).xy.mul(2).sub(1), sky = vS.x;
    mat.colorNode = Fn(() => { const t = tex.toVar(), a = t.a.sub(coverage(m, t.a, vU, vS.y.add(.5).floor())).div(fwidth(t.a).max(.004)).add(.5).clamp().toVar(); Discard(a.lessThan(.12)); const bx = vU.x.sub(.75).mul(4.05), by = float(.997).sub(vU.y).mul(2.02), edge = bx.mul(bx).add(by.mul(by)).add(sin(vU.x.mul(173).add(vS.z.mul(9))).mul(sin(vU.y.mul(151).add(vS.w.mul(40)))).mul(.13)); a.assign(vU.x.greaterThan(.5).and(vU.y.greaterThan(.5)).and(vS.y.lessThan(UNDER + .5)).select(a.mul(smoothstep(1.0, .84, edge)), a)); Discard(a.lessThan(.12));      // a bush is a mound, not a cut-out square
      return vec4(t.rgb.mul(vec3(vS.z.mul(.3).add(1), 1, float(1).sub(vS.z.mul(.22)))).mul(vS.w).mul(sky.mul(.4).add(.6)), a); })();
    mat.alphaToCoverage = true; mat.normalNode = cameraViewMatrix.mul(vec4(bump(normalize(vN), vU, nm, float(.8)), 0)).xyz; mat.aoNode = sky.mul(mix(float(.8), float(1), vS.y.sub(UNDER).clamp())); mat.leaf = float(1); mat.through = diffuseColor.rgb.mul(vec3(1.5, 1.4, .55)).mul(sky.mul(.7).add(.2)); mat.shine = float(.012); return mat;
  }
  put(k: number, x: number, y: number, z: number, yaw: number, size: number, kind: number, nx: number, nz: number, hue: number, light: number, own: number) { const { a, b, c } = this; k *= 4; a[k] = x; a[k + 1] = y; a[k + 2] = z; a[k + 3] = yaw; b[k] = size; b[k + 1] = kind; b[k + 2] = nx; b[k + 3] = nz; c[k] = hue; c[k + 1] = light; c[k + 2] = own; }
  cell(i: number, j: number, k: number) {
    const w = this.ctx.world, id = Math.imul(i, 73856093) ^ Math.imul(j, 19349663), x = (i + .1 + .8 * rnd(id, 1)) * G, z = (j + .1 + .8 * rnd(id, 2)) * G, cls = w.surface(x, z); this.b[k * 4] = 0; if (cls !== WOOD && cls !== GRASS && cls !== WALK) return; const p = rnd(id, 3), t = (w as any).slots.get(`${Math.floor(x / 256)}_${Math.floor(z / 256)}`)?.data as { kinds?: Uint8Array | null; x0: number; z0: number; a: { cell: Uint8Array } } | undefined, cell = t ? Math.floor((z - t.z0) / 4) * 64 + Math.floor((x - t.x0) / 4) : 0, soil = t?.kinds && (cls !== WALK || (t.kinds[cell] & 32) && t.a.cell[cell] === WALK) ? t.kinds[cell] >> 6 : 0;
    if (soil & 1) { if (!wide || cls !== WALK) this.brush(x, z, k, id, cls, soil === 3); return; } if (cls !== WOOD || wide) return;
    let kind = 2, size = .5; const thick = hum(x, z, 9, 1), damp = hum(x, z, 17, 2); if (p > .22 + thick * .9 && damp < .56) return; const q = rnd(id, 4); if (q > .965) { kind = 3; size = .8 + .6 * rnd(id, 5); } else if (damp > .56 && q < .9) { kind = 1; size = .85 + .35 * rnd(id, 5); } else if (damp > .3 && q < .5) { kind = 0; size = .6 + .7 * rnd(id, 5); } else size = .4 + .55 * rnd(id, 5);
    const h = w.height(x, z), nx = h - w.height(x + 1, z), nz = h - w.height(x, z + 1);
    this.put(k, x, h + lift(cls), z, rnd(id, 6) * 6.283, size, kind, nx, nz, (rnd(id, 7) - .4) * (kind === 2 ? 1.2 : .5), (kind === 2 ? .85 : 1.2) + .45 * rnd(id, 8), rnd(id, 9)); this.count++;
  }
  /** Dry hills: coyote brush and sage in clumps, long dry grass between them. */
  brush(x: number, z: number, k: number, id: number, cls: number, thick: boolean) {
    const p = rnd(id, 3), clump = hum(x, z, 7, 3) * .7 + hum(x, z, 2.6, 4) * .3, bush = clump > (wide ? thick ? .36 : .57 : thick ? .46 : .74); if (!bush && (wide || p > (thick ? .3 : .16))) return; if (bush && p > .8) return; const w = this.ctx.world, h = w.height(x, z), nx = h - w.height(x + 1, z), nz = h - w.height(x, z + 1);
    this.put(k, x, h + lift(cls) - .04, z, rnd(id, 6) * 6.283, bush ? wide ? .9 + 2.1 * rnd(id, 5) ** 2 + clump * .7 : .85 + 1.15 * rnd(id, 5) * clump : .35 + .4 * rnd(id, 5), bush ? 3 : 2, nx, nz, bush ? wide ? .35 + .9 * rnd(id, 7) : (rnd(id, 7) - .2) * .9 : .8, bush ? (wide ? .95 : .8) + .5 * rnd(id, 8) : 1.05 + .4 * rnd(id, 8), rnd(id, 9)); this.count++;
  }
  /** Leaves on the ground under the trees that drop them. */
  litter(ex: number, ez: number) {
    const w = this.ctx.world; let n = 0; for (let k = 0; k < LIE; k++) this.b[(N * N + k) * 4] = 0;
    for (const t of this.live.keys()) {
      const s = t.at, x0 = Math.floor(s[0] / 256) * 256, z0 = Math.floor(s[2] / 256) * 256; if (Math.hypot(Math.max(x0 - ex, 0, ex - x0 - 256), Math.max(z0 - ez, 0, ez - z0 - 256)) > R) continue;
      for (let o = 0, end = t.n * F; o < end && n < LIE; o += F) {
        const M = MODELS[s[o + 6]], lie = M.kind === 0 ? 4 : M.kind === 3 ? 5 : M.kind === 6 ? 6 : 0; if (!lie || Math.hypot(s[o] - ex, s[o + 2] - ez) > R) continue; const id = Math.round(s[o] * 50) ^ Math.imul(Math.round(s[o + 2] * 50), 31), many = lie === 5 ? 9 : lie === 4 ? 7 : 4, r = M.r * s[o + 5] * 1.15;
        for (let q = 0; q < many && n < LIE; q++) {
          const a = rnd(id, q * 3) * 6.283, d = r * Math.sqrt(rnd(id, q * 3 + 1)) + .3, x = s[o] + Math.cos(a) * d + .5, z = s[o + 2] + Math.sin(a) * d + .2, cls = w.surface(x, z), e = .62; if (cls === WATER || w.surface(x + e, z + e) !== cls || w.surface(x - e, z + e) !== cls || w.surface(x + e, z - e) !== cls || w.surface(x - e, z - e) !== cls) continue;
          const h = w.height(x, z), nx = (w.height(x - .6, z) - w.height(x + .6, z)) / 1.2, nz = (w.height(x, z - .6) - w.height(x, z + .6)) / 1.2; this.put(N * N + n++, x, h + lift(cls), z, a * 3, 1.05 + .35 * rnd(id, q * 3 + 2), lie, nx, nz, s[o + 8] * .5, .8 + .3 * rnd(id, q + 40), .5);
        }
      }
    }
  }
  frame() {
    const e = this.ctx.camera.position, ci = Math.floor(e.x / G) - N / 2, cj = Math.floor(e.z / G) - N / 2; if (e.y - this.ctx.world.height(e.x, e.z) > (wide ? 70 : 45)) { this.mesh.visible = false; return; } this.mesh.visible = !wide || this.some; let touched = false;
    if (this.stale) { this.who.fill(0x7fffffff); this.lx = 1e9; this.ci = 1e9; this.stale = false; }
    if (ci !== this.ci || cj !== this.cj) { this.ci = ci; this.cj = cj; for (let j = cj; j < cj + N; j++) for (let i = ci; i < ci + N; i++) { const k = ((j % N + N) % N) * N + (i % N + N) % N; if (this.who[k * 2] === i && this.who[k * 2 + 1] === j) continue; this.who[k * 2] = i; this.who[k * 2 + 1] = j; this.cell(i, j, k); touched = true; } }
    if (!wide && Math.hypot(e.x - this.lx, e.z - this.lz) > 4) { this.lx = e.x; this.lz = e.z; this.litter(e.x, e.z); touched = true; }
    if (touched) { for (const q of this.at) q.needsUpdate = true; if (wide) { this.some = false; for (let k = 0; k < N * N && !this.some; k++) this.some = this.b[k * 4] > 0; } }
  }
}; };
export const Under = plot(46, 1.45, false), Brush = plot(76, 3.2, true);
