/** The beginner, the part that lives in the page; page.js is loaded before it. tools/novice.mjs hands it places.
 *  play(places, secs): holds "go" all the time, sees things late, steers too much, looks at the houses instead of the street; runs into something, goes on pushing for a while, then tries left, right, back. With keys, or with a thumb on glass, or on foot.
 *  Counts what such a player has to bear: rescues, seconds of pushing a control without moving, bumps, and at what. */
const HZ = 120, DT = 1 / HZ, S = window.scoot, C = S.ctx, W = C.world, G = C.graph, R = C.ride, F = C.foot, A = window.robot, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (v, a, b) => Math.min(Math.max(v, a), b), legs = { x: 0, z: 0, run: false, jump: false };
let saved = 0, struck = null; C.on('rescue', () => { saved++; }); C.on('hit', h => { struck = h; });
/** Somewhere to go: ahead along the street, round corners now and then; or a door, a tree, a corner that looks nice. */
function aim(st, rnd) {
  if (rnd() < (st.foot ? .6 : .22)) { const a = R.yaw + (rnd() - .5) * 2.6, d = 8 + rnd() * 22; return { x: R.x + Math.sin(a) * d, z: R.z - Math.cos(a) * d, t: 4 + rnd() * 5, free: true }; }
  const s = G.nearest(R.x, R.z, 40, e => e.ride && !e.tunnel); if (!s) { const q = G.street(R.x, R.z); return q ? { x: q.x, z: q.z, t: 5, free: true } : { x: R.x + 20, z: R.z, t: 5, free: true }; }
  const way = Math.sin(R.yaw) * s.dx - Math.cos(R.yaw) * s.dz >= 0 ? 1 : -1; return { e: s.edge, way, t: 5 + rnd() * 8, off: (rnd() - .5) * 3 };
}
function point(q, rnd) {
  if (!q.e) return q; let s = G.on(q.e, R.x, R.z), e = q.e, along = q.way > 0 ? s.s : e.len - s.s;
  if (e.len - along < 9) { const n = q.way > 0 ? e.b : e.a, list = G.out[n].map(k => G.edges[k]).filter(o => o !== e && o.ride && !o.tunnel); if (!list.length) { q.way = -q.way; } else { const o = list[Math.floor(rnd() * list.length)]; q.e = e = o; q.way = o.a === n ? 1 : -1; } s = G.on(q.e, R.x, R.z); along = q.way > 0 ? s.s : e.len - s.s; }
  const u = Math.min(e.len, along + 9), l = G.lane(e, q.way > 0 ? u : e.len - u, q.way); return { x: l.x + Math.cos(l.yaw) * q.off, z: l.z + Math.sin(l.yaw) * q.off };
}
/** places: [x, z, yaw, seed, way of playing: keys | touch | foot]. */
export async function play(places, secs = 90) {
  const out = []; A.breath(); let steps = 0, ms = 0; const t0 = performance.now();
  for (const [x, z, yaw, seed, how, area] of places) {
    const rnd = A.dice(seed), foot = how === 'foot', keys = how !== 'touch', o = { area, how, x: +x.toFixed(1), z: +z.toFixed(1), secs: 0, rescues: 0, still: 0, stand: 0, frozen: 0, helps: 0, lifts: 0, bumps: 0, met: 0, by: {}, at: {}, saves: [], long: [], outs: [] }, want = A.want; out.push(o); C.input.auto = want; C.input.legs = legs; legs.x = legs.z = 0; legs.run = legs.jump = false; want.gas = want.brake = want.steer = 0; want.kick = false; want.thumb = !keys;
    await A.here(x, z); R.put(x, z, yaw); await A.here(R.x, R.z); if (foot) { F.near = null; F.third = true; if (!F.leave()) { o.none = true; continue; } F.look.yaw = R.yaw; for (let k = 0; k < 90; k++) A.step(); }
    let t = 0, goal = aim({ foot }, rnd), until = goal.t, next = 0, st = 0, sleep = 0, esc = null, here = 0, was = saved, px = R.x, pz = R.z; const seen = [], trail = new Float64Array(60 * 4); let n = 0, spell = 0, sx = R.x, sz = R.z, gone = null; struck = null; /** The last twelve seconds, for a look at what led to a rescue. */ const way = []; let helper = null;
    while (t < secs) {
      if (t > until) { goal = aim({ foot }, rnd); until = t + goal.t; if (rnd() < .3) sleep = t + .6 + rnd() * 1.6; }
      // what he sees is .3 to .4 s old; he decides anew a few times a second
      if (n % 6 === 0) { const p = point(goal, rnd); if (goal.free && Math.hypot(p.x - R.x, p.z - R.z) < 2) until = 0; seen.push(wrap(Math.atan2(p.x - R.x, -(p.z - R.z)) - (foot ? F.look.yaw : R.yaw))); if (seen.length > 8) seen.shift(); }
      if (t >= next && t > sleep) { const a = seen[0] ?? 0; if (keys) { next = t + .16 + rnd() * .3; st = Math.abs(a) < .1 + rnd() * .15 ? 0 : Math.sign(a); if (rnd() < .06) st = -st; } else { next = t + .08; st = clamp(a * 2.6 + (rnd() - .5) * .3, -1, 1); } } else if (t < sleep && !keys) st *= .999;
      let gas = 1, brake = 0, steer = st, wx = 0, wz = 1, turning = 0;
      // held up: pushes on, then left, right, back, as long as it takes
      if (esc) { const u = t - esc.t; if (u < esc.push) steer = esc.st; else { const v = (u - esc.push) % esc.round, k = Math.floor(v / esc.each); if (k === 0) steer = esc.s; else if (k === 1) steer = -esc.s; else if (k === 2) { gas = 0; brake = 1; steer = esc.back; } else steer = esc.s; } if (foot) { const v = u - esc.push; if (v >= 0) { const k = Math.floor(v / esc.each) % 4; wx = k === 0 ? esc.s : k === 1 ? -esc.s : 0; wz = k === 2 ? -1 : k === 3 ? 1 : .4; } } }
      if (foot) { const a = seen[0] ?? 0; if (!esc) C.input.look.x += clamp(a * 3, -2, 2) * DT / .0034 * .5; legs.x = wx; legs.z = wz; legs.run = (seed + Math.floor(t / 12)) % 3 === 0; }
      else { want.gas = gas; want.brake = brake; want.steer = keys ? steer : want.steer + clamp(steer - want.steer, -7 * DT, 7 * DT); }
      if (foot) { S.step(1); C.time += DT; const l = C.input.look; if (F.on && n % 2 === 0) { F.look.yaw += l.x * .0034; l.x = l.y = 0; } } else A.step(); steps++; t += DT; n++; o.secs += DT;
      if (foot && !F.on) { o.none = true; break; }
      if (n % 60 === 0) { way.push([+R.x.toFixed(2), +R.z.toFixed(2), +R.yaw.toFixed(2), +R.speed.toFixed(1), foot ? F.blocked : R.blocked, foot ? F.act : R.walk ? 'walks' : '', foot ? 0 : R.walks, +R.stuck.toFixed(1), gas - brake, +steer.toFixed(1)].join(' ')); if (way.length > 24) way.shift(); }
      const w = foot ? F.act === 'out' ? F : null : R.walk; if (w && w !== helper) { if (foot ? F.goal.ghost : w.carry) o.lifts++; else o.helps++; } helper = w;
      const cx = R.x, cz = R.z; if (saved !== was) { (o.ways ??= []).push([...way]); was = saved; o.rescues++; o.saves.push([+sx.toFixed(1), +sz.toFixed(1), esc?.c ?? A.cause()]); const k = esc?.c ?? A.cause(); o.by['rescue ' + k] = (o.by['rescue ' + k] ?? 0) + 1; esc = null; gone = null; trail.fill(1e9); px = cx; pz = cz; sx = cx; sz = cz; spell = 0; until = 0; await A.here(cx, cz); }
      const d = Math.hypot(cx - px, cz - pz); o.met += d; here += d; px = cx; pz = cz; if (here > 12) { here = 0; await A.here(cx, cz, 60); }
      if (struck) { if (!foot) { o.bumps++; const k = 'bump ' + struck.with.kind; o.by[k] = (o.by[k] ?? 0) + 1; } struck = null; }
      // half a second without getting 12 cm further, a control held: still; that without rolling to and fro: standing; without turning either: frozen
      const q = n % 60 * 4, ox = trail[q], oz = trail[q + 1], oy = trail[q + 2]; trail[q] = cx; trail[q + 1] = cz; trail[q + 2] = R.yaw; const went = o.met - trail[q + 3]; trail[q + 3] = o.met; if (n > 180 && Math.hypot(cx - ox, cz - oz) < .12) { const k = R.blocked || F.blocked || A.cause(); o.still += DT; o.at[k] = (o.at[k] ?? 0) + DT; if (went < .12) { o.stand += DT; if (Math.abs(wrap(R.yaw - oy)) < .12) o.frozen += DT; } spell += DT; if (spell > .6 && !esc) { esc = { t, c: k, push: .6 + rnd() * 2.6, each: .8 + rnd() * 1, s: rnd() < .5 ? -1 : 1, st, back: Math.floor(rnd() * 3) - 1, round: 0 }; esc.round = esc.each * 4; sx = cx; sz = cz; gone ??= { t: t - 1, x: cx, z: cz, c: k }; } } else spell = 0;
      if (esc && Math.hypot(cx - sx, cz - sz) > 2) { esc = null; until = Math.min(until, t + .4); } if (gone && Math.hypot(cx - gone.x, cz - gone.z) > 5) { const u = +(t - gone.t).toFixed(1); o.outs.push(u); if (u > 8) { o.long.push([+gone.x.toFixed(1), +gone.z.toFixed(1), gone.c, u]); (o.slow ??= []).push([...way]); } gone = null; }
    }
    if (foot && F.on) F.end();
  }
  return { rides: out, ms: performance.now() - t0, waited: A.waitedFor(), steps };
}
/** Riding where nothing is in the way must stay what it was: the same keys, the same way to the millimetre. */
export async function plain(places, secs = 12) { const res = []; for (const [x, z, yaw, seed] of places) { await A.here(x, z, 80); R.put(x, z, yaw); const rnd = A.dice(seed), w = A.want; let touched = false, sum = []; C.input.auto = w; w.brake = 0; w.kick = false; for (let k = 0; k < secs * HZ; k++) { const t = k * DT; w.gas = t % 5 < 3.6 ? 1 : 0; w.brake = t % 5 > 4.4 ? .5 : 0; w.steer = Math.sin(t * 1.1 + seed) * .12; S.step(1); if (R.blocked) { touched = true; break; } if (k % 120 === 0) { sum.push(R.x.toFixed(4), R.z.toFixed(4), R.speed.toFixed(4)); await A.here(R.x, R.z, 60); } } res.push(touched ? null : sum.join(' ')); } return res; }
window.novice = { play, plain };
