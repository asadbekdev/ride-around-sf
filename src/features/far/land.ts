/** Hills: squares of 32 x 32 cells, finer close by, all drawn in one go; the vertex shader reads the heights. Squares of one size melt into the next size with distance (after Strugar's CDLOD), so nothing jumps. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Packed } from '../../core/pack'; import { type Mask, pull, W, D, I0, J0 } from './shared'; import type { Unseen } from '../../core/unseen'; import * as shared from '../../core/uniform';
const { Fn, If, Discard, attribute, varyingProperty, vec2, vec3, vec4, float, texture, positionLocal, cameraPosition, mix, max, min, abs, clamp, step, smoothstep, transformNormalToView, normalize, length, fract, select, uniform, floor, mx_noise_float, dFdx, dFdy, positionWorld, property } = TSL as any;
/** half side and spacing of the three nested squares of heights */
export const LAYERS = [[8192, 16], [16384, 32], [65536, 128]] as const; const N = 1024, CELLS = 32, FINE = 512, MAX = 700;
/** What grows on the bare hills north of the Golden Gate, WILD metres square, repeats: bushes as round lumps (r their height, g b the way they lean), a soft noise (a). */
const WILD = 84;
function scrub(n = 512) {
  const h = new Float32Array(n * n), d = new Uint8Array(n * n * 4); let v = 20261222; const rnd = () => { v = Math.imul(v ^ v >>> 15, 2246822519) + 3266489917 | 0; return (v >>> 0) / 4294967296; };
  for (let k = 0; k < 1500; k++) { const r = 3 + 11 * rnd() ** 2.2, x = rnd() * n, z = rnd() * n, t = .45 + .55 * rnd(); for (let b = Math.floor(z - r); b <= z + r; b++) for (let a = Math.floor(x - r); a <= x + r; a++) { const q = 1 - ((a - x) ** 2 + (b - z) ** 2) / (r * r); if (q > 0) { const o = (b & n - 1) * n + (a & n - 1); h[o] = Math.max(h[o], Math.sqrt(q) * t); } } }
  const soft = new Float32Array(n * n); for (const [s, w] of [[8, .4], [16, .28], [32, .18], [128, .14]] as const) { const g = Float32Array.from({ length: s * s }, rnd), e = (q: number) => q * q * (3 - 2 * q); for (let z = 0; z < n; z++) for (let x = 0; x < n; x++) { const X = x / n * s, Z = z / n * s, i = X | 0, j = Z | 0, f = e(X - i), q = e(Z - j), i1 = (i + 1) % s, j1 = (j + 1) % s; soft[z * n + x] += w * ((g[j * s + i] * (1 - f) + g[j * s + i1] * f) * (1 - q) + (g[j1 * s + i] * (1 - f) + g[j1 * s + i1] * f) * q); } }
  for (let z = 0; z < n; z++) for (let x = 0; x < n; x++) { const k = z * n + x, gx = h[z * n + (x + 1 & n - 1)] - h[z * n + (x - 1 & n - 1)], gz = h[(z + 1 & n - 1) * n + x] - h[(z - 1 & n - 1) * n + x], c = (q: number) => Math.max(0, Math.min(255, q)); d[k * 4] = h[k] * 255; d[k * 4 + 1] = c(127.5 - gx * 260); d[k * 4 + 2] = c(127.5 - gz * 260); d[k * 4 + 3] = c((soft[k] - .5) * 2 * 255 * .5 + 127.5 + (soft[k] - .5) * 120); }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
export interface Land { mesh: THREE.Mesh; /** A square is cut in four when it lies nearer than so many times half its side. */ fine: any; cells(n: 1 | 2): void; frame(cam: THREE.PerspectiveCamera, unseen?: Unseen): void; height(x: number, z: number): number; h: THREE.DataArrayTexture; nor: THREE.DataArrayTexture; nodes: number }
export function land(hills: Packed, city: THREE.Texture, bay: THREE.Texture, shore: THREE.Texture, mask: Mask, night?: any): Land {
  const { q, dq } = hills.meta, H: Float32Array[] = [], half = new Uint16Array(N * N * 3), nd = new Uint8Array(N * N * 4 * 3);
  for (let l = 0; l < 3; l++) {
    const a = hills.a[`h${l}`] as Int16Array, d = hills.a[`d${l}`] as Int8Array, h = new Float32Array(N * N), lo = -80, tab = new Uint16Array(16000); for (let k = 0; k < tab.length; k++) tab[k] = THREE.DataUtils.toHalfFloat((k + lo) / q[l]); const s = LAYERS[l][1], o = l * N * N;
    for (let r = 0, k = 0; r < N; r++) { let v = 0, e = 0; for (let c = 0; c < N; c++, k++) { v += a[k]; e += d[k]; h[k] = v / q[l]; half[o + k] = tab[v - lo]; nd[(o + k) * 4 + 2] = Math.max(0, Math.min(255, e * 2 + 128)); } }
    for (let r = 0, k = 0; r < N; r++) for (let c = 0; c < N; c++, k++) { const x = (h[k + (c < N - 1 ? 1 : 0)] - h[k - (c ? 1 : 0)]) / (2 * s), z = (h[k + (r < N - 1 ? N : 0)] - h[k - (r ? N : 0)]) / (2 * s), m = 1 / Math.sqrt(1 + x * x + z * z), p = (o + k) * 4; nd[p] = 127.5 - x * m * 127.5; nd[p + 1] = 127.5 - z * m * 127.5; nd[p + 3] = 255; }
    H.push(h);
  }
  const ht = new THREE.DataArrayTexture(half, N, N, 3); ht.format = THREE.RedFormat; ht.type = THREE.HalfFloatType; const nt = new THREE.DataArrayTexture(nd, N, N, 3); nt.format = THREE.RGBAFormat; nt.type = THREE.UnsignedByteType; for (const t of [ht, nt]) { t.magFilter = t.minFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.userData.still = true; t.needsUpdate = true; }
  const height = (x: number, z: number) => { const m = Math.max(Math.abs(x), Math.abs(z)), l = m < 8190 ? 0 : m < 16380 ? 1 : 2, [a, s] = LAYERS[l], u = Math.min(N - 1.01, Math.max(0, (x + a) / s)), v = Math.min(N - 1.01, Math.max(0, (z + a) / s)), c = u | 0, r = v | 0, f = u - c, g = v - r, k = r * N + c, h = H[l]; return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + N] * (1 - f) + h[k + N + 1] * f) * g; };
  // which 512 m squares hold any land, and how high it is
  const top: Float32Array[] = LAYERS.map(([a, s], l) => { const c = 2 * a / s / CELLS, t = new Float32Array(c * c).fill(-9); for (let r = 0; r < N; r++) for (let q = 0; q < N; q++) { const h = H[l][r * N + q]; for (const i of [q, Math.max(0, q - 1)]) for (const j of [r, Math.max(0, r - 1)]) { const k = (j / CELLS | 0) * c + (i / CELLS | 0); if (h > t[k]) t[k] = h; } } return t; });
  const geo = new THREE.InstancedBufferGeometry(), P = new Float32Array((CELLS + 1) ** 2 * 3), I = new Uint16Array(CELLS * CELLS * 6); for (let r = 0, k = 0; r <= CELLS; r++) for (let c = 0; c <= CELLS; c++, k++) { P[k * 3] = c; P[k * 3 + 2] = r; } for (let r = 0, o = 0; r < CELLS; r++) for (let c = 0; c < CELLS; c++, o += 6) { const k = r * (CELLS + 1) + c; (r + c) & 1 ? I.set([k, k + CELLS + 1, k + 1, k + 1, k + CELLS + 1, k + CELLS + 2], o) : I.set([k, k + CELLS + 1, k + CELLS + 2, k, k + CELLS + 2, k + 1], o); }
  // after them the same square with every other line left out: a quarter of the triangles (cells(2))
  const I2 = new Uint16Array(I.length * 1.25); I2.set(I); for (let r = 0, o = I.length; r < CELLS; r += 2) for (let c = 0; c < CELLS; c += 2, o += 6) { const w = CELLS + 1, k = r * w + c, a = k + 2 * w; (r + c) & 2 ? I2.set([k, a, k + 2, k + 2, a, a + 2], o) : I2.set([k, a, a + 2, k, a + 2, k + 2], o); }
  geo.setAttribute('position', new THREE.BufferAttribute(P, 3)); geo.setIndex(new THREE.BufferAttribute(I2, 1)); geo.setDrawRange(0, I.length); const skip = shared.uniform(2), cells = (n: 1 | 2) => { skip.value = n * 2; geo.setDrawRange(n === 1 ? 0 : I.length, n === 1 ? I.length : I.length / 4); }; const at = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); at.setUsage(THREE.StreamDrawUsage); geo.setAttribute('node', at); geo.instanceCount = 0;
  const fine = shared.uniform(5), V = varyingProperty('vec4', 'vLand'), mat = new THREE.MeshStandardNodeMaterial({ roughness: 1, metalness: 0 }), A = attribute('node', 'vec4'), uvOf = (p: any, l: any) => { const a = select(l.lessThan(.5), vec2(8192, 16), select(l.lessThan(1.5), vec2(16384, 32), vec2(65536, 128))); return p.add(a.x).div(a.y).add(.5).div(N); }, hOf = (p: any, l: any) => texture(ht, uvOf(p, l)).depth(l.toInt()).level(0).r;
  mat.positionNode = Fn(() => {
    const g = positionLocal.xz, s = A.z.toVar(), l = A.w.toVar(), p = A.xy.add(g.mul(s)).toVar(), eye = cameraPosition, far = s.mul(CELLS).mul(fine).toVar(), d = length(vec3(p.x, hOf(p, l), p.y).sub(eye)), k = clamp(d.div(far).sub(.72).div(.24), 0, 1);
    p.subAssign(fract(g.div(skip)).mul(skip).mul(s).mul(k)); const m = max(abs(p.x), abs(p.y)), e = select(l.lessThan(.5).and(m.greaterThan(8191)), float(1), select(l.lessThan(1.5).and(m.greaterThan(16383)), float(2), l)); V.assign(vec4(p, l, d)); return pull(vec3(p.x, hOf(p, e), p.y));
  })();
  const lay = V.z.add(.5).floor(), t = texture(nt, uvOf(V.xy, lay)).depth(lay.toInt()).level(0), nx = t.xy.mul(255 / 127.5).sub(1), n = vec3(nx.x, max(float(1).sub(nx.dot(nx)), .01).sqrt(), nx.y);
  const lean = property('vec3', 'landLean'), plants = scrub();
  mat.colorNode = Fn(() => {
    const p = V.xy, l = V.z, near = l.lessThan(.5); const a = texture(city, p.add(8192).div(16384)), b = texture(bay, select(l.lessThan(1.5), p.add(16384).div(32768).mul(vec2(1, .5)), p.add(65536).div(131072).mul(vec2(1, .5)).add(vec2(0, .5))));
    If(select(near, texture(shore, p.add(8192).div(16384)).level(0).r, t.z).greaterThan(.504).or(mask.inside(p, 7).greaterThan(.5)), () => { Discard(); });
    const c = select(near, a.rgb, b.rgb).toVar(), gx = dFdx(p), gy = dFdy(p), y = positionWorld.y, wild = near.select(smoothstep(0, 260, p.x.add(8100).mul(-.413).sub(3500).sub(p.y)), 0).toVar(); lean.assign(vec3(0));
    // the hills north of the Golden Gate, so near at the start of the flight that the map alone would be a blur: scrub in the hollows and on the north sides, dry grass between, layered rock where it is steep and at the waterline
    If(wild.greaterThan(.01), () => {
      const at = (m: number, u: number) => { const k = Math.cos(u), q = Math.sin(u), w = (v: any) => vec2(v.x.mul(k).sub(v.y.mul(q)), v.x.mul(q).add(v.y.mul(k))).div(m); return texture(plants, w(p)).grad(w(gx), w(gy)); };
      const t1 = at(WILD, 0).toVar(), t2 = at(WILD * .37, 1.1).toVar(), big = at(WILD * 9, .5).a.toVar(), mid = at(WILD * 2.3, 2.2).a.toVar(), steep = smoothstep(.86, .7, n.y.add(mid.sub(.5).mul(.16))).toVar(), foot = smoothstep(9, 3, y.add(mid.sub(.5).mul(8))).toVar();
      const thick = smoothstep(.4, .66, big.mul(.6).add(mid.mul(.4)).add(n.z.mul(-.3)).add(steep.mul(.1))).toVar(), lump = max(t1.r, t2.r.mul(.7)).toVar(), bush = smoothstep(.1, .3, lump).mul(thick.mul(.94).add(.05)).mul(foot.oneMinus()).toVar();
      const straw = mix(vec3(.24, .2, .095), vec3(.13, .15, .055), smoothstep(.3, .7, mid)), grass = mix(c, straw, .5).mul(t2.a.sub(.5).mul(.7).add(1)).mul(t1.a.sub(.5).mul(.5).add(1)), leaf = mix(vec3(.035, .055, .022), vec3(.075, .09, .038), t1.a).mul(lump.mul(1.1).add(.45));
      const bed = fract(y.add(mid.mul(14)).add(p.x.mul(.09)).div(3.1)), rock = mix(vec3(.15, .115, .085), vec3(.3, .25, .195), smoothstep(.2, .8, bed).mul(.6).add(t2.a.mul(.5))).mul(t1.a.mul(.5).add(.72)).mul(mix(1, .42, smoothstep(3.2, 1.2, y)));
      const g = mix(mix(grass, rock, max(steep.mul(.85), foot).mul(smoothstep(.25, .5, t2.a.add(steep.mul(.3)).add(foot.mul(.4))))), leaf, bush.mul(steep.mul(-.45).add(1))).toVar(); c.assign(mix(c, g, wild));
      const tilt = t1.gb.sub(.5).mul(bush.mul(1.5)).add(t2.gb.sub(.5).mul(max(steep, foot).mul(.9).add(.1))).mul(wild); lean.assign(vec3(tilt.x, 0, tilt.y));
    });
    return c;
  })();
  mat.normalNode = transformNormalToView(normalize(n.add(lean)));
  mat.roughnessNode = select(V.z.lessThan(.5), mix(float(.16), float(1), texture(shore, V.xy.add(8192).div(16384)).level(0).a.mul(2).sub(1).clamp(0, 1)), float(1));       // lakes shine
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.name = 'far land'; mesh.receiveShadow = false;
  const F = new THREE.Frustum(), M = new THREE.Matrix4(), box = new THREE.Box3(), arr = at.array as Float32Array; let n2 = 0, hidden: Unseen | undefined; const eye = new THREE.Vector3(), out: Land = { mesh, fine, cells, height, h: ht, nor: nt, nodes: 0, frame };
  const full = (x: number, z: number, s: number) => { for (let i = Math.floor(x / 256); i < (x + s) / 256; i++) for (let j = Math.floor(z / 256); j < (z + s) / 256; j++) if (!mask.has(i, j)) return false; return true; };
  function visit(x: number, z: number, s: number) {
    const m = Math.max(Math.abs(x + s / 2), Math.abs(z + s / 2)), l = m < 8192 ? 0 : m < 16384 ? 1 : 2, [a, st] = LAYERS[l], whole = l === 0 ? s <= 8192 : l === 1 ? s <= 8192 : s <= 32768 && !(Math.min(Math.abs(x), Math.abs(x + s)) < 16384 && Math.min(Math.abs(z), Math.abs(z + s)) < 16384 && s > 16384), c = st * CELLS; let hi = -9; if (whole) { const t = top[l], w = 2 * a / c; for (let i = Math.floor((x + a) / c); i < (x + s + a) / c; i++) for (let j = Math.floor((z + a) / c); j < (z + s + a) / c; j++) if (t[j * w + i] > hi) hi = t[j * w + i]; if (hi < -3) return; } else hi = 1200;
    box.min.set(x, -4, z); box.max.set(x + s, hi, z + s); const d = box.distanceToPoint(eye); if (d < 36000 && !F.intersectsBox(box) || whole && hidden?.behind(x, z, x + s, z + s, hi)) return;
    if (s > c && (!whole || d < s / 2 * fine.value)) { const e = s / 2; visit(x, z, e); visit(x + e, z, e); visit(x, z + e, e); visit(x + e, z + e, e); return; }
    if (d < 1500 && l === 0 && full(x, z, s) || n2 >= MAX) return; arr[n2 * 4] = x; arr[n2 * 4 + 1] = z; arr[n2 * 4 + 2] = s / CELLS; arr[n2 * 4 + 3] = l; n2++;
  }
  function frame(cam: THREE.PerspectiveCamera, unseen?: Unseen) { hidden = unseen; cam.updateMatrixWorld(); F.setFromProjectionMatrix(M.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), (cam as any).coordinateSystem, (cam as any).reversedDepth); eye.copy(cam.position); n2 = 0; visit(-65536, -65536, 131072); geo.instanceCount = n2; out.nodes = n2; at.clearUpdateRanges(); at.addUpdateRange(0, n2 * 4); at.needsUpdate = true; }
  return out;
}
