/** Makes the stations of a tile: near (every pump and hose), far (roof, sign, boxes) and what throws the shadow. Runs in a worker; the page lifts the parts onto the ground (index.ts), because a station may stand on two tiles. */
import type { TileData } from '../../core/tile'; import { DECK, GLOSS, Sink } from './kit'; import { canopy, glow, house, island, posts, pump, sign, thing } from './models'; import { ears, inTile, ready, type Station } from './places';
await ready;
/** Where a pump stands on its island. */ const along = (n: number, step: number, k: number) => (k - (n - 1) / 2) * step;
function make(s: Station, far: boolean) {
  const o = new Sink(), yaw = s.i[0]?.[2] ?? 0; let count = 0;
  s.c.forEach((c, k) => { let x = 0, z = 0; for (let q = 0; q < c.p.length; q += 2) { x += c.p[q] * 2 / c.p.length; z += c.p[q + 1] * 2 / c.p.length; } o.part(2, x, z, k); canopy(o, s, c, k, far, s.i.find(i => i[6] === k)?.[2] ?? yaw); });
  for (const i of s.i) { const [x, z, a, hl, n, step] = i; o.part(1, x, z, .6, hl, a); island(o, s, i, far); for (let k = 0; k < n; k++) { const d = along(n, step, k); pump(o, s, x + Math.sin(a) * d, z + Math.cos(a) * d, a + Math.PI / 2, count++, far); } }
  s.b.forEach((b, k) => { const p = b.p, f = Math.max(0, b.f.indexOf(2)), q = (f + 1) % (p.length / 2); o.part(0, (p[f * 2] + p[q * 2]) / 2, (p[f * 2 + 1] + p[q * 2 + 1]) / 2); house(o, s, b, k, far); });
  o.part(0, s.sign[0], s.sign[1]); sign(o, s, far); for (const e of s.e) { if (far && e[0] !== 'vent' && e[0] !== 'bin') continue; o.part(0, e[1], e[2]); thing(o, s, e, far); } return o;
}
/** Only what keeps the sun off the ground: roof, posts, pumps, houses, sign. */
function shade(s: Station) {
  const o = new Sink(); o.foot = 0; s.c.forEach((c, k) => { o.part(2, 0, 0, k); const p = c.p, n = p.length / 2, h = c.h; for (let a = 0; a < n; a++) { const b = (a + 1) % n; o.quad([p[b * 2], h, p[b * 2 + 1]], [p[a * 2], h, p[a * 2 + 1]], [p[a * 2], h + .4, p[a * 2 + 1]], [p[b * 2], h + .4, p[b * 2 + 1]], 0, GLOSS); } lid(o, p, h + .4); for (const i of s.i) if (i[6] === k) for (const [x, z] of posts(i)) { o.at(x, z, i[2]); o.box(0, -1, 0, .28, h + 1, .28, 0, GLOSS, 0, 3); o.at(0, 0); } });
  for (const i of s.i) { const [x, z, a, hl, n, step] = i; o.part(1, x, z, .6, hl, a); for (let k = 0; k < n; k++) { const d = along(n, step, k); o.at(x + Math.sin(a) * d, z + Math.cos(a) * d, a); o.box(0, 0, 0, .46, 2.3, .9, 0, GLOSS); } o.at(0, 0); }
  s.b.forEach(b => { const p = b.p, n = p.length / 2, f = Math.max(0, b.f.indexOf(2)), g = (f + 1) % n; o.part(0, (p[f * 2] + p[g * 2]) / 2, (p[f * 2 + 1] + p[g * 2 + 1]) / 2); for (let a = 0; a < n; a++) { const q = (a + 1) % n; o.quad([p[q * 2], -1, p[q * 2 + 1]], [p[a * 2], -1, p[a * 2 + 1]], [p[a * 2], b.h - .15, p[a * 2 + 1]], [p[q * 2], b.h - .15, p[q * 2 + 1]], 0, GLOSS); } lid(o, p, b.h - .15); });
  o.part(0, s.sign[0], s.sign[1]); o.at(...s.sign); o.box(0, 2.2, 0, 1.86, 3, .3, 0, GLOSS, 0, 0); for (const a of [-.6, .6]) o.box(a, -1, 0, .15, 3.2, .15, 0, GLOSS); o.at(0, 0); return o;
}
function lid(o: Sink, p: number[], y: number) { const t = ears(p); for (let k = 0; k < t.length; k += 3) { const g = (q: number): [number, number, number] => [p[t[k + q] * 2], y, p[t[k + q] * 2 + 1]], a = g(0), b = g(1), c = g(2), up = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]) > 0; o.tri(a, up ? b : c, up ? c : b, [0, 1, 0], 0, GLOSS); } }
/** Writes to every corner how much of its sky is canopy (that is its shade by day and its light by night) and what falls on it from the windows. */
function light(o: Sink, s: Station) {
  const { roof, panes } = glow(s), { p, n, own, c } = o; for (let k = 0; k < o.nv; k++) {
    const x = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2], a = n[k * 4] / 127, b = n[k * 4 + 1] / 127, d = n[k * 4 + 2] / 127, kind = c[k * 4 + 3]; let f = 0, w = 0; if (kind === DECK) { own[k * 4] = 0; continue; }
    for (let q = 0; q < roof.length; q += 4) { const dy = roof[q + 1] - y; if (dy < .02) continue; const dx = roof[q] - x, dz = roof[q + 2] - z, r = dx * dx + dy * dy + dz * dz; if (r > 260) continue; const e = dx * a + dy * b + dz * d; if (e > 0) f += dy * e / (r * (r + .8)) * roof[q + 3]; }
    for (let q = 0; q < panes.length; q += 6) { const dx = panes[q] - x, dy = panes[q + 1] - y, dz = panes[q + 2] - z, r = dx * dx + dy * dy + dz * dz; if (r > 90) continue; const e = dx * a + dy * b + dz * d, g = -(dx * panes[q + 3] + dz * panes[q + 4]); if (e > 0 && g > 0) w += g * e / (r * (r + .5)) * panes[q + 5]; }
    own[k * 4] = Math.round(Math.sqrt(Math.min(1, f)) * 255); own[k * 4 + 1] = Math.round(Math.sqrt(Math.min(1, w)) * 255);
  }
}
export function build(t: TileData) {
  const list = inTile(t.i, t.j); if (!list.length) return null;
  return { own: list.map(s => { const near = make(s, false), far = make(s, true), dark = shade(s), x = s.x - t.x0, z = s.z - t.z0; light(near, s); light(far, s); const k = dark.done(x, z); return { id: s.x * 1e5 + s.z, near: near.done(x, z), far: far.done(x, z), shade: { attrs: { position: k.attrs.position }, ix: k.ix, lift: k.lift } }; }) };
}
