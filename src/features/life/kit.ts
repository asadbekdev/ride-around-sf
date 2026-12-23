/** What all scenes share: the ground, what the camera sees, people borrowed and things put down. */
import { hypot } from './places'; import * as THREE from 'three/webgpu'; import type { Ctx } from '../../core/types'; import type { Guest, Role } from '../../core/guests'; import type { Solid } from '../../core/world'; import { PLAZA, T, WALK, lift, type TileData } from '../../core/tile'; import { rnd } from '../../core/shapes';
import { Draw, ROWS } from './draw'; import type { Item } from './layout';
export type Person = Guest & { child: boolean; old: boolean; size: number; on: boolean };
const key = (x: number, z: number) => (Math.floor(x / T) + 512) * 1024 + Math.floor(z / T) + 512, { sin, cos, max, min } = Math;
/** Metres up to which the near, middle and far model are used, and up to which there are shadows. */
const REACH = { high: { far: [15, 42, 110], shade: 40 }, mid: { far: [10, 28, 90], shade: 26 }, low: { far: [6, 18, 60], shade: 12 } }, SMALL = /cup|can|pack|seatmat/;
/** Worn colours of blankets, clothes, frames. */
const hex = (s: string) => s.split(' ').map(h => new THREE.Color('#' + h)), CLOTH = hex('8c4a42 5a6a86 7f7a68 a08f76 4f5e52 93877f 6d4f63 3f4a5e b3a58d 7b5a3c 9a9ea0 5e7f86 a5665a 464a50 c0a24e 55707a'), /** Blankets and sleeping bags: washed out, none so dark that it looks like a rubbish bag at night. */ WARM = hex('a35c50 6c7da0 a89f8e bba182 76907a ad9b90 91708a 647ba0 c6b698 a0764f b0b4b6 74999f bd776b ccac58 728f9a d2c6aa'), GOODS = hex('b23b35 2f6b9c 3d7a55 d0852f 41464d 6a4f86 8a8f95 c9b27a 2d7f86 a04a63');
export class Kit {
  G!: any; dt = 0; /** The camera. */ x = 0; y = 0; z = 0; private fx = 0; private fz = 1; private wide = .8; private tiles = new Map<number, TileData>(); private uses = new Map<number, number>(); draw = new Draw(); private free: number[] = []; private rows: Row[] = []; moved = false; /** Just begun or put somewhere else: nobody sees how people come. */ fresh = 0; /** Bodies that may still be asked for in this picture. */ left = 0; people = 0; /** Never more than these at once. */ most = 60;
  constructor(readonly ctx: Ctx) { for (let k = ROWS - 1; k >= 0; k--) this.free.push(k); }
  /** A tile comes again, with the same data, when its level of detail changes: only the last to leave takes it away. */ tile(d: TileData) { const k = key(d.x0 + 1, d.z0 + 1); this.tiles.set(k, d); this.uses.set(k, (this.uses.get(k) ?? 0) + 1); return () => { const n = this.uses.get(k)! - 1; if (n) this.uses.set(k, n); else { this.uses.delete(k); this.tiles.delete(k); } }; }
  data(x: number, z: number) { return this.tiles.get(key(x, z)); }
  /** Height of what one stands on. */ floor(x: number, z: number) { const q = this.ctx.world.square(x, z); if (q !== null) return q; const t = this.data(x, z); if (!t) return this.ctx.world.height(x, z); const c = t.surface(x, z); return t.height(x, z) + lift(c) - (c ? t.drop(x, z) : 0); }
  /** Is this a pavement or a square? */ walk(x: number, z: number) { const c = this.data(x, z)?.surface(x, z); return c === WALK || c === PLAZA; }
  look() { const e = this.ctx.camera.matrixWorld.elements, l = hypot(e[8], e[10]) || 1; this.x = e[12]; this.y = e[13]; this.z = e[14]; this.fx = -e[8] / l; this.fz = -e[10] / l; const c = this.ctx.camera, t = Math.tan(c.fov * Math.PI / 360) / (c.zoom || 1) * c.aspect; this.wide = t; }
  far(x: number, z: number) { return hypot(x - this.x, z - this.z); }
  /** Could the camera see somebody there (walls do not count)? */ seen(x: number, z: number, r = 1.5) { const dx = x - this.x, dz = z - this.z, f = dx * this.fx + dz * this.fz; return f > -r && Math.abs(dx * this.fz - dz * this.fx) < f * this.wide + r * 1.6; }
  /** May somebody appear or vanish there? */ hidden(x: number, z: number) { return this.fresh > 0 || this.far(x, z) > 48 || !this.seen(x, z); }
  /** Borrows somebody; `not`: figures that are in the scene already. */
  take(seed: number, role: Role, clip: string, x: number, z: number, yaw: number, y = 0, not?: { g: Person | null }[]): Person | null {
    if (this.left <= 0 || this.people >= this.most || !this.data(x, z)) return null; this.left--; let g: Person | null = null; const Y = this.floor(x, z) + y; for (let k = 0; k < 4; k++) { if (g) this.G.drop(g); g = this.G.take({ seed: seed + k * 211, role, clip: this.G.has(clip) ? clip : 'idle', x, y: Y, z, yaw }); if (!g || !not) break; let twin = false; for (const o of not) if (o.g && o.g.figure === g.figure) twin = true; if (!twin) break; }
    if (g) { this.people++; } return g;
  }
  /** Metres a second of a clip; without anybody yet, what is usual. */ speed(g: Person | null, clip: string): number { return g && this.G.speed(g, clip) || 1.1; }
  drop(g: Person) { this.G.drop(g); this.people--; }
  play(g: Person, clip: string, fade = .35) { if (g.clip !== clip) this.G.play(g, this.G.has(clip) ? clip : 'idle', fade); }
  /** Puts something down (or in somebody's hands); null when there is no room. */
  put(i: Item, seed: number): Row | null {
    const m = this.draw.names.indexOf(i.m), n = this.free.pop(); if (m < 0 || n === undefined) { if (n !== undefined) this.free.push(n); return null; } const [cx, cz, w, d] = this.draw.box[i.m], t = this.draw.table, o = n * 20, r = (k: number) => rnd(seed * 13 + i.tint * 101, k), of = (l: THREE.Color[], k: number) => l[Math.floor(r(k) * l.length)], soft = /lap|knees|cover|bagged|cartload/.test(i.m), L = soft && i.m !== 'cartload' ? WARM : CLOTH, A = of(soft || r(9) < .5 ? L : GOODS, 1), B = of(soft ? L : GOODS, 2), C = of(CLOTH, 3), f = .85 + r(4) * .3;
    t[o + 7] = r(5); t[o + 8] = A.r * f; t[o + 9] = A.g * f; t[o + 10] = A.b * f; t[o + 11] = soft || i.m === 'mat' ? .3 + r(6) * .5 : .08 + r(6) * .2; t[o + 12] = B.r * f; t[o + 13] = B.g * f; t[o + 14] = B.b * f; t[o + 15] = 1; t[o + 16] = C.r; t[o + 17] = C.g; t[o + 18] = C.b; t[o + 19] = /cup|can|chalk/.test(i.m) || i.y > .05 ? 0 : Math.round(w * 100) * 1024 + Math.round(d * 100);
    const q: Row = { n, m, cx, cz, w, d, x: 0, y: 0, z: 0, small: SMALL.test(i.m), flat: i.m === 'chalk', shown: -1, fade: 0 }; this.rows.push(q); return q;
  }
  /** Where it is: the place of whoever uses it. On the slope of the ground, or upright when it is `held` at a height. */
  set(q: Row, x: number, z: number, yaw: number, fade: number, scale = 1, held = NaN) {
    const t = this.draw.table, o = q.n * 20, s = sin(yaw), c = cos(yaw), X = x + (q.cx * c + q.cz * s) * scale, Z = z + (q.cz * c - q.cx * s) * scale; let y = held, along = 0, out = 0;
    if (held !== held) { const u = q.w / 2, v = q.d / 2, a = this.floor(X + c * u, Z - s * u), b = this.floor(X - c * u, Z + s * u), e = this.floor(X + s * v, Z + c * v), f = this.floor(X - s * v, Z - c * v); along = (a - b) / q.w; out = (e - f) / q.d; y = (a + b + e + f) / 4; if (Math.abs(along) > .35) along = 0; if (Math.abs(out) > .35) out = 0; }
    q.x = X; q.y = y; q.z = Z; q.fade = fade; t[o] = X; t[o + 1] = y; t[o + 2] = Z; t[o + 3] = yaw; t[o + 4] = along * c + out * s; t[o + 5] = out * c - along * s; t[o + 6] = 1 + fade; t[o + 15] = scale; this.moved = true;
  }
  fade(q: Row, fade: number) { if (q.fade === fade) return; q.fade = fade; this.draw.table[q.n * 20 + 6] = 1 + fade; this.moved = true; }
  away(q: Row) { const k = this.rows.indexOf(q); if (k < 0) return; this.rows[k] = this.rows[this.rows.length - 1]; this.rows.pop(); this.free.push(q.n); this.changed = true; }
  private changed = true;
  /** Which model each thing shows from here; lists go to the card only when one of them has changed. */
  show() {
    const D = this.draw, R = REACH[this.ctx.quality], P = D.pieces; let same = !this.changed; for (const q of this.rows) {
      const d = hypot(q.x - this.x, q.y + .5 - this.y, q.z - this.z), k = q.small ? .55 : 1; let v = -1; if (d < R.far[2] * k && q.fade > 0) { let l = d < R.far[0] * k ? 0 : d < R.far[1] * k ? 1 : 2; const was = q.shown < 0 ? 9 : q.shown & 3; if (was < 3 && was !== l && Math.abs(d - R.far[min(l, was)] * k) < 1.2) l = was; const see = d < 4 || this.seen(q.x, q.z, 1.8), dark = !q.flat && d < R.shade * k && q.fade > .5; if (see || dark) v = l | (see ? 4 : 0) | (dark ? 8 : 0); }
      if (v !== q.shown) { q.shown = v; same = false; }
    }
    if (this.moved) { this.moved = false; D.written(); } if (same) return; this.changed = false; D.begin();
    for (const q of this.rows) { const v = q.shown; if (v < 0) continue; const m = q.m * 8, l = v & 3; if (v & 4) { D.put(D.solid, q.n, P[m + l * 2], P[m + l * 2 + 1]); if (l < 2) { D.put(D.holes, q.n, P[m + 6], P[m + 7]); if (D.table[q.n * 20 + 19]) D.put(D.floor, q.n, 0, 1); } } if (v & 8) { const s = max(1, l) * 2; D.put(D.shade, q.n, P[m + s], P[m + s + 1]); } } D.end();
  }
  get things() { return this.rows.length; }
  solid(s: Solid, on: boolean) { on ? this.ctx.world.moving.add(s) : this.ctx.world.moving.delete(s); }
}
export interface Row { n: number; m: number; cx: number; cz: number; w: number; d: number; x: number; y: number; z: number; small: boolean; flat: boolean; shown: number; fade: number }
export const turn = (a: number) => { a = (a + Math.PI) % (2 * Math.PI); return a < 0 ? a + Math.PI : a - Math.PI; };
/** Turns `from` towards `to`, at most `by`. */ export const toward = (from: number, to: number, by: number) => { const d = turn(to - from); return Math.abs(d) <= by ? to : from + Math.sign(d) * by; };
/** Somebody who goes on foot from place to place. */
export interface Foot { g: Person | null; x: number; z: number; yaw: number }
/** One picture's worth of the way to (tx, tz); true when there. */
export function go(kit: Kit, a: Foot, tx: number, tz: number, clip = 'walk', fast = 1): boolean {
  const g = a.g!, dx = tx - a.x, dz = tz - a.z, d = hypot(dx, dz); if (d < .04) return true; kit.play(g, clip, .25); const v = kit.speed(g, clip) * fast * min(1, d / .5 + .35), l = min(d, v * kit.dt); a.yaw = toward(a.yaw, Math.atan2(dx, dz), 5 * kit.dt); const ahead = max(.15, cos(turn(Math.atan2(dx, dz) - a.yaw))); a.x += dx / d * l * ahead; a.z += dz / d * l * ahead; g.x = a.x; g.z = a.z; g.yaw = a.yaw; g.y = kit.floor(a.x, a.z); return false;
}
