/** Builds one landmark at one level of detail and hands back plain arrays. */
import { loadPacked } from '../../core/pack'; import { lift, T, TileData } from '../../core/tile'; import { Shape } from './kit'; import { all } from './list';
const tiles = new Map<string, Promise<TileData | null>>();
const tile = (base: string, i: number, j: number) => { const k = `${i}_${j}`; let t = tiles.get(k); if (!t) tiles.set(k, t = loadPacked(`${base}${k}.bin`).then(p => new TileData(i, j, p), () => null)); return t; };
self.onmessage = async (e: MessageEvent) => {
  const { id, n, lod, base, have } = e.data, L = all[n];
  try {
    const got = new Map<string, TileData>(), asked: Promise<void>[] = [], r = L.land ?? 0, a = L.yaw * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), at = (x: number, z: number) => { const X = L.x + x * c + z * s, Z = L.z - x * s + z * c; return [X, Z, got.get(`${Math.floor(X / T)}_${Math.floor(Z / T)}`)] as const; };
    if (r) for (let i = Math.floor((L.x - r) / T); i <= Math.floor((L.x + r) / T); i++) for (let j = Math.floor((L.z - r) / T); j <= Math.floor((L.z + r) / T); j++) if (have.includes(`${i}_${j}`)) asked.push(tile(base, i, j).then(t => { if (t) got.set(`${i}_${j}`, t); }));
    await Promise.all(asked); const t0 = performance.now(), shape = new Shape(lod, (x, z) => { const [X, Z, t] = at(x, z); return t ? t.height(X, Z) + lift(t.surface(X, Z)) - L.y : 0; }, (x, z) => { const [X, Z, t] = at(x, z); return t ? t.surface(X, Z) : 10; }); L.build(shape); const out = shape.done(), ms = performance.now() - t0;
    (self as any).postMessage({ id, n, lod, ms, out, solids: lod ? null : shape.solids }, [out.position, out.normal, out.color, out.kind, out.win, out.uv, out.index].map(b => b.buffer));
  } catch (x: any) { (self as any).postMessage({ id, n, lod, error: String(x?.stack ?? x) }); }
};
