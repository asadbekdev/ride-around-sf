/** node tools/cars/pack.mjs   raw/cars/*.bin -> public/cars/cars.bin: three or four levels of detail for each car, 16-bit positions, one gzipped file (read with loadPacked). */
import { existsSync, readFileSync, writeFileSync } from 'node:fs'; import { gzipSync } from 'node:zlib'; import { MeshoptSimplifier as S, MeshoptEncoder as E } from 'meshoptimizer';
const R = new URL('../../', import.meta.url).pathname, IDS = 'hatch hybrid electric cuv suv wagon pickup minivan van truck taxi sedan fit bus robo coach'.split(' ').filter(id => existsSync(`${R}raw/cars/${id}.json`)), OWN = ['robo', 'coach', 'bus'], GLASS = 2, LENS = 8, PLATE = 7, WINDOW = 12; const NEAR = +(process.env.NEAR ?? .5), MID = +(process.env.MID ?? 2.5);
await S.ready; await E.ready; S.useExperimentalFeatures = true;
/** Only bodies at the end of the list may be missing. */
const cells = JSON.parse(readFileSync(R + 'raw/cars/cells.json')), out = { pos: [], nrm: [], uv: [], mat: [], idx: [] }, cars = []; let nv = 0, ni = 0;
/** Triangles of a kind; the black cabin (inside 3) only when asked for. */
const sub = (m, keep, cabin = false) => { const ix = []; for (let k = 0; k < m.ix.length; k += 3) if ((cabin || m.ins[m.ix[k]] !== 3) && keep(m.mat[m.ix[k] * 4] & 15, m.ins[m.ix[k]], m.mat[m.ix[k] * 4] >> 4)) ix.push(m.ix[k], m.ix[k + 1], m.ix[k + 2]); return new Uint32Array(ix); };
/** meshopt with normals, picture coordinates and shade as things to keep. */
function thin(m, ix, target, err, flags = [], wn = .5, wu = 3) {
  const n = m.p.length / 3, A = 6, at = new Float32Array(n * A); for (let k = 0; k < n; k++) { at[k * A] = m.n[k * 3]; at[k * A + 1] = m.n[k * 3 + 1]; at[k * A + 2] = m.n[k * 3 + 2]; at[k * A + 3] = m.uv[k * 2]; at[k * A + 4] = m.uv[k * 2 + 1]; at[k * A + 5] = m.mat[k * 4 + 3] / 255; }
  const lock = new Uint8Array(n); if (ix.length / 3 <= target) return ix; const [r, e] = S.simplifyWithAttributes(ix, m.p, 3, at, A, [wn, wn, wn, wu, wu, wn * .6], lock, target * 3, err, flags); return r;
}
/** For models with thousands of loose bits (grilles, lamps): panels and glass as above, the bits by position alone. */
function hard_(m, ix, target, err, wn, wu) { const r = thin(m, ix, target, err, ['Prune', 'Permissive'], wn, wu); if (r.length / 3 < target * 1.3) return r; const skin = p => p > 0, a = [], b = []; for (let k = 0; k < ix.length; k += 3) (skin(m.mat[ix[k] * 4] & 15) ? a : b).push(ix[k], ix[k + 1], ix[k + 2]); const A = thin(m, new Uint32Array(a), target * .72 | 0, err * 2, ['Prune', 'Permissive'], wn, wu), B = S.simplifySloppy(new Uint32Array(b), m.p, 3, null, Math.max(target > 3000 ? 4500 : 300, target - A.length / 3 | 0) * 3, .05)[0]; return new Uint32Array([...A, ...B]); }
/** Plain wheels for the middle model: tyre, rim and five spokes or a steel disc. Adds corners to m, returns triangles. */
function wheels(m, hubs, steel, black = false) {
  const P = [...m.p], N = [...m.n], U = [...m.uv], T = [...m.mat], I = [...m.ins], ix = []; const sw = k => cells._sw[k], tyre = [sw('(0.14, 0.14, 0.14)'), 224, 0], dark = [sw('(0.035, 0.035, 0.04)'), 200, 0], rim = black ? [sw('(0.12, 0.12, 0.125)'), 90, 60] : [sw('(0.62, 0.63, 0.65)'), steel ? 120 : 92, steel ? 90 : 190], spokes = black ? 10 : 5, wd = black ? .09 : .13, ft = black ? .35 : .5;
  hubs.forEach((h, w) => {
    let X = 0; for (let k = 0; k < m.p.length / 3; k++) if (m.mat[k * 4] >> 4 === w + 1) X = Math.max(X, Math.abs(m.p[k * 3])); const sg = Math.sign(h[0]), r = h[3], q = r * (steel ? .6 : black ? .64 : .67), S = 14, out = [sg, 0, 0];
    const at = (x, a, d) => [sg * x, h[1] + Math.cos(a) * d, h[2] + Math.sin(a) * d], v = (p, n, [c, ro, me], ao = 255) => { P.push(...p); N.push(...n); U.push(...c); T.push((w + 1) * 16, ro, me, ao); I.push(0); return P.length / 3 - 1; }, tri = (a, b, c) => sg > 0 ? ix.push(a, b, c) : ix.push(a, c, b), A = k => k / S * 2 * Math.PI;
    for (let k = 0; k < S; k++) {
      const a = A(k), b = A(k + 1), n = t => [0, Math.cos(t), Math.sin(t)], side = [v(at(X - .012, a, r * .97), out, tyre), v(at(X - .012, b, r * .97), out, tyre), v(at(X, b, q), out, tyre), v(at(X, a, q), out, tyre)]; tri(side[0], side[1], side[2]); tri(side[0], side[2], side[3]);
      const t = [v(at(X - .012, a, r), n(a), tyre, 190), v(at(X - .2, a, r), n(a), tyre, 190), v(at(X - .2, b, r), n(b), tyre, 190), v(at(X - .012, b, r), n(b), tyre, 190)]; tri(t[0], t[1], t[2]); tri(t[0], t[2], t[3]);
      const e = [v(at(X - .004, a, q), out, rim), v(at(X - .004, b, q), out, rim), v(at(X - .02, b, q * .88), out, rim), v(at(X - .02, a, q * .88), out, rim)]; tri(e[0], e[1], e[2]); tri(e[0], e[2], e[3]);
    }
    const disc = (x, d, m_, n, ao = 255) => { const c = v([sg * x, h[1], h[2]], out, m_, ao), e = Array.from({ length: n }, (_, k) => v(at(x, k / n * 2 * Math.PI, d), out, m_, ao)); e.forEach((a, k) => tri(c, a, e[(k + 1) % n])); };
    disc(X - .05, q * .9, steel ? [rim[0], 130, 90] : dark, 10, steel ? 200 : 120); if (steel) disc(X - .02, q * .34, rim, 6); else { for (let k = 0; k < spokes; k++) { const a = A(k * S / spokes), t = [v(at(X - .025, a - ft, q * .2), out, rim), v(at(X - .02, a - wd, q * .92), out, rim), v(at(X - .02, a + wd, q * .92), out, rim), v(at(X - .025, a + ft, q * .2), out, rim)]; tri(t[0], t[1], t[2]); tri(t[0], t[2], t[3]); } disc(X - .022, q * .2, rim, 5); }
  });
  return [{ p: new Float32Array(P), n: new Float32Array(N), uv: new Float32Array(U), mat: new Uint8Array(T), ins: new Uint8Array(I), ix: m.ix }, ix];
}
/** Round tyres turned on a lathe for the close model of a car whose own ones crumble when thinned. prof: metres from the car's middle, radius. Adds corners to m, returns triangles. */
function tyres(m, hubs, prof, S = 40) {
  const P = [...m.p], N = [...m.n], U = [...m.uv], T = [...m.mat], I = [...m.ins], ix = [], c = cells._sw['(0.14, 0.14, 0.14)'], K = prof.length;
  hubs.forEach((h, w) => { const sg = Math.sign(h[0]), base = P.length / 3; for (let k = 0; k <= S; k++) { const a = k / S * 2 * Math.PI, co = Math.cos(a), si = Math.sin(a); prof.forEach(([x, r], q) => { const [x0, r0] = prof[Math.max(0, q - 1)], [x1, r1] = prof[Math.min(K - 1, q + 1)], l = Math.hypot(x1 - x0, r1 - r0), nx = -(r1 - r0) / l, nr = (x1 - x0) / l; P.push(sg * x, h[1] + co * r, h[2] + si * r); N.push(sg * nx, co * nr, si * nr); U.push(...c); T.push((w + 1) * 16, 224, 0, x > .9 ? 250 : 175); I.push(0); }); }
    for (let k = 0; k < S; k++) for (let q = 0; q + 1 < K; q++) { const a = base + k * K + q, b = a + K; if (sg > 0) ix.push(a, b, a + 1, a + 1, b, b + 1); else ix.push(a, a + 1, b, a + 1, b + 1, b); } });
  return [{ p: new Float32Array(P), n: new Float32Array(N), uv: new Float32Array(U), mat: new Uint8Array(T), ins: new Uint8Array(I), ix: m.ix }, ix];
}
/** Keeps the used corners only and writes them out. */
function put(m, ix, glass) {
  const all = new Uint32Array(ix.length + glass.length); all.set(ix); all.set(glass, ix.length); const map = new Map(), v = []; const o = all.map(i => { let j = map.get(i); if (j === undefined) { map.set(i, j = v.length); v.push(i); } return j; }); if (v.length > 65535) throw new Error('too many corners');
  for (const i of v) { out.pos.push(...[0, 1, 2].map(k => Math.round(m.p[i * 3 + k] * 4000))); const l = Math.hypot(m.n[i * 3], m.n[i * 3 + 1], m.n[i * 3 + 2]) || 1; out.nrm.push(...[0, 1, 2].map(k => Math.round(m.n[i * 3 + k] / l * 127)), 0); out.uv.push(m.c ? m.c[i * 4] + m.c[i * 4 + 1] * 256 : Math.round(m.uv[i * 2] * 65535), m.c ? m.c[i * 4 + 2] + m.c[i * 4 + 3] * 256 : Math.round(m.uv[i * 2 + 1] * 65535)); out.mat.push(...m.mat.slice(i * 4, i * 4 + 4)); }
  for (const i of o) out.idx.push(i); const r = [nv, v.length, ni, ix.length, glass.length]; nv += v.length; ni += o.length; return r;
}
for (const id of IDS) {
  const j = JSON.parse(readFileSync(`${R}raw/cars/${id}.json`)), b = readFileSync(`${R}raw/cars/${id}.bin`), B = b.buffer.slice(b.byteOffset, b.byteOffset + b.length), n = j.verts; let o = 0; const f = c => { const a = new Float32Array(B, o, c); o += c * 4; return a; }, m = { p: f(n * 3), n: f(n * 3), uv: f(n * 2) }; m.mat = new Uint8Array(B, o, n * 4); o += n * 4; m.ins = new Uint8Array(B, o, n); o += n + (4 - n % 4) % 4; m.ix = new Uint32Array(B, o, j.index);
  const lods = [], see = (p) => p === GLASS || p === LENS || p === WINDOW, rolls = j.hubs.filter(h => h.length < 5), moves = w => w > rolls.length;      // moving parts other than wheels (sensors, doors) are taken as they are
  for (let k = 0; k < m.ix.length; k += 3) { const [a, b, c] = m.ix.subarray(k, k + 3); if (m.ins[a] !== 2) continue; const v = (i, o) => [0, 1, 2].map(q => m.p[i * 3 + q] - m.p[o * 3 + q]), [x, y] = [v(b, a), v(c, a)], A = Math.hypot(x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]) / 2; if (A > .002) m.ins[a] = m.ins[b] = m.ins[c] = 0; }      // big faces behind grilles do show
  // near: all of it, thinned where the source was wasteful
  let hard = sub(m, p => !see(p)), soft = sub(m, see), want = 10500, near = m;
  const cm = (c, k = .01) => k * c / Math.max(...j.size);      // meshopt counts errors in shares of the whole body; ours are given in centimetres
  if (id === 'robo') hard = sub(m, p => !see(p));      // waymo.py has thinned it already, each piece as finely as it needs
  else if (OWN.includes(id)) { const own = thin(m, sub(m, (p, i, w) => !see(p) && moves(w)), 420, cm(.4), [], .12, 0), wh = thin(m, sub(m, (p, i, w) => !see(p) && w > 0 && !moves(w)), 2600, cm(1.2)), pl = sub(m, p => p === PLATE), rest = thin(m, sub(m, (p, i, w) => !see(p) && !w && p !== PLATE), Math.max(5200, want - (own.length + wh.length) / 3 | 0), cm(NEAR), ['Prune'], .12, 0); hard = new Uint32Array([...wh, ...rest, ...own, ...pl]); console.log('  ', id, 'wheels', wh.length / 3, 'moving', own.length / 3, 'rest', rest.length / 3); }
  else if (id === 'electric') { const t = (q, e) => thin(m, sub(m, q), 100, e, ['Prune'], .1, 1); const rubber = i => m.mat[i * 4 + 1] === 224 && !m.mat[i * 4 + 2], all = sub(m, (p, i, w) => w > 0), rims = []; for (let k = 0; k < all.length; k += 3) if (!rubber(all[k])) rims.push(all[k], all[k + 1], all[k + 2]); const [mt, round] = tyres(m, rolls, [[.69, .292], [.688, .33], [.703, .351], [.73, .3575], [.81, .3595], [.872, .3575], [.893, .352], [.913, .34], [.925, .317], [.917, .293]]); near = mt; hard = new Uint32Array([...round, ...thin(m, new Uint32Array(rims), 100, .0015, ['Prune', 'Permissive'], .1, 1), ...t((p, i, w) => !see(p) && !w && p !== PLATE, .002), ...sub(m, p => p === PLATE)]); }      // half of it is fine bits that turn to rubble below this
  else if (hard.length / 3 > want) { const wheels = sub(m, (p, i, w) => !see(p) && w > 0), rest = sub(m, (p, i, w) => !see(p) && !w && p !== PLATE), a = thin(m, wheels, Math.max(2200, want * wheels.length / hard.length | 0), .02), c = hard_(m, thin(m, rest, want - a.length / 3, .004, [], .1), want - a.length / 3 | 0, .01, .1, 1); hard = new Uint32Array([...a, ...c, ...sub(m, p => p === PLATE)]); } if (id !== 'robo' && soft.length / 3 > 900) soft = OWN.includes(id) ? thin(m, soft, 500, cm(1), [], .12, 0) : thin(m, soft, 700, .01); lods.push(put(near, hard, soft));
  // middle: glass is dark and closed, nothing inside
  const none = new Uint32Array(0), [mw, round] = wheels(m, rolls, ['wagon', 'minivan', 'van', 'truck', 'taxi', 'bus', 'coach'].includes(id), id === 'robo'), q = (f, e, n = 300) => thin(m, sub(m, f), n, e, ['Prune'], .4, .5), plates = sub(m, p => p === PLATE);
  if (id === 'electric') { const black = []; for (let k = 0; k < m.ix.length; k += 3) if (m.ins[m.ix[k]] === 3 || m.mat[m.ix[k] * 4] === 0 && m.mat[m.ix[k] * 4 + 1] > 227) black.push(m.ix[k], m.ix[k + 1], m.ix[k + 2]);      // its panels whole, a black tub behind them, none of the small bits
    lods.push(put(mw, new Uint32Array([...round, ...q((p, i, w) => p === 1 && !w, .02, 100), ...q(p => p === GLASS, .02, 250), ...q(p => p > 2 && p < 7, .02, 200), ...black, ...plates]), none)); }
  else if (id === 'robo') {      // each kind of piece by itself: pictures whole, lamps and the dome finely, for by them one knows the car; the letters on its doors and the dark behind an open one are extra pieces (inside 3)
    const grey = cells._sw['(0.44, 0.455, 0.48)'], heap = { extra: [], picture: [], lamp: [], top: [], skin: [], trim: [], door: [] };
    for (let k = 0; k < m.ix.length; k += 3) {
      const t = [m.ix[k], m.ix[k + 1], m.ix[k + 2]], p = m.mat[t[0] * 4] & 15, w = m.mat[t[0] * 4] >> 4, i = m.ins[t[0]], span = q => Math.max(...t.map(c => m.uv[c * 2 + q])) - Math.min(...t.map(c => m.uv[c * 2 + q])), letter = Math.abs(m.uv[t[0] * 2] - grey[0]) + Math.abs(m.uv[t[0] * 2 + 1] - grey[1]) < 1e-3;
      if (i === 3) heap.extra.push(...t); else if (i || p === LENS || p === PLATE || letter || w > 0 && !moves(w)) continue;
      else heap[span(0) + span(1) > 1e-3 ? 'picture' : w ? 'door' : p > 2 && p < 7 ? 'lamp' : Math.min(...t.map(c => m.p[c * 3 + 1])) > 1.56 ? 'top' : p === 1 ? 'skin' : 'trim'].push(...t);
    }
    const how = { extra: 0, picture: 0, lamp: [.7, .1], top: [.9, .15], skin: [+(process.env.SKIN ?? 1.8), .12], trim: [+(process.env.TRIM ?? 3.5), .1], door: [.8, .15] }, all = [];
    for (const k in heap) { const q = new Uint32Array(heap[k]), r = how[k] ? thin(m, q, 60, cm(how[k][0]), ['Prune'], how[k][1], 0) : q; console.log('    ', k, q.length / 3, '>', r.length / 3); all.push(...r); }
    for (const v of new Set(heap.picture)) if ((m.mat[v * 4] & 15) === 1) for (const q of [0, 1, 2]) mw.p[v * 3 + q] += m.n[v * 3 + q] * .014;      // words on the paint stand clear of the coarser skin
    lods.push(put(mw, new Uint32Array([...round, ...all, ...plates]), none));
  }
  else if (OWN.includes(id) || id === 'hatch' || id === 'truck') lods.push(put(mw, new Uint32Array([...round, ...thin(m, sub(m, (p, i, w) => !w && !i && p !== LENS && p !== PLATE), 2700, cm(MID), ['Prune'], .15, 0), ...thin(m, sub(m, (p, i, w) => moves(w) && !i && p !== LENS), 500, cm(1.5), ['Prune'], .15, 0), ...plates]), none));
  else lods.push(put(mw, new Uint32Array([...round, ...q((p, i, w) => !w && !i && p !== LENS && p !== PLATE, .02), ...plates]), none));
  // far: the skins make.py stretched over the car, with colours instead of places in the picture
  j.far.forEach(([n, c], k) => { const b = readFileSync(`${R}raw/cars/${id}_far${k + 2}.bin`), B = b.buffer.slice(b.byteOffset, b.byteOffset + b.length); lods.push(put({ p: new Float32Array(B, 0, n * 3), n: new Float32Array(B, n * 12, n * 3), c: new Uint8Array(B, n * 24, n * 4), mat: new Uint8Array(B, n * 28, n * 4) }, new Uint32Array(B, n * 32, c), none)); });
  cars.push({ id, hubs: j.hubs, size: j.size, over: j.over, z: j.z, lods }); console.log(id.padEnd(9), lods.map(l => (l[3] + l[4]) / 3).join(' / '), 'triangles', lods.map(l => l[1]).join(' / '), 'corners');
}
const T = { pos: Int16Array, nrm: Int8Array, uv: Uint16Array, mat: Uint8Array, idx: Uint16Array }, N = { pos: 'int16', nrm: 'int8', uv: 'uint16', mat: 'uint8', idx: 'uint16' }, arrays = {}, blobs = []; let off = 0;
for (const k in T) { const a = T[k].from(out[k]), raw = Buffer.from(a.buffer); arrays[k] = [N[k], off, a.length]; blobs.push(raw, Buffer.alloc((4 - raw.length % 4) % 4)); off += raw.length + (4 - raw.length % 4) % 4; }
let head = JSON.stringify({ meta: { cars, plate: cells._plate, glyph: cells._glyph, sw: cells._sw }, arrays }); while ((head.length + 4) % 4) head += ' '; const h = Buffer.alloc(4); h.writeUInt32LE(head.length); const z = gzipSync(Buffer.concat([h, Buffer.from(head), ...blobs]), { level: 9 }); writeFileSync(R + 'public/cars/cars.bin', z); console.log((off / 1e6).toFixed(2), 'MB raw,', (z.length / 1e6).toFixed(2), 'MB on the wire');

/** Without the mirrors in front. */ const LONG = { coach: 12.92, bus: 10.94, robo: 4.7 };
// what the simulation and the workers need to know: half length, half width, height, front and rear axle, half track, wheel radius
writeFileSync(R + 'src/features/cars/sizes.json', JSON.stringify(cars.map(c => ({ id: c.id, len: LONG[c.id] ?? +(Math.max(c.z[1], -c.z[0]) * 2).toFixed(2), wide: c.size[1], high: c.size[2], front: c.hubs[0][2], rear: c.hubs[2][2], track: +Math.min(c.hubs[0][0], c.hubs[2][0]).toFixed(2), r: c.hubs[0][3] })), null, 0).replaceAll('},', '},\n') + '\n');
