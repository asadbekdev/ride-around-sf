/** Tells the owner of the site how the game is used: how many ride, for how long, how far, how smoothly, what goes wrong. No names and no coordinates go here; the ways people ride are in our own record (log.ts). See docs/count.md.
 *  The dashboard counts events by name and shows no more of their facts than the last ones, so what is to be compared stands in the name, after a colon: `rode:5_min`, `area:north_beach`. */
import type { Ctx } from './types'; import { logging, note, send as keep } from './log'; import { start as begin } from './begin'; import { spare } from './tiers'; import { restart } from './lost';
type Facts = Record<string, string | number | boolean>;
/** index.html puts a waiting line at `window.oa`; the counter (public/oa-0.8.0.js) takes it over when it has loaded. Without either this does nothing. */
export function count(name: string, facts?: Facts) { note(name, facts); const oa = (window as any).oa; try { if (typeof oa === 'function') oa('track', name, facts); else oa?.track?.(name, facts); } catch { /* counting must never disturb the ride */ } }
/** Sends what waits now: the page is about to go. */
const send = () => { keep(true); try { (window as any).oa?.flush?.(); } catch { /* as above */ } };
/** What the title script has to report about a start that gets stuck or breaks goes out at once. `last`: the page is about to go. */
if (begin()) begin()!.tell = (name, facts, last) => { count(name, facts); if (last) send(); else { keep(); try { (window as any).oa?.flush?.(); } catch { /* as above */ } } };
const seconds = () => Math.round(performance.now() / 100) / 10, tenth = (v: number) => Math.round(v * 10) / 10;
/** Names of events are plain: letters, digits, `_`. */
const plain = (s: unknown) => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f'\u2019]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 48) || 'other';
const said = new Set<string>(); /** The same thing only once a visit. */ const once = (name: string, facts?: Facts) => { if (!said.has(name)) { said.add(name); count(name, facts); } };
const MILE = 1609.344, MINUTES = [1, 5, 15, 30, 60], MILES = [1, 3, 5, 10, 26], /** Seconds of riding before a neighborhood counts, and before the pictures are judged. */ STAY = 20, SETTLED = 60;

// Somebody goes before the ride has begun. Listens from the first moment on, and stops when the ride begins.
let stage = 'loading', gone = false, ended: (() => void) | null = null;
addEventListener('pagehide', () => { if (gone) return; gone = true; const s = seconds(); if (ended) ended(); else count(`left:${stage}_${s < 10 ? 'within_10s' : s < 30 ? '10_to_30s' : 'after_30s'}`, { after_s: s }); send(); });

// What goes wrong in our own code, three times a visit at most. Of the message only the words: no addresses, no numbers.
let wrong = 0; const trouble = (e: unknown, at = '') => { const m = String((e as Error)?.message ?? e ?? ''); if (/ResizeObserver|^Script error|start the audio device/.test(m) /* no loudspeaker just now: the ride goes on without sound */ || wrong >= 20) return; note('error', { what: `${(e as Error)?.name ?? 'Error'}: ${m}`.slice(0, 300), where: at.split(/[?#]/)[0].split('/').pop()!, stack: String((e as Error)?.stack ?? '').replace(/[?#][^\s:)]*/g, '').slice(0, 1200), stage }); if (wrong++ >= 3) return; count('problem:error', { what: `${(e as Error)?.name ?? 'Error'}: ${m.replace(/\w+:\/\/\S+/g, '').replace(/\d+/g, '#')}`.slice(0, 140), where: at.split(/[?#]/)[0].split('/').pop()!.slice(0, 60), stage }); };
addEventListener('error', e => { if (e.error && e.filename.startsWith(location.origin)) trouble(e.error, e.filename); }); addEventListener('unhandledrejection', e => { if (e.reason instanceof Error && !/abort/i.test(e.reason.name) && !/extension:/.test(e.reason.stack ?? '')) trouble(e.reason); });

export function counting(ctx: Ctx) {
  const c = ctx as any, touch = matchMedia('(pointer: coarse)').matches, on = touch ? 'phone' : 'computer', engine = () => (ctx.renderer as any).backend?.isWebGPUBackend ? 'webgpu' : 'webgl2', hood = () => ctx.graph.hoodAt(ctx.ride.x, ctx.ride.z).split(' / ')[0], foot = () => !!c.foot?.on;
  logging(ctx); let begun = false, state = '', last = 0, ridden = 0, walked = 0, way = 0, odo = 0, top = 0, hits = 0, stories = 0, photos = 0, minute = 0, stroll = 0, mile = 0, area = '', here = 0, third: unknown, worst = 1e3, sum = 0, looks = 0, tier = ''; const areas = new Set<string>();
  // the title stands until its button is pressed; how long somebody looked at it although all was ready is not waiting
  let idle = 0; const start = () => { stage = 'flight'; idle = tenth(c.start?.idle ?? 0); count('flight_started', { wait_s: seconds(), at_the_button_s: idle }); }; if (c.staged) { stage = 'title'; count('flight_loaded', { wait_s: seconds(), engine: engine() }); if (c.start) start(); else ctx.on('start', start); }
  ctx.on('journey', (s: string) => {
    state = s; if (s === 'map' && begun) once('use:map'); if (s === 'pause' && begun && !document.hidden) once('use:pause'); if (s !== 'ride' || begun || !c.staged) return;
    begun = true; stage = 'ride'; third = c.eyes?.third; odo = ctx.ride.odo; tier = ctx.quality; count('ride_started', { wait_s: tenth(seconds() - idle), flight: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'none' : 'watched', quality: ctx.quality, engine: engine(), touch });
    ended = () => count('ride_ended', { minutes: tenth(ridden / 60), miles: tenth(way / MILE), minutes_on_foot: tenth(walked / 60), top_mph: Math.round(top * 2.23694), neighborhoods: areas.size, stories, photos, hits, fps: looks ? Math.round(sum / looks) : 0, quality: ctx.quality, touch });
  });
  // once a second: minutes and miles in which the wheels turn, minutes on foot, the neighborhood, the pictures
  setInterval(() => {
    const now = performance.now(), dt = Math.min(2, (now - last) / 1000), v = Math.abs(ctx.ride.speed), d = ctx.ride.odo - odo; last = now; odo = ctx.ride.odo; if (((window as any).scoot?.error ?? 0) > 0) once('problem:broken_part', { stage });
    if (!begun || ctx.paused || ctx.cameraman || document.hidden) return; if (c.eyes && c.eyes.third !== third) once('use:camera'); if (v < .5) return;
    if (c.cab?.inside) { /* neither rides nor walks */ } else if (foot()) { walked += dt; if (walked >= MINUTES[stroll] * 60) count(`walked:${MINUTES[stroll++]}_min`); } else {
      ridden += dt; if (d > 0 && d < 60) way += d; top = Math.max(top, v); if (ridden >= MINUTES[minute] * 60) count(`rode:${MINUTES[minute++]}_min`, { quality: ctx.quality }); if (way >= MILES[mile] * MILE) count(`rode:${MILES[mile++]}_mi`, { minutes: tenth(ridden / 60) });
    }
    const a = hood(); if (a !== area) { area = a; here = 0; } here += dt; if (a && here >= STAY && !areas.has(a)) { areas.add(a); count(`area:${plain(a)}`, { nth: areas.size }); }
    // pictures a second, from the last few hundred (main.ts keeps their times)
    const t: number[] = (window as any).scoot?.times ?? [], n = t.length - 1; if (n > 30 && t[n] - t[0] < 20000) { const f = n * 1000 / (t[n] - t[0]); sum += f; looks++; worst = Math.min(worst, f); }
    if (ridden + walked >= SETTLED && looks > 20) { const f = sum / looks; once(`fps:${on}_${f < 20 ? 'under_20' : f < 30 ? '20_to_30' : f < 45 ? '30_to_45' : f < 55 ? '45_to_55' : '55_up'}`, { fps: Math.round(f), worst: Math.round(worst), quality: ctx.quality, engine: engine(), pixels: Math.round((c.share ?? 1) * 100) }); if (!said.has('judged')) { said.add('judged'); count(`picture:${on}_${ctx.quality}`); } }
  }, 1000);
  ctx.on('quality', (q: string) => { if (!begun || q === tier) return; const down = 'high mid low'.indexOf(q) > 'high mid low'.indexOf(tier); tier = q; once(state === 'pause' ? `quality:picked_${q}` : `quality:auto_${down ? 'down' : 'up'}`, { to: q, after_s: seconds() }); });
  ctx.on('find', (f: { title: string; n: number }) => { stories++; count('story_found', { story: f.title, found: f.n }); once(`story:${plain(f.title)}`); });
  ctx.on('picked', (p: { kind: string; title: string }) => { const named = p.kind === 'place' || p.kind === 'find'; count('place_picked', named ? { kind: p.kind, place: p.title } : { kind: p.kind }); once(`pick:${named ? plain(p.title) : plain(p.kind)}`); });
  /* what was typed is nobody's business: only whether something was found, and what sort of thing */ ctx.on('sought', (f: { found: boolean; kind?: string }) => { count('map_search', { found: f.found, kind: f.kind ?? 'none' }); once(`search:${f.found ? plain(f.kind) : 'nothing'}`); });
  ctx.on('photo', () => { photos++; count('photo_taken'); }); ctx.on('hold', (car: unknown) => { if (car) once('cable_car_held'); }); ctx.on('park', () => once('use:park')); ctx.on('bell', () => once('use:bell'));
  ctx.on('volume', (v: number) => { if (state === 'pause' && v === 0) once('use:sound_off'); }); ctx.on('daytime', () => { if (state === 'pause') once('use:time_of_day'); });
  ctx.on('hit', (h: { with?: { kind?: string } }) => { hits++; once(`hit:${plain(h.with?.kind)}`); }); ctx.on('rescue', () => { if (begun) once('problem:stuck', { neighborhood: hood() }); });
  ctx.on('foot', (f: { on: boolean; own?: boolean }) => { if (f.on) once('walk:got_off'); else if (f.own === false) once('walk:took_another_scooter'); });
}
/** The graphics card goes away, now or later, also while all still loads (what the player sees then: lost.ts). */
export function losing(r: any, quality: string) { const lost = r.onDeviceLost, mine = r.onDeviceLost = (i: any) => { once('problem:graphics_lost', { stage, quality: (window as any).scoot?.ctx.quality ?? quality, engine: r.backend?.isWebGPUBackend ? 'webgpu' : 'webgl2', after_s: seconds(), /* phones take the card away from pages nobody looks at: that is no failure of ours */ hidden: document.hidden, /* already on the lightest picture there is (tiers.ts) */ spare: spare.on, window: `${innerWidth}x${innerHeight}` }); send(); lost?.call(r, i); if (r.onDeviceLost === mine && !restart()) begin()?.fail('graphics lost'); /* lost.ts is not at work yet */ }; }
/** The start broke. Is it because nothing can be drawn here at all? Then no second try helps, and this counts it. */
export function cannot(e: unknown) { const gl = (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })(); note('error', { what: String(e).slice(0, 300), stack: String((e as Error)?.stack ?? '').replace(/[?#][^\s:)]*/g, '').slice(0, 1200), stage }); if (gl) return false; stage = 'cannot_run'; count('cannot_run', { why: 'no graphics', after_s: seconds(), webgpu: 'gpu' in navigator, window: `${innerWidth}x${innerHeight}`, touch: navigator.maxTouchPoints > 0 }); count('problem:cannot_run_no_graphics'); return true; }
