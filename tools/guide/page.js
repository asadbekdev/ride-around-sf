/** Rides along the route the way a player would who only looks at the band of light: steers for a place a little ahead on it, and stops the clock of the game to be quick. try.mjs loads it into the page. */
const S = window.scoot, C = S.ctx, R = C.ride, W = C.world, G = S.features.find(f => f.name === 'guide'), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)); const want = { gas: 0, brake: 0, steer: 0, kick: false };
const breathe = () => new Promise(f => setTimeout(f, 4)), root = document.querySelector('.g'), text = () => [...root.querySelectorAll('b,span')].map(e => e.textContent).filter(Boolean).join(' / ');
export function hold() { C.renderer.setAnimationLoop(null); if (C.warm) { C.warm.holds = () => false; C.warm.scan = () => {}; } S.freeze = true; C.input.auto = want; C.cameraman = null; W.radius = { near: 110, mid: 110 }; }
/** Until `to` metres along the route, or for `secs` seconds. Gives back what happened. */
export async function ride(to = 1e9, secs = 4000, aim = null) {
  const g = G.guide, o = { from: g.d, secs: 0, said: [], lost: 0, worst: 0, stuck: [], slow: 0, back: 0, gap: 0 }; let last = '', still = 0, n = 0, d0 = g.d; const t0 = performance.now();
  while (o.secs < secs && !g.done && g.d < to) {
    W.update(R.x, R.z); if (!W.settled(R.x, R.z, 60)) { const t = performance.now(); while (!W.settled(R.x, R.z, 60) && performance.now() - t < 20000) { await breathe(); W.settle(200); W.update(R.x, R.z); } } else W.settle(1);
    const p = aim ?? (g.lost ? C.goal : g.line.spot(g.d + 3.5 + Math.abs(R.speed) * .7)), a = p ? wrap(Math.atan2(p.x - R.x, R.z - p.z) - R.yaw) : 0, top = Math.abs(a) > .5 ? 2.4 : Math.abs(a) > .2 ? 4 : 7; want.steer = Math.max(-1, Math.min(1, a * 2.2)); want.gas = R.speed < top ? 1 : 0; want.brake = R.speed > top + 1.5 ? .6 : 0; want.kick = R.speed < 1;
    S.step(12); C.time += .1; o.secs += .1; const f = R.forward, c = C.camera; c.position.set(R.x, R.y + 1.7, R.z); c.lookAt(R.x + f.x * 10, R.y + 1.5, R.z + f.z * 10); c.updateMatrixWorld(); g.frame(.1); if (g.lost) o.lost += .1; o.worst = Math.max(o.worst, g.off);
    // the band lies on the ground one stands on (a kerb throws the scooter up: not then)
    if (n % 10 === 0 && !g.lost && g.off < 12 && R.y - W.ground(R.x, R.z, R.y + .5).y < .08) { const r = g.line.under?.(g.d); if (r !== undefined && Math.abs(r - R.y) > o.gap) { o.gap = Math.abs(r - R.y); o.gapAt = [Math.round(g.d), +r.toFixed(1), +R.y.toFixed(1)]; } }
    const s = text().replace(/\d+(,\d+)* ft|[\d.]+ mi( to go)?|now/g, '').replace(/( \/ )+/g, ' / '); if (s !== last) { last = s; o.said.push(`${Math.round(g.d)}: ${text()}`); } if (g.d < d0 - 25) { o.back++; (o.backAt ??= []).push([Math.round(d0), Math.round(g.d)]); } d0 = g.d;
    if (Math.abs(R.speed) < .4) { still += .1; if (still > 4) { still = 0; o.stuck.push([Math.round(g.d), Math.round(R.x), Math.round(R.z), String(R.blocked ?? '')]); const q = g.line.spot(g.d + 14); R.x = q.x; R.z = q.z; R.y = W.ground(q.x, q.z, R.y + 1).y; R.speed = 0; const e = g.line.spot(g.d + 20); R.yaw = Math.atan2(e.x - q.x, q.z - e.z); } } else still = 0; if (n++ % 40 === 0) await breathe();
  }
  o.d = g.d; o.done = g.done; o.text = text(); o.ms = Math.round(performance.now() - t0); return o;
}
window.pilot = { hold, ride, text };
