/** Things of the pavement that stand somewhere and go on sounding: music in shop doors, food carts, people who talk in a group. Places come from features/market when it is there. */
import { json } from '../../core/net'; import type { Graph } from '../../core/graph'; import { STYLES, type Style } from './songs';
/** nx, nz: the way out of the door, to the street; both 0 = open on all sides. */
export interface Stall { x: number; z: number; nx: number; nz: number; /** Name of its loop. */ play: string }
const found = import.meta.glob('../market/places.ts'), MISSION = { street: 'Mission Street', from: 1066, to: 1960 }, FALL: Style[] = ['cumbia', 'bolero', 'norteno', 'salsa', 'oldies'];
/** The way from a door to the middle of its street. */
function out(g: Graph, x: number, z: number, play: string): Stall { const s = g.nearest(x, z, 30, e => e.ride && !e.tunnel && !!e.name), dx = s ? s.x - x : 0, dz = s ? s.z - z : 0, l = Math.hypot(dx, dz); return { x, z, nx: l > 1 ? dx / l : 0, nz: l > 1 ? dz / l : 0, play }; }
/** Doors with music. Until the market says where: one on each side in turn, every 170 m of Mission Street between 20th and 24th. */
export async function doors(g: Graph): Promise<Stall[]> {
  const l: Stall[] = []; for (const f of Object.values(found)) try { const m = await f() as any; for (const p of m.music ?? []) { const w = String(p.style ?? ''), i = STYLES.findIndex(s => w.startsWith(s.slice(0, 4))); l.push(out(g, p.x, p.z, 'song ' + STYLES[i < 0 ? Math.abs(p.x | 0) % STYLES.length : i])); } } catch (e) { console.warn('sound: no places from the market', e); } if (l.length) return l;
  const es = g.edges.filter(e => e.name === MISSION.street && e.pts[1] > MISSION.from - 60 && e.pts[1] < MISSION.to + 60); let k = 0; for (let z = MISSION.from + 40; z < MISSION.to; z += 170) for (const e of es) { const s = g.on(e, e.pts[0], z); if (Math.abs(s.z - z) > 1) continue; const w = (k & 1 ? e.wr : e.wl) + e.walk - .4, q = k & 1 ? 1 : -1; l.push(out(g, s.x - s.dz * w * q, s.z + s.dx * w * q, 'song ' + FALL[k++ % 5])); break; } return l;
}
/** The market's carts that can be heard, with their hours: a hot plate, the bells of the ice cream man. */
const CART: Record<string, string> = { dogs: 'sizzle', ice: 'jingle' }; export interface Cart { x: number; z: number; play: string; from: number; to: number }
export async function carts(): Promise<Cart[]> { const l: Cart[] = []; if (!Object.keys(found).length) return l; try { const m = await json(new URL('market/market.json', document.baseURI)); for (const t of Object.values<any[]>(m.tiles)) for (const [k, x, z, , , , from, to] of t) { const play = CART[m.kinds[k]]; if (play) l.push({ x, z, play, from, to }); } } catch (e) { console.warn('sound: no carts from the market', e); } return l; }
/** Corners of the Tenderloin where people always stand and talk, until features/life says who stands where. */
const CORNERS = [['Turk Street', 'Hyde Street'], ['Golden Gate Avenue', 'Jones Street'], ['Ellis Street', 'Leavenworth Street'], ['Eddy Street', 'Taylor Street'], ['Turk Street', 'Leavenworth Street']];
export function corners(g: Graph) { const l: { x: number; z: number }[] = []; for (const [a, b] of CORNERS) { for (let n = 0; n < g.out.length; n++) { const e = g.out[n]; if (e.length < 2) continue; let p = 0, q = 0; for (const k of e) { const w = g.edges[k]; if (w.name === a) p = Math.max(p, w.wr); else if (w.name === b) q = Math.max(q, w.wr); } if (!p || !q) continue; l.push({ x: g.nx[n] + q + 2.2, z: g.nz[n] + p + 2.2 }); break; } } return l; }
