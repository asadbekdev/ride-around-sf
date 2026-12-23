/** The people who work there, borrowed from ctx.guests: the nearest places are manned, by day only. */
import type { Ctx } from '../../core/types'; import type { Guest } from '../../core/guests'; import { rnd } from '../../core/shapes';
interface Post { key: string; x: number; y: number; z: number; yaw: number; kind: number; seed: number; g: Guest | null; away: boolean; next: number; score: number }
/** What they do: 0 at the gate, 1 at the edge of a floor, 2 on a scaffold, 3 at the material. */
const DO = [['idle', 'look', 'talk', 'listen'], ['idle', 'look', 'crouch', 'bent', 'take'], ['take', 'look', 'crouch', 'bent', 'idle'], ['take', 'bent', 'sweep', 'idle', 'talk']], IN = 62, OUT = 80;
export class Crew {
  posts: Post[] = []; count = 0; private tick = 0; constructor(private ctx: Ctx) { }
  add(key: string, L: Float32Array) { for (let k = 0; k < L.length; k += 5) this.posts.push({ key, x: L[k], y: L[k + 1], z: L[k + 2], yaw: L[k + 3], kind: L[k + 4], seed: Math.round(Math.abs(L[k] * 13 + L[k + 2] * 7 + k)), g: null, away: false, next: 0, score: 1e9 }); }
  remove(key: string, _: Float32Array) { for (let k = this.posts.length - 1; k >= 0; k--) { const p = this.posts[k]; if (p.key !== key) continue; this.leave(p); this.posts[k] = this.posts[this.posts.length - 1]; this.posts.pop(); } }
  private leave(p: Post) { if (p.g) { this.ctx.guests!.drop(p.g); p.g = null; this.count--; } p.away = false; }
  frame(dt: number, on: boolean, most: number) {
    const G = this.ctx.guests; if (!G?.ready || !this.posts.length) return; const now = this.ctx.time, c = this.ctx.camera.position;
    for (const p of this.posts) { const g = p.g; if (!g) continue; g.fade = Math.max(0, Math.min(1, g.fade + (p.away ? -dt : dt) / .6)); if (p.away && g.fade <= 0) { this.leave(p); continue; } if (now > p.next) { const l = DO[p.kind] ?? DO[0], n = l[Math.random() * l.length | 0], clip = G.has(n) ? n : 'idle'; if (clip !== g.clip) G.play(g, clip, .4); g.talking = clip === 'talk'; p.next = now + 4 + Math.random() * 8; } }
    if (this.tick++ % 11) return; for (const p of this.posts) { const d = Math.hypot(p.x - c.x, p.y - c.y, p.z - c.z); p.score = !on || d > OUT || rnd(p.seed, 1) < .22 ? 1e9 : d - (p.g ? 7 : 0); if (p.g) p.away = p.score > 1e8; }
    let a: Post | null = null, z: Post | null = null; for (const p of this.posts) { if (p.g) { if (!p.away && (!z || p.score > z.score)) z = p; } else if (p.score < IN && (!a || p.score < a.score)) a = p; } if (this.count > most && z) { z.away = true; return; } if (!a) return; if (this.count >= most) { if (z && z.score > a.score + 9) z.away = true; return; }
    const g = G.take({ seed: a.seed, role: 'builder', clip: G.has(DO[a.kind]?.[0] ?? 'idle') ? DO[a.kind]?.[0] ?? 'idle' : 'idle', x: a.x, y: a.kind === 1 || a.kind === 2 ? a.y : this.ctx.world.ground(a.x, a.z).y, z: a.z, yaw: a.yaw }); if (!g) return; g.fade = 0; a.g = g; a.away = false; a.next = now + 2 + Math.random() * 6; this.count++;
  }
}
