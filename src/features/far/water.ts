/** The bay and the ocean: one round sheet that travels with the eye and rises to eye level at its rim, so that it ends exactly in the horizon. At the ocean beaches it climbs the sand as a wet slope.
 *  Light on it after Bruneton, Neyret and Holzschuch, "Real-time realistic ocean lighting": waves too small to be seen become roughness instead of glitter noise. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { pull, type heaven } from './shared';
const { Fn, If, Discard, varyingProperty, vec2, vec3, vec4, float, texture, positionLocal, positionWorld, cameraPosition, mix, max, min, abs, clamp, smoothstep, normalize, length, dot, exp, pow, sqrt, select, sin, floor, fract, log2 } = TSL as any;
export const SEA = .6;
/** size of the wave square in metres, share of the slope, metres at which it starts to fade and is gone, drift m/s, turn */
/** Harbours, where the sea lies still: middle and half sides. */
const LEE = [[-652, -4085, 235, 150], [-335, -4140, 130, 105], [235, -4148, 150, 92], [390, -4035, 90, 95], [4522, -1110, 142, 200], [2525, -4465, 118, 145], [2345, -4430, 60, 60], [1465, -4400, 110, 115], [1842, -4298, 62, 48]];
const LAYERS = [[1.9, .5, 10, 70, .3, .9], [7.7, .52, 60, 420, .55, .35], [37, .5, 260, 2300, 1.1, -.5], [191, .42, 1500, 9000, 2.6, .12]];
export const TUNE = { slope: .125, bay: [.018, .042, .042], green: [.04, .066, .055], ocean: [.012, .03, .036], surf: [.105, .13, .108], sand: [.5, .415, .3], foam: .78 };
export function water(o: { waves: THREE.Texture; shore: THREE.Texture; nor: THREE.DataArrayTexture; h: THREE.DataArrayTexture; u: any; light: ReturnType<typeof heaven>; quality: string }) {
  const { waves, shore, nor, h, u, light } = o, R = 130000, RINGS = 170, SEG = 192, P: number[] = [0, 0, 0], I: number[] = [];
  // rings: half a metre apart at the feet, 5 % of the distance further out
  for (let k = 1; k <= RINGS; k++) { const r = R * (Math.exp(k / RINGS * 8.4) - 1) / (Math.exp(8.4) - 1); for (let s = 0; s < SEG; s++) { const a = (s + (k & 1) * .5) / SEG * Math.PI * 2; P.push(Math.cos(a) * r, k === RINGS ? 1 : 0, Math.sin(a) * r); } }
  const id = (k: number, s: number) => k ? 1 + (k - 1) * SEG + s % SEG : 0; /* by sector, and twice round: then what lies in the picture is always one piece of the list */ for (let q = 0; q < SEG; q++) { const s = q; I.push(0, id(1, s + 1), id(1, s)); for (let k = 1; k < RINGS; k++) { const a = id(k, s), b = id(k, s + 1), c = id(k + 1, s), d = id(k + 1, s + 1); if (k & 1) I.push(a, b, d, a, d, c); else I.push(a, b, c, b, d, c); } } const ONE = I.length / SEG; for (let k = 0, n = I.length; k < n; k++) I.push(I[k]);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); const mat = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); waves.wrapS = waves.wrapT = THREE.RepeatWrapping;
  const t = u.time, V = varyingProperty('float', 'vDry');
  /** x: metres to the shore (positive in the water), y: metres to an ocean beach, z: 1 where its swell comes in. Beyond the last square there is only the ocean in the west. */
  const shoreAt = (p: any) => {
    const n = texture(shore, p.add(8192).div(16384)).level(0), f = texture(nor, p.add(16384).div(32).add(.5).div(1024)).depth(1).level(0).z.mul(255).sub(128).mul(8), f2 = texture(nor, p.add(65536).div(128).add(.5).div(1024)).depth(2).level(0).z.mul(255).sub(128).mul(16), m = max(abs(p.x), abs(p.y)), near = select(n.r.greaterThan(.98), n.g.mul(255 * 4), n.r.mul(255).sub(128).div(2)), b = n.b.mul(510), inn = m.lessThan(8180);
    return vec3(select(inn, near, select(m.lessThan(16370), f, select(m.lessThan(64500), f2, select(p.x.lessThan(p.y.mul(.4).sub(28000)), 900, -900)))), b, select(inn, smoothstep(490, 330, b).mul(smoothstep(-5900, -6250, p.x).mul(.6).add(.4)), 0));
  };
  /** Soft noise from the height channel, sharp enough for m metres a pixel. */
  const soft = (p: any, size: any, m: any = 0) => texture(waves, p.div(size)).level(m === 0 ? float(0) : log2(max(m.div(Array.isArray(size) ? size[0] : size).mul(256), 1))).b;
  /** Swell: long lines that come in square to the beach, slow down and crowd together, bent a little and each with its own weak spots. x height, y phase in turns, z how close to breaking. */
  const swell = (s: any, p: any) => { const d = max(s.y, 0), bend = texture(waves, vec2(p.y.div(5200), d.div(2600))).level(2).b.sub(.5).mul(1.7).add(texture(waves, vec2(p.y.div(1150), d.div(900).add(.4))).level(3).b.sub(.5).mul(.62)), ph = pow(d.add(6), .72).mul(.115).add(t.mul(.082)).add(bend).add(sin(p.y.mul(.0043).add(1)).mul(.35)), grow = smoothstep(420, 90, d).mul(smoothstep(4, 40, d)), w = sin(ph.mul(Math.PI * 2)); return vec3(w.mul(.25).add(max(w, 0).pow(3).mul(.9)).mul(grow.mul(.95).add(.2)).mul(s.z), ph, grow); };
  /** the wet slope of the beach: from the sand's edge down under the water */
  const slope = (s: any, p: any) => { const top = clamp(texture(h, p.add(8192).div(16).add(.5).div(1024)).depth(0).level(0).r.add(.08), SEA + .2, 3.4), k = smoothstep(40, -3, s.x); return mix(float(SEA - 1.1), top, k.mul(k.mul(.35).add(.65))).sub(clamp(s.x.negate().sub(1), 0, 5).mul(.3)).sub(/* rocks have no beach round them */ smoothstep(95, 165, s.y).mul(4.5)); };
  mat.positionNode = Fn(() => {
    const q = positionLocal, rim = q.y, p = q.xz.add(cameraPosition.xz).toVar(), s = shoreAt(p).toVar(), near = smoothstep(900, 300, length(q.xz)), y = float(SEA).toVar(); V.assign(-9);
    If(s.z.greaterThan(.001), () => { const up = sin(t.mul(.47).add(p.y.mul(.011)).add(sin(p.y.mul(.031)).mul(.8))).mul(.34).add(sin(t.mul(.31).add(p.y.mul(.0047))).mul(.2)).mul(smoothstep(75, 25, s.x)); y.addAssign(swell(s, p).x.add(up).mul(near).mul(s.z)); const b = slope(s, p).toVar(); V.assign(select(s.x.lessThan(60), b.sub(y), -9)); y.assign(max(y, mix(float(SEA - 1), b, smoothstep(2500, 1800, length(q.xz))))); });
    return pull(vec3(p.x, mix(y, cameraPosition.y.sub(1), rim), p.y));
  })();
  mat.colorNode = Fn(() => {
    // the last ring stands up like a wall: what one sees there is the flat sea behind it
    const eye = cameraPosition, w = positionWorld.sub(eye).toVar(), view = normalize(w).toVar(), dw = length(w).toVar(), d = select(dw.greaterThan(1200), min(eye.y.sub(SEA).div(max(view.y.negate(), 1e-5)), 2e5), dw).toVar(), p = eye.xz.add(view.xz.mul(d)).toVar(), s = shoreAt(p).toVar(); If(s.x.lessThan(-45), () => { Discard(); });
    const px = d.mul(.0014).toVar(), wide = px.div(sqrt(max(abs(view.y), .02))).toVar();                    // metres a pixel, across and on average
    // slopes: four sizes of the same wind sea, each twice, drifting apart
    /** the lagoon of the Palace of Fine Arts: sheltered, nearly still */ const calm = select(max(abs(p.x.add(935)).div(160), abs(p.y.add(3660)).div(170)).lessThan(1), 1, 0).toVar(), lee = LEE.map(([x, z, a, b]) => smoothstep(1.12, .8, max(abs(p.x.sub(x)).div(a), abs(p.y.sub(z)).div(b)))).reduce((a: any, b: any) => max(a, b)).toVar(), gust = texture(waves, p.div(2713).add(t.mul(.0011))).b.mul(.6).add(texture(waves, p.div(vec2(1190, 7100)).add(.3)).b.mul(.4)).sub(.5).toVar(), blow = clamp(gust.mul(2.4).add(1), .5, 1.45).mul(smoothstep(-2, 60, s.x).mul(.4).add(.6)).mul(calm.mul(-.86).add(1)).mul(lee.mul(-.66).add(1)).toVar(), m = vec2(0).toVar(), v = float(0).toVar();
    for (const [size, amp, from, to, drift, turn] of LAYERS) {
      const c = Math.cos(turn), n = Math.sin(turn), w = u.wind, q = p.div(size), a = q.sub(w.mul(t.mul(drift / size))), b = vec2(q.x.mul(c).sub(q.y.mul(n)), q.x.mul(n).add(q.y.mul(c))).mul(1.37).sub(w.mul(t.mul(drift * .72 / size))).add(.37), x = texture(waves, a).xy.sub(.5).mul(2), y0 = texture(waves, b).xy.sub(.5).mul(2), y = vec2(y0.x.mul(c).add(y0.y.mul(n)), y0.y.mul(c).sub(y0.x.mul(n))), k = smoothstep(to, from, d).mul(amp * TUNE.slope * 4 * .707).toVar();
      m.addAssign(x.add(y).mul(k)); v.addAssign(float((amp * TUNE.slope) ** 2).sub(k.div(4 * .707).pow(2)));
    }
    // what mip-mapping swallows also turns into roughness
    v.addAssign(clamp(px.div(max(abs(view.y), .03)).div(18), 0, 1).mul(TUNE.slope ** 2 * .35)); m.mulAssign(blow); v.assign(v.mul(blow.mul(blow)).add(.0009));
    const sw = vec3(0).toVar(); If(s.z.greaterThan(.001), () => { sw.assign(swell(s, p)); const s2 = shoreAt(p.add(vec2(6, 0))), tilt = swell(s2, p.add(vec2(6, 0))).x.sub(sw.x).div(6); m.x.addAssign(tilt.mul(smoothstep(4000, 1200, d))); });
    const N = normalize(vec3(m.x.negate(), 1, m.y.negate())).toVar(), E = view.negate(), sig = sqrt(v).toVar(), cv = max(dot(E, N), .0).toVar(), far = smoothstep(25000, 90000, d).toVar(), F = mix(float(.02).add(float(.98).mul(pow(float(1).sub(cv), exp(sig.mul(-2.69)).mul(5)).div(pow(sig, 1.5).mul(22.7).add(1)))), 1, far.mul(.8)).toVar();
    // waves that face away are hidden from a low eye, so what one sees leans up; at the horizon the sea takes the colour of the sky that stands on it
    const r = view.sub(N.mul(dot(view, N).mul(2))).toVar(); r.y.assign(mix(abs(r.y).add(sig.mul(1.1)).add(.015), .03, far)); const up = normalize(r).toVar();
    // sun: share of wave faces turned just so
    const S = light.dir, H = normalize(E.add(S)).toVar(), hz = max(H.y, .02), z = vec2(H.x, H.z).div(hz).sub(vec2(m.x.negate(), m.y.negate())), vv = v.add(.0006), pdf = exp(dot(z, z).div(vv.mul(-2))).div(vv.mul(6.2832)), fr = float(.02).add(pow(float(1).sub(max(dot(E, H), 0)), 5).mul(.98)), shadow = light.through(vec3(p.x, SEA, p.y)).toVar(), mirror = mix(mix(light.fog(up), light.sky(up, .12), shadow.mul(shadow)), light.flat.mul(vec3(.05, .066, .035)).add(light.sun.mul(shadow).mul(vec3(.022, .028, .014))), calm.mul(smoothstep(.36, .05, up.y.add(gust.mul(.06)))).mul(.8)).toVar(), glint = pdf.mul(fr).div(hz.pow(4).mul(4).mul(max(E.y, .02).add(sig.mul(.35)))).mul(S.y.greaterThan(0).select(1, 0)), sunny = light.sun.mul(shadow).mul(light.shade(vec3(p.x, SEA, p.y))).toVar(), E0 = light.flat.add(sunny.mul(max(S.y, 0))).toVar();
    // the body of the water: silt and algae near the shore, deep and dark outside the Gate
    const ocean = smoothstep(-3800, -9500, p.x.add(p.y.mul(.25)).add(gust.mul(1500))), shallow = exp(max(s.x, 0).div(-190)), body = mix(mix(vec3(...TUNE.bay), vec3(...TUNE.green), shallow.mul(.6).add(gust.mul(.3)).add(.15).clamp(0, 1)), mix(vec3(...TUNE.ocean), vec3(...TUNE.surf), exp(max(s.y, 0).div(-110)).mul(.85)), ocean).toVar(); body.addAssign(vec3(.03, .06, .045).mul(max(sw.x, 0)));
    const out = body.mul(E0).div(Math.PI).mul(float(1).sub(F)).add(mirror.add(light.town(p, up, sig, m.x.sub(m.y).mul(5))).mul(F)).add(sunny.mul(min(glint, 9))).toVar(), white = float(0).toVar(), froth = E0.mul(TUNE.foam / Math.PI).toVar();
    // a thin line of froth where the water slaps against walls and rocks
    If(s.x.lessThan(9).and(d.lessThan(900)).and(s.z.lessThan(.9)), () => { const a = soft(p.add(vec2(t.mul(.05), t.mul(-.04))), 2.9, wide).toVar(), b = soft(p.sub(t.mul(.06)), .83, wide), lap = s.x.add(sin(t.mul(.7).add(p.x.mul(.09)).add(p.y.mul(.07))).mul(.25)).add(a.sub(.5).mul(1.6));
      white.assign(smoothstep(.9, .1, lap).mul(smoothstep(-1.2, -.3, s.x)).mul(smoothstep(.42, .66, b.mul(.5).add(a.mul(.5)))).mul(smoothstep(.35, .6, soft(p, 47))).mul(.6).add(smoothstep(2.2, .4, lap).mul(smoothstep(-1.2, -.3, s.x)).mul(smoothstep(.05, .0, abs(a.sub(.5)))).mul(.16).mul(smoothstep(120, 30, d))).mul(smoothstep(900, 200, d)).mul(float(1).sub(s.z))); });
    // rows of breakers and their lace, and the last thin sheet that runs up the sand
    If(s.z.greaterThan(.001), () => {
      const f = fract(sw.y).toVar(), n = floor(sw.y).toVar(), db = s.y, side = texture(waves, vec2(p.y.div(610).add(n.mul(.377)), n.mul(.219).add(p.x.div(4000)))).level(1).b.toVar(), a = soft(p.add(vec2(t.mul(.35), t.mul(.05))), 11, wide).toVar(), b = soft(p.add(vec2(t.mul(.22), t.mul(-.06))), 3.1, wide).toVar(), c = soft(p, 41, wide).toVar(), mixd = a.mul(.45).add(b.mul(.3)).add(c.mul(.25)).toVar(), vein = smoothstep(.09, .0, abs(a.mul(.6).add(b.mul(.4)).sub(.5))).toVar();
      // each wave breaks first where it is weakest; the white then spreads along it and is all there close to the beach
      const reach = smoothstep(250, 40, db), open = side.sub(.5).mul(1.35).add(.5).add(reach.sub(.5).mul(.6)).add(c.sub(.5).mul(.3)).add(a.sub(.5).mul(.16)).toVar(), zone = smoothstep(300, 200, db).mul(smoothstep(8, 26, db)).toVar(), brk = smoothstep(.36, .78, open).mul(zone).toVar(), old = smoothstep(.2, .62, open.add(f.sub(.3).mul(.25))).mul(zone), lip = a.sub(.5).mul(.07).add(c.sub(.5).mul(.08));
      // thin where it has only just begun to break
      const crest = smoothstep(.15, .19, f.add(lip)).mul(smoothstep(brk.mul(.27).add(.19), brk.mul(.13).add(.17), f.add(lip.mul(2.5)))).mul(smoothstep(.02, .3, brk)), wake = smoothstep(.24, .34, f).mul(smoothstep(1, .3, f)).mul(smoothstep(.62, .4, mixd.add(f.mul(.22)))), foam = max(crest.mul(smoothstep(.26, .48, mixd)), wake.mul(old).mul(vein.mul(.6).add(smoothstep(.5, .68, mixd).mul(.6)))).add(smoothstep(110, 20, db).mul(vein).mul(.3).mul(smoothstep(.35, .6, c))).clamp(0, 1).toVar(); white.assign(max(white, foam.mul(s.z)));
      froth.mulAssign(mixd.sub(.5).mul(.7).add(.95).add(smoothstep(.3, .17, f).mul(brk).mul(-.22)));
      // sand under a thin sheet of water
      If(V.greaterThan(-.7), () => {
        const deep = V.negate().toVar(), wet = smoothstep(.95, .22, V.add(c.sub(.5).mul(.5))).toVar(), dry = smoothstep(.1, .75, V).toVar(), lv = (z: number) => log2(max(wide.div(z).mul(256), 1)), rip = texture(waves, p.div(2.1)).level(lv(2.1)).xy.add(texture(waves, p.yx.div(5.3)).level(lv(5.3)).xy).sub(1), grain = soft(p, 1.3, wide).sub(.5).mul(.12).add(c.sub(.5).mul(.16)).add(1).add(dot(rip, vec2(S.x, S.z)).mul(dry).mul(-.55)), sand = vec3(...TUNE.sand).mul(wet.mul(-.52).add(1)).mul(grain).mul(E0).div(Math.PI), shine = float(.02).add(pow(float(1).sub(max(E.y, 0)), 5).mul(.7)).mul(wet).mul(smoothstep(.75, .05, V)), bed = mix(sand, light.sky(normalize(vec3(view.x, abs(view.y).add(.06), view.z)), .2), shine);
        out.assign(mix(bed, out, smoothstep(-.01, .42, deep))); const line = smoothstep(.05, .0, abs(deep.sub(.03).add(a.sub(.5).mul(.12)))), film = smoothstep(-.02, .03, deep).mul(smoothstep(.55, .1, deep)); white.assign(select(deep.lessThan(-.03), line.mul(.6), max(line.mul(.85), white.mul(smoothstep(.0, .2, deep)).add(film.mul(vein.mul(.6).add(smoothstep(.52, .7, mixd).mul(.5)))))).mul(s.z));
      });
    });
    out.assign(mix(out, froth, clamp(white, 0, 1).mul(smoothstep(12000, 5000, d).mul(.6).add(.4)))); return vec4(out, 1);
  })();
  const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.name = 'sea'; mesh.renderOrder = 5;
  /** Only the sectors in the picture: those between its corners, seen from above. All of them when straight down (or up) lies in it too. */
  const look = (cam: THREE.PerspectiveCamera) => {
    const e = cam.matrixWorld.elements, t = Math.tan(cam.fov * Math.PI / 360) / cam.zoom, w = t * cam.aspect, steep = Math.abs(e[1]) < w * Math.abs(e[9]) + .05 && Math.abs(e[5]) < t * Math.abs(e[9]) + .05, mid = Math.atan2(-e[10], -e[8]); let half = 0;
    if (!steep) for (const [u, v] of [[-w, -t], [w, -t], [-w, t], [w, t]]) { const x = e[0] * u + e[4] * v - e[8], z = e[2] * u + e[6] * v - e[10]; let a = Math.atan2(z, x) - mid; a -= Math.round(a / (2 * Math.PI)) * 2 * Math.PI; half = Math.max(half, Math.abs(a)); }
    const step = 2 * Math.PI / SEG, n = steep ? SEG : Math.min(SEG, Math.ceil(2 * half / step) + 4), from = ((Math.floor((mid - half) / step) - 2) % SEG + SEG) % SEG; g.setDrawRange(steep ? 0 : from * ONE, n * ONE);
  };
  return { mesh, mat, look };
}
