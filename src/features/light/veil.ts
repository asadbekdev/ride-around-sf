/** Everything the air does to the picture: the table of sky colours, thin blue haze, Karl the fog. Used by scene.fogNode, by the sky and by the light on every surface. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { SW, SH } from './air'; import { uniform } from '../../core/uniform';
const { Fn, If, Loop, Break, float, int, vec2, vec3, vec4, texture, dot, exp, max, min, mix, clamp, smoothstep, length, positionWorld, cameraPosition, output, pow, sqrt } = TSL as any;
/** Numbers to play with. Metres. haze: share of light lost per metre in red, green, blue. */
export const TUNE = { haze: [.000052, .000074, .000118], hazeTop: 700, karl: .016, karlLift: .36, ceiling: 330, drift: [5.5, 1.6] };
/** Where Karl lies: x, z in metres for each texel of the map. */
const BW = 384, BH = 416, BX = -15500, BZ = -11000, BS = 50; const EAST = BX + BW * BS;
const ss = (a: number, b: number, v: number) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** The tongue through the Golden Gate towards Alcatraz. */
const TONGUE = [[-15000, -4200, 2600], [-8000, -4700, 1500], [-5200, -5300, 1000], [-3580, -5650, 760], [-1900, -6000, 640], [-200, -6350, 520], [1300, -6700, 380]];
/** How thick (0..1) and how high (m) the bank is over a place. */
export function karlAt(x: number, z: number, land: number): [number, number] {
  const w = 420 * Math.sin(z / 1900 + 1) + 260 * Math.sin(z / 760) + 160 * Math.sin(z / 330 + 2), sea = 1 - ss(-6300, -1300, x + w); let gate = 0; for (let k = 0; k < TONGUE.length - 1; k++) { const [ax, az, ar] = TONGUE[k], [bx, bz, br] = TONGUE[k + 1], dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))), d = Math.hypot(x - ax - dx * t, z - az - dz * t) / (ar + (br - ar) * t), far = k === TONGUE.length - 2 ? 1 - t * .9 : 1; gate = Math.max(gate, (1 - ss(.45, 1.25, d)) * far); }
  // the Marina, the Presidio and the Richmond's north edge stay mostly in the sun; Marin's hills stand above the fog
  const north = ss(-3300, -5000, z), south = 1 - ss(5200, 8200, z) * .4, hill = ss(120, 260, land) * .6; const d = Math.max(gate * .95, sea * (1 - north * .55) * south) * (1 - hill * (gate > sea ? 1 : .5));
  const top = 180 + 45 * ss(-7000, -3500, x) * (1 - north) + land * .3 * (1 - north) - 72 * north; return [Math.max(0, Math.min(1, d)), top];
}
/** The same in the afternoon, when the sun has burnt him off: a low bank far out at sea; the Golden Gate stands clear. */
export function karlLate(x: number, z: number): [number, number] { const w = 700 * Math.sin(z / 2600 + 2) + 300 * Math.sin(z / 900), d = 1 - ss(-13200, -10400, x + w); return [d * .9, 105 + 30 * ss(-10500, -14500, x)]; }
const LID = 70, thickness = (h: any) => { const c = clamp(h, 0, LID); return c.mul(c).div(2 * LID).add(h.sub(LID).max(0)); };
export class Veil {
  sky = new THREE.DataTexture(new Uint16Array(SW * SH * 4), SW, SH, THREE.RGBAFormat, THREE.HalfFloatType); bank = new THREE.DataTexture(new Uint16Array(BW * BH * 4), BW, BH, THREE.RGBAFormat, THREE.HalfFloatType);
  sunDir: any; sun = uniform(new THREE.Vector3(1, 1, 1)); high = uniform(new THREE.Vector3(1, 1, 1)); glow = uniform(new THREE.Vector3(1, 1, 1)); flat = uniform(new THREE.Vector3(.3, .4, .5)); gain = uniform(1); night = uniform(0); /** The night sky: overhead, towards the horizon, and the glow of the city just above it. */ dark = uniform(new THREE.Vector3()); low = uniform(new THREE.Vector3()); town = uniform(new THREE.Vector3()); thick = uniform(1); hazy = uniform(1); /** Strength of the haze's glow round the sun. */ halo = uniform(1); drift = uniform(new THREE.Vector2()); keyDir = uniform(new THREE.Vector3(0, 1, 0));
  /** 0 = Karl lies where he does in the morning, 1 = far out, as in the afternoon. */ out = uniform(0);
  /** Metres round the eye that are surely free of Karl: whoever looks no further need not march through him. */ clear = uniform(0); private cx = 1e9; private cz = 1e9; private gone = false;
  /** Steps through the fog: a number written into the shader when `fixed`, else one that may change while riding (tiers.ts). */ steps = uniform(7); many = (more = 1) => this.fixed ? float(Math.round(this.fixed * more)) : this.steps.mul(more).round();
  constructor(sunDir: any, public grain: THREE.DataTexture, private fixed = 0) { this.sunDir = sunDir; const s = this.sky; s.magFilter = s.minFilter = THREE.LinearFilter; s.wrapS = s.wrapT = THREE.ClampToEdgeWrapping; s.generateMipmaps = false; const b = this.bank; b.magFilter = b.minFilter = THREE.LinearFilter; b.wrapS = b.wrapT = THREE.ClampToEdgeWrapping; b.generateMipmaps = false; }
  async paint(land: (x: number, z: number) => number, rest: () => Promise<void>) { const d = this.bank.image.data as Uint16Array, hf = THREE.DataUtils.toHalfFloat; for (let j = 0; j < BH; j++, j % 8 || await rest()) for (let i = 0; i < BW; i++) { const x = BX + (i + .5) * BS, z = BZ + (j + .5) * BS, [a, t] = karlAt(x, z, Math.max(0, land(x, z))), [e, l] = karlLate(x, z), o = (j * BW + i) * 4; d[o] = i === BW - 1 ? 0 : hf(a); d[o + 1] = hf(t / 400); d[o + 2] = hf(e); d[o + 3] = hf(l / 400); } this.bank.needsUpdate = true; }
  free(x: number, z: number) { const gone = this.out.value > .999; if (gone === this.gone && Math.hypot(x - this.cx, z - this.cz) < 60) return; this.gone = gone; this.cx = x; this.cz = z; const d = this.bank.image.data as Uint16Array; let m = 1e12; for (let j = 0; j < BH; j += 2) for (let i = 0; i < BW; i += 2) if (d[(j * BW + i) * 4 + 2] || !gone && d[(j * BW + i) * 4]) { const u = BX + (i + .5) * BS - x, v = BZ + (j + .5) * BS - z, q = u * u + v * v; if (q < m) m = q; } this.clear.value = Math.max(0, Math.sqrt(m) - 3 * BS - 60); }
  /** Sky without clouds in a direction (y >= 0). glare: how much of the haze's glow around the sun. */
  air = (dir: any, glare = 1) => { const y = max(dir.y, 0), f = dir.xz.div(max(length(dir.xz), 1e-4)), sf = this.sunDir.xz.div(max(length(this.sunDir.xz), 1e-4)), c = dot(f, sf), u = c.oneMinus().mul(.5), v = sqrt(y), t = texture(this.sky, vec2(u.mul((SW - 1) / SW).add(.5 / SW), v.mul((SH - 1) / SH).add(.5 / SH))), m = clamp(dot(dir, this.sunDir), -1, 1), g = .78, ph = m.mul(m).add(1).mul(3 / (8 * Math.PI) * (1 - g * g) / (2 + g * g)).div(pow(m.mul(-2 * g).add(1 + g * g), 1.5)); return t.rgb.add(this.glow.mul(t.a.mul(min(ph, 2.6)).mul(glare).mul(this.halo))).mul(this.gain).add(this.dark.add(this.low.mul(exp(y.mul(-3.2)))).add(this.town.mul(exp(y.mul(-11))))); };
  /** Bank at a place: x thickness 0..1, y top in metres. */
  where = (xz: any) => { const t = texture(this.bank, xz.sub(vec2(BX, BZ)).div(vec2(BW * BS, BH * BS))).level(0); return vec2(mix(t.r, t.b, this.out), mix(t.g, t.a, this.out).mul(400)); };
  /** Fog along a ray: rgb light it adds, a share of the background that comes through. far: how much haze lies in front per metre. */
  karl = Fn(([ro, rd, reach, steps]: any[]) => {
    const out = vec4(0, 0, 0, 1).toVar(), C = TUNE.ceiling, inv = rd.y.abs().max(1e-5).mul(rd.y.lessThan(0).select(-1, 1)), tc = float(C).sub(ro.y).div(inv), a = float(0).toVar(), b = min(reach, 26000).toVar();
    If(ro.y.greaterThan(C), () => { a.assign(rd.y.lessThan(0).select(tc, 1e9)); }).Else(() => { If(rd.y.greaterThan(0), () => { b.assign(min(b, tc)); }); });
    const te = float(EAST - 100).sub(ro.x).div(rd.x.abs().max(1e-5).mul(rd.x.lessThan(0).select(-1, 1))); If(ro.x.greaterThan(EAST - 100), () => { a.assign(max(a, rd.x.lessThan(0).select(te, 1e9))); }).Else(() => { If(rd.x.greaterThan(0), () => { b.assign(min(b, te)); }); });
    If(b.greaterThan(a).and(this.thick.greaterThan(0)).and(b.mul(length(rd.xz)).greaterThan(this.clear)), () => {
      const len = min(b.sub(a), 15000).toVar(), m = dot(rd, this.keyDir), ph = m.max(0).pow(6).mul(1.1).add(m.max(0).pow(2).mul(.35)).add(.8), S = this.sun.mul(ph), T = float(1).toVar(), L = vec3(0).toVar(), prev = float(0).toVar(), hz = float(TUNE.haze[1]).mul(this.hazy);
      Loop({ start: int(0), end: int(steps), type: 'int', condition: '<' }, ({ i }: any) => {
        const q0 = float(i).add(1).div(float(steps)), end = len.mul(q0.mul(q0)).toVar(), dt = end.sub(prev).toVar(), t = a.add(prev.add(dt.mul(.5))).toVar(), y0 = ro.y.add(rd.y.mul(a.add(prev))).toVar(), y1 = ro.y.add(rd.y.mul(a.add(end))).toVar(), p = ro.add(rd.mul(t)).toVar(), w = this.where(p.xz).toVar(); prev.assign(end);
        If(w.x.greaterThan(.004), () => {
          const n1 = texture(this.grain, p.xz.sub(this.drift).div(3400)).level(0).toVar(), n2 = texture(this.grain, p.xz.sub(this.drift.mul(1.35)).div(1150).add(.37)).level(0).toVar(), up = texture(this.grain, p.xz.sub(this.drift).add(this.keyDir.xz.mul(190)).div(3400)).level(0).r, n = n1.r.mul(.62).add(n2.g.mul(.38)), top = w.y.add(n.sub(.5).mul(170)).toVar(), depth = top.sub(p.y.max(0)).toVar();
          // the soft lid is integrated exactly over the piece of the ray, so that few steps do not show
          const h0 = top.sub(y0).toVar(), h1 = top.sub(y1).toVar(), dh = h1.sub(h0), flat = dh.abs().lessThan(.5), lid = flat.select(clamp(depth.div(LID), 0, 1), thickness(h1).sub(thickness(h0)).div(flat.select(1, dh))), body = smoothstep(-.08, .42, w.x.add(n.sub(.5).mul(.75)).mul(min(w.x.mul(9), 1))), low = mix(float(TUNE.karlLift), 1, smoothstep(5, 110, p.y)), s = w.x.mul(.75).add(.25).mul(body).mul(lid).mul(low).mul(TUNE.karl).mul(this.thick), tr = exp(s.mul(dt).negate());
          const lit = exp(depth.max(0).div(-85)).mul(.72).add(.2).mul(clamp(n1.r.sub(up).mul(2.6).add(1), .45, 1.5)), c = S.mul(lit.mul(.32)).add(this.flat.mul(smoothstep(-40, 160, float(170).sub(depth)).mul(.22).add(.2))), far = exp(t.mul(hz).negate()); L.addAssign(c.mul(T.mul(tr.oneMinus()).mul(far))); L.addAssign(this.air(vec3(rd.x, max(rd.y, .03), rd.z), .5).mul(T.mul(tr.oneMinus()).mul(far.oneMinus()))); T.mulAssign(tr);
        });
        If(T.lessThan(.01), () => { Break(); });
      });
      out.assign(vec4(L, T));
    });
    return out;
  });
  /** Share of the direct sun that gets through the heaps of cloud (cast.ts), when there are any. Set before the first material is made. Apart from `sunIn`, for water under Karl mirrors him, water in the shade of a cloud still mirrors the blue sky. */ cast: ((p: any) => any) | null = null;
  /** Share of the direct sun that gets through Karl to a point. */
  sunIn = Fn(([p]: any[]) => { const w = this.where(p.xz).toVar(), out = float(1).toVar(); If(w.x.greaterThan(.004).and(this.thick.greaterThan(0)), () => { const n = texture(this.grain, p.xz.sub(this.drift).add(this.keyDir.xz.mul(150)).div(3400)).level(0).r, d = w.y.add(n.sub(.5).mul(170)).sub(p.y).max(0).div(this.keyDir.y.max(.2)), s = w.x.mul(.75).add(.25).mul(smoothstep(-.08, .42, w.x.add(n.sub(.5).mul(.75)).mul(min(w.x.mul(9), 1)))); out.assign(exp(d.mul(s).mul(TUNE.karl * .55).mul(this.thick).negate())); }); return out; });
  /** scene.fogNode */
  fog() {
    return Fn(() => {
      const ro = cameraPosition, v = positionWorld.sub(ro), d = length(v).toVar(), rd = v.div(d.max(.001)).toVar(), k = rd.y.mul(d).div(TUNE.hazeTop).toVar(), kk = k.abs().lessThan(.001).select(float(1).sub(k.mul(.5)), exp(k.negate()).oneMinus().div(k)), tau = d.mul(exp(ro.y.max(0).div(-TUNE.hazeTop))).mul(kk).mul(this.hazy), T = exp(vec3(...TUNE.haze as [number, number, number]).mul(tau.negate())).toVar();
      const S = this.air(vec3(rd.x, max(rd.y, .012), rd.z), .55), c = output.rgb.mul(T).add(S.mul(T.oneMinus())).toVar(), f = this.karl(ro, rd, d, this.many()).toVar(); return vec4(c.mul(f.a).add(f.rgb), output.a);
    })();
  }
}
