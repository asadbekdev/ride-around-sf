/** Into a seat and out of it again: the movement of a whole body along a list of contact points. No three.js scene in here, so that it can be measured without a browser (tools/people/getin.mjs).
 *  A `Move` is written in the axes of the vehicle (x to its left, y up, z ahead; metres, seconds, degrees; yaw 0 looks ahead, clockwise). Every line of it is a key; between two keys the body goes softly, over two equal ones it stays (a foot that stands, a hand that holds).
 *  The hips are led, chest and head turn by themselves, legs and arms reach their points with two bones each. What stands on the street is measured from the ground under it and upright with the world, what is inside goes with the vehicle. See docs/people.md. */
import { Matrix4, Quaternion, Vector3 } from 'three';
const { abs, asin, atan2, cos, hypot, max, min, sin, sqrt, PI } = Math, RAD = PI / 180, clamp = (v: number, a: number, b: number) => min(max(v, a), b), sm = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
type V = Vector3; type Q = Quaternion;
/** Where a hand is: hanging, on the thigh, at a point of the vehicle, or at one of its door. */ export type Grip = [number, 'hang' | 'lap'] | [number, 'at' | 'door', number, number, number];
export interface Move {
  /** Seconds in all; at `hold[0]` it waits until the door is open by `hold[1]`; from `open` on the hand opens it (without: it opens by itself). */ secs: number; hold?: number[]; open?: number;
  /** t, x, y, z, yaw, bow, roll of the hips; an 8th number 1: y is the height above the ground there. The first key is where he is: only its time counts. */ hips: number[][];
  /** t, yaw, bow, roll. */ chest: number[][]; head: number[][]; /** t, share: 1 upright with the world, 0 with the vehicle. */ up: number[][];
  /** t, x, y, z, yaw, tip of the ankles; a 7th number 1: on the ground there, y above it. */ left: number[][]; right: number[][]; lhand: Grip[]; rhand: Grip[];
}
/** What a vehicle says about its seat. */ export interface Berth { in: Move; out: Move }
/** Bones as player.ts has them, left ones 8 places before right ones; the joints of the figure standing at rest. */ export const N = 22; const PELVIS = 0, SPINE = 1, SPINE1 = 2, SPINE2 = 3, NECK = 4, HEAD = 5, CLAV = 6, UARM = 7, FARM = 8, HAND = 9, THIGH = 10, SHIN = 11, FOOT = 12, TOE = 13, SIDE = 8;
const half = [[.045, 1.366, -.025], [.17, 1.346, -.025], [.255, 1.067, -.01], [.271, .828, -.116], [.088, .891, 0], [.109, .493, -.016], [.117, .098, .015], [.151, .012, -.119]];
export const J: V[] = [[0, .891, 0], [0, .99, .001], [0, 1.116, -.001], [0, 1.242, -.01], [0, 1.406, -.03], [0, 1.471, -.045], ...half.map(j => [-j[0], j[1], j[2]]), ...half].map(j => new Vector3(...j as [number, number, number]));
/** Ankle above the sole; the eyes from the joint of the head. */ export const SOLE = .098; const EYE = new Vector3(0, .1, -.075), BALL = new Vector3(0, -SOLE, -.134);
const X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1), L1 = J[THIGH].distanceTo(J[SHIN]), L2 = J[SHIN].distanceTo(J[FOOT]), A1 = J[UARM].distanceTo(J[FARM]), A2 = J[FARM].distanceTo(J[HAND]);
const a1 = new Vector3(), a2 = new Vector3(), a3 = new Vector3(), a4 = new Vector3(), a5 = new Vector3(), a6 = new Vector3(), q1 = new Quaternion(), q2 = new Quaternion(), q3 = new Quaternion(), B = new Float64Array(8);
/** Yaw clockwise, bowing ahead, leaning to the right, in degrees. */ const turn = (out: Q, yaw: number, bow: number, roll: number) => out.setFromAxisAngle(Y, -yaw * RAD).multiply(q3.setFromAxisAngle(X, -bow * RAD)).multiply(q3.setFromAxisAngle(Z, -roll * RAD));
/** Values at a time between keys: through every key, never beyond it, at rest where it turns back or stays. */
export class Line {
  private m: number[][] = [];
  constructor(public k: number[][]) { this.fit(); }
  fit() { const k = this.k, n = k.length, w = k[0].length; this.m = k.map(r => new Array(r.length).fill(0)); for (let i = 1; i < n - 1; i++) for (let c = 1; c < w; c++) { const h0 = k[i][0] - k[i - 1][0], h1 = k[i + 1][0] - k[i][0], d0 = (k[i][c] - k[i - 1][c]) / h0, d1 = (k[i + 1][c] - k[i][c]) / h1; if (d0 * d1 <= 0) continue; const w0 = 2 * h1 + h0, w1 = h1 + 2 * h0; this.m[i][c] = (w0 + w1) / (w0 / d0 + w1 / d1); } return this; }
  at(t: number) { const k = this.k, n = k.length, w = k[0].length; let i = 0; if (n < 2 || t <= k[0][0]) i = 0; else if (t >= k[n - 1][0]) { for (let c = 1; c < w; c++) B[c - 1] = k[n - 1][c]; return B; } while (i < n - 2 && t > k[i + 1][0]) i++; if (n < 2 || t <= k[0][0]) { for (let c = 1; c < w; c++) B[c - 1] = k[0][c]; return B; }
    const a = k[i], b = k[i + 1], h = b[0] - a[0], u = (t - a[0]) / h, v = u * u, x = v * u; for (let c = 1; c < w; c++) B[c - 1] = a[c] * (2 * x - 3 * v + 1) + this.m[i][c] * h * (x - 2 * v + u) + b[c] * (3 * v - 2 * x) + this.m[i + 1][c] * h * (x - v); return B; }
  /** Does it stay as it is around this moment? */ rests(t: number) { const k = this.k; for (let i = 0; i < k.length; i++) { const a = k[i], b = k[i + 1]; if (b && (t < a[0] || t > b[0])) continue; if (!b) return true; return abs(a[1] - b[1]) + abs(a[2] - b[2]) + abs(a[3] - b[3]) < 1e-4; } return true; }
}
/** What it has to know about the world around the vehicle. */
export interface Place { /** The vehicle's own place and turn (its axes: x left, y up, z ahead). */ x: number; y: number; z: number; q: { x: number; y: number; z: number; w: number }; ground(x: number, z: number): number; /** A point of the closed door, where it is when the door is open that far. */ door(p: V, open: number): V; }
/** One passenger. In its own space the body looks to -z, x to the right: the vehicle's axes turned half round. */
export class Getin {
  t = 0; secs = 0; /** 'in', 'out', or 'sit' once he is in. */ way: 'in' | 'out' | 'sit' = 'sit'; done = false; open = 1; /** Counts up with every start: the figure then takes over from where it is. */ starts = 0; /** Nobody has told where the feet are. */ fresh = true;
  /** All bones, turns and joints; eyes. */ R = Array.from({ length: N }, () => new Quaternion()); P = Array.from({ length: N }, () => new Vector3()); eye = new Vector3(); /** Hands: how much they hold on to something, and how far they are from it. */ grip = [0, 0]; short = [0, 0]; /** How far each heel had to come up, radians. */ heel = [0, 0];
  /** Looks there, against the vehicle: yaw clockwise and up, radians; weight; swaying, ahead and to the right, radians. */ look = { yaw: 0, pitch: 0, w: 0 }; sway = { x: 0, z: 0 }; breath = 0;
  private m!: Move; private hips!: Line; private chest!: Line; private head!: Line; private free!: Line; private feet!: [Line, Line]; private hands!: [Grip[], Grip[]]; private level = new Quaternion(); private up = new Vector3(); private s = .0; private hip = new Vector3(); private foot = [new Vector3(), new Vector3()]; private sole = [new Quaternion(), new Quaternion()]; private tilt = [new Quaternion(), new Quaternion()]; private g = [0, 0];
  /** What is left of the pose he came in with: turns of all bones and the hips, dying away. */ private rest = Array.from({ length: N }, () => new Quaternion()); private restH = new Vector3(); private k = 0;
  constructor(public berth: Berth, public place: Place) {}
  /** Goes on from this pose (turns and hips in the body's space) instead of jumping into its own. */
  take(R: Q[], hip: V) { this.k = 0; this.solve(); for (let b = 0; b < N; b++) { this.rest[b].copy(R[b]).multiply(q1.copy(this.R[b]).invert()); if (this.rest[b].w < 0) this.rest[b].set(-this.rest[b].x, -this.rest[b].y, -this.rest[b].z, -this.rest[b].w); } this.restH.copy(hip).sub(this.hip); this.k = 1; }
  private soft(b: number) { if (this.k > 0) this.R[b].premultiply(q1.identity().slerp(this.rest[b], this.k * this.k * (3 - 2 * this.k))); }
  /** From the vehicle's axes into the body's. */ static in(v: V, x: number, y: number, z: number) { return v.set(-x, y, -z); }
  /** A point of the body's space in the world, and back. */
  out(v: V) { const p = this.place; v.set(-v.x, v.y, -v.z).applyQuaternion(q1.set(p.q.x, p.q.y, p.q.z, p.q.w)); return v.set(v.x + p.x, v.y + p.y, v.z + p.z); }
  back(v: V) { const p = this.place; v.set(v.x - p.x, v.y - p.y, v.z - p.z).applyQuaternion(q1.set(-p.q.x, -p.q.y, -p.q.z, p.q.w)); return v.set(-v.x, v.y, -v.z); }
  /** Turn of the body's space in the world. */ world(out: Q) { const q = this.place.q; return out.set(q.x, q.y, q.z, q.w).multiply(q3.set(0, 1, 0, 0)); }
  /** Height of the ground at a place given in the vehicle's axes, in those axes; leaves the lean of the ground there in `tilt`. */
  private earth(x: number, z: number, tilt?: Q) { const at = (u: number, v: number) => { let h = 0; for (let k = 0; k < 2; k++) { this.out(a1.set(-u, h, -v)); a1.y = this.place.ground(a1.x, a1.z); h = this.back(a1).y; } return h; }, y = at(x, z); if (tilt) { const e = .1, flat = (d: number) => abs(d) > .05 ? 0 : d  /* a kerb, no slope: the car lies on that already */, dx = flat(at(x + e, z) - at(x - e, z)) / (2 * e), dz = flat(at(x, z + e) - at(x, z - e)) / (2 * e); tilt.setFromUnitVectors(Y, a2.set(dx, 1, dz).normalize()); } return y; }
  /** Begins to get in or out. x, z, yaw: where he stands, or is to stand at the end, in the vehicle's axes, degrees; without: as the move has it. */
  start(way: 'in' | 'out', at?: { x: number; z: number; yaw?: number }) {
    const m = this.m = this.berth[way], last = way === 'out' ? this.berth.in : null; this.way = way; this.t = this.pace = 0; this.done = false; this.secs = m.secs; this.starts++; this.fresh = way === 'in'; const end = <T extends any[]>(l: T[]) => l[l.length - 1]; this.world(q2); this.up.set(0, 1, 0).applyQuaternion(q2.invert()); this.level.setFromUnitVectors(Y, this.up);
    // where the first or the last step is not where the list has it, the steps in the street move along
    const f0 = way === 'in' ? m.hips[0] : end(m.hips), lean = Getin.lean(this.place.q), dx = at ? at.x - f0[1] - lean.x : 0, dz = at ? at.z - f0[3] - lean.z : 0, T = way === 'in' ? .55 : m.secs, share = (t: number) => way === 'in' ? 1 - sm(0, T, t) : sm(m.secs * .45, m.secs, t);
    const hips = m.hips.map(r => { const k = r[7] ? share(r[0]) : 0, g = r[7] ? 1 : 0, x = r[1] + dx * k + lean.x * g, z = r[3] + dz * k + lean.z * g; if (!r[7]) return r.slice(0, 7); a3.copy(this.up).multiplyScalar(r[2]); return [r[0], x - a3.x, this.earth(x, z) + a3.y, z - a3.z, r[4], r[5], r[6]]; }), feet = ([m.left, m.right] as number[][][]).map((l, i) => l.map(r => { if (!r[6]) return r.slice(0, 6); const k = share(r[0]), x = r[1] + dx * k + lean.x, z = r[3] + dz * k + lean.z; return [r[0], x, this.earth(x, z, this.tilt[i]) + SOLE + r[2], z, r[4], r[5]]; }));
    if (last) { hips.unshift([0, ...end(last.hips).slice(1, 7)]); feet[0].unshift([0, ...end(last.left).slice(1, 6)]); feet[1].unshift([0, ...end(last.right).slice(1, 6)]); } if (at?.yaw !== undefined && way === 'in') hips[0][4] = at.yaw;
    this.hips = new Line(hips); this.feet = [new Line(feet[0]), new Line(feet[1])]; const c = m.chest.map(r => [...r]), h = m.head.map(r => [...r]); if (last) { c.unshift([0, ...end(last.chest).slice(1)]); h.unshift([0, ...end(last.head).slice(1)]); } else if (at?.yaw !== undefined) c[0][1] = h[0][1] = at.yaw; this.chest = new Line(c); this.head = new Line(h); this.free = new Line(m.up); this.hands = last ? [[[0, 'lap'], ...m.lhand], [[0, 'lap'], ...m.rhand]] : [m.lhand, m.rhand];
  }
  /** Where the feet really are (the body's space, ankles) before the first step. */
  from(i: number, p: V, yaw: number) { this.fresh = false; const k = this.feet[i].k, f = k[0].slice(); k[0][1] = -p.x; k[0][2] = p.y; k[0][3] = -p.z; k[0][4] = yaw / RAD; k[0][5] = 0; for (let j = 1; j < k.length && abs(f[1] - k[j][1]) + abs(f[3] - k[j][3]) < 1e-6; j++) for (let c = 1; c < 6; c++) k[j][c] = k[0][c]; this.feet[i].fit(); }
  /** Which way the head looks (after `trunk`): clockwise against the vehicle, and up. */ gaze(out: { yaw: number; pitch: number }) { a1.set(0, 0, -1).applyQuaternion(this.R[HEAD]); out.yaw = atan2(a1.x, -a1.z); out.pitch = asin(clamp(a1.y, -1, 1)); return out; }
  /** On a hill the car leans and he does not: how far he then stands from where the lists have him, so that hips and head come to the door as in the flat. */ static lean(q: { x: number; y: number; z: number; w: number }) { const x = 2 * (q.x * q.y + q.w * q.z), y = 1 - 2 * (q.x * q.x + q.z * q.z), z = 2 * (q.y * q.z - q.w * q.x); return { x: -x / y * LEAN, z: -z / y * LEAN }; }
  /** Where he stood at the first key of a way, or stands at the last: x, z, yaw. */ static end(m: Move, first: boolean) { const k = first ? m.hips[0] : m.hips[m.hips.length - 1]; return { x: k[1], z: k[3], yaw: k[4] }; }
  /** Sits there at once. */ sit() { if (this.way !== 'in') this.start('in'); this.t = this.secs; this.way = 'sit'; this.done = true; }
  private pace = 0; step(dt: number, open: number) { this.open = open; this.k = max(0, this.k - dt / .5); if (this.way === 'sit') return; const h = this.m.hold, waits = !!h && this.t <= h[0] && open < h[1]; /* he slows down before he stops, and gets going softly */ this.pace += ((waits ? clamp((h![0] - this.t) / .3, 0, 1) : 1) - this.pace) * min(1, dt * 12); this.t = min(waits ? h![0] : this.secs, this.t + dt * this.pace); if (this.t >= this.secs) { this.done = true; if (this.way === 'in') this.way = 'sit'; } }
  /** Sill or street: does this foot stand? */ stands(i: number) { return this.feet[i].rests(this.t); }
  /** Hips, back and head only: enough for the camera. */
  trunk() {
    const { R, P, t } = this, w = this.free.at(t)[0], lean = q2.copy(q1.identity()).slerp(this.level, w), k = this.way === 'sit' ? 1 : 0; let b = this.hips.at(t); this.hip.set(-b[0], b[1], -b[2]); turn(R[PELVIS], b[3], b[4], b[5]).premultiply(lean); b = this.chest.at(t); const br = k * sin(this.breath * 1.55) * .9; turn(R[SPINE2], b[0], b[1] - br * .6 + this.sway.x / RAD, b[2] + this.sway.z / RAD).premultiply(lean); b = this.head.at(t);
    const l = this.look, y = b[0] + (l.yaw / RAD - b[0]) * l.w, p = b[1] + (-l.pitch / RAD - b[1]) * l.w; turn(R[HEAD], y, p, b[2] + this.sway.z / RAD * .5).premultiply(lean); R[SPINE].copy(R[PELVIS]).slerp(R[SPINE2], .3); R[SPINE1].copy(R[PELVIS]).slerp(R[SPINE2], .68); R[NECK].copy(R[SPINE2]).slerp(R[HEAD], .5);
    if (this.k > 0) { this.hip.addScaledVector(this.restH, this.k * this.k * (3 - 2 * this.k)); for (let q = PELVIS; q <= HEAD; q++) this.soft(q); } P[PELVIS].copy(this.hip); for (let q = SPINE; q <= HEAD; q++) P[q].copy(J[q]).sub(J[q - 1]).applyQuaternion(R[q - 1]).add(P[q - 1]); this.eye.copy(EYE).applyQuaternion(R[HEAD]).add(P[HEAD]);
  }
  /** Everything. */
  solve() { this.trunk(); this.limbs(); }
  limbs() { const { R, P, t } = this; for (const s of [0, SIDE]) { R[CLAV + s].copy(R[SPINE2]); P[CLAV + s].copy(J[CLAV + s]).sub(J[SPINE2]).applyQuaternion(R[SPINE2]).add(P[SPINE2]); P[UARM + s].copy(J[UARM + s]).sub(J[SPINE2]).applyQuaternion(R[SPINE2]).add(P[SPINE2]); P[THIGH + s].copy(J[THIGH + s]).sub(J[PELVIS]).applyQuaternion(R[PELVIS]).add(P[PELVIS]); }
    for (let i = 0; i < 2; i++) { const b = this.feet[i].at(t), s = i * SIDE; const F = this.foot[i].set(-b[0], b[1], -b[2]), S = turn(this.sole[i], b[3], b[4], 0).premultiply(q2.identity().slerp(this.tilt[i], this.free.at(t)[0]));
      // the leg behind is too short: the heel comes up, the ball stays
      const hip = P[THIGH + s], most = (L1 + L2) * .985; this.heel[i] = 0; for (let k = 0; k < 12 && F.distanceTo(hip) > most; k++) { this.heel[i] += .07; a4.copy(BALL).applyQuaternion(S).add(F); S.multiply(q2.setFromAxisAngle(X, -.07)); F.copy(BALL).applyQuaternion(S).negate().add(a4); }
      this.leg(i, s); } for (let i = 0; i < 2; i++) this.arm(i, i * SIDE); }
  private leg(i: number, s: number) {
    const { R, P } = this, hip = P[THIGH + s], v = a1.subVectors(this.foot[i], hip), l = clamp(v.length(), .22, (L1 + L2) * .9985); v.normalize(); const t = (L1 * L1 - L2 * L2 + l * l) / (2 * l), h = sqrt(max(0, L1 * L1 - t * t)), side = i ? 1 : -1;
    // the knee goes where hips and toes point, a little outwards, and up when the thigh lies
    const pole = a2.set(side * .16, .55, -1).applyQuaternion(R[PELVIS]).multiplyScalar(.6).add(a3.set(0, .3, -1).applyQuaternion(this.sole[i]).multiplyScalar(.4)); pole.addScaledVector(v, -pole.dot(v)).normalize(); const n = a3.crossVectors(v, pole), K = P[SHIN + s].copy(hip).addScaledVector(v, t).addScaledVector(pole, h), F = P[FOOT + s].copy(hip).addScaledVector(v, l);
    bone(R[THIGH + s], a4.subVectors(K, hip), n, J[THIGH + s], J[SHIN + s]); bone(R[SHIN + s], a4.subVectors(F, K), n, J[SHIN + s], J[FOOT + s]); R[FOOT + s].copy(this.sole[i]); R[TOE + s].copy(this.sole[i]); P[TOE + s].copy(J[TOE + s]).sub(J[FOOT + s]).applyQuaternion(this.sole[i]).add(F);
  }
  /** Wrist for one kind of grip; says how much it holds. */
  private wrist(out: V, g: Grip, i: number, s: number) {
    const { R, P } = this, side = i ? 1 : -1; if (g[1] === 'hang') { out.set(side * .105, -.49, -.12).applyQuaternion(q2.copy(R[SPINE2]).slerp(this.level, .5 * this.free.at(this.t)[0])).add(P[UARM + s]); return 0; }
    if (g[1] === 'lap') { const h = P[THIGH + s], k = P[SHIN + s]; out.copy(h).lerp(k, .66); a5.subVectors(k, h).normalize(); a6.set(0, 1, 0).addScaledVector(a5, -a5.y).normalize(); out.addScaledVector(a6, .115); a6.set(-side, 0, 0).applyQuaternion(R[PELVIS]); out.addScaledVector(a6, .015); return 0; }
    Getin.in(out, g[2]!, g[3]!, g[4]!); if (g[1] === 'door') { a5.set(g[2]!, g[3]!, g[4]!); const d = this.place.door(a5, this.open); Getin.in(out, d.x, d.y, d.z); } return 1;
  }
  private arm(i: number, s: number) {
    const { R, P } = this, l = this.hands[i], t = this.t, side = i ? 1 : -1; let k = 0; while (k < l.length - 2 && t > l[k + 1][0]) k++; const A = l[k], C = l[min(k + 1, l.length - 1)], u = C === A ? 1 : sm(A[0], C[0], t), w = WR; let hold = this.wrist(w, A, i, s) * (1 - u); hold += this.wrist(a4, C, i, s) * u; w.lerp(a4, u); const lap = (A[1] === 'lap' ? 1 - u : 0) + (C[1] === 'lap' ? u : 0); this.grip[i] = hold;
    // it is the palm that gets there, not the wrist
    const S = P[UARM + s], E = P[FARM + s], H = P[HAND + s], v = a1; let d = 0; for (let n = hold > .01 ? 0 : 2; n < 3; n++) {
      v.subVectors(w, S); const f = clamp(v.length(), .12, (A1 + A2) * .995); d = v.length() - f; v.normalize(); const q = (A1 * A1 - A2 * A2 + f * f) / (2 * f), h = sqrt(max(0, A1 * A1 - q * q)), pole = a2.set(side * .5, -1, .55).applyQuaternion(R[SPINE2]); pole.addScaledVector(v, -pole.dot(v)).normalize(); E.copy(S).addScaledVector(v, q).addScaledVector(pole, h); H.copy(S).addScaledVector(v, f); if (n === 0) PT.copy(w); if (n < 2 && hold > .01) { a5.subVectors(PT, E).normalize(); w.copy(PT).addScaledVector(a5, -PALMS * hold); }
    } this.short[i] = hold > .5 ? d : 0;
    swing(R[UARM + s], R[SPINE2], J[UARM + s], J[FARM + s], a3.subVectors(E, S)); swing(R[FARM + s], R[UARM + s], J[FARM + s], J[HAND + s], a3.subVectors(H, E)); R[HAND + s].copy(R[FARM + s]);
    if (this.k > 0) { this.soft(UARM + s); this.soft(FARM + s); P[FARM + s].copy(J[FARM + s]).sub(J[UARM + s]).applyQuaternion(R[UARM + s]).add(S); P[HAND + s].copy(J[HAND + s]).sub(J[FARM + s]).applyQuaternion(R[FARM + s]).add(P[FARM + s]); this.soft(HAND + s); }
    if (lap > 0) { const e = a3.subVectors(P[SHIN + s], P[THIGH + s]).normalize(); a4.set(-side * .22, 0, 0).applyQuaternion(R[PELVIS]).add(e).normalize(); a5.set(0, -1, 0).addScaledVector(a4, a4.y).normalize(); palm(q1, a4, a5, i); R[HAND + s].slerp(q1, lap); }
  }
}
/** Metres above the ground that keep their place on a hill. */ const LEAN = 1.05; /** Palm from the wrist. */ const PALMS = .085, PT = new Vector3(); const WR = new Vector3(), F1 = new Vector3(), F2 = new Vector3(), F3 = new Vector3(), qa = new Quaternion(), qb = new Quaternion(), PALM: Q[] = [];
const FM = new Matrix4();
function frame(out: Q, d: V, n: V) { F1.copy(d).normalize(); F3.copy(n).addScaledVector(F1, -n.dot(F1)).normalize(); F2.crossVectors(F3, F1); return out.setFromRotationMatrix(FM.makeBasis(F1, F2, F3)); }
/** The turn of a leg bone that lies along d and bends about n. */ function bone(out: Q, d: V, n: V, a: V, b: V) { frame(out, d, n); return out.multiply(frame(qa, a6.subVectors(b, a), X).invert()); }
/** The turn of an arm bone: as its parent, and then the short way to d. */ function swing(out: Q, parent: Q, a: V, b: V, d: V) { a6.subVectors(b, a).applyQuaternion(parent).normalize(); return out.setFromUnitVectors(a6, d.normalize()).multiply(parent); }
/** The turn of a hand whose fingers point along d and whose palm looks along n. At rest the fingers hang and the palms look to the thighs. */
function palm(out: Q, d: V, n: V, i: number) { PALM[i] ??= frame(new Quaternion(), new Vector3((i ? 1 : -1) * -.012, -.11, -.08), new Vector3(i ? -1 : 1, 0, 0)).invert(); return frame(out, d, n).multiply(PALM[i]); }
