/** The skin of every house: one solid material and one with holes (railings). What a surface is comes with each vertex (see emit.ts). */
import * as THREE from 'three/webgpu'; import { pixels } from '../../core/image';
import * as TSL from 'three/tsl'; import { uniform, uniformArray } from '../../core/uniform';
import { across } from '../../core/windows';
type N = any;
const { Discard, Fn, If, abs, attribute, cameraPosition, cameraViewMatrix, clamp, cos, cross, dFdx, dFdy, dot, exp, float, floor, fract, fwidth, hash, max, min, mix, mod, normalize, positionLocal, positionWorld, pow, property, reflect, select, sin, smoothstep, specularColor, specularColorBlended, specularF90, step, texture, varying, vec2, vec3, vec4 } = TSL as N;
/** Pictures: how many metres one covers, how strong the relief, how much of its brightness shows, roughness added. */
const LOOK: [number, number, number, number][] = [[1, .9, 1, 0], [1, .9, 1, 0], [1.3, .26, .7, 0], [1.2, .5, .7, 0], [1.6, .8, .9, 0], [2, .6, .9, 0], [1.05, 1, 1, 0], [1.9, .7, 1, 0], [1.05, .9, 1, 0], [1, 1, 1, 0], [1.1, .9, 1, 0], [2, .8, 1, 0], [1, .15, .3, -.12]];
const LAYERS = 12;
export async function skins(base: string): Promise<THREE.DataArrayTexture> {
  const [p, q] = await Promise.all(['skin', 'skin2'].map(n => pixels(new URL(`houses/${n}.webp`, base).href))), SIZE = p.width, a = p.data, b = q.data, out = new Uint8Array(SIZE * SIZE * 4 * LAYERS);
  for (let l = 0; l < LAYERS; l++) for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) { const s = ((l * SIZE + SIZE - 1 - y) * SIZE + x) * 4, d = ((l * SIZE + y) * SIZE + x) * 4; out[d] = a[s]; out[d + 1] = a[s + 1]; out[d + 2] = b[s]; out[d + 3] = b[s + 1]; }
  const t = new THREE.DataArrayTexture(out, SIZE, SIZE, LAYERS); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
export function materials(tex: THREE.DataArrayTexture, u: { sunDir: N; sunColor: N; skyColor: N; night: N }) {
  const sun = u.sunDir, night = u.night;
  const mat = new THREE.MeshStandardNodeMaterial(), info = varying(attribute('info', 'vec4') as N) as N, col = varying(attribute('color', 'vec4') as N) as N, nor = varying((attribute('normal', 'vec4') as N)) as N, uv = varying(attribute('uv', 'vec2') as N) as N, pos = varying(positionLocal as N) as N;
  const look = uniformArray(LOOK.map(l => new THREE.Vector4(...l)), 'vec4') as N, oN = property('vec3', 'houseNormal') as N, oR = property('float', 'houseRough') as N, oE = property('vec3', 'houseGlow') as N, oA = property('float', 'houseLight') as N, oS = property('float', 'houseShine') as N;
  /** A room behind the glass, curtains and blinds. p = place on the pane in metres, wh = its size, v = way the eye looks (right, up, in < 0), s = 0..1 for this window. Gives albedo and how much lamp light it holds. */
  const room = Fn(([p, wh, v, s, ss]: N[]) => {
    const deep = float(3.2).add(s.mul(2)), x0 = float(-.6).sub(ss), x1 = wh.x.add(.5).add(s), y0 = float(-.75), y1 = wh.y.add(.35), d = v.z.negate().max(.05), tz = deep.div(d), tx = select(v.x.greaterThan(0), x1.sub(p.x), p.x.sub(x0)).div(abs(v.x).max(.001)), ty = select(v.y.greaterThan(0), y1.sub(p.y), p.y.sub(y0)).div(abs(v.y).max(.001)), t = min(tz, min(tx, ty)), q = p.add(v.xy.mul(t)), z = t.mul(d), fall = exp(z.mul(-.55)).mul(.85).add(.15);
    const tone = mix(vec3(.62, .58, .5), vec3(.5, .55, .56), fract(s.mul(7.3))), c = vec3(0).toVar();
    c.assign(select(ty.lessThan(min(tz, tx)), select(v.y.greaterThan(0), vec3(.75), vec3(.22, .14, .09)), tone)); // ceiling, floor, walls
    const pic = step(.35, fract(q.x.mul(.45).add(s.mul(5)))).mul(step(.9, q.y)).mul(step(q.y, 1.7)).mul(step(tz, min(tx, ty))); c.mulAssign(mix(float(1), float(.45), pic)); // pictures, shelves
    const low = step(q.y, .25).mul(step(tz, min(tx, ty))); c.mulAssign(mix(float(1), float(.35), low)); return vec4(c, fall);
  });
  const shade = Fn(() => {
    const id = floor(info.x.mul(255).add(.5)), N0 = normalize(nor.xyz), up = abs(N0.y).greaterThan(.92), T = normalize(select(up, vec3(1, 0, 0), vec3(N0.z, 0, N0.x.negate()))), B = cross(N0, T), seed = info.w, cell = id.greaterThan(31.5), glass = id.greaterThan(15.5).and(id.lessThan(31.5)), kind = select(cell, id.sub(32), id);
    const layer = select(kind.greaterThan(11.5), float(3), kind), L = look.element(min(kind, float(12)).toInt()), p2 = vec2(dot(pos, T), dot(pos, B)).add(vec2(seed.mul(3.7), seed.mul(1.9))), s = texture(tex, p2.div(L.x)).depth(layer.toInt()), big = texture(tex, p2.mul(vec2(.071, .053)).add(seed)).depth(2).z.mul(2), streak = texture(tex, vec2(p2.x.mul(.55), p2.y.mul(.035)).add(seed)).depth(5).z.mul(2);
    const base = pow(col.xyz, vec3(2.2)), n = s.xy.mul(2).sub(1).mul(L.y).toVar(), c = base.mul(mix(float(1), s.z.mul(2), L.z)).toVar(), rough = clamp(s.w.add(L.w), .2, 1).toVar(), glow = vec3(0).toVar(), shine = float(1).toVar(), light = nor.w.toVar();
    // weather: large soft patches, runs down the walls
    c.mulAssign(big.sub(1).mul(.55).add(1).mul(select(up, float(1), streak.sub(1).mul(.35).add(1))));
    const eye = normalize(positionWorld.sub(cameraPosition)), v = vec3(dot(eye, T), dot(eye, B), dot(eye, N0)), wx = varying(uv) as N;
    If(id.greaterThan(12.5), () => {
      const wh = vec2(info.y, info.z).mul(5.1).toVar(), p = uv.mul(wh).toVar(), hit = float(0).toVar(), pat = id.sub(16).toVar(), rs = seed.toVar(), trim = base.toVar();
      If(id.lessThan(13.5), () => { // garage door: rows of sunk panels, sometimes a row of lights
        const style = floor(seed.mul(3.99)), rows = select(style.equal(2), float(1), float(4)), cols = select(style.lessThan(1.5), floor(wh.x.div(.62)).max(1), select(style.equal(2), floor(wh.x.div(.16)), float(1))), g = vec2(uv.x.mul(cols), uv.y.mul(rows)), f = fract(g), m = vec2(wh.x.div(cols), wh.y.div(rows)), e = min(f, f.oneMinus()).mul(m), edge = min(e.x, e.y), w = fwidth(p.y).max(.004), joint = smoothstep(w.add(.004), float(.002), e.y).mul(step(style, 1.5)).add(smoothstep(w.add(.004), float(.002), e.x).mul(step(1.5, style)).mul(.7)), sunk = smoothstep(.07, float(.07).add(w.add(.012)), edge).mul(step(style, .5)), rim = sunk.mul(smoothstep(.1, float(.1).add(w.add(.012)), edge).oneMinus());
        c.mulAssign(float(1).sub(joint.mul(.72)).sub(rim.mul(.42)).sub(sunk.mul(.06))); rough.assign(.55); const lite = step(rows.sub(1), g.y).mul(step(.5, fract(seed.mul(9.7)))).mul(step(style, 1.5)).mul(smoothstep(.09, .1, edge)); c.assign(mix(c, vec3(.03, .035, .04), lite)); rough.assign(mix(rough, float(.12), lite)); c.mulAssign(smoothstep(-.1, .5, p.y).mul(.35).add(.65));
      }).ElseIf(id.lessThan(14.5), () => { // front door: panels below, glass above
        const f = vec2(uv.x, p.y), hw = wh.x, e = min(p.x, hw.sub(p.x)), top = p.y.greaterThan(1.05), px = min(abs(p.x.sub(hw.mul(.29))), abs(p.x.sub(hw.mul(.71)))), inL = smoothstep(.125, .115, px.sub(hw.mul(.21).sub(.125))).mul(smoothstep(.2, .21, p.y)).mul(smoothstep(.95, .94, p.y)), inG = smoothstep(.13, .14, e).mul(smoothstep(1.08, 1.09, p.y)).mul(smoothstep(wh.y.sub(.13), wh.y.sub(.14), p.y)); void f; void top;
        c.mulAssign(float(1).sub(inL.mul(.22))); rough.assign(.4); const r = room(p, wh, v, seed, fract(seed.mul(31))); c.assign(mix(c, r.xyz.mul(r.w).mul(.1).add(vec3(.02)), inG.mul(step(.3, fract(seed.mul(5.3)))))); rough.assign(mix(rough, float(.08), inG)); const knob = smoothstep(.035, .03, dot(p.sub(vec2(hw.sub(.09), 1)), p.sub(vec2(hw.sub(.09), 1))).sqrt()); c.assign(mix(c, vec3(.4, .3, .14), knob));
      }).ElseIf(id.lessThan(15.5), () => { c.assign(base.mul(.35)); rough.assign(.9); }).ElseIf(cell, () => { // painted windows: only for walls nobody stands in front of
        const g = uv.mul(32.0147), ci = floor(g), f = fract(g), sill = mod(floor(info.z.mul(255).add(.5)), 16).div(16), head = floor(info.z.mul(255).add(.5).div(16)).div(16), hw = info.y.mul(.5), h1 = fract(sin(dot(ci.add(seed.mul(91)), vec2(12.9898, 78.233))).mul(43758.5453)); rs.assign(h1); const gap = step(.78, fract(h1.mul(17.7))).mul(step(info.y, .365).mul(step(.355, info.y))), dx = abs(f.x.sub(.5)), fw = fwidth(g).max(.0001), ax = smoothstep(hw.add(fw.x.mul(.5)), hw.sub(fw.x.mul(.5)), dx), ay = smoothstep(sill.sub(fw.y.mul(.5)), sill.add(fw.y.mul(.5)), f.y).mul(smoothstep(head.add(fw.y.mul(.5)), head.sub(fw.y.mul(.5)), f.y)), ox = smoothstep(hw.add(.06), hw.add(.05), dx).mul(smoothstep(sill.sub(.05), sill.sub(.04), f.y)).mul(smoothstep(head.add(.05), head.add(.04), f.y));
        const see = gap.oneMinus(); c.assign(mix(c, mix(c, vec3(.62, .6, .56), .7), ox.mul(see))); hit.assign(ax.mul(ay).mul(see)); wh.assign(vec2(1, 1.7)); p.assign(vec2(f.x.sub(.5).add(hw).div(hw.mul(2)), f.y.sub(sill).div(head.sub(sill))).mul(wh)); pat.assign(0); trim.assign(vec3(.55, .54, .5));
      }).Else(() => { hit.assign(1); });
      If(hit.greaterThan(.001), () => {
        const w = wh.x, h = wh.y, px = fwidth(p).length().max(.002), x = p.x, y = p.y, ex = min(x, w.sub(x)), ey = min(y, h.sub(y)), line = (d: N, t: N) => smoothstep(t.add(px.mul(.6)), t.sub(px.mul(.6)), d), bar = line(min(ex, ey.sub(.015)), float(.045)).toVar(), top = step(h.mul(.5), y), at = float(1).toVar();
        // sashes: 0 one over one, 1 two over two, 2 small panes, 3 picture window with sides, 4 sliders, 5 fixed, 6 casements
        If(pat.lessThan(1.5), () => { bar.assign(max(bar, line(abs(y.sub(h.mul(.5))), float(.028)))); If(pat.greaterThan(.5), () => { bar.assign(max(bar, line(abs(x.sub(w.mul(.5))), float(.013)))); }); at.assign(mix(float(.72), float(1), top)); })
          .ElseIf(pat.lessThan(2.5), () => { const nx = floor(w.div(.34)).max(2), ny = floor(h.div(.42)).max(2), fx = abs(fract(x.div(w).mul(nx).add(.5)).sub(.5)).mul(w).div(nx), fy = abs(fract(y.div(h).mul(ny).add(.5)).sub(.5)).mul(h).div(ny); bar.assign(max(bar, line(min(fx, fy), float(.012)))); })
          .ElseIf(pat.lessThan(3.5), () => { const sx = abs(abs(x.sub(w.mul(.5))).sub(w.mul(.27))); bar.assign(max(bar, line(sx, float(.05)))); const outer = step(w.mul(.27), abs(x.sub(w.mul(.5)))); bar.assign(max(bar, line(abs(y.sub(h.mul(.5))), float(.025)).mul(outer))); If(fract(rs.mul(13.7)).greaterThan(.55), () => { bar.assign(max(bar, line(abs(y.sub(h.mul(.74))), float(.03)))); }); })
          .ElseIf(pat.lessThan(4.5), () => { bar.assign(max(line(min(ex, ey), float(.03)), line(abs(x.sub(w.mul(.5))), float(.028)))); at.assign(mix(float(.8), float(1), step(w.mul(.5), x))); })
          .ElseIf(pat.lessThan(5.5), () => { bar.assign(line(min(ex, ey), float(.04))); If(w.greaterThan(1.5), () => { bar.assign(max(bar, line(abs(x.sub(w.mul(.36))), float(.03)))); }); })
          .Else(() => { bar.assign(max(bar, line(abs(x.sub(w.mul(.5))), float(.04)))); bar.assign(max(bar, line(abs(y.sub(h.mul(.7))), float(.02)))); });
        const r = room(p, wh, v, rs, fract(rs.mul(57.3))), inside = r.xyz.mul(r.w).mul(.24).add(.022).toVar(), k = fract(rs.mul(23.1)), lamp = r.xyz.mul(r.w).toVar(), fold = sin(x.mul(46).add(sin(x.mul(17)).mul(2))).mul(.12).add(.88), cloth = mix(vec3(.6, .58, .53), vec3(.52, .46, .38), step(.7, fract(rs.mul(91)))).toVar();
        // behind the glass: nothing, a blind part of the way down, net curtains, or curtains drawn aside
        const blind = step(.22, k).mul(step(k, .5)).mul(step(h.mul(fract(rs.mul(7.7)).mul(.75).add(.1)), y)), net = step(.5, k).mul(step(k, .74)), aside = step(.74, k).mul(step(w.mul(.5).sub(w.mul(fract(rs.mul(3.3)).mul(.18).add(.1))), abs(x.sub(w.mul(.5))))), slats = step(fract(rs.mul(11)), .4).mul(step(.22, k)).mul(step(k, .5)), cover = max(blind, max(net.mul(.85), aside)); cloth.mulAssign(mix(fold, sin(y.mul(120)).mul(.14).mul(smoothstep(.03, .005, px)).add(.86), max(slats, blind.mul(.0)))); inside.assign(mix(inside, cloth.mul(.62), cover)); lamp.assign(mix(lamp, cloth.mul(.75), cover));
        // shade of the wall round it on the glass, as if it lay deeper
        const sN = dot(sun, N0), sT = dot(sun, T), sB = dot(sun, B), dep = float(.1), sx = select(sT.greaterThan(0), w.sub(x), x), sh = step(sx, abs(sT).div(sN.max(.05)).mul(dep)).max(step(h.sub(y), sB.max(0).div(sN.max(.05)).mul(dep))).mul(step(0, sN)); const dark = mix(float(1), float(.5), sh.mul(cell.select(float(0), float(1))));
        const under = smoothstep(float(0), float(.05), h.mul(.5).sub(.028).sub(y)).mul(.4).add(.6), sashC = trim.mul(mix(float(1), under, step(pat, 1.5).mul(step(y, h.mul(.5).sub(.028))))).mul(dark), pane = inside.mul(dark);
        // a lamp stands somewhere in the room: curtains are bright round it and dim at the edges. An even sheet of light looked like a paper lantern. A few watch television
        const lit = step(fract(rs.mul(41.7)), .4).mul(night).mul(1.55), tele = step(.9, fract(rs.mul(29.9))), warm = mix(mix(vec3(1, .46, .15), vec3(1, .7, .38), fract(rs.mul(19.3))), vec3(.34, .5, .9), tele), lx = x.sub(w.mul(fract(rs.mul(83.1)).mul(.7).add(.15))), ly = y.sub(h.mul(fract(rs.mul(47.3)).mul(.45).add(.35))), pool = exp(lx.mul(lx).add(ly.mul(ly).mul(.8)).mul(-2.1)).mul(1.15).add(.2), even = mix(float(.8), pool, cover);
        c.assign(mix(c, mix(pane, sashC, bar), hit)); const g = bar.oneMinus().mul(hit); glow.assign(lamp.mul(warm).mul(lit).mul(g).mul(even).mul(fract(rs.mul(61.3)).pow(1.6).mul(1.6).add(.4))); rough.assign(mix(rough, mix(float(.045), float(.5), bar), hit));
        // old panes are never quite flat: every sash hangs a little differently
        const wob = vec2(fract(rs.mul(77.7).add(top.mul(.37))).sub(.5), fract(rs.mul(33.3).add(top.mul(.71))).sub(.5)).mul(.022).add(vec2(sin(y.mul(5).add(rs.mul(40))), sin(x.mul(6).add(rs.mul(20)))).mul(.004)); n.assign(mix(n, wob, g)); const rf = reflect(eye, normalize(N0.add(T.mul(wob.x.mul(.4))).add(B.mul(wob.y.mul(.4))))).toVar(), low = positionWorld.y.sub(cameraPosition.y).add(1.7).clamp(1.4, 13), o = across(positionWorld, N0, T, rf, low, px, u).toVar(), back = pow(float(1).sub(abs(dot(eye, N0))), 5).mul(.8).add(.2); glow.addAssign(o.xyz.mul(o.w).mul(back).mul(g)); shine.assign(mix(float(1), o.w.oneMinus().mul(4.4), g));
      });
    }).Else(() => { // foot of the walls: splashed and dusty
      c.mulAssign(1);
    });
    oN.assign(normalize(N0.add(T.mul(n.x)).add(B.mul(n.y)))); oR.assign(rough); oE.assign(glow); oA.assign(light); oS.assign(shine); void wx; return vec4(clamp(c, vec3(.012), vec3(.86)), 1);
  });
  const put = (m: THREE.MeshStandardNodeMaterial) => { m.normalNode = Fn(() => normalize(cameraViewMatrix.mul(vec4(oN, 0)).xyz))(); m.roughnessNode = oR; m.metalnessNode = float(0); m.emissiveNode = oE; m.aoNode = oA; };
  mat.colorNode = shade(); put(mat); (mat as any).setupSpecular = () => { const f = oS.mul(.04); (specularColor as N).assign(vec3(f)); (specularColorBlended as N).assign(vec3(f)); (specularF90 as N).assign(clamp(oS, 0, 1)); };
  // shadows come from the simple mesh, pulled in a little so that windows and frames in front of it stay lit
  const inset = (positionLocal as N).sub((attribute('normal', 'vec4') as N).xyz.mul(.13)); mat.castShadowPositionNode = inset;
  const ghost = new THREE.MeshBasicNodeMaterial(); ghost.positionNode = vec3(0, -1e5, 0) as N; ghost.castShadowPositionNode = inset; ghost.colorWrite = false; ghost.depthWrite = false;
  // railings
  const cut = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide, roughness: .55 }), kind = floor(info.x.mul(255).add(.5)), g = uv.mul(128);
  cut.colorNode = Fn(() => {
    const f = fract(g), fw = fwidth(g), wide = fw.x.max(.001), y = uv.y.mul(128), a = float(0).toVar(), c = pow(col.xyz, vec3(2.2)).toVar(), line = (d: N, t: N, w: N) => smoothstep(t.add(w.mul(.5)), t.sub(w.mul(.5)), d);
    If(kind.lessThan(.5), () => { a.assign(line(abs(f.x.sub(.5)), float(.1), wide)); a.assign(max(a, line(abs(y.sub(.06)), float(.02), fw.y))); a.assign(max(a, line(float(1).sub(y), float(.03), fw.y))); })
      .ElseIf(kind.lessThan(1.5), () => { const r = float(.2).add(sin(y.mul(18)).mul(.09)).sub(smoothstep(.12, .08, y).mul(-.1)); a.assign(line(abs(f.x.sub(.5)), r, wide)); a.assign(max(a, line(abs(y.sub(.05)), float(.035), fw.y))); a.assign(max(a, line(float(1).sub(y), float(.03), fw.y))); })
      .ElseIf(kind.lessThan(2.5), () => { a.assign(max(line(min(uv.x.mul(128), float(1).sub(uv.x.mul(128))), float(.07), fwidth(uv.x).mul(128)), line(abs(fract(y).sub(.5)), float(.08), fw.y))); })
      .ElseIf(kind.lessThan(3.5), () => { /* over a porch: turned spindles between two rails, a flat arch under them */ const sp = abs(fract(g.x.mul(4)).sub(.5)), r = float(.17).add(sin(y.sub(.5).mul(32)).mul(.08)); a.assign(line(sp, r, wide.mul(4)).mul(step(.5, y))); a.assign(max(a, line(float(1).sub(y), float(.08), fw.y))); a.assign(max(a, line(abs(y.sub(.52)), float(.035), fw.y))); a.assign(max(a, line(abs(vec2(f.x.sub(.5), y.mul(.9)).length().sub(.47)), float(.03), fw.y).mul(step(y, .52)))); })
      .Else(() => { a.assign(line(min(y, float(1).sub(y)), float(.02), fw.y)); a.assign(max(a, step(.55, fract(sin(dot(floor((positionWorld as N).xy.add((positionWorld as N).z).mul(300)), vec2(12.9, 78.2))).mul(43758.5))).mul(.6))); });
    const far = smoothstep(.35, .9, wide), avg = float(.36), d = fract(dot(floor((positionWorld as N).mul(60)), vec3(.7548, .5698, .438))); If(mix(a, select(d.lessThan(avg), float(1), float(0)), far).lessThan(.5), () => { Discard(); }); return vec4(c, 1);
  })();
  void hash; void cos; void dFdx; void dFdy; void uniform; return { mat, ghost, cut };
}
