/** What the parts of the distance share: which tiles stand, how far things may be, the sky as seen by the light feature. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { T } from '../../core/tile'; import { bitmap } from '../../core/image';
const { Fn, vec2, vec3, float, texture, cameraPosition, length, max, mix, min, exp, normalize, dot } = TSL as any;
export const W = 60, D = 58, I0 = -30, J0 = -28;
/** 1 where a real tile stands; row j, column i, from tile (-30, -28). A border of nothing all round. */
export class Mask {
  tex = new THREE.DataTexture(new Uint8Array((W + 2) * (D + 2)), W + 2, D + 2, THREE.RedFormat); n = 0; private d = this.tex.image.data as unknown as Uint8Array;
  constructor() { this.tex.magFilter = this.tex.minFilter = THREE.NearestFilter; this.tex.needsUpdate = true; }
  set(i: number, j: number, on: boolean) { const k = (j - J0 + 1) * (W + 2) + i - I0 + 1; if (!!this.d[k] === on) return; this.d[k] = on ? 255 : 0; this.n += on ? 1 : -1; this.tex.needsUpdate = true; }
  has(i: number, j: number) { return i >= I0 && j >= J0 && i < I0 + W && j < J0 + D && this.d[(j - J0 + 1) * (W + 2) + i - I0 + 1] > 0; }
  /** at a place in metres */ at = (p: any) => this.cell(p.div(T).floor());
  /** at a tile */ cell = (c: any) => texture(this.tex, c.sub(vec2(I0 - 1.5, J0 - 1.5)).div(vec2(W + 2, D + 2)).clamp(0, 1)).level(0).r;
  /** 1 where a tile stands and its neighbours too, or the place lies more than m metres inside it: a rim stays behind so that no crack opens between near and far */
  inside = (p: any, m: number) => { const s = p.div(T).fract().sub(.5).sign().mul(m); return this.at(p).mul(this.at(p.add(vec2(s.x, 0)))).mul(this.at(p.add(vec2(0, s.y)))); };
}
/** Beyond SQ metres, things are pulled in along the line of sight, so that Mount Diablo at 50 km still lies in front of the far plane (40 km) and of the sky (39 km). The picture stays the same. */
const SQ = 24000, SK = .11;
export const pull = Fn(([p]: any[]) => { const v = p.sub(cameraPosition).toVar(), d = length(v).toVar(); return cameraPosition.add(v.mul(min(float(1), mix(float(SQ).div(d), float(1), SK)))); });
/** The light feature's sky and sun, when it is there; a plain blue gradient when not. */
const mods = import.meta.glob('../light/index.ts', { eager: true }) as Record<string, any>;
export function heaven(ctx: any) {
  // what the water mirrors when it lies under the fog bank
  const fog = (sun: any, flat: any) => (d: any) => sun.mul(.045).add(flat.mul(.42)).mul(max(d.y, 0).mul(.56).add(1.28));
  const v = Object.values(mods)[0]?.feature?.veil, lamps = Object.values(mods)[0]?.feature?.lamps; const u = ctx.u; /** what the water mirrors of the lit city */ const town = (p: any, r: any, sig: any, wave: any = float(0)) => lamps ? lamps.mirror(p, r, sig, wave) : vec3(0);
  if (v?.air && v?.sun && v?.flat) return { fog: fog(v.sun, v.flat), sky: (d: any, glare = .3) => v.air(d, glare), sun: v.sun, flat: v.flat, dir: v.keyDir ?? u.sunDir, through: (p: any) => v.sunIn ? v.sunIn(p) : float(1), /** what clouds leave of the sun */ shade: (p: any) => v.cast ? v.cast(p) : float(1), night: v.night ?? float(0), town, real: true };
  return { fog: fog(vec3(3.2, 2.9, 2.5), vec3(.75, .95, 1.25)), sky: (d: any) => mix(vec3(.42, .56, .72), vec3(.16, .3, .56), max(d.y, 0).pow(.5)).mul(1.1), sun: vec3(3.2, 2.9, 2.5), flat: vec3(.75, .95, 1.25), dir: u.sunDir, through: () => float(1), shade: () => float(1), night: float(0), town, real: false };
}
export async function picture(url: string, o: { max?: number; srgb?: boolean; mips?: boolean; data?: boolean; aniso?: number } = {}) {
  let img = await bitmap(new URL(url, document.baseURI).href); if (o.max && Math.max(img.width, img.height) > o.max) { const k = o.max / Math.max(img.width, img.height); const b = await createImageBitmap(img, { resizeWidth: img.width * k, resizeHeight: img.height * k, resizeQuality: 'high', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); img.close(); img = b; }
  const t = new THREE.Texture(img as any); t.flipY = false; t.colorSpace = o.srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.magFilter = THREE.LinearFilter; t.generateMipmaps = o.mips !== false; t.minFilter = t.generateMipmaps ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = o.aniso ?? 1; t.userData.still = true; t.needsUpdate = true; return t;
}
