/** What bicycles and scooters are made of, and how their parts move: one material for all of them. All meshes lie in one texture ("vertex pulling", like features/people/gpu.ts);
 *  an instance says which mesh it is, how the bars stand and how far wheels and cranks have turned. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { uniform, uniformArray } from '../../core/uniform';
const { Fn, If, abs, attribute, cameraViewMatrix, clamp, cos, cross, dot, float, fract, int, ivec2, max, min, mix, normalize, positionWorld, screenCoordinate, select, sin, smoothstep, textureLoad, varyingProperty, vec2, vec3, vec4, vertexIndex } = TSL as any;
/** Numbers of tools/wheels/make.py. */
const PAINT = 0, TAIL = 6, HEAD = 7, WALL = 8, RIM = 9, SADDLE = 5, SPOKE = 11, STEER = 1, FRONT = 2, REAR = 3, CRANK = 4, PEDR = 5, PEDL = 6;
/** Tyres with light sides, brown saddle, black rims, a tail lamp that blinks by day too: bits on top of the colour. */ export const TAN = 16, BROWN = 32, DARK = 64, BLINK = 128;
/** Plain colours without names. The first ten for bicycles, the last two for scooters. */
export const COLOURS = [0x16382c, 0x182a48, 0x15161a, 0xd9d3c4, 0x7c1f1c, 0x5c7f94, 0x8d9296, 0xb4551f, 0x1d5c62, 0x4a1a2e, 0xdedbd2, 0x40566e], CREAM = 10, SLATE = 11;
/** r, g, b as the light sees them, roughness; metal. PAINT, WALL, RIM and SADDLE are changed by the instance. */
const STUFF: [number, number, number, number, number][] = [[1, 1, 1, .3, .12], [.021, .021, .022, .9, 0], [.022, .022, .023, .55, 0], [.52, .53, .54, .36, .9], [.6, .6, .6, .2, 1], [.02, .019, .018, .62, 0], [.42, .008, .006, .22, 0], [.75, .76, .78, .15, 0], [.024, .024, .025, .86, 0], [.5, .51, .52, .34, .9], [.8, .24, .012, .25, 0], [.55, .56, .57, .3, .9], [.55, .37, .13, .3, 1], [.012, .012, .013, .2, .1], [.018, .018, .019, .5, 0]];
export const night = uniform(0);
export interface Shapes { verts: THREE.Texture; index: THREE.Texture; /** Per kind: front axle y, z, rear axle y, z; steering axis y, z, slope. */ axles: THREE.Vector4[]; steer: THREE.Vector4[] }
export function materials(s: Shapes, time: any, sunDir: any) {
  const c = new THREE.Color(), PAL = uniformArray(COLOURS.map(h => { c.setHex(h); return new THREE.Vector3(c.r, c.g, c.b); }), 'vec3'), MAT = uniformArray(STUFF.map(q => new THREE.Vector4(q[0], q[1], q[2], q[3])), 'vec4'), MET = uniformArray(STUFF.map(q => q[4]), 'float'), AX = uniformArray(s.axles, 'vec4'), ST = uniformArray(s.steer, 'vec4');
  const vN = varyingProperty('vec3', 'wN'), vC = varyingProperty('vec4', 'wC'), vP = varyingProperty('vec4', 'wP'), vX = varyingProperty('vec4', 'wX'); // colour + roughness; place on the part + ao; metal, there, light, dust
  const roll = (y: any, z: any, a: any) => { const k = cos(a), q = sin(a); return vec2(y.mul(k).sub(z.mul(q)), y.mul(q).add(z.mul(k))); }, spinning = (q: any, v: any) => v.add(cross(q.xyz, cross(q.xyz, v).add(v.mul(q.w))).mul(2));
  const place = (shadow: boolean) => Fn(() => {
    const A = attribute('at', 'vec4'), Q = attribute('turn', 'vec4'), L = attribute('look', 'vec4'), M = attribute('mesh', 'vec4'), X = attribute('more', 'vec4'), c = int(M.y.add(min(float(vertexIndex), M.z.sub(1)))).toVar(), v = int(M.x).add(int(textureLoad(s.index, ivec2(c.bitAnd(2047), c.shiftRight(11))).x)).mul(2).toVar(), w = v.add(1).toVar();
    const V0 = textureLoad(s.verts, ivec2(v.bitAnd(2047), v.shiftRight(11))).toVar(), V1 = textureLoad(s.verts, ivec2(w.bitAnd(2047), w.shiftRight(11))).toVar(), code = int(V0.w).toVar(), mat = code.bitAnd(15).toVar(), part = code.shiftRight(4).toVar(), p = V0.xyz.toVar(), n = V1.xyz.toVar(), kind = int(M.w).toVar(), ax = AX.element(kind).toVar(), own = p.toVar();
    if (!shadow) If(mat.equal(SPOKE), () => { p.addAssign(n.mul(max(X.z.mul(.00052).sub(.001), 0))); }); // no thinner than half a dot of the screen
    const about = (y: any, z: any, a: any) => { const r = roll(p.y.sub(y), p.z.sub(z), a).toVar(), m = roll(n.y, n.z, a).toVar(); p.assign(vec3(p.x, r.x.add(y), r.y.add(z))); n.assign(vec3(n.x, m.x, m.y)); };
    If(part.equal(REAR), () => about(ax.z, ax.w, L.y)).ElseIf(part.equal(FRONT), () => about(ax.x, ax.y, L.w)).ElseIf(part.equal(CRANK), () => about(float(.29), float(.17), L.z)).ElseIf(part.greaterThan(CRANK), () => { const up = select(part.equal(PEDR), float(.17), float(-.17)), r = roll(up, float(0), L.z); p.addAssign(vec3(0, r.x.sub(up), r.y)); });
    If(part.equal(STEER).or(part.equal(FRONT)), () => { const t = ST.element(kind).toVar(), u = normalize(vec3(0, 1, t.z.negate())).toVar(), o = vec3(0, t.x, t.y), k = cos(L.x).toVar(), q = sin(L.x).toVar(), turn = (v: any) => v.mul(k).add(cross(u, v).mul(q)).add(u.mul(dot(u, v)).mul(k.oneMinus())); p.assign(turn(p.sub(o).toVar()).add(o)); n.assign(turn(n.toVar())); });
    const out = spinning(Q, p).add(A.xyz); if (shadow) return out.sub(sunDir.mul(.02));
    const look = int(X.x).toVar(), bit = (b: number) => look.div(b).bitAnd(1).equal(1), m = MAT.element(mat).toVar(), rgb = m.xyz.toVar(), rough = m.w.toVar(), metal = MET.element(mat).toVar();
    If(mat.equal(PAINT), () => { rgb.assign(PAL.element(look.bitAnd(15))); }).ElseIf(mat.equal(WALL), () => { If(bit(TAN), () => { rgb.assign(vec3(.40, .235, .115)); }); }).ElseIf(mat.equal(SADDLE), () => { If(bit(BROWN), () => { rgb.assign(vec3(.17, .066, .024)); rough.assign(.5); }); }).ElseIf(mat.equal(RIM), () => { If(bit(DARK), () => { rgb.assign(vec3(.02)); rough.assign(.4); metal.assign(.2); }); });
    // spokes that turn fast are only a haze; far ones cover less than a dot
    const there = A.w.mul(select(mat.equal(SPOKE), mix(float(1), float(.34), X.y).mul(min(float(1.9).div(max(X.z.mul(.5), 1.9)), 1)), float(1)));
    const lamp = select(mat.equal(TAIL), night.mul(5).add(select(bit(BLINK), select(fract(time.mul(1.6).add(X.w.mul(7))).lessThan(.45), float(2.2), float(0)), float(0))), select(mat.equal(HEAD), night.mul(11), float(0)));
    vN.assign(spinning(Q, n)); vC.assign(vec4(rgb, rough)); vP.assign(vec4(own, V1.w)); vX.assign(vec4(metal, there, lamp, X.w)); return out;
  })();
  const m: any = new THREE.MeshStandardNodeMaterial(); m.name = 'bicycle'; m.positionNode = place(false); m.normalNode = normalize(cameraViewMatrix.mul(vec4(vN, 0)).xyz);
  m.maskNode = Fn(() => { const n = fract(fract(dot(screenCoordinate.xy, vec2(.06711056, .00583715))).mul(52.9829189)); return n.lessThan(vX.y); })();
  const low = smoothstep(.75, .05, vP.y), wave = sin(vP.y.mul(41).add(vP.z.mul(23))).mul(sin(vP.z.mul(37).sub(vP.x.mul(51)))).mul(.25).add(.75), dirt = clamp(low.mul(.42).add(max(vN.y, 0).mul(.14)).mul(vX.w).mul(wave), 0, .5).toVar('wDirt');
  m.colorNode = vec4(mix(vC.rgb, vec3(.17, .15, .125), dirt), 1); m.roughnessNode = mix(vC.w, float(.93), dirt); m.metalnessNode = vX.x.mul(dirt.oneMinus()); m.aoNode = vP.w; m.emissiveNode = vC.rgb.mul(vX.z);
  m.receivedShadowPositionNode = positionWorld.add(vN.mul(.03)); m.envMapIntensity = 1;
  const shade: any = new THREE.MeshBasicNodeMaterial(); shade.name = 'bicycle shadow'; shade.positionNode = place(true); shade.colorWrite = false; shade.depthWrite = false; shade.depthTest = false; shade.side = THREE.DoubleSide;
  return { body: m as THREE.Material, shade: shade as THREE.Material };
}
