/** Which tree stands where: model, size, turn and tint of every tree of a tile. Runs in the worker; numbers per tree: F. */
import { WOOD, WALK, lift, type TileData } from '../../core/tile'; import { rnd, buildings } from '../../core/shapes'; import { MODELS } from './models';
/** x, y, z, turn | height scale, width scale, model, lean | hue, light, bare share, rank (0 = always drawn, up to 1 = first to go when it gets crowded far off) */
export const F = 12;
/** Two whole turns more: this tree stands in a wood (its trunk gets less sky). */
export const WOODY = 12.56637;
const at = (n: string) => MODELS.findIndex(m => m.name === n);
/** A clipped plane: a kind of the tiles only. Its models are of kind 0, so bark, fallen leaves and all else are those of a plane. */
const CLIPPED = 12;
/** Height in metres for a trunk of d inches: a + b d, never above c. hue: how much warmer or cooler single trees are; light: how much brighter or darker; bare: share of leaves that may be gone. */
export const GROW = [
  { a: 4.2, b: .42, c: 16, hue: .6, light: .16, bare: [.08, .6] }, { a: 3.5, b: .30, c: 12.5, hue: .55, light: .2, bare: [0, .12] }, { a: 3.1, b: .26, c: 7, hue: .3, light: .1, bare: [0, .2] }, { a: 3.9, b: .47, c: 16, hue: .25, light: .12, bare: [0, .45] },
  { a: 3.6, b: .95, c: 24, hue: .2, light: .12, bare: [0, 0] }, { a: 5.0, b: .27, c: 15, hue: .2, light: .1, bare: [0, 0] }, { a: 7.0, b: 1.0, c: 36, hue: .35, light: .14, bare: [0, .2] }, { a: 4.6, b: .36, c: 17, hue: .25, light: .14, bare: [0, .08] },
  { a: 4.6, b: .62, c: 23, hue: .3, light: .14, bare: [0, .15] }, { a: 3.1, b: .20, c: 8, hue: .3, light: .12, bare: [0, .15] }, { a: 2.5, b: .24, c: 6.5, hue: .3, light: .1, bare: [0, 0] }, { a: 5.0, b: .92, c: 33, hue: .2, light: .12, bare: [0, .08] },
  { a: 4.4, b: .05, c: 5.6, hue: .35, light: .14, bare: [0, .4] }
];
/** By how much a kind is greener than its painted leaves: planes run from green to gold-brown, blue gums are grey-green. */
const COOL: Record<number, number> = { 0: .45, 6: .6, [CLIPPED]: .35 };
/** By how much a kind is lighter than its painted leaves: the shade under a round evergreen was black. */
const PALE: Record<number, number> = { 1: 1.22 };
/** For each kind: models with the trunk (inches) up to which they serve; several with the same bound take turns. */
const PICK: [string, number][][] = [
  [['plane_young', 7.5], ['plane_mid', 13], ['plane_old', 99], ['plane_old2', 99]], [['ever_young', 4.5], ['ever_slim', 7], ['ever_round', 12], ['ever_oval', 12], ['ever_wide', 19], ['ever_wide', 19], ['ever_oval', 19], ['ever_big', 99], ['ever_big', 99], ['ever_wide', 99]], [['blossom_a', 6.5], ['blossom_c', 6.5], ['blossom_b', 99]], [['ginkgo_young', 6], ['ginkgo_mid', 12], ['ginkgo_old', 99]],
  [['wash_young', 10], ['wash_mid', 14], ['wash_mid', 99], ['wash_tall', 99], ['wash_tall', 99]], [['queen_palm', 13], ['canary_mid', 27], ['canary_tall', 99]], [['gum_young', 12], ['gum_tall', 99], ['gum_wide', 99], ['gum_lean', 99]], [['cyp_young', 12], ['cyp_flat', 99], ['cyp_bent', 99], ['cyp_tall', 99]],
  [['pine_young', 11], ['pine_mid', 20], ['pine_old', 99], ['pine_mid', 99]], [['olive_c', 6], ['olive_a', 12], ['olive_b', 99]], [['cord_young', 6], ['cord_old', 99]], [['red_young', 12], ['red_tall', 99], ['red_old', 99]],
  [['clip_bowl', 99], ['clip_wide', 99], ['clip_slim', 99]]
];
/** For a tree the laser survey measured (pipeline/x_parks.py): the model of its kind that comes nearest to h metres high and r metres round the trunk; dice: neighbours differ. */
const KIN = PICK.map(l => [...new Set(l.map(([n]) => at(n)))]);
const fit = (kind: number, h: number, r: number, dice: (q: number) => number) => { let best = 0, least = 1e9; KIN[kind].forEach((m, k) => { const M = MODELS[m], d = Math.abs(Math.log(h / M.h)) + .6 * Math.abs(Math.log(r / M.r)) + .5 * dice(20 + k); if (d < least) { least = d; best = m; } }); return best; };
/** The kind of the tiles that a model serves. */
export const SERVES = MODELS.map((M, m) => Math.max(KIN.findIndex(l => l.includes(m)), 0) || M.kind);
const TABLE = PICK.map(l => l.map(([n, d]) => [at(n), d] as const));
export interface Placed { n: number; at: Float32Array; /** Trees that always show; the rest are sorted by rank. */ fixed: number; lo: number; hi: number }
/** Outlines of the tile's buildings with their boxes: the map has trees standing in houses and on piers. */
function walls(t: TileData) { const l: { p: Float32Array; x0: number; z0: number; x1: number; z1: number }[] = []; for (const b of buildings(t)) { const p = b.rings[0].pts; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let k = 0; k < p.length; k += 2) { x0 = Math.min(x0, p[k]); x1 = Math.max(x1, p[k]); z0 = Math.min(z0, p[k + 1]); z1 = Math.max(z1, p[k + 1]); } l.push({ p, x0, z0, x1, z1 }); } return l; }
function inside(l: ReturnType<typeof walls>, x: number, z: number) { for (const b of l) { if (x < b.x0 || x > b.x1 || z < b.z0 || z > b.z1) continue; let s = false; const p = b.p, n = p.length; for (let k = 0, q = n - 2; k < n; q = k, k += 2) if (p[k + 1] > z !== p[q + 1] > z && x < (p[q] - p[k]) * (z - p[k + 1]) / (p[q + 1] - p[k + 1]) + p[k]) s = !s; if (s) return true; } return false; }
export function place(t: TileData, kinds: Uint8Array | null = null): Placed | null {
  const a = t.a; if (!a.t_kind) return null; const n = a.t_kind.length, rows: number[][] = [], homes = walls(t); let lo = 1e9, hi = -1e9, fixed = 0;
  for (let k = 0; k < n; k++) {
    const x = t.x0 + a.t_pos[k * 2] / 50, z = t.z0 + a.t_pos[k * 2 + 1] / 50, kind = a.t_kind[k], d = a.t_size[k], id = Math.imul(Math.round(x * 50) & 0xffff, 40503) ^ Math.imul(Math.round(z * 50) & 0xffff, 30011) ^ kind, r = (q: number) => rnd(id, q), cls = t.surface(x, z), y = t.height(x, z) + lift(cls), g = GROW[kind], l = TABLE[kind];
    if (cls !== WALK && inside(homes, x - t.x0, z - t.z0)) continue;
    const dd = d + (r(1) - .5) * 2.4, first = l.find(([, m]) => dd <= m)?.[1] ?? 99, may = l.filter(([, m]) => m === first), high = a.t_high ? a.t_high[k] / 10 : 0, round = high ? a.t_wide[k] / 10 : 0, m = high ? fit(kind, high, round, r) : may[Math.min(may.length - 1, r(2) * may.length | 0)][0], M = MODELS[m];
    const H = high || Math.min(g.c, g.a + g.b * d) * (.88 + .24 * r(3)), sy = H / M.h, wide = Math.min(1.35, Math.max(.72, sy)) * (.92 + .18 * r(4)), sxz = high ? Math.min(Math.max(round * 1.15 / M.r, sy * .8), sy * 1.5) : sy * .55 + wide * .45, wood = cls === WOOD;
    const yaw = (kind === 7 ? (r(5) - .5) * 1.3 + .15 : r(5) * 6.2832) + (wood ? WOODY : 0), lean = kind === 4 || kind === 5 ? (r(6) - .5) * .05 : r(6) * (wood ? .07 : .035), bare = g.bare[0] + (g.bare[1] - g.bare[0]) * r(9) ** 1.4;
    if (wood && kinds && (kinds[Math.min((z - t.z0) / 4 | 0, 63) * 64 + Math.min((x - t.x0) / 4 | 0, 63)] & 64) && !high && r(12) > .02) continue;       // brush on a dry hill, not a wood: a tree the survey did not see is one in fifty, a lone one
    const rank = wood ? .05 + .95 * r(10) : 0; if (!wood) fixed++; if (y < lo) lo = y; if (y + H > hi) hi = y + H;
    rows.push([x, y, z, yaw, sy, sxz, m, lean, (r(7) + r(8) - 1) * 2 * g.hue - (COOL[kind] ?? 0), (1 + (r(11) - .5) * 2 * g.light) * (PALE[kind] ?? 1), bare, rank]);
  }
  rows.sort((p, q) => p[11] - q[11]); const out = new Float32Array(rows.length * F); rows.forEach((v, k) => out.set(v, k * F)); return !rows.length ? null : { n: rows.length, at: out, fixed, lo, hi };
}
