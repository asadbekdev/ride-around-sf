/** The white flexible posts between the kerbside bicycle lane and the parked cars (Valencia Street). Where they stand: public/ground/posts.bin, from pipeline/x_valencia.py. They bend out of the way, so nothing collides with them. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { loadPacked } from '../../core/pack'; import { rnd } from '../../core/shapes'; import type { Ctx } from '../../core/types'; import { Near } from '../rider/stuff';
const { attribute, positionGeometry, vec3 } = TSL as any;
const MOST = 160, HIGH = .91, R = .04;
/** A post as rings from the ground up: radius, height, grey. Two bands of reflecting tape, a foot of black rubber. */
const RINGS = [[.1, 0, .035], [.1, .022, .035], [.062, .045, .035], [R, .05, .035], [R, .05, .62], [R, .6, .66], [R + .001, .6, .92], [R + .001, .68, .92], [R, .68, .66], [R, .75, .66], [R + .001, .75, .92], [R + .001, .83, .92], [R, .83, .66], [R, HIGH - .03, .66], [R * .72, HIGH - .006, .66], [0, HIGH, .66]];
function shape() {
  const S = 9, pos: number[] = [], nor: number[] = [], col: number[] = [], ix: number[] = []; RINGS.forEach(([r, y, c], k) => { const a = RINGS[Math.max(k - 1, 0)], b = RINGS[Math.min(k + 1, RINGS.length - 1)], dr = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dr, dy) || 1; for (let i = 0; i <= S; i++) { const t = i / S * Math.PI * 2, x = Math.cos(t), z = Math.sin(t); pos.push(x * r, y, z * r); nor.push(x * dy / l, -dr / l, z * dy / l); col.push(c, c, c * .985); if (k && i < S) { const p = (k - 1) * (S + 1) + i, q = p + S + 1; ix.push(p, q, p + 1, p + 1, q, q + 1); } } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(ix); return g;
}
export class Posts {
  private at: ArrayLike<number> = []; private mesh?: THREE.Mesh; private g!: THREE.InstancedBufferGeometry; private spot = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 3), 3); private bend = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 2), 2); private wait = 0; private x = 1e9; private z = 0;
  async load(ctx: Ctx) {
    this.at = (await loadPacked(new URL('ground/posts.bin', document.baseURI).href)).a.pos; const a = shape(), g = this.g = new THREE.InstancedBufferGeometry(); g.setIndex(a.index); for (const k of ['position', 'normal', 'color']) g.setAttribute(k, a.getAttribute(k)); g.setAttribute('spot', this.spot); g.setAttribute('bend', this.bend); g.instanceCount = 0;
    const mat = new Near({ vertexColors: true, roughness: .55 }), b = attribute('bend', 'vec2'); mat.name = 'post'; mat.positionNode = positionGeometry.add(attribute('spot', 'vec3')).add(vec3(b.x, 0, b.y).mul(positionGeometry.y)); const s = this.mesh = new THREE.Mesh(g, mat); s.name = 'posts'; s.frustumCulled = false; s.receiveShadow = true; s.visible = false; ctx.scene.add(s);
  }
  /** The ones near the eye, chosen again every ten metres or half second. */
  show(ctx: Ctx) {
    const s = this.mesh; if (!s) return; const c = ctx.camera.position; if (--this.wait > 0 && Math.hypot(c.x - this.x, c.z - this.z) < 10) return; this.wait = 30; this.x = c.x; this.z = c.z; const far = ctx.quality === 'high' ? 150 : ctx.quality === 'mid' ? 100 : 60; let n = 0; s.castShadow = ctx.quality !== 'low';
    for (let k = 0; k < this.at.length && n < MOST; k += 2) { const x = this.at[k] / 50, z = this.at[k + 1] / 50; if (Math.abs(x - c.x) > far || Math.abs(z - c.z) > far ) continue; const t = ctx.world.slot(x, z)?.data; if (!t) continue; const m = rnd(k, 1) > .9 ? .4 : .05; /* most stand straight, some have been driven over */ this.bend.setXY(n, (rnd(k, 2) - .5) * m, (rnd(k, 3) - .5) * m); this.spot.setXYZ(n++, x, t.height(x, z), z); }
    this.g.instanceCount = n; s.visible = n > 0; if (n) this.spot.needsUpdate = this.bend.needsUpdate = true;
  }
}
