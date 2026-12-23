/** Loading and materials for things seen at arm's length. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { loadPacked, type Packed } from '../../core/pack'; import { bitmap } from '../../core/image';
const { highpModelViewMatrix, highpModelNormalViewMatrix, attribute, positionGeometry, mx_noise_float, vec3, float, uniform, interleavedGradientNoise, screenCoordinate } = TSL as any;
/** Ordinary surface, but its place on the screen is worked out in double precision: 5 km from the origin 32 bits are half a millimetre, which shakes at arm's length. */
export class Near extends THREE.MeshStandardNodeMaterial { setup(b: any) { b.context.modelViewMatrix = highpModelViewMatrix; b.context.modelNormalViewMatrix = highpModelNormalViewMatrix; return super.setup(b); } }
export class NearGlass extends THREE.MeshPhysicalNodeMaterial { setup(b: any) { b.context.modelViewMatrix = highpModelViewMatrix; b.context.modelNormalViewMatrix = highpModelNormalViewMatrix; return super.setup(b); } }
export const pack = (n: string) => loadPacked(new URL(`rider/${n}`, document.baseURI).href);
/** A WebP with its smaller sizes; decoded off the main thread. */
export async function image(name: string, srgb: boolean, aniso = 8): Promise<THREE.Texture> {
  const b = await bitmap(new URL(`rider/${name}.webp`, document.baseURI).href);
  const t = new THREE.Texture(b as any); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.name = name; t.needsUpdate = true; return t;
}
/** Colour, ao/rough/metal and normals of one set of maps. */
export async function maps(n: string) { const [map, orm, nor] = await Promise.all([image(n + '_col', true), image(n + '_orm', false), image(n + '_nor', false)]); return { map, orm, nor }; }
export type Maps = Awaited<ReturnType<typeof maps>>;
export function surface(m: Maps, bump = 1) { const s = new Near(); s.map = m.map; s.aoMap = s.roughnessMap = s.metalnessMap = m.orm; s.normalMap = m.nor; s.roughness = 1; s.metalness = 1; s.normalScale.set(bump, bump); return s; }
/** Colour (as its square root) and roughness kept in the vertices: head, helmet, backpack. */
export function painted() { const s = new Near(), p = attribute('paint', 'vec4'), a = attribute('shade', 'float'), n = mx_noise_float(positionGeometry.mul(vec3(900, 900, 900))); s.colorNode = p.rgb.mul(p.rgb).mul(a.mul(.4).add(.6)).mul(n.mul(p.a).mul(.10).add(1)); (s as any).roughnessNode = p.a; (s as any).metalnessNode = float(0); (s as any).aoNode = a; return s; }
/** The same, but thinning out as `there` goes from 1 to 0: a camera that comes too close looks through it, not into it. */
export function fading() { const s = painted(), there = uniform(1); (s as any).maskNode = interleavedGradientNoise(screenCoordinate.xy).lessThan(there); return { material: s, there }; }
/** Mesh `name` of a packed file. Rigid parts become bones when there is a `part` list; ready-made weights are `_bone` and `_weight`. */
export function mesh(p: Packed, name: string, from = 0, to?: number): THREE.BufferGeometry {
  const a = p.a, k = p.meta[name].scale / 32767, q = a[name + '_pos'] as Int16Array, n = q.length / 3, pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), m = a[name + '_nor'], u = a[name + '_uv']; for (let i = 0; i < n * 3; i++) { pos[i] = q[i] * k; nor[i] = m[i] / 32767; } if (u) for (let i = 0; i < n; i++) { uv[i * 2] = u[i * 2] / 65535; uv[i * 2 + 1] = 1 - u[i * 2 + 1] / 65535; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); const idx = a[name + '_idx']; g.setIndex(new THREE.BufferAttribute(from || to ? idx.slice(from, to) : idx, 1));
  const part = a[name + '_part'] as Uint8Array | undefined, bone = a[name + '_bone'] as Uint8Array | undefined; if (part || bone) { const b = new Uint16Array(n * 4), w = new Float32Array(n * 4); if (part) for (let i = 0; i < n; i++) { b[i * 4] = part[i]; w[i * 4] = 1; } else { const r = a[name + '_weight'] as Uint8Array; for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < 4; j++) s += r[i * 4 + j]; for (let j = 0; j < 4; j++) { b[i * 4 + j] = bone![i * 4 + j]; w[i * 4 + j] = r[i * 4 + j] / s; } } } g.setAttribute('skinIndex', new THREE.BufferAttribute(b, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4)); }
  if (a[name + '_paint']) { g.setAttribute('paint', new THREE.BufferAttribute(a[name + '_paint'], 4, true)); g.setAttribute('shade', new THREE.BufferAttribute(Float32Array.from(a[name + '_ao'], (x: any) => x / 255), 1)); }
  g.computeBoundingSphere(); g.computeBoundingBox(); return g;
}
/** Bones as bare matrices in the space of the scooter: whoever moves them writes `matrixWorld` as "from rest to now". */
export function rig(n: number) { const bones = Array.from({ length: n }, () => { const b = new THREE.Bone(); b.matrixAutoUpdate = b.matrixWorldAutoUpdate = false; return b; }); return new THREE.Skeleton(bones, bones.map(() => new THREE.Matrix4())); }
export function skinned(g: THREE.BufferGeometry, m: THREE.Material, s: THREE.Skeleton) { const o = new THREE.SkinnedMesh(g, m); o.bindMode = THREE.DetachedBindMode; o.bind(s, new THREE.Matrix4()); o.frustumCulled = false; o.receiveShadow = true; return o; }
/** Makes a mesh a pure caster of shadows: it is there only while one of the nearer shadow squares is drawn (the light feature names the scene after the square). */
export function onlyShadow(o: THREE.Object3D, scene: THREE.Scene, squares = 2) { o.castShadow = true; o.layers.test = () => { if (!(scene.overrideMaterial as any)?.isShadowPassMaterial) return false; const n = scene.name; return !n.startsWith('Sun ') || +n.slice(4) < squares; }; return o; }
const T = new THREE.Matrix4();
/** out = turn by angle about an axis through a point. */
export function turn(out: THREE.Matrix4, at: THREE.Vector3, axis: THREE.Vector3, angle: number) { out.makeRotationAxis(axis, angle); const e = out.elements, x = at.x, y = at.y, z = at.z; e[12] = x - (e[0] * x + e[4] * y + e[8] * z); e[13] = y - (e[1] * x + e[5] * y + e[9] * z); e[14] = z - (e[2] * x + e[6] * y + e[10] * z); return out; }
export const v3 = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2]); export { T as SPARE };
