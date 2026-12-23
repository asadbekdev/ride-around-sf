/** From light to picture: the tone curve (also used when there are no passes) and the chain of passes. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { bloom } from 'three/addons/tsl/display/BloomNode.js'; import type { Ctx } from '../../core/types';
const { Fn, Loop, If, int, uv, rtt, screenSize, cross, normalize, reference, uniformArray, vec2, vec3, vec4, float, mat3, max, min, clamp, log2, pow, mix, dot, pass, renderOutput, screenUV, screenCoordinate, uniform, smoothstep, fract, sin, luminance } = TSL as any;
export const LOOK = { power: 1.55, slope: 1.18, sat: 1.42, vignette: .13, bloom: .14, from: 1.5, ao: .85, /** by night: a softer curve, so that the dark parts keep their drawing; more colour, more glow, glow from darker lamps on */ soft: -.5, flat: -.13, late: -.04, shine: 1.5, early: .6 };
/** How much night it is: colours get fuller and lamps glow wider, as a camera sees them. */ export const dusk = uniform(0);
/** Pictures whose many samples are thrown away after merging (see chain). */
let merged: any = null, seen = false;
/** AgX (Troy Sobotka) with a little more contrast and colour than the plain base. */
const film = Fn(([color, exposure]: any[]) => {
  const c = mat3(vec3(.6274, .0691, .0164), vec3(.3293, .9195, .088), vec3(.0433, .0113, .8956)).mul(vec3(color).max(0).mul(exposure)).toVar();
  c.assign(mat3(vec3(.856627153315983, .137318972929847, .11189821299995), vec3(.0951212405381588, .761241990602591, .0767994186031903), vec3(.0482516061458583, .101439036467562, .811302368396859)).mul(c)); c.assign(clamp(log2(max(c, 1e-10)).add(12.47393).div(16.5), 0, 1));
  const x = c, x2 = x.mul(x).toVar(), x4 = x2.mul(x2).toVar(); c.assign(x4.mul(x2).mul(15.5).sub(x4.mul(x).mul(40.14)).add(x4.mul(31.96)).sub(x2.mul(x).mul(6.868)).add(x2.mul(.4298)).add(x.mul(.1191)).sub(.00232));
  c.assign(pow(max(c, 0).mul(dusk.mul(LOOK.flat).add(LOOK.slope)), dusk.mul(LOOK.soft).add(LOOK.power))); const l = dot(c, vec3(.2126, .7152, .0722)).toVar(); c.assign(mix(vec3(l), c, dusk.mul(LOOK.late).add(LOOK.sat)));
  c.assign(mat3(vec3(1.1271005818144368, -.1413297634984383, -.14132976349843826), vec3(-.11060664309660323, 1.157823702216272, -.11060664309660294), vec3(-.016493938717834573, -.016493938717834257, 1.2519364065950405)).mul(c)); c.assign(pow(max(c, 0), vec3(2.2)));
  return clamp(mat3(vec3(1.6605, -.1246, -.0182), vec3(-.5876, 1.1329, -.1006), vec3(-.0728, -.0083, 1.1187)).mul(c), 0, 1);
});
export function develop(renderer: any) { renderer.library.addToneMapping(film, THREE.CustomToneMapping); renderer.toneMapping = THREE.CustomToneMapping; renderer.toneMappingExposure = 1; }
export interface Chain { render(): void; dispose(): void; spot?: THREE.RenderTarget }
/** How much a picture with fewer pixels than the screen is sharpened, 0..1, before the browser blows it up (governor.ts sets it). */
export const crisp = uniform(0);
/** After AMD's "Contrast adaptive sharpening", with four neighbours: most where there is little contrast, none at hard edges, so that nothing rings. */
const sharpen = Fn(([tex]: any[]) => {
  const p = vec2(1).div(screenSize), out = tex.sample(screenUV).rgb.toVar(); If(crisp.greaterThan(0), () => {
    const flat = (c: any) => c.div(max(c.r, max(c.g, c.b)).add(1)), g = (x: number, y: number) => flat(tex.sample(screenUV.add(vec2(x, y).mul(p))).rgb.max(0)).toVar(), c = flat(out.max(0)).toVar(), a = g(-1, 0), b = g(1, 0), d = g(0, -1), e = g(0, 1), lo = min(c, min(min(a, b), min(d, e))), hi = max(c, max(max(a, b), max(d, e))).toVar(), w = min(lo, hi.oneMinus()).div(hi.max(1e-4)).clamp(0, 1).sqrt().mul(crisp.mul(-.2)).toVar(), s = a.add(b).add(d).add(e).mul(w).add(c).div(w.mul(4).add(1)).clamp(0, .995).toVar(); out.assign(s.div(float(1).sub(max(s.r, max(s.g, s.b))).max(.005)));
  }); return out;
});
/** Soft darkening in corners and where things stand on the ground: eight looks at the depth picture, at half size (after McGuire's "Scalable ambient obscurance"). Red = share of light left. */
function corners(depth: any, ctx: Ctx, full: any) {
  const cam = ctx.camera, rev = (ctx.renderer as any).reversedDepthBuffer === true, near = reference('near', 'float', cam), far = reference('far', 'float', cam), P = uniform(cam.projectionMatrix), R = 1.35, N = 8;
  const zOf = (d: any) => rev ? near.mul(far).div(near.add(d.mul(far.sub(near)))) : near.mul(far).div(far.sub(d.mul(far.sub(near)))), at = (q0: any) => { const q = q0.mul(full).floor().add(.5).div(full).toVar(), z = zOf(depth.sample(q).r).toVar(), n = vec2(q.x, q.y.oneMinus()).mul(2).sub(1); return vec3(n.x.mul(z).div(P.element(0).x), n.y.mul(z).div(P.element(1).y), z.negate()); };
  const node = Fn(() => {
    const q = uv().add(vec2(.5).div(full)).toVar(), c = at(q).toVar(), z = c.z.negate(), out = float(1).toVar();
    If(z.lessThan(120), () => {
      const px = vec2(1).div(full), l = at(q.sub(vec2(px.x, 0))).sub(c).toVar(), r = at(q.add(vec2(px.x, 0))).sub(c).toVar(), u = at(q.sub(vec2(0, px.y))).sub(c).toVar(), d = at(q.add(vec2(0, px.y))).sub(c).toVar(), dx = l.z.abs().lessThan(r.z.abs()).select(l.negate(), r), dy = u.z.abs().lessThan(d.z.abs()).select(u, d.negate()), n = normalize(cross(dx, dy)).toVar();
      const m = screenCoordinate.xy.floor().mod(4), turn = m.x.mul(4).add(m.y).div(16).mul(6.28318).toVar(), reach = float(R).mul(P.element(1).y).mul(.5).div(z).min(.1).toVar(), asp = full.y.div(full.x), sum = float(0).toVar(), bias = z.mul(.0025).add(.015);
      Loop({ start: int(0), end: int(N), type: 'int', condition: '<' }, ({ i }: any) => { const k = float(i).add(.5).div(N), a = float(i).mul(2.39996).add(turn), o = vec2(a.cos().mul(asp), a.sin()).mul(reach.mul(k)), v = at(q.add(o)).sub(c).toVar(), vv = dot(v, v).toVar(), f = float(R * R).sub(vv).max(0); sum.addAssign(f.mul(f).mul(f).mul(dot(v, n).sub(bias).max(0).div(vv.add(.02)))); });
      out.assign(mix(float(1).div(sum.mul(5 / (R ** 6 * N) * 1.25).add(1)), float(1), smoothstep(45, 115, z)));
    }); return vec4(out, 0, 0, 1);
  })();
  return rtt(node, null, null, { resolutionScale: .5, type: THREE.UnsignedByteType, format: THREE.RedFormat, depthBuffer: false } as any);
}
/** Lets only what is brighter than the picture can show into the glow; four looks so that small lights do not flicker. */
const bright = Fn(({ input, threshold, smoothWidth }: any) => { const p = vec2(1).div(screenSize).mul(.25), g = (x: number, y: number) => { const c = input.sample(uv().add(vec2(x, y).mul(p))).rgb.clamp(0, 24).toVar(), l = luminance(c); return vec4(c.mul(smoothstep(threshold, threshold.add(smoothWidth), l)), 1).div(l.add(1)); }, t = g(-1, -1).add(g(1, -1)).add(g(-1, 1)).add(g(1, 1)).toVar(); return vec4(t.rgb.div(t.a), 1); });
/** Nearly the same glow in three small passes instead of twelve, for `mid`: lights at an eighth of the size, and those blurred by 56 pixels at a sixteenth. */
function glow(rgb: any) {
  const map = (n: any, s: number) => rtt(n, null, null, { resolutionScale: s, type: THREE.HalfFloatType, depthBuffer: false } as any), px = () => vec2(1).div(screenSize);
  const first = map(Fn(() => { const p = px(), t = vec4(0).toVar(); for (const x of [-3, -1, 1, 3]) for (const y of [-3, -1, 1, 3]) { const c = rgb.sample(uv().add(vec2(x / 8, y / 8).mul(p))).rgb.clamp(0, 24).toVar(), l = luminance(c); t.addAssign(vec4(c.mul(smoothstep(dusk.mul(-LOOK.early).add(LOOK.from), dusk.mul(-LOOK.early).add(LOOK.from + 1.6), l)), 1).div(l.add(1))); } return vec4(t.rgb.div(t.a), 1); })(), .125);
  const blur = (from: any, x: number, y: number, sigma: number, s: number) => map(Fn(() => { const p = px().mul(vec2(x, y)), t = from.sample(uv()).rgb.toVar(); let sum = 1; for (let k = 1; k < sigma * 2.6; k += 2) { const a = Math.exp(-(k * k) / (2 * sigma * sigma)), b = Math.exp(-((k + 1) ** 2) / (2 * sigma * sigma)), at = k + b / (a + b); sum += 2 * (a + b); t.addAssign(from.sample(uv().add(p.mul(at))).rgb.add(from.sample(uv().sub(p.mul(at))).rgb).mul(a + b)); } return vec4(t.div(sum), 1); })(), s);
  const h = blur(first, .5, 0, 7, 1 / 16), v = blur(h, 0, 1, 3.5, 1 / 16), k = dusk.mul(LOOK.shine).add(1).mul(LOOK.bloom * .6);
  return { rgb: first.rgb.add(v.rgb.mul(2.6)).mul(k), dispose() { for (const m of [first, h, v]) m.dispose(); } };
}
/** The eye: opens where a street lies in the shade, as a camera or a rider's own eye does; stays as it is in the sun and under street lamps. most: how far it opens; at: how bright (mean of the logarithms, below the skyline) a sunny street is; power: how much of the difference it makes up for; slow: seconds; warm: tint of the shade once it is open, against the blue of the sky. */
export const EYE = { most: uniform(1.75), at: uniform(.16), power: uniform(.75), /** The same by night: only where hardly a lamp shines. */ late: { most: uniform(1.5), at: uniform(.03), power: uniform(.45) }, slow: .8, warm: [1.045, 1, .93] };
/** Looks at 48 places of the last picture and keeps the answer in one single point, mixed with what was there: red = how far open, green = how bright it is. */
function eye(rgb: any, camera: THREE.Camera) {
  const spot = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false }), rate = uniform(1), turn = uniform(new THREE.Vector2()), m = new THREE.NodeMaterial(), quad = new THREE.QuadMesh(m), was = new THREE.Vector3(1e9), here = new THREE.Vector3(); let then = 0, fresh = 3;
  m.transparent = true; m.depthTest = m.depthWrite = false; m.toneMapped = false; m.fog = false;
  m.fragmentNode = Fn(() => {
    const sum = float(0).toVar(); for (let y = 0; y < 6; y++) for (let x = 0; x < 8; x++) sum.addAssign(log2(luminance(rgb.sample(vec2(turn.x.add(x).div(8), turn.y.add(y).div(6).mul(.5).add(.4))).rgb).clamp(.004, 4)));
    const l = sum.div(48).exp2(), open = pow(EYE.at.div(l), EYE.power).clamp(1, EYE.most); return vec4(mix(open, pow(EYE.late.at.div(l), EYE.late.power).clamp(1, EYE.late.most), smoothstep(.15, .8, dusk)), l, 0, rate);
  })();
  return { spot, open: (TSL as any).texture(spot.texture, vec2(.5)).r, look(r: any) {
    const now = performance.now(), dt = Math.min(.1, (now - then) / 1000); then = now; camera.getWorldPosition(here); if (here.distanceTo(was) > 40) fresh = 3; was.copy(here); rate.value = fresh > 0 ? 1 : 1 - Math.exp(-dt / EYE.slow); if (fresh) fresh--; turn.value.set(Math.random(), Math.random());
    const to = r.getRenderTarget(), clear = r.autoClear; r.autoClear = false; r.setRenderTarget(spot); quad.render(r); r.setRenderTarget(to); r.autoClear = clear;
  }, dispose() { spot.dispose(); m.dispose(); } };
}
export function chain(ctx: Ctx, o: { bloom: boolean; ao: boolean; cheap?: boolean; eye?: boolean }): Chain {
  const { renderer, scene, camera } = ctx as any, P = new (THREE as any).RenderPipeline(renderer), p = pass(scene, camera, { samples: renderer.samples || 0 }), rgb = p.getTextureNode('output'), target = p.renderTarget, size = new THREE.Vector2(), full = uniform(size), plain = sharpen(rgb); let c: any = plain, b: any = null, a: any = null;
  // the many samples are thrown away once merged: saves the memory traffic of half a gigabyte a second. Materials that look through themselves need them, so then they stay
  if (target.samples || renderer.samples) { target.storeMultisampledColorBuffer = seen; merged = target; if (!renderer.light) { renderer.light = true; const copy = renderer.copyFramebufferToTexture; renderer.copyFramebufferToTexture = function (...q: any[]) { seen = true; if (merged) merged.storeMultisampledColorBuffer = true; return copy.apply(this, q); }; } }
  // sixteen turns of the pattern, averaged over exactly four by four of its pixels: no grain left. The sun does not care about corners, so bright places darken less
  if (o.ao) { a = corners(p.getTextureNode('depth'), ctx, full); const half = full.mul(.5).floor(), g0 = screenUV.mul(half).add(.5).floor(), g = (x: number, y: number) => a.sample(g0.add(vec2(x, y)).div(half)).r, col = plain.toVar(), k = smoothstep(.12, .7, luminance(col)).mul(-.5).add(1).mul(LOOK.ao); c = col.mul(mix(float(1), g(1, 1).add(g(-1, 1)).add(g(1, -1)).add(g(-1, -1)).mul(.25), k)); }
  if (o.bloom && o.cheap) { b = glow(rgb); c = c.add(b.rgb); } else if (o.bloom) { b = bloom(rgb as any, LOOK.bloom, .5, LOOK.from); b.smoothWidth.value = 1.6; b.highPassFn = bright; b.setResolutionScale(.25); c = c.add(b.rgb); }
  const E = o.eye === false ? null : eye(rgb, camera); if (E) { const k = E.open.toVar(); c = c.mul(k).mul(mix(vec3(1), vec3(...EYE.warm as [number, number, number]), k.sub(1).div(EYE.most.sub(1)).clamp(0, 1))); }
  const out = renderOutput(vec4(c, 1), THREE.CustomToneMapping, THREE.SRGBColorSpace);
  P.outputColorTransform = false; P.outputNode = Fn(() => { const q = screenUV.sub(.5), v = float(1).sub(smoothstep(.32, .98, q.length().mul(1.2)).mul(LOOK.vignette)), n = fract(sin(dot(screenCoordinate.xy, vec2(12.9898, 78.233))).mul(43758.5453)).sub(.5).div(255); return vec4(out.rgb.mul(v).add(n), 1); })();
  return { render() { if (b?.strength) { b.strength.value = LOOK.bloom * (1 + LOOK.shine * (dusk.value as number)); b.threshold.value = LOOK.from - LOOK.early * (dusk.value as number); } renderer.getDrawingBufferSize(size); P.render(); E?.look(renderer); }, spot: E?.spot, dispose() { E?.dispose(); P.dispose(); p.dispose(); b?.dispose(); a?.dispose(); } };
}
