/** Says quietly which scooter one could take: its lamps blink once, and a soft ring of light lies on the ground around it. One draw while one is in reach, two more for half a second. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import type { Spot } from './parked'; import type { Lamp } from './lamp'; import { ASKEW } from './scooter'; import { turn, v3 } from './stuff';
const { uv, uniform, vec3, vec4, exp } = TSL as any; const N = 40, RINGS = 5, WIDE = .60, LONG = .92, EDGE = .30, FLASH = .55;
export class Mark {
  ring: THREE.Mesh; lamps = new THREE.Group(); /** Light of the ring; of the lamps while they blink. */ private glow = uniform(0); private pos = new Float32Array(N * RINGS * 3); private at: THREE.BufferAttribute; private of: Spot | null = null; private t = 9; private level = 0; private bar = new THREE.Matrix4(); private parts: { m: THREE.Mesh; rest: THREE.Matrix4 }[] = []; private flash = uniform(0);
  /** Of the player's own scooter, whose lamps are its own. */ own = 0;
  constructor(meta: any, lamp: Lamp, scene: THREE.Scene) {
    const g = new THREE.BufferGeometry(), u = new Float32Array(N * RINGS * 2), idx: number[] = []; for (let j = 0; j < RINGS; j++) for (let i = 0; i < N; i++) { const k = j * N + i; u[k * 2] = i / N; u[k * 2 + 1] = j / (RINGS - 1) * 2 - 1; if (j) { const q = j * N + (i + 1) % N; idx.push(k - N, k, q, k - N, q, q - N); } }
    this.at = new THREE.BufferAttribute(this.pos, 3); this.at.setUsage(THREE.StreamDrawUsage); g.setAttribute('position', this.at); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex(idx);
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }); m.name = 'ring of light'; m.fog = false; const v = uv().y; m.colorNode = vec4(vec3(.95, 1, .80).mul(exp(v.mul(v).mul(-7)).sub(.0009).max(0)).mul(this.glow), 1);
    this.ring = new THREE.Mesh(g, m); this.ring.name = 'in reach'; this.ring.frustumCulled = false; this.ring.renderOrder = 2; this.ring.visible = false; scene.add(this.ring);
    const sa = v3(meta.steer.at), sx = v3(meta.steer.axis); turn(this.bar, sa, sx, -ASKEW); const disc = (o: THREE.Mesh, c: any, rest: THREE.Matrix4) => { const k = new THREE.MeshBasicNodeMaterial(); k.colorNode = c.mul(this.flash); const q = new THREE.Mesh(o.geometry, k); q.matrixAutoUpdate = false; q.name = 'blink'; this.lamps.add(q); this.parts.push({ m: q, rest }); }; disc(lamp.front, vec3(1, .95, .86).mul(9), this.bar.clone().multiply(lamp.rest)); disc(lamp.rear, vec3(1, .012, .006).mul(2.4), lamp.tail); this.lamps.visible = false; this.lamps.name = 'blinking lamps'; scene.add(this.lamps);
  }
  /** s: the one in reach, or null; mine: the player's own. calm: nothing to say about it (just stepped off). */
  frame(dt: number, ctx: Ctx, s: Spot | null, mine: boolean, calm: boolean) {
    if (s !== this.of && s) { this.t = calm ? 9 : 0; this.lay(ctx, s); if (!mine) for (const p of this.parts) { p.m.matrix.multiplyMatrices(s.m, p.rest); p.m.matrixWorldNeedsUpdate = true; } } this.of = s; this.t += dt; const e = Math.max(0, 1 - Math.abs(this.t / FLASH * 2 - 1)), f = this.t < FLASH && s ? e * e * (3 - 2 * e) : 0; this.own = mine ? f : 0; this.flash.value = f; this.lamps.visible = f > 0 && !mine;
    const want = s && !calm ? 1 + 1.1 * f : 0; this.level += (want - this.level) * Math.min(1, dt * 9); const night = (ctx as any).night ?? 0; this.glow.value = this.level * (.17 * (1 - night) + .085 * night); this.ring.visible = this.level > .01;
  }
  /** An oval on the ground, up and down with it. */
  private lay(ctx: Ctx, s: Spot) {
    const W = ctx.world, a = -s.ry, sy = Math.sin(a), cy = -Math.cos(a), off = -s.fell * .5, X = s.px + Math.cos(s.ry) * off, Z = s.pz - Math.sin(s.ry) * off, w = s.fell ? .85 : WIDE, bx = Math.round(X), bz = Math.round(Z); this.ring.position.set(bx, 0, bz);
    for (let j = 0; j < RINGS; j++) { const e = (j / (RINGS - 1) * 2 - 1) * EDGE; for (let i = 0; i < N; i++) { const t = i / N * Math.PI * 2, u = Math.cos(t) * (LONG + e), v = Math.sin(t) * (w + e), x = X + sy * u - cy * v, z = Z + cy * u + sy * v, k = (j * N + i) * 3; this.pos[k] = x - bx; this.pos[k + 1] = W.ground(x, z, s.py + .4).y + .012; this.pos[k + 2] = z - bz; } } this.at.needsUpdate = true;
  }
}
