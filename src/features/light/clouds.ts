/** Heaps of cloud with real depth (not on `low`). They are marched through ray by ray, with light that comes through them, but only a few rows of a picture of the whole sky at a time; the sky one sees looks that picture up.
 *  So a cloud of any quality costs each frame next to nothing. The picture keeps how much sun and how much sky a cloud throws back, not colours: those follow the hour at once. While the next picture is painted the last two are mixed, each moved along by wind and rider. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Veil } from './veil'; import { uniform } from '../../core/uniform';
const { Fn, If, Loop, Break, float, int, vec2, vec3, vec4, uv, texture, texture3D, dot, exp, max, min, mix, clamp, smoothstep, sqrt, sin, cos, atan, fract, length, normalize, pow, screenCoordinate, positionLocal, varying } = TSL as any;
/** Metres: foot and top of the layer, the height at which it is moved along; cover: more = more sky covered; size of the heaps, of their edges; thick: light lost per metre; far: where they end. rows of the picture painted in one frame. */
export const SKY = { foot: 1350, top: 2650, mid: 1750, cover: .025, wide: 6100, fine: 1250, thick: .055, far: 52000, /** How bright sunlight and skylight come back. */ sun: 2.6, sky: .3, /** Which piece of the endless field of clouds hangs over the city when the page opens: here a shadow lies over a sixth of the streets between the bay and Twin Peaks at any time of the first day, and the first street is in the sun. */ from: [90000, 9000] }; const R = 6.36e6;
const SIZE = { high: [3072, 768, 72], mid: [2048, 512, 48] } as Record<string, number[]>;
export class Clouds {
  private sheets: THREE.RenderTarget[]; private maps: any[]; /** The noise in space, once the worker has it. */ vol?: THREE.Data3DTexture; private scene = new THREE.Scene(); private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private W: number; private H: number; private steps: number;
  /** Which sheet is painted now; rows done; how many whole pictures there are. */ private to = 0; private row = 0; done = 0; private strip = uniform(new THREE.Vector2()); private off = uniform(new THREE.Vector2()); private key = uniform(new THREE.Vector3(0, 1, 0)); private tick = uniform(0);
  /** Offsets of the two pictures shown, against now; how far from the older to the newer. */ private from = [0, 1].map(() => new THREE.Vector2()); private shift = [0, 1].map(() => uniform(new THREE.Vector2())); private blend = uniform(0); private show = uniform(0); private seen = [new THREE.Vector2(), new THREE.Vector2(), new THREE.Vector2()]; cover = uniform(SKY.cover);
  /** Told when the first picture is there. */ ready: (() => void) | null = null;
  constructor(private v: Veil, private r: any, quality: string, noise: Promise<Uint8Array>) { void noise.then(d => this.make(d));
    [this.W, this.H, this.steps] = SIZE[quality] ?? SIZE.mid; this.sheets = [0, 1, 2].map(k => { const t = new THREE.RenderTarget(this.W, this.H, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false }); t.texture.name = `clouds ${k}`; t.texture.wrapS = THREE.RepeatWrapping; return t; }); this.maps = [texture(this.sheets[0].texture), texture(this.sheets[1].texture)];
  }
  private make(data: Uint8Array) {
    const t = this.vol = new THREE.Data3DTexture(data, 64, 64, 64); t.format = THREE.RGFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.name = 'cloud noise'; t.needsUpdate = true;
    const m = new THREE.MeshBasicNodeMaterial({ depthTest: false, depthWrite: false, fog: false, toneMapped: false } as any), q = varying(vec2(uv().x, mix(this.strip.x, this.strip.y, uv().y)), 'vSky'); m.vertexNode = vec4(uv().x.mul(2).sub(1), mix(this.strip.x, this.strip.y, uv().y).mul(-2).add(1), 0, 1); m.fragmentNode = this.march(q); m.name = 'clouds'; const g = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); (m as any).side = THREE.DoubleSide; g.frustumCulled = false; this.scene.add(g);
  }
  /** Metres along a ray that rises by y to the height h over the round earth. */ private at = (y: any, h: number) => float(2 * h).div(y.add(sqrt(y.mul(y).add(2 * h / R))));
  /** How much cloud belongs over a place: 0 none .. 1 tall heaps. */
  where = (p: any) => { const G = this.v.grain, big = texture(G, p.div(74000).add(vec2(.61, .27))).level(0).r, mid = texture(G, p.div(21000).add(vec2(.13, .44))).level(0).r; return smoothstep(.5, .86, big.mul(.55).add(mid.mul(.45)).add(this.cover)); };
  /** How thick the cloud is at p, h: its height in the layer 0 .. 1, c: what `where` says. */
  body = (p: any, h: any, c: any) => { const V = this.vol!, n = texture3D(V, p.div(SKY.wide)).level(0).r.mul(.7).add(texture3D(V, p.div(SKY.wide * .37).add(.31)).level(0).r.mul(.3)), tall = mix(.38, 1, c), form = smoothstep(0, .07, h).mul(smoothstep(1, .3, h.div(tall))); return clamp(n.mul(form).sub(float(1).sub(c.mul(.62).add(.16))).div(c.mul(.62).add(.16).max(.05)), 0, 1); };
  private march(q: any) {
    const V = this.vol!, K = this.key, body = this.body;
    return Fn(() => {
      const a = q.x.sub(.5).mul(Math.PI * 2), y = q.y.mul(q.y).max(.0008).toVar(), c = sqrt(y.mul(y).oneMinus().max(0)), d = vec3(sin(a).mul(c), y, cos(a).mul(c).negate()).toVar(), t0 = this.at(y, SKY.foot).toVar(), t1 = min(this.at(y, SKY.top), SKY.far).toVar();
      const S = float(0).toVar(), A = float(0).toVar(), T = float(1).toVar(), D = float(0).toVar(), W = float(0).toVar();
      If(t1.greaterThan(t0), () => {
        const n = this.steps, dt = t1.sub(t0).div(n).toVar(), j = fract(sin(dot(screenCoordinate.xy.floor().add(this.tick.mul(17.3)), vec2(12.9898, 78.233))).mul(43758.5453)), t = t0.add(dt.mul(j)).toVar(), mu = dot(d, K).toVar(), hg = (g: number) => float((1 - g * g) / (4 * Math.PI)).div(pow(float(1 + g * g).sub(mu.mul(2 * g)).max(1e-3), 1.5)), P = [[.8, -.25, 1, 1], [.5, -.15, .5, .38], [.25, -.05, .32, .13]].map(([g, b, w, e]) => [mix(hg(b), hg(g), .62).mul(w).toVar(), e]);
        Loop({ start: int(0), end: int(n), type: 'int', condition: '<' }, () => {
          const p = vec3(d.x.mul(t), y.mul(t).add(t.mul(t).div(2 * R)), d.z.mul(t)).toVar(), h = p.y.sub(SKY.foot).div(SKY.top - SKY.foot).toVar(); p.x.addAssign(this.off.x); p.z.addAssign(this.off.y); const w = this.where(p.xz).mul(smoothstep(SKY.far, SKY.far * .6, t)).toVar();
          If(w.greaterThan(.01), () => {
            const b = body(p, h, w).toVar();
            If(b.greaterThan(.001), () => {
              const f = texture3D(V, p.div(SKY.fine)).level(0).g.mul(.62).add(texture3D(V, p.div(SKY.fine * .31).add(.17)).level(0).g.mul(.38)).oneMinus(), k = clamp(b.sub(f.mul(mix(.5, .34, h)).mul(b.mul(1.6).min(1).oneMinus())).mul(3), 0, 1).toVar();      // edges eaten away between small cells; crisp, as water drops are
              If(k.greaterThan(.002), () => {
                // light on its way to here: five looks towards the sun
                const tau = float(0).toVar(); let was = 0; for (const s of [45, 130, 280, 520, 950]) { const e = p.add(K.mul(s)).toVar(), hh = e.y.sub(SKY.foot).div(SKY.top - SKY.foot); tau.addAssign(body(e, hh, w).mul((s - was) * SKY.thick)); was = s; }
                const sun = P.reduce((o: any, [w0, e]) => o.add(w0.mul(exp(tau.mul(e).negate()))), float(0)), sky = mix(.42, 1, smoothstep(0, .75, h)).mul(exp(b.mul(-.7))), tr = exp(k.mul(SKY.thick).mul(dt).negate()), g = T.mul(tr.oneMinus()).toVar(); S.addAssign(sun.mul(g)); A.addAssign(sky.mul(g)); D.addAssign(t.mul(g)); W.addAssign(g); T.mulAssign(tr);
              });
            });
          });
          If(T.lessThan(.015), () => { Break(); }); t.addAssign(dt);
        });
      });
      const o = W.max(1e-4), di = fract(sin(dot(screenCoordinate.xy, vec2(39.346, 11.135))).mul(24634.6345)).sub(.5).div(255); return vec4(sqrt(S.div(2)), A, D.div(o).div(SKY.far).mul(T.oneMinus()), T).add(di.mul(T.lessThan(.999).select(1, 0))).clamp(0, 1);      // each weighed by how much cloud there is: so nothing dark creeps in where two pictures, or cloud and none, are mixed
    })();
  }
  /** Once a frame. pace: how many frames a whole picture takes. */
  frame(x: number, z: number, wind: THREE.Vector2) {
    if (!this.vol) return;
    const at = this.seen[this.to], now = NOW.set(x + wind.x, z + wind.y), k = this.v.keyDir.value as THREE.Vector3; if (this.done && now.distanceTo(this.from[1]) > 1500) { this.done = this.row = this.show.value = 0; }      /* carried off to another place: begin anew */ if (!this.row) { at.copy(now); this.off.value.copy(now); this.moved = this.key.value.angleTo(k); this.key.value.copy(k); this.tick.value = (this.tick.value + 1) % 64; }
    const n = this.done < 2 ? 24 : this.moved > .05 ? 16 : 4, r = this.r, was = r.getRenderTarget(), auto = r.autoClear, tone = r.toneMapping; this.strip.value.set(this.row / this.H, Math.min(this.H, this.row + n) / this.H); r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.setRenderTarget(this.sheets[this.to]); r.render(this.scene, this.cam); r.setRenderTarget(was); r.autoClear = auto; r.toneMapping = tone; this.row += n;
    if (this.row >= this.H) { this.row = 0; this.done++; if (this.done === 1) { this.maps[0].value = this.maps[1].value = this.sheets[this.to].texture; this.from[0].copy(at); this.from[1].copy(at); this.ready?.(); } else { this.maps[0].value = this.maps[1].value; this.from[0].copy(this.from[1]); this.maps[1].value = this.sheets[this.to].texture; this.from[1].copy(at); } const used = [this.maps[0].value, this.maps[1].value]; this.to = [0, 1, 2].find(i => !used.includes(this.sheets[i].texture))!; }
    if (this.done) { this.show.value = Math.min(1, this.show.value + .02); this.blend.value = this.row / this.H; for (const i of [0, 1]) this.shift[i].value.copy(now).sub(this.from[i]); }
  }
  private moved = 0;
  /** The cloud in a direction, each weighed by its cover: x sun, y sky, z distance as a share of SKY.far; w what comes through. */
  look = (d: any) => { const y = max(d.y, .0005), L = this.at(y, SKY.mid), one = (i: number) => { const g = d.xz.mul(L).add(this.shift[i]), h = float(SKY.mid).sub(dot(g, g).div(2 * R)).max(1), e = normalize(vec3(g.x, h, g.y)), q = texture(this.maps[i], vec2(atan(e.x, e.z.negate()).div(Math.PI * 2).add(.5), sqrt(e.y))).level(0); return q; }; const m = one(0), n = one(1); return mix(m, n, this.blend).toVar(); };
  /** Lays the clouds over a sky c seen in direction d. */
  over = (c: any, d: any) => { const v = this.v, q = this.look(d).toVar(), k = this.show.mul(smoothstep(.004, .03, d.y)), t = q.w.oneMinus().toVar(); If(t.greaterThan(.003), () => { const s = q.x.mul(q.x).mul(2 * SKY.sun), lit = v.high.mul(s).add(v.flat.mul(q.y.mul(SKY.sky))).add(v.town.mul(vec3(.8, .92, 1.1)).mul(t.sub(q.y).max(0).mul(.5).add(t.mul(.02)))), haze = exp(q.z.div(t).mul(SKY.far / -30000)); c.assign(mix(c, c.mul(q.w).add(mix(c.mul(t), lit, haze)), k)); }); };
}
const NOW = new THREE.Vector2(); void length;
