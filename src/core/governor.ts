/** Keeps the ride smooth: looks at how long pictures take while one rides, draws fewer pixels when they take too long, less of the city when that is not enough, and goes back up with patience. See docs/quality.md.
 *  A slow card is told from a machine that is busy with something else: only what the card itself has shown to be too much is remembered, for a day; everything else is taken back within seconds (`owed`).
 *  It leaves alone what the player has picked (`?q=`, the pause menu) and what tools photograph (robots; `?auto` lets it work there too). `?burn=2` draws twice as many pixels each way, to play a slow machine. */
import type { Ctx } from './types'; import { lost } from './lost'; import { Shed } from './shed'; import { Slim } from './slim'; import { settings } from './settings'; import { spare, TIERS, weak, type Quality } from './tiers';
const NOTE = 'ridearoundsf-auto', ORDER: Quality[] = ['high', 'mid', 'low'], /** What a whole picture of each tier costs beside `high` (tools/cost.mjs), and the part of it that does not shrink with the pixels. */ COST = { high: 1, mid: .5, low: .24 }, FIXED = { high: .35, mid: .4, low: .45 };
/** ms: more than this for a picture is too slow (51 a second; on phones and tablets 56, where one picture in ten that comes twice already shows as stutter, and fewer pixels do not); a card that works so long has no room for the next picture; up to this much it may be given. */ const SLOW = 19.5, EVEN = 17.7, FULL = 12.5;
/** ms a tier below the guess is remembered. */ const KEEP = 864e5, RANK = { high: 0, mid: 1, low: 2 };
export interface First { quality: Quality; /** What the features are set up for. Much of what they load and build can not be made better later, so a computer gets at least `mid` there, even if it then begins to ride on `low`. */ made: Quality; share: number; /** The player's choice, or a robot: hands off. */ fixed: boolean; key: string; /** Phone or tablet: the governor stays on `low` there, and spends what is left on pixels: more city would fill the memory and warm the pocket. */ small: boolean }
/** Before anything is loaded: what is this machine likely to manage? What it managed last time; else a guess from the name of its graphics card, its cores, its memory. Too low is put right within a minute, too high within seconds. */
export async function first(params: URLSearchParams): Promise<First> {
  const n = navigator as any, asked = params.get('q') as Quality | null, small = /Mobi|Android|iPhone|iPad/.test(n.userAgent) || n.maxTouchPoints > 1 && /Mac/.test(n.platform ?? ''), robot = n.webdriver && !params.has('auto'), cores = n.hardwareConcurrency ?? 4, memory = n.deviceMemory ?? 8, /** Too little room for the full pictures, whatever is drawn. */ poor = small || memory <= 4 || cores <= 2, made = (q: Quality): Quality => q === 'low' && !poor ? 'mid' : q;
  if (asked && TIERS[asked]) return { quality: asked, made: asked, share: 0, fixed: true, key: '', small }; if (robot) return { quality: small ? 'low' : 'high', made: small ? 'low' : 'high', share: 0, fixed: true, key: '', small };
  let i: any = null, late = false; if (!params.has('webgl')) try { i = (await Promise.race([n.gpu?.requestAdapter({ powerPreference: 'high-performance' }), new Promise(ok => setTimeout(() => { late = !!n.gpu; ok(null); }, 600))]) as any)?.info ?? null; } catch { /* then without */ }
  const who = `${i?.vendor ?? ''} ${i?.architecture ?? ''}`.toLowerCase(), key = `${who} ${n.hardwareConcurrency} ${screen.width * screen.height * Math.min(devicePixelRatio, 1.5) ** 2 | 0}`;
  const guess: Quality = small || memory <= 2 || cores <= 2 || i?.isFallbackAdapter || /swiftshader|microsoft/.test(who) ? 'low' : !i ? late && cores >= 8 && memory > 4 ? 'mid' /* a machine that is busy answers late: that says nothing about its card */ : 'low' : /qualcomm|arm|img|samsung|gen-[789]\b|gen-11/.test(who) ? 'low' : memory <= 4 || cores <= 4 ? 'mid' : /apple/.test(who) ? cores > 8 ? 'high' : 'mid' : /nvidia/.test(who) ? /kepler|maxwell/.test(who) ? 'mid' : 'high' : /xe-?2|xe-hpg/.test(who) ? 'high' : 'mid';
  // what this machine managed last time. Less than the guess counts for a day only, and only with a date on it: notes from before 24 Dec 2026 have none, and many of them were made while other programs kept the machine busy
  try { const k = JSON.parse(localStorage.getItem(NOTE) ?? 'null'), q = k?.quality as Quality; if (k?.key === key && TIERS[q] && (small || RANK[q] < RANK[guess] || q === guess && (k.at || k.share >= TIERS[q].sharp) || Date.now() - (k.at ?? 0) < KEEP)) return { quality: small ? 'low' : q, made: made(small ? 'low' : q), share: k.share, fixed: false, key, small }; } catch { /* private windows */ }
  return { quality: guess, made: made(guess), share: 0, fixed: false, key, small };
}
interface Rung { q: Quality; share: number; cost: number }
export class Governor {
  /** From the best picture down to the poorest: first fewer pixels, then the next tier with more of them again. */ ladder: Rung[] = []; at = 0; fixed: boolean; /** The page was set up for `low`, with small textures (phones, computers with little memory). */ readonly lean: boolean; readonly slim: Slim | null; /** Lets go of what the card has. */ readonly shed: Shed | null; private load: number; log: string[] = []; /** ms: whole pictures, our own code, the card (0: not known). */ now = { frame: 0, code: 0, card: 0 };
  private times: number[] = []; private codes: number[] = []; private cards: number[] = []; private last = 0; private rest = 0; private next = -1; private calm = 0; private patience = 6; private raised = -1e9; private changed = 0; private start = { frame: 0, at: 0 }; private stuck = 0; private asking = false; private noted = -1; private goal: number; /** The rung that proved too much, where nobody can tell what the card is doing (WebGL 2): not again for five minutes. */ private lid = { at: -1, until: 0 }; private busyCode = 0; private mild = 0;
  /** The rung to go back to: it was given up although nobody has shown that the card cannot do it. */ private owed = -1; /** The card has been given less to do and took less time in return: it really is slow. */ private proved = false; /** The last step down for the card's sake: where from, what the card took, how much less it was to have. */ private trial: { from: number; card: number; less: number } | null = null; /** Seconds of calm before it tries what it is owed. */ private trust = 2.5; /** Where it was before it last went up. */ private below = -1; /** What our own code takes on `high`, `mid`, `low`, in proportion, as measured here. */ private codeAt: Partial<Record<Quality, number>> = {}; private began = false;
  constructor(private ctx: Ctx, private from: First) {
    this.fixed = from.fixed; this.goal = this.aim; this.lean = from.made === 'low'; this.slim = (this.lean || ((navigator as any).deviceMemory ?? 8) <= 4) && ctx.params.get('slim') !== '0' ? new Slim(ctx) : null; this.shed = ctx.params.get('shed') !== '0' ? new Shed(ctx) : null; this.load = Number(ctx.params.get('burn')) || 1; this.build(); this.at = from.made === from.quality ? this.find(from.quality, from.share || this.usual(from.quality)) : this.find(from.made, 0) /* until everything is set up; `frame` then takes the tier it is to be */; this.set(); lost(ctx, () => this.lighter()); const again = () => this.pause(1500); document.addEventListener('visibilitychange', again); addEventListener('focus', again); ctx.on('resize', () => { const r = this.ladder[this.at]; this.build(); this.at = this.find(r.q, r.share); this.set(); this.pause(800); });
  }
  /** Pixels across for one CSS pixel of the sharpest picture. */
  get whole() { return Math.min(devicePixelRatio, 1.5); }
  get rung() { return this.ladder[this.at]; }
  get burn() { return this.load; } set burn(n: number) { this.load = n; this.next = this.at; }
  private build() {
    this.ladder = []; this.lid.at = -1; for (const q of ORDER) { const t = TIERS[q], usual = this.usual(q), top = this.from.small && q === 'low' && !spare.on ? 1 : usual, low = Math.min(usual, Math.max(t.least, t.least / t.sharp * usual)), n = Math.max(1, Math.round(Math.log(top / low) / .08)); for (let k = 0; k <= n; k++) { const share = top * (low / top) ** (k / n); this.ladder.push({ q, share, cost: COST[q] * (FIXED[q] + (1 - FIXED[q]) * (share / t.sharp) ** 2) }); } }
  }
  /** The share of the pixels a tier begins with. */
  private usual(q: Quality) { const t = TIERS[q]; return Math.min(1, Math.max(t.sharp, Math.sqrt(t.pixels / (innerWidth * innerHeight * this.whole ** 2)))); }
  /** ms: what a picture may take; `goal` lies higher while nothing helps, as with a phone that saves its battery. */
  private get aim() { return this.from.small ? EVEN : SLOW; }
  /** The best rung it may climb to. */
  private get roof() { return Math.max(this.from.small ? this.ladder.findIndex(r => r.q === 'low') : 0, performance.now() < this.lid.until ? this.lid.at + 1 : 0); }
  private find(q: Quality, share: number) { let best = 0, d = 9e9; this.ladder.forEach((r, k) => { const e = (r.q === q ? 0 : 99) + Math.abs(r.share - share); if (e < d) { d = e; best = k; } }); return best; }
  /** Takes the rung: just before a picture is drawn, so that nobody sees an empty page. */
  private set() {
    const { ctx } = this, r = this.rung, own = this.fixed && settings.sharp; ctx.world.radius = TIERS[this.began ? r.q : this.from.quality].radius; /* set up for more than it begins with: the start fetches no more streets for that */ if (ctx.quality !== r.q) { ctx.quality = r.q; ctx.emit('quality', r.q); } const ratio = (own ? Math.min(devicePixelRatio, 2) * own : this.whole * r.share) * this.burn, share = own ? ratio / this.whole : r.share; if (Math.abs(ctx.renderer.getPixelRatio() - ratio) > .001) ctx.renderer.setPixelRatio(ratio); (ctx as any).share = share; ctx.emit('share', share);
  }
  /** Takes the same rung again: the player has set something. */ again() { if (this.next < 0) this.next = this.at; }
  /** The player picks a tier, or none: then the governor takes over. False: that needs a new page, because this one began with small textures. */
  pick(q: Quality | null): boolean { if (q && q !== 'low' && this.lean) return false; this.fixed = !!q; if (q) this.next = this.find(q, this.usual(q));
    else { const u = new URLSearchParams(this.ctx.params); u.delete('q'); void first(u).then(f => { if (this.fixed) return; this.from.key = f.key; const b = this.lean ? 'low' : f.quality; this.next = this.find(b, f.share && b === f.quality ? f.share : this.usual(b)); this.owed = -1; this.proved = false; }); } // begins again with what this machine managed last time
    this.patience = 6; this.pause(1000); return true; }
  /** The next page begins a tier further down. */
  private lighter() { if (this.rung.q === 'low') weak(); const q = ORDER[Math.min(2, ORDER.indexOf(this.rung.q) + 1)]; try { if (this.from.key) localStorage.setItem(NOTE, JSON.stringify({ key: this.from.key, quality: q, share: q === this.rung.q ? this.rung.share * .8 : this.usual(q), at: Date.now() })); } catch { /* private windows */ } }
  /** Forget what was seen, and look away for so many ms. */
  pause(ms: number) { this.times.length = this.codes.length = this.cards.length = 0; this.last = 0; this.calm = 0; this.rest = Math.max(this.rest, performance.now() + ms); }
  /** Call once a frame, right before the picture is drawn. on: false while the page still loads or stands still. */
  frame(t0: number, on: boolean) {
    this.slim?.tidy(); this.shed?.tidy(); if (on && !this.began) { this.began = true; if (this.from.made !== this.from.quality && this.next < 0) this.next = this.find(this.from.quality, this.from.share || this.usual(this.from.quality)); }
    if (this.next >= 0) { const was = this.rung.q; this.at = this.next; this.next = -1; this.set(); this.pause(this.rung.q !== was ? 1800 : 500); this.changed = t0; }
    if (this.fixed) return; if (!on || document.hidden || t0 < this.rest) { this.last = 0; return; }
    const d = t0 - this.last; if (this.last && d > 350) return this.pause(1200); // the page slept, or something huge came in
    if (this.last) this.times.push(d); this.last = t0; queueMicrotask(() => this.after(t0)); const sum = this.times.length && this.times.reduce((a, b) => a + b, 0); if (sum > 1100 && this.times.length >= 12) { this.judge(sum / 1000); this.times.length = this.codes.length = this.cards.length = 0; }
  }
  private after(t0: number) {
    const t1 = performance.now(); this.codes.push(t1 - t0); const dev = (this.ctx.renderer as any).backend?.device; if (!dev?.queue?.onSubmittedWorkDone || this.asking) return; this.asking = true; dev.queue.onSubmittedWorkDone().then(() => { this.asking = false; this.cards.push(performance.now() - t1); }, () => { this.asking = false; });
  }
  private judge(seconds: number) {
    const mean = (a: number[], cut: number) => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y), n = Math.max(1, Math.ceil(s.length * cut)); let t = 0; for (let k = 0; k < n; k++) t += s[k]; return t / n; };      // the worst tenth are hitches: something loaded, not a picture too rich
    const frame = mean(this.times, this.from.small ? .95 : .9), code = mean(this.codes, .9), seen = mean(this.cards, .8), slow = frame > this.goal, card = slow && seen > frame * .6 ? Math.max(frame, Math.min(seen, frame * 1.5)) : seen, { ladder, at } = this, now = performance.now(), n = ladder.length - 1; this.now = { frame, code, card };
    if (this.trial) { const t = this.trial; this.trial = null; if (seen && t.less < .85) { if (card < t.card * (1 + t.less) / 2) this.proved = true; else if (code > 7 || !slow) this.owe(t.from); } } // fewer pixels, and the card took as long as before: it was waiting for the machine
    if (slow) {
      this.calm = 0; if (!this.start.frame) this.start = { frame, at }; const own = code > 13 && (seen < frame * .6 || code > frame * .72);
      if (now - this.raised < 25000 && this.below > at) { // back to where it was calm
        this.raised = -1e9; if (own) { this.trust = Math.min(8, this.trust * 1.6); this.codeAt[ladder[at].q] = code; this.owe(at); } else { this.patience = Math.min(300, this.patience * 2.5); this.owed = -1; if (!seen) this.lid = { at, until: now + 3e5 }; else this.proved = true; } return this.go(this.below, `${frame.toFixed(1)} ms a picture: too much, back`); }
      if (seen && seen < 11 && code < 11) { this.stuck++; return; }       // neither we nor the card are at work that long: the screen itself is slow (battery saving), or the machine is busy with something else
      if (own) { // fewer pixels would not help (and the card's own time cannot be told while we keep the page busy). Down to `low` a computer goes for that only when it is a slide show
        const last = ladder[at].q === 'mid' && !this.from.small, most = last ? 30 : 13; if (code <= most || ++this.busyCode < (code > 30 && !last ? 1 : 3)) return; this.busyCode = 0; this.codeAt[ladder[at].q] = code; const k = ladder.findIndex((r, i) => i > at && r.q !== ladder[at].q); if (k > 0) { this.owe(at); this.go(k, `our own code takes ${code.toFixed(0)} ms`); } return; } this.busyCode = 0;
      if (at === n) { if (frame > this.start.frame * .9 && this.start.at < n) { this.goal = frame * 1.1; this.go(this.start.at, 'nothing helped: back'); this.start.frame = 0; } return; }
      if (this.from.small && frame < this.goal * 1.3 && ++this.mild < 2) return; this.mild = 0; /* one uneven second is a street coming in */ const want = ladder[at].cost * Math.max(.2, (seen ? FULL : 15) / Math.max(card, frame)); let k = at + 1; const far = at + (Math.max(card, frame) > 40 ? 10 : 5); while (k < n && k < far && ladder[k].cost > want) k++; if (seen) this.trial = { from: at, card, less: ladder[k].cost / ladder[at].cost }; this.go(k, `${frame.toFixed(1)} ms a picture`); return;
    }
    this.start.frame = 0; this.busyCode = this.mild = 0; if (frame < this.aim) this.goal = this.aim; if (this.owed >= at) this.owed = -1; const calm = !this.ctx.world.busy || this.calm > 3; this.calm += calm ? seconds : seconds * .4; if (now - this.changed > 20000 && this.noted !== at) this.remember(at);
    if (at <= this.roof || (this.ctx.cameraman && !this.ctx.params.has('eye'))) return;
    // what the card would take on another rung. A few ms of what is measured are waiting, not work, and do not grow
    const idle = Math.min(1.5, card * .4), would = (k: number) => (card - idle) * ladder[k].cost / ladder[at].cost + idle, codeThen = (k: number) => { const a = this.codeAt[ladder[at].q], b = this.codeAt[ladder[k].q]; return code * (a && b ? Math.max(1, b / a) : 1); };
    if (seen && !this.from.small && frame < this.goal - .5) {
      if (this.owed >= 0 && codeThen(this.owed) < 12 && would(this.owed) < SLOW) { this.codeAt[ladder[at].q] ??= code; if (this.calm > this.trust) this.up(this.owed, 'the machine is free again'); return; }
      let k = at - 1; while (k > this.roof && would(k - 1) < FULL) k--; if (k < at - 1 && codeThen(k) < 12) { if (this.calm > this.patience * .6) this.up(k, `room for much more: the card works ${card.toFixed(1)} ms`); return; }
    }
    const step = ladder[at - 1].q !== ladder[at].q; if (seen ? card * ladder[at - 1].cost / ladder[at].cost < FULL && frame < this.goal - .5 : true) { if (this.calm > this.patience * (step ? 1.6 : 1) * (seen ? 1 : 2.5)) this.up(at - 1, seen ? `room for more: the card works ${card.toFixed(1)} ms` : 'every picture in time: a try'); } else this.calm = Math.min(this.calm, this.patience * .5);
  }
  /** Goes back there as soon as the machine is free again. */
  private owe(k: number) { if (!this.from.small && !this.proved && (this.owed < 0 || k < this.owed)) this.owed = k; }
  private up(k: number, why: string) { this.raised = performance.now(); this.below = this.at; this.go(k, why); }
  /** For the next visit: what this machine holds. Not what it was brought down to by other programs, and less than a rung it is owed never. */
  private remember(at: number) {
    this.noted = at; const r = this.ladder[at], worse = RANK[r.q] > RANK[this.from.quality] || r.q === this.from.quality && r.share < this.usual(r.q) - .01; if (!this.from.key || this.owed >= 0 || worse && !this.proved && !this.from.small && this.now.card) return;
    try { localStorage.setItem(NOTE, JSON.stringify({ key: this.from.key, quality: r.q, share: r.share, at: Date.now() })); } catch { /* private windows */ }
  }
  private go(k: number, why: string) { this.next = k; this.calm = 0; const r = this.ladder[k]; this.log.push(`${(performance.now() / 1000).toFixed(1)} s: ${r.q} ${(r.share * 100).toFixed(0)} % (${why})`); if (this.log.length > 60) this.log.shift(); }
}
