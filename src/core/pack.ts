/** Packed files (see unpack.ts). In a worker they are unpacked right there, for the page a worker does it. */
import { unpack, type Packed } from './unpack'; import { hire } from './net'; export type { Arr, Packed } from './unpack';
let hand: Worker | undefined, ids = 0; const waiting = new Map<number, [(m: Packed) => void, (e: Error) => void]>();
export function loadPacked(url: string): Promise<Packed> {
  if (typeof document === 'undefined') return unpack(url);
  if (!hand) { hand = hire(() => new Worker(new URL('./pack.worker.ts', import.meta.url), { type: 'module' })); hand.onmessage = ({ data: { id, m, error } }) => { const [ok, no] = waiting.get(id)!; waiting.delete(id); m ? ok(m) : no(new Error(error)); }; hand.onerror = e => { for (const [, no] of waiting.values()) no(new Error(`unpacking: ${e.message}`)); waiting.clear(); }; }
  return new Promise((ok, no) => { waiting.set(++ids, [ok, no]); hand!.postMessage({ id: ids, url: new URL(url, document.baseURI).href }); });
}
