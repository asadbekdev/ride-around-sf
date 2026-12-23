/** Draws all things of the camps in one go (and one more for what has holes: wire, spokes, crates). All models lie in one texture; a thing is a row of `table` and shows as pieces of 64 triangles, of which there are more the nearer it is. See docs/camps.md. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { loadPacked } from '../../core/pack'; import { picture } from '../../core/picture'; import { uniform, uniformArray } from '../../core/uniform';
const { Fn, abs, attribute, cameraViewMatrix, clamp, cos, dFdx, dFdy, dot, faceDirection, float, fract, fwidth, int, interleavedGradientNoise, ivec2, length, max, mix, normalize, positionGeometry, positionWorld, screenCoordinate, select, sign, sin, smoothstep, step, texture, textureLoad, varyingProperty, vec2, vec3, vec4, vertexIndex } = TSL as any;
/** Things there is room for; then come the fixed colours. */ export const ROWS = 480; const WIDE = 2048, COLS = 5, TRIS = 64;
/** How surfaces answer light, by kind (tools/camps/kit.py): roughness, metal, depth of the folds, folds a metre. */
const LOOK = [[.6, 0, .85, .75], [.95, 0, .2, 2], [.4, 0, 1, .62], [.93, 0, .16, 1.1], [.97, 0, .6, 1.7], [.66, 0, .6, 1.8], [.34, .75, 0, 1], [.46, 0, 0, 1], [.85, 0, 0, 1], [.27, 0, 1.25, 2.1], [.8, 0, .1, 2], [.6, 0, .3, 3], [.9, 0, .5, 1.6], [.34, .75, 0, 1], [.34, .75, 0, 1], [.5, 0, 0, 1]];
const NET = 1, CARD = 3, WOOL = 4, FABRIC = 0, TARP = 2, WIRE = 13, SPOKE = 14;
export interface List { mesh: THREE.Mesh; at: THREE.InstancedBufferAttribute; g: THREE.InstancedBufferGeometry; n: number }
const data = (a: any, w: number, h: number, f: any) => { const x = new THREE.DataTexture(a, w, h, f, THREE.FloatType); x.minFilter = x.magFilter = THREE.NearestFilter; x.generateMipmaps = false; x.flipY = false; x.unpackAlignment = 1; x.needsUpdate = true; return x; };
const linear = (c: number) => (c /= 255) <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
export class Draw {
  group = new THREE.Group(); /** Row: x y z yaw | slope x, slope z, +-(1 + light inside) (below 0: mirrored), seed | colour A, dirt | colour B, size | colour C, footprint. */ table = new Float32Array(COLS * 512 * 4); private tab = data(this.table, COLS, 512, THREE.RGBAFormat);
  /** First piece and number of pieces of model m: near, middle, far, holes at m * 8. */ pieces = new Int32Array(0); names: string[] = []; solid!: List; holes!: List; shade!: List; floor!: List;
  constructor() { this.group.name = 'camps'; }
  async load(ctx: Ctx) {
    const base = new URL('camps/', document.baseURI).href, [{ meta, a }, cloth] = await Promise.all([loadPacked(base + 'models.bin'), picture(base + 'cloth.webp').catch(() => picture(base + 'cloth.webp'))]);   // a busy machine sometimes fails to unpack a picture
    cloth.wrapS = cloth.wrapT = THREE.RepeatWrapping; cloth.minFilter = THREE.LinearMipmapLinearFilter; cloth.generateMipmaps = true; cloth.anisotropy = 4; cloth.flipY = false; this.names = meta.names;
    this.pieces = new Int32Array(meta.names.length * 8); for (let k = 0; k < a.table.length; k += 4) { const o = a.table[k] * 8 + a.table[k + 1] * 2; this.pieces[o] = a.table[k + 2]; this.pieces[o + 1] = a.table[k + 3]; }
    const n = a.kind.length, V = new Float32Array(WIDE * Math.ceil(n * 2 / WIDE) * 4); for (let v = 0; v < n; v++) { const o = v * 8; V[o] = a.pos[v * 3] / 1e4 - 2; V[o + 1] = a.pos[v * 3 + 1] / 1e4 - 2; V[o + 2] = a.pos[v * 3 + 2] / 1e4 - 2; V[o + 3] = a.open[v] + a.sway[v] * 256 + a.kind[v] * 65536; V[o + 4] = a.uv[v * 2] / 8e3; V[o + 5] = a.uv[v * 2 + 1] / 8e3; V[o + 6] = a.nor[v * 2] + 127 + (a.nor[v * 2 + 1] + 127) * 256 + a.col[v] * 65536; }
    const I = new Float32Array(WIDE * Math.ceil(a.idx.length / WIDE)); I.set(a.idx); const T = { verts: data(V, WIDE, V.length / 4 / WIDE, THREE.RGBAFormat), index: data(I, WIDE, I.length / WIDE, THREE.RedFormat), tab: this.tab, cloth };
    meta.pal.forEach((h: string, k: number) => { for (let c = 0; c < 3; c++) this.table[((ROWS + Math.floor(k / COLS)) * COLS + k % COLS) * 4 + c] = linear(parseInt(h.slice(c * 2, c * 2 + 2), 16)); });
    const list = (name: string, mat: THREE.Material, room: number, order = 0): List => {
      const g = new THREE.InstancedBufferGeometry(), at = new THREE.InstancedBufferAttribute(new Float32Array(room * 2), 2); at.setUsage(THREE.StreamDrawUsage); g.setAttribute('piece', at); g.instanceCount = 0;
      if (name === 'floor') { g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, -1, 0, 1, 1, 0, 1, 1, 0, -1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); }
      else { const ix = new Uint16Array(TRIS * 3); for (let k = 0; k < ix.length; k++) ix[k] = k; g.setIndex(new THREE.BufferAttribute(ix, 1)); g.setAttribute('position', new THREE.InstancedBufferAttribute(new Float32Array(room * 3), 3)); }   // there has to be a `position`; nothing reads it
      const mesh = new THREE.Mesh(g, mat); mesh.name = `camps ${name}`; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.visible = false; mesh.renderOrder = order; this.group.add(mesh); return { mesh, at, g, n: 0 };
    };
    const ghost = skin(ctx, T, false); ghost.userData.shadowOnly = true; this.solid = list('things', skin(ctx, T, false), 4096); this.holes = list('holes', skin(ctx, T, true), 256); this.shade = list('shadows', ghost, 2048); this.floor = list('floor', floor(this.tab), 256, 1); this.solid.mesh.receiveShadow = this.holes.mesh.receiveShadow = true; this.shade.mesh.castShadow = true;
  }
  put(l: List, row: number, first: number, count: number) { const a = l.at.array as Float32Array; for (let k = 0; k < count && l.n < l.at.count; k++) { a[l.n * 2] = row; a[l.n * 2 + 1] = first + k; l.n++; } }
  begin() { this.solid.n = this.holes.n = this.shade.n = this.floor.n = 0; }
  end() { for (const l of [this.solid, this.holes, this.shade, this.floor]) { l.g.instanceCount = l.n; l.mesh.visible = l.n > 0; if (!l.n) continue; l.at.clearUpdateRanges(); l.at.addUpdateRange(0, l.n * 2); l.at.needsUpdate = true; } }
  written() { this.tab.needsUpdate = true; }
}
/** The wind as the trees feel it (features/trees/material.ts), at a place. */
const gust = (ctx: Ctx, at: any) => { const w = ctx.u.wind, t = ctx.u.time; return sin(dot(at, w).mul(.06).sub(t.mul(1.1))).mul(.5).add(.5).mul(sin(t.mul(.37).add(at.x.mul(.013))).mul(.3).add(.7)).add(.25).mul(length(w).min(3)); };
function skin(ctx: Ctx, T: any, holes: boolean) {
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }) as any, u = ctx.u as any, night = u.night ?? uniform(0), many = ((ctx.renderer as any).samples || 0) > 0; m.name = holes ? 'camps holes' : 'camps';
  const vN = varyingProperty('vec4', 'cN'), vC = varyingProperty('vec4', 'cC'), vK = varyingProperty('vec4', 'cK'), vU = varyingProperty('vec3', 'cU'); // normal, mirror | colour, dirt | kind, open, height, seed | uv, light from inside
  m.positionNode = Fn(() => {
    const at = attribute('piece', 'vec2'), row = int(at.x).toVar(), c = int(at.y).mul(TRIS * 3).add(int(vertexIndex)).toVar(), v = int(textureLoad(T.index, ivec2(c.bitAnd(WIDE - 1), c.shiftRight(11))).x).mul(2).toVar(), R = (k: number) => textureLoad(T.tab, ivec2(k, row));
    const V0 = textureLoad(T.verts, ivec2(v.bitAnd(WIDE - 1), v.shiftRight(11))).toVar(), V1 = textureLoad(T.verts, ivec2(v.add(1).bitAnd(WIDE - 1), v.add(1).shiftRight(11))).toVar(), t0 = R(0).toVar(), t1 = R(1).toVar(), t2 = R(2).toVar(), t3 = R(3).toVar(), e = int(V0.w).toVar(), f = int(V1.z).toVar();
    const open = float(e.bitAnd(255)).div(255), sway = float(e.shiftRight(8).bitAnd(255)).div(127).toVar(), kind = e.shiftRight(16).bitAnd(15).toVar(), slot = e.shiftRight(20).bitAnd(3).toVar(), col = f.shiftRight(16).bitAnd(63).toVar(), side = sign(t1.z).toVar();
    const nx = float(f.bitAnd(255)).sub(127).div(127).toVar(), ny = float(f.shiftRight(8).bitAnd(255)).sub(127).div(127).toVar(), nz = float(1).sub(abs(nx)).sub(abs(ny)).toVar(), o = max(nz.negate(), 0).toVar(), n = normalize(vec3(nx.sub(select(nx.greaterThanEqual(0), o, o.negate())), ny.sub(select(ny.greaterThanEqual(0), o, o.negate())), nz)).toVar(), p = V0.xyz.mul(t3.w).toVar();
    // cloth moves: a slow heave and a quick flutter, most where nothing holds it; the light on it goes with the slope of the wave
    const ph = t1.w.mul(37).add(p.x.mul(3.1)).add(p.y.mul(4.3)).add(p.z.mul(1.7)).toVar(), g = gust(ctx, t0.xz).toVar(), t = u.time, give = sway.mul(sway.mul(1.4).add(.6)).mul(g).toVar(), h1 = t.mul(2.1).add(ph).toVar(), h2 = t.mul(6.7).add(ph.mul(2.3)).toVar(); p.addAssign(n.mul(sin(h1).mul(.03).add(sin(h2).mul(.011)).add(.012)).mul(give)); p.y.assign(max(p.y, .003)); n.assign(normalize(n.sub(vec3(3.1, 4.3, 1.7).mul(cos(h1).mul(.03).add(cos(h2).mul(.0253))).mul(give))));
    vC.assign(vec4(select(slot.equal(0), textureLoad(T.tab, ivec2(col.mod(COLS), col.div(COLS).add(ROWS))).xyz, select(slot.equal(1), t2.xyz, select(slot.equal(2), t3.xyz, R(4).xyz))), t2.w)); vK.assign(vec4(float(kind), open, p.y, t1.w));
    const lamp = p.sub(vec3(.25, .42, 0)), glow = abs(t1.z).sub(1).mul(select(kind.lessThan(3), 1, 0)).div(dot(lamp, lamp).mul(3.3).add(.42)); vU.assign(vec3(V1.xy, glow));
    p.x.mulAssign(side); n.x.mulAssign(side); const s = sin(t0.w).toVar(), k = cos(t0.w).toVar(); vN.assign(vec4(n.x.mul(k).add(n.z.mul(s)), n.y, n.z.mul(k).sub(n.x.mul(s)), side));
    const q = vec3(p.x.mul(k).add(p.z.mul(s)), p.y, p.z.mul(k).sub(p.x.mul(s))).toVar(); q.y.addAssign(q.x.mul(t1.x).add(q.z.mul(t1.y))); return q.add(t0.xyz);
  })();
  const kind = int(vK.x.add(.5)), look = uniformArray(LOOK.map(l => new THREE.Vector4(...l)), 'vec4').element(kind).toVar('campLook'), is = (k: number) => kind.equal(k), at = vU.xy, seed = vK.w, fold = texture(T.cloth, at.mul(look.w).add(vec2(seed.mul(7.3), seed.mul(3.7)))).toVar('campFold'), stain = texture(T.cloth, at.mul(.31).add(seed.mul(5.1))).b;
  const N0 = normalize(vN.xyz).mul(faceDirection).mul(sign(vN.w));
  m.colorNode = Fn(() => {
    const c = vC.xyz.toVar(), dirt = vC.w, y = vK.z, up = N0.y;
    // blankets: some plain, some striped, some checked
    const q = fract(seed.mul(13.7)), band = (x: any, k: number) => smoothstep(.30, .34, abs(fract(x.mul(k)).sub(.5))).mul(.55).add(smoothstep(.44, .46, abs(fract(x.mul(k * 2).add(.21)).sub(.5))).mul(.35)); const s1 = band(at.x, 4.2), s2 = band(at.y, 4.2);
    c.assign(select(is(WOOL).and(q.greaterThan(.42)), mix(c, c.zxy.mul(.55).add(c.mul(.12)).add(.02), s1.add(s2.mul(step(.68, q))).mul(.62).clamp(0, 1)), c)); c.mulAssign(select(is(CARD), sin(at.x.mul(900)).mul(.02).add(1), float(1)));
    // sun has bleached what looks up, feet and rain have soiled what is low; folds are a little darker
    const lum = dot(c, vec3(.3, .59, .11)), low = smoothstep(.62, 0, y), soft = kind.lessThan(6).or(is(9)).or(is(12)); c.assign(mix(c, vec3(lum).mul(.8).add(c.mul(.35)).add(.03), up.max(0).mul(.26).mul(select(soft, 1, .4)))); const grime = stain.sub(.4).mul(1.3).clamp(0, 1).mul(.3).add(low.mul(fold.b.mul(.75).add(.12))).mul(dirt).clamp(0, .8);
    c.assign(mix(c, vec3(.105, .088, .068), grime.mul(select(is(NET), .2, .85)))); c.mulAssign(mix(float(.55), float(1), vK.y).mul(fold.x.add(fold.y).sub(1).mul(look.z).mul(.12).add(1)));
    if (!holes) return vec4(c, 1);
    // holes: wires 32 mm apart, crossed every 11 cm; spokes; the grid of a milk crate. Finer than a pixel they become a veil.
    const w = fwidth(at).max(1e-6), line = (x: any, f: any, gap: any, wide: any) => { const d = abs(fract(x.div(gap)).sub(.5)).mul(gap), a = clamp(d.sub(float(gap).mul(.5).sub(float(wide).mul(.5))).div(f).add(.5), 0, 1); return mix(a, float(wide).div(gap), smoothstep(.35, .9, f.div(gap))); };
    const wire = max(line(at.x, w.x, .032, .0042), line(at.y, w.y, .11, .005)), r = at.sub(.5).mul(2), l = length(r), an = (TSL as any).atan(r.y, r.x).div(6.2832), sp = line(an.add(fract(l.mul(.5)).mul(.02)), fwidth(l).mul(.5).div(l.max(.08)).div(3.14), 1 / 28, float(.0016).div(l.max(.06))).mul(step(l, .985)), crate = max(line(at.x, w.x, .037, .011), line(at.y, w.y, .037, .012));
    const a = select(is(WIRE), wire, select(is(SPOKE), sp, crate)); return vec4(c, many ? a : step(interleavedGradientNoise(screenCoordinate.xy), a));
  })();
  if (holes) { m.alphaTest = many ? .02 : .5; m.alphaToCoverage = many; }
  m.roughnessNode = clamp(look.x.add(vC.w.mul(stain).mul(.22)), .1, 1); m.metalnessNode = look.y; m.aoNode = mix(float(.25), float(1), vK.y);
  m.normalNode = Fn(() => {
    const d = fold.xy.sub(.5).mul(2).mul(look.z).mul(.62), p1 = dFdx(positionWorld), p2 = dFdy(positionWorld), u1 = dFdx(at), u2 = dFdy(at), s = sign(u1.x.mul(u2.y).sub(u2.x.mul(u1.y))), A = p1.mul(u2.y).sub(p2.mul(u1.y)).mul(s), B = p2.mul(u1.x).sub(p1.mul(u2.x)).mul(s), q = max(dot(A, A), dot(B, B)).max(1e-20).inverseSqrt(); return normalize(cameraViewMatrix.mul(vec4(normalize(N0.sub(A.mul(q).mul(d.x)).sub(B.mul(q).mul(d.y))), 0)).xyz);
  })();
  // a lantern inside: warm, strongest near it, through the colour of the cloth
  if (!holes) m.emissiveNode = vC.xyz.mul(.85).add(.05).mul(vec3(1, .72, .4)).mul(vU.z).mul(night).mul(select(is(FABRIC).or(is(NET)).or(is(TARP)), 1, 0)).mul(fold.b.mul(.5).add(.75));
  return m as THREE.MeshStandardNodeMaterial;
}
/** The dark under a thing, softer than any shadow map. */
function floor(tab: any) {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 }) as any; m.name = 'camps floor'; const half = varyingProperty('vec4', 'cF');
  m.positionNode = Fn(() => { const row = int(attribute('piece', 'vec2').x).toVar(), R = (k: number) => textureLoad(tab, ivec2(k, row)), t0 = R(0).toVar(), t1 = R(1).toVar(), z = int(R(4).w).toVar(), h = vec2(float(z.div(1024)), float(z.mod(1024))).div(200).toVar(), g = positionGeometry.xz.mul(h.add(.16)).toVar(); half.assign(vec4(g, h)); const s = sin(t0.w), k = cos(t0.w), x = g.x.mul(k).add(g.y.mul(s)).toVar(), y = g.y.mul(k).sub(g.x.mul(s)).toVar(); return vec3(x, x.mul(t1.x).add(y.mul(t1.y)).add(.012), y).add(t0.xyz); })();
  const q = abs(half.xy).sub(half.zw.sub(.12)).max(0); m.colorNode = vec3(0); m.opacityNode = smoothstep(.27, 0, length(q)).mul(.5); return m as THREE.MeshBasicNodeMaterial;
}
