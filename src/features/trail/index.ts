/** Records a ride: L (on phones the round red button) begins, L ends, and the way is a route for Strava, Ride with GPS or a bike computer. Nothing is written down before one asks for it. See docs/trail.md. */
import { count } from '../../core/count'; import type { Ctx, Feature } from '../../core/types'; import { hoodName, short } from '../journey/carto'; import { cap } from '../journey/caps'; import { el } from '../journey/hud'; import { feature as journey } from '../journey/index'; import { LEAST, Rides, fine, long, miles, type Ride } from './rides'; import './style.css'; import { View, line, link, word } from './view'; import { JUMP, STEP, Way } from './way';
let ctx: Ctx, /** What is being recorded, since when, and how much of it has been put away. */ way: Way | null = null, began = 0, held = 0, rides: Rides, view: View, begun = false;
const mark = el('button', 'j-rec', '<i></i><b></b><span><kbd>L</kbd>stop</span>'), pad = el('button', 't-pad', '<i></i>'), says = el('p');
/** "Nob Hill to Mission", within one neighborhood "Along Valencia St": what the route is called in Strava. */
function called(w: Way) {
  const hood = (k: number) => hoodName(ctx.graph.hoodAt(w.x[k], w.z[k])) || (w.z[k] < -5900 ? 'Marin' : 'San Francisco'), e = w.n - 1, a = hood(0), b = hood(e); if (Math.hypot(w.x[0] - w.x[e], w.z[0] - w.z[e]) > 150) { if (a !== b) return `${a} to ${b}`; const road = (k: number) => short(ctx.graph.nearest(w.x[k], w.z[k], 40, q => !!q.name)?.edge.name ?? ''), s = road(Math.min(3, e)), t = road(Math.max(0, e - 3)); return !s || !t ? `Through ${a}` : s === t ? `Along ${s}` : `${s} to ${t}`; }
  let f = 0, d = 0; for (let k = 0; k < w.n; k++) { const q = Math.hypot(w.x[k] - w.x[0], w.z[k] - w.z[0]); if (q > d) { d = q; f = k; } } const c = hood(f); return c === a ? `Around ${a}` : `${a} to ${c} and back`;
}
const rec = {
  get on() { return !!way; }, get far() { return fine(way?.len ?? 0); }, get many() { return rides?.list.length ?? 0; }, draw,
  toggle() { if (!begun) return; const s = journey.state; if (s !== 'ride' && s !== 'map') return; if (way) end(); else { start(); if (s === 'map') journey.hideMap(); } },
  show() { if (!begun) return; if (journey.state === 'ride') journey.showMap(); if (journey.state === 'map') view.show(); }
};
function start() { way = new Way(); began = Date.now(); held = 0; journey.hud.used('rec'); count('trail:started'); tell(); }
/** Ends the recording. What is long enough is kept, and stands on the big map with one button under it. `by`: it ended by itself, and nobody asked to see it. */
function end(by = false): Ride | null {
  const w = way!, t = began; way = null; journey.hud.repaint(); if (w.len < LEAST) { rides.drop(t); count('trail:too_short'); if (journey.state === 'ride') journey.hud.say('Too short to keep. The recording is off', 4, 'trail'); tell(); if (view.open) view.write(); return null; }
  const r = rides.add(t, w); count('trail:saved', { miles: miles(r.len), feet_up: Math.round(r.climb * 3.28), minutes: Math.round((Date.now() - t) / 6000) / 10 }); tell(); if (by) { journey.hud.say(`Your ride is saved, ${long(r.len)}. The recording is off`, 7, 'trail'); return r; } if (journey.state === 'ride') journey.showMap(); view.show(r); return r;
}
/** The mark beside the dial, the button for the thumb, the line on the big map. */
function tell() {
  const on = !!way; mark.classList.toggle('on', on); mark.tabIndex = on ? 0 : -1; pad.classList.toggle('on', on); pad.setAttribute('aria-label', on ? 'Stop recording' : 'Record a ride'); miled();
  const n = rides.list.length, go = word(on ? 'Stop' : 'record a ride', () => rec.toggle()), all = word(n > 1 ? `your ${n} rides` : 'your ride', () => view.show()); if (on) { says.replaceChildren('Recording, ', el('b', 't-far', rec.far), '. ', go, '.'); return; } says.replaceChildren('Or ', go, ...n ? [', or see ', all, '.'] : [' for Strava, or ', link('draw one'), '.']);
}
function miled() { const s = rec.far, b = mark.children[1]; if (b.textContent !== s) b.textContent = s; }
function draw(g: CanvasRenderingContext2D, X: (x: number) => number, Y: (z: number) => number, wide: number) { if (wide > 4 && view.open) view.draw(g, X, Y, wide); if (way) line(g, way, X, Y, wide); }
function begin() {
  begun = true; rides = new Rides(called); view = new View(ctx, rides, rec); rides.changed = () => { tell(); if (view.open) view.write(); }; ctx.trail = rec; const h = journey.hud; h.side.append(mark); h.touchbar.prepend(pad); mark.setAttribute('aria-label', 'Stop recording'); mark.onclick = pad.onclick = () => { rec.toggle(); mark.blur(); pad.blur(); }; journey.map.more.prepend(says); ctx.input.press('KeyL', () => rec.toggle()); const renew = () => { mark.querySelector('kbd')!.textContent = cap('L'); tell(); }; renew(); ctx.on('set', n => { if (n === 'keys' || n === 'units') renew(); });
  ctx.on('journey', s => { if (s === 'map') { tell(); journey.map.below(); } }); const hold = () => { if (way && way.len >= LEAST) rides.hold(began, way); }; addEventListener('pagehide', hold); document.addEventListener('visibilitychange', () => { if (document.hidden) hold(); }); tell();
}
export const feature: Feature & { readonly way: Way | null; readonly rides: Rides; readonly view: View; rec: typeof rec; file(): Promise<string> } = {
  name: 'trail', init(c) { ctx = c; }, rec, get way() { return way; }, get rides() { return rides; }, get view() { return view; }, /** For tools. */ file: () => rides.file(rides.list[0]).text(),
  frame() {
    if (!begun) { if (!journey.map) return; begin(); } if (!way || journey.state !== 'ride' || ctx.cab?.inside) return; const r = ctx.ride, n = way.n; if (!n) { way.put(r.x, r.z, r.y); return; }
    const x = way.x[n - 1], z = way.z[n - 1], d = Math.hypot(r.x - x, r.z - z); if (d < STEP) return;
    // flown there over the map, or set down by a car: no line leads there. What has been ridden is a ride; if that is nothing yet, the recording begins here
    if (d > JUMP) { if (way.len >= LEAST) end(true); else { way = new Way(); way.put(r.x, r.z, r.y); journey.hud.repaint(); miled(); } return; }
    way.put(r.x, r.z, r.y); journey.hud.trace(x, z, r.x, r.z); miled(); if (way.len - held > 400) { held = way.len; rides.hold(began, way); }
  }
};
