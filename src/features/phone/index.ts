/** The phone in the player's hand: T takes it out and puts it away. A home screen with a few apps; the arrows go through it, Enter taps, Backspace goes back, and so does the mouse, which is free while the phone is up. Put away during a ride, its upper edge stays in view with the minutes on it. Walking and riding go on meanwhile. See docs/phone.md. */
import './style.css'; import type { Ctx, Feature } from '../../core/types'; import { feature as journey } from '../journey/index'; import { el } from '../journey/hud'; import { hoodName } from '../journey/carto';
export interface App { id: string; name: string; /** What stands on the tile. */ icon: string; /** Fills the page; without it the tile does `run` and the phone goes away. */ open?(page: HTMLElement): void; run?(): void; close?(): void; frame?(dt: number): void; /** True: it went back one page by itself. */ back?(): boolean }
const J = () => journey as any; let ctx: Ctx;
const MAP = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#e9dfc9"/><path d="M-2 31 50 13M13-2l9 52M33-2l7 52M-2 12l22 8" stroke="#fffaf0" stroke-width="4.5"/><path d="M8 50C12 34 26 33 30 20" fill="none" stroke="#c8452d" stroke-width="3.6" stroke-linecap="round" stroke-dasharray="1 6.2"/><path d="M31 24c-5-6-7-8-7-12a7 7 0 0 1 14 0c0 4-2 6-7 12Z" fill="#c8452d"/><circle cx="31" cy="12" r="2.6" fill="#fffaf0"/></svg>', LENS = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M0 0h48v48H0z" fill="#2b3338"/><path d="M10 16.5h6.5l3-4.5h9l3 4.5H38a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H10a3 3 0 0 1-3-3v-14a3 3 0 0 1 3-3Z" fill="#fffaf0"/><circle cx="24" cy="26" r="6.6" fill="none" stroke="#2b3338" stroke-width="3"/></svg>';
export class Phone {
  root = el('div', 'ph'); apps: App[] = []; /** In the hand. */ up = false; /** When somebody last did something with it (performance.now()). */ touched = 0; private screen = el('div', 'ph-screen'); private home = el('div', 'ph-home'); private page = el('div', 'ph-page'); private clock = el('b'); private hood = el('span'); private time = el('i'); private grid = el('div', 'ph-apps'); private strip = el('button', 'ph-strip', '<span></span><b></b>'); private now: App | null = null; private at = 0; private tick = 0; private line = ''; private button = el('button', 'ph-call', '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="2.5" width="11" height="19" rx="2.6"/><path d="M10.6 18.6h2.8"/></svg>');
  build() {
    const bar = el('div', 'ph-bar'); bar.append(this.time, el('i', 'ph-isle'), el('span', '', '<svg viewBox="0 0 17 11" aria-hidden="true"><path d="M0 8.2q0-.9.9-.9h1.2q.9 0 .9.9v1.6q0 .9-.9.9H.9q-.9 0-.9-.9zM4.6 5.7q0-.9.9-.9h1.2q.9 0 .9.9v4.1q0 .9-.9.9H5.5q-.9 0-.9-.9zM9.2 3.2q0-.9.9-.9h1.2q.9 0 .9.9v6.6q0 .9-.9.9h-1.2q-.9 0-.9-.9zM13.8.9q0-.9.9-.9h1.2q.9 0 .9.9v8.9q0 .9-.9.9h-1.2q-.9 0-.9-.9z"/></svg><em>5G</em><svg class="ph-cell" viewBox="0 0 25 12" aria-hidden="true"><rect x=".5" y=".5" width="21" height="11" rx="3.6" fill="none" stroke="currentColor" opacity=".45"/><rect x="2" y="2" width="15" height="8" rx="2.3"/><path d="M23 4.1v3.8c.9-.3 1.5-1 1.5-1.9S23.900 4.400 23 4.100z" opacity=".5"/></svg>')); const big = el('div', 'ph-clock'); big.append(this.hood, this.clock); this.home.append(big, this.grid); const low = el('button', 'ph-low'); low.setAttribute('aria-label', 'Back'); low.onclick = () => this.back();
    this.screen.append(this.home, this.page, bar, low); this.root.append(this.screen, el('i', 'ph-rim'), this.strip); this.root.setAttribute('role', 'dialog'); this.root.setAttribute('aria-label', 'Phone'); this.strip.setAttribute('role', 'status'); this.strip.onclick = () => this.show(); this.button.setAttribute('aria-label', 'Take out the phone'); this.button.onclick = () => this.toggle();
    // a button that keeps the focus would be pressed again by the space bar
    this.root.addEventListener('mousedown', e => { if (!(e.target as HTMLElement).closest('input')) e.preventDefault(); }); this.root.addEventListener('pointermove', e => { this.touched = performance.now(); const b = (e.target as HTMLElement).closest<HTMLElement>('[data-go]'); if (b && e.pointerType === 'mouse' && this.up) this.mark(this.list().indexOf(b)); }); let y0 = -1; this.root.addEventListener('pointerdown', e => { y0 = e.clientY; this.touched = performance.now(); }); addEventListener('pointerup', e => { if (y0 >= 0 && this.up && e.pointerType !== 'mouse' && e.clientY - y0 > 70) this.hide(); y0 = -1; });
    addEventListener('keydown', e => this.key(e), true);
  }
  /** One more app; first: in front of the others. */
  add(a: App, first = false) { this.apps.push(a); const b = el('button', 'ph-app', `<i>${a.icon}</i><span>${a.name}</span>`); b.dataset.go = ''; b.dataset.id = a.id; b.onclick = () => this.open(a); if (first) this.grid.prepend(b); else this.grid.append(b); }
  /** Puts it into the overlay, once that is there. */
  private hang() { const h = J().hud; if (!h || this.root.parentElement) return; h.root.append(this.root); h.touchbar.prepend(this.button); }
  private get free() { return J().state === 'ride' && !ctx.cameraman && !ctx.paused; }
  toggle() { if (this.up) this.hide(); else this.show(); }
  /** Out of the pocket; with an app: that one is open. */
  show(id = '') {
    if (!this.up) { if (!this.free) return; this.hang(); this.up = true; this.touched = performance.now(); if (!this.root.style.length) for (const n of ['wall', 'night']) this.root.style.setProperty(`--${n}`, `url(${new URL(`phone/${n}.webp`, document.baseURI).href})`); const I = ctx.input as any; I.again = I.free; I.release(); for (const k of ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']) ctx.input.keys.delete(k); J().hud.used('phone'); J().hud.said('mouse'); this.tick = 0; this.dress(); ctx.emit('phone', 'up'); }
    const busy = this.apps.find(a => a.id === (id || this.busy)); if (busy) this.open(busy, true); else if (!this.now) this.mark(0);
  }
  hide() { if (!this.up) return; this.up = false; (document.activeElement as HTMLElement | null)?.blur?.(); this.dress(); ctx.emit('phone', 'down'); const I = ctx.input as any; if (I.again) { I.again = false; ctx.input.grab(); } setTimeout(() => { if (!this.up && this.now) this.leave(); }, 420); }
  /** The app that has something going on, and what the edge of the phone says about it. */
  private busy = ''; badge(id: string, name = '', what = '') { const l = `${id}|${name}|${what}`; if (l === this.line) return; this.line = l; const was = this.busy; this.busy = what ? id : ''; if (what) { this.strip.firstElementChild!.textContent = name; this.strip.lastElementChild!.textContent = what; } if (!!was !== !!what) this.dress(); }
  /** It buzzes, in the hand or in the pocket. */
  buzz() { ctx.emit('phone', 'buzz'); this.root.classList.remove('buzz'); void this.root.offsetWidth; this.root.classList.add('buzz'); try { navigator.vibrate?.([90, 60, 90]); } catch { /* not here */ } }
  private dress() { this.hang(); const c = this.root.classList; c.toggle('up', this.up); c.toggle('peek', !this.up && !!this.busy); const p = this.root.closest('.j')?.classList; p?.toggle('phone', this.up); p?.toggle('phone-peek', !this.up && !!this.busy); }
  private open(a: App, still = false) {
    if (this.now === a) return; if (a.run) { ctx.emit('phone', 'tap'); this.hide(); a.run(); return; } this.now = a; this.page.innerHTML = ''; const t = this.grid.querySelector<HTMLElement>(`[data-id="${a.id}"]`); if (t) { const s = this.screen; this.page.style.transformOrigin = `${t.offsetLeft + this.grid.offsetLeft + t.offsetWidth / 2}px ${t.offsetTop + this.grid.offsetTop + 28}px`; void s; }
    a.open!(this.page); if (!still) ctx.emit('phone', 'tap'); this.screen.classList.toggle('still', still); this.screen.classList.add('in'); this.mark(0);
  }
  private leave() { const a = this.now; this.now = null; this.screen.classList.remove('in', 'still'); a?.close?.(); (document.activeElement as HTMLElement | null)?.blur?.(); this.mark(0); }
  /** One page back; from the home screen into the pocket. */
  back() { if (this.now?.back?.()) { ctx.emit('phone', 'tick'); return; } if (this.now && !this.busy) { ctx.emit('phone', 'tick'); this.leave(); } else this.hide(); }
  /** What can be tapped now. */
  private list() { return Array.from((this.now ? this.page : this.grid).querySelectorAll<HTMLElement>('[data-go]')).filter(b => b.offsetParent); }
  /** Marks one of them. */
  mark(k: number) { const l = this.list(); for (const b of this.screen.querySelectorAll('.at')) b.classList.remove('at'); if (!l.length) { this.at = 0; return; } this.at = Math.min(l.length - 1, Math.max(0, k)); const b = l[this.at], p = b.parentElement!; b.classList.add('at'); /* only the list itself may scroll: scrollIntoView would push the whole phone about */ if (p.scrollHeight > p.clientHeight + 2) { const y = b.offsetTop - p.offsetTop; if (y < p.scrollTop) p.scrollTop = y; else if (y + b.offsetHeight > p.scrollTop + p.clientHeight) p.scrollTop = y + b.offsetHeight - p.clientHeight; } }
  /** The app has filled its page anew. */ fresh(at = 0) { this.mark(at); }
  private key(e: KeyboardEvent) {
    if (!this.up || J().state !== 'ride' || e.metaKey || e.ctrlKey || e.altKey) return; const t = document.activeElement as HTMLInputElement | null, types = !!t?.matches?.('input') && this.root.contains(t), c = e.code, take = () => { this.touched = performance.now(); e.preventDefault(); e.stopImmediatePropagation(); };
    if (types) { if (e.isComposing) return; if (c === 'Escape') { take(); if (t!.value) { t!.value = ''; t!.dispatchEvent(new Event('input')); } else t!.blur(); return; } if (c !== 'ArrowDown' && c !== 'ArrowUp' && c !== 'Enter' && c !== 'NumpadEnter') { e.stopImmediatePropagation(); return; } }
    const l = this.list(), n = l.length; if (c === 'ArrowDown' || c === 'ArrowUp' || c === 'ArrowLeft' || c === 'ArrowRight') { take(); const d = c === 'ArrowDown' || c === 'ArrowRight' ? 1 : -1; if (n) { this.mark((this.at + d + n) % n); if (!e.repeat) ctx.emit('phone', 'tick'); } } else if (c === 'Enter' || c === 'NumpadEnter') { take(); if (!e.repeat) l[this.at]?.click(); } else if (c === 'Backspace' || c === 'Escape') { take(); if (!e.repeat) this.back(); }
  }
  frame(dt: number) {
    if (!this.root.parentElement) this.hang(); if (!this.up) return; if (!J().hud || J().state !== 'ride' && J().state !== 'pause') { this.hide(); return; } this.now?.frame?.(dt); if ((this.tick -= dt) > 0) return; this.tick = 1; const h = ((ctx as any).hour ?? 16.5) % 24, q = Math.floor(h), s = `${q % 12 || 12}:${String(Math.floor((h - q) * 60)).padStart(2, '0')}`; if (this.clock.textContent !== s) this.clock.textContent = this.time.textContent = s; this.root.classList.toggle('late', h > 19.4 || h < 6.4); const o = hoodName(ctx.graph.hoodAt(ctx.ride.x, ctx.ride.z)) || 'San Francisco'; if (this.hood.textContent !== o) this.hood.textContent = o;
  }
}
export const phone = new Phone();
export const feature: Feature & { phone: Phone } = {
  name: 'phone', phone,
  init(c) { ctx = c; (c as any).phone = phone; phone.build(); phone.add({ id: 'map', name: 'Map', icon: MAP, run: () => J().showMap() }); phone.add({ id: 'camera', name: 'Camera', icon: LENS, run: () => J().snap() }); c.input.press('KeyT', () => { if (phone.up || J().state === 'ride') phone.toggle(); }); },
  frame(dt) { phone.frame(dt); }
};
