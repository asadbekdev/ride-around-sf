import type { TileData } from '../../core/tile'; import { place } from './place'; import { ready, yard } from '../../core/yards';
/** What the ground says about each 4 m cell: no trees where dry grass and brush grow. */
const marks: any = await Promise.all(Object.values(import.meta.glob('../ground/marks.ts')).map(f => (f as any)())).then(async m => { await m[0]?.ready; return m[0]; }).catch(() => null);
await ready;
/** The tile's own trees and those of its gardens, which the laser survey measured. */
function all(t: TileData): TileData {
  const y = yard(t.i, t.j, t.a), a = t.a; if (!y?.kind.length) return t; const n = a.t_kind?.length ?? 0, m = y.kind.length, join = (C: any, p: any, q: any, w = 1) => { const o = new C((n + m) * w); if (p) o.set(p); o.set(q, n * w); return o; };
  return Object.create(t, { a: { value: { ...a, t_pos: join(Int16Array, a.t_pos, y.t, 2), t_kind: join(Uint8Array, a.t_kind, y.kind), t_size: join(Uint8Array, a.t_size, y.thick), t_high: join(Uint16Array, a.t_high, y.high), t_wide: join(Uint8Array, a.t_wide, y.wide) } } });
}
export function build(t: TileData, lod: 0 | 1) { return place(all(t), marks?.marksOf(t.i, t.j, t.a).variant ?? null); }
