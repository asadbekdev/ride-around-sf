/** The taxi app on the phone: where to, a look at the way, the car on the map while it comes, the minutes while it drives. One app for each firm (FIRMS in index.ts). */
import type { Ctx } from '../../core/types'; import { el } from '../journey/hud'; import { hoodName } from '../journey/carto'; import type { Pick, Place } from '../journey/map'; import { Mini, type Dot } from '../phone/mini'; import type { App, Phone } from '../phone/index'; import type { Firm } from './index';
const LOUPE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg>', BACK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14.5 5-7 7 7 7"/></svg>', { hypot, atan2 } = Math;
/** Metres a second from door to door, lights and all, and how much longer the streets are than the straight line. For the guess before a car is found. */ const DOOR = 4.4, ROUND = 1.27;
export const miles = (m: number) => m < 160 ? `${Math.max(50, Math.round(m * 3.281 / 50) * 50)} ft` : `${(m / 1609.344).toFixed(1)} mi`;
type Page = '' | 'where' | 'check' | 'ride';
export class TaxiApp implements App {
  id: string; name: string; icon: string; /** Where one wants to go, before a car is on its way. */ pick: Pick | null = null; private page: Page = ''; private mini: Mini; private sheet = el('div', 'ph-sheet'); private root: HTMLElement | null = null; private input: HTMLInputElement | null = null; private rows: HTMLElement | null = null; private title: HTMLElement | null = null; private sub: HTMLElement | null = null; private keys = ''; /** The phone goes back into the pocket by itself. */ private away = false; /** What went wrong; stands under the box the next time it asks where to. */ error = '';
  constructor(private ctx: Ctx, private cab: any, private journey: any, private phone: Phone, readonly firm: Firm) { this.id = firm.id; this.name = firm.name; this.icon = firm.icon; this.mini = new Mini(ctx, () => journey.carto); }
  private get mine() { return !!this.cab.state && this.cab.firm === this.firm; }
  open(root: HTMLElement) { this.root = root; root.classList.add('ph-taxi'); root.append(this.mini.root, this.sheet, el('div', 'ph-splash', this.icon)); const p = this.pick; this.pick = null; this.away = false; if (p) this.check(p); else this.turn(this.mine && this.cab.state !== 'asks' ? 'ride' : 'where'); void this.journey.map?.search?.load(); }
  close() { this.page = ''; this.root = this.input = this.rows = null; this.pick = null; this.error = ''; }
  back() { if (this.page === 'check' || this.page === 'where' && this.mine && this.cab.state !== 'asks') { this.turn(this.page === 'check' ? 'where' : 'ride'); return true; } return false; }
  /** A place was picked on the big map. */
  chosen(p: Pick) { this.pick = p; if (this.root && this.phone.up) this.check(p); else this.phone.show(this.id); }
  private button(text: string, f: () => void, cls = '') { const b = el('button', 'ph-do ' + cls); b.textContent = text; b.dataset.go = ''; b.onclick = f; return b; }
  private turn(p: Page) {
    const s = this.sheet; this.page = p; this.input = this.rows = this.title = this.sub = null; s.innerHTML = ''; s.className = 'ph-sheet ' + p; this.root!.dataset.page = p; this.keys = ''; if (p === 'where') this.where(); else if (p === 'ride') { this.title = el('strong'); this.sub = el('p'); s.append(this.title, this.sub, el('div', 'ph-keys')); this.live(); } this.look(); this.phone.fresh();
  }
  // ---- where to
  private where() {
    const box = el('div', 'ph-seek', LOUPE), i = this.input = el('input'), touch = !!this.root!.closest('.touch'); Object.assign(i, { type: 'text', autocomplete: 'off', spellcheck: false, placeholder: 'Where to?' }); i.setAttribute('aria-label', 'Where to? An address, a corner, a shop or a place'); box.append(i); box.dataset.go = ''; if (touch) i.readOnly = true; const go = () => { if (touch) { this.map(true); return; } i.focus({ preventScroll: true }); }; box.onclick = go; i.oninput = () => this.list(); i.onfocus = () => { if (touch) { i.blur(); return; } void this.journey.map.search.load().then(() => { if (this.input === i && i.value) this.list(); }); this.sheet.classList.add('types'); }; i.onblur = () => { if (!i.value) this.sheet.classList.remove('types'); };
    this.rows = el('div', 'ph-rows'); this.sheet.append(box, this.rows); if (this.error) { const e = el('p', 'ph-no'); e.textContent = this.error; this.sheet.insertBefore(e, this.rows); this.error = ''; } this.list();
  }
  private row(p: { title: string; line: string }, f: () => void) { const b = el('button', 'ph-row'), t = el('b'), l = el('span'); t.textContent = p.title; l.textContent = p.line; b.append(t, l); b.dataset.go = ''; b.onclick = f; this.rows!.append(b); }
  private list() {
    const q = this.input!.value.trim(), r = this.ctx.ride, far = (p: { x: number; z: number }) => hypot(p.x - r.x, p.z - r.z), box = this.rows!; box.innerHTML = ''; this.sheet.classList.toggle('finds', !!q); const take = (p: Pick) => () => { this.input?.blur(); this.ctx.emit('phone', 'tap'); this.check(p); };
    if (q) { const S = this.journey.map.search, l: Pick[] = S.find(q, 6); for (const p of l) this.row({ title: p.title, line: [p.line, miles(far(p))].filter(Boolean).join(', ') }, take(p)); if (!l.length) { const e = el('p', 'ph-none'); e.textContent = S.full || S.failed ? 'Nothing by that name' : 'One moment'; box.append(e); } this.phone.mark(l.length ? 1 : 0); return; }
    const l = (this.journey.places() as Place[]).filter(p => far(p) > 350).sort((a, b) => far(a) - far(b)).slice(0, innerHeight < 480 ? 2 : 3); for (const p of l) this.row({ title: p.n, line: [hoodName(this.ctx.graph.hoodAt(p.x, p.z)), miles(far(p))].filter(t => t && t !== p.n).join(', ') }, take({ kind: 'place', x: p.x, z: p.z, title: p.n, line: '', look: p.look, free: p.free })); this.row({ title: 'Pick on the map', line: 'any street in the city' }, () => this.map());
  }
  private map(types = false) { this.ctx.emit('phone', 'tap'); this.phone.hide(); this.journey.showMap(this.firm.id, types); }
  // ---- a look at it
  private check(p: Pick) {
    if (this.cab.inside) { /* one sits in it already: no more questions */ const no = this.cab.to(p); if (no) { this.error = no; this.turn('where'); } else { this.turn('ride'); this.away = true; } return; }
    this.turn('check'); this.pick = p; const r = this.ctx.ride, m = hypot(p.x - r.x, p.z - r.z) * ROUND, t = el('strong'), l = el('p'); t.textContent = p.title; l.textContent = `${miles(m)}, about ${Math.max(1, Math.round(m / DOOR / 60))} min`; const b = el('button', 'ph-back', BACK); b.setAttribute('aria-label', 'Back'); b.onclick = () => this.back(); this.sheet.append(t, l, this.button(`Request ${this.firm.name}`, () => this.send(p), 'main'), b); this.look(); this.phone.fresh();
  }
  private send(p: Pick) { const no = this.cab.request(p, this.firm); if (no) { this.error = no; this.turn('where'); this.ctx.emit('phone', 'no'); return; } this.ctx.emit('phone', 'sent'); this.pick = null; this.turn('ride'); this.away = true; this.phone.touched = performance.now(); }
  // ---- on its way, and on the way
  private live() {
    const [big, line] = this.cab.words() as [string, string]; if (this.title!.textContent !== big) this.title!.textContent = big; if (this.sub!.textContent !== line) this.sub!.textContent = line; const s = this.cab.state, k = s === 'comes' || s === 'waits' ? 'Cancel' : s === 'drives' && !this.cab.early ? 'Skip ahead|Change|Get out' : ''; if (k === this.keys) return; this.keys = k; const box = this.sheet.querySelector('.ph-keys')!; box.innerHTML = '';
    const does: Record<string, () => void> = { Cancel: () => { this.cab.cancel(); this.ctx.emit('phone', 'tick'); this.turn('where'); }, 'Skip ahead': () => { this.phone.hide(); this.cab.skip(); }, Change: () => { this.ctx.emit('phone', 'tick'); this.turn('where'); }, 'Get out': () => { this.phone.hide(); this.cab.use(); } }; for (const n of k ? k.split('|') : []) box.append(this.button(n, does[n], n === 'Skip ahead' ? 'main' : '')); this.phone.fresh();
  }
  /** What the small map shows. */
  private look() {
    const M = this.mini, r = this.ctx.ride, me: Dot = { x: r.x, z: r.z, as: 'me' }, c = this.cab.car, d = M.dots; d.length = 0; const ride = this.page === 'ride' && c && this.mine; M.line = ride ? this.cab.line : [];
    if (this.page === 'check' && this.pick) { const p: Dot = { x: this.pick.x, z: this.pick.z, as: 'pin' }; d.push(me, p); M.fit([me, p]); return; } if (!ride) { d.push(me); M.want.x = r.x; M.want.z = r.z; M.want.k = .3; return; }
    const car: Dot = { x: c.x, z: c.z, as: 'car', yaw: atan2(c.sy, -c.cy) }, p = this.cab.pick; if (this.cab.inside) { if (p) d.push({ x: p.x, z: p.z, as: 'pin' }); d.push(car); M.fit(p ? [car, p] : [car], .07, .6); } else { d.push(me, car); M.fit([me, car], .08, .7); }
  }
  frame(dt: number) {
    if (this.page === 'ride') { if (!this.mine || this.cab.state === 'goes') { if (this.away || this.cab.state) { this.phone.hide(); return; } this.turn('where'); } else this.live(); } if (this.away && performance.now() - this.phone.touched > 3000) { this.away = false; this.phone.hide(); return; } this.look(); this.mini.frame(dt);
  }
}
