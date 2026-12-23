/** Doors with music, for the sound feature: no three.js in here. The list is written by pipeline/x_market.py, together with public/market/market.json. */
import list from './music.json';
export type Style = 'cumbia' | 'bolero' | 'norteno' | 'salsa' | 'oldies';
/** x, z: just outside the door, on the pavement. */
export interface MusicPlace { x: number; z: number; style: Style }
export const music = list as MusicPlace[];
