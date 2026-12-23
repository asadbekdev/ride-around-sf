/** What each spot of the city sounds like, from public/sound/places.bin (made by tools/sound/places.py). */
import { loadPacked } from '../../core/pack'; import type { Edge, Graph } from '../../core/graph';
export interface Venue { x: number; z: number; kind: number; bar: boolean }
/** Filled in place, so that asking costs nothing. Shares are 0..1, distances metres. */
export class Spot { wall = 0; cover = 0; green = 0; tall = 0; surf = 2000; bay = 1200; way = 1000; life = 0; chin = 0; miss = 0; sea = 0; /** Ways to the nearest breakers, quay, freeway. */ surfx = -1; surfz = 0; bayx = 0; bayz = -1; wayx = 1; wayz = 0; }
const KEYS = ['wall', 'cover', 'green', 'tall', 'surf', 'bay', 'way', 'life', 'chin', 'miss', 'sea'] as const, MUL: Record<string, number> = { wall: .5, surf: 8, bay: 5, way: 4 };
export class Places {
  a!: Record<string, Uint8Array>; w = 0; h = 0; s = 64; x0 = 0; z0 = 0; floors = new Map<number, number>(); q = 8; church: number[][] = []; marina: number[][] = []; venues: Venue[] = []; lions = [0, 0]; ferry = [0, 0]; horn = [[0, 0], [0, 0]];
  static async load(url: string) { const p = new Places(), { meta: m, a } = await loadPacked(url); p.a = a; [p.w, p.h, p.s, p.x0, p.z0] = m.grid; p.q = m.floor; for (let k = 0; k < a.f_is.length; k++) p.floors.set(a.f_at[k * 2] * 65536 + a.f_at[k * 2 + 1], a.f_is[k]); p.church = m.church; p.marina = m.marina; p.venues = m.venue.map((v: number[]) => ({ x: v[0], z: v[1], kind: v[2], bar: !!v[3] })); p.lions = m.sealions; p.ferry = m.ferry; p.horn = m.horn; return p; }
  /** 1 planks, 2 brick, 0 anything else. */
  floor(x: number, z: number) { return this.floors.get(Math.floor(x / this.q) * 65536 + Math.floor(z / this.q)) ?? 0; }
  private one(k: string, x: number, z: number) { const u = Math.min(Math.max((x - this.x0) / this.s - .5, 0), this.w - 1.001), v = Math.min(Math.max((z - this.z0) / this.s - .5, 0), this.h - 1.001), c = u | 0, r = v | 0, f = u - c, g = v - r, a = this.a[k], i = r * this.w + c; return ((a[i] * (1 - f) + a[i + 1] * f) * (1 - g) + (a[i + this.w] * (1 - f) + a[i + this.w + 1] * f) * g) * (MUL[k] ?? 1 / 255); }
  at(x: number, z: number, o: Spot) {
    for (const k of KEYS) o[k] = this.one(k, x, z); const e = 80;
    let a = this.one('surf', x - e, z) - this.one('surf', x + e, z), b = this.one('surf', x, z - e) - this.one('surf', x, z + e), l = Math.hypot(a, b); if (l > 8) { o.surfx = a / l; o.surfz = b / l; }
    a = this.one('bay', x - e, z) - this.one('bay', x + e, z); b = this.one('bay', x, z - e) - this.one('bay', x, z + e); l = Math.hypot(a, b); if (l > 8) { o.bayx = a / l; o.bayz = b / l; }
    a = this.one('way', x - e, z) - this.one('way', x + e, z); b = this.one('way', x, z - e) - this.one('way', x, z + e); l = Math.hypot(a, b); if (l > 8) { o.wayx = a / l; o.wayz = b / l; }
  }
}
/** What the street map says about where the ear is: the nearest street, a cable under it, a roadway overhead. Reuses itself. */
export class Street {
  edge: Edge | null = null; dist = 99; cable = 99; cx = 0; cz = 0; over = 0;
  look(g: Graph, x: number, y: number, z: number) {
    this.edge = null; this.dist = 99; this.cable = 99; let over = 0; const l = g.around(x, z);
    for (let n = 0; n < l.length; n++) { const e = g.edges[l[n]], p = e.pts; if (e.tunnel) continue;
      for (let q = 0; q < e.at.length - 1; q++) { const ax = p[q * 2], az = p[q * 2 + 1], dx = p[q * 2 + 2] - ax, dz = p[q * 2 + 3] - az, t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1), 0), 1), px = ax + dx * t, pz = az + dz * t, d = Math.hypot(x - px, z - pz);
        if (e.bridge) { const h = e.ya + (e.yb - e.ya) * (e.at[q] + t * (e.at[q + 1] - e.at[q])) / (e.len || 1) - y; if (h > 3 && h < 30) over = Math.max(over, Math.min(1, Math.max(0, 1 - (d - Math.max(e.wl, e.wr)) / 7)) * Math.min(1, 12 / h)); if (h > 1.6 || h < -3) continue; }
        if (d < this.dist) { this.dist = d; this.edge = e; } if (e.rail === 2 && d < this.cable) { this.cable = d; this.cx = px; this.cz = pz; } } }
    this.over = over;
  }
}
