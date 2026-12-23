/** Where the city is being built today: no three.js in here, any feature or worker may import it. The list is written by pipeline/x_sites.py (docs/sites.md). */
import { json } from '../../core/net';
/** dig: cleared lot or pit; frame: skeleton going up; clad: full height, front half on; small: scaffold, skip or van in front of a house. */
export type Stage = 'dig' | 'frame' | 'clad' | 'small';
/** x, z: the middle of the site in world metres; size: half its width in metres; top: metres above the street that the work reaches; busy: 0..1, how much noise it makes in working hours (0: work has stopped). */
export interface Site { x: number; z: number; stage: Stage; size: number; top: number; busy: number }
/** Filled by load(); empty before. */ export const sites: Site[] = [];
let got: Promise<any> | undefined;
/** The whole file, for the feature itself: big and small sites and cranes. */
export const all = (): Promise<any> => got ??= json(new URL('sites/sites.json', document.baseURI)).then(d => { for (const [x, z, stage, size, top, busy] of d.places) sites.push({ x, z, stage: d.stages[stage], size, top, busy }); return d; });
/** The same array every time. */ export const load = (): Promise<Site[]> => all().then(() => sites);
/** Men and machines are at work (hour of the day, 0..24). */ export const working = (hour: number) => hour >= 7 && hour < 16.75;
