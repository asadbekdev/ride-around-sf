/** Who serves and who buys, borrowed from `ctx.guests`. The stands work without them. */
import type { Ctx } from '../../core/types'; import type { Guest } from '../../core/guests'; import type { Module, Spot } from './layout';
interface Post { m: Module; s: Spot; g: Guest | null; seed: number; x: number; z: number; yaw: number; away: boolean; next: number; busy: boolean; score: number }
const MOST = { high: 24, mid: 14, low: 6 }, IN = 58, OUT = 72, REST = ['idle', 'look', 'idle2', 'listen', 'talk'];
export class Folk {
  posts: Post[] = []; count = 0; private tick = 0; constructor(private ctx: Ctx) { }
  /** A thing whose tile has come. */
  add(m: Module) { const P = m.place, c = Math.cos(P.yaw), s = Math.sin(P.yaw); m.people.forEach((p, k) => this.posts.push({ m, s: p, g: null, seed: m.of.seed * 31 + k * 7919 + Math.round(m.dx * 100), x: P.x + p.x * c + p.z * s, z: P.z - p.x * s + p.z * c, yaw: P.yaw + p.yaw, away: false, next: 0, busy: false, score: 1e9 })); }
  remove(m: Module) { for (let k = this.posts.length - 1; k >= 0; k--) { const p = this.posts[k]; if (p.m !== m) continue; this.leave(p); this.posts[k] = this.posts[this.posts.length - 1]; this.posts.pop(); } }
  private leave(p: Post) { if (p.g) { this.ctx.guests!.drop(p.g); p.g = null; this.count--; } p.away = false; }
  /** The same clothes twice at one cart look odd. */ private twin(m: Module, g: Guest) { for (const p of this.posts) if (p.g && p.m.of === m.of && (p.g as any).figure === (g as any).figure) return true; return false; }
  private play(p: Post, clip: string) { const G = this.ctx.guests!; G.play(p.g!, G.has(clip) ? clip : 'idle', .35); p.g!.talking = clip === 'talk'; }
  frame(dt: number, open: (m: Module) => boolean) {
    const G = this.ctx.guests; if (!G?.ready) return; const c = this.ctx.camera.position, most = MOST[this.ctx.quality], now = this.ctx.time;
    for (const p of this.posts) {
      const g = p.g; if (!g) continue; g.fade = Math.max(0, Math.min(1, g.fade + (p.away ? -dt : dt) / .6)); if (p.away && g.fade <= 0) { this.leave(p); continue; }
      if (now > p.next) { // hands are busy for a while, then rest
        const q = Math.random(); if (p.busy) { this.play(p, REST[p.s.role === 'child' ? 0 : q * REST.length | 0]); p.busy = false; p.next = now + 2.5 + q * 6; } else { this.play(p, p.s.clip); p.busy = true; p.next = now + (p.s.clip === 'take' ? .95 / Math.max(.1, g.rate) : 6 + q * 9); }
      }
    }
    if (this.tick++ % 9) return; // who is worth having: the near ones, those who serve first
    for (const p of this.posts) { const d = Math.hypot(p.x - c.x, p.z - c.z); p.score = d > OUT || !open(p.m) ? 1e9 : d + p.s.rank * 7 - (p.g ? 6 : 0); if (p.g) p.away = p.score > 1e8; }
    for (let n = 0; n < 2; n++) {
      let a: Post | null = null, z: Post | null = null; for (const p of this.posts) { if (p.g) { if (!p.away && (!z || p.score > z.score)) z = p; } else if (p.score < IN + 14 && (!a || p.score < a.score)) a = p; } if (!a) return; if (this.count >= most) { if (z && z.score > a.score + 9) z.away = true; return; }
      const clip = G.has(a.s.clip) ? a.s.clip : 'idle', y = this.ctx.world.ground(a.x, a.z).y; let g: Guest | null = null; for (let k = 0; k < 4; k++) { if (g) G.drop(g); g = G.take({ seed: a.seed + k * 211, role: a.s.role, clip, x: a.x, y, z: a.z, yaw: a.yaw }); if (!g) return; if (!this.twin(a.m, g)) break; } a.g = g; a.away = false; a.busy = true; a.next = now + 2 + Math.random() * 7; this.count++;
    }
    let extra = this.count - most; for (const p of this.posts) if (extra > 0 && p.g && !p.away) { p.away = true; extra--; }
  }
}
