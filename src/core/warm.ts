/** Nobody waits for the graphics card. Making a shader takes it 50 to 400 ms the first time, and three.js stands still for that long in the middle of the ride. Here
 *  - shaders are made in the background; a thing is left out of the picture until its shader is there,
 *  - everything that comes into the scene is given to the card within a few frames, long before it comes into view: its shaders (also the shadow's) and its data,
 *  - while somebody is looking, writing new shaders gets a few milliseconds a frame, their pictures and all other data go over a few megabytes at a time, and nothing shows before all of it is there; core/world.ts asks `holds` and leaves the old thing standing until then,
 *  - no picture is held up for long, because a tap waits until it is done: one shader is written in several pieces (`write`), those that the card has finished are taken over one by one (WebGL 2, `done`), and behind the title only what is on its way is drawn (`titled`),
 *  - WebGL 2: a large mesh goes over in pieces, for it can only be sent from the page and the page stands still meanwhile (the houses of one tile are up to 16 MB),
 *  - on phones a feature can have shaders made for things that turn up only later in the ride (`early`),
 *  - things that never change are not asked every frame whether they have,
 *  - shaders that nobody uses at the moment are kept, and what three.js notes about things that are gone is thrown away (it would keep that for ever). */
import { BufferAttribute, BufferGeometry, Group, Mesh, type Material, type Object3D, type Texture } from 'three'; import type { Ctx } from './types'; import { lean } from './image'; import { kinds } from './order';
/** Less than nothing of a mesh: three.js then sends everything but does not draw. */
const NONE = { start: 0, count: -1, materialIndex: 0 };
/** WebGL 2: lists longer than this go over in pieces. */ const PIECE = 4e5; /** Bytes of pictures a frame while somebody looks. */ const PICTURES = () => lean.on ? 2e6 : 8e6;
/** A list on its way: where it goes, what is still to come. */ interface Bit { buffer: any; array: any; at: number }
/** A kind on its way: one thing of it, which passes know it, which of them (1 picture, 2 shadow) lacked something this time, the pictures it needs. */ interface Young { o: Object3D; kind: string; main: boolean; sun: boolean; age: number; miss: number; need: Texture[] }
export class Warm {
  /** Shaders on their way. */ pending = 0; made = 0; private under = new Set<number>(); /** True while a frame is being drawn. */ private drawing = false; private known = new WeakSet<Object3D>(); private kinds = new Set<string>(); /** What does not show yet, by kind; the kind of a thing; those it is the turn of; the passes of this frame; the milliseconds spent on them. */ private young = new Map<string, Young>(); private kindOf = new WeakMap<Object3D, string>(); private cur = new Map<Object3D, Young>(); private ran = { main: false, sun: false }; private spent = 0; /** Frames in a row that had no time for them. */ private lazy = 0; private ups: { t: any; k: number }[] = []; private asked = new WeakSet<Texture>();
  /** Things whose shader is new; things that only need to be sent over. */ private fresh: Young[] = []; private rest: Object3D[] = []; private due = new Set<Object3D>(); private now: Object3D[] = []; private pipe: any = null; private clip: any = null; private cam: any = null; private tick = 0; private r: any; private bits: Bit[] = []; /** WebGL 2: shaders the card is through with; asking for the names in them makes the page wait for the card, so a few a frame. n: the numbers in `under`. */ private ripe: { o: any; p: any; n: number[] }[] = []; private finish: ((o: any, p: any) => void) | null = null; /** The shader being written now, piece by piece. */ private job: { o: any; key: any; b: any; g: Generator<void>; tick: number } | null = null; /** The thing being sent now; things whose lists are not all over yet. */ private sent: Object3D | null = null; private slow: Object3D[] = []; private box: Group | null = null;
  constructor(private ctx: Ctx) {
    // a picture marked as new before it is here (its `image` still null) would end three.js's drawing of the whole frame, and light/index.ts would draw plainly from then on: it stays an empty one until it comes
    const T = (ctx.renderer as any)._textures, up = T.updateTexture; T.updateTexture = function (t: any, o?: any) { if (t.image === null && t.version && !t.isRenderTargetTexture && !t.isStorageTexture && !t.isExternalTexture) t.version = 0; return up.call(this, t, o); };
    const r = this.r = ctx.renderer as any, P = r._pipelines, N = r._nodes, O = r._objects, scene = ctx.scene as any; if (!P?._getRenderPipeline || !N?.getForRender || !O?.createRenderObject) { console.warn('warm: another three.js than expected; shaders are made when they are needed'); return; }
    // shaders in the background. Behind the title for everything, afterwards for what stands in the scene: a missing last pass would leave the screen black
    const make = P._getRenderPipeline; P._getRenderPipeline = (o: any, v: any, f: any, key: string, promises: any) => {
      let list: Promise<void>[] | null = null; if (promises === null && this.drawing && P.get(o).pipeline === undefined && (o.scene === scene || (ctx as any).curtain || this.titled)) promises = list = []; const p = make.call(P, o, v, f, key, promises); this.made++;
      if (list) for (const q of list) { const n = this.made; this.pending++; this.under.add(n); q.finally(() => { const w = this.ripe.find(w => w.p === p); if (w) w.n.push(n); else { this.pending--; this.under.delete(n); } }); } if (o.scene === scene) { p.usedTimes++; v.usedTimes++; f.usedTimes++; } return p; };
    const look = N.getForRender; N.getForRender = (o: any) => { const s = look.call(N, o); if (o.isRenderObject && o.scene === scene && !s.kept) { s.kept = true; s.usedTimes++; } return s; };
    const G = r.backend, whole = G?._completeCompile; if (whole && !G.isWebGPUBackend) { let now = false; const link = G.createRenderPipeline; this.finish = (o, p) => whole.call(G, o, p); G.createRenderPipeline = (o: any, l: any) => { now = l === null; try { link.call(G, o, l); } finally { now = false; } }; G._completeCompile = (o: any, p: any) => { if (now || (ctx as any).curtain) whole.call(G, o, p); else this.ripe.push({ o, p, n: [] }); }; }
    // things marked `static` (all of a tile, bridges, landmarks) are looked through for changes every sixteenth time only; in between they get what all share (core/uniform.ts) and are drawn: that halves the work of a draw
    const turn = N.needsRefresh, ALL = 2, SHARED = 1; N.needsRefresh = (o: any) => { const still = o.object.static === true, due = o.era !== r.era; if (!due) { if (!still) return turn.call(N, o); if (o.rounds > 0) { o.rounds--; return SHARED; } } o.era = r.era; const v = turn.call(N, o); o.rounds = still && v === ALL ? 15 + o.id % 5 : 0; return /* a new era: core/slim.ts or features/light/lamps.ts has put one picture in place of another, and three.js does not notice that where a material has no nodes: look again */ due ? ALL : v; };
    // a few numbers changed here and there in a small buffer: one call for the whole buffer is cheaper than one for each
    const B = r.backend, send = B?.updateBinding; if (send && B.isWebGPUBackend) B.updateBinding = (b: any) => { if (b.updateRanges?.length > 1 && b.buffer.byteLength <= 2048) b.clearUpdateRanges(); send.call(B, b); };
    // WebGL 2: only room is made for a large list; `pour` fills it. The thing does not show until then
    const U = B.isWebGPUBackend ? null : B.attributeUtils; if (U?._createBuffer) { const make = U._createBuffer; U._createBuffer = (gl: any, kind: number, array: any, usage: number) => { if (!this.sent || usage !== gl.STATIC_DRAW || !(array.byteLength > PIECE)) return make.call(U, gl, kind, array, usage); const buffer = make.call(U, gl, kind, array.byteLength, usage); this.bits.push({ buffer, array, at: 0 }); return buffer; }; const end = U.destroyAttribute; U.destroyAttribute = (a: any) => { const k = a.isInterleavedBufferAttribute ? a.data : a; if (this.bits.length && B.has(k)) { const { bufferGPU } = B.get(k); this.bits = this.bits.filter(q => q.buffer !== bufferGPU); } end.call(U, a); }; } kinds(r);
    // the things whose turn it is: first the shader is written, then the pictures go over, then the rest, then the card translates it
    const draw = r._renderObjectDirect; r._renderObjectDirect = (object: any, material: any, sc: any, camera: any, lights: any, group: any, clip: any, pass: any) => {
      const c = sc === scene && !this.open ? this.cur.get(object) : undefined; if (!c) { this.sent = !this.open && this.due.has(object) ? object : null; draw.call(r, object, material, sc, camera, lights, group, clip, pass); this.sent = null; return; }
      const bit = camera === ctx.camera ? 1 : 2, o = O.get(object, material, sc, camera, lights, r._currentRenderContext, clip, pass), t = performance.now(); if (!o.begun && this.spent > this.limit || o.written && this.ups.some(u => c.need.includes(u.t))) { c.miss |= bit; return; }
      if (!o.written) { if (!this.write(N, o, t)) { c.miss |= bit; this.spent += performance.now() - t; return; } o.written = true; for (const g of o.getNodeBuilderState().bindings) for (const b of g.bindings) if (b.isSampledTexture) this.ask(b.textureNode?.value ?? b.texture, c); c.miss |= bit; } else { this.sent = object; draw.call(r, object, material, sc, camera, lights, group, clip, pass); this.sent = null; if (!P.isReady(o) || this.short(object)) c.miss |= bit; if (o.begun) return; o.begun = true; }
      this.spent += performance.now() - t; };
    const note = O.createRenderObject; O.createRenderObject = (...q: any[]) => { const o = note.apply(O, q); if (o.scene !== scene) return o; const g = o.geometry, gone = () => { if (o.geometry === g) o.dispose(); }, end = o.onDispose; g.addEventListener('dispose', gone); o.onDispose = () => { g.removeEventListener('dispose', gone); o.onDispose = () => {}; end(); }; return o; };
  }
  /** Writes a shader (NodeBuilder.build of three.js) in pieces, as many as fit into this frame: whole, a big one takes a phone half a second. One after the other, always within the drawing of the thing itself, so that all else is as it was. True: it is written, or three.js should do it in one go. */
  private write(N: any, o: any, t: number) {
    const key = N.getForRenderCacheKey(o), had = N.get(o).nodeBuilderState || N.nodeBuilderCache.has(key); if (had) return true; let j = this.job; if (j && (j.o !== o || j.key !== key)) { if (j.o !== o && this.tick - j.tick < 4) return false; j = null; }
    try { if (!j) { const b = N._createNodeBuilder(o, o.material); j = this.job = { o, key, b, g: pieces(b), tick: 0 }; } j.tick = this.tick; do if (j.g.next().done) { this.job = null; const s = N._createNodeBuilderState(j.b); if (!j.b.objectSpecific) N.nodeBuilderCache.set(key, s); s.usedTimes++; N.get(o).nodeBuilderState = s; return true; } while (this.spent + performance.now() - t < this.limit); return false; } catch { this.job = null; return true; }
  }
  /** ms a frame for shaders. Behind the title as much as the rest of the frame takes: on a slow phone nothing would ever get done otherwise. */
  private get limit() { return this.titled ? Math.min(45, Math.max(14, this.used)) : this.hurry ? 10 : 3; } private used = 0;
  /** Is every shader there that has been asked for? */
  get idle() { return this.pending === 0 && !this.ripe.length && !this.fresh.length && !this.now.length && !this.cur.size && !this.ups.length && !this.bits.length; }
  /** To be asked from now on, once a frame: is everything on the card that is in the scene at this moment? What comes in later does not count. */
  since() {
    this.scan(); const on = () => [...this.fresh.map(y => y.o), ...[...this.cur.values()].map(y => y.o), ...this.rest, ...this.now, ...this.slow], all = new Set<Object3D>(on()); let last = 0, wait = 2;
    return () => { if (all.size) { for (const o of on()) if (all.has(o)) return false; all.clear(); } if (wait) { wait--; last = this.made; return false; } for (const n of this.under) if (n <= last) return false; return true; };
  }
  /** Nobody can see how the picture comes together: everything at once. */ private get open() { return !!(this.ctx as any).curtain; }
  /** The title still stands before the picture (main.ts): somebody looks, but not at this. */ private get titled() { return !!(this.ctx as any).titled; }
  /** The flight waits for the street below (main.ts), or for the first look at the city. */ private get hurry() { return this.titled || !!(this.ctx as any).hurry; }
  /** Set once everything is loaded: new things are rare from then on, tiles tell of theirs. */ settled = false;
  /** Things still to be sent. */ get left() { return this.fresh.length + this.rest.length; }
  /** Is something of this not on the card yet? */
  holds(root: Object3D) { if (this.open || !this.young.size && !this.due.size) return false; let v = false; root.traverse(o => { v ||= this.hidden(o); }); return v; }
  private hidden(o: Object3D) { return this.due.has(o) || this.young.has(this.kindOf.get(o) as string); }
  /** Looks through (a part of) the scene for things that have not been drawn yet. */
  scan(root: Object3D = this.ctx.scene) { root.traverse(o => { this.meet(o); }); }
  private meet(o: any) { if (!(o.isMesh || o.isPoints || o.isLine) || this.known.has(o) || !o.geometry || !o.material) return; this.known.add(o); const kind = this.kind(o); this.kindOf.set(o, kind); if (this.kinds.has(kind)) { this.rest.push(o); this.due.add(o); } else { this.kinds.add(kind); const y = { o, kind, main: false, sun: !o.castShadow, age: 0, miss: 0, need: [] }; this.young.set(kind, y); this.fresh.push(y); } }
  private kind(o: any) { let k = `${o.receiveShadow}${o.castShadow}${!!o.isInstancedMesh}${!!o.isSkinnedMesh}`; for (const m of Array.isArray(o.material) ? o.material : [o.material]) k += m.uuid; for (const n in o.geometry.attributes) k += n; return k; }
  /** Before the frame is drawn: what goes along this time. n: things with new shaders, bytes: of the others; used: milliseconds this frame has taken already. */
  begin(n: number, bytes: number, used = 0) {
    this.drawing = true; this.used = used; this.reap(); const d = this.r.drawingPipeline; if (d && d !== this.pipe) this.hook(d); if (this.tick++ % (this.settled ? 90 : 8) === 0) this.scan(); this.now.length = 0;
    this.spent = used > 4 && !this.hurry && this.lazy++ < 2 ? used : this.lazy = 0; this.ran.main = this.ran.sun = false; this.send(this.open ? 1e9 : PICTURES() * (this.hurry ? 3 : 1)); if (this.bits.length || this.slow.length) bytes = this.pour(this.open ? 1e9 : bytes); const scene = this.ctx.scene, cur = this.cur;
    if (this.open) { if (cur.size) { this.fresh.unshift(...cur.values()); cur.clear(); } while (n > 0 && this.fresh.length) { const y = this.fresh.shift()!; this.young.delete(y.kind); if (attached(y.o, scene)) { this.now.push(y.o); n--; } } }
    else { while (cur.size < (this.hurry ? 24 : 6) && this.fresh.length) { const y = this.fresh.shift()!; cur.set(y.o, y); }
      for (const y of [...cur.values()]) { y.miss = 0; if (attached(y.o, scene)) continue; cur.delete(y.o); const o = this.rest.find(o => this.kindOf.get(o) === y.kind && attached(o, scene)); if (o) cur.set(o, { ...y, o, main: false, sun: !o.castShadow, age: 0 }); else { this.young.delete(y.kind); this.kinds.delete(y.kind); } } }
    if (this.rest.length) { let k = 0; for (const o of this.rest as Mesh[]) { if (!attached(o, scene)) { this.due.delete(o); continue; } if (bytes <= 0 || this.now.length > 60 || cur.has(o) || this.young.has(this.kindOf.get(o)!)) { this.rest[k++] = o; continue; } bytes -= size(o) + 4000; this.now.push(o); } this.rest.length = k; }
  }
  end() {
    this.drawing = false; for (const o of this.now) if (this.short(o)) this.slow.push(o); else this.due.delete(o); this.now.length = 0;
    for (const y of this.cur.values()) { if (this.ran.main && !(y.miss & 1)) y.main = true; if (this.ran.sun && !(y.miss & 2) || ++y.age > 60 && !this.ran.sun) y.sun = true; if (y.main && y.sun || y.age > 600) { this.young.delete(y.kind); this.due.delete(y.o); this.cur.delete(y.o); } } // (sixty frames without a shadow: there are none at the moment)
  }
  /** Takes over what the card has finished, for a few ms. */
  private reap() { if (!this.ripe.length || !this.finish) return; const t = performance.now(), most = this.titled ? 12 : this.hurry ? 6 : 2; do { const w = this.ripe.shift()!; try { this.finish(w.o, w.p); } catch (e) { console.warn('warm:', e); } for (const n of w.n) { this.pending--; this.under.delete(n); } } while (this.ripe.length && performance.now() - t < most); }
  /** Is part of its lists still missing on the card? */
  private short(o: any) { if (!this.bits.length) return false; const b = this.r.backend, g = o.geometry; for (const a of [g.index, ...Object.values(g.attributes)] as any[]) if (a) { const k = a.isInterleavedBufferAttribute ? a.data : a; /* only `has` may ask: `get` would leave an empty note, and three.js would then take the list for sent */ if (b.has(k) && this.bits.some(q => q.buffer === b.get(k).bufferGPU)) return true; } return false; }
  /** Sends the next pieces; returns how many bytes may still go. */
  private pour(bytes: number) {
    const gl = this.r.backend.gl; while (this.bits.length && bytes > 0) { const q = this.bits[0], w = q.array.BYTES_PER_ELEMENT, n = Math.min(q.array.length - q.at, Math.ceil(bytes / w)); gl.bindBuffer(gl.COPY_WRITE_BUFFER, q.buffer); gl.bufferSubData(gl.COPY_WRITE_BUFFER, q.at * w, q.array, q.at, n); q.at += n; bytes -= n * w; if (q.at >= q.array.length) this.bits.shift(); } gl.bindBuffer(gl.COPY_WRITE_BUFFER, null);
    this.slow = this.slow.filter(o => this.short(o) || (this.due.delete(o), false)); return bytes;
  }
  /** Phones: has the shaders made for something that is not there yet. `lists` as the real thing has them, in the same order: kind of array, numbers each, whether they count as 0..1. `made`: a finished mesh instead. */
  early(what: Material | Mesh, lists: Record<string, [new (n: number) => any, number, boolean?]> = {}, shade = false) {
    if (!lean.on) return; let o = what as Mesh; if (!o.isObject3D) { const g = new BufferGeometry(); for (const [n, [A, size, norm]] of Object.entries(lists)) g.setAttribute(n, new BufferAttribute(new A(size * 3), size, !!norm)); g.setIndex([0, 1, 2]); o = new Mesh(g, what as Material); o.receiveShadow = true; } o.castShadow ||= shade; o.visible = false; if (!this.box) { this.box = new Group(); this.box.name = 'early'; this.ctx.scene.add(this.box); } this.box.add(o);
  }
  private ask(t: any, y?: Young) { if (t && this.ups.some(u => u.t === t)) y?.need.push(t); if (!t || this.asked.has(t) || !t.version || t.isRenderTargetTexture || t.isDepthTexture || t.isFramebufferTexture || t.isStorageTexture || t.isVideoTexture || t.isExternalTexture || t.image?.complete === false) return; this.asked.add(t); if (!this.r._textures.get(t).initialized) { this.ups.push({ t, k: 0 }); y?.need.push(t); } }
  /** Is this picture still going over? */ sending(t: Texture) { return this.ups.some(u => u.t === t); }
  /** Sends a picture over in pieces, before anything asks for it. */
  bring(t: Texture) { this.ask(t); return new Promise<void>(ok => { const look = () => { if (this.ups.some(u => u.t === t)) requestAnimationFrame(look); else ok(); }; look(); }); }
  /** Pictures for the card, so many bytes a frame; big stacks of them layer by layer. Of a stack marked `userData.sparse` only the layers that have been filled. */
  private send(bytes: number) {
    while (this.ups.length && bytes > 0) { const u = this.ups[0], { t } = u, i = t.image ?? {}, d = i.depth ?? 1, all = i.data?.byteLength ?? (i.width ?? 0) * (i.height ?? 0) * 4 * d; if (t.userData.sparse) { if (!t.layerUpdates.size) t.addLayerUpdate(0); u.k = d; bytes -= all / d * t.layerUpdates.size; } else if (t.isDataArrayTexture && d > 1 && all > (lean.on ? PICTURES() : 6e6) && !this.open && (u.k || !t.layerUpdates.size)) { const n = Math.max(1, Math.floor(bytes / (all / d))); for (let q = 0; q < n && u.k < d; q++) t.addLayerUpdate(u.k++); t.needsUpdate = true; bytes -= n * all / d; } else { u.k = d; bytes -= all; if (t.layerUpdates?.size) { t.clearLayerUpdates(); t.needsUpdate = true; } }
      this.r._textures.updateTexture(t); if (u.k >= d) this.ups.shift(); }
  }
  private hook(d: any) {
    this.pipe = d; const begin = d.begin, finish = d.finishRenderList; d.begin = (c: any, x: any) => { this.cam = c; this.clip = x.clippingContext; begin.call(d, c, x); };
    // none of its triangles are drawn, but the card gets everything else
    d.finishRenderList = (l: any) => { if (l.scene === this.ctx.scene && l.camera === this.cam) {
      const main = this.cam === this.ctx.camera, push = (o: any) => { if (!o.layers.test(this.cam.layers) || main && o.material.userData?.shadowOnly) return; for (const m of Array.isArray(o.material) ? o.material : [o.material]) d.pushRenderItem(l, o, o.geometry, m, 0, 0, NONE, this.clip); };
      if (!this.open && (!this.settled || this.young.size || this.due.size)) for (const a of [l.opaque, l.transparent, l.transparentDoublePass] as any[][]) { let k = 0; for (const e of a) { const o = e.object; if (!this.known.has(o)) this.meet(o); if (!this.hidden(o)) a[k++] = e; } a.length = this.titled && !(this.ctx as any).flyable ? 0 : k; }
      for (const o of this.now) push(o); this.ran[main ? 'main' : 'sun'] = true; if (!this.open) for (const y of this.cur.values()) if (main ? !y.main : !y.sun) push(y.o);
    } finish.call(d, l); };
  }
}
/** NodeBuilder.build() of three.js 0.188, with a stop after each piece. */
function* pieces(b: any): Generator<void> {
  b.prebuild(); yield; for (const stage of ['setup', 'analyze', 'generate']) { b.setBuildStage(stage); if (b.context.position?.isNode) { b.flowNodeFromShaderStage('vertex', b.context.position); yield; } for (const kind of ['fragment', 'vertex', 'compute']) { b.setShaderStage(kind); for (const n of b.flowNodes[kind]) { b.setBuildStage(stage); b.setShaderStage(kind); if (stage === 'generate') b.flowNode(n); else n.build(b); yield; } } }
  b.setBuildStage(null); b.setShaderStage(null); b.buildCode(); yield; b.buildUpdateNodes();
}
function attached(o: Object3D | null, root: Object3D) { while (o && o !== root) o = o.parent; return !!o; }
function size(o: Mesh) { let n = o.geometry.index?.array.byteLength ?? 0; for (const a of Object.values(o.geometry.attributes) as any[]) n += (a.data ?? a).array.byteLength; return n; }
