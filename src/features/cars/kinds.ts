/** The fleet: which bodies there are, how common they are at the kerb and in traffic, and the colours San Francisco drives in. No three.js in here: workers read it too. */
import sizes from './sizes.json';
export interface Kind { id: string; len: number; wide: number; high: number; front: number; rear: number; track: number; r: number; /** Share at the kerb, share in traffic. */ kerb: number; road: number; /** Which list of colours. */ coat: 'mixed' | 'old' | 'work' | 'own' | 'coach';
  /** Middles of the doors for passengers, metres ahead of the car's own middle, front door first; all on its right side (the kerb), at x = -wide / 2. [] = none that open. A stop is served well when doors[0] stands at the sign. */ doors: number[]; /** Height of the floor one steps up to, metres. */ floor: number }
const SHARE: Record<string, [number, number, Kind['coat']]> = { hatch: [12, 9, 'mixed'], hybrid: [18, 19, 'mixed'], electric: [9, 11, 'mixed'], cuv: [14, 13, 'mixed'], suv: [7, 8, 'mixed'], wagon: [3.4, 1.5, 'old'], pickup: [6.5, 6, 'mixed'], minivan: [7, 6, 'mixed'], van: [2.8, 5, 'work'], truck: [.5, 2.4, 'work'], taxi: [.4, 3.6, 'own'], sedan: [6.4, 4.5, 'old'], fit: [10, 8, 'mixed'], bus: [0, 0, 'own'], robo: [0, 0, 'own'], coach: [0, 0, 'coach'] };
const DOORS: Record<string, [number[], number]> = { bus: [[4.47, -1.74], .36], coach: [[5.46], .40], robo: [[-.68], .36] };
export const KINDS: Kind[] = sizes.map(s => ({ ...s, kerb: SHARE[s.id][0], road: SHARE[s.id][1], coat: SHARE[s.id][2], doors: DOORS[s.id]?.[0] ?? [], floor: DOORS[s.id]?.[1] ?? 0 }));
/** ROBO: taxi without a driver, COACH: tech shuttle; -1 while the body is not there. Both have share 0 in the lists above, so that no old seed changes: ask roboShare / roboKerb, and send coaches by hand. */
const which = (id: string) => KINDS.findIndex(k => k.id === id); export const BUS = which('bus'), TAXI = which('taxi'), ROBO = which('robo'), COACH = which('coach');
/** Lamp bit of ROBO beside those in paint.ts: the band of its dome shows the rider's letters. */
export const HAIL = 128;
/** Another lamp bit of ROBO: nobody sits in it. Some of these taxis carry a passenger on the back left; set this for one the player has called or rides in (HAIL hides the passenger too). */
export const EMPTY = 256;
/** Riding in ROBO, in the car's own axes (x to its left, y up, z ahead; the kerb side is -x). seat: eyes of the passenger at the back right; door: where one stands beside the rear right door [x, z]; hinge: its front edge [x, z]; swing: how far it opens, radians, at doors = 1. */
export const CAB = { seat: [-.33, 1.24, -.95] as const, door: [-1.52, -1.12] as const, hinge: [-.905, -.172] as const, swing: 1.134 };
/** For traffic: how many of the moving cars at this place are driverless taxis (0..1): one in twelve in the eastern half, fewer towards the ocean, none in the far south-west. Draw a number of its own for it, before or after onRoad(). */
export const roboShare = (x: number, z: number) => { const w = Math.min(1, Math.max(0, (x + 4200) / 4200)), s = Math.min(1, Math.max(0, (7200 - z) / 1600)); return (.02 + .064 * w * w) * s; };
/** The same for the kerb: about one parked car in 140 in the east. */
export const roboKerb = (x: number, z: number) => roboShare(x, z) * .085;
/** sRGB, share of metal flakes, weight in: mixed, old, work. After what is registered in California: seven in ten white, black, grey and silver. */
const COATS: [number, number, number, number][] = [[0xe9e9e4, 0, 20, 9], [0xdcdcd6, .25, 5, 4], [0x101113, .1, 13, 4], [0x1b1d20, .5, 6, 2], [0x55595d, .8, 9.5, 3], [0x3a3e43, .7, 7, 2], [0x7f8488, .85, 6, 4], [0xa9adb0, .95, 11, 9], [0xc3c5c4, .9, 4, 6],
  [0x1c3a66, .6, 4, 5], [0x2f5f94, .6, 3.2, 6], [0x6f8fa8, .5, 1.8, 8], [0x122238, .5, 2.4, 4], [0x8e1a1c, .45, 3.8, 8], [0xa8231f, .1, 2.2, 6], [0x4d1218, .5, 1.2, 7], [0x24493a, .5, 1.5, 7], [0x5c6b55, .1, 1.6, 4], [0xb9a988, .7, 1.8, 12], [0x6b5a45, .7, .9, 7], [0xc7672b, .4, .9, 2], [0xd9b23a, 0, .5, 3], [0x8fb7a8, .1, .3, 5], [0xd8d2be, 0, .5, 8]];
export const COLOURS = COATS.map(c => [c[0], c[1]] as const);
const run = (w: number[]) => { let s = 0; const t = w.reduce((a, b) => a + b, 0); return Float32Array.from(w, v => (s += v) / t); }, choose = (r: Float32Array, u: number) => { let k = 0; while (k < r.length - 1 && u > r[k]) k++; return k; };
const KERB = run(KINDS.map(k => k.kerb)), ROADS = run(KINDS.map(k => k.road)), MIXED = run(COATS.map(c => c[2])), OLD = run(COATS.map(c => c[3])), WORK = run(COATS.map((_, i) => i === 0 ? 74 : i === 1 ? 8 : [2, 7, 9, 13].includes(i) ? 4 : 0));
export const atKerb = (u: number) => choose(KERB, u), onRoad = (u: number) => choose(ROADS, u), colour = (kind: number, u: number) => { const c = KINDS[kind].coat; return c === 'own' ? 0 : c === 'coach' ? (u < .46 ? 0 : u < .74 ? 7 : u < .9 ? 4 : 5) : choose(c === 'mixed' ? MIXED : c === 'old' ? OLD : WORK, u); };
