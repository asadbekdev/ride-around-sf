/** Where people live outside: tents, tarps, beds, carts and what belongs to them on the pavements of the Tenderloin, 6th Street and around Civic Center. Where they stand: pipeline/x_camps.py. What they look like: tools/camps/make.py. See docs/camps.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import type { Solid } from '../../core/world'; import { KERB } from '../../core/tile'; import { rnd } from '../../core/shapes'; import { Draw } from './draw'; import { camps, type Camps } from './places';
/** Metres up to which the near, the middle and the far model are used (shelters; everything else at `small` of that), and up to which there are shadows. */
const REACH = { high: { far: [20, 74, 280], small: .62, shade: 62 }, mid: { far: [13, 46, 200], small: .55, shade: 40 }, low: { far: [8, 28, 120], small: .5, shade: 18 } };
/** Worn colours of tents, their second colour, tarps, blankets and clothes. */
const hex = (s: string) => s.split(' ').map(h => new THREE.Color('#' + h)), TENT = hex('4d6f8f 5b7f99 3f5a78 6d7a5a 56684c 7d8583 8f8d80 a89a7c 9a5f3c a5744a 6e3f40 4f7a78 8a8f95 b0aea2 3d4348 6b5a4a 85966f b28a3e'), TRIM = hex('9b9d97 6a6e70 c2bfb2 45494d 8a7f6c 5d7286 a7a28c 7c4a35'), TARP = hex('2f6091 3a6c9c 2b5a8c 5f5238 6b7a70 8f9395 3f5a45 7b7f7c 4a4d50 36668f'), CLOTH = hex('8c4a42 5a6a86 7f7a68 a08f76 4f5e52 93877f 6d4f63 3f4a5e b3a58d 7b5a3c 9a9ea0 5e7f86 a5665a 464a50');
const NIL = 255; let draw: Draw, all: Camps, shelter: boolean[] = [], ready = false, n = 0;
/** For every thing: here (its tile is loaded); the model it shows now; circles to bump into. */ let here = new Uint8Array(0), shown = new Uint8Array(0), next = new Uint8Array(0);
const tiles = new Map<string, [number, number, number]>(), nearby = new Int32Array(64), solid: (Solid & { on?: boolean })[] = Array.from({ length: 40 }, () => ({ x: 1e9, z: 1e9, r: 0, kind: 'tent' })), at = { x: 1e9, z: 1e9 };
const put = (c: THREE.Color, o: number, k = 1) => { const t = draw.table; t[o] = c.r * k; t[o + 1] = c.g * k; t[o + 2] = c.b * k; };
/** What never changes about a thing: colours, size, light. */
function dress() {
  const { x, z, yaw, kind, seed } = all.things, t = draw.table; for (let k = 0; k < n; k++) {
    const o = k * 20, s = Math.round(seed[k] * 65535), r = (q: number) => rnd(s, q), name = all.kinds[kind[k]], of = (l: THREE.Color[], q: number) => l[Math.floor(r(q) * l.length)], tarp = name === 'lean' || name === 'leanlow' || name === 'cartfull', tent = shelter[kind[k]] && !tarp, f = .82 + r(5) * .3, [w, d] = all.size[kind[k]];
    t[o] = x[k]; t[o + 2] = z[k]; t[o + 3] = yaw[k]; const lit = shelter[kind[k]] && r(7) < .17 ? .55 + r(8) * .6 : 0, turned = r(9) < .5 && name !== 'flag' ? -1 : 1; t[o + 6] = turned * (1 + lit); t[o + 7] = seed[k];
    put(tent ? of(TENT, 1) : tarp ? of(TARP, 1) : name === 'bike' ? of(TENT, 1) : of(CLOTH, 1), o + 8, f); t[o + 11] = .35 + r(6) * .75; put(tent ? of(TRIM, 2) : of(CLOTH, 2), o + 12, f); t[o + 15] = shelter[kind[k]] ? .93 + r(10) * .07 : .94 + r(10) * .1; put(name === 'draped' ? of(TARP, 3) : of(CLOTH, 3), o + 16, .9); t[o + 19] = Math.round(w * 100) * 1024 + Math.round(d * 100);
  }
}
/** Puts what stands in a tile on its ground: height in the middle, slope along and across, the same everywhere under a thing so that nothing floats or sinks. */
function stand(d: any, a: number, c: number) {
  const { x, z, yaw, kind } = all.things, t = draw.table; for (let k = a; k < a + c; k++) {
    const o = k * 20, [w, l] = all.size[kind[k]], s = Math.sin(yaw[k]), q = Math.cos(yaw[k]), X = x[k], Z = z[k], u = w / 2, v = l / 2, along = (d.height(X + q * u, Z - s * u) - d.height(X - q * u, Z + s * u)) / w, out = (d.height(X + s * v, Z + q * v) - d.height(X - s * v, Z - q * v)) / l;
    let y = 0; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) y += d.height(X + q * u * i + s * v * j, Z - s * u * i + q * v * j); t[o + 1] = y / 9 + KERB - .004; t[o + 4] = along * q + out * s; t[o + 5] = out * q - along * s; here[k] = 1;
  }
}
/** Which model each thing shows from here. Sends lists to the card only when one of them has changed. */
function choose(ctx: Ctx) {
  const cam = ctx.camera, e = cam.matrixWorld.elements, X = e[12], Y = e[13], Z = e[14], fx = -e[8], fy = -e[9], fz = -e[10], R = REACH[ctx.quality], ty = Math.tan(cam.fov * Math.PI / 360) / (cam.zoom || 1), cos = 1 / Math.sqrt(1 + ty * ty * (1 + cam.aspect * cam.aspect)), sin = Math.sqrt(1 - cos * cos), { x, z, kind } = all.things, y = draw.table; let same = true;
  for (let k = 0; k < n; k++) {
    let v = NIL; if (here[k]) {
      const dx = x[k] - X, dy = y[k * 20 + 1] + .6 - Y, dz = z[k] - Z, d2 = dx * dx + dy * dy + dz * dz, big = shelter[kind[k]], q = big ? 1 : R.small;
      if (d2 < R.far[2] * R.far[2] * q * q) { const d = Math.sqrt(d2), f = dx * fx + dy * fy + dz * fz, side = Math.sqrt(Math.max(0, d2 - f * f)), seen = d < 4 || f * sin + 1.7 > side * cos, was = shown[k] === NIL ? 9 : shown[k] & 3; let l = d < R.far[0] * q ? 0 : d < R.far[1] * q ? 1 : 2; if (was < 3 && was !== l && Math.abs(d - R.far[Math.min(l, was)] * q) < 1.5) l = was;   // no flicker at the border
        const dark = d < R.shade * (big ? 1 : .7); if (seen || dark) v = l | (seen ? 4 : 0) | (dark ? 8 : 0); }
    }
    next[k] = v; if (v !== shown[k]) same = false;
  }
  if (same) return; const w = shown; shown = next; next = w; draw.begin(); const P = draw.pieces;
  for (let k = 0; k < n; k++) { const v = shown[k]; if (v === NIL) continue; const m = kind[k] * 8, l = v & 3; if (v & 4) { draw.put(draw.solid, k, P[m + l * 2], P[m + l * 2 + 1]); if (l < 2) { draw.put(draw.holes, k, P[m + 6], P[m + 7]); draw.put(draw.floor, k, 0, 1); } } if (v & 8) { const s = Math.max(1, l) * 2; draw.put(draw.shade, k, P[m + s], P[m + s + 1]); } } draw.end();
}
/** Circles in the shape of what stands near the rider, chosen again every two metres. Tents and carts stay where they are. */
function bump(ctx: Ctx) {
  const { x, z } = ctx.ride; if ((x - at.x) ** 2 + (z - at.z) ** 2 < 4) return; at.x = x; at.z = z; let used = 0; const o = all.things, c = o.near(x, z, 5.5, nearby);
  for (let i = 0; i < c; i++) { const k = nearby[i]; if (!here[k]) continue; const [w, l] = all.size[o.kind[k]], r = Math.min(.55, Math.min(w, l) / 2), a = w / 2 - r, b = l / 2 - r, na = a > .05 ? Math.ceil(a * 2 / (r * 1.25)) + 1 : 1, nb = b > .05 ? Math.ceil(b * 2 / (r * 1.25)) + 1 : 1, s = Math.sin(o.yaw[k]), q = Math.cos(o.yaw[k]);
    for (let g = 0; g < na; g++) for (let h = 0; h < nb && used < solid.length; h++) { if (g && g < na - 1 && h && h < nb - 1) continue; const u = na > 1 ? -a + 2 * a * g / (na - 1) : 0, v = nb > 1 ? -b + 2 * b * h / (nb - 1) : 0, p = solid[used++]; p.x = o.x[k] + q * u + s * v; p.z = o.z[k] - s * u + q * v; p.r = r; p.kind = all.kinds[o.kind[k]].startsWith('cart') ? 'cart' : 'tent'; if (!p.on) { p.on = true; ctx.world.moving.add(p); } } }
  for (let k = used; k < solid.length; k++) { const p = solid[k]; if (p.on) { p.on = false; ctx.world.moving.delete(p); } }
}
export const feature: Feature = {
  name: 'camps',
  async init(ctx) {
    draw = new Draw(); [all] = await Promise.all([camps(), draw.load(ctx)]); n = all.things.n; here = new Uint8Array(n); shown = new Uint8Array(n).fill(NIL); next = new Uint8Array(n); shelter = all.kinds.map((k, i) => all.size[i][0] >= 2 && k !== 'bed' && k !== 'mat'); const run = all.things.run; for (let r = 0; r < run.length; r += 4) if (run[r + 3]) tiles.set(`${run[r]}_${run[r + 1]}`, [run[r + 2], run[r + 3], 0]);
    dress(); draw.written(); ctx.scene.add(draw.group); ready = true; Object.assign(feature, { draw, all, stats: () => ({ things: n, here: here.reduce((s, v) => s + v, 0), pieces: [draw.solid.n, draw.holes.n, draw.shade.n, draw.floor.n] }) });
  },
  tile(t) { const r = ready && tiles.get(`${t.i}_${t.j}`); if (!r) return; const mine = ++r[2]; stand(t.data, r[0], r[1]); draw.written(); at.x = 1e9; return { dispose() { if (r[2] !== mine) return; here.fill(0, r[0], r[0] + r[1]); at.x = 1e9; } }; },   // when a tile changes its detail the new one comes before the old one goes
  frame(_, ctx) { if (ready) choose(ctx); },
  step(_, ctx) { if (ready) bump(ctx); }
};
