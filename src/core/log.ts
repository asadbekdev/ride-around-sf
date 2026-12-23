/** The game's own record, kept on our own server (server/, docs/log.md): what Open Analytics gets, and what it cannot show: the way each ride took, how smooth every part of it was, what went wrong with all its details. Under the same conditions as the counter: index.html says whether anything is recorded at all. */
import type { Ctx } from './types'; import { start } from './begin';
type Facts = Record<string, unknown>;
const W = window as any, on = typeof W.oa !== 'undefined', n = navigator as any, now = () => Math.round(performance.now()), MOST = 5000, NAME = 'ridearoundsf-visitor';
const id = on ? start()?.visit ?? crypto.randomUUID() : ''; let events: [number, string, Facts?][] = [], steps: (number | string)[][] = [], about: Facts | null = null, said = 0, who: string | undefined, nth: number | undefined;
/** Somebody who comes back is known by a random number kept in the browser. */
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone ?? '';
if (on) {
  try { const k = JSON.parse(localStorage.getItem(NAME) ?? 'null'), old = k && Date.now() - k.first < 34e9 /* 13 months */; who = old ? k.who : crypto.randomUUID(); nth = old ? k.nth + 1 : 1; localStorage.setItem(NAME, JSON.stringify({ who, nth, first: old ? k.first : Date.now() })); } catch { who = nth = undefined; }
  const u = n.userAgent as string, q = new URLSearchParams(location.search), from = (() => { try { const h = new URL(document.referrer).hostname; return h === location.hostname ? '' : h; } catch { return ''; } })(), l = n.connection, is = (s: string) => matchMedia(s).matches, utm = Object.fromEntries([...q].filter(([k]) => /^utm_(source|medium|campaign|term|content)$/.test(k)).map(([k, v]) => [k, v.slice(0, 80)]));
  about = { device: /iPad|Android(?!.*Mobile)/.test(u) || n.maxTouchPoints > 1 && /Mac/.test(n.platform ?? '') ? 'tablet' : /Mobi|iPhone/.test(u) ? 'phone' : 'computer', source: utm.utm_source ?? (from || 'direct'), ...utm, from_a_link: q.has('at') || q.has('ll'), language: n.language, zone, screen: `${screen.width}x${screen.height}`, window: `${innerWidth}x${innerHeight}`, sharp: Math.round(devicePixelRatio * 100) / 100, cores: n.hardwareConcurrency, memory: n.deviceMemory, touch: is('(pointer: coarse)'), dark: is('(prefers-color-scheme: dark)'), calm: is('(prefers-reduced-motion: reduce)'), line: l && { kind: l.effectiveType, mbit: l.downlink, ms: l.rtt, saving: l.saveData }, webgpu: 'gpu' in navigator, release: /\/r\/([0-9a-f]+)\//.exec(import.meta.url)?.[1] ?? 'none' };
  setTimeout(send, 2500); setInterval(send, 10000); document.addEventListener('visibilitychange', () => { note(document.hidden ? 'hidden' : 'back'); if (document.hidden) send(true); });
  const tell = console.error; let told = 0; console.error = (...a: unknown[]) => { tell.apply(console, a); if (told++ < 20) note('console', { what: a.map(x => x instanceof Error ? `${x.name}: ${x.message}` : typeof x === 'string' ? x : typeof x).join(' ').replace(/[?#]\S*/g, '').slice(0, 300) }); };
}
export function note(name: string, facts?: Facts) { if (on && said++ < MOST) events.push(facts ? [now(), name, facts] : [now(), name]); }
/** Sends what has gathered; `last`: the page may be gone in a moment. What did not arrive is sent with the next. */
export function send(last = false) {
  if (!on || !events.length && !steps.length && !about) return; const was = { events, steps, about }, body = JSON.stringify({ id, who, nth, age: now(), ...was }), to = `${location.origin}/api/log`; events = []; steps = []; about = null;
  const back = () => { events = was.events.concat(events).slice(-1500); steps = was.steps.concat(steps).slice(-1500); about = { ...was.about, ...about }; }; if (last) { if (!n.sendBeacon?.(to, body)) back(); return; }
  fetch(to, { method: 'POST', body, headers: { 'content-type': 'text/plain' }, credentials: 'omit', keepalive: body.length < 50000 }).then(r => { if (r.status === 429 || r.status >= 500) back(); }, back);
}
export function logging(ctx: Ctx) {
  if (!on) return; const c = ctx as any, keys: Record<string, number> = {}, spot = () => ({ x: Math.round(ctx.ride.x), z: Math.round(ctx.ride.z) }), tenth = (v: number) => Math.round(v * 10) / 10; let begun = false, k = 0, ax = 1e9, az = 0, still = 0;
  ctx.on('journey', (s: string) => { note('state', { to: s }); if (s === 'ride' && !begun) { begun = true; more(); } });
  ctx.on('hit', (h: any) => note('hit', { with: h.with?.kind, mph: tenth(h.speed * 2.23694), ...spot() })); ctx.on('rescue', (r: any) => note('rescue', { on_foot: !!r?.foot, ...spot() })); ctx.on('park', () => note('park', spot())); ctx.on('photo', () => note('photo', { ...spot(), hour: tenth(c.hour ?? 0) })); ctx.on('foot', (f: any) => note('foot', { on: f.on, own: f.own, ...spot() })); ctx.on('quality', (to: string) => note('quality', { to }));
  addEventListener('keydown', e => { if ((e.target as HTMLElement)?.matches?.('input')) return; /* what is typed into the search stays there */ if (!e.repeat && /^(Key[A-Z]|Arrow\w+|Space|Shift\w+|Escape|Enter|Tab)$/.test(e.code)) keys[e.code] = (keys[e.code] ?? 0) + 1; }, true);
  /** The machine and how the start went, once one rides. */
  const more = () => {
    const i = c.renderer.backend?.device?.adapterInfo, t = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined, files = performance.getEntriesByType('resource') as PerformanceResourceTiming[], marks = Object.fromEntries(performance.getEntriesByType('mark').filter(m => m.name.startsWith('scoot ')).map(m => [m.name.slice(6), Math.round(m.startTime)]));
    about = { ...about, engine: c.renderer.backend?.isWebGPUBackend ? 'webgpu' : 'webgl2', gpu: i ? `${i.vendor} ${i.architecture}`.trim() || undefined : undefined, start: { first_byte: t && Math.round(t.responseStart), page: t && Math.round(t.domContentLoadedEventEnd), ...marks, ride: now(), files: files.length, mb: tenth(files.reduce((a, f) => a + f.transferSize, 0) / 1e6) } };
  };
  setInterval(() => {
    if (!begun || document.hidden || ctx.paused || ctx.cameraman) return; k++; const r = ctx.ride, far = Math.hypot(r.x - ax, r.z - az); still += 2;
    if (far > .7 || still >= 30) { ax = r.x; az = r.z; still = 0; steps.push([now(), tenth(r.x), tenth(r.z), Math.round(((r.yaw * 180 / Math.PI) % 360 + 360) % 360), tenth(Math.abs(r.speed)), c.foot?.on ? 'foot' : 'ride']); }
    if (k % 8 === 0) { const t: number[] = W.scoot?.times ?? [], d = t.slice(1).map((v, j) => v - t[j]).sort((a, b) => a - b), g = c.governor?.now; if (d.length > 20) note('sample', { fps: Math.round(1000 * d.length / d.reduce((a, b) => a + b, 0)), ms_95: tenth(d[Math.floor(d.length * .95)]), ms_worst: tenth(d[d.length - 1]), quality: ctx.quality, share: Math.round((c.share ?? 1) * 100), code_ms: g && tenth(g.code), card_ms: g && tenth(g.card), heap_mb: (performance as any).memory && Math.round((performance as any).memory.usedJSHeapSize / 1e6), ...spot() }); }
    if (k % 150 === 0) note('keys', { ...keys });
  }, 2000);
  addEventListener('pagehide', () => note('keys', { ...keys }), true);
}
