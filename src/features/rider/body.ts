/** The rider: gloves that hold the bar, arms and legs that follow (two-bone IK), a body under the eyes. Everything in the space of the scooter; at rest it is the riding pose, so bones say "from rest to now". */
import * as THREE from 'three/webgpu'; import type { Packed } from '../../core/pack'; import { fading, mesh, onlyShadow, painted, rig, skinned, surface, v3, type Maps } from './stuff';
const V = THREE.Vector3, M4 = THREE.Matrix4, Q4 = THREE.Quaternion; type Vec = THREE.Vector3; type Mat = THREE.Matrix4; type Quat = THREE.Quaternion;
const PELVIS = 0, CHEST = 1, HEAD = 2, CLAV = 3, UARM = 4, FARM = 5, HAND = 8, THUMB = 9, POINT = 12, MIDDLE = 15, THIGH = 18, SHIN = 19, FOOT = 20, SIDE = 18;
const sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const a = new V(), b = new V(), c = new V(), d = new V(), e = new V(), X = new V(1, 0, 0), Y = new V(0, 1, 0), Z = new V(0, 0, 1), S1 = new M4(), S2 = new M4(), q1 = new Q4(), q2 = new Q4(), q3 = new Q4(), q0 = new Q4();
/** Axes along p -> q with n to one side. */
function axes(out: Mat, p: Vec, q: Vec, n: Vec) { a.subVectors(q, p).normalize(); c.copy(n).addScaledVector(a, -n.dot(a)).normalize(); b.crossVectors(c, a); return out.makeBasis(a, b, c).setPosition(p); }
/** out = turn about a point. */
function about(out: Mat, q: Quat, p: Vec) { out.makeRotationFromQuaternion(q); a.copy(p).applyQuaternion(q); return out.setPosition(p.x - a.x, p.y - a.y, p.z - a.z); }
/** One bone between two joints: knows how it lay at rest, lays itself between two new points, stretching if it must. */
class Limb { private inv = new M4(); private q = new Q4(); private len: number; turn = new Q4(); constructor(p: Vec, q: Vec, n: Vec) { axes(this.inv, p, q, n); this.q.setFromRotationMatrix(this.inv).invert(); this.inv.invert(); this.len = p.distanceTo(q); }
  lay(out: Mat, p: Vec, q: Vec, n: Vec) { axes(S1, p, q, n); this.turn.setFromRotationMatrix(S1).multiply(this.q); out.copy(S1).multiply(S2.makeScale(p.distanceTo(q) / this.len, 1, 1)).multiply(this.inv); return out; } }
/** Knee or elbow between p and q on the side of the pole; n = the normal of the plane it bends in. */
function bend(out: Vec, n: Vec, p: Vec, q: Vec, l1: number, l2: number, pole: Vec) { d.subVectors(q, p); let L = d.length(); d.divideScalar(L); L = Math.min(L, (l1 + l2) * .9995); n.crossVectors(d, pole).normalize(); const t = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(l1 * l1 - t * t, 0)); e.crossVectors(n, d); return out.copy(p).addScaledVector(d, t).addScaledVector(e, h); }
interface Arm { sh: Vec; el: Vec; wr: Vec; pole: Vec; upper: Limb; fore: Limb; axis: Vec; joints: Vec[]; gas: Quat[] | null; brake: Quat[]; l1: number; l2: number } interface Leg { hip: Vec; kn: Vec; an: Vec; sole: Vec; pole: Vec; thigh: Limb; shin: Limb; l1: number; l2: number; yaw: number }
export interface Stance { /** Where the eyes are, if they are the camera; else null and the body stands by itself. */ eye: Vec | null; /** The camera, whoever holds it. */ cam: Vec; /** Where the eyes would be. A camera that flies in finds the body there. */ home: Vec; bar: Mat; dy: number; pitch: number; lean: number; steer: number; bounce: number; bump: number; brake: number; gas: number; kick: number; look: number; /** 0..1: looking down at the feet, the head goes forward over them. */ stoop: number; /** 0 hands on the bar .. 1 hanging down. */ off: number; /** 0 on the scooter .. 1 beside it on the ground, on that side (-1 left, 1 right). */ gone: number; side: number; dt: number }
export class Body {
  group = new THREE.Group(); bones = rig(39); eye: Vec; tris = 0; private m; private arms: Arm[]; private legs: Leg[]; private neck: Vec; private pelvis: Vec; private head!: THREE.SkinnedMesh; private there!: { value: number }; private phase = 0; /** Counts the pushes, for the sound of the shoe. */ steps = 0;
  private E = new V(); private n = new V(); private p = new V(); private r = new V(); private s = new V(); private qc = new Q4(); private qp = new Q4(); private lag = 0; private w = new V(); cast: THREE.SkinnedMesh;
  constructor(p: Packed, maps: { arms: Maps; cloth: Maps; jeans: Maps; shoes: Maps }, scene: THREE.Scene) {
    const J = this.m = p.meta.joints; this.eye = v3(J.eye); this.neck = v3(J.neck); this.pelvis = v3(J.pelvis);
    const n = new V(), quats = (o: any, k: string) => [1, 2, 3].map(i => new Q4().fromArray(o[k + i]));
    this.arms = ['L', 'R'].map(s => { const sh = v3(J['sh' + s]), el = v3(J['el' + s]), wr = v3(J['wr' + s]), pole = v3(J['pole' + s]); n.crossVectors(d.subVectors(wr, sh), pole).normalize(); const F = p.meta.fingers[s], P = p.meta.poses; return { sh, el, wr, pole, upper: new Limb(sh, el, n), fore: new Limb(el, wr, n), axis: wr.clone().sub(el).normalize(), joints: [...F.thumb, ...F.point, ...F.middle].map(v3), gas: P.gas?.[s] ? quats(P.gas[s], 'thumb') : null, brake: [...quats(P.brake[s], 'point'), ...quats(P.brake[s], 'middle')], l1: sh.distanceTo(el), l2: el.distanceTo(wr) }; });
    this.legs = ['L', 'R'].map(s => { const hip = v3(J['hip' + s]), kn = v3(J['kn' + s]), an = v3(J['an' + s]), pole = v3(J['knee' + s]); n.crossVectors(d.subVectors(an, hip), pole).normalize(); return { hip, kn, an, pole, sole: v3(J['sole' + s]), thigh: new Limb(hip, kn, n), shin: new Limb(kn, an, n), l1: hip.distanceTo(kn), l2: kn.distanceTo(an), yaw: J['yaw' + s] }; });
    const make = (name: string, m: THREE.Material, from = 0, to?: number) => { const o = skinned(mesh(p, name, from, to), m, this.bones); o.name = name; o.boundingSphere = new THREE.Sphere(new V(0, .9, 0), 1.35); o.frustumCulled = true; this.group.add(o); this.tris += o.geometry.index!.count / 3; return o; };
    make('arms', surface(maps.arms)); make('jacket', surface(maps.cloth)); make('jeans', surface(maps.jeans)); make('shoes', surface(maps.shoes)); const hs = painted(), cut = p.meta.head.split * 3; const hd = fading(); this.there = hd.there; this.head = make('head', hd.material, 0, cut); make('head', hs, cut).name = 'bag';
    const cast = make('shade', hs); this.tris -= cast.geometry.index!.count / 3; cast.name = 'shadow of the rider'; onlyShadow(cast, scene); this.cast = cast;      // in first person the head is where the camera is: not drawn, but its shadow is
  }
  pose(q: Stance) {
    const B = this.bones.bones, fp = !!q.eye, k = sm(0, 1, q.kick); if (fp) this.head.visible = false;
    // the body: hangs under the eyes, upright in the world rather than square to the deck
    if (q.eye) { this.E.copy(q.eye); this.E.z += .17 * q.stoop; } else { const t = -q.pitch * .8, h = this.eye.y - .16, z = this.eye.z + q.brake * .045 - q.gas * .03; this.E.set(-.02 * k, .16 + h * Math.cos(t) - z * Math.sin(t) + q.bounce - k * .06 - q.bump * .07 - q.brake * .02, h * Math.sin(t) + z * Math.cos(t)); this.E.lerp(q.home, sm(1.6, .15, q.cam.distanceTo(q.home)) * (1 - q.gone)); this.E.x += q.side * .30 * q.gone; this.E.y -= .10 * q.gone; }
    this.lag += (q.brake * .10 - q.gas * .05 - this.lag) * Math.min(1, q.dt * 6);
    q1.setFromAxisAngle(X, -q.pitch * .8 + (fp ? 0 : this.lag - .05 * k)); q2.setFromAxisAngle(Y, -q.steer * .28 - q.side * .35 * q.gone); this.qc.copy(q1).multiply(q2); q2.setFromAxisAngle(Z, q.lean * .35); this.qc.premultiply(q2);
    const chest = B[CHEST].matrixWorld; about(chest, this.qc, this.eye); chest.elements[12] += this.E.x - this.eye.x; chest.elements[13] += this.E.y - this.eye.y; chest.elements[14] += this.E.z - this.eye.z;
    q1.setFromAxisAngle(Y, fp ? 0 : -q.steer * .5 - q.look); q2.setFromAxisAngle(X, q.pitch * .3); about(S1, q1.multiply(q2), this.neck); B[HEAD].matrixWorld.multiplyMatrices(chest, S1); if (!fp) { const t = this.there.value = sm(.38, .85, this.n.copy(this.eye).applyMatrix4(B[HEAD].matrixWorld).distanceTo(q.cam)); this.head.visible = t > .01; }
    // feet first, then the hips where the legs allow them to be
    if (q.kick > .02) { const was = this.phase; this.phase += q.dt * 1.35; if (Math.floor(was) !== Math.floor(this.phase)) this.steps++; } else this.phase = .3;
    const hipShift = this.p.copy(this.pelvis).applyMatrix4(chest).sub(this.pelvis); hipShift.x = hipShift.x * (.7 + .3 * q.gone) - .035 * k; hipShift.z *= .72; hipShift.y = hipShift.y * .9 - .035 * k + (q.eye ? 0 : 0); this.qp.identity().slerp(this.qc, .5);
    const feet = this.legs; let low = 9;
    for (let i = 0; i < 2; i++) {
      const l = feet[i], F = B[FOOT + SIDE * i].matrixWorld, s = this.s.copy(l.sole); let yaw = 0, tip = 0; s.y += q.dy;
      if (i === 1 && k > .001) {      // the pushing foot: down beside the deck in front, back along the ground, up and forward again
        const f = this.phase - Math.floor(this.phase), on = f < .55, u = on ? f / .55 : (f - .55) / .45, w = u * u * (3 - 2 * u), z = on ? -.26 + .74 * u : .48 - .74 * w, up = on ? .004 + .05 * sm(.82, 1, u) : .054 * (1 - u) + .15 * Math.sin(Math.PI * u) ** 1.2; tip = on ? -.55 * sm(.6, 1, u) + .16 * sm(.18, 0, u) : -.55 * (1 - sm(0, .45, u)) + .16 * sm(.7, 1, u);
        const out = sm(0, .7, k), y0 = s.y; s.x += (.205 - s.x) * out; s.z += (z - s.z) * k; s.y = y0 + (up - y0) * k + .10 * Math.sin(Math.PI * k); yaw = -(l.yaw + .06) * k; tip *= k;
      }
      if (q.gone > .001) {      // off: the foot on that side goes down beside the deck, the other one follows
        const first = (i ? 1 : -1) === q.side, u = first ? sm(0, .75, q.gone) : sm(.45, 1.3, q.gone), w = Math.sin(Math.PI * u); s.x += (q.side * (first ? .44 : .25) - s.x) * u; s.z += ((first ? -.06 : .06) - s.z) * u; s.y += (.006 - s.y) * u + w * .07; yaw = -(l.yaw + q.side * .12) * u; tip = -.4 * w;
      }
      q1.setFromAxisAngle(Y, yaw); q2.setFromAxisAngle(X, tip); q1.multiply(q2); d.set(0, 0, tip < 0 ? -.105 : .10).applyQuaternion(q3.setFromAxisAngle(Y, l.yaw)); a.copy(l.sole).add(d); about(F, q1, b.copy(a)); F.elements[12] += s.x - l.sole.x; F.elements[13] += s.y - l.sole.y; F.elements[14] += s.z - l.sole.z;
      const an = this.r.copy(l.an).applyMatrix4(F), hx = an.x - l.hip.x - hipShift.x, hz = an.z - l.hip.z - hipShift.z, R = (l.l1 + l.l2) * .992; low = Math.min(low, an.y + Math.sqrt(Math.max(.05, R * R - hx * hx - hz * hz)) - l.hip.y);
    }
    if (hipShift.y > low) hipShift.y = low; const P = B[PELVIS].matrixWorld; about(P, this.qp, this.pelvis); P.elements[12] += hipShift.x; P.elements[13] += hipShift.y; P.elements[14] += hipShift.z;
    for (let i = 0; i < 2; i++) { const l = feet[i], hip = this.p.copy(l.hip).applyMatrix4(P), an = this.r.copy(l.an).applyMatrix4(B[FOOT + SIDE * i].matrixWorld); bend(this.s, this.n, hip, an, l.l1, l.l2, l.pole); l.thigh.lay(B[THIGH + SIDE * i].matrixWorld, hip, this.s, this.n); l.shin.lay(B[SHIN + SIDE * i].matrixWorld, this.s, an, this.n); }
    // arms: the hands belong to the bar, the shoulders to the chest
    for (let i = 0; i < 2; i++) {
      const A = this.arms[i], o = SIDE * i, H = B[HAND + o].matrixWorld.copy(q.bar), sh = this.p.copy(A.sh).applyMatrix4(chest), wr = this.r.copy(A.wr).applyMatrix4(H), near = (i ? 1 : -1) === q.side, h = q.off ? sm(near ? .12 : 0, near ? 1 : .85, q.off) : 0; if (h) { this.w.set(i ? .07 : -.07, -.50, -.06).applyQuaternion(this.qc).add(sh); this.w.y += .05 * Math.sin(Math.PI * h); wr.lerp(this.w, h); }
      const L = sh.distanceTo(wr), l1 = Math.max(A.l1, (L - A.l2) * 1.12); bend(this.s, this.n, sh, wr, l1, A.l2, A.pole); const U = B[UARM + o].matrixWorld, F = B[FARM + o].matrixWorld; A.upper.lay(U, sh, this.s, this.n); A.fore.lay(F, this.s, wr, this.n);
      q1.copy(this.qc).invert().multiply(A.upper.turn); about(S1, q2.identity().slerp(q1, .5), A.sh); B[CLAV + o].matrixWorld.multiplyMatrices(chest, S1);
      if (h) { q1.setFromRotationMatrix(H).slerp(A.fore.turn, sm(.1, 1, h)); about(H, q1, A.wr); H.elements[12] += wr.x - A.wr.x; H.elements[13] += wr.y - A.wr.y; H.elements[14] += wr.z - A.wr.z; }
      q1.setFromRotationMatrix(H); q2.copy(A.fore.turn).invert().multiply(q1); const tw = 2 * Math.atan2(q2.x * A.axis.x + q2.y * A.axis.y + q2.z * A.axis.z, q2.w), t = tw > Math.PI ? tw - 2 * Math.PI : tw < -Math.PI ? tw + 2 * Math.PI : tw;
      for (let j = 1; j < 3; j++) { about(S1, q1.setFromAxisAngle(A.axis, t * j / 2), A.el); B[FARM + j + o].matrixWorld.multiplyMatrices(F, S1); }
      for (let f = 0; f < 3; f++) { const w = h ? Math.min(1, h * 5) * (f ? 1 - .45 * h : 1) : f ? q.brake : q.gas, set = f ? A.brake : A.gas; for (let j = 0; j < 3; j++) { const at = f * 3 + j, up = j ? B[THUMB + o + at - 1].matrixWorld : H, out = B[THUMB + o + at].matrixWorld; if (!set || w < .001) { out.copy(up); continue; } about(S1, q1.copy(q0).slerp(set[f ? at - 3 : at], w), A.joints[at]); out.multiplyMatrices(up, S1); } }
    }
  }
}
