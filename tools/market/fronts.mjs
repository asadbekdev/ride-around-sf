/** node tools/market/fronts.mjs <out.json> <i_j> <i_j> ..   What the shops feature puts on these tiles, as plain numbers for pipeline/x_market.py: every shop front with its doors, windows and the
 *  things it already sets on the pavement. Runs the shops' own code (plan.ts, front.ts), so that it stays right when they change. */
import { readFileSync, writeFileSync, existsSync } from 'node:fs'; import { createServer } from 'vite';
const R = new URL('../../', import.meta.url).pathname, real = globalThis.fetch; globalThis.fetch = async (u, o) => typeof u === 'string' && u.startsWith('file:') ? new Response(readFileSync(u.slice(5))) : real(u, o);
const [out, ...tiles] = process.argv.slice(2), v = await createServer({ root: R, logLevel: 'error', server: { middlewareMode: true, hmr: false, watch: null, ws: false }, appType: 'custom' });
try {
  const L = p => v.ssrLoadModule(p), { TileData } = await L('/src/core/tile.ts'), { loadPacked } = await L('/src/core/pack.ts'), { plan, ROOMS } = await L('/src/features/shops/plan.ts'), { drawSpan } = await L('/src/features/shops/front.ts'), { look } = await L('/src/features/shops/look.ts'), pens = await L('/src/features/shops/pen.ts'), list = [], n = v => +v.toFixed(3);
  for (const key of tiles) {
    const f = `${R}public/world/tiles/${key}.bin`; if (!existsSync(f)) continue; const [i, j] = key.split('_').map(Number), t = new TileData(i, j, await loadPacked('file:' + f));
    for (const s of plan(t)) for (const q of s.units) {
      const o = { j: new pens.Pen(), g: new pens.Panes(), l: new pens.Letters(), solids: [], t, much: 1 }, panes = []; o.g.pane = (w, u0, u1, y0, y1, d, c, kind, room) => { panes.push([n(u0), n(u1), n(y0), n(y1), kind]); }; let k = null; try { k = look(s, q); drawSpan(o, { ...s, units: [q] }, 0); } catch (e) { console.error('front', key, s.id, e.message); }
      const S = q.shop, sol = []; for (let a = 0; a < o.solids.length; a += 3) sol.push([n(o.solids[a]), n(o.solids[a + 1]), n(o.solids[a + 2])]);
      list.push({ tile: key, id: s.id, b: s.b.id, hood: s.hood, x: n(t.x0 + s.ox), z: n(t.z0 + s.oz), tx: n(s.tx), tz: n(s.tz), nx: n(s.nx), nz: n(s.nz), u0: n(q.u0), u1: n(q.u1), kind: q.kind, trade: q.trade, room: ROOMS[q.room] ?? '', closed: q.closed ?? 0, seed: q.seed, name: S?.name ?? '', tag: S?.tag ?? '', native: S?.native ?? '', style: S?.hoods ?? '', top: n(s.top), shut: k?.shut ? 1 : 0, awning: k?.awning ?? 0, fam: k?.fam ?? '',
        doors: panes.filter(p => p[4] === 1 || p[4] === true).map(p => p.slice(0, 4)), panes: panes.filter(p => p[4] !== 1 && p[4] !== 4).map(p => p.slice(0, 4)), solids: sol });
    }
  }
  writeFileSync(out, JSON.stringify(list)); console.log('fronts', list.length, 'on', tiles.length, 'tiles');
} finally { await v.close(); }
