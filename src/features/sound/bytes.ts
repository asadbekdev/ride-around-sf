import { bytes as load } from '../../core/net';
/** The bytes of a recording. The flight in (journey/air.ts) and the street afterwards want some of the same files: the flight keeps a copy, the street takes it, so nothing is fetched twice. */
const kept = new Map<string, Promise<ArrayBuffer>>();
/** For the flight: unpacking empties a buffer, so it gets a copy of its own. */
export function keep(url: string) { const p = load(url, { priority: 'low' } as RequestInit); kept.set(url, p); return p.then(b => b.slice(0)); }
/** For the street: what the flight has fetched, or else from the server. */
export function take(url: string) { const p = kept.get(url); kept.delete(url); return p ? p.catch(() => load(url)) : load(url); }
