/** The player on his own feet: footsteps, jacket, breath, and getting off the scooter and on again. Each footfall is told by an event (docs/walk.md); here it only gets its ground and its weight.
 *  The steps are real ones (tools/sound/steps.py, steps.m4a); stand, chirps, deck and scrape are worked out in street.ts. */
import { clamp, rnd, type Mix } from './mix'; import type { Now } from './now'; import ALL from './steps.json';
/** Every cut by name: `s-walk0` ... */ export const CUT = Object.fromEntries(Object.entries(ALL as unknown as Record<string, [number, number][]>).flatMap(([k, l]) => l.map((c, i) => [`s-${k}${i}`, c]))) as Record<string, [number, number]>;
type Set = { names: string[]; last: number[] }; const set = (k: keyof typeof ALL): Set => ({ names: ALL[k].map((_, i) => `s-${k}${i}`), last: [-1, -1, -1] });
/** A ground: the steps for walking and for running, how loud each, how fast they are played, how much of the body's weight one hears. */
type Ground = { walk: Set; run: Set; a: number; b: number; rate: number; heavy: number };
export const HANDS = ['stand', 'taken', 'left', 'deckstep', 'scrape', 'heel'];
export class Feet {
  private l: GainNode; private r: GainNode; private mid: GainNode; private next = 0; private tired = 0; private breathAt = 0; private breath = 0; private lying = false; private seen = -9; private push = 0; private cloth = set('cloth'); private air = set('breath'); private g: Ground[]; /** For tests. */ said: string[] = [];
  constructor(private m: Mix, private need: (n: string) => boolean) {
    const side = (v: number, hz: number) => { const g = m.gain(1), p = m.ac.createStereoPanner(); p.pan.value = v; g.connect(m.filter('lowpass', hz, .5)).connect(p).connect(m.own); return g; }; this.l = side(-.13, 7600); this.r = side(.13, 9500); this.mid = m.gain(1, m.own);
    const walk = set('walk'), run = set('run'), road = set('road'), grass = set('grass'), path = set('path'), sand = set('sand'), leaves = set('leaves'), wood = set('wood'), of = (w: Set, r: Set, a: number, b: number, rate: number, heavy: number): Ground => ({ walk: w, run: r, a, b, rate, heavy });
    this.g = [of(road, road, .25, .36, .95, .5), of(walk, run, .31, .42, 1, .5), of(grass, grass, .15, .23, 1, .7), of(path, path, .19, .28, 1, .5), of(sand, sand, .12, .18, .9, .8), of(leaves, leaves, .17, .25, .97, .6), of(wood, wood, .29, .42, 1, .35)];
  }
  /** 0 road, 1 pavement, 2 grass, 3 gravel, 4 sand, 5 leaves, 6 planks. */
  private ground(cls: number, n: Now) { return n.floor === 1 ? 6 : n.deck ? 1 : cls === 0 ? 0 : cls === 3 || cls === 7 ? 2 : cls === 4 ? 3 : cls === 5 || cls === 10 ? 4 : cls === 6 ? 5 : 1; }
  /** One of a set, never one of the last three. */
  private pick(s: Set) { let k = 0; do k = rnd() * s.names.length | 0; while (s.last.indexOf(k) >= 0); s.last[2] = s.last[1]; s.last[1] = s.last[0]; s.last[0] = k; return s.names[k]; }
  private fall(k: number, run: boolean, left: boolean, level: number, t: number) {
    const g = this.g[k], name = this.pick(run ? g.run : g.walk), a = (run ? g.b : g.a) * level * (.86 + rnd() * .28), to = left ? this.l : this.r; this.m.once(name, to, a, g.rate * (left ? .985 : 1.015) * (.96 + rnd() * .08) * (run && g.run === g.walk ? 1.05 : 1), t); if (run) this.m.once('heel', to, a * g.heavy * .5, .94 + rnd() * .12, t); this.said.push(name); if (this.said.length > 60) this.said.shift();
    if (k === 2 && rnd() < .12) this.m.once(this.pick(this.g[5].walk), to, a * .5, .95 + rnd() * .1, t + .01);      // a dry leaf in the grass
  }
  /** `step { x, z, cls, run, left }`. Slower than a walk is softer. */
  step(e: any, n: Now, t: number) {
    if (!this.need('s-walk0') || t < this.next) return; this.next = t + .13; const run = !!e?.run, v = Math.abs(n.speed), soft = run ? clamp(.6 + v * .08, .7, 1.05) : clamp(.5 + v * .34, .55, 1.05); this.need('heel'); this.fall(this.ground(e?.cls ?? n.cls, n), run, !!e?.left, soft, t);
    if (run || rnd() < .75) this.rustle(run ? .034 + this.tired * .008 : .011, t + .03 + rnd() * .05);
  }
  private rustle(a: number, t: number) { this.m.once(this.pick(this.cloth), this.mid, a * (.7 + rnd() * .6), .85 + rnd() * .25, t); }
  jump(n: Now, t: number) { if (!this.need('s-walk0')) return; this.fall(this.ground(n.cls, n), true, rnd() < .5, .7, t); this.rustle(.05, t + .02); this.next = t + .1; }
  /** Both feet, one a little after the other. `hard` 0..1, or true. */
  landed(e: any, n: Now, t: number) { if (!this.need('s-walk0')) return; const h = e?.hard === true ? 1 : clamp(Number(e?.hard) || 0), k = this.ground(n.cls, n), first = rnd() < .5; this.fall(k, true, first, .85 + h * .45, t); this.fall(k, true, !first, .6 + h * .4, t + .018 + rnd() * .025); this.rustle(.05 + h * .03, t + .04); this.next = t + .16; }
  /** `stand { x, z, down }`: the kickstand touches the ground, or is folded away. */
  stand(e: any, t: number) { if (this.need('stand')) this.m.once('stand', this.mid, e?.down ? .13 : .1, (e?.down ? .96 : 1.12) + rnd() * .06, t); }
  /** `foot { on }`: off the deck, two notes; or two notes, a foot on the deck, the first push; the stand comes by its own event. A scooter that lay on the ground is picked up before that. */
  foot(e: any, n: Now, t: number) {
    const m = this.m, o = this.mid, k = this.ground(n.cls, n), ok = HANDS.map(this.need).every(Boolean), steps = this.need('s-walk0'); this.push = 0; if (!ok || !e?.on && e?.x === undefined) return;      // without a place: the map has put him somewhere else
    if (e?.on) { this.tired = 0; if (steps) { this.fall(k, false, true, .9, t + .43); this.rustle(.03, t + .08); this.next = t + .6; } m.once('left', o, .055, 1, t + 1); return; }
    let q = t; if (e?.lying ?? (this.lying && t - this.seen < 1.2)) { m.once('scrape', o, .17, .96 + rnd() * .08, q); if (steps) this.rustle(.05, q); q += .72; } this.lying = false;
    m.once('taken', o, .06, 1, q + .04); m.once('deckstep', o, .2, .97 + rnd() * .06, q + .46); if (steps) this.rustle(.03, q + .4); this.push = q + .95; this.next = q + .6;
  }
  frame(n: Now, t: number) {
    if (this.push && t >= this.push) { this.push = 0; if (n.on && n.afoot < .5 && Math.abs(n.speed) < .6 && n.kicking < .1) { const k = this.ground(n.cls, n); this.m.once('scuff' + (rnd() * 3 | 0), this.mid, .11 * (k > 1 && k < 6 ? .7 : 1), .95 + rnd() * .1, t); this.m.once('deckstep', this.mid, .08, 1.12, t + .42); } }      // the small first push, if the rider does not kick off by himself
    if (n.near) { this.lying = n.near === 2; this.seen = t; } const v = Math.abs(n.speed); this.tired = clamp(this.tired + n.dt * (n.afoot > .5 && v > 3.2 ? .045 : -.055)); if (this.tired < .4 || t < this.breathAt || !this.need('s-breath0')) return;
    const w = (this.tired - .4) / .6; this.breath = (this.breath + 1) % this.air.names.length; this.m.once(this.air.names[this.breath], this.mid, (.008 + .024 * w) * (this.breath & 1 ? .8 : 1), .94 + rnd() * .06, t); this.breathAt = t + .98 - .3 * w + rnd() * .06;
  }
}
