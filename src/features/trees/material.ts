/** What trees are made of: leaves that let light through, bark, wind. One shader for the near trees and one for the light ones that looks its corners up in a table. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { LAYERS, LEAF, SIZE } from './grow'; import { TABLE_W, type Loaded } from './load.worker';
const { Fn, attribute, cameraViewMatrix, cos, cross, dFdx, dFdy, Discard, dot, float, If, int, ivec2, length, log2, max, mix, normalize, positionLocal, positionViewDirection, positionWorld, screenCoordinate, select, sign, sin, smoothstep, texture, textureLoad, varyingProperty, vec2, vec3, vec4, vertexIndex, diffuseColor, normalView, interleavedGradientNoise, fwidth } = TSL as any;
/** Wrapped light on leaves and light through them. leaf = 0 (bark) .. 1, through = colour of the light that comes through. Shadows arrive in lightColor. */
class LeafLight extends (THREE as any).PhysicalLightingModel {
  constructor(private leaf: any, private through: any, private shine: any, private sunny: any) { super(); }
  direct({ lightDirection, lightColor: full, reflectedLight }: any) {
    const lightColor = full.mul(this.sunny), nl = normalView.dot(lightDirection), V = positionViewDirection, wrap = nl.add(.5).div(1.5).clamp(), hit = mix(nl.clamp(), wrap.mul(wrap).mul(.86).add(wrap.mul(.14)), this.leaf), back = V.dot(lightDirection.negate()).clamp(), thru = back.pow(5).mul(1.5).add(.34).mul(nl.mul(-.4).add(.6)).mul(this.leaf);
    reflectedLight.directDiffuse.addAssign(lightColor.mul(diffuseColor.rgb.mul(hit).add(this.through.mul(thru))).mul(1 / Math.PI)); const h = normalize(lightDirection.add(V)); reflectedLight.directSpecular.addAssign(lightColor.mul(normalView.dot(h).clamp().pow(22).mul(this.shine).mul(nl.clamp())));
  }
  // the light of the sky comes through leaves as well as off them; without that a crown in the shade is black
  indirectDiffuse(b: any) { super.indirectDiffuse(b); b.context.reflectedLight.indirectDiffuse.mulAssign(mix(vec3(1), vec3(2, 2.15, 1.3), this.leaf)); /* what comes through is yellow-green */ }
  // bent normals often look away from the eye, where every surface shines: leaves must not
  indirectSpecular(b: any) { super.indirectSpecular(b); b.context.reflectedLight.indirectSpecular.mulAssign(mix(float(1), float(.18), this.leaf)); }
}
export class LeafMaterial extends THREE.MeshStandardNodeMaterial { /** The same position to the last bit in both draws of a tree (see `veiled`). */ setup(b: any) { b.context.invariant = true; return super.setup(b); }  leaf: any = float(1); through: any = vec3(0); shine: any = float(.02); /** Share of the sun that gets there. */ sunny: any = float(1); setupLightingModel() { return new LeafLight(this.leaf, this.through, this.shine, this.sunny) as any; } }
export interface Maps { color: THREE.DataArrayTexture; normal: THREE.DataArrayTexture; cut: THREE.DataTexture; table: THREE.DataTexture; stride: number }
export function maps(l: Loaded): Maps {
  const color = new THREE.DataArrayTexture(l.color as any, l.size, l.size, LAYERS), normal = new THREE.DataArrayTexture(l.normal as any, l.size, l.size, LAYERS); color.colorSpace = THREE.SRGBColorSpace; normal.format = THREE.RGFormat;
  for (const t of [color, normal]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; }
  const q = new Uint8Array(8 * LAYERS * 4); for (let k = 0; k < q.length; k++) q[k] = l.cut[k] * 255; const cut = new THREE.DataTexture(q, 8, LAYERS * 4, THREE.RedFormat); cut.magFilter = cut.minFilter = THREE.LinearFilter; cut.needsUpdate = true;
  const table = new THREE.DataTexture(l.table as any, TABLE_W, l.tableH, THREE.RGBAFormat, THREE.FloatType); table.magFilter = table.minFilter = THREE.NearestFilter; table.userData.still = true; table.needsUpdate = true; return { color, normal, cut, table, stride: l.stride };
}
/** Coverage that stays the same however small the picture gets: the cut moves with the mip. */
export const coverage = (m: Maps, a: any, uv: any, layer: any, blur = 0) => { const g = uv.mul(SIZE), l = log2(max(max(length(dFdx(g)), length(dFdy(g))), 1)).add(blur).clamp(0, 7), quarter = uv.y.fract().greaterThan(.5).select(2, 0).add(uv.x.fract().greaterThan(.5).select(1, 0)), row = float(layer).mul(4).add(quarter).add(.5).div(LAYERS * 4); return texture(m.cut, vec2(l.add(.5).div(8), row)).level(0).r; };
/** A tree that is only partly there: fewer samples of a pixel (with a little noise) where the picture has several, else fewer pixels. fade: 0 gone, 1 or more whole. */
export const dither = (a: any, fade: any, many: boolean) => { const n = interleavedGradientNoise(screenCoordinate.xy); return a.mul(fade.greaterThanEqual(1).select(1, many ? fade.add(n.sub(.5).mul(.25)).clamp() : n.lessThan(fade).select(1, 0))); };
/** Bends normals with the picture; works out the frame from how position and uv change across the screen. */
export const bump = (N: any, uv: any, n: any, k: any) => { const p1 = dFdx(positionWorld), p2 = dFdy(positionWorld), u1 = dFdx(uv), u2 = dFdy(uv), s = sign(u1.x.mul(u2.y).sub(u2.x.mul(u1.y))), T = p1.mul(u2.y).sub(p2.mul(u1.y)).mul(s), B = p2.mul(u1.x).sub(p1.mul(u2.x)).mul(s), q = max(dot(T, T), dot(B, B)).max(1e-20).inverseSqrt(); return normalize(N.add(T.mul(q).mul(n.x.mul(k))).sub(B.mul(q).mul(n.y.mul(k)))); };
class Cut extends THREE.MeshBasicNodeMaterial { setup(b: any) { b.context.invariant = true; return super.setup(b); } }
/** Leaves stand in front of leaves, ten deep in a wood. So the shapes come first, depth only, and then the light is worked out for the ones in front alone. Gives the material for the first draw and readies `mat` for the second. */
export function veiled(mat: any, position: any, alpha: any) { const p = new Cut({ side: THREE.DoubleSide }); p.positionNode = position; p.colorNode = vec4(0, 0, 0, alpha); p.alphaToCoverage = mat.alphaToCoverage; p.colorWrite = false; p.fog = false; mat.depthWrite = false; return p; }
/** Shows the shapes of `m` first. */
export function twice(m: THREE.Mesh, first: THREE.Material): THREE.Mesh { const q = new THREE.Mesh(m.geometry, first); q.name = m.name + ', shapes'; q.frustumCulled = m.frustumCulled; q.matrixAutoUpdate = false; q.renderOrder = -.5; m.renderOrder = .5; return q; }
/** Slow sway of the whole tree plus a flutter of single twigs. at: where it stands, p: offset from its foot. */
export const blow = (ctx: Ctx, at: any, p: any, flutter: any, own: any) => { const w = ctx.u.wind, t = ctx.u.time, v = length(w).min(4), h = p.y.max(0), gust = sin(dot(at.xz, w).mul(.06).sub(t.mul(1.1))).mul(.5).add(.5).mul(sin(t.mul(.37).add(at.x.mul(.013))).mul(.3).add(.7)), k = h.mul(h).mul(.00042).mul(gust.mul(1.4).add(.35)).add(sin(t.mul(1.7).add(at.x).add(at.z)).mul(h).mul(.0006).mul(v)), a = own.mul(37).add(at.x), f = sin(t.mul(own.mul(2).add(3.1)).add(a)).add(sin(t.mul(7.3).add(a.mul(1.7))).mul(.4)).mul(flutter).mul(gust.mul(.7).add(.35)).mul(v).mul(.021); return vec3(w.x.mul(k).add(f.mul(.8)), f, w.y.mul(k).add(f.mul(.6))); };
/** table = true: corners come from the table of light trees, else from the geometry. shadow = true: only for the shadow pass. */
export function treeMaterial(ctx: Ctx, m: Maps, table: boolean, shadow = false) {
  const mat = new LeafMaterial({ side: THREE.DoubleSide, roughness: .72, metalness: 0 }), many = ((ctx.renderer as any).samples || 0) > 0, A = attribute('iA', 'vec4'), B = attribute('iB', 'vec4'), C = attribute('iC', 'vec4');
  const vN = varyingProperty('vec3', 'treeN'), vUv = varyingProperty('vec2', 'treeUv'), vS = varyingProperty('vec4', 'treeS'), vT = varyingProperty('vec4', 'treeT'), vH = varyingProperty('vec3', 'treeH');       // S: shade, layer, fade, own number; T: tint, light; H: height above the foot, share of sky at the trunk, 1 = eucalyptus
  mat.positionNode = Fn(() => {
    let p: any, n: any, uv: any, s: any;
    if (table) { const i = int(B.z.add(.5)).mul(m.stride).add(int(vertexIndex)).mul(3).toVar(), g = (k: number) => { const j = i.add(k); return textureLoad(m.table, ivec2(j.mod(TABLE_W), j.div(TABLE_W))); }, a = g(0).toVar(), b = g(1).toVar(), c = g(2).toVar(); p = a.xyz; n = b.xyz; uv = c.xy; s = vec4(a.w, c.z, c.w, b.w); }
    else { const q = attribute('misc', 'vec4'); p = positionLocal; n = attribute('nor', 'vec4').xyz; uv = attribute('uv', 'vec2'); s = vec4(q.xyz, q.w.mul(255)); }
    s = s.toVar(); const layer = s.w.add(.5).floor(), c = cos(A.w), d = sin(A.w), q = p.mul(vec3(B.y, B.x, B.y)).toVar(); q.x.addAssign(B.w.mul(q.y)); const r = vec3(q.x.mul(c).add(q.z.mul(d)), q.y, q.z.mul(c).sub(q.x.mul(d))).toVar();
    vN.assign(vec3(n.x.mul(c).add(n.z.mul(d)), n.y, n.z.mul(c).sub(n.x.mul(d)))); vUv.assign(uv); vS.assign(vec4(s.x, layer, C.w, s.z)); const own = fractOf(s.z.mul(7.13).add(A.x)); vT.assign(vec4(C.x.add(own.sub(.5).mul(.34)), C.y.mul(own.mul(.24).add(.88)), 0, 0));
    vH.assign(vec3(r.y, A.w.greaterThan(9).select(smoothstep(0, 14, r.y).mul(.5).add(.42), smoothstep(-.05, .5, r.y).mul(.3).add(.7)), layer.equal(6).select(1, 0))); r.addAssign(blow(ctx, A.xyz, r, s.y, s.z)); const gone = layer.greaterThanEqual(LEAF).and(fractOf(s.z.mul(3.77).add(A.z)).lessThan(C.z)); return A.xyz.add(r.mul(gone.select(0, 1)));
  })();
  // light trees are read from a coarser picture: calmer crowns, less sparkle
  const layer = vS.y.add(.5).floor(), blur = table && !shadow ? .9 : 0, soft = (t: any) => blur ? t.bias(blur) : t, tex = soft(texture(m.color, vUv).depth(int(layer))), leaf = layer.greaterThanEqual(LEAF).select(1, 0).toFloat();
  if (shadow) { mat.maskShadowNode = Fn(() => tex.a.greaterThan(coverage(m, tex.a, vUv, layer)))(); return mat; }
  const nm = soft(texture(m.normal, vUv).depth(int(layer))).xy.mul(2).sub(1), N = bump(normalize(vN), vUv, nm, mix(float(1.25), float(.75), leaf));
  // a card seen from its edge is a smear, not a twig: up close it goes (leaves of palms and cordylines are shapes of their own and stay)
  const card = leaf.mul(select(layer.equal(LEAF + 4).or(layer.equal(LEAF + 5)).or(layer.equal(LEAF + 10)), 0, 1)), flat = table || ctx.quality === 'low' ? null : mix(float(1), smoothstep(.08, .22, normalize(cross(dFdx(positionWorld), dFdy(positionWorld))).dot(normalize(ctx.u.eye.sub(positionWorld))).abs()), card);
  const seen = (t: any) => { const c = coverage(m, t.a, vUv, layer, blur), a = t.a.sub(flat ? mix(1.05, c, flat) : c).div(fwidth(t.a).max(.004)).add(.5).clamp().toVar(); a.assign(dither(a, vS.z, many)); Discard(a.lessThan(.12)); return a; };
  const col = Fn(() => { const t = tex.toVar(), a = seen(t); const w = vec3(vT.x.mul(.30).add(1), 1, float(1).sub(vT.x.mul(.22))), shade = mix(float(1), vS.x.mul(.38).add(.62), leaf); const foot = mix(vec3(1), mix(vec3(.62, .52, .45), vec3(.9, .87, .84), smoothstep(.2, 5, vH.x.add(sin(vUv.x.mul(6.2832).add(vT.x.mul(9))).mul(.9)).add(t.g.mul(2)))), vH.z).mul(vH.y.mul(.35).add(.65)); return vec4(t.rgb.mul(mix(foot, w, leaf)).mul(mix(vT.y.mul(.5).add(.5), vT.y, leaf)).mul(shade), a); })();
  mat.colorNode = col; mat.alphaToCoverage = true; mat.normalNode = cameraViewMatrix.mul(vec4(N, 0)).xyz; mat.aoNode = mix(vS.x.mul(vH.y), vS.x.mul(.62).add(.38), leaf); mat.leaf = leaf; mat.through = diffuseColor.rgb.mul(vec3(1.7, 1.5, .55)).mul(vS.x.mul(.6).add(.4)); mat.shine = leaf.mul(.012).add(.006); mat.userData.first = veiled(mat, mat.positionNode, Fn(() => seen(tex.toVar()))()); return mat;
}
const fractOf = (v: any) => v.fract();
