/** Pause: what one can do now, each with its key; the hour; the keys one rides or walks with. Behind it the settings (settings.ts) and the page of thanks. */
import { json } from '../../core/net'; import type { Ctx } from '../../core/types'; import { cap } from './caps'; import type { Finds } from './finds'; import { afoot, el } from './hud'; import type { Board } from './settings';
const said = (h: number) => { const t = Math.round(h * 4) / 4 % 24, q = Math.floor(t), m = Math.round((t - q) * 60), c = `${q % 12 || 12}:${String(m).padStart(2, '0')}`; return `${c} ${q < 4 ? 'at night' : q < 12 ? 'in the morning' : q < 18 ? 'in the afternoon' : q < 21 ? 'in the evening' : 'at night'}`; };
export interface Deeds { resume(): void; map(): void; record(): void; rides(): void; photo(): void; camera(): void; road(): void; again(): void }
/** The keys of the moment: riding, walking, in the back of a car. What the menu has a key for does not stand here again. */
const PHONE: [string, string][] = [['T', 'phone, to call a ride'], ['↑ ↓ Enter', 'use the phone']], MOUSE: [string, string] = ['Mouse', 'look around'];
const KEYS: [string, string][][] = [
  [['W', 'go'], ['A D', 'steer'], ['S Space', 'brake, then back up'], ['Shift', 'kick, for the hills'], MOUSE, ['B', 'bell'], ['E', 'get off'], ...PHONE],
  [['W A S D', 'walk'], ['Shift', 'run'], ['Space', 'jump'], MOUSE, ['E', 'ride the scooter beside you'], ...PHONE],
  [['Space', 'skip the ride'], ['E', 'get out'], MOUSE]];
const THUMBS: [string, string][][] = [
  [['Left thumb', 'steers'], ['Right thumb', 'goes, brakes, backs up and kicks'], ['Off', 'get off and walk'], ['One finger', 'anywhere else looks around'], ['Red dot', 'records your ride'], ['Round map', 'opens the big one'], ['The phone', 'at the top calls a car']],
  [['Left thumb', 'walks, tilted far it runs'], ['Jump', 'over what is in the way'], ['Ride', 'lights up beside a scooter'], ['One finger', 'anywhere else looks around'], ['Round map', 'opens the big one'], ['The phone', 'at the top calls a car']],
  [['Skip', 'and you are there'], ['Get out', 'wherever you are'], ['One finger', 'looks around']]];
export class Pause {
  root = el('div', 'j-pause'); private main = el('div', 'j-panel j-main'); private thanks = el('div', 'j-panel j-thanks'); private word = el('h2'); private on!: HTMLButtonElement; private menu = el('div', 'j-menu'); private count = el('p', 'j-count'); private hour!: HTMLInputElement; private hourSaid = el('output'); private list = el('div', 'j-pairs'); open = false; private filled = false;
  constructor(private ctx: Ctx, private finds: Finds, private board: Board, private deeds: Deeds) {
    this.root.setAttribute('role', 'dialog'); this.root.setAttribute('aria-label', 'Paused'); this.main.tabIndex = -1; const left = el('div', 'j-do'), right = el('div', 'j-set'), button = (t: string, f: () => void, cls = '') => { const b = el('button', cls, t); b.onclick = f; return b; }, row = (name: string, ...x: Element[]) => { const r = el('div', 'j-row'), l = el('label', '', name); r.append(l, ...x); right.append(r); return l; };
    const go = el('p', 'j-on'); go.append(this.on = button('Ride on', () => deeds.resume(), 'j-go'), el('kbd', '', 'Esc')); const less = el('div', 'j-less'); less.append(button('Controls', () => this.set(2), 'j-only'), button('Fly in again', () => deeds.again()), button('Credits', () => this.credits(true))); left.append(this.word, this.count, go, this.menu, less);
    const h = this.hour = el('input', 'j-hour'); Object.assign(h, { type: 'range', min: '0', max: '24', step: '0.25', id: 'j-hour' }); row('Time of day', this.hourSaid, h).htmlFor = 'j-hour'; h.oninput = () => { const v = Number(h.value); this.hourSaid.textContent = said(v); ctx.emit('daytime', v % 24); };
    right.append(this.list); this.main.append(left, right); this.root.append(this.main, this.thanks, board.root);
  }
  /** 0 riding, 1 walking, 2 in a car. */ private get mode() { return this.ctx.cab?.inside ? 2 : afoot(this.ctx) ? 1 : 0; }
  /** The menu: what it says depends on where one is. */
  private label() {
    const { ctx, deeds, mode } = this, out = mode === 1 ? ctx.foot!.third : mode ? null : (ctx as any).eyes.third, t = ctx.trail; this.word.textContent = ['Foot down.', 'On foot.', 'Back seat.'][mode]; this.on.textContent = ['Ride on', 'Walk on', 'Drive on'][mode]; const l: [string, string, () => void][] = [['Map', 'M', deeds.map]];
    if (t) l.push([t.on ? `Stop recording, ${t.far}` : 'Record your ride', 'L', deeds.record]); if (t?.many) l.push([t.many > 1 ? `Your ${t.many} rides` : 'Your ride', '', deeds.rides]); l.push(['Take a photo', 'F', deeds.photo], [out === null ? 'Change the view' : out ? 'Look through your own eyes' : 'See yourself', 'C', () => { deeds.camera(); this.label(); }]); if (mode < 2) l.push([mode ? 'Back on the pavement' : 'Back on the road', 'R', deeds.road]); l.push(['Settings', '', () => this.set(0)]);
    const at = [...this.menu.children].indexOf(document.activeElement!); this.menu.replaceChildren(...l.map(([w, k, f]) => { const b = el('button', '', `<span>${w}</span>${k ? `<kbd>${cap(k)}</kbd>` : ''}`); b.dataset.key = k; b.onclick = f; return b; })); if (at >= 0) (this.menu.children[at] as HTMLElement)?.focus();
  }
  private get thumbs() { return !!this.root.parentElement?.classList.contains('touch'); }
  private pairs(box: HTMLElement) { const thumbs = this.thumbs; box.innerHTML = (thumbs ? THUMBS : KEYS)[this.mode].map(([k, w]) => `<p><span>${thumbs ? `<b>${k}</b>` : k.split(' ').map(q => `<kbd>${cap(q)}</kbd>`).join('')}</span> ${w}</p>`).join(''); return box; }
  /** What the thumbs do now, for the settings. */ help() { return this.pairs(el('div', 'j-pairs')); }
  /** The settings: which page. */ set(page: number) { this.root.classList.add('set'); this.board.show(page); }
  private unset() { const c = this.root.classList; if (!c.contains('set')) return; c.remove('set'); this.board.hide(); this.label(); this.pairs(this.list); const b = [...this.menu.children].find(q => /^Settings/.test(q.textContent!)) as HTMLElement | undefined; b?.focus({ preventScroll: true }); }
  show() { this.open = true; const h = (this.ctx as any).hour ?? 16.5; this.hour.value = String(h); this.hourSaid.textContent = said(h); const n = this.finds.count, all = this.finds.all.length; this.count.textContent = n ? `${n} of ${all} small stories found` : `${all} small stories to find`; this.label(); this.pairs(this.list); this.credits(false); this.root.classList.remove('set'); this.root.classList.add('on'); this.main.scrollTop = 0; this.main.focus({ preventScroll: true }); }
  /** The keys of the menu work here too; arrows go through it, Enter rides on. True: taken. */
  key(e: KeyboardEvent): boolean {
    if (e.metaKey || e.ctrlKey || e.altKey || this.root.matches('.thanks')) return false; if (this.root.matches('.set')) return this.board.key(e); const a = document.activeElement as HTMLElement | null, free = !a || a === document.body || a === this.main; if (free && (e.key === 'Enter' || e.key === ' ')) { this.deeds.resume(); return true; }
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && a?.tagName !== 'INPUT') { const l = [this.on, ...this.menu.children] as HTMLElement[], k = l.indexOf(a!); l[(k < 0 ? 0 : k + (e.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length].focus(); return true; } const c = this.ctx.input.code(e), b = /^Key/.test(c) && this.menu.querySelector<HTMLButtonElement>(`[data-key="${c[3]}"]`); if (!b) return false; b.click(); return true;
  }
  hide() { this.open = false; this.board.hide(); this.root.classList.remove('on'); (document.activeElement as HTMLElement)?.blur?.(); }
  /** True when it went back one page. */
  back() { const c = this.root.classList; if (c.contains('set')) { if (!this.board.back()) this.unset(); return true; } if (!c.contains('thanks')) return false; this.credits(false); return true; }
  private async credits(on: boolean) {
    this.root.classList.toggle('thanks', on); if (!on || this.filled) return; this.filled = true; const t = this.thanks; t.append(el('h2', '', 'Credits'), el('p', 'j-count', 'This city stands on open work. All of it, with its licenses:')); const box = el('div', 'j-list'); t.append(box); const b = el('button', 'j-go', 'Back'); b.onclick = () => this.credits(false); t.append(b); b.focus({ preventScroll: true });
    try { const l = await json(new URL('credits.json', document.baseURI)) as any[], by = new Map<string, any[]>(); for (const c of l) by.get(c.for)?.push(c) ?? by.set(c.for, [c]); for (const [k, v] of by) { const s = el('section'), h = el('h3'); h.textContent = k; s.append(h); for (const c of v) { const p = el('p'), a = c.url && /^https?:/.test(c.url) ? el('a') : el('b'); a.textContent = c.name; if (a instanceof HTMLAnchorElement) { a.href = c.url; a.target = '_blank'; a.rel = 'noreferrer'; } const r = el('span'); r.textContent = `, by ${c.by}. ${c.licence[0].toUpperCase() + c.licence.slice(1)}${c.changed ? '. ' + c.changed[0].toUpperCase() + c.changed.slice(1) : ''}.`; p.append(a, r); s.append(p); } box.append(s); } } catch { box.textContent = 'The list did not load. It is in credits.json.'; }
  }
}
