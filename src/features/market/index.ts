/** Fruit stands, food carts, tables, racks of clothes: Mission Street, 24th Street, Stockton Street and a few other places. Where: pipeline/x_market.py; what: layout.ts; models: tools/market/. See docs/market.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { json } from '../../core/net'; import type { Solid } from '../../core/world'; import { KERB, T, type TileData } from '../../core/tile'; import { picture } from '../../core/picture';
import { load, Sink, type Kit } from './kit'; import { layout, type Item, type Module } from './layout'; import { materials, SLOTS } from './material'; import { Folk } from './folk';
/** By quality: near versions at once, metres up to which they are used, corners put together in one frame. */
const Q = { high: { slots: 8, reach: 15, work: 2600 }, mid: { slots: 5, reach: 10, work: 1800 }, low: { slots: 3, reach: 6.5, work: 1200 } }, V = 15000, I = 60000, GV = 40, GI = 60, PUFFS = 6, STEAM = 8, POOLS = 8;
let kit: Kit, mats: ReturnType<typeof materials>, folk: Folk, all = new Map<string, Module[]>(), here: Module[] = [], solids = new Map<Module, Solid[]>(), full = new Map<Solid, number>(), known = new WeakMap<object, Set<Module>>(), tick = 0, hour = 12;
const slots: (Module | null)[] = Array(SLOTS).fill(null), sinks: Sink[] = [], panes: Sink[] = [], root = new THREE.Group(); let pool: THREE.Mesh, windows: THREE.Mesh, steam: THREE.Mesh, src: THREE.InstancedBufferAttribute, puffing = '', ax = 0, az = 0, anchored = false;
/** The slot being filled: how far it is. */ const job = { slot: -1, op: 0 }; export const stats = { ms: 0, worst: 0, tile: 0, near: 0, corners: 0, /** Things that had to leave some crates coarse. */ full: 0 };
const open = (m: Module) => hour >= m.from && hour < m.to || hour + 24 >= m.from && hour + 24 < m.to;
const NAMES: [string, 'pos' | 'nor' | 'paint' | 'uv' | 'id', number, boolean][] = [['position', 'pos', 3, false], ['nor', 'nor', 4, true], ['paint', 'paint', 4, true], ['uv', 'uv', 2, true], ['own', 'id', 4, true]];
function mesh(s: Sink, mat: THREE.Material, name: string, cut: boolean) { const g = new THREE.BufferGeometry(); for (const [n, k, size, norm] of NAMES) g.setAttribute(n, new THREE.BufferAttribute(cut ? s[k].slice(0, s.v * size) : s[k], size, norm)); g.setIndex(new THREE.BufferAttribute(cut ? s.v < 65536 ? new Uint16Array(s.ix.subarray(0, s.i)) : s.ix.slice(0, s.i) : s.ix, 1)); const m = new THREE.Mesh(g, mat); m.name = name; m.receiveShadow = true; return m; }
/** The big arrays every near version has its stretch of. */
function basin(n: number, v: number, i: number, mat: THREE.Material, name: string, into: Sink[]) {
  const s = Sink.of(n * v, n * i, false); for (let k = 0; k < n; k++) { const a = new Sink(s.pos.subarray(k * v * 3, (k + 1) * v * 3), s.nor.subarray(k * v * 4, (k + 1) * v * 4), s.paint.subarray(k * v * 4, (k + 1) * v * 4), s.uv.subarray(k * v * 2, (k + 1) * v * 2), s.id.subarray(k * v * 4, (k + 1) * v * 4), s.ix.subarray(k * i, (k + 1) * i), k * v); into.push(a); }
  const m = mesh(s, mat, name, false); for (const a of Object.values(m.geometry.attributes)) (a as THREE.BufferAttribute).setUsage(THREE.StreamDrawUsage); m.geometry.index!.setUsage(THREE.StreamDrawUsage); m.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); m.frustumCulled = false; m.matrixAutoUpdate = false; m.visible = false; root.add(m); return m;
}
/** Tells the card which stretch of a pool is new; stretches not sent yet stay in the list. */
function send(m: THREE.Mesh, k: number, v: number, i: number, used: number, ix: number) { const g = m.geometry; for (const [n, , size] of NAMES) { const a = g.attributes[n] as THREE.BufferAttribute; a.addUpdateRange(k * v * size, used * size); a.needsUpdate = true; } const a = g.index!; a.addUpdateRange(k * i, ix); a.needsUpdate = true; }
function free(k: number) { const m = slots[k]; if (m) m.slot = -1; slots[k] = null; mats.taken.array[k] = -1; const a = sinks[k]; if (job.slot === k) job.slot = -1; a.ix.fill(0, 0, a.i); panes[k].ix.fill(0, 0, panes[k].i); emptied.push(k); }
/** Slots whose triangles must vanish from the card: one a frame. */ const emptied: number[] = [];
function place(m: Module, d: TileData) {
  const P = m.place, c = Math.cos(P.yaw), s = Math.sin(P.yaw), z = m.kind === 'stand' ? .6 : 0, X = m.mx + z * s, Z = m.mz + z * c, h = (a: number, b: number) => d.height(X + a * c + b * s, Z - a * s + b * c); P.sx = (h(.7, 0) - h(-.7, 0)) / 1.4; P.sz = (h(0, .5) - h(0, -.5)); P.y = h(0, 0) + KERB - m.dx * P.sx - z * P.sz;
}
/** Which things are shown finely. */
function choose(ctx: Ctx) {
  const c = ctx.camera.position, q = Q[ctx.quality]; for (let k = 0; k < SLOTS; k++) { const m = slots[k]; if (m && (Math.hypot(m.mx - c.x, m.mz - c.z) > q.reach + 3 || !open(m) || k >= q.slots || !here.includes(m))) free(k); }
  if (job.slot >= 0 || emptied.length) return; let k = -1; for (let i = 0; i < q.slots; i++) if (!slots[i]) { k = i; break; } let best: Module | null = null, d0 = q.reach, worst = -1, d1 = 0;
  for (const m of here) { const d = Math.hypot(m.mx - c.x, m.mz - c.z); if (m.slot < 0) { if (d < d0 && open(m)) { d0 = d; best = m; } } else if (d > d1) { d1 = d; worst = m.slot; } } if (!best) return; if (k < 0) { if (worst >= 0 && d1 > d0 + 3) free(worst); return; }
  if (!anchored || Math.hypot(c.x - ax, c.z - az) > 500) { for (let i = 0; i < SLOTS; i++) if (slots[i]) free(i); ax = Math.round(c.x / T) * T; az = Math.round(c.z / T) * T; anchored = true; for (const o of [pool, windows]) { o.position.set(ax, 0, az); o.updateMatrix(); o.updateMatrixWorld(true); } if (emptied.length) return; }
  slots[k] = best; best.slot = k; job.slot = k; job.op = 0; for (const s of [sinks[k], panes[k]]) { s.v = s.i = 0; s.full = false; s.ox = ax; s.oz = az; s.lamp = best.lamp; }
}
/** Puts the next few pieces of the chosen thing together; the whole thing appears when it is complete. */
function work(ctx: Ctx) {
  if (kit.warm()) return;
  const k = job.slot; if (k < 0) { const e = emptied.pop(); if (e !== undefined) { send(pool, e, V, I, 1, I); send(windows, e, GV, GI, 1, GI); span(); } return; } const m = slots[k]!, s = sinks[k], g = panes[k], end = s.v + Q[ctx.quality].work;
  while (job.op < m.ops.length && s.v < end) { const o = m.ops[job.op++]; s.add(kit, m.place, o, 0); if (o.name === 'fruitcart') g.add(kit, m.place, o, 0, true); }
  if (job.op < m.ops.length) return; job.slot = -1; if (s.full) stats.full++; send(pool, k, V, I, s.v, s.i); if (g.v) send(windows, k, GV, GI, g.v, g.i); mats.taken.array[k] = m.id; span(); stats.corners = s.v;
}
/** Only the slots in use are drawn. */ function span() { let k = SLOTS; while (k > 0 && !slots[k - 1]) k--; pool.geometry.setDrawRange(0, k * I); windows.geometry.setDrawRange(0, k * GI); pool.visible = k > 0; windows.visible = panes.some((p, i) => slots[i] && p.i > 0); }
/** Things one bumps into; nothing falls over. They join the round bodies of their tile (as the parked scooters do), so that walkers go round them too; while a stand is away its bodies have no size. */
function hold(ctx: Ctx) {
  for (const m of here) {
    const near = (ctx.world.slot(m.of.x, m.of.z) as any)?.near, L = solids.get(m)!; if (!near) continue; let set = known.get(near); if (!set) known.set(near, set = new Set()); const on = open(m); for (const s of L) s.r = on ? full.get(s)! : -9; if (set.has(m)) continue; set.add(m);
    for (const s of L) { const k = (Math.floor(s.x / 8) + 4096) * 8192 + Math.floor(s.z / 8) + 4096, l = near.rcell.get(k); if (l) l.push(near.round.length); else near.rcell.set(k, [near.round.length]); near.round.push(s); }
  }
}
/** Where stands are close together nobody may be in the next one: whoever serves goes to the other end, customers stay away. */
function sort(list: Module[]) {
  const at = (m: Module, x: number, z: number) => { const P = m.place, c = Math.cos(P.yaw), s = Math.sin(P.yaw); return [P.x + x * c + z * s, P.z - x * s + z * c]; }; for (const m of list) solids.set(m, m.solids.map(([x, q, r]) => { const [X, Z] = at(m, x, q), s: Solid = { x: X, z: Z, r, kind: 'cafe' }; full.set(s, r); return s; }));
  const free = (m: Module, x: number, z: number) => { const [X, Z] = at(m, x, z); return !list.some(o => o.of !== m.of && Math.abs(o.mx - X) < 3 && Math.abs(o.mz - Z) < 3 && solids.get(o)!.some(s => Math.hypot(s.x - X, s.z - Z) < s.r + .22)); };
  for (const m of list) m.people = m.people.filter(p => { if (free(m, p.x, p.z)) return true; if (m.kind !== 'stand' || p.role !== 'vendor' || !free(m, -p.x, p.z)) return false; p.x = -p.x; return true; });
}
function puffs(ctx: Ctx) {
  const c = ctx.camera.position; let n = 0, key = '', e = 0; if (ctx.quality !== 'low') for (const m of here) { if (n >= STEAM || !m.steam.length || !open(m) || Math.hypot(m.mx - c.x, m.mz - c.z) > 40) continue; key += m.id + ' '; const P = m.place, a = Math.cos(P.yaw), b = Math.sin(P.yaw); for (const [x, y, z] of m.steam) if (n < STEAM) { for (let k = 0; k < PUFFS; k++) src.setXYZW(n * PUFFS + k, P.x + x * a + z * b, P.y + y + x * P.sx + z * P.sz, P.z - x * b + z * a, (k + n * .37) / PUFFS); n++; } }
  e = n * PUFFS; if ((ctx.u as any).night?.value > .02) for (const m of here) { const L = m.lamp; if (e >= n * PUFFS + POOLS || !L.h || L.w || !open(m) || Math.hypot(m.mx - c.x, m.mz - c.z) > 60) continue; key += '*' + m.id; const P = m.place, a = Math.cos(P.yaw), b = Math.sin(P.yaw), q = (v: number) => Math.max(0, Math.min(63, Math.round(v * 160 + 32))); src.setXYZW(e++, P.x + L.x * a + L.z * b, P.y + .035 + L.x * P.sx + L.z * P.sz, P.z - L.x * b + L.z * a, 10 + q(P.sx * a + P.sz * b) * 64 + q(P.sz * a - P.sx * b)); }
  steam.visible = e > 0; if (key === puffing) return; puffing = key; (steam.geometry as THREE.InstancedBufferGeometry).instanceCount = e; src.needsUpdate = true;
}
export const feature: Feature = {
  name: 'market',
  async init(ctx) {
    const at = (f: string) => new URL('market/' + f, document.baseURI).href, sheet = new THREE.Texture(); const [k, list] = await Promise.all([load(at('kit.bin')), json(at('market.json')), picture(at('sheet.webp'), sheet)]); kit = k;
    sheet.colorSpace = THREE.SRGBColorSpace; sheet.flipY = false; sheet.anisotropy = 4; sheet.generateMipmaps = true; sheet.minFilter = THREE.LinearMipmapLinearFilter; mats = materials(ctx, sheet); (ctx as any).warm.early(mesh(Sink.of(3, 3, false), mats.mid, 'market', false), {}, true); folk = new Folk(ctx); root.name = 'market';
    for (const [tile, items] of Object.entries<any[]>(list.tiles)) all.set(tile, items.flatMap(([kind, x, z, yaw, w, seed, from, to, flags]) => layout({ kind: list.kinds[kind], x, z, yaw, w, seed, from, to, flags, tile } as Item)));
    for (const l of all.values()) sort(l);
    pool = basin(SLOTS, V, I, mats.near, 'market near', sinks); windows = basin(SLOTS, GV, GI, mats.glass, 'market glass', panes); windows.renderOrder = 3;
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); src = new THREE.InstancedBufferAttribute(new Float32Array((STEAM * PUFFS + POOLS) * 4), 4); src.setUsage(THREE.StreamDrawUsage); g.setAttribute('src', src); g.instanceCount = 0; steam = new THREE.Mesh(g, mats.steam); steam.name = 'market steam'; steam.frustumCulled = false; steam.visible = false; steam.renderOrder = 4; root.add(steam); ctx.scene.add(root);
    Object.assign(feature, { kit, mats, folk, all, stats, slots, here: () => here });
  },
  tile(t, ctx) {
    const mods = all.get(`${t.i}_${t.j}`); if (!mods) return; const t0 = performance.now(), s = Sink.of(t.lod ? 3000 : 40000, t.lod ? 6000 : 80000); s.ox = t.data.x0; s.oz = t.data.z0;
    for (const m of mods) { place(m, t.data); s.own = [m.id & 255, m.id >> 8, Math.round(m.from * 8), Math.round(m.to * 8)]; s.lamp = m.lamp; for (const o of t.lod ? m.far : m.ops) s.add(kit, m.place, o, 1); }
    const o = mesh(s, mats.mid, `market ${t.i}_${t.j}`, true); o.position.set(t.data.x0, 0, t.data.z0); o.castShadow = !t.lod; o.geometry.computeBoundingSphere(); o.geometry.computeBoundingBox(); stats.tile = Math.max(stats.tile, performance.now() - t0);
    if (!t.lod) { here = here.concat(mods); hour = ctx.hour ?? 12; hold(ctx); for (const m of mods) folk.add(m); } return { object: o, dispose() { if (!t.lod) { here = here.filter(m => !mods.includes(m)); for (const m of mods) folk.remove(m); } o.geometry.dispose(); } };
  },
  frame(dt, ctx) {
    if (!kit) return; const t0 = performance.now(); hour = ctx.hour ?? 12; mats.hour.value = hour; tick++; if (here.length || job.slot >= 0) { if (tick % 5 === 0) choose(ctx); work(ctx); if (tick % 20 === 7) hold(ctx); if (tick % 20 === 0) puffs(ctx); folk.frame(dt, open); } const e = performance.now() - t0; stats.ms += (e - stats.ms) * .02; stats.worst = Math.max(stats.worst * .999, e); stats.near = slots.filter(Boolean).length;
  }
};
