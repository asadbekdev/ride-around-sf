/** node tools/market/ground.mjs <in.json> <out.json>   in: [[x0, z0, columns, rows, step], ..] in metres of the world; out: for each a string, one letter a square ('a' + kind of ground, core/tile.ts). For pipeline/x_market.py. */
import { readFileSync, writeFileSync, existsSync } from 'node:fs'; import { createServer } from 'vite';
const R = new URL('../../', import.meta.url).pathname, real = globalThis.fetch; globalThis.fetch = async (u, o) => typeof u === 'string' && u.startsWith('file:') ? new Response(readFileSync(u.slice(5))) : real(u, o);
const [from, to] = process.argv.slice(2), v = await createServer({ root: R, logLevel: 'error', server: { middlewareMode: true, hmr: false, watch: null, ws: false }, appType: 'custom' });
try {
  const { TileData, T } = await v.ssrLoadModule('/src/core/tile.ts'), { loadPacked } = await v.ssrLoadModule('/src/core/pack.ts'), kept = new Map(), out = [];
  const tile = async (i, j) => { const k = `${i}_${j}`; if (!kept.has(k)) { const f = `${R}public/world/tiles/${k}.bin`; kept.set(k, existsSync(f) ? new TileData(i, j, await loadPacked('file:' + f)) : null); } return kept.get(k); };
  for (const [x0, z0, w, h, s] of JSON.parse(readFileSync(from, 'utf8'))) { let q = ''; for (let r = 0; r < h; r++) for (let c = 0; c < w; c++) { const x = x0 + (c + .5) * s, z = z0 + (r + .5) * s, t = await tile(Math.floor(x / T), Math.floor(z / T)); q += String.fromCharCode(97 + (t ? t.surface(x, z) : 10)); } out.push(q); }
  writeFileSync(to, JSON.stringify(out));
} finally { await v.close(); }
