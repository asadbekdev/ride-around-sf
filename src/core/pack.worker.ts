/** Fetches and unpacks files for the page, so that the page does not stand still meanwhile. */
import { unpack } from './unpack';
self.onmessage = async (e: MessageEvent) => { const { id, url } = e.data; try { const m = await unpack(url), own = new Set<ArrayBuffer>(); for (const v of Object.values(m.a)) own.add(v.buffer); (self as any).postMessage({ id, m }, [...own]); } catch (x: any) { (self as any).postMessage({ id, error: String(x?.message ?? x) }); } };
