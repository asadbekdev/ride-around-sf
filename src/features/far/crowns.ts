/** Tree crowns for the distance: one low dome for all the trees of ten metres square, about 200 000 of them. Woods that the tiles know nothing of (Golden Gate Park, the Presidio) stay as domes over standing tiles too, from 400 m on. Further off half of them, then three quarters, then seven eighths are left out and the rest grow a little. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { type Mask, pull } from './shared'; import { Heap, read, stands, table, type Run } from './heap'; import { T } from '../../core/tile'; import * as shared from '../../core/uniform';
const { Fn, varyingProperty, vec2, vec3, vec4, float, positionLocal, normalLocal, cameraPosition, mix, smoothstep, fract, floor, select, pow, cos, sin, transformNormalToView, normalize, uniform, length, step, positionWorld, dot, texture } = TSL as any;
/** Woods that stay over standing tiles do so from OVER metres on. */
const OVER = 380, HEX = [0x5a5631, 0x37442a, 0x56583a, 0x686636, 0x505b38, 0x4c5835, 0x4d5338, 0x2b3622, 0x343e29, 0x545b41, 0x4c5435, 0x33402b];
export function crowns(things: any, mask: Mask, grain: THREE.Texture) {
  const sum = (d: Int16Array, k: number) => { const o = new Float32Array(d.length); for (let i = 0, v = 0; i < o.length; i++) o[i] = (v += d[i]) / k; return o; }, a = { ...things.a, cx: sum(things.a.cx, 1), cz: sum(things.a.cz, 1), cy: sum(things.a.cy, 2) }, lists = new Map<string, number[]>(); for (let k = 0; k < a.cx.length; k++) { if ((a.cx[k] - 4262) ** 2 + (a.cz[k] + 930) ** 2 < 68 ** 2) continue; /* the ballpark */ const key = `${Math.floor(a.cx[k] / T)}_${Math.floor(a.cz[k] / T)}_${a.ck[k] & 16 ? 1 : 0}`; let l = lists.get(key); if (!l) lists.set(key, l = []); l.push(k); }
  // a dome of 5 sides: tip, shoulder, hem
  const p: number[] = [0, 1, 0], ix: number[] = [], n: number[] = [0, 1, 0]; for (const [r, y, ny] of [[.8, .82, .6], [1, .32, -.15]]) for (let s = 0; s < 5; s++) { const t = (s + (r < 1 ? 0 : .5)) / 5 * Math.PI * 2; p.push(Math.cos(t) * r, y, Math.sin(t) * r); const h = Math.sqrt(1 - ny * ny); n.push(Math.cos(t) * h, ny, Math.sin(t) * h); }
  for (let s = 0; s < 5; s++) { const q = (s + 1) % 5; ix.push(0, 1 + q, 1 + s, 1 + s, 1 + q, 6 + s, 1 + q, 6 + q, 6 + s); } const pos = new THREE.BufferAttribute(new Float32Array(p), 3), nor = new THREE.BufferAttribute(new Float32Array(n), 3), index = new THREE.BufferAttribute(new Uint16Array(ix), 1);
  const mat = new THREE.MeshStandardNodeMaterial({ roughness: 1 }), all = a.cx.length, at = new Float32Array(all * 4), look = new Uint8Array(all * 4), tint = new Uint8Array(all * 4), runs: Run[] = [], vN = varyingProperty('vec3', 'vTreeN'), vC = varyingProperty('vec4', 'vTreeC'), vP = varyingProperty('vec3', 'vTreeP');
  let o = 0; for (const [key, l] of lists) {
    // mixed well, so that the first half of a tile's trees is an even half
    const n = l.length, [i, j, own] = key.split('_').map(Number), run: Run = { from: o, n, i, j, x0: i * T - 8, z0: j * T - 8, x1: i * T + T + 8, z1: j * T + T + 8, lo: 1e9, top: -1e9, over: own ? OVER : undefined }; let g = 7919 % n || 1; { const gcd = (a: number, b: number): number => b ? gcd(b, a % b) : a; while (gcd(g, n) !== 1) g++; }
    for (let q = 0; q < n; q++, o++) { const k = l[q * g % n], x = a.cx[k], z = a.cz[k], y = a.cy[k], r = (k * 2654435761 >>> 0) / 4294967296, r2 = (k * 1597334677 >>> 0) / 4294967296, h = HEX[a.ck[k] & 15] ?? HEX[1], f = .7 + r2 * .38; at.set([x, y, z, 0], o * 4); look.set([a.cr[k], a.ch[k], r2 * 255, a.ck[k] & 16 ? 255 : 0], o * 4); tint.set([Math.min(255, (h >> 16) * f + r * 10), Math.min(255, (h >> 8 & 255) * f), (h & 255) * f, r * 255], o * 4); run.lo = Math.min(run.lo, y); run.top = Math.max(run.top, y + a.ch[k] / 6); }
    runs.push(run);
  }
  /** Fewer of them (heap.less) are drawn broader. */
  const wide = shared.uniform(1), TA = table(at), TS = table(look), TC = table(tint);
  mat.positionNode = Fn(() => {
    const A = read(TA).toVar(), S = read(TS).toVar(), C = read(TC).toVar(), l = positionLocal, r = S.x.mul(25.5 / 2.5 * 1), h = S.y.mul(42.5), t = C.w.mul(6.2832), c = cos(t), s = sin(t), sx = S.z.mul(.5).add(.75), x = l.x.mul(c).sub(l.z.mul(s)).mul(r).mul(sx), z = l.x.mul(s).add(l.z.mul(c)).mul(r).div(sx), far = length(A.xyz.sub(cameraPosition)), big = mix(float(1), float(1.4), smoothstep(2000, 2900, far)).mul(mix(float(1), float(1.4), smoothstep(4400, 5600, far))).mul(mix(float(1), float(1.35), smoothstep(8500, 10500, far))).mul(wide).toVar();
    const n = normalLocal; vN.assign(normalize(vec3(n.x.mul(c).sub(n.z.mul(s)), n.y.add(.25), n.x.mul(s).add(n.z.mul(c))))); vC.assign(vec4(pow(C.xyz, vec3(2.2)), l.y)); vP.assign(vec3(A.x.add(x), l.y.mul(h), A.z.add(z)));
    const keep = select(stands(), smoothstep(OVER, 560, far), 1).toVar(); big.mulAssign(keep);
    return select(keep.lessThan(.01), vec3(0, -9999, 0), pull(vec3(A.x.add(x.mul(big)), A.y.add(l.y.mul(h).mul(big.sub(1).mul(select(big.lessThan(1), float(1), float(.35))).add(1))), A.z.add(z.mul(big)))));
  })();
  const g1 = texture(grain, vP.xz.add(vP.y.mul(.7)).div(43)).b.sub(.5), g2 = texture(grain, vP.xz.sub(vP.y).div(17)).b.sub(.5);
  mat.normalNode = transformNormalToView(normalize(vN.add(vec3(g1, 0, g2).mul(1.1)))); mat.colorNode = vC.xyz.mul(mix(float(.42), 1.08, smoothstep(.15, .95, vC.w))).mul(g1.mul(1.3).add(g2.mul(1.1)).add(1).clamp(.35, 1.7));
  const base = new THREE.BufferGeometry(); base.index = index; base.setAttribute('position', pos); base.setAttribute('normal', nor); const heap = new Heap(base, mat, runs, all, mask, d => d < 2450 ? 1 : d < 5000 ? .5 : d < 9500 ? .25 : .125, 18000); heap.mesh.name = 'far trees'; return { heap, mat, count: all, thin(k: number) { heap.less = k; wide.value = k ** -.35; } };
}
