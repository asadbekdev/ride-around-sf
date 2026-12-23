/** Turns one real building of the city into a file you can edit. Nothing to install but `npm install`.
 *  npm run building -- 37.7599,-122.4148 "Corner House"      latitude,longitude of any point inside the building, and a name of your own
 *  It writes src/features/landmarks/<name>.ts with the real outline and height and a plain first look, puts it into list.ts and taken.json (so the stock building goes), and says where to look at it. Undo: git checkout src/features/landmarks && rm the new file.
 *  See docs/your-building.md. */
import { existsSync, readFileSync, writeFileSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('..', import.meta.url)), dir = `${root}src/features/landmarks/`, stop = s => { console.error(s); process.exit(1); };
const [where, title] = process.argv.slice(2), [lat, lon] = (where ?? '').split(',').map(Number); if (!Number.isFinite(lat) || !Number.isFinite(lon) || !title) stop('npm run building -- <latitude>,<longitude> "<name>"');
const slug = title.normalize('NFD').replace(/[^A-Za-z0-9]+/g, '').toLowerCase().replace(/^\d+/, d => `no${d}`); if (!slug) stop('The name needs a letter or a number.'); if (existsSync(`${dir}${slug}.ts`)) stop(`src/features/landmarks/${slug}.ts is there already: take another name.`);
if (new RegExp(`\\b${slug}\\b`).test(readFileSync(`${dir}list.ts`, 'utf8')) || /^(class|new|default|delete|export|import|for|if|in|do|let|var|this|with|void|enum|case|all|early)$/.test(slug)) stop(`"${slug}" is taken: use another name.`);
/** A packed file: see unpack() in pipeline/common.py. */
const open = p => { const d = gunzipSync(readFileSync(root + p)), n = d.readUInt32LE(0), h = JSON.parse(d.subarray(4, 4 + n).toString()), o = 4 + n, K = { uint8: Uint8Array, int8: Int8Array, uint16: Uint16Array, int16: Int16Array, uint32: Uint32Array, int32: Int32Array, float32: Float32Array }, a = {}; for (const [k, [t, at, c]] of Object.entries(h.arrays)) { const b = c * K[t].BYTES_PER_ELEMENT; a[k] = new K[t](d.buffer.slice(d.byteOffset + o + at, d.byteOffset + o + at + b)); } return { meta: h.meta, a }; };
const index = JSON.parse(readFileSync(`${root}public/world/index.json`, 'utf8')), T = 256, X = (lon - index.origin[0]) * index.k[0], Z = -(lat - index.origin[1]) * index.k[1];
const inside = (p, x, z) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > z) !== (p[j][1] > z) && x < (p[j][0] - p[i][0]) * (z - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
const edge = (p, x, z) => Math.min(...p.map((a, k) => { const b = p[(k + 1) % p.length], u = b[0] - a[0], v = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * u + (z - a[1]) * v) / (u * u + v * v || 1))); return Math.hypot(a[0] + u * t - x, a[1] + v * t - z); }));
// every piece of the building at that place: large ones are cut into parts of different height
let hits = []; const ti = Math.floor(X / T), tj = Math.floor(Z / T);
for (let i = ti - 1; i <= ti + 1; i++) for (let j = tj - 1; j <= tj + 1; j++) { const f = `public/world/tiles/${i}_${j}.bin`; if (!existsSync(root + f)) continue; const { a, meta } = open(f); if (!a.b_h) continue; let p = 0, r = 0;
  for (let n = 0; n < a.b_h.length; n++) { let ring, face; for (let q = 0; q < a.b_rings[n]; q++) { const c = a.b_ring[r++]; if (!q) { ring = Array.from({ length: c }, (_, k) => [i * T + a.b_pts[(p + k) * 2] / 50, j * T + a.b_pts[(p + k) * 2 + 1] / 50]); face = a.b_face.slice(p, p + c); } p += c; }
    if (inside(ring, X, Z) || edge(ring, X, Z) < 15) { const lo = a.b_lo[n] / 50, hi = a.b_hi[n] / 50; hits.push({ ring, face, lo, y: (lo + hi) / 2, h: a.b_h[n] / 50, min: a.b_min[n] / 50, levels: a.b_levels[n], year: a.b_year[n], kind: index.kinds?.[a.b_kind[n]], name: meta.b_names?.[n], cx: ring.reduce((s, v) => s + v[0], 0) / ring.length, cz: ring.reduce((s, v) => s + v[1], 0) / ring.length }); } } }
// not quite on a roof: the nearest building
const on = hits.filter(h => inside(h.ring, X, Z)); if (on.length) hits = on; else if (hits.length) { hits.sort((a, b) => edge(a.ring, X, Z) - edge(b.ring, X, Z)); const near = hits[0]; hits = hits.filter(h => h === near || inside(h.ring, near.cx, near.cz)); }
if (!hits.length) stop('No building there. Take a point well inside the roof, for example by a right click on openstreetmap.org ("Show address").');
const area = r => Math.abs(r.reduce((s, p, k) => { const q = r[(k + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0)) / 2; hits.sort((a, b) => area(b.ring) - area(a.ring)); const b = hits[0], tall = Math.max(...hits.map(h => h.h));
// the front: the longest wall that looks onto a street
let front = -1, best = -1; b.ring.forEach((p, k) => { const q = b.ring[(k + 1) % b.ring.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]) + (b.face[k] === 1 ? 1000 : 0); if (l > best) { best = l; front = k; } });
const p = b.ring[front], q = b.ring[(front + 1) % b.ring.length], fl = Math.hypot(q[0] - p[0], q[1] - p[1]), n = [(q[1] - p[1]) / fl, -(q[0] - p[0]) / fl], yaw = Math.atan2(n[0], n[1]), c = Math.cos(yaw), s = Math.sin(yaw);
const xs = b.ring.map(v => v[0]), zs = b.ring.map(v => v[1]), x0 = (Math.min(...xs) + Math.max(...xs)) / 2, z0 = (Math.min(...zs) + Math.max(...zs)) / 2, local = b.ring.map(([x, z]) => [(x - x0) * c - (z - z0) * s, (x - x0) * s + (z - z0) * c]), r = Math.max(...local.map(v => Math.hypot(...v))), f1 = v => +v.toFixed(1), f2 = v => +v.toFixed(2);
const floors = b.levels && tall / b.levels < 4.6 ? b.levels : Math.max(1, Math.round(tall / 3.2)) /* some counts on the map are plainly too low */, open_ = [...b.face].flatMap((v, k) => v === 2 ? [] : [k]);
writeFileSync(`${dir}${slug}.ts`, `/** ${title.replace(/\*\//g, '')}. Outline and height from the city data; the look is a first guess, made by tools/building.mjs: now make it right. */
import { GRID, PLAIN, type Landmark, type P2, type Shape } from './kit';
/** The outline in metres: x to the right and z towards you when you stand in front of it. */
const FOOT: P2[] = ${JSON.stringify(local.map(v => v.map(f1)))};
/** Which walls have windows: wall k runs from corner k to the next one. Left out: walls against a neighbour. */
const WINDOWS = ${JSON.stringify(open_)};
const HIGH = ${f1(tall)}, FLOORS = ${floors}, DOWN = ${f1(Math.min(...hits.map(h => h.lo)) - b.y - .6)}; // DOWN: how far the walls go into the ground, for streets on a slope
const WALL = 0xd8cfc0, TRIM = 0xf2ede2, ROOF = 0x55524e;
export const ${slug}: Landmark = {
  name: ${JSON.stringify(title)}, x: ${f2(x0)}, z: ${f2(z0)}, yaw: ${f1(yaw * 180 / Math.PI)}, y: ${f2(b.y)}, r: ${Math.ceil(r)}, h: ${Math.ceil(tall + 2)}, near: 160, mid: 900,
  /** s.lod: 0 from the street, 1 from some streets away, 2 far off. Leave small things out of 1 and 2. */
  build(s: Shape) {
    const wall = { c: WALL, rough: .9 };
    FOOT.forEach((p, k) => {
      const q = FOOT[(k + 1) % FOOT.length], long = Math.hypot(q[0] - p[0], q[1] - p[1]), bays = Math.max(1, Math.round(long / 3)); s.paint(wall);
      s.quad([q[0], DOWN, q[1]], [p[0], DOWN, p[1]], [p[0], 0, p[1]], [q[0], 0, q[1]]);
      if (!WINDOWS.includes(k) || long < 2) s.quad([q[0], 0, q[1]], [p[0], 0, p[1]], [p[0], HIGH, p[1]], [q[0], HIGH, q[1]]);
      // bays x floors of real windows: w and h are the opening as a part of its field, deep is how far the glass sits back
      else s.facade([q[0], 0, q[1]], [p[0], 0, p[1]], [p[0], HIGH, p[1]], [q[0], HIGH, q[1]], bays, FLOORS, { w: .45, h: .55, deep: .15, pane: { c: 0x2c3238, s: GRID, rough: .15, glow: .5, win: [.9, .92] } });
    });
    s.paint({ c: ROOF, s: PLAIN, rough: .95 }); s.flat(FOOT, HIGH);
    if (s.lod < 2) { s.paint({ c: TRIM, rough: .8 }); FOOT.forEach((p, k) => { const q = FOOT[(k + 1) % FOOT.length]; s.bar([p[0], HIGH + .15, p[1]], [q[0], HIGH + .15, q[1]], .35, .5, [0, 1, 0], true); }); } // the cornice
  }
};
`);
// into the list, and the stock building out: once by its outline near by, once by its box as seen from afar
let list = readFileSync(`${dir}list.ts`, 'utf8'); list = list.replace(/\nexport const all: Landmark\[\] = \[/, `\nimport { ${slug} } from './${slug}';\nexport const all: Landmark[] = [`).replace(/(export const all: Landmark\[\] = \[[^\]]*)\]/, `$1, ${slug}]`); writeFileSync(`${dir}list.ts`, list);
const spots = hits.map(h => ({ x: f1(h.cx), z: f1(h.cz), r: 1.5, note: title })), far = open('public/world/far.bin').a; for (let k = 0; k < far.x.length; k++) { const x = far.x[k] / 4, z = far.z[k] / 4; if (Math.abs(x - x0) < r && Math.abs(z - z0) < r && inside(b.ring, x, z) && !spots.some(o => Math.hypot(o.x - x, o.z - z) < o.r - .3)) spots.push({ x: f1(x), z: f1(z), r: 1.5, note: `${title}, from afar` }); }
const taken = readFileSync(`${dir}taken.json`, 'utf8').trimEnd(); writeFileSync(`${dir}taken.json`, taken.replace(/\n?\]$/, `,\n${spots.map(o => ` ${JSON.stringify(o).replace(/":/g, '": ').replace(/,"/g, ', "')}`).join(',\n')}\n]`) + '\n');
const away = Math.max(16, Math.min(60, Math.max(fl, tall) * 1.1)), front2 = Math.max(...local.map(v => v[1])), ex = x0 + s * (front2 + away), ez = z0 + c * (front2 + away), look = (Math.atan2(-s, c) * 180 / Math.PI + 360) % 360, at = [ex, ez, look].map(v => v.toFixed(1)).join();
console.log(`${b.name ? `On the map: ${b.name}. ` : ''}${b.kind ?? 'building'}, ${floors} floors, ${f1(tall)} m${b.year ? `, ${b.year}` : ''}${hits.length > 1 ? `, ${hits.length} parts (you get the outline of the largest)` : ''}
Edit  src/features/landmarks/${slug}.ts
Look  npm run dev, then http://localhost:5173/?at=${at}
Photo node tools/shot.mjs --at ${at} --eye 3 --tilt 8 --out shots/${slug}.png     (needs Google Chrome)`);
