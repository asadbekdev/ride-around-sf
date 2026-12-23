/** Building sites, by day, each with its own tools and pace and long silences. They are those of features/sites, which draws them; until that is there, a few yards and backs of houses 47 m or more from any street, heard muffled.
 *  j jackhammer, b hammer on an excavator, r a truck that reverses, h hammer and nails, i a steel beam set down, k crane, s mitre saw, d drill, l lift. */
import { rnd, type Mix } from './mix';
const found = import.meta.glob('../sites/places.ts'), STAGE: Record<string, string> = { dig: 'jbrb', frame: 'hishk', clad: 'dsldh', small: 'hdhs' };
/** `size`: metres across, 0 where nothing is to be seen; `up`: metres above the street where they work; `busy`: 0..1. */
export interface Site { x: number; z: number; tools: string; size: number; up: number; busy: number }
/** Those that features/sites draws; while it has none, our own yards. */
export async function sites(): Promise<Site[]> {
  const f = Object.values(found)[0]; if (f) try { const m = await f() as any, l: Site[] = []; for (const p of await m.load()) if (STAGE[p.stage] && p.busy > 0) l.push({ x: p.x, z: p.z, tools: STAGE[p.stage], size: Math.min(80, p.size * 2), up: p.stage === 'dig' ? 1 : Math.min(16, Math.max(2, p.top * .6)), busy: p.busy }); if (l.length) return l; } catch { /* not built yet */ }
  return YARDS.map(([x, z, tools]) => ({ x, z, tools, size: 0, up: 4, busy: .5 }));
}
const YARDS: [number, number, string][] = [[3773, -2046, 'jbr'], [3267, -1019, 'hsr'], [4292, 2, 'brh'], [3821, 305, 'jhs'], [1541, -643, 'bjr'], [1345, -1889, 'hsj'], [1917, -1216, 'jrh'], [2874, 504, 'shr'], [4354, 1020, 'brs'], [3389, -3139, 'jsr'], [1724, 579, 'hsj'], [1857, 2367, 'hs'], [-2490, -1163, 'hsr'], [-4352, -754, 'hsj']];
const NAME: Record<string, string> = { j: 'jack', b: 'breaker', r: 'beeper', h: 'blow0', i: 'steel', k: 'hoist', s: 'saw', d: 'drill', l: 'hoist' };
/** Those who work there: they take up a tool, use it a few times, put it down, and for a long while nothing is heard. */
export class Crew {
  private at = 0; private left = 0; private tool = ''; private pace = 1; private rest = 1; private src: AudioBufferSourceNode[] = [];
  constructor(private m: Mix, private need: (n: string) => boolean) {}
  start(x: number, busy: number, t: number) { this.at = t + 1 + rnd() * 6; this.left = 0; this.rest = 1.5 - busy; this.pace = .85 + Math.abs(x * 7 % 11) * .04; }
  stop(t: number) { for (const s of this.src) try { s.stop(t + .4); } catch { /* over already */ } this.src.length = 0; }
  /** `spin`: seconds a motor needs to come up to speed. */ private held(name: string, to: AudioNode, level: number, len: number, t: number, rate = 1, mid = true, spin = 0) { const b = this.m.lib[name]!, s = this.m.ac.createBufferSource(), g = this.m.gain(0, to); s.buffer = b; s.loop = true; if (spin) { s.playbackRate.setValueAtTime(rate * .55, t); s.playbackRate.linearRampToValueAtTime(rate, t + spin); s.playbackRate.setValueAtTime(rate, t + len - spin * .4); s.playbackRate.linearRampToValueAtTime(rate * .7, t + len + .1); } else s.playbackRate.value = rate; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + (mid ? .06 : .004)); g.gain.setValueAtTime(level, t + len - .01); g.gain.linearRampToValueAtTime(0, t + len + (mid ? .12 : .01)); s.connect(g); s.start(t, mid ? rnd() * b.duration : 0); s.stop(t + len + .2); this.src.push(s); }
  private one(name: string, to: AudioNode, level: number, rate: number, t: number) { const s = this.m.once(name, to, level, rate, t); if (s) this.src.push(s); }
  frame(tools: string, to: AudioNode, t: number) {
    if (t < this.at) return; this.src.length = 0; if (!this.left) { let k = rnd() * tools.length | 0; if (tools[k] === this.tool) k = (k + 1) % tools.length; this.tool = tools[k]; this.left = this.tool === 'r' ? 1 : this.tool === 's' ? 1 + (rnd() * 3 | 0) : 2 + (rnd() * 3 | 0); }
    const w = this.tool, p = this.pace; if (!this.need(NAME[w]) || w === 'k' && !this.need('steel') || w === 'h' && !['blow1', 'blow2', 'blow3', 'blow4', 'nail'].map(this.need).every(Boolean)) { this.at = t + .6; return; } this.left--;
    if (w === 'j') { const l = 1.5 + rnd() * 4.5; this.held('jack', to, 1, l, t, .96 + p * .04); this.at = t + l + (1 + rnd() * 3.5) * p; }
    else if (w === 'b') { const l = 2.4 + rnd() * 5; this.held('breaker', to, 1.1, l, t, .92 + p * .08); this.at = t + l + (2 + rnd() * 5) * p; }
    else if (w === 's') { const r = .94 + rnd() * .1; this.one('saw', to, .42, r, t); this.at = t + 9.5 / r + (1 + rnd() * 6) * p; }
    else if (w === 'd') { const l = .35 + rnd() * rnd() * 2.2; this.held('drill', to, .85, l, t, .9 + p * .1 + rnd() * .04, true, .09); this.at = t + l + (.5 + rnd() * 2.4) * p; if (this.left === 0 && rnd() < .7) this.left = 1; }
    else if (w === 'k' || w === 'l') { const up = w === 'l', l = 5 + rnd() * 8; this.held('hoist', to, up ? .7 : .5, l, t, up ? 1 : .64, true, up ? .5 : 1.3); this.one('steel', to, up ? .22 : .36, up ? .7 : .52, t + l + .25); this.at = t + l + (3 + rnd() * 8) * p; }
    else if (w === 'i') { const a = .55 + rnd() * .35, r = .78 + rnd() * .34; this.one('steel', to, a, r, t); if (rnd() < .6) this.one('steel', to, a * .45, r * 1.01, t + .16 + rnd() * .2); this.at = t + (1.2 + rnd() * 4) * p; }
    else if (w === 'r') { const n = 6 + (rnd() * 13 | 0); this.held('beeper', to, .75, n * .6, t, 1, false); if (rnd() < .5) this.one('thump', to, .5, .7, t + n * .6 + .9 + rnd()); this.at = t + n * .6 + 3; }
    else { const n = 3 + (rnd() * 5 | 0), beat = (.44 + rnd() * .1) * p; let q = t + .01; for (let k = 0; k < n; k++) { const a = .55 + rnd() * .35, r = .95 + rnd() * .1; this.one('blow' + (rnd() * 5 | 0), to, a, r, q); this.one('nail', to, a * .3, .96 + k * .012, q + .009); q += beat * (.94 + rnd() * .12); } this.at = q + (.7 + rnd() * 2.6) * p; }
    if (!this.left) this.at += (14 + rnd() * 40) * p * this.rest;
  }
}
