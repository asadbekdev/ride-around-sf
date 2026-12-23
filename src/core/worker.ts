/** Fetches a tile and has every feature with a build.ts make its part of it. A feature that fails is left out and reported. */
import { loadPacked } from './pack'; import { TileData } from './tile'; import { splitAll } from './parts';
const found = import.meta.glob('../features/*/build.ts'), builders = new Map<string, any>(); let ready: Promise<void> | undefined; const kept = new Map<string, TileData>(); let KEEP = 40;
async function start(names: string[] | null) { await Promise.all(Object.entries(found).map(async ([p, load]) => { const name = p.split('/').at(-2)!; if (names && !names.includes(name)) return; try { builders.set(name, ((await load()) as any).build); } catch (e) { console.error(`feature ${name}: build.ts does not load`, e); } })); }
function buffers(v: any, out: Set<ArrayBuffer>) { if (!v || typeof v !== 'object') return; if (ArrayBuffer.isView(v)) { if (v.buffer instanceof ArrayBuffer) out.add(v.buffer); } else if (Array.isArray(v)) { if (typeof v[0] === 'object') for (const x of v) buffers(x, out); } else for (const x of Object.values(v)) buffers(x, out); }
/** Box and ball round every mesh, so that the page need not look at each corner again (mesh.ts). */
function bounds(v: any, deep = 0) {
  if (!v || typeof v !== 'object' || ArrayBuffer.isView(v) || deep > 3) return; const p = v.attrs?.position; if (!p) { if (!v.attrs) for (const x of Array.isArray(v) ? v.length < 60 ? v : [] : Object.values(v)) bounds(x, deep + 1); return; }
  const a = p.array, S = p.size, n = a.length; if (S < 3 || !n || p.norm) return; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9, r = 0; for (let k = 0; k < n; k += S) { const x = a[k], y = a[k + 1], z = a[k + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2; for (let k = 0; k < n; k += S) { const x = a[k] - cx, y = a[k + 1] - cy, z = a[k + 2] - cz, d = x * x + y * y + z * z; if (d > r) r = d; } v.bounds = [x0, y0, z0, x1, y1, z1, Math.sqrt(r)];
}
self.onmessage = async (e: MessageEvent) => {
  const m = e.data; if (m.names !== undefined) { KEEP = m.keep ?? KEEP; ready = start(m.names); return; }
  await ready; const { id, i, j, lod, url } = m, key = `${i}_${j}`;
  try {
    let t = kept.get(key), fresh = false; if (!t) { t = new TileData(i, j, await loadPacked(url)); fresh = true; kept.set(key, t); if (kept.size > KEEP) kept.delete(kept.keys().next().value!); }
    const built: any = {}, ms: any = {};
    for (const [name, build] of builders) { const s = performance.now(); try { splitAll(built[name] = build(t, lod)); bounds(built[name]); } catch (err: any) { console.error(`feature ${name}, tile ${key}:`, err?.stack ?? err); } ms[name] = performance.now() - s; }
    const moved = new Set<ArrayBuffer>(); buffers(built, moved); for (const v of Object.values(t.a)) moved.delete((v as any).buffer); moved.delete(t.h.buffer as ArrayBuffer);
    (self as any).postMessage({ id, built, ms, data: m.want ? { meta: t.meta, a: t.a } : undefined }, [...moved]);
  } catch (err: any) { (self as any).postMessage({ id, error: String(err?.stack ?? err) }); }
};
