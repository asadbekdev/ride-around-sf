/** Where the garages' drives meet the kerb: asks the real house builder, tile by tile -> raw/drives.bin (float32 x, z, half width). s5_things.py keeps those places free of parked cars.
 *  Reads public/world, so it needs the city built once; run it again when houses get their garages elsewhere: node pipeline/x_drives.mjs */
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'; import { gunzipSync } from 'node:zlib'; import { createServer } from 'vite';
const root = new URL('..', import.meta.url).pathname, K = { uint8: Uint8Array, int8: Int8Array, uint16: Uint16Array, int16: Int16Array, uint32: Uint32Array, int32: Int32Array, float32: Float32Array };
const unpack = f => { let b = readFileSync(f); if (b[0] === 0x1f) b = gunzipSync(b); const raw = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), n = new DataView(raw).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))), a = {}; for (const [k, [t, off, c]] of Object.entries(head.arrays)) a[k] = new K[t](raw, 4 + n + off, c); return { meta: head.meta, a }; };
const srv = await createServer({ root, logLevel: 'error', server: { middlewareMode: true, hmr: false, watch: null }, appType: 'custom' }), load = p => srv.ssrLoadModule(p), { TileData } = await load('/src/core/tile.ts'), { buildings } = await load('/src/core/shapes.ts'), { House } = await load('/src/features/houses/house.ts');
const house = new House(), dir = root + 'public/world/tiles/', out = []; let bad = 0, houses = 0;
for (const f of readdirSync(dir).filter(f => f.endsWith('.bin'))) {
  const [i, j] = f.slice(0, -4).split('_').map(Number), t = new TileData(i, j, unpack(dir + f)), kp = t.a.kp, ks = t.a.ks; if (!t.a.b_id || !ks) continue;
  for (const b of buildings(t)) try {
    if (b.kind > 3 || b.trade > 0 || !house.set(b, t)) continue; houses++;
    for (const q of house.fronts) for (const g of q.gaps) if (g.t === 1) {
      const r = q.run, m = (g.a + g.b) / 2, x = r.x + r.ux * m, z = r.z + r.uz * m, dx = -r.uz, dz = r.ux; let best = 14, o = 0;
      for (const n of ks) { for (let k = o; k < o + n - 1; k++) { const ax = kp[k * 2] / 50, az = kp[k * 2 + 1] / 50, ex = kp[k * 2 + 2] / 50 - ax, ez = kp[k * 2 + 3] / 50 - az, d = ex * dz - ez * dx; if (Math.abs(d) < 1e-6) continue; const u = ((az - z) * dx - (ax - x) * dz) / d, w = Math.abs(dx) > Math.abs(dz) ? (ax + ex * u - x) / dx : (az + ez * u - z) / dz; if (u >= 0 && u <= 1 && w > .3 && w < best) best = w; } o += n; }
      if (best < 14) out.push(t.x0 + x + dx * best, t.z0 + z + dz * best, Math.min((g.b - g.a) / 2 + .12, 2.4));
    }
  } catch (e) { if (!bad++) console.log(f, e); }
}
writeFileSync(root + 'raw/drives.bin', Float32Array.from(out)); console.log(houses, 'houses', out.length / 3, 'drives', bad, 'failed'); await srv.close(); process.exit(0);
