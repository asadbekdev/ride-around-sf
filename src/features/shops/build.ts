import type { Mesh, TileData } from '../../core/tile'; import { Letters, Panes, Pen } from './pen'; import { plan } from './plan'; import { drawSpan } from './front';
/** lod 0: joinery, glass with rooms, letters, things to bump into. lod 1: strips of colour. */
export function build(t: TileData, lod: 0 | 1): { joinery: Mesh | null; glass?: Mesh | null; letters?: Mesh | null; solids?: Float32Array; /** Runs of crates (turns.ts). */ crates?: Float32Array; units?: number } | null {
  if (!t.a.b_trade?.some((v: number) => v > 0)) return null; const spans = plan(t); let units = 0; for (const s of spans) for (const q of s.units) units += q.kind === 'fill' ? .3 : q.kind === 'home' ? .3 : 1; if (!units) return null;
  const o = { j: new Pen(), g: new Panes(), l: new Letters(), solids: [] as number[], crates: [] as number[], t, much: units > 130 ? .6 : units > 90 ? .8 : 1 }; for (const s of spans) drawSpan(o, s, lod); return lod ? { joinery: o.j.done('far') } : { joinery: o.j.done('joinery'), glass: o.g.done(), letters: o.l.done(), solids: new Float32Array(o.solids), crates: new Float32Array(o.crates), units };
}
