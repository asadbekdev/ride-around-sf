/** Landmarks of San Francisco, modelled in code. Each comes in three levels of detail, built in a worker when they are needed: 0 from the street, 1 some streets away, 2 on the skyline. See docs/landmarks.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { hire } from '../../core/net'; import type { Solid } from '../../core/world'; import { tier } from '../../core/tiers'; import type { Arrays } from './kit'; import { all, early } from './list'; import { make } from './material'; import { still } from '../../core/mesh'; import { makeHands, setHands } from './clock';
interface State { group: THREE.Group; mesh: (THREE.Mesh | null)[]; asked: boolean[]; shown: number; /** Round things to bump into, once the near model is there, and how far from the middle they reach. */ solids: Solid[]; reach: number }
const rad = Math.PI / 180, states: State[] = [], queue: (() => void)[] = []; let mat: ReturnType<typeof make>, worker: Worker, ids = 0, tick = 0, base = '', have: string[] = []; const answers = new Map<number, (m: any) => void>(); export const stats: any = { ms: {}, verts: {}, tris: {} };
function geometry(a: Arrays) {
  const g = new THREE.BufferGeometry(), put = (n: string, b: any, s: number, norm = false) => g.setAttribute(n, new THREE.BufferAttribute(b, s, norm)); put('position', a.position, 3); put('normal', a.normal, 4, true); put('color', a.color, 4, true); put('kind', a.kind, 4, true); put('win', a.win, 4, true); put('uv', a.uv, 2); g.setIndex(new THREE.BufferAttribute(a.index, 1));
  const [x, y, z, r] = a.sphere, b = a.box; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, y, z), r); g.boundingBox = new THREE.Box3(new THREE.Vector3(b[0], b[1], b[2]), new THREE.Vector3(b[3], b[4], b[5])); return still(g);
}
function ask(n: number, lod: number): Promise<void> {
  const s = states[n]; s.asked[lod] = true; return new Promise(ok => { const id = ++ids; answers.set(id, m => { if (m.error) { console.error('landmark', all[n].name, lod, m.error); ok(); return; }
    stats.ms[`${all[n].name} ${lod}`] = +m.ms.toFixed(1); stats.tris[`${all[n].name} ${lod}`] = m.out.index.length / 3; queue.push(() => { const o = new THREE.Mesh(geometry(m.out), mat.material); o.name = `${all[n].name} ${lod}`; o.matrixAutoUpdate = false; o.castShadow = lod < 2; o.receiveShadow = lod < 2; o.visible = false; o.static = true; s.group.add(o); s.mesh[lod] = o; if (m.solids) { const L = all[n], c = Math.cos(L.yaw * rad), q = Math.sin(L.yaw * rad), a = m.solids as number[]; s.solids = []; for (let k = 0; k < a.length; k += 4) s.solids.push({ x: L.x + a[k] * c + a[k + 1] * q, z: L.z - a[k] * q + a[k + 1] * c, r: a[k + 2], kind: 'landmark', ...(a[k + 3] === a[k + 3] ? { y: L.y + a[k + 3] } : {}) }); s.reach = Math.max(0, ...s.solids.map(o => Math.hypot(o.x - L.x, o.z - L.z))) + 20; } show(n); ok(); }); }); worker.postMessage({ id, n, lod, base, have }); });
}
/** Shows the wanted level, or the nearest one that is here. */
function show(n: number) { const s = states[n], w = s.shown, best = [w, w + 1, w - 1, w + 2, w - 2].find(k => s.mesh[k]); s.mesh.forEach((m, k) => { if (m) m.visible = k === best; }); }
/** Walls and posts within reach of the scooter. */
const held = new Set<Solid>();
function bump(ctx: Ctx) { const { x, z } = ctx.ride, W = ctx.world.moving; for (const o of held) if (Math.abs(o.x - x) > 16 + o.r || Math.abs(o.z - z) > 16 + o.r) { held.delete(o); W.delete(o); } for (let n = 0; n < all.length; n++) { const L = all[n], s = states[n]; if (!s.solids.length || Math.hypot(x - L.x, z - L.z) > s.reach) continue; for (const o of s.solids) if (Math.abs(o.x - x) < 11 + o.r && Math.abs(o.z - z) < 11 + o.r && !held.has(o)) { held.add(o); W.add(o); } } }
/** Not yet: it comes once the streets are here, or at once when the whole way in from the ocean is flown. */ const waiting = (ctx: Ctx, L: (typeof all)[number]) => { const c = ctx as any; return c.staged && !c.here && !c.tour && !early(L); };
function choose(ctx: Ctx, n: number) {
  const L = all[n], s = states[n], c = ctx.camera.position, d = Math.max(0, Math.hypot(c.x - L.x, c.z - L.z, Math.max(0, c.y - L.y - L.h)) - L.r), q = tier(ctx).marks, a = (L.near ?? 600) * q, b = (L.mid ?? 2400) * q, k = s.shown, slack = 1.12, lod = d < a * (k === 0 ? slack : 1) ? 0 : d < b * (k <= 1 ? slack : 1) ? 1 : 2;
  if (lod !== k) { s.shown = lod; show(n); } if (!s.asked[lod]) ask(n, lod); else if (lod === 0 && d > 0 && !s.asked[1]) ask(n, 1);
  // the near model is big: let go of it once it is far behind
  if (d > a * 2.2 && s.mesh[0]) { s.group.remove(s.mesh[0]); s.mesh[0].geometry.dispose(); s.mesh[0] = null; s.asked[0] = false; }
}
export const feature: Feature = {
  name: 'landmarks', init(ctx) {
    const t0 = performance.now(); mat = make(ctx); base = new URL('world/tiles/', document.baseURI).href; have = [...ctx.world.have]; worker = hire(() => new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' })); worker.onmessage = e => { const f = answers.get(e.data.id); answers.delete(e.data.id); f?.(e.data); }; worker.onerror = e => console.error('landmarks worker', e.message);
    const root = new THREE.Group(); root.name = 'landmarks'; ctx.scene.add(root); (ctx as any).landmarks = all.map(L => ({ name: L.name, x: L.x, y: L.y, z: L.z, r: L.r, h: L.h }));
    for (const L of all) { const g = new THREE.Group(); g.position.set(L.x, L.y, L.z); g.rotation.y = L.yaw * rad; g.updateMatrixWorld(true); g.name = L.name; root.add(g); states.push({ group: g, mesh: [null, null, null], asked: [false, false, false], shown: 2, solids: [], reach: 0 }); }
    for (const L of all) if (L.floor) { const c = Math.cos(L.yaw * rad), q = Math.sin(L.yaw * rad), R = L.r * 1.5, at = (x: number, z: number) => { const a = x - L.x, b = z - L.z, h = Math.abs(a) > R || Math.abs(b) > R ? null : L.floor!(a * c - b * q, a * q + b * c); return h === null ? h : L.y + h; }; ctx.world.squares.push(at); ctx.world.floors.push((x, z, y) => { const h = at(x, z); return h !== null && h < y + .8 ? h : null; }); }
    makeHands(name => states[all.findIndex(L => L.name === name)]?.group); const waits = all.map((L, n) => waiting(ctx, L) ? null : ask(n, 2)); for (let n = 0; n < all.length; n++) { const L = all[n], d = Math.hypot(ctx.ride.x - L.x, ctx.ride.z - L.z) - L.r; if (d < (L.near ?? 600) * tier(ctx).marks) { states[n].shown = 0; const near = ask(n, 0); /* the flight in does not wait for these */ if (!(ctx as any).staged) waits.push(near); } } ctx.wait(Promise.all(waits)); stats.init = +(performance.now() - t0).toFixed(1); Object.assign(feature, { stats, states, mat, all });
  },
  frame(_, ctx) {
    const c = ctx as any; mat.u.night.value = c.night ?? 0; mat.u.bare.value = ctx.scene.environment ? 0 : 1; do { const f = queue.shift(); if (f) f(); } while (c.curtain && queue.length); if (tick % 30 === 0) setHands(ctx); if (tick % 12 === 5) bump(ctx); if (tick++ % 8 === 0 || tick < 3) for (let n = 0; n < all.length; n++) if (!waiting(ctx, all[n])) choose(ctx, n);
  }
};
