import { settings } from './settings';
/** The three pictures (`ctx.quality`): what each of them draws, all in one place. Features read their numbers here and again whenever 'quality' is told, so that a step up or down needs no new page. See docs/quality.md. */
export type Quality = 'low' | 'mid' | 'high';
/** What the player or the address has asked for, '' for automatic. Set once in main.ts, before any feature loads; the address itself no longer says it. */
export const picked = { q: '' };
export interface Tier {
  /** Pixels across, as a share of a sharp picture (governor.ts goes lower still when it must). */ sharp: number; /** Smallest share the governor may go to before it takes the next tier. */ least: number;
  /** Small screens (phones) keep more of their pixels, up to so many in all. */ pixels: number;
  /** Metres: streets with everything, streets with less. */ radius: { near: number; mid: number };
  /** Metres up to which houses have their ornaments. */ houses: number; /** Metres (for a tree 9 m high) of whole trees, light trees, tree shadows; bands in which they change. */ trees: { near: number; nearBand: number; light: number; lightBand: number; shadow: number };
  /** Grass blades and leaves on the ground around the rider. */ under: boolean; /** Metres at which one model of a car gives way to the next; metres of their shadows; moving cars. */ cars: number[]; carShade: number; traffic: number;
  /** Most people in the streets, metres of the fine and of the middling figure. */ people: number; near: number; middling: number; /** Reach of poles, bins, signs. */ things: number; /** Metres within which shop fronts throw shadows. */ shops: number;
  /** Shadows: pixels of each square, half its side in metres, share of that by which it lies ahead, frames between two drawings, looks at the map for one pixel (9 or 4). */ shade: { size: number; half: number[]; ahead: number[]; each: number[]; taps: number };
  /** Steps through Karl the fog. */ fog: number; /** Darkening in corners, glow. */ ao: boolean; bloom: boolean; /** Parked scooters: metres. */ parked: number; /** Share of the far trees. */ far: number; /** The hills beyond the tiles: a square is cut in four when nearer than so many times half its side; all lines of its grid (1) or every other (2). */ hills: [number, 1 | 2]; /** Share of the distances at which landmarks change their model. */ marks: number; /** Trees: draw their shapes first, so that no leaf is painted that others hide (pays when there are many pixels). */ twice: boolean; /** Metres of people's shadows; metres to which piers and railings of ramps and bridges are drawn. */ peopleShade: number; piers: number; /** One rides the plain model of the parked scooters. */ plain: boolean; /** Single things that would be fewer pixels across than this are left out (unseen.ts). */ speck: number; /** Metres to which the lamp posts along the freeways are drawn (their light shows from any distance). */ masts: number;
}
export const TIERS: Record<Quality, Tier> = {
  high: { sharp: 1, least: .7, pixels: 1, radius: { near: 330, mid: 1150 }, houses: 150, trees: { near: 27, nearBand: 5, light: 88, lightBand: 12, shadow: 48 }, under: true, cars: [21, 78, 250, 900], carShade: 105, traffic: 64, people: 120, near: 13, middling: 46, things: 1, shops: 120,
    shade: { size: 2048, half: [11, 42, 145, 430], ahead: [.62, .6, .5, .1], each: [1, 2, 6, 24], taps: 9 }, fog: 7, ao: true, bloom: true, parked: 420, far: 1, hills: [5, 1], marks: 1, twice: true, peopleShade: 60, piers: 1e9, plain: false, speck: 0, masts: 1e9 },
  mid: { sharp: .77, least: .58, pixels: .75e6, radius: { near: 260, mid: 900 }, houses: 85, trees: { near: 15, nearBand: 4, light: 40, lightBand: 8, shadow: 26 }, under: true, cars: [15, 48, 170, 600], carShade: 70, traffic: 50, people: 90, near: 8, middling: 28, things: .8, shops: 50,
    shade: { size: 1536, half: [15, 75, 330], ahead: [.62, .55, .1], each: [1, 3, 14], taps: 4 }, fog: 6, ao: false, bloom: true, parked: 280, far: .6, hills: [5, 2], marks: .7, twice: true, peopleShade: 40, piers: 2600, plain: false, speck: 0, masts: 1e9 },
  low: { sharp: .62, least: .45, pixels: .5e6, radius: { near: 60, mid: 600 }, houses: 42, trees: { near: 9, nearBand: 3, light: 21, lightBand: 5, shadow: 12 }, under: false, cars: [13, 42, 120, 380], carShade: 40, traffic: 36, people: 60, near: 5, middling: 20, things: .55, shops: 0,
    shade: { size: 1024, half: [20, 150], ahead: [.6, .3], each: [1, 10], taps: 4 }, fog: 4, ao: false, bloom: false, parked: 130, far: .3, hills: [4, 2], marks: .4, twice: false, peopleShade: 18, piers: 1300, plain: true, speck: 5, masts: 1000 }
};
/** `low` with less of everything that fills the graphics card's memory: for a machine whose card gave up although it was on `low` already. Before, it came back with the same picture and could fail again on the same spot. The card's failure is remembered for two weeks (`?spare` tries it). */
const NOTE = 'ridearoundsf-spare', KEEP = 14 * 864e5; export const spare = { on: false };
export function weak() { try { localStorage.setItem(NOTE, String(Date.now())); } catch { /* private windows */ } }
export function sparing(params: URLSearchParams) {
  let at = 0; try { at = Number(localStorage.getItem(NOTE)) || 0; } catch { /* private windows */ } if (!params.has('spare') && !(Date.now() - at < KEEP)) return; const l = TIERS.low; spare.on = true;
  Object.assign(l, { pixels: .36e6, sharp: .55, radius: { near: 50, mid: 400 }, houses: 30, carShade: 25, traffic: 20, people: 28, near: 3, middling: 13, things: .4, shade: { ...l.shade, size: 768 }, fog: 3, parked: 80, far: .2, marks: .3, peopleShade: 10, piers: 900, speck: 7, masts: 600 } satisfies Partial<Tier>);
}
/** What each picture has by itself; what the player has set by hand (core/settings.ts) goes over all three. Call it when one of those changes, then tell 'quality'. */ export const BARE = {} as Record<Quality, Tier>;
export function suit() { const all = Object.keys(TIERS) as Quality[], s = settings; for (const q of all) BARE[q] ??= { ...TIERS[q] }; for (const q of all) { const b = BARE[q]; Object.assign(TIERS[q], { people: Math.round(b.people * s.people), traffic: Math.round(b.traffic * s.traffic), shade: s.shadows ? BARE[s.shadows].shade : b.shade }); } }
export const tier = (c: { quality: Quality }) => TIERS[c.quality];
