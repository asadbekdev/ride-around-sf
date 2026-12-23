/** The player off the scooter: one figure of its own, not of the crowd. Wears what the rider wears (tools/people/player_fit.py) and goes the way `ctx.foot` goes.
 *  A picture is made in five steps: a pose out of the recordings; soft joints between two kinds of movement; feet that stay where they are put; hips and lean; bones. See docs/people.md. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import type { Foot } from '../../core/foot'; import { loadPacked, type Packed } from '../../core/pack'; import { WATER } from '../../core/tile'; import { maps, mesh, onlyShadow, painted, rig, skinned, surface } from '../rider/stuff'; import { Handy } from './iphone'; import type { Getin } from './getin';
const { uniform, interleavedGradientNoise, screenCoordinate, attribute } = TSL as any, V = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4; type Vec = THREE.Vector3; type Quat = THREE.Quaternion;
const { abs, atan2, cos, exp, hypot, max, min, sin, sqrt, PI } = Math, clamp = (v: number, a: number, b: number) => min(max(v, a), b), wrap = (a: number) => atan2(sin(a), cos(a)), sm = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, near = (k: number, dt: number) => 1 - exp(-k * dt);
const X = new V(1, 0, 0), Y = new V(0, 1, 0), AHEAD = new V(0, 0, -1), ONE = new Q();
/** The moving bones, as tools/people/player.py lists them; left ones are followed 8 places on by right ones. */ const N = 22, PELVIS = 0, SPINE = 1, SPINE1 = 2, SPINE2 = 3, NECK = 4, HEAD = 5, CLAV = 6, UARM = 7, FARM = 8, HAND = 9, THIGH = 10, SHIN = 11, FOOT = 12, TOE = 13, SIDE = 8; const other = (b: number) => b < CLAV ? b : b < CLAV + SIDE ? b + SIDE : b - SIDE;
/** Speeds at which the walks and runs are what they were recorded as. */ const GAITS: [number, string][] = [[1, 'slow'], [1.45, 'walk'], [1.95, 'brisk'], [2.5, 'jog'], [3.2, 'run'], [5.3, 'sprint']];
/** Take-off speed of core/foot.ts. */ const UP = 3.63; /** Heel and ball below the ankle (at rest); the ankle above the sole. */ const HEEL = new V(0, -.098, .062), BALL = new V(0, 0, 0), SOLE = .098;
/** Length of two steps at a speed, as core/foot.ts counts them. */ const stride = (v: number) => 2 * (v < 1.8 ? .42 + .215 * v : .807 + (v - 1.8) * .28);
/** Metres it takes to stand still, as core/foot.ts brakes. */ const left = (v: number) => v < .93 ? v / 14 : .066 + (v * v - .86) / 26;
interface Clip { at: number; n: number; dur: number; stride: number; joins: number }
/** Turns of all bones against their parents, and where the hips are; a mixture of recordings. */
class Pose { q = new Float64Array(N * 4); h = new Float64Array(3); w = 0; /** Which feet stand on the ground: more than half says yes. */ down = [0, 0];
  clear() { this.q.fill(0); this.h.fill(0); this.w = this.down[0] = this.down[1] = 0; return this; }
  done() { const q = this.q; for (let i = 0; i < N * 4; i += 4) { const l = 1 / (hypot(q[i], q[i + 1], q[i + 2], q[i + 3]) || 1); q[i] *= l; q[i + 1] *= l; q[i + 2] *= l; q[i + 3] *= l; } const k = 1 / (this.w || 1); for (let i = 0; i < 3; i++) this.h[i] *= k; this.down[0] *= k; this.down[1] *= k; this.w = 1; return this; } }
/** One foot. */
class Sole { /** Ankle and foot as the recording has them, in the space of the body; as they are drawn, in the world. */ a = new V(); r = new Q(); w = new V(); rot = new Q(); /** Shift (world) and turn that keep it where it stands. */ ex = 0; ez = 0; ey = 0; /** What is left of them while it is in the air: at the start; how far along; seconds. A step by itself (`steps`) goes from one place of the map to another. */ x0 = 0; z0 = 0; y0 = 0; fx = 0; fz = 0; gx = 0; gz = 0; u = 1; T = .2; arc = 0; stands = false; steps = false;
  /** Heel and ball last time, on the map. */ hx = 0; hz = 0; bx = 0; bz = 0; yaw = 0; /** Ground under it, against the ground under the body. */ dy = 0; tilt = new Q(); /** On the way to a deck: place it left, place it goes to. */ from = new V(); fromR = new Q(); }
export class Player {
  group = new THREE.Group(); tris = 0; ready = false; /** For tests: how far planted feet slid, in metres; the state it is in. */ slid = 0; state = ''; phase = 0;
  private bones!: THREE.Skeleton; private turns!: Int16Array; private hips!: Int16Array; private way!: Int16Array; private down!: Uint8Array; private clips!: Record<string, Clip>; private poses!: Record<string, number>; private J: Vec[] = []; private parent: number[] = []; private id: Record<string, number> = {}; private fist: Quat[][] = [[], []];
  private there = uniform(1); private seen: THREE.Object3D[] = []; private rider: any = null;
  /** The pose of this moment: against the parent, in the space of the body, joints. */ private pose = new Pose(); private mix = new Pose(); private L = Array.from({ length: N }, () => new Q()); private R = Array.from({ length: N }, () => new Q()); private P = Array.from({ length: N }, () => new V()); private hip = new V();
  /** Joints that go over softly from one movement to the next: what is left of the old one (as a turn vector) and how fast that changes. */ private o = new Float64Array(N * 3 + 3); private d = new Float64Array(N * 3 + 3); private was = Array.from({ length: N }, () => new Q()); private wasH = new V(); private speed = new Float64Array(N * 3 + 3); private soft = 12;
  private feet = [new Sole(), new Sole()]; private restU: Quat[] = []; private restF: Quat[] = []; private l1 = 0; private l2 = 0; private drop = 0;
  private live = false; private t = 0; private x = 0; private y = 0; private z = 0; private yaw = 0; private v = 0; private fast = 0; private s = 9; private flip = false; private col = 0; private clip = ''; private next = 6; private idle = 0; private wind = 0; private curl = .3; private hard = 0; private landed = 9; private side = false; private leanX = 0; private leanZ = 0; private turn = 0; private lookY = 0; private lookP = 0; private care = 0; private bagY = 0; private bagV = 0; private bagW = 0; private seed = 7; private lift = 0;
  constructor(private ctx: Ctx) { this.group.name = 'player'; this.group.visible = false; ctx.on('landed', (e: any) => { this.hard = e.hard; this.landed = 0; }); }
  async load(base: string) {
    const p = await loadPacked(base + 'player.bin'); this.build(p, await this.clothes());
  }
  /** The rider's own pictures, not a second copy; loaded here only when there is no rider (?only=people). */
  private async clothes() {
    const q = this.ctx.params, only = q.get('only')?.split(','), skip = q.get('skip')?.split(',') ?? [];
    if ((!only || only.includes('rider')) && !skip.includes('rider')) { const f: any = (await import('../rider/index')).feature; for (let k = 0; k < 1200 && !f.body; k++) await new Promise(r => setTimeout(r, 50)); if (f.body) { this.rider = f; const m = (n: string) => { const s = f.body.group.children.find((c: any) => c.name === n).material; return { map: s.map, orm: s.roughnessMap, nor: s.normalMap }; }; return [m('arms'), m('jacket'), m('jeans'), m('shoes')]; } }
    return Promise.all(['arms', 'jacket', 'jeans', 'shoes'].map(maps));
  }
  private build(p: Packed, cloth: Awaited<ReturnType<typeof maps>>[]) {
    const m = p.meta, a = p.a as any; this.turns = a.turns; this.hips = a.hips; this.way = a.way; this.down = a.down; this.clips = m.clips; this.poses = Object.fromEntries((m.clips.poses.names as string[]).map((n, i) => [n, m.clips.poses.at + i])); this.parent = m.parent; m.bones.forEach((b: string, i: number) => { this.id[b] = i; this.J.push(new V().fromArray(m.joints[b])); });
    const names = ['thumb', 'point', 'middle', 'ring', 'pink']; ['L', 'R'].forEach((s, i) => { for (const f of names) for (let k = 1; k < 4; k++) this.fist[i].push(new Q().fromArray(m.fist[s][f + k])); const h = this.J[THIGH + i * SIDE], k = this.J[SHIN + i * SIDE], f = this.J[FOOT + i * SIDE]; this.restU.push(frame(new Q(), t1.subVectors(k, h), X).invert()); this.restF.push(frame(new Q(), t1.subVectors(f, k), X).invert()); this.l1 = h.distanceTo(k); this.l2 = k.distanceTo(f); });
    BALL.copy(this.J[TOE]).sub(this.J[FOOT]); BALL.x = 0; BALL.y = -SOLE; this.bones = rig(m.bones.length); for (const n of ['arms', 'jacket', 'jeans', 'shoes', 'head', 'shade']) a[n + '_nor'] = Int16Array.from(a[n + '_nor'], (x: number) => x * 258);
    const fade = (s: any) => { s.maskNode = interleavedGradientNoise(screenCoordinate.xy).lessThan(this.there); return s; }, make = (n: string, s: THREE.Material) => { const o = skinned(mesh(p, n), s, this.bones); o.name = `player ${n}`; o.boundingSphere = new THREE.Sphere(new V(0, .9, 0), 1.6); o.frustumCulled = true; this.group.add(o); return o; };
    ['arms', 'jacket', 'jeans', 'shoes'].forEach((n, i) => { const s = surface(cloth[i]); if (n === 'jacket') s.side = THREE.DoubleSide;  /* a collar has two sides */ this.seen.push(make(n, fade(s))); }); const skin = painted() as any, k = attribute('paint', 'vec4').clamp(0, 1), dim = attribute('shade', 'float').clamp(0, 1); skin.colorNode = k.rgb.mul(k.rgb).mul(dim.mul(.4).add(.6)); skin.roughnessNode = k.a.max(.2); skin.aoNode = dim;  /* on the edge of a sliver the card guesses beyond black and white: sparks along the helmet */ this.seen.push(make('head', fade(skin))); this.tris = this.seen.reduce((s, o: any) => s + o.geometry.index.count / 3, 0); onlyShadow(make('shade', painted()), this.ctx.scene); this.pose.clear(); this.add(this.pose, this.clips.stand.at, 1); this.pose.done(); this.ready = true;
  }
  // ---- recordings
  private add(out: Pose, col: number, w: number, flip = false) { if (w <= 1e-4) return; const i = Math.floor(col), f = col - i; this.one(out, i, w * (1 - f), flip); if (f > 1e-3) this.one(out, i + 1, w * f, flip); }
  private one(out: Pose, c: number, w: number, flip: boolean) {
    if (w <= 0) return; const t = this.turns, q = out.q, h = this.hips, m = flip ? -1 : 1; for (let b = 0; b < N; b++) { const k = (c * N + (flip ? other(b) : b)) * 3, x = t[k] / 32767, y = t[k + 1] / 32767 * m, z = t[k + 2] / 32767 * m, u = sqrt(max(0, 1 - x * x - y * y - z * z)), i = b * 4, s = q[i] * x + q[i + 1] * y + q[i + 2] * z + q[i + 3] * u < 0 ? -w : w; q[i] += x * s; q[i + 1] += y * s; q[i + 2] += z * s; q[i + 3] += u * s; }
    out.h[0] += h[c * 3] / 16000 * m * w; out.h[1] += h[c * 3 + 1] / 16000 * w; out.h[2] += h[c * 3 + 2] / 16000 * w; const d = this.down[c]; out.down[flip ? 1 : 0] += (d & 1) * w; out.down[flip ? 0 : 1] += (d >> 1 & 1) * w; out.w += w;
  }
  /** Lays a finished pose over another one; for the legs a share of their own. */
  private over(out: Pose, p: Pose, w: number, legs = w) { if (w <= 0 && legs <= 0) return; for (let b = 0; b < N; b++) this.lay(out, p, b, b === PELVIS || b >= THIGH && (b - THIGH) % SIDE < 4 ? legs : w); for (let j = 0; j < 3; j++) out.h[j] += (p.h[j] - out.h[j]) * legs; }
  private lay(out: Pose, p: Pose, b: number, k: number) { const i = b * 4, a = out.q, c = p.q, s = a[i] * c[i] + a[i + 1] * c[i + 1] + a[i + 2] * c[i + 2] + a[i + 3] * c[i + 3] < 0 ? -k : k; for (let j = 0; j < 4; j++) a[i + j] = a[i + j] * (1 - k) + c[i + j] * s; }
  /** The column of a start or a stop at which so many metres have been walked. */
  private atWay(c: Clip, s: number) { const w = this.way, g = s * 16000; let a = c.at, b = c.at + c.n; if (g >= w[b]) return b; while (b - a > 1) { const m = a + b >> 1; if (w[m] <= g) a = m; else b = m; } return a + clamp((g - w[a]) / max(1, w[b] - w[a]), 0, 1); }
  private rnd() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  // ---- what it does
  private set(s: string, soft: number) { if (this.state === s) return; this.state = s; this.t = 0; this.blend(soft); }
  /** From now on another movement: whatever the joints were doing dies away in about 4 / soft seconds. */ private blend(soft: number) { this.soft = soft; this.fresh = 2; } private fresh = 0;
  /** Which movement it is now. */
  private choose(f: Foot, dt: number) {
    const w = this.ctx.input.walk(), wish = hypot(w.x, w.z) > .08 || f.act === 'to' || f.act === 'out', v = f.speed, s = this.state; this.landed += dt;
    if (f.act === 'up' || !f.on) { if (s !== 'up') { this.set('up', 9); for (const o of this.feet) { o.from.copy(o.w); o.fromR.copy(o.rot); } } return; }
    if (f.gait === 'jump' || f.gait === 'fall') { if (s !== 'air') { this.side = this.v > 1.8 ? !(this.phase < .32 || this.phase > .8) : false; this.fast = sm(1.4, 2.4, this.v); this.set('air', 15); } return; }
    if (f.act === 'off' && f.mix < .64) { this.set('stand', 9); return; }
    if (s === 'air') { if (f.speed > .7) { this.phase = this.side ? 0 : .5; this.s = 9; this.set('go', 13); } else this.set('stand', 13); return; }
    if (s !== 'go' && v > (s === 'stop' ? .35 : .16) && wish) { if (s === 'stand' || s === 'stop' && v < 1) { this.s = 0; const [a, b] = this.feet, k = (o: Sole) => -sin(f.yaw) * o.w.x + cos(f.yaw) * o.w.z; this.flip = k(a) > k(b) + .02 ? true : k(b) > k(a) + .02 ? false : !this.flip; } else this.s = 9; this.set('go', s === 'stop' ? 12 : 14); return; }
    if (s === 'go' && !wish && v > .5) { const run = this.v > 2.2, c = this.clips[run ? 'endrun' : 'endwalk'], end = this.way[c.at + c.n] / 16000; this.clip = run ? 'endrun' : 'endwalk'; this.col = this.atWay(c, end - left(v)); const p = c.joins + this.way[Math.round(this.col)] / 16000 / this.clips[run ? 'run' : 'walk'].stride, d = wrap((p - this.phase) * 2 * PI) / 2 / PI; this.flip = abs(d) > .25; this.set('stop', run ? 13 : 11); return; }
    if (s === 'stop') { const c = this.clips[this.clip]; if (this.col >= c.at + c.n - .01) this.set('stand', 8); return; }
    if (v < .1 && s !== 'stand' || !s) this.set('stand', 9);
  }
  private make(f: Foot, dt: number, went: number) {
    const p = this.pose.clear(), C = this.clips, s = this.state; this.t += dt;
    if (s === 'go') {
      const v = this.v, W = C.gowalk, R = C.gorun, end = .6, fast = sm(1.7, 2.7, v); this.s += went;
      if (this.s < end) this.phase = (W.joins - (.607 - this.s) / C.walk.stride) * (1 - fast) + (R.joins - (.572 - this.s) / C.run.stride) * fast + (this.flip ? .5 : 0);
      else { let e = f.phase - this.phase; e -= Math.round(e * 2) / 2; this.real = 1 + clamp(e * 5, -.17, .17); this.phase += went / stride(v) * this.real; } this.phase -= Math.floor(this.phase);
      const start = this.s < end ? 1 - sm(end * .55, end, this.s) : 0; if (start) { this.add(p, this.atWay(W, this.s), start * (1 - fast), this.flip); this.add(p, this.atWay(R, this.s), start * fast, this.flip); }
      let k = 0; while (k < GAITS.length - 2 && v > GAITS[k + 1][0]) k++; const a = C[GAITS[k][1]], b = C[GAITS[k + 1][1]], m = clamp((v - GAITS[k][0]) / (GAITS[k + 1][0] - GAITS[k][0]), 0, 1), calm = 1 - sm(.1, .6, v); this.add(p, a.at + this.phase * a.n, (1 - start) * (1 - m) * (1 - calm)); this.add(p, b.at + this.phase * b.n, (1 - start) * m * (1 - calm)); this.add(p, C.stand.at, (1 - start) * calm); p.done();
      this.warp = 1 + (stride(v) / this.real / (a.stride * (1 - m) + b.stride * m) - 1) * (1 - start); this.idle = 0; this.next = 5 + this.rnd() * 5;
    } else if (s === 'stop') { const c = C[this.clip]; this.col = min(c.at + c.n, max(this.atWay(c, this.way[c.at + c.n] / 16000 - left(f.speed)), this.col + dt * 30)); this.add(p, this.col, 1, this.flip); p.done(); this.warp = 1; this.phase = .375; this.idle = 0; this.next = 5 + this.rnd() * 5; }
    else if (s === 'air') this.air(p, f);
    else {      // stands: breathes; now and then looks about, shifts its weight
      this.warp = 1; if (s === 'stand') this.idle += dt; if (!IDLE.includes(this.clip) || s === 'up') { if (this.clip) { this.clip = ''; this.col = 0; } this.next -= dt; if (this.next < 0 && s === 'stand' && this.wind < .3) { let n = this.was2; while (n === this.was2) n = IDLE[Math.floor(this.rnd() * IDLE.length)]; this.clip = this.was2 = n; this.col = C[n].at; this.flip = n !== 'neck' && this.rnd() < .5; this.blend(5); } }
      if (this.clip && s === 'stand') { const c = C[this.clip]; this.col += dt * 15; if (this.col >= c.at + c.n) { this.clip = ''; this.next = 6 + this.rnd() * 8; this.blend(5); } else this.add(p, this.col, 1, this.flip); } if (!this.clip || !p.w) { this.beat = (this.beat + dt * 15 * (1 + this.wind * .7)) % C.stand.n; this.add(p, C.stand.at + this.beat, 1); } p.done(); if (s === 'up') { const q = this.mix.clear(), k = sm(.2, .9, clamp((1 - f.mix) / .7, 0, 1)); this.add(q, this.poses.aboard, 1); q.done(); for (const b of [UARM, FARM, UARM + SIDE, FARM + SIDE]) this.lay(p, q, b, k); }
    }
    // the knees give when it lands; at a run only a little, and the arms with them
    if (this.landed < 1.2 && s !== 'air' && s !== 'up') { const h = this.hard, u = this.landed, w = sm(0, .07 + .05 * h, u) * (1 - sm(.09 + .16 * h, .34 + .55 * h, u)); if (w > .001) { const q = this.mix.clear(), still = s === 'stand' ? 1 : .42 + .3 * h; this.add(q, this.poses.soft, 1 - h); this.add(q, this.poses.hard, h, this.side); q.done(); this.over(p, q, w * still, w * still); if (s === 'stand') p.down[0] = p.down[1] = 1; } }
  }
  private warp = 1; private real = 1; private beat = 0; private was2 = '';
  private air(p: Pose, f: Foot) {
    const K = this.poses, u = clamp((UP - f.vy) / (2 * UP), 0, 1.4), r = this.fast, st = 1 - r, long = f.gait === 'fall' ? sm(.05, .3, f.t) : 0; this.warp = 1;
    const chain = (w: number, l: [number, number][], flip: boolean) => { let i = 0; while (i < l.length - 2 && u > l[i + 1][0]) i++; const k = sm(l[i][0], l[i + 1][0], u); this.add(p, l[i][1], w * (1 - k), flip); this.add(p, l[i + 1][1], w * k, flip); };
    const mild = sm(.24, .6, u) * (1 - sm(.6, .95, u)); chain(st * (1 - long) * (1 - mild * .62), [[0, K.off], [.24, K.off], [.95, K.reach]], false); this.add(p, K.tuck, st * (1 - long) * mild * .62); chain(r * (1 - long), [[0, K.leap], [.12, K.leap], [.5, K.glide], [.95, K.touch]], this.side); this.add(p, K.fall, long, this.side); p.done(); p.down[0] = p.down[1] = 0;
  }
  // ---- soft joints
  private smooth(dt: number) {
    const p = this.pose, o = this.o, d = this.d, n = N * 3, sp = this.speed, h = p.h;
    for (let b = 0; b < N; b++) this.L[b].set(p.q[b * 4], p.q[b * 4 + 1], p.q[b * 4 + 2], p.q[b * 4 + 3]); this.hip.set(h[0], h[1], h[2]);
    if (this.fresh === 2) {      // what it did a moment ago goes on for this one picture; the rest is what has to die away
      for (let b = 0; b < N; b++) { vec(t1, q1.copy(this.was[b]).multiply(q2.copy(this.L[b]).invert())); for (let j = 0; j < 3; j++) { o[b * 3 + j] = [t1.x, t1.y, t1.z][j] + sp[b * 3 + j] * dt; } } o[n] = this.wasH.x - h[0] + sp[n] * dt; o[n + 1] = this.wasH.y - h[1] + sp[n + 1] * dt; o[n + 2] = this.wasH.z - h[2] + sp[n + 2] * dt; this.fresh = 1; this.old.set(sp);
    } else {
      if (this.fresh === 1 && dt > 0) { for (let b = 0; b < N; b++) { vec(t1, q1.copy(this.L[b]).multiply(q2.copy(this.raw[b]).invert())); d[b * 3] = lim(this.old[b * 3] - t1.x / dt, 9); d[b * 3 + 1] = lim(this.old[b * 3 + 1] - t1.y / dt, 9); d[b * 3 + 2] = lim(this.old[b * 3 + 2] - t1.z / dt, 9); } d[n] = lim(this.old[n] - (h[0] - this.rawH.x) / dt, .8); d[n + 1] = lim(this.old[n + 1] - (h[1] - this.rawH.y) / dt, .8); d[n + 2] = lim(this.old[n + 2] - (h[2] - this.rawH.z) / dt, .8); this.fresh = 0; }
      const y = this.soft, e = exp(-y * dt); for (let i = 0; i < n + 3; i++) { const j = d[i] + o[i] * y; o[i] = e * (o[i] + j * dt); d[i] = e * (d[i] - j * y * dt); }
    }
    for (let b = 0; b < N; b++) { this.raw[b].copy(this.L[b]); const a = o[b * 3], c = o[b * 3 + 1], e = o[b * 3 + 2]; if (abs(a) + abs(c) + abs(e) > 1e-4) this.L[b].premultiply(quat(q1, a, c, e)); } this.rawH.copy(this.hip); this.hip.x += o[n]; this.hip.y += o[n + 1]; this.hip.z += o[n + 2];
    if (dt > 0) { for (let b = 0; b < N; b++) { vec(t1, q1.copy(this.L[b]).multiply(q2.copy(this.was[b]).invert())); sp[b * 3] = lim(t1.x / dt, 14); sp[b * 3 + 1] = lim(t1.y / dt, 14); sp[b * 3 + 2] = lim(t1.z / dt, 14); } sp[n] = lim((this.hip.x - this.wasH.x) / dt, 1.5); sp[n + 1] = lim((this.hip.y - this.wasH.y) / dt, 1.5); sp[n + 2] = lim((this.hip.z - this.wasH.z) / dt, 1.5); }
    for (let b = 0; b < N; b++) this.was[b].copy(this.L[b]); this.wasH.copy(this.hip);
  }
  // ---- in a car (features/cab): getin.ts has the pose, in the space of the seat
  /** The one he goes by, and which of its starts was taken over. */ private sat: Getin | null = null; private taken = 0; /** How much each hand holds on; how flat the bag is against the seat. */ private grip = [0, 0]; private flat = 0;
  private ride(b: Getin, dt: number, fp: boolean) {
    const g = this.group, W = b.world(q3); if (this.sat !== b || this.taken !== b.starts) {
      if (this.live && !this.sat && b.way === 'in' && b.t < .5) {      // on from the last step in the street
        const turn = q4.copy(W).invert().multiply(q1.setFromAxisAngle(Y, -this.yaw)); for (let i = 0; i < 2; i++) { const o = this.feet[i], d = t2.copy(AHEAD).applyQuaternion(o.rot).applyQuaternion(q1.copy(W).invert()); b.from(i, b.back(t1.copy(o.w)), atan2(d.x, -d.z)); } for (let k = 0; k < N; k++) this.raw[k].multiplyQuaternions(turn, this.R[k]); b.take(this.raw, b.back(this.world(t1, this.P[PELVIS]).clone()));
      } this.sat = b; this.taken = b.starts; for (const o of g.children as any[]) if (o.boundingSphere) o.boundingSphere.radius = 2.8;
    }
    this.live = true; b.solve(); for (let k = 0; k < N; k++) { this.R[k].copy(b.R[k]); this.P[k].copy(b.P[k]); } this.y = b.place.y; const w = near(9, dt); for (let i = 0; i < 2; i++) this.grip[i] += (b.grip[i] - this.grip[i]) * w; this.curl += (.2 - this.curl) * w; this.flat = b.way === 'sit' ? 1 : b.way === 'in' ? sm(b.secs - 1.1, b.secs - .4, b.t) : 1 - sm(.1, .8, b.t); this.write(dt);
    g.position.set(b.place.x, b.place.y, b.place.z); b.world(g.quaternion); g.visible = true; const c = this.ctx.camera.position, H = b.out(t1.copy(this.P[HEAD])), h = b.out(t2.copy(this.P[PELVIS])), k = clamp(t3.subVectors(c, h).dot(t4.subVectors(H, h)) / max(.01, t4.lengthSq()), 0, 1.15), d = t3.addScaledVector(t4, -k).length(); this.there.value = fp ? 1 : sm(.36, .78, d); for (const o of this.seen) o.visible = this.there.value > .01 && !(fp && o.name === 'player head'); if (this.handy) this.handy.group.visible = false; g.updateMatrixWorld(true);
  }
  /** Out of the car and on his own feet: it goes on from that pose. */
  private rise(f: Foot) {
    const b = this.sat!, turn = q4.setFromAxisAngle(Y, f.yaw).multiply(b.world(new Q())), R = this.R.map(r => new Q().multiplyQuaternions(turn, r)), hip = b.out(this.P[PELVIS].clone()), feet = [FOOT, FOOT + SIDE].map(k => ({ w: b.out(this.P[k].clone()), d: AHEAD.clone().applyQuaternion(R[k]) })); this.sat = null; this.flat = 0; this.grip[0] = this.grip[1] = 0; for (const o of this.group.children as any[]) if (o.boundingSphere) o.boundingSphere.radius = 1.6; this.enter(f); if (hypot(hip.x - f.x, hip.z - f.z) > .6) return;
    for (let i = 0; i < 2; i++) { const o = this.feet[i], { w, d } = feet[i], k = FOOT + i * SIDE, A = this.world(new V(), this.P[k]); o.ex = w.x - A.x; o.ez = w.z - A.z; o.ey = clamp(wrap(atan2(d.x, -d.z) + f.yaw - o.yaw), -1, 1); o.dy = this.ctx.world.ground(w.x, w.z, f.y + .3).y - this.y; this.mark(o, A, q3.setFromAxisAngle(Y, -this.yaw).multiply(this.R[k]).clone(), o.yaw); o.stands = true; }
    hip.sub(t1.set(this.x, this.y, this.z)).applyQuaternion(q3.setFromAxisAngle(Y, this.yaw)); const n = N * 3; for (let k = 0; k < N; k++) { const q = this.parent[k], l = this.was[k]; if (q < 0) l.copy(R[k]); else l.copy(R[q]).invert().multiply(R[k]); this.raw[k].copy(this.L[k]); vec(t4, q1.copy(l).multiply(q2.copy(this.L[k]).invert())); this.o[k * 3] = t4.x; this.o[k * 3 + 1] = t4.y; this.o[k * 3 + 2] = t4.z; } this.o[n] = hip.x - this.hip.x; this.o[n + 1] = hip.y - this.hip.y; this.o[n + 2] = hip.z - this.hip.z; this.wasH.copy(hip); this.soft = 7;
  }
  private raw = Array.from({ length: N }, () => new Q()); private rawH = new V(); private old = new Float64Array(N * 3 + 3);
  /** Joints in the space of the body, out of the turns against the parents. */
  private fk(from = 0) { const { L, R, P, J, parent } = this; for (let b = from; b < N; b++) { const q = parent[b]; if (q < 0) { R[b].copy(L[b]); P[b].copy(this.hip); continue; } R[b].multiplyQuaternions(R[q], L[b]); P[b].copy(J[b]).sub(J[q]).applyQuaternion(R[q]).add(P[q]); } }
  // ---- feet
  private world(out: Vec, a: Vec) { const s = sin(this.yaw), c = cos(this.yaw); return out.set(this.x + c * a.x - s * a.z, this.y + a.y, this.z + s * a.x + c * a.z); }
  private plant(f: Foot, dt: number) {
    const W = this.ctx.world, s = this.state, air = s === 'air', turn = q3.setFromAxisAngle(Y, -this.yaw), feet = this.feet, early = air && this.fast < .4 && f.gait === 'jump' && f.t < .07; let low = 9;
    for (let i = 0; i < 2; i++) {
      const o = feet[i], b = FOOT + i * SIDE; o.a.copy(this.P[b]); o.a.z *= this.warp; o.r.copy(this.R[b]); const A = this.world(t1, o.a), R = q4.multiplyQuaternions(turn, o.r), yaw = heading(R);
      if (s === 'up') { this.board(i, o, f); continue; }
      if (o.x0 === 1e9) { o.ex = o.ez = o.ey = 0; o.u = 1; o.x0 = o.z0 = o.y0 = 0; o.stands = false; } if (air) o.steps = false;
      if (o.steps) { o.u += dt / o.T; if (o.u >= 1) { o.u = 1; o.steps = false; o.ex = o.gx - A.x; o.ez = o.gz - A.z; o.ey = 0; o.stands = true; this.mark(o, A, R, yaw); } } const down = !air && this.pose.down[i] > .5 && !o.steps || early;
      if (down) {      // the heel stays where it is, or the ball once the heel has come up
        const heel = t2.copy(HEEL).applyQuaternion(R).y < t3.copy(BALL).applyQuaternion(R).y; if (o.stands) { o.ey = clamp(o.ey - wrap(yaw - o.yaw), -1, 1); const r = t2.copy(heel ? HEEL : BALL).applyQuaternion(R).applyQuaternion(q1.setFromAxisAngle(Y, -o.ey)), wx = (heel ? o.hx : o.bx) - A.x - r.x, wz = (heel ? o.hz : o.bz) - A.z - r.z, l = hypot(wx, wz), far = s === 'stand' ? .6 : .34, k = l > far ? far / l : 1; o.ex = wx * k; o.ez = wz * k; if (l > far) { this.slid += l - far; if (!feet[1 - i].steps && this.landed > .1) this.step(o, A, 0, 0, .16, .06); } } if (!o.steps) { o.stands = true; o.u = 1; }
      } else {
        if (o.stands || !o.steps && o.u >= 1 && (o.ex || o.ez || o.ey)) { o.stands = false; if (!o.steps) { o.x0 = o.ex; o.z0 = o.ez; o.y0 = o.ey; o.u = 0; o.T = this.v > 2 ? .17 : .24; } }
        if (o.steps) { const k = sm(0, 1, o.u); o.ex = o.fx + (o.gx - o.fx) * k - A.x; o.ez = o.fz + (o.gz - o.fz) * k - A.z; o.ey = o.y0 * (1 - k); } else if (o.u < 1) { o.u = min(1, o.u + dt / o.T); const k = 1 - sm(0, 1, o.u); o.ex = o.x0 * k; o.ez = o.z0 * k; o.ey = o.y0 * k; }
      }
      o.yaw = yaw; const wx = A.x + o.ex, wz = A.z + o.ez; let up = o.a.y + (o.steps ? o.arc * sin(PI * o.u) : 0);
      // the ground under this foot, and how it leans
      R.premultiply(q1.setFromAxisAngle(Y, -o.ey)); if (!air) {
        const h = this.y + .35, at = (x: number, z: number) => { const g = W.ground(x, z, h); return g.cls === WATER && !g.deck ? this.y : g.y; }, dir = t2.copy(AHEAD).applyQuaternion(R), l = hypot(dir.x, dir.z) || 1, dx = dir.x / l, dz = dir.z / l, mid = at(wx, wz), swing = down ? 0 : min(.16, this.v * .1), g = swing ? max(mid, at(wx + dx * swing, wz + dz * swing)) : mid, want = clamp(g - this.y, -.55, .5);
        o.dy += (want - o.dy) * near(want > o.dy ? 24 : 15, dt); const flat = (d: number) => abs(d) > .135 ? 0 : d, a = flat(at(wx + dx * .11, wz + dz * .11) - at(wx - dx * .11, wz - dz * .11)) / .22, c = flat(at(wx - dz * .1, wz + dx * .1) - at(wx + dz * .1, wz - dx * .1)) / .2;
        o.tilt.slerp(q1.setFromUnitVectors(Y, t3.set(-a * dx + c * dz, 1, -a * dz - c * dx).normalize()), near(down ? 22 : 9, dt));
      } else { o.dy *= 1 - near(8, dt); o.tilt.slerp(ONE, near(8, dt)); const g = W.ground(wx, wz, this.y + .4).y; up = max(up, g + SOLE - this.y - o.dy); if (f.gait === 'jump' && this.fast < .4) { const k = sm(.05, .2, f.t); up = up * k + (g + SOLE + .07 * sm(0, .1, f.t) - this.y - o.dy) * (1 - k); } }
      t2.set(0, up, 0).applyQuaternion(q1.copy(ONE).slerp(o.tilt, up < SOLE + .08 ? 1 : .6)); o.w.set(wx + t2.x, this.y + o.dy + t2.y, wz + t2.z); o.rot.multiplyQuaternions(o.tilt, R);
      t2.copy(HEEL).applyQuaternion(R); t3.copy(BALL).applyQuaternion(R); o.hx = wx + t2.x; o.hz = wz + t2.z; o.bx = wx + t3.x; o.bz = wz + t3.z; if (down) low = min(low, o.dy);
    }
    if (s === 'stand' || s === 'stop') this.settle(f);
  }
  private mark(o: Sole, A: Vec, R: Quat, yaw: number) { q1.setFromAxisAngle(Y, -o.ey); const a = t2.copy(HEEL).applyQuaternion(R).applyQuaternion(q1), b = t3.copy(BALL).applyQuaternion(R).applyQuaternion(q1); o.hx = A.x + o.ex + a.x; o.hz = A.z + o.ez + a.z; o.bx = A.x + o.ex + b.x; o.bz = A.z + o.ez + b.z; o.yaw = yaw; }
  /** Lifts a foot and puts it down where it belongs, or that far beside it, by the time it gets there. */
  private step(o: Sole, A: Vec, x: number, z: number, T: number, arc: number) { const go = T * (this.state === 'stand' ? .6 : 1); o.steps = true; o.stands = false; o.fx = A.x + o.ex; o.fz = A.z + o.ez; o.gx = A.x + x + this.vx * go; o.gz = A.z + z + this.vz * go; o.y0 = o.ey; o.u = 0; o.T = T; o.arc = arc; }
  private vx = 0; private vz = 0;
  /** Standing with a foot where it should not stay: one step after the other puts that right, and no foot comes down on the other one. */
  private settle(f: Foot) {
    const [a, b] = this.feet, off = f.act === 'off', limit = this.state === 'stop' ? .2 : this.idle > .5 && !off ? .055 : .09; if (a.steps && a.u < .8 || b.steps && b.u < .8 || this.landed < .22) return; const c = cos(this.yaw), s = sin(this.yaw), bad = (o: Sole) => hypot(o.ex, o.ez) + abs(o.ey) * .13;
    for (const o of bad(a) > bad(b) ? [a, b] : [b, a]) {
      if (bad(o) < limit || !o.stands) continue; const i = o === a ? 0 : 1, q = i ? a : b, m = i ? 1 : -1, wx = o.w.x - o.ex, wz = o.w.z - o.ez, lat = ((wx - q.w.x) * c + (wz - q.w.z) * s) * m, back = max(0, .17 - lat) * m; const x1 = c * back, z1 = s * back, gain = hypot(o.ex, o.ez) - hypot(x1, z1); if (gain < .04 && abs(o.ey) < .35) continue;
      const l = hypot(o.ex - x1, o.ez - z1); this.step(o, t1.set(wx, 0, wz), x1, z1, off ? .19 : .24 + .12 * min(1, l * 3), .035 + .12 * min(.4, l)); return;
    }
  }
  /** Onto the scooter: the left foot on the deck, the right one across it to the ground beside, ready to push. */
  private board(i: number, o: Sole, f: Foot) {
    const S = this.deck(f), at = clamp((1 - f.mix) / .7, 0, 1), k = i ? sm(.42, .98, at) : sm(.02, .52, at), g = i ? t2.set(.198, SOLE, .172) : t2.set(-.022 + .01, .1636 + SOLE, -.118 + .06); g.applyMatrix4(S); const tip = i ? -.26 : 0; if (i) g.y = this.ctx.world.ground(g.x, g.z, this.y + .4).y + SOLE + .034;      // on its ball: he pushes himself up
    o.w.copy(o.from).lerp(g, k); o.w.y += sin(PI * k) * (i ? .17 : .1); q1.setFromRotationMatrix(S).multiply(q2.setFromAxisAngle(Y, i ? -.19 : .157 - .227)).multiply(q4.setFromAxisAngle(X, tip)); o.rot.copy(o.fromR).slerp(q1.multiply(q2.setFromAxisAngle(Y, i ? 0 : .227)), k); o.stands = false; o.x0 = 1e9;
  }
  private D = new M4(); private deck(f: Foot) { const r = this.rider?.root as THREE.Object3D | undefined; if (r) return r.matrixWorld; const p = f.scooter ?? this.ctx.ride; return this.D.makeRotationY(-p.yaw).setPosition(p.x, p.y, p.z); }
  /** Two bones from the hip to the ankle, the knee where the recording has it. */
  private leg(i: number, dt: number) {
    const b = i * SIDE, o = this.feet[i], { P, R } = this, hip = P[THIGH + b], c = cos(this.yaw), s = sin(this.yaw), dx = o.w.x - this.x, dz = o.w.z - this.z, A = t1.set(c * dx + s * dz, o.w.y - this.y, -s * dx + c * dz), foot = q2.setFromAxisAngle(Y, this.yaw).multiply(o.rot), pole = t3.copy(AHEAD).applyQuaternion(R[THIGH + b]); if (abs(o.ey) > .01) pole.applyQuaternion(q1.setFromAxisAngle(Y, -o.ey * .6));
    const v = t2.subVectors(A, hip), most = (this.l1 + this.l2) * .9985; let l = v.length(); v.divideScalar(l || 1); l = clamp(l, .3, most); const t = (this.l1 ** 2 - this.l2 ** 2 + l * l) / (2 * l), h = sqrt(max(0, this.l1 ** 2 - t * t)); if (this.state === 'up') pole.lerp(t4.copy(AHEAD).applyQuaternion(foot), .5); pole.addScaledVector(v, -pole.dot(v)).normalize(); const n = t4.crossVectors(v, pole), K = P[SHIN + b].copy(hip).addScaledVector(v, t).addScaledVector(pole, h), F = P[FOOT + b].copy(hip).addScaledVector(v, l);
    frame(R[THIGH + b], t5.subVectors(K, hip), n).multiply(this.restU[i]); frame(R[SHIN + b], t5.subVectors(F, K), n).multiply(this.restF[i]); R[FOOT + b].copy(foot); R[TOE + b].multiplyQuaternions(foot, this.L[TOE + b]); P[TOE + b].copy(this.J[TOE + b]).sub(this.J[FOOT + b]).applyQuaternion(foot).add(F);
  }
  // ---- everything together
  frame(dt: number) {
    if (!this.ready) return; const f = this.ctx.foot, cam = this.ctx.camera, fp = !!f && !f.third && !this.ctx.cameraman, show = !!f && f.mix >= .3 && !(f.seated && !f.body); if (!show || !f) { if (this.live) { this.live = false; this.group.visible = false; this.state = ''; } return; }
    if (f.body) { this.ride(f.body, dt, fp); return; } if (this.sat) this.rise(f); if (!this.live) this.enter(f); let dx = f.x - this.x, dz = f.z - this.z; if (hypot(dx, dz) > 1.6) { this.enter(f); dx = dz = 0; }
    if (dt > 0) {
      const went = hypot(dx, dz), glide = f.act === 'off' && f.mix < .64 || f.act === 'up', v0 = this.v; this.x = f.x; this.y = this.floor(f); this.z = f.z; const dyaw = wrap(f.yaw - this.yaw); this.yaw = f.yaw; this.vx += (dx / dt - this.vx) * near(20, dt); this.vz += (dz / dt - this.vz) * near(20, dt); this.v += ((glide ? 0 : f.speed) - this.v) * near(16, dt); this.choose(f, dt); this.make(f, dt, glide ? 0 : went); this.smooth(dt); this.trim(f, dt, (this.v - v0) / dt, dyaw / dt); this.fk(); this.plant(f, dt); this.stand(f, dt); this.fk(SPINE); this.head(f, dt); this.fk(SPINE); this.hold(f, dt); this.leg(0, dt); this.leg(1, dt); this.write(dt);
    }
    // a camera that comes too close looks through it, not into it
    const g = this.group; g.position.set(this.x, this.y, this.z); g.rotation.set(0, -this.yaw, 0); g.visible = true; const H = this.world(t1, this.P[HEAD]), h = this.world(t2, this.P[PELVIS]), c = cam.position, k = clamp(((c.x - h.x) * (H.x - h.x) + (c.y - h.y) * (H.y - h.y) + (c.z - h.z) * (H.z - h.z)) / max(.01, H.distanceToSquared(h)), 0, 1.15), d = hypot(c.x - h.x - (H.x - h.x) * k, c.y - h.y - (H.y - h.y) * k, c.z - h.z - (H.z - h.z) * k); this.there.value = sm(.36, .78, d); const there = !fp && this.there.value > .01; for (const o of this.seen) o.visible = there; if (this.handy) this.handy.group.visible = there && this.there.value > .6 && this.tel > .3; g.updateMatrixWorld(true);
  }
  /** While it steps off, core/foot.ts lifts the whole man a little; here the feet do that. */ private floor(f: Foot) { return f.act === 'off' && f.mix < .66 ? min(f.y, this.ctx.world.ground(f.x, f.z, f.y + .1).y) : f.y; }
  /** Comes into the picture: just as the rider was last seen, or standing. */
  private enter(f: Foot) {
    this.live = true; this.x = f.x; this.y = this.floor(f); this.z = f.z; this.yaw = f.yaw; this.v = f.act ? 0 : f.speed; this.state = 'stand'; this.t = this.idle = 0; this.next = 7; this.clip = ''; this.landed = 9; this.o.fill(0); this.d.fill(0); this.speed.fill(0); this.fresh = 0; this.drop = this.leanX = this.leanZ = this.turn = this.lookY = this.lookP = this.lift = 0; this.beat = 0; this.wind *= .5; this.flip = false;
    const p = this.pose.clear(); this.add(p, this.clips.stand.at, 1); p.done(); this.smooth(0); this.fk(); for (let i = 0; i < 2; i++) { const o = this.feet[i]; o.ex = o.ez = o.ey = o.dy = 0; o.u = 1; o.x0 = o.z0 = o.y0 = 0; o.steps = false; o.stands = false; o.tilt.identity(); o.yaw = heading(q1.setFromAxisAngle(Y, -f.yaw).multiply(this.R[FOOT + i * SIDE])); }
    const r = this.rider; if (f.act !== 'off' || !r?.body) return;
    // the rider's feet, hips and shoulders of a moment ago: from there it goes on
    const B = r.body.bones.bones, M = r.root.matrixWorld as THREE.Matrix4, turn = q3.setFromAxisAngle(Y, this.yaw); for (let i = 0; i < 2; i++) {
      const o = this.feet[i], l = r.body.legs[i], w = t1.copy(l.an).applyMatrix4(B[20 + 18 * i].matrixWorld).applyMatrix4(M), A = this.world(t2, this.P[FOOT + i * SIDE]), m = S1.multiplyMatrices(M, B[20 + 18 * i].matrixWorld), dir = t3.set(-sin(l.yaw), 0, -cos(l.yaw)).transformDirection(m), g = this.ctx.world.ground(w.x, w.z, f.y + .3).y, air = w.y - g > SOLE + .02;
      o.ex = w.x - A.x; o.ez = w.z - A.z; o.ey = wrap(atan2(dir.x, -dir.z) - o.yaw); o.dy = g - this.y; if (air) { const k = i ? -.13 : .13; this.vx = this.vz = 0; this.step(o, t4.set(A.x, 0, A.z), cos(this.yaw) * k, sin(this.yaw) * k, .2, max(.02, w.y - g - SOLE)); const u = .5; o.u = u; o.fx = 2 * w.x - o.gx; o.fz = 2 * w.z - o.gz; } else { const R = q1.setFromAxisAngle(Y, -this.yaw - o.ey).multiply(this.R[FOOT + i * SIDE]); t3.copy(HEEL).applyQuaternion(R); o.hx = w.x + t3.x; o.hz = w.z + t3.z; t3.copy(BALL).applyQuaternion(R); o.bx = w.x + t3.x; o.bz = w.z + t3.z; o.stands = true; }
    }
    const hip = t1.copy(r.body.legs[0].hip).add(r.body.legs[1].hip).multiplyScalar(.5).applyMatrix4(B[0].matrixWorld).applyMatrix4(M).sub(t2.set(this.x, this.y, this.z)).applyQuaternion(turn), n = N * 3, twist = (k: number) => { const e = t3.set(0, 0, -1).transformDirection(S1.multiplyMatrices(M, B[k].matrixWorld)); return -wrap(atan2(e.x, -e.z) - this.yaw); }; const a = twist(0), b = twist(1); this.o[n] = hip.x - this.hip.x; this.o[n + 1] = hip.y - this.hip.y; this.o[n + 2] = hip.z - this.hip.z; this.o[PELVIS * 3 + 1] = a; this.o[SPINE1 * 3 + 1] = b - a; this.soft = 9; for (let q = 0; q < N; q++) this.was[q].copy(this.L[q]); this.wasH.copy(hip); this.was[PELVIS].premultiply(quat(q1, 0, a, 0)); this.was[SPINE1].premultiply(quat(q1, 0, b - a, 0));
    // and the arms: elbows and hands where they were
    for (let q = 0; q < N; q++) this.raw[q].copy(this.L[q]); this.L[PELVIS].copy(this.was[PELVIS]); this.L[SPINE1].copy(this.was[SPINE1]); this.hip.copy(hip); this.fk(); const bodyOf = (v: Vec, k: number) => v.applyMatrix4(B[k].matrixWorld).applyMatrix4(M).sub(t6.set(this.x, this.y, this.z)).applyQuaternion(turn);
    for (let i = 0; i < 2; i++) { const A = r.body.arms[i], k = 18 * i, s = i * SIDE, sh = bodyOf(t1.copy(A.sh), 4 + k), el = bodyOf(t2.copy(A.el), 5 + k), wr = bodyOf(t3.copy(A.wr), 8 + k); for (const [bone, from, to] of [[UARM + s, sh, el], [FARM + s, el, wr]] as [number, Vec, Vec][]) { const now = t4.copy(this.J[bone + 1]).sub(this.J[bone]).applyQuaternion(this.R[bone]).normalize(); q1.setFromUnitVectors(now, t5.subVectors(to, from).normalize()).multiply(this.R[bone]); this.L[bone].copy(this.R[this.parent[bone]]).invert().multiply(q1); this.fk(); vec(t4, q1.copy(this.L[bone]).multiply(q2.copy(this.raw[bone]).invert())); this.o[bone * 3] = t4.x; this.o[bone * 3 + 1] = t4.y; this.o[bone * 3 + 2] = t4.z; this.was[bone].copy(this.L[bone]); } } this.curl = .5;
  }
  /** Leaning into starts, stops, bends and hills; breath. */
  private trim(f: Foot, dt: number, acc: number, spin: number) {
    const air = this.state === 'air', v = this.v; this.turn += (clamp(spin, -7, 7) - this.turn) * near(9, dt); this.wind = clamp(this.wind + (v > 2.6 ? dt / 14 : -dt / 16), 0, 1); const hill = this.state === 'go' ? f.grade : 0, lx = air ? 0 : clamp(acc * .012, -.10, .16) + (hill > 0 ? hill * .42 : hill * .2) * min(1, v), lz = air || v < .5 ? 0 : clamp(this.turn * v * .034, -.24, .24); this.leanX += (lx - this.leanX) * near(7, dt); this.leanZ += (lz - this.leanZ) * near(7, dt);
    this.curl += ((v > 2.3 || air ? .62 : this.state === 'up' ? .05 : .22) - this.curl) * near(5, dt); const b = this.wind * sin(this.breath += dt * (2.2 + 1.6 * this.wind)) * .035; if (this.wind > .02) { this.L[SPINE1].premultiply(q1.setFromAxisAngle(X, b)); for (const k of [CLAV, CLAV + SIDE]) this.L[k].premultiply(q1.setFromAxisAngle(t1.set(0, 0, 1), (k === CLAV ? -1 : 1) * b * .8)); }
  }
  private breath = 0;
  // ---- the phone (features/phone)
  private handy: Handy | null = null; /** 0: the arm does what it always does; 1: it holds the phone up. */ private tel = 0;
  /** The right hand brings the phone up before the chest, the screen to the face; the legs go on walking. */
  private hold(f: Foot, dt: number) {
    const ph = (this.ctx as any).phone, up = !!ph?.up && f.on && !f.act && this.state !== 'air' && this.v < 3; this.tel = clamp(this.tel + (up ? dt * 2.7 : -dt * 3.4), 0, 1); if (!this.tel) return; const k = sm(0, 1, this.tel), { J, L, P, R, parent } = this, U = UARM + SIDE, A = FARM + SIDE, H = HAND + SIDE, first = this.id.thumb1R;
    if (!this.handy) { this.handy = new Handy(); this.group.add(this.handy.group); const d = new V().subVectors(J[first + 6], J[H]), thumb = new V().subVectors(J[first + 3], J[first + 12]); this.palm = frame(new Q(), d, thumb.cross(d)).invert(); } const T = this.handy; T.app.value += ((ph?.now ? 1 : 0) - T.app.value) * near(14, dt);
    // shoulder, elbow, wrist: the elbow stays low and close to the body
    const chest = q4.copy(R[SPINE2]), S = P[U], wrist = t1.set(-.075, -.225, -.285).applyQuaternion(chest).add(S), v = t2.subVectors(wrist, S), a = J[U].distanceTo(J[A]), c = J[A].distanceTo(J[H]), l = min(v.length(), (a + c) * .99); v.normalize(); const t = (a * a - c * c + l * l) / (2 * l), h = sqrt(max(0, a * a - t * t)), pole = t3.set(.5, -1, .3).applyQuaternion(chest); pole.addScaledVector(v, -pole.dot(v)).normalize(); const elbow = t4.copy(S).addScaledVector(v, t).addScaledVector(pole, h);
    const aim = (b: number, to: Vec, from: Vec) => { const now = t5.copy(J[b + 1]).sub(J[b]).applyQuaternion(R[b]).normalize(); q1.setFromUnitVectors(now, t6.subVectors(to, from).normalize()).multiply(R[b]); L[b].slerp(q2.copy(R[parent[b]]).invert().multiply(q1), k); R[b].multiplyQuaternions(R[parent[b]], L[b]); P[b + 1].copy(J[b + 1]).sub(J[b]).applyQuaternion(R[b]).add(P[b]); }; aim(U, elbow, S); aim(A, wrist, P[A]);
    // fingers behind the phone, the thumb up along its right edge, the palm to the face
    const d = t1.set(-.55, .75, -.3).normalize().applyQuaternion(chest), n = t2.set(-.12, .5, .86).applyQuaternion(chest); n.addScaledVector(d, -n.dot(d)).normalize(); L[H].slerp(q1.copy(R[A]).invert().multiply(frame(q2, d, n).multiply(this.palm)), k); R[H].multiplyQuaternions(R[A], L[H]);
    // and the phone where the palm is now
    q1.copy(R[H]).multiply(q2.copy(this.palm).invert()); d.set(1, 0, 0).applyQuaternion(q1); const side = t3.set(0, -1, 0).applyQuaternion(q1); n.set(0, 0, 1).applyQuaternion(q1); const long = t4.copy(d).multiplyScalar(.766).addScaledVector(side, .643), wide = t5.crossVectors(long, n), at = t6.copy(P[H]).addScaledVector(d, .088).addScaledVector(n, .02).addScaledVector(long, .028); T.group.matrix.makeBasis(wide, long, n).setPosition(at); T.group.matrixWorldNeedsUpdate = true;
  }
  private palm = new Q();
  /** Hips: as low as the lower foot asks for, and leaning. */
  private stand(f: Foot, dt: number) {
    const s = this.state, P = this.P, hip = this.hip, up = s === 'up', feet = this.feet, far = (this.l1 + this.l2) * .996, c = cos(this.yaw), n = sin(this.yaw);
    if (up) { const S = this.deck(f), k = sm(0, 1, clamp((1 - f.mix) / .7, 0, 1)), g = t1.set(-.049, .95, .075).applyMatrix4(S), x = g.x - this.x, z = g.z - this.z; hip.x += (c * x + n * z - hip.x) * k; hip.y += (g.y - this.y - hip.y) * k; hip.z += (-n * x + c * z - hip.z) * k; }
    // it leaves the ground out of the knees: the body goes up a little later than the way says
    const late = s === 'air' && f.gait === 'jump' ? (.14 - .10 * this.fast) * sin(PI * clamp(f.t / .15, 0, 1)) : 0; this.lift += (late - this.lift) * near(40, dt); hip.y -= this.lift;
    if (this.leanX || this.leanZ) { q1.setFromAxisAngle(X, -this.leanX).multiply(q2.setFromAxisAngle(t2.set(0, 0, 1), -this.leanZ)); hip.applyQuaternion(q1); this.L[PELVIS].premultiply(q1); } this.R[PELVIS].copy(this.L[PELVIS]); P[PELVIS].copy(hip); let low = 0;
    for (let i = 0; i < 2; i++) { const o = feet[i], H = t1.copy(this.J[THIGH + i * SIDE]).sub(this.J[PELVIS]).applyQuaternion(this.R[PELVIS]).add(hip), dx = o.w.x - this.x, dz = o.w.z - this.z, x = c * dx + n * dz - H.x, z = -n * dx + c * dz - H.z; if (!(o.stands || up)) continue; low = min(low, o.w.y - this.y + sqrt(max(.04, far * far - x * x - z * z)) - H.y); }
    const mean = s === 'air' || up ? 0 : min(0, (feet[0].dy + feet[1].dy) * .5); this.drop += (min(low, mean * .5) - this.drop) * near(low < this.drop ? 26 : 9, dt); hip.y += max(this.drop, -.42); P[PELVIS].copy(hip); this.R[PELVIS].copy(this.L[PELVIS]);
  }
  private nod = 0;
  /** Head and chest turn to where one looks; not when that is behind the back. */
  private head(f: Foot, dt: number) {
    const rel = wrap(f.look.yaw - this.yaw), own = this.clip && this.state === 'stand' ? .3 : 1; this.care += (own * (f.act === 'up' ? 0 : 1) * (1 - sm(1.75, 2.5, abs(rel))) - this.care) * near(4, dt); const read = this.tel * .85; /* eyes on the phone */ this.lookY += (clamp(rel, -1.25, 1.25) * this.care * (1 - read) + read * .06 - this.lookY) * near(9, dt); this.lookP += (clamp(f.look.pitch + .06, -.85, .8) * this.care * (1 - read) - read * .52 - this.lookP) * near(9, dt);
    const { L, R, parent } = this, bow = clamp((-.05 - Math.asin(clamp(t1.copy(AHEAD).applyQuaternion(R[HEAD]).y, -1, 1))) * (own < 1 ? .2 : .75), -.3, .45), by = (b: number, y: number, p: number, n = 0) => { q1.setFromAxisAngle(Y, -this.lookY * y).multiply(q2.setFromAxisAngle(X, this.lookP * p + this.nod * n)); const up = q4.copy(R[parent[b]]); L[b].premultiply(up).premultiply(q1).premultiply(up.invert()); R[b].multiplyQuaternions(R[parent[b]], L[b]); }; by(SPINE1, .12, .06); by(SPINE2, .16, .10); this.nod += (bow - this.nod) * near(10, dt); by(NECK, .28, .30, .4); by(HEAD, .44, .50, .6);
    // the head keeps itself level when the body leans (ahead: `nod`)
    if (abs(this.leanZ) > .004) { const up = q4.copy(R[parent[NECK]]); L[NECK].premultiply(up).premultiply(q1.setFromAxisAngle(t1.set(0, 0, 1), this.leanZ * .6)).premultiply(up.invert()); }
  }
  /** Matrices "from the fit to now", with the bones that follow others. */
  private write(dt: number) {
    const B = this.bones.bones, { R, P, J, id } = this, put = (k: number, r: Quat, p: Vec, j = J[k]) => { const m = B[k].matrixWorld.makeRotationFromQuaternion(r); t6.copy(j).applyQuaternion(r); m.setPosition(p.x - t6.x, p.y - t6.y, p.z - t6.z); }; for (let b = 0; b < N; b++) put(b, R[b], P[b]);
    // the backpack comes a little after
    const y = this.y + P[SPINE2].y; if (dt > 0) { this.bagV += ((y - this.bagY) * 420 - this.bagV * 26) * min(dt, .03); this.bagY += this.bagV * min(dt, .03); if (abs(y - this.bagY) > .3) { this.bagY = y; this.bagV = 0; } } this.bagW = clamp((this.bagY - y) * .4, -.012, .012); put(id.bag, R[SPINE2], t1.copy(P[SPINE2]).addScaledVector(Y, this.bagW)); if (this.flat) B[id.bag].matrixWorld.multiply(FM.makeScale(1, 1, 1 - .8 * this.flat).setPosition(0, 0, .13 * .8 * this.flat));      // pressed against the back of a seat
    ['L', 'R'].forEach((s, i) => {
      const o = i * SIDE, half = (n: string, a: number, b: number, at: number) => put(id[n + s], q1.copy(R[a]).slerp(R[b], .5), P[at]); half('shoulder', CLAV + o, UARM + o, UARM + o); half('elbow', UARM + o, FARM + o, FARM + o); half('hip', PELVIS, THIGH + o, THIGH + o); half('knee', THIGH + o, SHIN + o, SHIN + o);
      const ax = t2.copy(J[HAND + o]).sub(J[FARM + o]).normalize(), q = q1.copy(R[FARM + o]).invert().multiply(R[HAND + o]), tw = wrap(2 * atan2(q.x * ax.x + q.y * ax.y + q.z * ax.z, q.w)); put(id['farmB' + s], q2.setFromAxisAngle(ax, tw * .5).premultiply(R[FARM + o]), P[FARM + o]); put(id['farmC' + s], q2.setFromAxisAngle(ax, tw).premultiply(R[FARM + o]), P[FARM + o]);
      const first = id['thumb1' + s]; for (let g = 0; g < 5; g++) { q3.copy(R[HAND + o]); t3.copy(P[HAND + o]); let j = J[HAND + o]; for (let k = 0; k < 3; k++) { const b = first + g * 3 + k; t3.add(t4.copy(J[b]).sub(j).applyQuaternion(q3)); q3.multiply(q1.copy(ONE).slerp(this.fist[i][g * 3 + k], (g ? 1 : .6) * (this.curl + (.8 - this.curl) * this.grip[i]) * (1 - i * this.tel) + i * this.tel * (g ? .34 : .2))); put(b, q3, t3); j = J[b]; } }
    });
  }
}
const IDLE = ['look', 'look2', 'shift', 'wait', 'leg', 'neck'];
const t1 = new V(), t2 = new V(), t3 = new V(), t4 = new V(), t5 = new V(), t6 = new V(), q1 = new Q(), q2 = new Q(), q3 = new Q(), q4 = new Q(), S1 = new M4(), F1 = new V(), F2 = new V(), F3 = new V(), FM = new M4(); const lim = (v: number, m: number) => clamp(v, -m, m);
/** The turn whose first axis goes along d and whose third is square to it, towards n. */
function frame(out: Quat, d: Vec, n: Vec) { F1.copy(d).normalize(); F3.copy(n).addScaledVector(F1, -n.dot(F1)).normalize(); F2.crossVectors(F3, F1); return out.setFromRotationMatrix(FM.makeBasis(F1, F2, F3)); }
/** A small turn as axis times angle, and back. */
function vec(out: Vec, q: Quat) { const s = q.w < 0 ? -1 : 1, l = hypot(q.x, q.y, q.z), k = l < 1e-7 ? 2 : 2 * atan2(l, abs(q.w)) / l; return out.set(q.x * s * k, q.y * s * k, q.z * s * k); }
function quat(out: Quat, x: number, y: number, z: number) { const a = hypot(x, y, z), k = a < 1e-7 ? .5 : sin(a / 2) / a; return out.set(x * k, y * k, z * k, cos(a / 2)); }
/** Which way a foot points on the map: 0 north, clockwise. */
function heading(q: Quat) { const x = -2 * (q.x * q.z + q.w * q.y), z = -(1 - 2 * (q.x * q.x + q.y * q.y)); return atan2(x, -z); }
