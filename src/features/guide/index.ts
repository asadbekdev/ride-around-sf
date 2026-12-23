/** Shows the way along a route drawn at https://ridearoundsf.com/routes/: a band of light on the street, the line on the dial and on the big map, the next turn at the upper edge, the arrow on the scooter's display. Without a route in the address it does nothing at all. See docs/guide.md. */
import type { Ctx, Feature } from '../../core/types'; import { count } from '../../core/count'; import { metric } from '../../core/settings'; import { feature as journey } from '../journey/index'; import { INK } from '../journey/carto'; import { el, facing } from '../journey/hud'; import { given } from './given'; import { Line } from './line'; import { at, nearest, type Way } from './way'; import './style.css';
/** Metres beside the line at which one has left it, and at which one is back. */ const LEFT = 38, BACK = 24, /** This near to the end one is there. */ END = 13, TAU = Math.PI * 2, DRAW = 'https://ridearoundsf.com/routes/', LIME = '#a5d61a';
const one = (v: number) => v < 9.95 ? v.toFixed(1) : String(Math.round(v));
/** How far, as one says it to somebody riding. */
const far = (m: number) => { if (metric()) return m < 950 ? `${m < 100 ? Math.max(10, Math.round(m / 10) * 10) : Math.round(m / 50) * 50} m` : `${one(m / 1000)} km`; const f = m * 3.28084; return f < 950 ? `${f < 200 ? Math.max(20, Math.round(f / 20) * 20) : Math.round(f / 50) * 50} ft` : `${one(m / 1609.344)} mi`; }, long = (m: number) => metric() ? `${one(m / 1000)} km` : `${one(m / 1609.344)} mi`;
const said = (a: number) => { const b = Math.abs(a) * 180 / Math.PI, s = a < 0 ? 'left' : 'right'; return b < 18 ? 'Straight on' : b < 50 ? `Keep ${s}` : b < 125 ? `Turn ${s}` : b < 152 ? `Sharp ${s}` : 'Turn around'; };
/** An arrow that turns the way the street does. */
function arrow(a: number) {
  if (Math.abs(a) > 2.6) return `<path${a > 0 ? ' transform="scale(-1 1)"' : ''} d="M7 12V-3a6 6 0 0 0-12 0V7M-9.5 2.5-5 7.5-.5 2.5"/>`; if (Math.abs(a) < .05) return '<path d="M0 12V-11M-5.5-5.5 0-11 5.5-5.5"/>';
  const s = Math.sign(a), b = Math.min(Math.abs(a), 2.16), sharp = b > 1.95, l = sharp ? 15.5 : 12, r = sharp ? 6.2 : 7, x = -s * (sharp ? 6.5 : b > .9 ? 5.5 : 3), y = sharp ? -10 : b > 1.2 ? -4 : 1, c = s * b, ex = x + Math.sin(c) * l, ey = y - Math.cos(c) * l, h = (t: number) => `${(ex - Math.sin(c + t) * r).toFixed(1)} ${(ey + Math.cos(c + t) * r).toFixed(1)}`, tip = `${ex.toFixed(1)} ${ey.toFixed(1)}`; return `<path d="M${x.toFixed(1)} 12V${y}L${tip}M${h(.75)}L${tip}L${h(-.75)}"/>`;
}
const FLAG = '<path d="M-6 12V-11M-6-10H8L4.5-5 8 0H-6"/>';
export class Guide {
  /** Metres one has come along the route; how far beside it one is. */ d = 0; off = 0; lost = false; done = false; line: Line; private box = el('div', 'g'); private sign = el('i'); private head = el('b'); private near = el('span'); private tick = 0; private x = 1e9; private z = 0; /** Which way one moves, measured from (mx, mz). */ private hx = 0; private hz = 0; private mx = 0; private mz = 0; private was = ''; private began = 0; private ridden = 0; private rode = false; private half = false; private gone = 0; private strayed = false; private seen = false; /** In a taxi, or with the phone in the hand: no sign. */ private away = false;
  constructor(private ctx: Ctx, readonly w: Way) {
    this.d = w.from; this.line = new Line(ctx, w, matchMedia('(prefers-reduced-motion: reduce)').matches); const t = el('p'); t.append(this.near, this.head); this.box.append(this.sign, t); this.box.setAttribute('role', 'status'); (journey.hud.root as HTMLElement).append(this.box); this.root.classList.add('guided');
  }
  /** On phones the name of the street makes room for the next turn. */ private get root() { return (journey.hud.root as HTMLElement).parentElement!; }
  /** The dial draws the way again. */ private fresh() { journey.hud.repaint(); }
  /** Draws the way on a map: thin where one has been, bright where one still goes. */
  draw(g: CanvasRenderingContext2D, X: (x: number) => number, Y: (z: number) => number, wide: number) {
    const w = this.w, run = (a: number, b: number) => { const p = at(w, a), q = at(w, b); g.beginPath(); g.moveTo(X(p.x), Y(p.z)); for (let k = 0; k < w.n; k++) if (w.d[k] > a && w.d[k] < b) g.lineTo(X(w.x[k]), Y(w.z[k])); g.lineTo(X(q.x), Y(q.z)); }; g.save(); g.lineJoin = g.lineCap = 'round'; g.strokeStyle = INK;
    if (this.d > 5) { g.globalAlpha = .4; g.lineWidth = wide * .5; run(0, this.d); g.stroke(); g.globalAlpha = 1; } run(this.d, w.len); g.lineWidth = wide + 3; g.stroke(); g.strokeStyle = LIME; g.lineWidth = wide; g.stroke(); const x = X(w.x[w.n - 1]), y = Y(w.z[w.n - 1]), r = wide * 1.15; g.fillStyle = INK; g.beginPath(); g.arc(x, y, r + 2, 0, 7); g.fill(); g.fillStyle = '#fffaf0'; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.fillStyle = INK; g.fillRect(x - r * .4, y - r * .4, r * .8, r * .8); g.restore();
  }
  frame(dt: number) {
    const { ctx, w } = this, r = ctx.ride, riding = journey.state === 'ride'; if (this.gone) return; if ((this.tick -= dt) < 0 && riding) { this.tick = .1; this.find(r.x, r.z); this.tell(); }
    const away = !!(ctx.cab?.inside || ctx.phone?.up); if (away !== this.away) { this.away = away; this.box.classList.toggle('on', !away); } this.line.frame(dt, this.d, !this.done); if (this.done || !riding) return;
    // the arrow on the scooter's display: a little ahead on the way, further when one is fast; from beside it, to its nearest place
    const p = this.line.spot(this.d + (this.lost ? 6 : 9 + Math.abs(r.speed) * 1.1)), g = ctx.goal; if (g) { g.x = p.x; g.z = p.z; } else ctx.goal = p;
  }
  /** Where on the way one is. First close by, so that a way that crosses itself or ends where it began is no riddle; everywhere, once one has left it or has been flown somewhere else. */
  private find(x: number, z: number) {
    const w = this.w, hop = Math.hypot(x - this.x, z - this.z) > 45, mx = x - this.mx, mz = z - this.mz, m = Math.hypot(mx, mz); if (m > 1.2) { const on = m < 12 ? 1 / m : 0; this.hx = mx * on; this.hz = mz * on; this.mx = x; this.mz = z; }
    let q = nearest(w, x, z, Math.max(0, this.d - 30), Math.min(w.len, this.d + 90), this.hx, this.hz); if (this.x > 1e8 && q.far < 60) { /* begins here */ } else if (hop || q.far > LEFT) { const all = nearest(w, x, z, 0, w.len, this.hx, this.hz); if (all.far < q.far - 12) { q = all; this.fresh(); } } this.x = x; this.z = z;
    const d = q.d; if (Math.abs(d - this.d) > 200) this.fresh(); if (Math.floor(d / 60) !== Math.floor(this.d / 60)) this.fresh(); if (Math.abs(d - this.d) < 40) this.ridden += d - this.d; this.d = d; this.off = q.far; const lost = this.lost ? q.far > BACK : q.far > LEFT; if (lost !== this.lost) { this.lost = lost; if (lost && this.rode && !this.strayed) { this.strayed = true; count('route:left_the_line'); } }
    if (!this.rode && Math.abs(this.ctx.ride.speed) > 1) { this.rode = true; this.began = this.ctx.time; count('route:started', { miles: Math.round(w.len / 160.9344) / 10 }); } if (this.rode && !this.half && !lost && d - w.from > (w.len - w.from) / 2) { this.half = true; count('route:half'); }
    if (this.rode && !this.done && w.len - d < END && q.far < 16) this.arrive();
  }
  private put(sign: string, near: string, head: string) { const k = sign + head; if (k !== this.was) { this.was = k; this.sign.innerHTML = `<svg viewBox="-14 -14 28 28" aria-hidden="true">${sign}</svg>`; this.head.textContent = head; } if (this.near.textContent !== near) this.near.textContent = near; if (!this.seen) { this.seen = true; requestAnimationFrame(() => this.box.classList.add('on')); } }
  private tell() {
    if (this.done) return; const { w, d } = this, r = this.ctx.ride;
    if (this.lost) { const p = at(w, d), a = Math.round((Math.atan2(p.x - r.x, r.z - p.z) - facing(this.ctx)) / TAU * 24) / 24 * 360; this.put('<path d="M0 12V-11M-5.5-5.5 0-11 5.5-5.5"/>', far(this.off), 'back to your route'); this.sign.style.transform = `rotate(${a}deg)`; return; } this.sign.style.transform = '';
    const t = w.turns.find(t => t.d > d - 3); if (!t) { this.put(FLAG, far(w.len - d), 'to the end'); return; } const m = t.d - d; this.put(arrow(t.angle), m < 14 ? 'Now' : far(m), t.name && t.name !== 'Path' ? t.name.replace(/\.+$/, '') : `${said(t.angle)}${t.name ? ', path' : ''}`);
  }
  private arrive() {
    const s = this.ctx.time - this.began, m = Math.floor(s / 60), whole = Math.max(0, this.ridden); this.done = true; this.fresh(); this.ctx.goal = null; count('route:finished', { miles: Math.round(whole / 160.9344) / 10, minutes: Math.round(s / 6) / 10 }); this.sign.style.transform = ''; this.box.classList.add('done');
    this.put(FLAG, 'You made it', `${whole < 160 ? far(whole) : long(whole)} in ${m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')} h` : m ? `${m} min` : `${Math.round(s)} s`}. `); const a = el('a', '', 'Draw another'); a.setAttribute('href', DRAW); a.onclick = () => count('route:another'); this.head.append(a); setTimeout(() => this.stop(), 30000);
  }
  /** Ends it. The address forgets the route, so that opening the page anew is the ordinary game. */
  stop() { if (this.gone) return; this.gone = 1; this.done = true; this.fresh(); this.ctx.goal = null; this.box.classList.remove('on'); this.root.classList.remove('guided'); offer(false); setTimeout(() => this.box.remove(), 600); this.line.dispose(); history.replaceState(null, '', location.pathname + location.search); this.ctx.guide = undefined; }
}
let begun = false;
/** A line on the big map while one follows a route: the way out of it. */
const out = el('p'); function offer(on: boolean) { if (!on) { out.remove(); return; } const b = el('button', '', 'end the route'); b.onclick = () => { count('route:ended'); feature.guide?.stop(); journey.hideMap(); }; out.replaceChildren('Or ', b, ' you are on.'); journey.map.more.append(out); }
/** Once the dial and the map are there: the features begin in no fixed order. */
function begin(ctx: Ctx) { const on = !!given && ctx.params.get('ui') !== '0' && !ctx.params.has('eye'); if (on) { ctx.guide = feature.guide = new Guide(ctx, given!); offer(true); } }
let ctx: Ctx;
export const feature: Feature & { guide?: Guide } = {
  name: 'guide', init(c) { ctx = c; },
  frame(dt) { if (!begun) { if (!journey.map) return; begun = true; begin(ctx); } feature.guide?.frame(dt); }
};
