/** People who call out to the rider as he goes by: about one in two to three minutes among people, never within 40 s of the last. Only somebody who stands or walks there and has nothing else to do; grumpy only when the rider gives cause. The lines come from tools/sound/lines.py. */
import { rnd } from './mix'; import type { Now } from './now'; import ALL from './lines.json';
/** What may be said to somebody who comes on foot. */ const ONFOOT = new Set(['morning', 'dias', 'hey', 'going', 'day', 'goodone', 'excuse', 'careful', 'cuidado', 'going2', 'watch']);
/** Name, when it is said (ok, am = only in the morning, walk, fast, near), 1 = a woman's voice, where it lies in lines.m4a, how long. */
type Line = [string, string, number, number, number]; export const LINES = ALL as unknown as Line[], SPANISH = new Set(['padre', 'dias', 'despacio', 'cuidado']);
/** Upright, at ease, hands and mouth free. Whoever sits, lies, is bent over, mutters, works, telephones, jogs or talks with others is left alone. */
const FREE = new Set(['idle', 'idle2', 'look', 'listen', 'laugh', 'walk', 'stroll', 'brisk', 'wbag', 'wdog', 'wpram']);
export class Callers {
  private among = 0; private due = 35 + rnd() * 70; private was = 0; private last = -99; private recent: string[] = []; /** For tests. */ said: { t: number; line: string; mood: string; d: number; clip: string }[] = [];
  constructor(private need: (n: string) => boolean, private shot: (name: string, x: number, y: number, z: number, level: number, ref: number, dull: number, echo: number, t: number, rate: number, from: number, len: number, vx: number, vz: number) => unknown) {}
  /** Somebody has just cried out for another reason. */ quiet(t: number) { this.last = t; }
  private free(p: any) { return p.on !== false && !p.gone && (p.fade ?? 1) > .9 && !p.talking && !p.jog && !p.child && FREE.has(p.name || p.clip) && !/Child/.test(p.f?.name ?? p.figure ?? ''); }
  frame(n: Now, t: number, spanish: number) {
    const gap = Math.min(.5, t - this.was); this.was = t; const foot = n.afoot > .5; if (!n.on || n.speed < (foot ? .6 : 1.8) || !n.people) return; const due = this.among >= this.due && t - this.last > 40, fx = Math.sin(n.yaw), fz = -Math.cos(n.yaw); let some = false, best: any = null, near = 9;
    for (let l = 0; l < 2; l++) { const ps = l ? n.guests : n.people; if (ps) for (let k = 0; k < ps.length; k++) { const p = ps[k], dx = p.x - n.x, dz = p.z - n.z, d = dx * dx + dz * dz; if (d > 625) continue; some = true; if (!due) break; if (d < near * near && dx * fx + dz * fz > -1 && this.free(p)) { best = p; near = Math.sqrt(d); } } }
    if (some) { this.among += gap; if (this.among > this.due - 25) this.need('lines'); } if (!due || !best || !this.need('lines')) return;
    const v = n.speed, walk = n.cls === 1, mood = foot ? near < 1.3 && v > 3.2 ? 'near' : 'ok' : near < 1.5 && v > 2.5 ? 'near' : walk && v > 5 || n.cls === 4 && v > 6.2 ? 'fast' : walk && rnd() < .6 ? 'walk' : 'ok'; this.say(best, mood, n, t, spanish, near);
  }
  say(p: any, mood: string, n: Now, t: number, spanish: number, d = 0) {
    let pick: Line | null = null; const w = p.woman ? 1 : 0; for (let back = 6; back && !pick; back = back > 1 ? 1 : 0) { let sum = 0; for (const l of LINES) { if (l[2] !== w || n.afoot > .5 && !ONFOOT.has(l[0]) || l[1] !== mood && !(mood === 'ok' && l[1] === 'am' && n.hour > 4 && n.hour < 11.5) || this.recent.indexOf(l[0], this.recent.length - back) >= 0 && this.recent.length >= back || this.recent.length < back && this.recent.includes(l[0]) || l[0] === 'day' && (n.night > .3 || (n as any).fog > .5)) continue; const a = (SPANISH.has(l[0]) ? .5 + 2.5 * spanish : 1) * (l[1] === 'am' ? 2 : 1); sum += a; if (rnd() * sum < a) pick = l; } } if (!pick) return;
    this.recent.push(pick[0]); if (this.recent.length > 6) this.recent.shift(); this.among = 0; this.due = 80 + rnd() * 100; this.last = t; this.said.push({ t, line: pick[0], mood, d, clip: p.name || p.clip }); if (this.said.length > 40) this.said.shift();
    this.speak(pick, p, n, t);
  }
  /** Line `l` from where p stands. */
  speak(l: Line, p: any, n: Now, t: number) { this.shot('lines', p.x, (p.y ?? n.ear.y - n.high) + 1.6, p.z, 1.25, 4.4, 14000, .26, t, (p.old ? .91 : .97) + Math.abs(p.id ?? p.row ?? 0) % 7 * .01, l[3], l[4], p.vx ?? 0, p.vz ?? 0); }
}
