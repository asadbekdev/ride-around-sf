/** What the player has set (the pause, "Settings": features/journey/settings.ts shows it). Whoever needs a value reads it here each time; `ctx.on('set', name)` tells that one has changed. Kept on the device, and only what is not as usual. See docs/settings.md. */
import type { Quality } from './tiers';
export const USUAL = {
  /** '' = the governor picks. */ quality: '' as Quality | '', /** Pixels across, as a share of the screen's own; 0 = as the quality has it. Only with a quality picked by hand. */ sharp: 0, /** '' = as the quality has them. */ shadows: '' as Quality | '', /** How many, against the usual number. */ people: 1, traffic: 1, /** Degrees from the lower to the upper edge. */ fov: 68, fps: false,
  volume: .8, city: 1, rider: 1,
  /** How far the view turns for the same move of the mouse or the finger. */ look: 1, flip: false, /** Keys that do another one's work: the key pressed -> the one the game knows it by, '' none. */ keys: {} as Record<string, string>,
  units: 'mi' as 'mi' | 'km', /** The day goes by. */ day: true, /** Riding, seen from behind. */ behind: false, /** Bobbing, leaning, jolts of the camera. */ sway: !matchMedia('(prefers-reduced-motion: reduce)').matches, hints: true, stories: true, /** Dial, street, speed. */ hud: true
};
export type Settings = typeof USUAL; export type Name = keyof Settings;
const DRAWER = 'ridearoundsf-settings', /** /routes asks for it here too. */ UNITS = 'routes-units', copy = (v: any) => typeof v === 'object' ? { ...v } : v;
const read = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } }, list = (s: string | null) => { try { return JSON.parse(s ?? '{}') ?? {}; } catch { return {}; } };
export const settings: Settings = (() => {
  const s: any = { ...USUAL, keys: {} }, had = list(read('ridearoundsf')), mine = { quality: had.quality, volume: had.volume, ...list(read(DRAWER)) }; for (const k in USUAL) if (typeof mine[k] === typeof (USUAL as any)[k] && mine[k] !== null) s[k] = copy(mine[k]); if (!['', 'low', 'mid', 'high'].includes(s.quality)) s.quality = ''; if (!['', 'low', 'mid', 'high'].includes(s.shadows)) s.shadows = ''; s.fov = Math.min(95, Math.max(50, s.fov)); s.units = read(UNITS) === 'km' ? 'km' : 'mi'; return s;
})();
export const usual = (k: Name) => JSON.stringify(settings[k]) === JSON.stringify(USUAL[k]);
/** Changes one and keeps it. Telling the others is the caller's work. */
export function put<K extends Name>(k: K, v: Settings[K]) {
  settings[k] = copy(v); const l: any = {}; for (const n in USUAL) if (n !== 'units' && !usual(n as Name)) l[n] = (settings as any)[n];
  try { localStorage.setItem(DRAWER, JSON.stringify(l)); if (k === 'units') localStorage.setItem(UNITS, settings.units); /* these two lay there before; the title's sound still asks for the volume */ if (k === 'volume' || k === 'quality') { const o = list(read('ridearoundsf')); o[k] = settings[k] === '' ? undefined : settings[k]; localStorage.setItem('ridearoundsf', JSON.stringify(o)); } } catch { /* private windows */ }
}
export const metric = () => settings.units === 'km';
