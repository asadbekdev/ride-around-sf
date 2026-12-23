/** The paving round a turntable: brick laid in rings, let into whatever ground lies there, with the last metres of the rails on it. The wooden disc itself comes from tools/cablecar/car.py. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Land, Leg, Table } from './line';
const { attribute, float, floor, fract, min, mix, smoothstep, vec2, vec3, varying, sin, select, mx_noise_float } = TSL as any, { cos, hypot, PI } = Math;
let shared: any = null;
/** what: x along the ring in metres, y distance from the middle, z 0 brick, 1 rail, 2 slot. */
function brick() {
  if (shared) return shared; const m: any = shared = new THREE.MeshStandardNodeMaterial(), w = varying(attribute('what', 'vec3'), 'vBrick'), row = w.y.div(.105), r = floor(row), n = floor(r.mul(.105 * 2 * PI).div(.215)).max(1), at = w.x.mul(n).add(r.mod(2).mul(.5)), id = fract(sin(r.mul(12.99).add(floor(at).mul(78.23))).mul(43758.55)), u = fract(at), v = fract(row), e = min(min(u, u.oneMinus()).mul(.215), min(v, v.oneMinus()).mul(.105)), joint = smoothstep(.002, .0065, e), wear = mx_noise_float(vec2(w.x.mul(40), w.y.mul(.8))).mul(.5).add(.5);
  const clay = mix(vec3(.17, .066, .043), vec3(.27, .125, .085), id).mul(wear.mul(.35).add(.8)), stone = mix(vec3(.16, .145, .13), clay, joint), rail = w.z.greaterThan(.5).and(w.z.lessThan(1.5)), slot = w.z.greaterThan(1.5); m.name = 'brick round the turntable';
  m.colorNode = select(slot, vec3(.02), select(rail, vec3(.36, .37, .38), stone)); m.roughnessNode = select(rail, float(.38), float(.88)); m.metalnessNode = select(rail, float(.8), float(0)); return m;
}
const RAILS = [[-.535, .036, 1], [.535, .036, 1], [0, .02, 2]];
export class Paving {
  mesh: THREE.Mesh | null = null; constructor(public t: Table, private root: THREE.Object3D) { }
  /** Lays it anew on the ground that is there now. */
  lay(land: Land) {
    const t = this.t, R0 = t.r + .055, R1 = t.wide, N = 72, rings: number[] = [R0]; for (let r = R0 + .5; r < R1 - .4; r += .8) rings.push(r); rings.push(R1, R1 + .05); const P: number[] = [], W: number[] = [], I: number[] = [], G = (x: number, z: number) => land.ground(x, z) ?? land.height(x, z), high = (r: number, x: number, z: number) => this.t.level(land, x, z, r, Math.max(G(x, z), G(x + .6, z), G(x - .6, z), G(x, z + .6), G(x, z - .6)) + .03);
    rings.forEach((r, k) => { for (let i = 0; i <= N; i++) { const a = i / N * 2 * PI, x = cos(a) * r, z = Math.sin(a) * r; P.push(x, k === rings.length - 1 ? high(r, t.x + x, t.z + z) - .25 : high(r, t.x + x, t.z + z), z); W.push(i / N, r, 0); } }); for (let k = 0; k < rings.length - 1; k++) for (let i = 0; i < N; i++) { const a = k * (N + 1) + i, b = a + N + 1; I.push(a, a + 1, b, a + 1, b + 1, b); }
    for (const [leg, end] of t.legs) for (const [off, half, kind] of RAILS) { let was = -1; for (let q = 0; q < R1 + 1; q++) { const s = end ? leg.to - q : leg.from + q, p = leg.at(s), dx = p.dx, dz = p.dz, x = p.x + dz * off - t.x, z = p.z - dx * off - t.z, r = hypot(x, z); if (r < R0 - .9 || r > R1) { was = -1; continue; } const k = P.length / 3, f = r < R0 ? R0 / r : 1, y = high(Math.max(r, R0), t.x + x, t.z + z) + .012; P.push(x * f + dz * half, y, z * f - dx * half, x * f - dz * half, y, z * f + dx * half); W.push(0, 0, kind, 0, 0, kind); if (was >= 0) I.push(was, was + 1, k, was + 1, k + 1, k, was, k, was + 1, was + 1, k, k + 1); was = k; } }
    this.drop(); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('what', new THREE.Float32BufferAttribute(W, 3)); g.setIndex(I); g.computeVertexNormals(); const n = g.getAttribute('normal'); for (let i = 0; i < n.count; i++) if (n.getY(i) < .2) n.setXYZ(i, 0, 1, 0); const m = this.mesh = new THREE.Mesh(g, brick()); m.receiveShadow = true; m.position.set(t.x, 0, t.z); m.updateMatrixWorld(); m.matrixAutoUpdate = false; this.root.add(m);
  }
  drop() { if (!this.mesh) return; this.root.remove(this.mesh); this.mesh.geometry.dispose(); this.mesh = null; }
}
/** Rails and slot over a bridge deck, which the ground feature does not paint: from metre a to metre b of a leg. */
export function overBridge(l: Leg, a: number, b: number) {
  const P: number[] = [], W: number[] = [], I: number[] = [], g = new THREE.BufferGeometry(); for (const [off, half, kind] of RAILS) for (let s = a; s <= b; s++) { const p = l.at(s), k = P.length / 3; for (const o of [off + half, off - half]) { P.push(p.x + p.dz * o - l.x[a], l.y[s] + .06, p.z - p.dx * o - l.z[a]); W.push(0, 0, kind); } if (s > a) I.push(k - 2, k - 1, k, k - 1, k + 1, k); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('what', new THREE.Float32BufferAttribute(W, 3)); g.setIndex(I); g.computeVertexNormals(); g.computeBoundingSphere(); const m = new THREE.Mesh(g, brick()); m.position.set(l.x[a], 0, l.z[a]); m.receiveShadow = true; return m;
}
