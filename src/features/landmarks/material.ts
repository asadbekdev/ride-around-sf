/** The one material of all landmarks. What a face is made of comes with its corners (kit.ts, `kind`): stone with joints, brick, windows, leaves, lamps. */
import * as THREE from 'three/webgpu';
import { bands } from '../../core/windows'; import { abs, attribute, clamp, cos, cross, dFdx, dFdy, dot, exp, float, floor, Fn, fract, fwidth, If, max, min, mix, normalLocal, normalWorld, positionLocal, positionWorld, cameraPosition, pow, property, reflect, saturate, sign, sin, smoothstep, step, texture, transformNormalToView, varying, vec2, vec3, vec4 } from 'three/tsl'; import { uniform } from '../../core/uniform';
import { ASHLAR, BLOOM, BRICK, CARVE, FLAG, GRID, LAMP, LEAF, LED, PANE, ROCK, SHEET, SPIN, TILE, WATER } from './kit';
/** Tiling noise: r clouds, g fine grain, b streaks (long in v), a white. */
function noise() {
  const n = 256, d = new Uint8Array(n * n * 4), grid = (s: number) => { const g = new Float32Array(s * s); for (let k = 0; k < g.length; k++) { let h = Math.imul(k + s * 977, 374761393); h = Math.imul(h ^ h >>> 13, 1274126177); g[k] = ((h ^ h >>> 16) >>> 0) / 4294967296; } return g; }, at = (g: Float32Array, s: number, u: number, v: number) => { const x = u * s, y = v * s, i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, p = a * a * (3 - 2 * a), q = b * b * (3 - 2 * b), f = (c: number, r: number) => g[(r % s) * s + c % s]; return (f(i, j) * (1 - p) + f(i + 1, j) * p) * (1 - q) + (f(i, j + 1) * (1 - p) + f(i + 1, j + 1) * p) * q; };
  const G = [4, 8, 16, 32, 64, 128].map(grid);
  for (let y = 0, k = 0; y < n; y++) for (let x = 0; x < n; x++, k += 4) { const u = x / n, v = y / n, o = G.map((g, i) => at(g, 4 << i, u, v)); d[k] = 255 * (o[0] * .4 + o[1] * .27 + o[2] * .16 + o[3] * .1 + o[4] * .07); d[k + 1] = 255 * (o[3] * .2 + o[4] * .35 + o[5] * .45); d[k + 2] = 255 * (at(G[4], 64, u, v / 8 % 1) * .5 + at(G[5], 128, u, v / 16 % 1) * .3 + o[1] * .2); d[k + 3] = 255 * G[5][(y >> 1) * 128 + (x >> 1)]; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
export function make(ctx: { u: { time: any; sunDir: any } }) {
  const u = { night: uniform(0), /** 1 while the scene has no sky to mirror: a plain one is made up. */ bare: uniform(1), sky: uniform(new THREE.Color(.42, .55, .72)), low: uniform(new THREE.Color(.62, .66, .68)) }, map = noise();
  const m = new THREE.MeshStandardNodeMaterial(); m.name = 'landmarks';
  const col = attribute('color', 'vec4'), kind = attribute('kind', 'vec4'), win = attribute('win', 'vec4'), q = attribute('uv', 'vec2');
  const rough = property('float', 'lmRough'), metal = property('float', 'lmMetal'), emit = property('vec3', 'lmEmit'), glass = property('float', 'lmGlass'), spin = property('vec2', 'lmSpin'), bump = property('vec3', 'lmBump');
  const hash = (p: any) => fract(sin(dot(p, vec2(12.9898, 78.233))).mul(43758.547));
  /** How much of a pixel w wide around x lies between lo and hi. */
  const cover = (x: any, lo: any, hi: any, w0: any) => { const w = w0.mul(1.5); return mix(clamp(min(x.add(w.mul(.5)), hi).sub(max(x.sub(w.mul(.5)), lo)).div(w), 0, 1), hi.sub(lo), smoothstep(.6, 1.2, w)); };
  m.colorNode = Fn(() => {
    const id = floor(kind.x.mul(255).add(.5)).toVar(), pane = id.equal(PANE), grid = id.equal(GRID).or(pane), sheet = id.equal(SHEET), uvm = q.mul(grid.select(float(3), float(1))).toVar(), fw = fwidth(q).max(1e-5).toVar(), c = pow(col.rgb, vec3(2.2)).toVar();
    const a = texture(map, uvm.div(43)).toVar(), b = texture(map, uvm.div(5.7)).toVar(), s = texture(map, vec2(uvm.x.div(6.1), uvm.y.div(37))).toVar();
    rough.assign(col.a); metal.assign(kind.y); emit.assign(vec3(0)); glass.assign(0); spin.assign(vec2(0)); bump.assign(vec3(0));
    const wear = a.r.sub(.5).mul(.34).add(b.r.sub(.5).mul(.2)).add(b.g.sub(.5).mul(.14)).add(s.b.sub(.5).mul(.2)).mul(sheet.select(float(.3), float(1))).toVar();
    If(grid, () => {
      const cell = pane.select(vec2(win.a.mul(255).add(3), 7.7), floor(q).add(win.a.mul(97))), f = fract(q), h = hash(cell), h2 = hash(cell.add(17.3)), near = float(1).sub(smoothstep(.12, .6, max(fw.x, fw.y)));
      const g = cover(f.x, float(.5).sub(win.x.mul(.5)), float(.5).add(win.x.mul(.5)), fw.x).mul(cover(f.y, float(.5).sub(win.y.mul(.5)), float(.5).add(win.y.mul(.5)), fw.y)).toVar();
      const mirror = win.z, tint = mix(vec3(.022, .028, .034), vec3(.3, .37, .43), mirror).mul(h2.mul(.5).add(.75)).toVar();
      // a blind drawn part of the way down in some rooms
      const blind = step(.7, h).mul(pane.select(float(.38), step(float(1).sub(h2.mul(.8)), f.y))).mul(near).mul(float(1).sub(mirror)); tint.assign(mix(tint, vec3(.3, .285, .25), blind.mul(.75)));
      c.mulAssign(wear.add(1)); c.assign(mix(c, tint, g)); rough.assign(mix(rough, float(.1), g)); metal.assign(mix(metal, mirror.mul(.9), g)); glass.assign(g); spin.assign(vec2(h.sub(.5), h2.sub(.5)).mul(near));
      const seed = win.a.mul(.71).add(.13), lit = mix(kind.z.mul(.62).mul(bands(q.x.add(win.a.mul(97)), q.y, fw.x, fw.y, float(4), seed)), step(float(1).sub(kind.z.mul(.7)), hash(cell.add(5.1))).mul(h2.mul(.8).add(.6)), near); emit.assign(mix(vec3(1, .66, .34), vec3(1, .85, .66), h).mul(lit).mul(g).mul(u.night).mul(pane.select(mix(vec3(1.25), vec3(.62, .52, .4), step(.99, kind.y)), vec3(1.25)))); // a single pane with metal 1: warm, dim lamps in the room
    }).ElseIf(id.equal(ASHLAR).or(id.equal(BRICK)).or(id.equal(TILE)).or(sheet), () => {
      const size = win.xy.mul(12.75).max(.02), row = floor(q.y.div(size.y)), off = id.equal(ASHLAR).or(sheet).select(float(0), float(.5)), g = vec2(q.x.div(size.x).add(row.mul(off)), q.y.div(size.y)).toVar(), f = fract(g), d = min(f, float(1).sub(f)).mul(size), hw = id.equal(ASHLAR).or(sheet).select(float(.012), id.equal(TILE).select(float(.014), float(.006))), w = fwidth(q);
      /* joints melt into their average before they beat against the pixels */ const joint = (v: any, u: any, z: any) => mix(float(1).sub(smoothstep(hw, hw.add(u), v)).mul(min(float(1), hw.mul(2).div(u.max(1e-5)))), hw.mul(2).div(z), smoothstep(.2, .42, u.div(z))), line = max(joint(d.x, w.x, size.x), joint(d.y, w.y, size.y)), fine = float(1).sub(smoothstep(.2, .8, max(w.x.div(size.x), w.y.div(size.y))));
      const h = hash(floor(g)); c.mulAssign(wear.add(1)); c.mulAssign(h.sub(.5).mul(sheet.select(float(.05), id.equal(ASHLAR).select(float(.14), float(.5)))).mul(fine).add(1)); c.assign(mix(c, id.equal(BRICK).select(vec3(.42, .39, .35), c.mul(.5)), line.mul(id.equal(BRICK).select(float(.7), float(.8)))));
      If(id.equal(TILE), () => { c.mulAssign(mix(float(.86), float(.6).add(f.y.mul(.5)), fine)); });
    }).ElseIf(id.equal(LEAF), () => {
      // far off the mean of it all; close by single leaves in four layers over the dark inside, on level ground short grass
      const P = positionLocal, N3 = normalLocal.abs(), px = max(max(fwidth(P.x), fwidth(P.y)), fwidth(P.z)).toVar(), seen = float(1).sub(smoothstep(.012, .05, px)).toVar(), lawn = smoothstep(.93, .985, normalLocal.y).toVar();
      const n = b.g.mul(.35).add(b.r.mul(.3)).add(texture(map, uvm.div(1.3)).g.mul(.35)), mean = c.mul(smoothstep(.25, .78, n).mul(1.35).add(.3)).toVar(); mean.mulAssign(vec3(1).add(vec3(.35, .1, -.2).mul(a.r.sub(.5)))); rough.assign(.95);
      If(seen.greaterThan(.01), () => {
        const face = N3.y.greaterThan(max(N3.x, N3.z)).select(P.xz, N3.x.greaterThan(N3.z).select(P.zy, P.xy)).toVar();
        If(lawn.greaterThan(.5), () => { const g = texture(map, face.div(vec2(1.5, 2.1))).grad(vec2(px.div(1.5), 0), vec2(0, px.div(2.1))).g, k = texture(map, vec2(face.y, face.x).div(vec2(1.1, 1.7))).grad(vec2(px.div(1.1), 0), vec2(0, px.div(1.7))).g; mean.mulAssign(mix(float(1), smoothstep(.3, .7, g.add(k).mul(.5)).mul(1.35).add(.36), seen)); }).Else(() => {
          const out = mean.mul(.2).toVar(), way = vec2(0).toVar(), leaf = (g0: any, size: number, s0: number, lit: number) => {
            const g = g0.div(size), cell = floor(g), h = hash(cell.add(s0)), h2 = hash(cell.add(s0 + 31.7)), d = fract(g).sub(vec2(h, h2).mul(.3).add(.35)), t = h.mul(41).add(h2.mul(23)), cs = cos(t), sn = sin(t), x = d.x.mul(cs).add(d.y.mul(sn)).toVar(), y = d.y.mul(cs).sub(d.x.mul(sn)).toVar(), w = px.div(size).mul(1.5).add(.03), r = vec2(x.div(.5), y.div(float(.21).sub(x.mul(.12)))).length(), on = float(1).sub(smoothstep(float(1).sub(w.mul(2)), float(1).add(w), r)).toVar();
            const tone = mean.mul(h2.mul(.75).add(lit)).mul(vec3(1).add(vec3(.3, .06, -.15).mul(h.sub(.4)))).mul(y.greaterThan(0).select(float(1.13), float(.87))); out.assign(mix(out, tone, on)); way.assign(mix(way, vec2(h.sub(.5), h2.sub(.5)), on)); };
          leaf(face, .085, 3, .28); leaf(face.add(vec2(.041, .027)), .08, 57, .45); leaf(vec2(face.x.mul(.8).add(face.y.mul(.6)), face.y.mul(.8).sub(face.x.mul(.6))), .075, 91, .62); leaf(vec2(face.x.mul(.6).sub(face.y.mul(.8)), face.y.mul(.6).add(face.x.mul(.8))).add(.03), .07, 133, .8);
          mean.assign(mix(mean, out, seen)); spin.assign(way.mul(seen).mul(16)); });
      });
      c.assign(mean);
    }).ElseIf(id.equal(BLOOM), () => {
      // two layers of heads, turned against each other, so that no rows show
      const fine = texture(map, uvm.div(1.1)).g.toVar(), wob = vec2(b.r, b.g).sub(.5); const base = c.toVar(), out = vec3(.04, .085, .02).mul(b.g.mul(1.6).add(.3)).toVar();
      const heads = (g: any, s0: number, keep: number) => { const cell = floor(g), h = hash(cell.add(s0)), h2 = hash(cell.add(s0 + 31.7)), d = fract(g).sub(vec2(h, h2).mul(.44).add(.28)).length().add(fine.sub(.5).mul(.18)), r = h2.mul(.2).add(.26), on = float(1).sub(smoothstep(r.sub(.1), r.add(.04).add(fw.x.mul(2.5)), d)).mul(step(keep, h)); const tone = mix(base.mul(.6), mix(base, vec3(.74, .66, .7), .4), h2); out.assign(mix(out, tone.mul(float(1.12).sub(d.div(r).mul(.55))).mul(fine.mul(1.1).add(.45)), on)); };
      heads(vec2(q.x.mul(.82).add(q.y.mul(.57)), q.y.mul(.82).sub(q.x.mul(.57))).div(.23).add(wob.mul(2.2)), 3, .18); heads(vec2(q.x.mul(.94).sub(q.y.mul(.34)), q.y.mul(.94).add(q.x.mul(.34))).div(.26).add(wob.yx.mul(2)), 57, .3); c.assign(out); rough.assign(.95);
    }).ElseIf(id.equal(LAMP), () => { emit.assign(c.mul(u.night.mul(kind.z).mul(9).add(.12))); c.mulAssign(.6);
    }).ElseIf(id.equal(LED), () => {
      // slow colours drifting over the crown
      const t = ctx.u.time.mul(.09), p = q.mul(vec2(.07, .11)), n = texture(map, p.mul(.35).add(vec2(t.mul(.11), t.mul(.05)))).r, n2 = texture(map, p.mul(.8).sub(vec2(t.mul(.07), t.mul(.13)))).r, k = smoothstep(.3, .72, n.add(n2.sub(.5).mul(.6))); c.mulAssign(wear.add(1));
      // glasshouse: whitened panes between white bars, win = size of a pane
      const size = win.xy.mul(12.75).max(.02), g = q.div(size), f = fract(g), d = min(f, float(1).sub(f)).mul(size), w = fwidth(q), ln = (e: any, v: any) => float(1).sub(smoothstep(.02, v.add(.02), e)).mul(min(float(1), float(.05).div(v.max(1e-5)))), bar = max(ln(d.x, w.x), ln(d.y, w.y)), house = step(.001, win.x).toVar(), dim = mix(float(1), mix(hash(floor(g)).mul(.12).add(.74), float(1), bar), house);
      c.mulAssign(mix(vec3(1), mix(vec3(.93, 1, 1), vec3(1), bar), house).mul(dim)); rough.assign(mix(rough, mix(float(.2), float(.6), bar), house));
      emit.assign(mix(mix(vec3(.05, .2, .75), vec3(.55, .35, .95), k), vec3(1, .55, .28), smoothstep(.45, .75, n2)).mul(u.night).mul(kind.z).mul(smoothstep(.2, .6, n).mul(1.6).add(.5)).mul(dim.mul(dim)));
    }).ElseIf(id.equal(FLAG), () => { c.mulAssign(texture(map, q.mul(vec2(1.3, .6))).g.mul(.2).add(.9)); emit.assign(c.mul(.06)); rough.assign(.7);
    }).ElseIf(id.equal(WATER), () => { rough.assign(.12); spin.assign(vec2(texture(map, q.div(7).add(ctx.u.time.mul(.012))).r.sub(.5), texture(map, q.div(5).sub(ctx.u.time.mul(.015))).r.sub(.5)).mul(3)); glass.assign(1);
    }).ElseIf(id.equal(CARVE), () => {
      // scrolls and leaves in relief: two waves that bend each other, mirrored
      const p = vec2(abs(q.x), q.y), w = p.mul(8.6).add(texture(map, p.div(3.7)).rg.sub(.5).mul(9)).toVar(), f = (v: any) => sin(v.x.add(sin(v.y.mul(.8)).mul(1.7))).mul(sin(v.y.add(sin(v.x.mul(.7).add(1)).mul(1.7)))), n = f(w).toVar(), near = float(1).sub(smoothstep(.04, .16, max(fw.x, fw.y))).toVar();
      const dx = f(w.add(vec2(.25, 0))).sub(n).mul(step(0, q.x).mul(2).sub(1)), dy = f(w.add(vec2(0, .25))).sub(n), h = smoothstep(-.45, .3, n);
      c.mulAssign(wear.add(1)); c.mulAssign(mix(float(.9), mix(float(.62), float(1.07), h), near)); spin.assign(vec2(dx.negate(), dy.negate().mul(2).add(dx)).mul(48).mul(near));
    }).ElseIf(id.equal(ROCK), () => {
      // leaning beds, upright cracks and grain, laid on from the side a face looks to; what stands out also turns the normal
      const P = positionLocal, N = normalLocal.normalize().toVar(), A = N.abs(), side = smoothstep(.36, .64, A.x.div(A.x.add(A.z).add(1e-4))).toVar(), level = smoothstep(.62, .88, A.y).toVar(), T = (p: any, d: number) => { /* rounded between the dots of the picture, or they would show as a net in the relief */ const g = p.div(d), e = g.mul(256).add(.5), f = fract(e); return texture(map, floor(e).add(f.mul(f).mul(f.mul(-2).add(3))).sub(.5).div(256)).grad(dFdx(g), dFdy(g)); }, S = (d: number, up = 1) => mix(T(vec2(P.x, P.y.mul(up)), d), T(vec2(P.z, P.y.mul(up)).add(.37 * d), d), side);
      const broad = T(P.xz.add(P.y.mul(.4)), 47).r.toVar(), t = P.y.add(P.x.mul(.31)).sub(P.z.mul(.17)).add(broad.mul(9)).toVar(), along = P.x.mul(.71).add(P.z.mul(.66)).toVar();
      const lump = mix(S(7.3), T(P.xz, 7.3), level).toVar(), beds = smoothstep(.36, .64, T(vec2(along.div(95), t.div(12)), 1).r).mul(.7).add(mix(float(.5), smoothstep(.36, .64, T(vec2(along.div(33), t.div(3.6)), 1).r), smoothstep(.4, .6, lump.r)).mul(.3)).toVar(), grain = mix(S(1.7), T(P.xz, 1.7), level).g.toVar(), crack = float(1).sub(smoothstep(.0, .045, S(17, .36).r.sub(.5).abs())).mul(float(1).sub(level.mul(.6))).mul(smoothstep(.42, .6, broad.mul(.5).add(lump.b.mul(.5))).mul(.8).add(.2)).toVar();
      const H = beds.mul(.34).add(lump.r.mul(.5)).add(grain.mul(.045)).sub(crack.mul(.12)).toVar(), dx = dFdx(P), dy = dFdy(P), R1 = cross(dy, N), R2 = cross(N, dx), det = dot(dx, R1), grad = R1.mul(dFdx(H)).add(R2.mul(dFdy(H))).mul(sign(det)).div(det.abs().max(1e-7)).toVar();
      const high = q.y.add(lump.r.sub(.5).mul(3)).add(broad.sub(.5).mul(2)), wet = float(1).sub(smoothstep(2.3, 3.9, high)).toVar(), grown = smoothstep(.7, .9, N.y).mul(float(1).sub(smoothstep(.5, .62, lump.r.add(float(.5).sub(q.x))))).mul(step(.02, q.x)).toVar();
      c.mulAssign(mix(float(.62), float(1.24), beds)); c.mulAssign(mix(vec3(1.05, .98, .91), vec3(.93, .98, 1.03), smoothstep(.38, .6, broad))); c.mulAssign(lump.g.mul(.5).add(.75)); c.mulAssign(grain.mul(.9).add(.55)); c.mulAssign(float(1).sub(crack.mul(.4)));
      If(win.x.greaterThan(.01), () => { c.assign(mix(c, vec3(.56, .55, .5).mul(grain.mul(.4).add(.8)), win.x.mul(smoothstep(4, 9, high)).mul(smoothstep(.42, .62, lump.b.mul(.5).add(N.y.mul(.22)).add(broad.mul(.35)))))); });
      c.assign(mix(c, c.mul(mix(vec3(.33, .35, .3), vec3(.11, .145, .075), smoothstep(.4, .56, lump.r).mul(float(1).sub(smoothstep(1.2, 2.8, high))))), wet)); c.assign(mix(c, vec3(.15, .135, .062).mul(grain.mul(1.5).add(.3)), grown.mul(.85)));
      rough.assign(mix(float(.94), float(.55), wet)); bump.assign(grad.negate().mul(min(float(1), float(1.1).div(grad.length().max(1e-4)))).mul(float(1).sub(max(grown.mul(.6), wet.mul(.45)))));
    }).ElseIf(id.equal(SPIN), () => { c.mulAssign(a.r.sub(.5).mul(.3).add(1)); // the lamps of the big wheel: colours that run out from the hub
      const show = vec3(0, .33, .67).add(q.length().mul(.045)).sub((ctx.u.time as any).mul(.07)).mul(6.283).cos().mul(.5).add(.5).mul(1.5).add(.12); emit.assign(mix(c, show, win.z).mul(u.night).mul(kind.z).mul(kind.z).mul(mix(float(5), float(2.6), win.z)));
    }).Else(() => { c.mulAssign(wear.add(1)); });
    c.mulAssign(kind.w);
    // floodlight from below at night; and a sky in the panes when nobody gives us one
    If(id.lessThan(LAMP).or(id.equal(CARVE)).or(sheet).and(grid.not()), () => { const n = normalWorld; emit.addAssign(c.mul(vec3(1, .76, .46)).mul(kind.z).mul(u.night).mul(exp(positionLocal.y.max(0).div(-24)).mul(2.3).add(.75)).mul(kind.w).mul(id.equal(LEAF).select(float(.8), float(.62).sub(n.y.mul(.55)).add(n.x.mul(.8).add(n.z.mul(.6)).abs().mul(.38))))); });
    { const v = positionWorld.sub(cameraPosition).normalize(), r = reflect(v, normalWorld), sky = mix(u.low as any, u.sky as any, smoothstep(0, .6, r.y)).mul(r.y.lessThan(0).select(float(.35), float(1))), fr = pow(float(1).sub(saturate(dot(v.negate(), normalWorld))), 5); emit.addAssign(sky.mul(u.bare).mul(mix(glass.mul(mix(float(.05), float(1), fr)).mul(float(1).sub(metal)), float(.55), metal).mul(mix(vec3(1), c, metal)))); }
    return c;
  })();
  // wheels turn (uv = place from the hub, win = speed and whether the thing itself turns); flags wave: uv.x runs from the pole to the fly, win = how far, and which side of the cloth
  const is = (k: number) => step(float(k).sub(.5).div(255), kind.x).mul(step(kind.x, float(k).add(.5).div(255)));
  m.positionNode = Fn(() => { const on = is(FLAG), t = ctx.u.time as any, u = q.x, w = sin(u.mul(8.5).sub(t.mul(4.6)).add(q.y.mul(1.1)).add(positionLocal.y)).mul(.75).add(sin(u.mul(15).sub(t.mul(7.7)).add(q.y.mul(2.6))).mul(.25)); const sp = is(SPIN), a = t.mul(win.x).mul(.5), cs = cos(a), sn = sin(a), go = vec3(q.x.mul(cs).sub(q.y.mul(sn)).sub(q.x), q.x.mul(sn).add(q.y.mul(cs)).sub(q.y), 0);
    return positionLocal.add(normalLocal.mul(on.mul(win.x).mul(u).mul(w).mul(win.z.mul(-2).add(1)))).add(go.mul(sp)); })();
  m.roughnessNode = rough; m.metalnessNode = metal; m.emissiveNode = emit;
  const nl = Fn(() => { const a = (ctx.u.time as any).mul(win.x).mul(.5).mul(is(SPIN)).mul(win.y), cs = cos(a), sn = sin(a), n = normalLocal; return vec3(n.x.mul(cs).sub(n.y.mul(sn)), n.x.mul(sn).add(n.y.mul(cs)), n.z); })();
  m.normalNode = transformNormalToView(nl.add(vec3(spin.x, spin.x.add(spin.y).mul(.5), spin.y).mul(.03)).add(bump).normalize());
  void abs; void exp; void positionLocal; void step; void varying; void vec4;
  return { material: m, u, map };
}
