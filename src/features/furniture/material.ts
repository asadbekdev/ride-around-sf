/** The few materials all street furniture shares.
 *  Per copy of a model: i0 = x, y, z, yaw; i1 = colour, decal (0 none, else cell + 1); i2 = size x, y, z, seed (below 0: hangs on a pole, no splashes from the street); i3 = for signals cycle, start, green, flashing seconds; for the rest lean x, lean z.
 *  Light channels (kind.y): 1 red 2 yellow 3 green lens, 4 hand 5 walker, 6-12 tens and 13-19 ones of the countdown, 30 street lamp, 31 lantern glass, 32 picture lit from behind, 33 small screen. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { uniform, uniformArray } from '../../core/uniform';
const { Fn, If, attribute, cameraPosition, cameraProjectionMatrix, cos, cross, dot, float, floor, fract, int, length, max, min, mix, mod, normalize, positionGeometry, pow, screenSize, select, sin, smoothstep, step, texture, transformNormalToView, uv, varying, vec2, vec3, vec4, clamp, abs, positionWorld } = TSL as any;
export const GRID = 8; /** Which bars of a seven-bar digit are lit, as bits a..g. */ const SEG = [63, 6, 91, 79, 102, 109, 125, 7, 127, 111];
/** Soft noise that repeats: r broad stains, g fine grain, b streaks that run down, a chips. */
function grime() {
  const N = 128, d = new Uint8Array(N * N * 4), r = (x: number, y: number, s: number) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(s, 1274126177); h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
  const val = (x: number, y: number, p: number, q: number, s: number) => { const u = x / N * p, v = y / N * q, i = Math.floor(u), j = Math.floor(v); let f = u - i, g = v - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); const a = r(i % p, j % q, s), b = r((i + 1) % p, j % q, s), c = r(i % p, (j + 1) % q, s), e = r((i + 1) % p, (j + 1) % q, s); return (a * (1 - f) + b * f) * (1 - g) + (c * (1 - f) + e * f) * g; };
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const k = (y * N + x) * 4; d[k] = 255 * (val(x, y, 4, 4, 1) * .5 + val(x, y, 9, 9, 2) * .3 + val(x, y, 21, 21, 3) * .2); d[k + 1] = 255 * (val(x, y, 32, 32, 4) * .5 + r(x, y, 5) * .5); d[k + 2] = 255 * (val(x, y, 28, 3, 6) * .6 + val(x, y, 60, 5, 7) * .4); d[k + 3] = 255 * (val(x, y, 16, 16, 8) * .6 + val(x, y, 40, 40, 9) * .4); }
  const t = new THREE.DataTexture(d, N, N); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
export function materials(ctx: Ctx, decals: THREE.Texture, letters: THREE.Texture, font: any) {
  const u = ctx.u as any, night = u.night ?? uniform(0), time = u.time, noise = grime(); const srgb = (c: any) => pow(c, vec3(2.2));
  const i0 = attribute('i0', 'vec4'), i1 = attribute('i1', 'vec4'), i2 = attribute('i2', 'vec4'), i3 = attribute('i3', 'vec4'), paint = attribute('paint', 'vec4'), kind = attribute('kind', 'vec4'), glow = floor(kind.y.mul(255).add(.5));
  const turned = (v: any) => { const c = cos(i0.w), s = sin(i0.w); return vec3(v.x.mul(c).add(v.z.mul(s)), v.y, v.z.mul(c).sub(v.x.mul(s))); };
  /** What a lit part sends out just now, and in w whether it is on. */
  const lamp = Fn(() => {
    const o = vec3(0).toVar(), on = float(0).toVar(), t = mod(time.sub(i3.y), max(i3.x, 1)).toVar(), g = i3.z, c = i3.w;
    If(glow.greaterThan(.5).and(glow.lessThan(19.5)), () => {
      const go = step(t, g), am = step(t, g.add(3.5)).sub(go), left = floor(g.sub(t).add(.999)).toVar(), flash = step(g.sub(c), t).mul(go), tens = floor(left.div(10)), ones = left.sub(tens.mul(10)), table = uniformArray(SEG, 'float');
      If(glow.lessThan(1.5), () => { on.assign(go.add(am).oneMinus()); o.assign(vec3(2.5, .05, .02)); }).ElseIf(glow.lessThan(2.5), () => { on.assign(am); o.assign(vec3(1.8, .6, .01)); }).ElseIf(glow.lessThan(3.5), () => { on.assign(go); o.assign(vec3(.02, 1.5, .62)); })
        .ElseIf(glow.lessThan(4.5), () => { on.assign(max(go.oneMinus(), flash.mul(step(.5, fract(time))))); o.assign(vec3(1.9, .26, .015)); }).ElseIf(glow.lessThan(5.5), () => { on.assign(go.sub(flash)); o.assign(vec3(1.7, 1.85, 2)); })
        .Else(() => { const second = step(12.5, glow), dig = mix(tens, ones, second), bar = glow.sub(6).sub(second.mul(7)), bits = table.element(int(clamp(dig, 0, 9))); on.assign(floor(bits.div(pow(2, bar))).mod(2).mul(flash).mul(select(second.lessThan(.5).and(tens.lessThan(.5)), 0, 1))); o.assign(vec3(1.9, .3, .015)); });
      o.mulAssign(on);
    }).ElseIf(glow.greaterThan(29.5).and(glow.lessThan(30.5)), () => { o.assign(vec3(1, .74, .42).mul(night).mul(9)); }).ElseIf(glow.greaterThan(30.5).and(glow.lessThan(31.5)), () => { o.assign(vec3(1, .66, .3).mul(night).mul(2.6)); }).ElseIf(glow.greaterThan(32.5), () => { o.assign(vec3(.1, .5, .2).mul(.25).add(vec3(.1, .5, .2).mul(night).mul(.3))); });
    return vec4(o, on);
  })().toVar(), lit = varying(lamp.xyz);
  const place = Fn(() => { const p = positionGeometry.mul(i2.xyz).toVar(); If(glow.greaterThan(3.5).and(glow.lessThan(19.5)).and(lamp.w.lessThan(.5)), () => { p.z.subAssign(.012); }); const r = turned(p).toVar(); If(i3.x.lessThan(1), () => { r.x.addAssign(p.y.mul(i3.x)); r.z.addAssign(p.y.mul(i3.y)); }); return r.add(i0.xyz); });
  const cell = i1.w.sub(1), has = varying(step(.5, i1.w).mul(kind.w)), at = varying(vec2(mod(cell, GRID), floor(cell.div(GRID))).add(vec2(uv().x, uv().y.oneMinus())).div(GRID)), local = varying(vec4(positionGeometry.mul(i2.xyz), i2.w));
  const up = varying(turned(attribute('normal', 'vec3')).y), box = varying(step(31.5, glow).mul(step(glow, 32.5)));
  const base = Fn(() => {
    const n = texture(noise, vec2(local.x.add(local.z), local.y).mul(1.7).add(local.w.mul(7.3))).toVar(), f = texture(noise, vec2(local.x.sub(local.z).mul(4.1), local.y.mul(3.3)).add(local.w.mul(3.1))).toVar(), p = varying(paint), k = varying(kind);
    const c = srgb(p.xyz.mul(mix(vec3(1), varying(i1.xyz), k.z))).toVar(), pic = texture(decals, at); c.assign(mix(c, pic.rgb, pic.a.mul(has)));
    // years in the street: stains, splashes from below, dirt lying on what looks up
    const low = smoothstep(.55, 0, local.y).mul(.42).mul(step(0, local.w)), wear = n.r.sub(.5).mul(.34).add(f.g.sub(.5).mul(.14)).add(n.b.sub(.5).mul(.12)); c.mulAssign(wear.add(1)); c.assign(mix(c, vec3(.085, .072, .058), clamp(low.mul(n.r.add(f.a.mul(.6))), 0, .6))); c.assign(mix(c, vec3(.16, .145, .12), smoothstep(.6, 1, up).mul(.22)));
    return vec4(c, clamp(p.w.add(f.r.sub(.5).mul(.22)).add(low.mul(.3)), .06, 1));
  });
  const look = (m: any) => { const c = base().toVar(); m.positionNode = place(); m.normalNode = transformNormalToView(normalize(varying(turned(attribute('normal', 'vec3'))))); m.colorNode = c.xyz; m.roughnessNode = c.w; m.metalnessNode = varying(kind).x; m.emissiveNode = lit.add(c.xyz.mul(box).mul(night.mul(1.5).add(.12))); return m; };
  const solid = look(new THREE.MeshStandardNodeMaterial()); solid.name = 'furniture';
  // panes and the red wave over the bus stops: the sun shines through
  const sheer = look(new THREE.MeshStandardNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide })); sheer.name = 'furniture glass'; { const red = step(.5, varying(kind).z); sheer.opacityNode = mix(float(.13), float(.8), red); sheer.roughnessNode = float(.12); sheer.metalnessNode = float(0); sheer.emissiveNode = srgb(varying(paint).xyz).mul(red).mul(clamp(u.sunDir.y, 0, 1).mul(.6).add(night.mul(.25))); }

  // --- letters: one quad each, from a sheet of signed distances
  const g0 = attribute('g0', 'vec4'), g1 = attribute('g1', 'vec4'), id = mod(g1.z, 64), ink = floor(g1.z.div(64)), px = g1.y.div(font.cap);     // g1 = width in sheet pixels, height of a capital in metres, letter + 64 x ink, squeeze
  const text = new THREE.MeshLambertNodeMaterial({ transparent: true, depthWrite: false }); text.name = 'furniture letters';
  { const w = g1.x.add(12), h = float(font.cap + 14), org = vec2(mod(id, 10).mul(100), floor(id.div(10)).mul(128)).add(vec2(font.left - 6, font.top - 7)), q = positionGeometry, c = cos(g0.w), s = sin(g0.w), near = varying(smoothstep(170, 120, length(g0.xyz.sub(cameraPosition))));
    text.positionNode = Fn(() => { const lx = q.x.mul(w).sub(6).mul(px).mul(g1.w), ly = q.y.mul(h).sub(7).mul(px), on = step(length(g0.xyz.sub(cameraPosition)), 170); return vec3(lx.mul(c), ly, lx.mul(s).negate()).mul(on).add(g0.xyz); })(); text.normalNode = transformNormalToView(normalize(varying(vec3(s, 0, c))));
    const st = varying(org.add(vec2(q.x.mul(w), q.y.oneMinus().mul(h))).div(vec2(font.w, font.h))), size = varying(vec2(font.w, font.h)); const v = texture(letters, st).r, fw = (TSL as any).fwidth(st).mul(size), range = max(float(12).div(max(fw.x.add(fw.y).mul(.5), .001)), 1);
    const tone = uniformArray([new THREE.Color(.018, .018, .02), new THREE.Color(.8, .8, .78), new THREE.Color(.5, .02, .015), new THREE.Color(.02, .16, .06)], 'color'); text.colorNode = tone.element(int(varying(ink).add(.5))); text.opacityNode = clamp(v.sub(.5).mul(range).add(.5), 0, 1).mul(near); }

  // --- wires: a ribbon that always faces the eye and is never thinner than a pixel; what it lacks in width it loses in darkness
  const wa = attribute('wa', 'vec4'), wb = attribute('wb', 'vec4'), wire = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }); wire.name = 'furniture wires';
  { const t = positionGeometry.x, side = positionGeometry.y, r = fract(wa.w), sag = floor(wa.w).mul(.01), tone = wb.w, over = varying(vec4(0));
    wire.positionNode = Fn(() => {
      const A = wa.xyz, B = wb.xyz, p = mix(A, B, t).toVar(); p.y.subAssign(sag.mul(4).mul(t).mul(t.oneMinus())); const dir = B.sub(A).toVar(); dir.y.subAssign(sag.mul(4).mul(float(1).sub(t.mul(2)))); const V = p.sub(cameraPosition).toVar(), d = max(length(V), .3).toVar(), n = normalize(cross(dir, V)), pix = d.mul(2).div(cameraProjectionMatrix.element(1).element(1).mul(screenSize.y)).toVar();
      const hw = max(r.mul(.5), pix.mul(.62)).toVar(), full = hw.add(pix.mul(.6)); over.assign(vec4(side.mul(full).div(pix), hw.div(pix), r.mul(.5).div(hw).mul(smoothstep(420, 300, d)), tone)); return p.add(n.mul(side).mul(full));
    })();
    const e = u.skyColor ? u.skyColor : vec3(.3, .4, .6), s = u.sunColor ? u.sunColor : vec3(4, 3.5, 3); wire.colorNode = mix(vec3(.022, .023, .026), vec3(.16, .15, .14), over.w).mul(e.mul(.32).add(s.mul(.16)).add(.01)); wire.opacityNode = clamp(over.y.add(.5).sub(abs(over.x)), 0, 1).mul(over.z); }

  // --- halos of lamps at night
  const h0 = attribute('h0', 'vec4'), h1 = attribute('h1', 'vec4'), halo = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false } as any); halo.name = 'furniture halos';
  { const q = positionGeometry.xy, V = varying(float(0)); halo.positionNode = Fn(() => { const to = cameraPosition.sub(h0.xyz).toVar(), d = length(to).toVar(), f = to.div(d), r = normalize(cross(vec3(0, 1, 0), f)), up = cross(f, r), pix = d.mul(2).div(cameraProjectionMatrix.element(1).element(1).mul(screenSize.y)), s = max(h0.w, pix.mul(2.2)).toVar(); V.assign(h0.w.div(s).mul(smoothstep(1300, 900, d)).mul(smoothstep(2, 9, d))); return h0.xyz.add(f.mul(.35)).add(r.mul(q.x.mul(s))).add(up.mul(q.y.mul(s))).mul(step(.02, night)); })(); const l = length(varying(q)), k = max(l.oneMinus(), 0); halo.colorNode = h1.xyz.mul(k.mul(k).mul(k).mul(.55).add(smoothstep(.16, .02, l).mul(2.2))).mul(V).mul(night); halo.opacityNode = float(1); }
  return { solid, sheer, text, wire, halo };
}
