/** The scooter one rides: one skinned mesh of rigid parts, and the display on top of it. */
import * as THREE from 'three/webgpu'; import type { Packed } from '../../core/pack'; import { mesh, onlyShadow, rig, skinned, surface, turn, v3, type Maps } from './stuff'; import { Screen } from './screen';
export const FRAME = 0, STEER = 1, WF = 2, WR = 3, LL = 4, LR = 5, THUMB = 6, STAND = 7;
/** stand: 0 folded .. 1 out; leg: how long it is then (it has to reach the ground). */
export interface Pose { steer: number; roll: number; brake: number; gas: number; dy: number; stand: number; leg: number }
/** The stand: its hinge, the way it points folded and out, how long it is folded; and how the parked ones hold their bar (tools/rider/scooter.py: STAND, STANDOUT, 13 degrees). */
export const HINGE = new THREE.Vector3(-.066, .093, .060), OUT = new THREE.Vector3(-.084, -.099, -.032).normalize(), LEG = .1337, ASKEW = -13 * Math.PI / 180; const IN = new THREE.Vector3(-.024, -.010, .172).normalize(), LONG = .174, SWING = new THREE.Quaternion().setFromUnitVectors(IN, OUT);
export class Scooter {
  private fine?: THREE.BufferGeometry; private few?: THREE.BufferGeometry; group = new THREE.Group(); bones = rig(8); body: THREE.SkinnedMesh; screen: Screen; material; private m; private t = new THREE.Matrix4(); private sa; private sx; private af; private ar; private X = new THREE.Vector3(1, 0, 0); private lv; private th; tris = 0; private low = false; private q = new THREE.Quaternion(); private out = -1; private long = 0; private swing = new THREE.Matrix4();
  constructor(p: Packed, maps: Maps, scene: THREE.Scene) {
    const g = mesh(p, 'ride'), M = this.m = p.meta; this.material = surface(maps); this.body = skinned(g, this.material, this.bones); this.body.name = 'scooter'; this.group.add(this.body); this.tris = M.ride.tris; this.sa = v3(M.steer.at); this.sx = v3(M.steer.axis); this.af = v3(M.axleF); this.ar = v3(M.axleR); this.lv = { L: { at: v3(M.levers.L.at), axis: v3(M.levers.L.axis) }, R: { at: v3(M.levers.R.at), axis: v3(M.levers.R.axis) } }; this.th = { at: v3(M.thumb.at), axis: v3(M.thumb.axis) };
    const cast = skinned(mesh(p, 'shade'), this.material, this.bones); cast.name = 'shadow of the scooter'; this.group.add(onlyShadow(cast, scene)); this.screen = new Screen(M.screen); this.group.add(this.screen.mesh);
  }
  /** The plain model of the parked ones (9,000 triangles for 66,000) for `low`: its corners move with the part of the fine model that lies nearest. Parked ones stand with the bar turned by 13 degrees and the stand out: the first is turned back, the second grows out of its hinge when it is wanted. */
  async plain(on: boolean, p: Packed, rest: () => Promise<void>) {
    this.fine ??= this.body.geometry; if (on && !this.few) {
      const g = mesh(p, 'near'), a = this.fine.getAttribute('position').array as Float32Array, part = p.a.ride_part as Uint8Array, b = g.getAttribute('position').array as Float32Array, m = g.getAttribute('normal').array as Float32Array, n = b.length / 3, C = 50, cells = new Map<number, number[]>(), key = (i: number, j: number, k: number) => (i + 128) * 65536 + (j + 128) * 256 + k + 128; for (let v = 0; v < part.length; v++) { const k = key(Math.floor(a[v * 3] * C), Math.floor(a[v * 3 + 1] * C), Math.floor(a[v * 3 + 2] * C)), l = cells.get(k); if (l) l.push(v); else cells.set(k, [v]); }
      const id = new Uint16Array(n * 4), w = new Float32Array(n * 4), far = new Uint8Array(n), back = turn(new THREE.Matrix4(), this.sa, this.sx, -13 * Math.PI / 180), P = new THREE.Vector3(), rigid = (q: number) => q === FRAME || q === WR || q === STAND; let best = 1e9, part0 = 0;
      const look = (fixed: boolean) => { const { x, y, z } = P, i = Math.floor(x * C), j = Math.floor(y * C), k = Math.floor(z * C); for (let u = i - 2; u <= i + 2; u++) for (let s = j - 2; s <= j + 2; s++) for (let t = k - 2; t <= k + 2; t++) for (const o of cells.get(key(u, s, t)) ?? []) if (rigid(part[o]) === fixed) { const d = (a[o * 3] - x) ** 2 + (a[o * 3 + 1] - y) ** 2 + (a[o * 3 + 2] - z) ** 2; if (d < best) { best = d; part0 = part[o]; } } };
      for (let v = 0; v < n; v++) { if (v % 64 === 63) await rest(); best = 1e9; part0 = 0; P.fromArray(b, v * 3); look(true); P.applyMatrix4(back); look(false); if (!rigid(part0)) { P.toArray(b, v * 3); P.fromArray(m, v * 3).transformDirection(back).toArray(m, v * 3); } far[v] = best > .03 ** 2 ? 1 : 0; id[v * 4] = far[v] ? STAND : part0; w[v * 4] = 1; }
      this.few = g; g.setAttribute('skinIndex', new THREE.BufferAttribute(id, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(w, 4));
    } this.body.geometry = on ? this.few! : this.fine; this.low = on; this.out = -1;
  }
  /** Where the bar is now: everything held in the hands moves with this. */
  get bar() { return this.bones.bones[STEER].matrixWorld; }
  set(q: Pose) {
    const b = this.bones.bones, F = b[FRAME].matrixWorld.makeTranslation(0, q.dy, 0), S = b[STEER].matrixWorld; turn(S, this.sa, this.sx, -q.steer); const W = b[WF].matrixWorld; turn(W, this.af, this.X, q.roll); W.premultiply(S); S.premultiply(F);
    turn(b[WR].matrixWorld, this.ar, this.X, q.roll); turn(b[LL].matrixWorld, this.lv.L.at, this.lv.L.axis, q.brake * .21).premultiply(S); turn(b[LR].matrixWorld, this.lv.R.at, this.lv.R.axis, -q.brake * .21).premultiply(S); turn(b[THUMB].matrixWorld, this.th.at, this.th.axis, q.gas * .3).premultiply(S); if (this.out !== q.stand || this.long !== q.leg) {      // about its hinge, and as long as it must be
      this.out = q.stand; this.long = q.leg; const m = this.swing, H = HINGE, k = q.leg / LONG * q.stand + 1 - q.stand - 1; if (this.low) m.makeScale(q.stand + 1e-4, q.stand + 1e-4, q.stand + 1e-4); else m.set(1 + k * IN.x * IN.x, k * IN.x * IN.y, k * IN.x * IN.z, 0, k * IN.y * IN.x, 1 + k * IN.y * IN.y, k * IN.y * IN.z, 0, k * IN.z * IN.x, k * IN.z * IN.y, 1 + k * IN.z * IN.z, 0, 0, 0, 0, 1).premultiply(this.t.makeRotationFromQuaternion(this.q.identity().slerp(SWING, q.stand)));
      const e = m.elements; e[12] = H.x - (e[0] * H.x + e[4] * H.y + e[8] * H.z); e[13] = H.y - (e[1] * H.x + e[5] * H.y + e[9] * H.z); e[14] = H.z - (e[2] * H.x + e[6] * H.y + e[10] * H.z);
    } b[STAND].matrixWorld.multiplyMatrices(F, this.swing); this.screen.place(S);
  }
}
