/** The shadows of the heaps of clouds.ts on streets, hills and bay (not on pages that began on `low`: those have no heaps).
 *  One small picture says how much sun comes through the layer of cloud. It lies in the place of the clouds, not of the city: wind and rider only move the point where it is read, so it needs painting again only when the sun has moved or the eye has come far, a few rows a frame, and no edge ever crawls or jumps.
 *  It repeats: a dot stands for the place nearest to the eye that falls on it, and towards the rim it fades to full sun. Every lit material reads it once, in the colour of the sun (index.ts); the water by itself (`shade` in far/shared.ts). */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { SKY, type Clouds } from './clouds'; import { uniform } from '../../core/uniform';
const { Fn, If, Loop, float, int, vec2, vec3, vec4, uv, texture, max, mix, clamp, smoothstep, exp, fract, varying } = TSL as any;
/** dots across; metres across; dark: share of the direct sun that a thick cloud takes away; thick: light lost per metre (less than in the picture of the sky: thin rims let the sun through); low: height of the sun (sine) at which shadows begin and are whole; steps through the layer; rows painted in one frame. */
export const CAST = { size: 512, wide: 24576, dark: .8, thick: .012, low: [.1, .34], steps: 12, rows: 64 };
export class Cast {
  private rt: THREE.RenderTarget; private map: any; private scene: THREE.Scene | null = null; private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  /** For whoever reads: metres to the side for each metre up towards the sun; where the picture lies now; how dark. */ private slant = uniform(new THREE.Vector2()); private off = uniform(new THREE.Vector2()); private dark = uniform(0);
  /** For the painter: middle, slant and rows of the picture being painted. */ private mid = uniform(new THREE.Vector2()); private lean = uniform(new THREE.Vector2()); private long = uniform(1); private strip = uniform(new THREE.Vector2(0, 1)); private row = -1; private whole = false; private show = 0; private to = new THREE.Vector2(); private now = new THREE.Vector2();
  constructor(private heaps: Clouds, private r: any) { const n = CAST.size, t = this.rt = new THREE.RenderTarget(n, n, { type: THREE.UnsignedByteType, format: THREE.RedFormat, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false }); t.texture.name = 'cloud shadows'; t.texture.wrapS = t.texture.wrapT = THREE.RepeatWrapping; this.map = texture(t.texture); }
  /** Share of the direct sun that reaches p. */
  through = (p: any) => float(1).sub(texture(this.map, p.xz.sub(this.slant.mul(p.y)).add(this.off).div(CAST.wide)).level(0).r.oneMinus().mul(this.dark));
  private make() {
    const m = new THREE.MeshBasicNodeMaterial({ depthTest: false, depthWrite: false, fog: false, toneMapped: false, side: THREE.DoubleSide } as any), v = mix(this.strip.x, this.strip.y, uv().y), q = varying(vec2(uv().x, v), 'vFell'), H = this.heaps; m.name = 'cloud shadows'; m.vertexNode = vec4(uv().x.mul(2).sub(1), v.mul(-2).add(1), 0, 1);
    m.fragmentNode = Fn(() => {
      const r = fract(q.sub(this.mid.div(CAST.wide)).add(.5)).sub(.5).toVar(), at = this.mid.add(r.mul(CAST.wide)).toVar(), tau = float(0).toVar(), n = CAST.steps, D = SKY.top - SKY.foot;
      Loop({ start: int(0), end: int(n), type: 'int', condition: '<' }, ({ i }: any) => {
        const h = float(i).add(.5).div(n).toVar(), y = h.mul(D).add(SKY.foot), p = at.add(this.lean.mul(y.sub(SKY.mid))).toVar(), w = H.where(p).toVar();
        If(w.greaterThan(.01), () => { tau.addAssign(H.body(vec3(p.x, y, p.y), h, w)); });
      });
      const rim = smoothstep(.5, .4, max(r.x.abs(), r.y.abs())); return vec4(mix(1, exp(tau.mul(this.long).negate()), rim), 0, 0, 1);
    })();
    const g = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); g.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(g);
  }
  /** No clouds, no shadows. */ end() { this.dark.value = this.show = 0; this.row = -1; }
  /** Once a frame, from frame(), not from ctx.render (core/warm.ts). up: height of the sun itself, not of the moon. */
  frame(dt: number, x: number, z: number, wind: THREE.Vector2, up: number, key: THREE.Vector3) {
    if (!this.heaps.vol) return this.end(); /* not `done`: the picture of the sky begins anew on every long jump, the shadows need not */ if (!this.scene) this.make();
    const k = Math.max(0, Math.min(1, (up - CAST.low[0]) / (CAST.low[1] - CAST.low[0]))), S = CAST.wide, a = this.slant.value as THREE.Vector2, to = this.to.set(key.x, key.z).divideScalar(Math.max(key.y, .06)), o = this.off.value as THREE.Vector2; if (!k) return this.end();
    // the sun moves in small steps (STEP in index.ts), which are thirty metres up there: the shadows glide after it
    if (!this.show || a.distanceTo(to) > 2.5) a.copy(to); else a.lerp(to, 1 - Math.exp(-dt / .9)); const now = this.now.set(x, z).add(wind).addScaledVector(a, SKY.mid); o.copy(wind).addScaledVector(a, SKY.mid); o.set(o.x % S, o.y % S);
    const mid = this.mid.value as THREE.Vector2, lean = this.lean.value as THREE.Vector2, far = this.show ? now.distanceTo(mid) : 1e9, turned = lean.distanceTo(a);
    if (this.row < 0 && (far > 250 || turned > .03) || far > S * .08 || turned > .25) { mid.copy(now); lean.copy(a); this.long.value = CAST.thick * (SKY.top - SKY.foot) / CAST.steps * Math.sqrt(1 + a.lengthSq()); this.row = 0; this.whole = far > S * .08 || turned > .25; }
    if (this.row >= 0) { const n = CAST.size, e = this.whole ? n : Math.min(n, this.row + CAST.rows), r = this.r, was = r.getRenderTarget(), auto = r.autoClear, tone = r.toneMapping; this.strip.value.set(this.row / n, e / n); r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.setRenderTarget(this.rt); r.render(this.scene, this.cam); r.setRenderTarget(was); r.autoClear = auto; r.toneMapping = tone; this.row = e < n ? e : -1; }
    this.show = Math.min(1, this.show + dt / 1.5); this.dark.value = CAST.dark * k * k * (3 - 2 * k) * this.show;
  }
}
