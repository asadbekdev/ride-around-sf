/** The sun's shadows: up to four squares of growing size around the rider, layers of ONE depth texture (one binding for every material, unlike three's CSMShadowNode).
 *  They lie on a grid fixed in the world, so they never swim, do not depend on where the rider looks, and the far ones can stay unchanged for many frames. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { uniform, uniformArray } from '../../core/uniform'; import { BARE, TIERS, type Quality, type Tier } from '../../core/tiers';
const { Fn, If, float, int, vec2, vec3, normalWorld, texture, max, abs, mix, floor, dot, shadowPositionWorld, smoothstep } = TSL as any; const { resetRendererAndSceneState, restoreRendererAndSceneState } = (THREE as any).RendererUtils;

export class SunShadow extends (THREE as any).ShadowBaseNode {
  static get type() { return 'SunShadow'; }
  /** What is drawn now (tiers.ts), and what there is room for: a page that starts on `low` keeps to two small squares; any other has room for all, so that it can step down and up again without new shaders. */ set!: Tier['shade']; private room: Tier['shade']; private uSize = uniform(1); private uNine = uniform(1); map: THREE.RenderTarget; cams: THREE.OrthographicCamera[] = []; /** Per square: middle x and y seen from the sun, half side, metres of push along the normal. */ at: THREE.Vector4[] = []; /** Per square: height of the camera, depth of its box. */ deep: THREE.Vector4[] = [];
  R = new THREE.Vector3(1, 0, 0); U = new THREE.Vector3(0, 1, 0); S = new THREE.Vector3(0, 0, 1); private atN: any; private deepN: any; private uR = uniform(this.R); private uU = uniform(this.U); private uS = uniform(this.S); strength = uniform(1); private age: number[] = []; private aim = new THREE.Vector3(9, 9, 9); private turn = 0; private state: any; passes = 0; push = 2.5;
  constructor(light: THREE.DirectionalLight, private ctx: Ctx, quality: Quality) {
    super(light); (this as any).updateBeforeType = 'none'; const room = this.room = (BARE.high ? BARE : TIERS)[quality === 'low' ? 'low' : 'high'].shade, n = room.half.length, s = room.size, rev = (ctx.renderer as any).reversedDepthBuffer === true, D: any = THREE.DepthTexture;
    const d = new D(s, s, THREE.FloatType, undefined, undefined, undefined, undefined, undefined, undefined, undefined, n); d.compareFunction = rev ? THREE.GreaterEqualCompare : THREE.LessEqualCompare; d.magFilter = d.minFilter = THREE.LinearFilter; d.name = 'Sun shadow';
    this.map = new THREE.RenderTarget(s, s, { count: 0, depth: n, useArrayDepthTexture: true } as any); this.map.depthTexture = d;
    for (let i = 0; i < n; i++) { const c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); c.name = `Sun ${i}`; this.cams.push(c); this.at.push(new THREE.Vector4(0, 0, room.half[i], 0)); this.deep.push(new THREE.Vector4(0, 1, 0, 0)); this.age.push(1e6); }
    this.tune(quality);
    // both faces cast: houses without a floor would let a line of light through at their feet if only their backs did
    Object.defineProperty((this as any).getShadowMaterial(), 'side', { get: () => THREE.DoubleSide, set() { } });
  }
  /** Other squares, from the next picture on. Those no longer wanted shrink to nothing, and then no pixel looks into them. */
  tune(q: Quality) { const s = TIERS[q].shade, r = this.room; this.set = s.half.length > r.half.length || s.size > r.size ? r : s; this.uSize.value = this.set.size; this.uNine.value = this.set.taps === 9 ? 1 : 0; this.map.viewport.set(0, 0, this.set.size, this.set.size); this.age.fill(1e6); for (let i = this.set.half.length; i < this.at.length; i++) this.at[i].set(0, 0, 1e-6, 0); }
  /** Draws what is due. Call once a frame, before the picture itself. eye height lets the far squares grow when flying. */
  draw(dir: THREE.Vector3) {
    const { ctx, set } = this, { renderer, scene, camera } = ctx as any, n = set.half.length; this.passes = 0; if (!this.strength.value) return;
    if (dir.dot(this.aim) < .9999985 || this.aim.x > 2) { this.aim.copy(dir); this.S.copy(dir); this.R.set(0, 1, 0).cross(dir).normalize(); this.U.copy(dir).cross(this.R).normalize(); this.age.fill(1e6); }
    for (let i = 0; i < n; i++) this.age[i]++; const todo: number[] = TODO; todo.length = 0; todo.push(0); let worst = 0, w = 1; for (let i = 1; i < n; i++) { if (this.age[i] > 1e5) todo.push(i); else { const q = this.age[i] / set.each[i]; if (q >= w) { w = q; worst = i; } } } if (worst && todo.length === 1) todo.push(worst);
    const high = Math.max(0, camera.position.y - ctx.world.height(camera.position.x, camera.position.z) - 12), e = camera.matrixWorld.elements, fl = Math.hypot(e[8], e[10]) || 1, fx = -e[8] / fl, fz = -e[10] / fl, drop = high > 0 ? Math.min(1, high / 40) : 0;
    this.state = resetRendererAndSceneState(renderer, scene, this.state); scene.overrideMaterial = (this as any).getShadowMaterial(); renderer.setClearColor(0, 0); const sh = (this as any).shadow;
    for (const i of todo) {
      this.age[i] = 0; this.passes++; const grow = high > 0 ? 1.25 ** Math.round(Math.log(1 + high / (30 + set.half[i] * .5)) / Math.log(1.25)) : 1, half = set.half[i] * grow, ah = half * set.ahead[i], px = camera.position.x + fx * ah, pz = camera.position.z + fz * ah, py = camera.position.y - 1.6 - high * drop, cell = half * 2 / set.size;
      V.set(px, py, pz); const x = Math.round(V.dot(this.R) / cell) * cell, y = Math.round(V.dot(this.U) / cell) * cell, z = V.dot(this.S), up = Math.min(3200, 340 / Math.max(.06, dir.y) + half * 1.2), down = half * 1.6 / Math.max(.2, Math.sqrt(Math.max(0, 1 - dir.y * dir.y)) + .2) + 60 + half * .8, near = z + up;
      const c = this.cams[i]; c.left = -half; c.right = half; c.top = half; c.bottom = -half; c.near = 0; c.far = up + down; B.makeBasis(this.R, this.U, this.S); c.quaternion.setFromRotationMatrix(B); c.position.set(0, 0, 0).addScaledVector(this.R, x).addScaledVector(this.U, y).addScaledVector(this.S, near); c.updateProjectionMatrix(); c.updateMatrixWorld();
      this.at[i].set(x, y, half, cell * this.push); this.deep[i].set(near, up + down, 0, 0); sh.camera = c; renderer.setRenderObjectFunction((this as any).getShadowRenderObjectFunction(renderer, sh)); scene.overrideMaterial = (this as any).getShadowMaterial(); renderer.setRenderTarget(this.map, i); const nm = scene.name; scene.name = c.name; renderer.render(scene, c); scene.name = nm;
    }
    restoreRendererAndSceneState(renderer, scene, this.state); this.turn++;
  }
  updateBefore() { /* drawn by draw() */ }
  setup(builder: any) {
    const n = this.room.half.length, size = this.uSize, k = 1 / this.room.size, rev = (this.ctx.renderer as any).reversedDepthBuffer === true, at = this.atN ??= uniformArray(this.at, 'vec4'), deep = this.deepN ??= uniformArray(this.deep, 'vec4'), tex = this.map.depthTexture;
    const look = (uv: any, z: any, layer: any) => texture(tex, uv).depth(layer).compare(z);
    // smooth tent filters after Castano, "Shadow mapping summary": 4 taps for 3 x 3 texels, 9 taps for 5 x 5
    const soft = (uv: any, z: any, layer: any) => {
      const p = uv.mul(size).toVar(), b = floor(p.add(.5)).toVar(), s = p.add(.5).sub(b).toVar(), o = b.sub(.5).toVar(), out = float(0).toVar(), few = () => { out.assign(four(s, o, z, layer)); }; if (this.room.taps === 9) If(this.uNine.greaterThan(.5), () => { out.assign(nine(s, o, z, layer)); }).Else(few); else few(); return out;
    };
    const four = (s: any, o: any, z: any, layer: any) => { const w0 = s.mul(-2).add(3), w1 = s.mul(2).add(1), a0 = s.oneMinus().add(1).div(w0).sub(1), a1 = s.div(w1).add(1); return look(o.add(a0).mul(k), z, layer).mul(w0.x).mul(w0.y).add(look(o.add(vec2(a1.x, a0.y)).mul(k), z, layer).mul(w1.x).mul(w0.y)).add(look(o.add(vec2(a0.x, a1.y)).mul(k), z, layer).mul(w0.x).mul(w1.y)).add(look(o.add(a1).mul(k), z, layer).mul(w1.x).mul(w1.y)).div(16); };
    const nine = (s: any, o: any, z: any, layer: any) => {
      const w = [s.mul(-3).add(4).toVar(), vec2(7).toVar(), s.mul(3).add(1).toVar()], a = [s.mul(-2).add(3).div(w[0]).sub(2).toVar(), s.add(3).div(w[1]).toVar(), s.div(w[2]).add(2).toVar()]; let sum: any = null;
      for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { const t = look(o.add(vec2(a[i].x, a[j].y)).mul(k), z, layer).mul(w[i].x).mul(w[j].y); sum = sum ? sum.add(t) : t; } return sum.div(144);
    };
    return Fn((b: any) => {
      (this as any).setupShadowPosition(b); const p = shadowPositionWorld.toVar(), L = vec3(dot(p, this.uR), dot(p, this.uU), dot(p, this.uS)).toVar(), N = vec3(dot(normalWorld, this.uR), dot(normalWorld, this.uU), dot(normalWorld, this.uS)).toVar(), out = float(1).toVar();
      const slope = N.z.mul(N.z).oneMinus().max(0).sqrt().add(.12).toVar(); // little push where the sun is overhead, more where it grazes
      const pick = int(n).toVar(), edge = float(0).toVar(); for (let i = n - 1; i >= 0; i--) { const q = at.element(i), f = max(abs(L.x.sub(q.x)), abs(L.y.sub(q.y))).div(q.z).toVar(); If(f.lessThan(.985), () => { pick.assign(i); edge.assign(f); }); }
      const one = (k: any) => { const q = at.element(k), d = deep.element(k), l = L.add(N.mul(q.w.mul(slope))).toVar(), uv = vec2(l.x.sub(q.x), q.y.sub(l.y)).div(q.z).mul(.5).add(.5), z = d.x.sub(l.z).sub(q.w.mul(.06)).div(d.y); return soft(uv, rev ? z.oneMinus() : z, k); };
      If(pick.lessThan(n), () => { out.assign(one(pick)); If(edge.greaterThan(.86), () => { const f = smoothstep(.86, .985, edge), next = float(1).toVar(); If(pick.lessThan(n - 1), () => { next.assign(one(pick.add(1))); }); out.assign(mix(out, next, f)); }); });
      const v = mix(float(1), out, this.strength).toVar(); return b.material.receivedShadowNode ? b.material.receivedShadowNode(v) : v;
    })();
  }
  dispose() { this.map.dispose(); (this as any).disposeShadowMaterial(); super.dispose(); }
}
const V = new THREE.Vector3(), B = new THREE.Matrix4(), TODO: number[] = [];
