/** "Your rides": the big map with nothing on it but the ways one has recorded. The one that is chosen can go to Strava. */
import { count } from '../../core/count'; import { hand } from '../../core/line'; import type { Ctx } from '../../core/types'; import { BRIDGE } from '../journey/carto'; import { el } from '../journey/hud'; import { feature as journey } from '../journey/index'; import { high, long, miles, when, type Ride, type Rides } from './rides'; import type { Way } from './way';
const DRAW = 'https://ridearoundsf.com/routes/', BUILDER = 'https://www.strava.com/routes/new';
/** A button that is a word in a sentence. */
export const word = (t: string, f: () => void) => { const b = el('button', '', t); b.onclick = f; return b; };
/** The way to the page where one draws a route instead. */
export const link = (t: string) => { const a = el('a', '', t); a.setAttribute('href', DRAW); a.onclick = () => count('route:from_the_map'); return a; };
type Draw = CanvasRenderingContext2D; type At = (v: number) => number;
/** A line on a map; what is off the paper only costs time. */
function run(g: Draw, w: Way, X: At, Y: At) { const W = g.canvas.width, H = g.canvas.height; g.beginPath(); let on = false, a = 0, b = 0; for (let k = 0; k < w.n; k++) { const x = X(w.x[k]), y = Y(w.z[k]); if (k && k < w.n - 1 && Math.abs(x - a) + Math.abs(y - b) < 1.5) continue; if (k && !(a < -9 && x < -9 || b < -9 && y < -9 || a > W && x > W || b > H && y > H)) { if (!on) g.moveTo(a, b); g.lineTo(x, y); on = true; } else on = false; a = x; b = y; } }
/** The way itself: red, on the big map with paper round it. */
export function line(g: Draw, w: Way, X: At, Y: At, wide: number) { if (w.n < 2) return; g.save(); g.lineJoin = g.lineCap = 'round'; run(g, w, X, Y); if (wide > 4) { g.strokeStyle = '#fffaf0'; g.lineWidth = wide + 3; g.stroke(); } g.strokeStyle = BRIDGE; g.lineWidth = wide; g.stroke(); g.restore(); }
export class View {
  root = el('div', 't-rides'); private lead = el('p', 't-lead'); private list = el('div', 't-list'); private chosen: Ride | null = null; private over: Ride | null = null; /** Taken out of the list a moment ago. */ private gone: Ride | null = null; private sent: Ride | null = null;
  constructor(private ctx: Ctx, private rides: Rides, private rec: { readonly on: boolean; readonly far: string; toggle(): void }) { this.root.append(el('h2', '', 'Your rides'), this.lead, this.list); journey.map.root.append(this.root); }
  get open() { return journey.map.other === this; }
  /** Over the open map. `r`: the ride to look at, else the newest. */
  show(r: Ride | null = this.rides.list[0] ?? null) { const m = journey.map; m.other = this; m.root.classList.add('rides'); this.gone = this.sent = this.over = null; this.list.scrollTop = 0; this.pick(r); }
  /** Back to where one can go. */
  private leave() { const m = journey.map; m.other = null; m.root.classList.remove('rides'); m.home(); }
  private pick(r: Ride | null) { this.chosen = r; this.write(); if (!r) { journey.map.home(); return; } const w = this.rides.line(r); let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let k = 0; k < w.n; k++) { a = Math.min(a, w.x[k]); c = Math.max(c, w.x[k]); b = Math.min(b, w.z[k]); d = Math.max(d, w.z[k]); } journey.map.look(a, b, c, d); this.list.querySelector('.on')?.scrollIntoView({ block: 'nearest' }); }
  /** All words anew. */
  write() {
    const { rec, rides, list } = this, draw = link(rides.list.length ? 'draw one' : 'draw a route'); const back = word('back to the map', () => this.leave());
    if (rec.on) { const far = el('b', 't-far', rec.far); this.lead.replaceChildren('Recording, ', far, '. ', word('Stop', () => rec.toggle()), ' or go ', back, '.'); } else if (rides.list.length) this.lead.replaceChildren(word('Record another', () => rec.toggle()), ', ', draw, ', or go ', back, '.'); else this.lead.replaceChildren('Record a ride and it stays here, ready for Strava. ', word('Start now', () => rec.toggle()), ', ', draw, ' instead, or go ', back, '.');
    if (rides.full) this.lead.append(' There was no room to keep the last one. Take it to Strava now, or delete an old one.');
    const rows = rides.list.map(r => { const on = r === this.chosen, row = el('div', on ? 't-ride on' : 't-ride'), b = el('button', 't-name'), n = el('b'), s = el('span'); n.textContent = r.name; s.textContent = `${long(r.len)}${r.climb < 3 ? '' : `, ${high(r.climb)} up`}, ${when(r.t)}`; b.append(n, s); b.setAttribute('aria-expanded', String(on)); b.onclick = () => this.pick(r); b.onpointerenter = e => { if (e.pointerType === 'mouse') this.hover(r); }; b.onpointerleave = () => this.hover(null); row.append(b); if (on) row.append(this.acts(r)); return [r.t, row] as [number, HTMLElement]; });
    const g = this.gone; if (g) { const p = el('p', 't-gone', 'Deleted. '); p.append(word('Undo', () => { this.gone = null; rides.back(g); this.pick(g); })); rows.push([g.t, p]); rows.sort((a, b) => b[0] - a[0]); } list.replaceChildren(...rows.map(r => r[1]));
  }
  private acts(r: Ride) {
    const d = el('div', 't-do'), go = el('button', 'j-go', 'Take it to Strava'); go.onclick = () => void this.take(r); d.append(go, word('Delete', () => { count('trail:deleted'); this.rides.drop(r.t); this.gone = r; this.pick(null); journey.map.redraw(); }));
    if (this.sent === r) { const p = el('p', '', 'The file is on its way. '), a = el('a', '', 'Open Strava'); a.setAttribute('href', BUILDER); a.setAttribute('target', '_blank'); a.setAttribute('rel', 'noreferrer'); a.onclick = () => count('trail:to_strava'); p.append(a, ' and upload it in the route builder.'); d.append(p); } return d;
  }
  private async take(r: Ride) { if (!await hand(this.rides.file(r))) return; count('trail:taken', { miles: miles(r.len), feet_up: Math.round(r.climb * 3.28) }); this.sent = r; this.write(); }
  private hover(r: Ride | null) { if (this.over !== r) { this.over = r; journey.map.redraw(); } }
  /** While one records, the miles go on. */
  tick() { const f = this.lead.querySelector('.t-far'); if (f) f.textContent = this.rec.far; }
  /** A click on the paper: the ride that lies there. */
  click(x: number, z: number, reach: number) { let best: Ride | null = null, d = reach; for (const r of this.rides.list) { const w = this.rides.line(r); for (let k = 1; k < w.n; k++) { const dx = w.x[k] - w.x[k - 1], dz = w.z[k] - w.z[k - 1], s = Math.max(0, Math.min(1, ((x - w.x[k - 1]) * dx + (z - w.z[k - 1]) * dz) / (dx * dx + dz * dz || 1))), q = Math.hypot(w.x[k - 1] + dx * s - x, w.z[k - 1] + dz * s - z); if (q < d) { d = q; best = r; } } } if (best) this.pick(best); }
  draw(g: Draw, X: At, Y: At, wide: number) {
    const top = this.over ?? this.chosen; g.save(); g.lineJoin = g.lineCap = 'round'; g.strokeStyle = BRIDGE; g.globalAlpha = .38; g.lineWidth = 3; for (const r of this.rides.list) if (r !== top) { run(g, this.rides.line(r), X, Y); g.stroke(); } g.restore(); if (!top) return; const w = this.rides.line(top); line(g, w, X, Y, wide);
    for (const [k, fill] of [[0, '#fffaf0'], [w.n - 1, BRIDGE]] as const) { g.beginPath(); g.arc(X(w.x[k]), Y(w.z[k]), wide * 1.15, 0, 7); g.fillStyle = fill; g.strokeStyle = k ? '#fffaf0' : BRIDGE; g.lineWidth = 2.6; g.fill(); g.stroke(); }
  }
}
