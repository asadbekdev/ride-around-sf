/** Where buses stop: the city's real stops (props 'bus_stop' of the tiles) set on the street graph, and the kerb in front of them kept free of parked cars. No three.js in here. */
import type { Edge, Graph } from '../../core/graph'; import type { TileData } from '../../core/tile'; import { STRIDE, SIDE, type Parked } from './build';
export interface Stop {
  id: number; /** The pole with the flag. */ x: number; z: number; /** Unit vector from the pole to the road; the way a bus faces there is (-fz, fx). */ fx: number; fz: number;
  /** Street and direction (edge * 2, + 1 against the edge), metres from where one enters it, metres from the middle line to the kerb. */ arc: number; p: number; kerb: number; /** Metres from the pole to the kerb. */ back: number;
  /** When a bus was last there. */ last: number; busy: any;
}
/** Kerb that belongs to a stop, metres behind and ahead of the pole: a bus has to swing in and out. */
const BEHIND = 21, AHEAD = 6.5, SPACING = 30, { abs, atan2, cos, floor, hypot, max, min, sin, PI } = Math, key = (x: number, z: number) => (floor(x / 256) + 2048) * 4096 + floor(z / 256) + 2048;
/** Streets on which commuter shuttles really run. */
const SHUTTLES = new Set(['Valencia Street', 'Van Ness Avenue', 'Lombard Street', 'Divisadero Street', '24th Street', 'Castro Street', 'Market Street', 'Geary Boulevard', 'Geary Street', '19th Avenue', 'Townsend Street', '4th Street', '8th Street', '7th Street']);
const ROADS = new Set(['trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street']);
export class Stops {
  /** Stops of a street, in the order in which one comes to them. */ private at = new Map<number, Stop[]>(); private tiles = new Map<number, Stop[]>(); count = 0;
  /** Per edge: 2 there is a stop, 1 the same street within a few blocks, 0 no bus line known. */ line: Uint8Array; /** Per edge: 1 commuter shuttles use it. */ shuttle: Uint8Array;
  constructor(private g: Graph) { const n = g.edges.length; this.line = new Uint8Array(n); this.shuttle = new Uint8Array(n); for (const e of g.edges) if (SHUTTLES.has(e.name) && (e.cls !== 'residential' || e.name === '24th Street')) this.shuttle[e.id] = 1; }
  on(arc: number): Stop[] | undefined { return this.at.get(arc); }
  /** Reads the stops of a tile (once; they stay known when it goes). `kind`: number of 'bus_stop' in the list of props. */
  tile(t: TileData, kind: number): Stop[] {
    const k = key(t.x0 + 1, t.z0 + 1), had = this.tiles.get(k); if (had) return had; const out: Stop[] = [], a = t.a; this.tiles.set(k, out); if (!a.p_kind) return out;
    for (let i = 0; i < a.p_kind.length; i++) if (a.p_kind[i] === kind) {
      const x = t.x0 + a.p_pos[i * 2] / 50, z = t.z0 + a.p_pos[i * 2 + 1] / 50, yaw = a.p_yaw[i] / 65536 * PI * 2, fx = sin(yaw), fz = cos(yaw); let best: Stop | null = null, d = 9;
      for (const q of this.g.around(x, z)) { const e = this.g.edges[q]; if (!e.ride || e.tunnel || !ROADS.has(e.cls)) continue; const s = this.g.on(e, x, z), w = s.side > 0 ? e.wr : e.wl, back = s.dist - w; if (back > d || back < -1 || abs(s.dist - abs(s.side)) > .5) continue; const right = s.side > 0; if (!right && e.oneway || (fx * s.dz - fz * s.dx) * (right ? 1 : -1) < .8) continue; d = back; best = { id: k * 64 + i, x, z, fx, fz, arc: e.id * 2 + (right ? 0 : 1), p: right ? s.s : e.len - s.s, kerb: w, back, last: -1e9, busy: null }; }
      if (!best) continue; let l = this.at.get(best.arc); if (!l) this.at.set(best.arc, l = []); if (l.some(o => abs(o.p - best!.p) < SPACING)) continue; l.push(best); l.sort((p, q) => p.p - q.p); out.push(best); this.count++; this.mark(this.g.edges[best.arc >> 1]);
    } return out;
  }
  /** The bus line goes on along the street for a few blocks. */
  private mark(e: Edge) { this.line[e.id] = 2; for (const n0 of [e.a, e.b]) { let n = n0, at = e, left = 520; while (left > 0) { let next: Edge | null = null; for (const q of this.g.out[n]) { const o = this.g.edges[q]; if (o !== at && o.name === e.name && o.name && o.ride && !o.tunnel) { next = o; break; } } if (!next || next === e) break; if (!this.line[next.id]) this.line[next.id] = 1; left -= next.len; n = next.a === n ? next.b : next.a; at = next; } } }
}
/** Is this place (of a parked car) in the red zone of a stop? */
export function inZone(s: Stop, x: number, z: number) { const dx = x - s.x, dz = z - s.z, out = dx * s.fx + dz * s.fz, along = dz * s.fx - dx * s.fz; return out > -.5 && out < s.back + 3.4 && along > -BEHIND && along < AHEAD; }
/** Takes the parked cars out of the list that stand in the red zone of one of these stops. True if there were any. */
export function clearKerb(x0: number, z0: number, p: Parked, stops: Stop[]): boolean {
  let near = false; for (const s of stops) if (s.x > x0 - 25 && s.x < x0 + 281 && s.z > z0 - 25 && s.z < z0 + 281) near = true; if (!near) return false; const c = p.cars; let to = 0, gone = 0;
  for (let q = 0; q < SIDE * SIDE; q++) { const from = p.runs[q * 2], n = p.runs[q * 2 + 1]; p.runs[q * 2] = to; for (let i = from; i < from + n; i++) { const o = i * STRIDE, x = x0 + c[o], z = z0 + c[o + 2]; if (stops.some(s => inZone(s, x, z))) { gone++; continue; } if (i !== to) c.copyWithin(to * STRIDE, o, o + STRIDE); to++; } p.runs[q * 2 + 1] = to - p.runs[q * 2]; }
  p.n = to; return gone > 0;
}
