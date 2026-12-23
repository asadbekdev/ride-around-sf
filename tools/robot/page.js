/** The robot rider, the part that lives in the page. tools/robot.mjs loads it into a game whose own clock has been stopped, and hands it lists of streets or places.
 *  lanes(jobs): rides streets in the right-hand lane, one after the other. wild(places): rides like a clumsy human from each place and tries to get out of whatever holds it. walls(places): starts in impossible places.
 *  Finds are { t: what, k: cause, x, z, y, e: edge, v: size, ... }. It keeps its own idea of where houses, water and decks are, so that it can tell when the game is wrong. */
import { taken } from '/src/core/taken.ts';
const HZ = 120, DT = 1 / HZ, LONG = 1.12, WATER = 10, S = window.scoot, C = S.ctx, W = C.world, G = C.graph, R = C.ride, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (v, a, b) => Math.min(Math.max(v, a), b);
let O = {}, finds = [], met = 0, simmed = 0, waited = 0, hitNow = null, active = [], quiet = false, lastRoute = null; const want = { gas: 0, brake: 0, steer: 0, kick: false };
const chan = new MessageChannel(), woke = []; chan.port1.onmessage = () => woke.shift()?.(); const breathe = () => new Promise(f => { woke.push(f); chan.port2.postMessage(0); });
export function init(o = {}) {
  O = o; C.renderer.setAnimationLoop(null); if (C.warm) { C.warm.holds = () => false; C.warm.scan = () => {}; } /* no pictures are drawn here, so nothing waits for the graphics card */ S.freeze = true; C.input.auto = want; C.cameraman = null; const r = o.near ?? 100; W.radius = { near: r, mid: r }; C.on('hit', h => { hitNow = h; }); C.on('rescue', () => { hitNow = null; });
  // the features whose frame() puts solids round the rider; the rest only draws
  active = S.features.filter(f => f.frame && ['landmarks', 'furniture', 'shops', 'cars', 'people', 'trees', 'journey'].includes(f.name) && f.name !== 'journey'); return { edges: G.edges.length, features: S.features.map(f => f.name) };
}
async function here(x, z, r = 70) { W.update(x, z); if (W.settled(x, z, r)) { W.settle(1); return; } const t = performance.now(); while (!W.settled(x, z, r)) { await breathe(); W.settle(200); W.update(x, z); if (performance.now() - t > 30000) { console.error('robot: tiles do not come', x, z); break; } } waited += performance.now() - t; }
let tick = 0; function step() { const x = R.x, z = R.z; S.step(1); C.time += DT; simmed += DT; met += Math.hypot(R.x - x, R.z - z); if (active.length && tick++ % 12 === 0) { const f = R.forward, c = C.camera; c.position.set(R.x, R.y + 1.7, R.z); c.lookAt(R.x + f.x * 10, R.y + 1.5, R.z + f.z * 10); c.updateMatrixWorld(); C.u.eye.value.copy(c.position); for (const q of active) q.frame(DT * 12, C); } }
// ---- the robot's own knowledge
const solid = new Map(); function houses(d) { const k = `${d.i}_${d.j}`; let l = solid.get(k); if (l) return l; l = []; const a = d.a; if (a.b_h) { let p = 0, r = 0; for (let b = 0; b < a.b_h.length; b++) { const rings = []; let cx = 0, cz = 0, x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let q = 0; q < a.b_rings[b]; q++) { const n = a.b_ring[r++], v = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const x = v[i * 2] = d.x0 + a.b_pts[(p + i) * 2] / 50, z = v[i * 2 + 1] = d.z0 + a.b_pts[(p + i) * 2 + 1] / 50; if (!q) { cx += x / n; cz += z / n; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); } } p += n; rings.push(v); } if (a.b_min[b] < 125 && a.b_kind[b] !== 10 && !taken(cx, cz)) l.push({ id: a.b_id[b], x0, z0, x1, z1, rings }); } } if (solid.size > 60) solid.delete(solid.keys().next().value); solid.set(k, l); return l; }
export function inside(x, z, pad = 0) { for (const s of W.slots.values()) if (s.data && s.near) for (const h of houses(s.data)) { if (x < h.x0 - pad || x > h.x1 + pad || z < h.z0 - pad || z > h.z1 + pad) continue; let odd = false; for (const v of h.rings) for (let i = 0, j = v.length - 2; i < v.length; j = i, i += 2) if (v[i + 1] > z !== v[j + 1] > z && x < (v[j] - v[i]) * (z - v[i + 1]) / (v[j + 1] - v[i + 1]) + v[i]) odd = !odd; if (odd) return h.id; } return 0; }
const free = (x, z, y, r = .34) => !W.collide(x, z, r, y).hit && !inside(x, z);
const cause = () => { const b = R.blocked; if (b && b !== 'solid') return b; const f = R.forward, c = W.collide(R.x + f.x * .46, R.z + f.z * .46, .34, R.y); if (c.hit) return c.hit.kind; const g = W.ground(R.x + f.x * .1, R.z + f.z * .1, R.y); if (g.cls === WATER && !g.deck) return 'water'; const h = W.ground(R.x + f.x * .6, R.z + f.z * .6, R.y); return h.cls === WATER && !h.deck ? 'water' : h.y - R.y > .4 ? 'step' : W.ground(R.x, R.z, R.y).cls === 5 ? 'sand' : 'nothing seen'; };
C.on('rescue', () => { helped.rescues++; if (P) fresh(); }); let helped = { rescues: 0, walks: 0 };
const log = (t, k, v, more) => { if (quiet) return; const o = { t, k, v: +(+v).toFixed(2), x: +R.x.toFixed(1), z: +R.z.toFixed(1), y: +R.y.toFixed(2), e: O.edge ?? G.nearest(R.x, R.z, 30)?.edge.id ?? -1, m: O.mode, ...more }; finds.push(o); if (finds.length > 60000) finds.length = 60000; };
// ---- what is looked at all the time
let P = null; function fresh() { P = { x: R.x, z: R.z, y: R.y, s: 0, still: 0, in: 0, wet: 0, deck: 0, air: 0, t: 0, far: 0, hist: [], steep: 0, low: 0 }; hitNow = null; }
function watch(edge) {
  const p = P, dx = R.x - p.x, dz = R.z - p.z, d = Math.hypot(dx, dz), dy = R.y - p.y; p.t += DT;
  if (d > Math.abs(R.speed) * DT + .12) log('flung', hitNow?.with.kind ?? 'push', d); if (Math.abs(dy) > .12 + d * .7) p.low += Math.abs(dy); else { if (p.low > .5) log('jump', 'height', p.low); p.low = 0; }
  if (hitNow) { const h = hitNow; hitNow = null; if (O.mode === 'lane' || h.speed > 6) log('hit', h.with.kind, h.speed, { into: +h.into.toFixed(2), ox: +h.with.x.toFixed(1), oz: +h.with.z.toFixed(1) }); }
  p.x = R.x; p.z = R.z; p.y = R.y; p.far += d; p.s += d;
  if (p.s > 1.5) { p.s = 0; const g = W.ground(R.x, R.z, R.y); if (g.y - R.y > .4 || R.y - g.y > 3 && !g.deck) { p.air++; if (p.air === 3) log(R.y > g.y ? 'floating' : 'sunk', g.deck ? 'deck' : 'land', R.y - g.y); } else p.air = 0;
    if (g.cls === WATER && !g.deck || R.y < .2) { if (p.wet++ === 0) log('under water', 'water', R.y); } else p.wet = 0; if (!R.deck && !g.deck) { const h = inside(R.x, R.z); if (h) { if (p.in++ === 0) log('inside', 'house', h); } else p.in = 0; }
    p.hist.push(p.far, R.y); if (p.hist.length > 6) p.hist.splice(0, 2); if (p.hist.length === 6) { const s = (p.hist[5] - p.hist[1]) / (p.hist[4] - p.hist[0] || 1); if (Math.abs(s) > (g.deck ? .13 : O.mode === 'wild' ? .9 : .38)) { if (Math.abs(s) > p.steep) p.steep = Math.abs(s); } else if (p.steep) { log('steep', g.deck ? 'deck' : 'land', p.steep); p.steep = 0; } }
    if (edge?.bridge && !edge.tunnel) { const q = G.on(edge, R.x, R.z), h = G.level(edge, q.s); if (q.dist < 12 && q.s > 1 && q.s < edge.len - 1 && Math.abs(R.y - h) > 1.2) { if (p.deck++ === 0) log('fell', 'deck', R.y - h); } else p.deck = 0; }
  }
}
// ---- riding a street
/** Points of the right-hand lane from one crossing to the next. dir 1 = as the edge runs. */
function lane(e, dir) { const a = dir > 0 ? e.sa : e.sb, b = dir > 0 ? e.sb : e.sa, out = [], n = e.len - a - b < 2 ? 1 : Math.max(2, Math.ceil((e.len - a - b) / 1.5)); for (let k = 0; k < n; k++) { const s = n === 1 ? e.len * (a + .01) / (a + b + .02) : a + (e.len - a - b) * k / (n - 1), u = dir > 0 ? s : e.len - s, p = G.along(e, u), l = G.lane(e, u, dir); if (!W.have.has(`${Math.floor(l.x / 256)}_${Math.floor(l.z / 256)}`)) { if (out.length) break; continue; } out.push([l.x, l.z, p.dx * dir, p.dz * dir]); } if (!out.length) out.push([1e9, 1e9, 1, 0]); return out; }        // up to where the city ends
function join(A, B) { const [x0, z0, dx, dz] = A, [x1, z1, ex, ez] = B, L = Math.hypot(x1 - x0, z1 - z0), out = [], h = L * .4, n = Math.ceil(L / 1.5); for (let k = 1; k < n; k++) { const t = k / n, u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t; out.push([a * x0 + b * (x0 + dx * h) + c * (x1 - ex * h) + d * x1, a * z0 + b * (z0 + dz * h) + c * (z1 - ez * h) + d * z1, 0, 0]); } return out; }
const other = (e, n) => e.a === n ? e.b : e.a, key = (e, d) => e.id * 2 + (d > 0 ? 0 : 1);
/** jobs: numbers edge * 2 + (1 when ridden against its line). Rides them all, chained where they meet. */
export async function lanes(jobs, o = {}) {
  O.mode = 'lane'; const t0 = performance.now(), todo = new Set(jobs), done = new Set(); met = simmed = waited = 0; finds = [];
  const next = (e, d) => { const n = d > 0 ? e.b : e.a, pd = lane(e, d).at(-1); let best = null, sc = -9; for (const k of G.out[n]) { const q = G.edges[k]; if (q === e) continue; const dq = q.a === n ? 1 : -1; if (!todo.has(key(q, dq))) continue; const f = lane(q, dq)[0], c = f[0] > 1e8 ? -9 : f[2] * pd[2] + f[3] * pd[3]; if (c > sc) { sc = c; best = [q, dq]; } } return sc > -.8 ? best : null; };
  const order = [...jobs]; for (const j of order) {
    if (!todo.has(j)) continue; let e = G.edges[j >> 1], d = j & 1 ? -1 : 1; todo.delete(j); let path = lane(e, d), own = path.map(() => [e, d]), i = 0; const p0 = path[0]; if (p0[0] > 1e8) continue; await here(p0[0], p0[1]);
    const place = q => { const p = path[q], b = path[Math.min(q + 1, path.length - 1)], ed = own[q][0], y = ed.bridge && !ed.tunnel ? G.level(ed, G.on(ed, p[0], p[1]).s) + .3 : W.height(p[0], p[1]) + .3; R.put(p[0], p[1], Math.atan2(b[0] - p[0] || p[2], -(b[1] - p[1] || p[3])), y); fresh(); }; O.edge = e.id; place(0); let wx = R.x, wz = R.z, clock = 0, best = 0, since = 0, last = key(e, d), tries = 0, lastHere = met;
    if (!free(R.x, R.z, R.y)) log('start blocked', cause(), 0);
    while (true) {
      while (path.length - i < 24) { const l = own.at(-1), n = next(l[0], l[1]); if (!n) break; todo.delete(key(n[0], n[1])); const q = lane(n[0], n[1]), c = join(path.at(-1), q[0]); for (const p of c) { path.push(p); own.push(n); } for (const p of q) { path.push(p); own.push(n); } }
      if (i > 300) { path.splice(0, 200); own.splice(0, 200); i -= 200; best -= 200; }
      // where on the path; aim ahead
      let bd = 1e9; for (let k = i; k < Math.min(i + 8, path.length); k++) { const q = Math.hypot(path[k][0] - R.x, path[k][1] - R.z); if (q < bd) { bd = q; i = k; } } const cur = own[i][0], ck = key(cur, own[i][1]); if (ck !== last) { done.add(last); last = ck; } O.edge = cur.id;
      const v = Math.max(R.speed, 1), ahead = 1.8 + v * .55; let k = i, l = 0; while (k < path.length - 1 && l < ahead) { l += Math.hypot(path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1]); k++; } const T = path[k], an = wrap(Math.atan2(T[0] - R.x, -(T[1] - R.z)) - R.yaw), ld = Math.max(1.2, Math.hypot(T[0] - R.x, T[1] - R.z)), st = Math.atan(2 * LONG * Math.sin(an) / ld), lim = clamp(.62 / (1 + v * v * .055), .035, .62);
      // slow down for bends: the sharpest turn within the braking distance
      let bend = 0, m = i, dist = 0, vmax = 8.2; while (m < path.length - 3 && dist < 14) { const a = path[m], b = path[m + 2], c = path[Math.min(m + 4, path.length - 1)], t = Math.abs(wrap(Math.atan2(c[0] - b[0], c[1] - b[1]) - Math.atan2(b[0] - a[0], b[1] - a[1]))), len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; bend = t / len; if (bend > .05) vmax = Math.min(vmax, Math.sqrt(Math.min(2.6 / bend, 80) + 2 * 2.6 * dist)); dist += Math.hypot(path[m + 1][0] - a[0], path[m + 1][1] - a[1]); m++; }
      if (Math.abs(an) > .8) vmax = Math.min(vmax, 2.4); want.steer = Math.abs(an) > 1.6 ? Math.sign(an) : clamp(st / lim, -1, 1); want.gas = R.speed < vmax - .1 ? 1 : 0; want.brake = R.speed > vmax + .7 ? clamp((R.speed - vmax) / 2, .2, 1) : 0; step(); watch(cur); clock += DT;
      if (i > best) { best = i; since = clock; tries = 0; wx = R.x; wz = R.z; } if (met - lastHere > 12) { lastHere = met; const q = path[Math.min(i + 8, path.length - 1)]; await here((R.x + q[0]) / 2, (R.z + q[1]) / 2, 60); }
      if (bd > 6 && Math.hypot(path[i][0] - R.x, path[i][1] - R.z) > 6) { log('off the lane', cause(), bd); if (i + 6 >= path.length) break; i += 5; best = i; since = clock; place(i); continue; }
      if (clock - since > 2.2) {      // no nearer to the end of the street for two seconds
        const lost = Math.hypot(R.x - wx, R.z - wz) > 1.6; log(lost ? 'detour' : 'stuck', cause(), clock - since, { speed: +R.speed.toFixed(2), off: +bd.toFixed(1), last: R.blocked }); if (!lost && o.rescue !== false && tries === 0) await saved(); let q = i + 5; while (q < path.length && !free(path[q][0], path[q][1], own[q][0].bridge ? R.y : undefined)) q += 2; if (q >= path.length - 1) break; i = best = q; since = clock; place(i); tries++; continue; }
      if (i >= path.length - 2) { done.add(last); break; } if (clock > 3000) break;
    }
  }
  return { finds: finds.map(pack), met, simmed, waited, ms: performance.now() - t0, done: [...done] };
}
const pack = f => f;
/** Is rescue() a way out? Rides on for four seconds afterwards. */
async function saved() { const m = { x: R.x, z: R.z, y: R.y, yaw: R.yaw }; R.rescue(); await here(R.x, R.z, 40); const bad = !free(R.x, R.z, R.y) ? cause() : null; quiet = true; const x = R.x, z = R.z; let far = 0; want.brake = 0; want.steer = 0; want.gas = 1; for (let k = 0; k < 4 * HZ; k++) { step(); far = Math.max(far, Math.hypot(R.x - x, R.z - z)); } quiet = false; if (bad || far < 4) { const w = cause(); log('rescue fails', bad ?? w, far, { from: [+m.x.toFixed(1), +m.z.toFixed(1)] }); } R.put(m.x, m.z, m.yaw, m.y + .5); await here(m.x, m.z, 60); C.input.auto = want; fresh(); return far; }
// ---- riding like somebody who has never done it
function dice(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
/** places: [x, z, yaw, seed]. secs of play from each. */
export async function wild(places, secs = 60) {
  O.mode = 'wild'; O.edge = undefined; const t0 = performance.now(); met = simmed = waited = 0; finds = []; const how = { stuck: 0, forward: 0, back: 0, trap: 0, wait: [] };
  for (const [x, z, yaw, seed, y] of places) {
    const rnd = dice(seed); await here(x, z); R.put(x, z, yaw, y ?? 1e3); fresh(); let t = 0, mood = 'ride', until = 0, phase = rnd() * 6, turn = 0, amp = .3, ax = R.x, az = R.z, held = 0, lastHere = met, esc = null;
    while (t < secs) {
      if (t >= until && !esc) { const q = rnd(); mood = q < .5 ? 'weave' : q < .72 ? 'turn' : q < .8 ? 'brake' : q < .9 ? 'straight' : 'spin'; until = t + (mood === 'turn' ? .6 + rnd() * 1.8 : mood === 'spin' ? 3 : 1.5 + rnd() * 5); turn = rnd() < .5 ? -1 : 1; amp = .15 + rnd() * .7; }
      want.gas = 1; want.brake = 0; want.steer = 0; if (mood === 'weave') want.steer = Math.sin(t * 1.3 + phase) * amp; else if (mood === 'turn') want.steer = turn; else if (mood === 'spin') want.steer = turn; else if (mood === 'brake') { want.gas = 0; want.brake = t % 2 < 1 ? 1 : 0; }
      if (esc) { const u = t - esc.t; if (u < 3) { want.steer = esc.s; } else if (u < 6) want.steer = -esc.s; else { const c = (u - 6) % 5; esc.s2 = Math.floor((u - 6) / 5) % 2 ? -esc.s : esc.s; if (c < 2.2) { want.gas = 0; want.brake = 1; want.steer = esc.s2; } else want.steer = -esc.s2; } }        // hold W and turn, the other way, then back out like a car
      step(); watch(null); t += DT; const far = Math.hypot(R.x - ax, R.z - az);
      if (far > (esc ? 2.5 : 1)) { if (esc) { const u = t - esc.t; how.wait.push(+u.toFixed(1)); if (u < 6) how.forward++; else how.back++; if (u > 9) log('slow way out', esc.c, u, { sx: esc.x, sz: esc.z }); esc = null; until = t; } ax = R.x; az = R.z; held = 0; } else if (mood !== 'brake' || esc) { held += DT; if (!esc && held > 2) { esc = { t, x: +R.x.toFixed(1), z: +R.z.toFixed(1), s: rnd() < .5 ? -1 : 1, c: cause() }; how.stuck++; log('held up', esc.c, held, { last: R.blocked, g: +R.grade.toFixed(2), sp: +R.speed.toFixed(2) }); } }
      if (esc && t - esc.t > 26) { how.trap++; log('trap', esc.c, 26, { sx: esc.x, sz: esc.z }); await saved(); R.rescue(); await here(R.x, R.z); fresh(); esc = null; ax = R.x; az = R.z; held = 0; }
      if (met - lastHere > 14) { lastHere = met; await here(R.x, R.z, 60); }
    }
  }
  return { finds: finds.map(pack), met, simmed, waited, ms: performance.now() - t0, how };
}
/** Starts that must sort themselves out: in the middle of houses, of trees, of cars, in the bay. */
export async function walls(places) { O.mode = 'walls'; O.edge = undefined; finds = []; met = simmed = waited = 0; const t0 = performance.now(); for (const [x, z, yaw] of places) { await here(x, z); R.put(x, z, yaw); fresh(); want.gas = 1; want.brake = 0; want.steer = 0; const x0 = R.x, z0 = R.z; let far = 0, t = 0; quiet = true; while (t < 14 && far < 6) { want.steer = t < 3 ? 0 : t < 6 ? 1 : -1; step(); t += DT; far = Math.max(far, Math.hypot(R.x - x0, R.z - z0)); if (Math.abs(t % 1) < DT) await here(R.x, R.z, 60); } quiet = false; const h = inside(R.x, R.z), g = W.ground(R.x, R.z, R.y); if (h || far < 6 || g.cls === WATER && !g.deck) log('bad start', h ? 'still inside' : g.cls === WATER && !g.deck ? 'water' : cause(), far, { sx: x, sz: z }); } return { finds: finds.map(pack), met, simmed, waited, ms: performance.now() - t0 }; }
/** Kinds of ground at random spots near a place, for choosing where to start. */
export async function spots(x, z, n, seed) { await here(x, z, 60); const rnd = dice(seed), out = []; for (let k = 0; k < n * 12 && out.length < n; k++) { const a = x + (rnd() - .5) * 180, b = z + (rnd() - .5) * 180, c = W.surface(a, b); if (c === WATER || inside(a, b) || c === 0 && rnd() < .8 || c === 2 && rnd() < .7) continue; out.push([+a.toFixed(1), +b.toFixed(1), rnd() * 6.283, seed * 97 + k, c]); } return out; }
export const probe = () => ({ x: R.x, z: R.z, y: R.y, speed: R.speed, cause: cause() });
/** For novice.js. */
const breath = () => { met = simmed = waited = 0; }, waitedFor = () => waited;
window.robot = { init, lanes, wild, walls, spots, inside, probe, here, lane, step, want, cause, dice, breath, waitedFor };
