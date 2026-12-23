/** The city's gas stations: canopies, pumps, shops, price signs, and the lot they stand on. Where and how big: pipeline/x_fuel.py. What they look like: models.ts, tools/fuel/atlas.py. See docs/fuel.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature, Tile } from '../../core/types'; import { geometry } from '../../core/mesh'; import { picture } from '../../core/picture'; import { KERB } from '../../core/tile'; import { inTile, ready, stations, type Station } from './places'; import { floor, type Ground } from './floor'; import { materials } from './material'; import { Cars } from './cars'; import { Folk } from './folk';
/** Metres up to which everything is drawn; from there on the cheap version. */ const REACH = { high: 150, mid: 105, low: 60 };
export interface Here { s: Station; group: THREE.Group; near: THREE.Mesh; far: THREE.Mesh; /** Heights the parts stand at now: y, slope along x, along z. */ low: Map<THREE.Mesh, Float32Array>; lifts: Map<THREE.Mesh, Float32Array>; stale: boolean; d: number }
let mats: ReturnType<typeof materials>, cars: Cars, folk: Folk; const here = new Map<Station, Here>(), slopes = new Map<string, number[]>(), close: number[] = [], at = { x: 1e9, z: 1e9 }; export const stats = { floor: 0, lift: 0, frame: 0, corners: 0 };
/** Highest ground under a canopy. */
function above(ctx: Ctx, s: Station, k: number) { const p = s.c[k].p, W = ctx.world; let y = -1e9; for (let q = 0; q < p.length; q += 2) for (const f of [1, .5]) y = Math.max(y, W.height(s.x + p[q] * f, s.z + p[q + 1] * f)); return y; }
/** Sets every part of a station on the ground as it is known now (again when a neighbouring tile has come). */
function lift(ctx: Ctx, h: Here) {
  const began = performance.now(), W = ctx.world, { x: X, z: Z } = h.s; h.stale = false;
  for (const [m, L] of h.lifts) {
    const low = h.low.get(m)!, pos = m.geometry.attributes.position as THREE.BufferAttribute, P = pos.array as Float32Array, n = L.length / 7 - 1; let moved = false;
    for (let k = 0; k < n; k++) {
      const o = k * 7, how = L[o + 1], x = L[o + 2], z = L[o + 3]; let y: number, sx = 0, sz = 0; if (how === 2) y = above(ctx, h.s, L[o + 4]); else if (how === 1) { const c = Math.cos(L[o + 6]), s = Math.sin(L[o + 6]), g = (a: number, b: number) => W.height(X + x + a * c + b * s, Z + z - a * s + b * c), w = L[o + 4] + .6, l = L[o + 5], a = (g(w, 0) - g(-w, 0)) / (2 * w), b = (g(0, l) - g(0, -l)) / (2 * l); y = (g(0, l) + g(0, -l) + g(0, 0) * 2) / 4; sx = a * c + b * s; sz = b * c - a * s; } else y = W.height(X + x, Z + z); y += KERB;
      const dy = y - low[k * 3], dx = sx - low[k * 3 + 1], dz = sz - low[k * 3 + 2]; if (Math.abs(dy) < .004 && Math.abs(dx) < .001 && Math.abs(dz) < .001) continue; moved = true; low[k * 3] = y; low[k * 3 + 1] = sx; low[k * 3 + 2] = sz; const px = x + X - h.group.position.x, pz = z + Z - h.group.position.z; for (let v = L[o], e = L[o + 7]; v < e; v++) P[v * 3 + 1] += dy + dx * (P[v * 3] - px) + dz * (P[v * 3 + 2] - pz);
    }
    if (moved) { pos.needsUpdate = true; m.geometry.computeBoundingBox(); m.geometry.computeBoundingSphere(); }
  } stats.lift = performance.now() - began;
}
/** The ground of a tile as it is drawn: fresh from the worker, or from the mesh that hangs there. */
function ground(t: Tile, ctx: Ctx): Ground | null { const m: any = t.built.ground?.ground, v = m ? null : (ctx.world.slots.get(`${t.i}_${t.j}`)?.views as any[])?.find(v => v.of?.name === 'ground')?.object?.geometry, get = (n: string) => m ? m.attrs[n].array : v?.getAttribute(n)?.array, idx = m ? m.index : v?.index?.array, pos = get('position'); return pos && idx ? { pos, nor: get('normal'), cls: get('cls'), idx } : null; }
/** What one bumps into: five numbers a wall (world.solid). */
function walls(s: Station, x0: number, z0: number): number[] {
  const out: number[] = [], X = s.x - x0, Z = s.z - z0, box = (x: number, z: number, yaw: number, l: number, w: number) => { const a = Math.sin(yaw), b = Math.cos(yaw); for (const e of [1, -1]) out.push(X + x - e * (a * l - b * w), Z + z - e * (b * l + a * w), X + x + e * (a * l + b * w), Z + z + e * (b * l - a * w), w * 2); };
  for (const [x, z, yaw, hl] of s.i) box(x, z, yaw, hl - .08, .5); for (const b of s.b) for (let k = 0, p = b.p, n = p.length; k < n; k += 2) out.push(X + p[k], Z + p[k + 1], X + p[(k + 2) % n], Z + p[(k + 3) % n], .01);
  box(s.sign[0], s.sign[1], s.sign[2] + Math.PI / 2, .8, .16); for (const [k, x, z, yaw] of s.e) if (k === 'bin') box(x, z, yaw, .5, .88); else if (k === 'vent') box(x, z, yaw, .1, .3); else box(x, z, yaw, .3, k === 'propane' || k === 'ice' ? .62 : .3); return out;
}
export const feature: Feature = {
  name: 'fuel',
  async init(ctx) {
    const base = document.baseURI, tex = async (n: string, colour: boolean) => { const url = new URL(`fuel/${n}.webp`, base).href, t = await picture(url).catch(() => picture(url)); t.flipY = false; if (colour) t.colorSpace = THREE.SRGBColorSpace; else t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
    const [sheet, grit] = await Promise.all([tex('sheet', true), tex('grit', false), ready]); mats = materials(ctx, sheet, grit); { const F = Float32Array, I = Int8Array, U = Uint8Array, W = Uint16Array, w = (ctx as any).warm; w.early(mats.body, { position: [F, 3], nor: [I, 4, true], paint: [U, 4, true], uv: [W, 2, true], own: [U, 4, true] }); w.early(mats.slab, { position: [F, 3], at: [F, 2], nor: [I, 4, true], own: [U, 4, true], tone: [U, 4, true], uv: [W, 2, true] }); } cars = new Cars(ctx); folk = new Folk(ctx, cars);
    ctx.on('tile', (t: Tile) => { for (const h of here.values()) if (h.s.x + 45 > t.data.x0 && h.s.x - 45 < t.data.x0 + 256 && h.s.z + 45 > t.data.z0 && h.s.z - 45 < t.data.z0 + 256) h.stale = true; });
    ctx.world.floors.push((x, z) => { for (let k = 0; k < close.length; k += 6) { const dx = x - close[k], dz = z - close[k + 1], u = dx * close[k + 2] + dz * close[k + 3], d = close[k + 5]; if (u < -d || u > .12 || Math.abs(dz * close[k + 2] - dx * close[k + 3]) > close[k + 4] + .1) continue; return ctx.world.height(x, z) + KERB * Math.min(1, (u + d) / d); } return null; });
    Object.assign(feature, { here, stats, stations, cars, folk });
  },
  tile(t, ctx) {
    const wide = inTile(t.i, t.j, true); if (!wide.length) return; const { x0, z0 } = t.data, group = new THREE.Group(), key = `${t.i}_${t.j}`, mine: Here[] = []; group.position.set(x0, 0, z0);
    const mesh = (m: any, mat: THREE.Material, name: string) => { const g = geometry(m, true); if (m.ix) g.setIndex(new THREE.BufferAttribute(m.ix, 1)); const o = new THREE.Mesh(g, mat); o.name = name; o.receiveShadow = true; group.add(o); return o; };
    (t.built.fuel?.own as any[] ?? []).forEach((b, k) => { const s = inTile(t.i, t.j)[k], near = mesh(b.near, mats.body, 'station'), far = mesh(b.far, mats.body, 'station far'), dark = mesh(b.shade, mats.dark, 'station shade'); dark.castShadow = true; dark.receiveShadow = false; stats.corners = b.near.attrs.position.array.length / 3; const lifts = new Map([[near, b.near.lift], [far, b.far.lift], [dark, b.shade.lift]]), h: Here = { s, group, near, far, lifts, low: new Map([...lifts].map(([m, l]) => [m, new Float32Array(l.length / 7 * 3)])), stale: false, d: 1e9 }; lift(ctx, h); choose(ctx, h); mine.push(h); here.set(s, h); });
    const g = ground(t, ctx); if (g) { const began = performance.now(), f = floor(g, t.data, wide); stats.floor = performance.now() - began; if (f.mesh) mesh(f.mesh, mats.slab, 'station floor'); slopes.set(key, f.ramps); at.x = 1e9; }
    if (!t.lod) ctx.world.solid(t, 'fuel', new Float32Array(wide.filter(s => inTile(t.i, t.j).includes(s)).flatMap(s => walls(s, x0, z0)))); cars.ways(t.i, t.j, wide);
    return { object: group, dispose() { for (const h of mine) if (here.get(h.s) === h) { here.delete(h.s); cars.gone(h.s); folk.gone(h.s); } if (!ctx.world.slots.has(key)) slopes.delete(key); for (const o of group.children as THREE.Mesh[]) o.geometry.dispose(); } };
  },
  frame(dt, ctx) { if (!mats) return; const began = performance.now(); for (const h of here.values()) { if (h.stale) lift(ctx, h); choose(ctx, h); } cars.frame(here); folk.frame(dt, here); stats.frame = stats.frame * .98 + (performance.now() - began) * .02; },
  step(_, ctx) {
    const { x, z } = ctx.ride; if ((x - at.x) ** 2 + (z - at.z) ** 2 < 4) return; at.x = x; at.z = z; close.length = 0; for (const l of slopes.values()) for (let k = 0; k < l.length; k += 6) if (Math.abs(l[k] - x) < 9 && Math.abs(l[k + 1] - z) < 9) close.push(l[k], l[k + 1], l[k + 2], l[k + 3], l[k + 4], l[k + 5]); if (cars) cars.bump(x, z);
  }
};
function choose(ctx: Ctx, h: Here) { const c = ctx.camera.position, d = h.d = Math.hypot(c.x - h.s.x, c.z - h.s.z, (c.y - h.low.get(h.near)![0]) * .7), r = REACH[ctx.quality], fine = d < r + (h.near.visible ? 4 : 0) + h.s.r * .5; h.near.visible = fine; h.far.visible = !fine; }
