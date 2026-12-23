/** When the lights change. Nothing here draws and nothing is stored: everything follows from the street graph and the game's clock (ctx.time), so the lamps, the cars, the people and the robot always agree.
 *
 *    import { phase, light, walk, GREEN } from '../furniture/signals';
 *    light(node, edgeId, ctx.time, ctx.graph)   // what a driver sees who comes to `node` along that edge
 *    phase(node, ctx.time, ctx.graph)           // the same for all streets of the crossing at once, with the seconds left
 *    walk(node, edgeId, ctx.time, ctx.graph)    // what somebody sees who wants to walk across that street
 *  The graph is only needed the first time. */
import type { Edge, Graph } from '../../core/graph';
export const RED = 0, YELLOW = 1, GREEN = 2; /** Seconds of yellow, and of red for everybody after it. */ export const AMBER = 3.5, HOLD = 1.5;
/** Handed out again and again for the same node: read it at once, do not keep or change it. */
export interface Phase { node: number; /** Streets that meet here, as in graph.out[node]. */ edges: readonly number[]; /** RED, YELLOW or GREEN for each of them. */ light: Uint8Array; /** Seconds until that changes. */ left: Float32Array }
/** Green from `start` (mod cycle) for `green` seconds. `cross`: metres of road that people walk over meanwhile; `clear`: seconds of flashing hand before the yellow. */
export interface Turn { cycle: number; start: number; green: number; cross: number; clear: number }
interface Plan { turns: Turn[]; axis: number[]; group: Uint8Array; inner: Uint8Array; out: Phase }
let G: Graph | null = null, plans: (Plan | undefined)[] = [];
const half = (a: number) => { a %= Math.PI; return a < 0 ? a + Math.PI : a; }, apart = (a: number, b: number) => { const d = Math.abs(half(a) - half(b)); return Math.min(d, Math.PI - d); };
const RANK: Record<string, number> = { trunk: 5, primary: 5, secondary: 4, tertiary: 3, motorway_link: 3, busway: 2, residential: 1.5, unclassified: 1.5 };
/** Rider's pace of the green wave along the more important street, m/s (about 15 mph, as the city times Valencia St). */
const WAVE = 6.6;
function heading(g: Graph, e: Edge, node: number) { const p = g.along(e, e.a === node ? Math.min(9, e.len) : Math.max(0, e.len - 9)); return Math.atan2(p.z - g.nz[node], p.x - g.nx[node]); }
function make(g: Graph) {
  G = g; plans = new Array(g.nx.length); const top = new Int32Array(g.nx.length).map((_, k) => k), find = (k: number): number => { while (top[k] !== k) k = top[k] = top[top[k]]; return k; };
  // nodes joined by a short piece of street are one crossing: both sides of a divided road, or a street that is shifted a little
  for (const e of g.edges) if (e.len < 34 && g.ctl[e.a] === 2 && g.ctl[e.b] === 2 && !e.bridge) top[find(e.a)] = find(e.b);
  const cross = new Map<number, number[]>(); for (let n = 0; n < g.nx.length; n++) if (g.ctl[n] === 2) { const r = find(n), l = cross.get(r); l ? l.push(n) : cross.set(r, [n]); }
  for (const nodes of cross.values()) {
    const at: { n: number; e: Edge; a: number; inner: boolean; w: number }[] = []; for (const n of nodes) for (const k of g.out[n]) { const e = g.edges[k], inner = e.len < 34 && nodes.includes(e.a) && nodes.includes(e.b); at.push({ n, e, a: heading(g, e, n), inner, w: ((RANK[e.cls] ?? .5) + (e.wl + e.wr) / 30) * (inner ? .2 : 1) }); }
    // which way the main street runs, then the others; at most three turns
    const axis: number[] = [], roads: number[] = []; let rest = at.slice(); while (rest.length && axis.length < 3) { const m = rest.reduce((a, b) => b.w > a.w ? b : a); if (axis.length && m.inner) break; axis.push(half(m.a)); let w = 0; const keep: typeof rest = []; for (const q of rest) if (apart(q.a, m.a) < .56) { if (!q.inner) w = Math.max(w, (q.e.wl + q.e.wr) * (q.e.oneway && nodes.length > 1 ? 2 : 1)); } else keep.push(q); roads.push(w); rest = keep; }
    const n = axis.length, pick = (a: number) => { let b = 0; for (let k = 1; k < n; k++) if (apart(a, axis[k]) < apart(a, axis[b])) b = k; return b; }, over = (k: number) => { let w = 0; for (let j = 0; j < n; j++) if (j !== k) w = Math.max(w, roads[j]); return Math.min(26, w || 8); };
    const lost = n * (AMBER + HOLD), cycle = n > 2 ? 90 : Math.max(...roads) > 21 ? 75 : 60, most = (cycle - lost) / n, need = axis.map((_, k) => Math.min(29, most, over(k) / 1.15 + 6)), spare = Math.max(0, cycle - lost - need.reduce((a, b) => a + b, 0)), sum = roads.reduce((a, b) => a + b * b, 0) || 1; let t = 0; const c0 = nodes[0], ax = Math.cos(axis[0]), az = Math.sin(axis[0]);
    // the wave runs with a one-way street, or up and down alternately on others
    let dir = 0; for (const q of at) if (!q.inner && q.e.oneway && pick(q.a) === 0) { const s = q.e.b === q.n ? -1 : 1; dir += s * Math.sign(Math.cos(q.a) * ax + Math.sin(q.a) * az); } const run = (g.nx[c0] * ax + g.nz[c0] * az) * (dir < 0 ? -1 : 1) / WAVE, C = lost + need.reduce((a, b) => a + b, 0) + spare;
    const turns = axis.map((_, k) => { const green = need[k] + spare * roads[k] ** 2 / sum, w = over(k), r: Turn = { cycle: C, start: (((run + t) % C) + C) % C, green, cross: w, clear: Math.min(green - 5, w / 1.15) }; t += green + AMBER + HOLD; return r; });
    for (const m of nodes) { const o = g.out[m], p: Plan = { turns, axis, group: new Uint8Array(o.length), inner: new Uint8Array(o.length), out: { node: m, edges: o, light: new Uint8Array(o.length), left: new Float32Array(o.length) } }; o.forEach((k, i) => { const q = at.find(q => q.n === m && q.e.id === k)!; p.group[i] = pick(q.a); p.inner[i] = q.inner ? 1 : 0; }); plans[m] = p; }
  }
}
const plan = (node: number, graph?: Graph) => { if (graph && graph !== G) make(graph); return plans[node]; };
/** All streets of a crossing at once; null where there are no signals. */
export function phase(node: number, time: number, graph?: Graph): Phase | null {
  const p = plan(node, graph); if (!p) return null; const { light, left } = p.out;
  for (let i = 0; i < light.length; i++) { const u = p.turns[p.group[i]], t = (((time - u.start) % u.cycle) + u.cycle) % u.cycle, g = u.green + (p.inner[i] ? HOLD : 0), y = g + AMBER; if (t < g) { light[i] = GREEN; left[i] = g - t; } else if (t < y) { light[i] = YELLOW; left[i] = y - t; } else { light[i] = RED; left[i] = u.cycle - t; } }   // a short piece inside the crossing stays green a little longer and empties
  return p.out;
}
/** RED, YELLOW or GREEN for who comes to the node along an edge. GREEN where there are no signals. */
export function light(node: number, edge: number, time: number, graph?: Graph): number { const p = phase(node, time, graph); if (!p) return GREEN; const i = p.edges.indexOf(edge); return i < 0 ? GREEN : p.light[i]; }
/** The turn in which who comes along this edge may go. */
export function turn(node: number, edge: number, graph?: Graph): Turn | null { const p = plan(node, graph); if (!p) return null; const i = p.out.edges.indexOf(edge); return i < 0 ? null : p.turns[p.group[i]]; }
/** The turn in which people may walk across this street. */
export function across(node: number, edge: number, graph?: Graph): Turn | null { const p = plan(node, graph); if (!p) return null; const i = p.out.edges.indexOf(edge); if (i < 0) return null; const own = p.axis[p.group[i]]; let b = -1; p.axis.forEach((a, k) => { if (k !== p.group[i] && (b < 0 || apart(a, own) > apart(p.axis[b], own))) b = k; }); return p.turns[b < 0 ? 0 : b]; }
/** 2 walk, 1 flashing hand (finish crossing), 0 wait: for walking across the street `edge` at `node`. 2 where there are no signals. */
export function walk(node: number, edge: number, time: number, graph?: Graph): number { const u = across(node, edge, graph); if (!u) return 2; const p = plans[node]!; if (p.turns.length < 2) return light(node, edge, time) === RED ? 2 : 0; const t = (((time - u.start) % u.cycle) + u.cycle) % u.cycle; return t < u.green - u.clear ? 2 : t < u.green ? 1 : 0; }
