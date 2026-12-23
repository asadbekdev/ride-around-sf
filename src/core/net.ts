/** Everything the game asks the server for. A line that drops, or a server that does not answer for a moment (22 Dec: a phone got 504 three times within one second and stood before a broken start), must not leave a hole in the city or end the start: it is asked for again for about ten seconds, each time a little later. No three.js in here: workers use it too. */
const WAIT = [300, 700, 1500, 3000, 5000], again = (n: number) => new Promise<void>(ok => setTimeout(ok, WAIT[n] * (.8 + Math.random() * .4)));
/** What will not change by asking again: the file is not there, or not for us. */
const lasting = (status: number) => status < 500 && ![408, 425, 429].includes(status);
/** Fetches and reads. `read` runs within the tries too, because a line can also drop in the middle of a file. */
export async function get<X>(url: string | URL, read: (r: Response) => Promise<X>, how: RequestInit = {}): Promise<X> {
  for (let n = 0; ; n++) { let over = n >= WAIT.length; try { const r = await fetch(url, n ? { ...how, cache: 'reload' } : how); if (!r.ok) { over ||= lasting(r.status); throw new Error(`${url}: ${r.status}`); } return await read(r); } catch (e) { if (over) throw e; await again(n); } }
}
export const json = (url: string | URL): Promise<any> => get(url, r => r.json());
export const bytes = (url: string | URL, how?: RequestInit): Promise<ArrayBuffer> => get(url, r => r.arrayBuffer(), how);
/** A piece of the game's code (`import()`): asked for again in the same way. */
export async function code<X>(load: () => Promise<X>): Promise<X> { for (let n = 0; ; n++) try { return await load(); } catch (e) { if (n >= WAIT.length || !(e instanceof TypeError)) throw e; await again(n); } }
/** A worker. If its code does not come, it is asked for again and told everything once more that it was told; the browser reports that with a bare event, while a mistake in the code comes with a message and is passed on. Until the first answer, what is sent is copied and not handed over, so that it is still here for a second try. */
export function hire(make: () => Worker): Worker {
  const sent: any[] = []; let w: Worker, n = 0, up = false, gone = false; const me: any = { onmessage: null, onerror: null, postMessage(m: any, move?: Transferable[]) { if (up) return w.postMessage(m, move ?? []); sent.push(m); w.postMessage(m); }, terminate() { gone = true; w.terminate(); sent.length = 0; } };
  const start = () => { w = make(); w.onmessage = e => { up = true; sent.length = 0; me.onmessage?.(e); }; w.onerror = e => { if (up || e.message !== undefined || n >= WAIT.length) return me.onerror?.(e); w.terminate(); void again(n++).then(() => { if (gone) return; start(); for (const m of sent) w.postMessage(m); }); }; };
  start(); return me as Worker;
}
