/** A box for every building that has no real tile yet. Only the roof and the two walls that look at the camera are drawn. Windows are stripes that the shader averages over a pixel, so they melt into the right tone with distance. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { type Mask, pull } from './shared'; import { Heap, read, table, type Run } from './heap'; import { taken } from '../../core/taken'; import { looks } from './looks'; import { bands, hue } from '../../core/windows'; import { beacons } from './beacons';
const { Fn, varyingProperty, vec2, vec3, vec4, float, positionLocal, normalLocal, cameraPosition, mix, max, min, abs, smoothstep, fract, floor, fwidth, select, pow, cos, sin, sign, step, dot, transformNormalToView, clamp, log2, exp2, positionWorld, normalize } = TSL as any;
/** Towns outside the tiles go in squares of so many metres. Houses of a tile that reach higher than TALL are a heap of their own: they look over the roofs that hide the others. */
const TOWN = 1024, TALL = 13;
/** What far glass mirrors: distance of the houses across the street, width of one, metres. */
const REACH = 40, LOT = 27;
/** The stock far list plus the towns outside the tiles. */
function gather(far: any, extra: any) {
  const a = far.a, t = extra.a, n = a.x.length, m = t.tx.length, F = (q: any, k: number, r: any, j: number, len = n + m) => { const o = new Float32Array(len); for (let i = 0; i < n; i++) o[i] = q[i] / k; for (let i = 0; i < m; i++) o[n + i] = r[i] / j; return o; }, tone = (i: number) => i < n ? { wall: extra.meta.walls[t.wall[i]], roof: extra.meta.roofs[t.roof[i]], glass: t.glass[i] / 15 } : null;
  /** the same building twice in the map */
  return { n, twin: (i: number) => i < n && t.wall[i] === 254, run: a.run, x: F(a.x, 4, t.tx, 2), y: F(a.y, 10, t.ty, 4), z: F(a.z, 4, t.tz, 2), w: F(a.w, 10, t.tw, 10), d: F(a.d, 10, t.td, 10), h: F(a.h, 10, t.th, 10), yaw: F(a.yaw, 255 / Math.PI, t.tyaw, 255 / Math.PI), kind: F(a.kind, 1, t.tk, 1), tone, white: t.ts as Uint8Array };
}
export function boxes(far: any, extra: any, mask: Mask, u: any) {
  const a = gather(far, extra), all = a.x.length, at = new Float32Array(all * 4), size = new Float32Array(all * 4), wall = new Uint8Array(all * 4), roof = new Uint8Array(all * 4), win = new Uint8Array(all * 4), runs: Run[] = []; let o = 0;
  const add = (l: number[], i: number, j: number) => {
    if (!l.length) return; const r: Run = { from: o, n: l.length, i, j, x0: 1e9, z0: 1e9, x1: -1e9, z1: -1e9, lo: 1e9, top: -1e9 }; for (const k of l) { const x = a.x[k], y = a.y[k], z = a.z[k], w = a.w[k], d = a.d[k], h = a.h[k], R = Math.hypot(w, d) / 2; at.set([x, y, z, a.yaw[k]], o * 4); size.set([w, d, h, 0], o * 4); looks(a.kind[k], k, a.tone(k), k >= a.n && a.white[k - a.n] > 0, wall, roof, win, o * 4); r.x0 = Math.min(r.x0, x - R); r.x1 = Math.max(r.x1, x + R); r.z0 = Math.min(r.z0, z - R); r.z1 = Math.max(r.z1, z + R); r.lo = Math.min(r.lo, y); r.top = Math.max(r.top, y + h); o++; } runs.push(r);
  };
  for (let k = 0; k < a.run.length; k += 4) { const low: number[] = [], tall: number[] = []; for (let q = a.run[k + 2], e = q + a.run[k + 3]; q < e; q++) if (!a.twin(q) && !taken(a.x[q], a.z[q])) (a.h[q] > TALL ? tall : low).push(q); add(low, a.run[k], a.run[k + 1]); add(tall, a.run[k], a.run[k + 1]); }
  const towns = new Map<string, number[]>(); for (let q = a.n; q < all; q++) { const key = `${Math.floor(a.x[q] / TOWN)}_${Math.floor(a.z[q] / TOWN)}`; let l = towns.get(key); if (!l) towns.set(key, l = []); l.push(q); } for (const l of towns.values()) add(l, -999, -999);
  // three faces: roof, one wall across x, one across z
  const base = new THREE.BufferGeometry(); base.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-.5, 1, -.5, .5, 1, -.5, .5, 1, .5, -.5, 1, .5, .5, 0, -.5, .5, 1, -.5, .5, 1, .5, .5, 0, .5, -.5, 0, .5, .5, 0, .5, .5, 1, .5, -.5, 1, .5]), 3)); base.setAttribute('normal', new THREE.BufferAttribute(new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3)); base.setIndex([0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 8, 9, 10, 8, 10, 11]);
  const mat = material({ at: table(at), size: table(size), wall: table(wall), roof: table(roof), win: table(win) }, u), heap = new Heap(base, mat, runs, o, mask); heap.mesh.name = 'far buildings'; return { heap, mat, count: o, lights: beacons(a, u) };
}
/** Share of the stretch x +- w/2 covered by stripes: period 1, a stripe from 0 to duty. */
const stripe = Fn(([x, duty, w]: any[]) => { const a = x.sub(w.mul(.5)), b = x.add(w.mul(.5)), I = (q: any) => floor(q).mul(duty).add(min(fract(q), duty)); return I(b).sub(I(a)).div(w); });
function material(t: Record<'at' | 'size' | 'wall' | 'roof' | 'win', THREE.Texture>, u: any) {
  const mat = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide, metalness: 0 });
  const vN = varyingProperty('vec3', 'vBoxN'), vA = varyingProperty('vec4', 'vBoxA'), vW = varyingProperty('vec4', 'vBoxW'), vR = varyingProperty('vec4', 'vBoxR'), vO = varyingProperty('vec4', 'vBoxO'), vF = varyingProperty('vec4', 'vBoxF');
  mat.positionNode = Fn(() => {
    const A = read(t.at).toVar(), S = read(t.size).toVar(), WALL = read(t.wall).toVar(), ROOF = read(t.roof).toVar(), WIN = read(t.win).toVar(), c = cos(A.w), s = sin(A.w), e = cameraPosition.sub(A.xyz), n = normalLocal, l = positionLocal, turn = vec2(step(0, e.x.mul(c).add(e.z.mul(s))), step(0, e.z.mul(c).sub(e.x.mul(s)))).mul(2).sub(1), x = l.x.mul(turn.x).mul(S.x), z = l.z.mul(turn.y).mul(S.y);
    const nx = n.x.mul(turn.x), nz = n.z.mul(turn.y); vN.assign(vec3(nx.mul(c).sub(nz.mul(s)), n.y, nx.mul(s).add(nz.mul(c))));
    // vA: along the wall (or across the roof), down from the top (or along the roof), 1 = roof, height over the ground. vF: windows a metre, storey, length, 1 = the narrow side, which has the windows; on roofs the last two are the roof's sides
    const len = select(n.x.greaterThan(.5), S.y, S.x), front = select(n.y.greaterThan(.5), S.y, select(n.x.greaterThan(.5), step(S.y, S.x), step(S.x, S.y.mul(.999)))), pitch = WIN.x.mul(12), bays = max(floor(len.div(pitch).add(.5)), 1); vF.assign(vec4(bays.div(len), WIN.y.mul(8), len, front)); vO.assign(vec4(WIN.zw, S.z, S.x.mul(S.y)));
    vA.assign(vec4(select(n.y.greaterThan(.5), l.x.add(.5).mul(S.x), select(n.x.greaterThan(.5), z, x).add(len.mul(.5))), select(n.y.greaterThan(.5), l.z.add(.5).mul(S.y), float(1).sub(l.y).mul(S.z)), n.y, l.y.mul(S.z))); vW.assign(vec4(pow(WALL.xyz, vec3(2.2)), WALL.w)); vR.assign(vec4(pow(ROOF.xyz, vec3(2.2)), ROOF.w));
    return pull(vec3(A.x.add(x.mul(c)).sub(z.mul(s)), A.y.add(l.y.mul(S.z)), A.z.add(x.mul(s)).add(z.mul(c))));
  })();
  mat.normalNode = transformNormalToView(vN);
  const uv = vA.xy, isRoof = vA.z, fw = max(fwidth(uv), 1e-3), seed = vR.w, glassy = vW.w;
  // walls: windows between a parapet and the ground; blank side walls of row houses have few
  const bu = uv.x.mul(vF.x), row = uv.y.sub(.9).div(vF.y), fu = fw.x.mul(vF.x), fv = fw.y.div(vF.y), side = max(mix(float(.3), 1, vF.w), step(.01, glassy)), cu = stripe(bu.sub(vO.x.oneMinus().mul(.5)), vO.x, fu), cv = stripe(row.sub(vO.y.oneMinus().mul(.35)), vO.y, fv), inside = smoothstep(.3, .9, uv.y).mul(smoothstep(.2, 1.4, vA.w)), glass = cu.mul(cv).mul(inside).mul(side).toVar('farGlass');
  const cell = vec2(floor(bu), floor(row)), rnd = fract(sin(dot(cell, vec2(12.99, 78.23)).add(seed.mul(371.7))).mul(43758.55)), sharp = smoothstep(.9, .35, max(fu, fv));
  const foot = smoothstep(-1, 9, vA.w).mul(.38).add(.62), lip = smoothstep(.0, .06, uv.y).mul(smoothstep(.75, .55, uv.y)).mul(smoothstep(1.2, .4, fw.y)), wallC = vW.xyz.mul(foot).mul(mix(1, 1.12, lip)).mul(mix(.93, 1, vF.w));
  // glass towers mirror the houses across the street, a row REACH metres away with a roof line of its own, and above it the open sky: dark at the foot, bright at the top, never an even sheet
  const D = normalize(positionWorld.sub(cameraPosition)), out = dot(D, vN).abs().max(.14), away = float(REACH).div(out), T = vec3(vN.z.negate(), 0, vN.x), along = dot(positionWorld, T).add(dot(D, T).mul(away)).div(LOT), up = vA.w.add(D.y.mul(away)), row2 = (k: any) => fract(sin(dot(vec2(floor(along.add(k)), floor(seed.mul(97))), vec2(41.7, 289.3))).mul(9341.7));
  const own2 = row2(0), line = own2.mul(own2).mul(105).add(14), soft = away.mul(.02).add(fw.y.mul(1.5)).add(1.5), low = smoothstep(line.add(soft), line.sub(soft), up).mul(.75).add(smoothstep(95, 0, up).mul(.25)), across = mix(float(1.28), row2(17).mul(.4).add(.3), low);
  const pane = mix(vec3(.045, .05, .055), vec3(.17, .23, .25), glassy).mul(mix(float(1), rnd.mul(1.1).add(.45), sharp)).mul(mix(float(1), across, glassy));
  // roofs: a parapet's rim, gravel in patches, hatches and ducts on the bigger ones
  const edge = min(min(uv.x, vF.z.sub(uv.x)), min(uv.y, vF.w.sub(uv.y))), rim = smoothstep(.45, .3, edge).mul(smoothstep(1.3, .5, max(fw.x, fw.y)));
  const patch = fract(sin(dot(floor(uv.div(5.3)), vec2(41.3, 289.1)).add(seed.mul(91))).mul(9341.7)), spots = smoothstep(4, 1.6, max(fw.x, fw.y)), roofC = vR.xyz.mul(mix(float(1), patch.mul(.3).add(.85), spots)).mul(mix(float(1), select(patch.greaterThan(.9), float(.45), select(patch.lessThan(.06), float(1.5), float(1))), spots.mul(smoothstep(180, 500, vO.w)))).mul(mix(1, .8, rim));
  mat.colorNode = mix(mix(wallC, pane, glass), roofC, isRoof);
  mat.roughnessNode = mix(mix(float(.9), mix(float(.3), .16, glassy), glass), float(.95), isRoof);
  mat.metalnessNode = glass.mul(glassy).mul(.8).mul(isRoof.oneMinus());
  if (u.night) {
    // how many are up depends on the house; homes have single windows, offices short bands of them (core/windows.ts)
    const home = step(glassy, .01), own = fract(seed.mul(29.3)), run = mix(floor(own.mul(5)).add(3), 1, home), some = mix(own.mul(own).mul(.42).add(.07), own.mul(.2).add(.14), home), wide = floor(bu.div(run).add(fract(cell.y.mul(.618)))), rm = fract(sin(dot(vec2(wide, cell.y), vec2(12.99, 78.23)).add(seed.mul(371.7))).mul(43758.55)), lit = mix(bands(bu, row, fu, fv, run, seed).mul(some), step(some.oneMinus(), rm).mul(rnd.mul(.7).add(.65)), sharp);
    mat.emissiveNode = hue(seed, home, rnd).mul(glass).mul(lit).mul(isRoof.oneMinus()).mul(u.night).mul(mix(2.2, 3.6, home));
  }
  return mat;
}
