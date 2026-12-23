/** Reads the packed files of pipeline/common.py: u32 JSON length, JSON {meta, arrays}, arrays.
 *  The production build (tools/squeeze.mjs) turns the numbers of an array into differences and sorts their bytes, which makes the files a third smaller; the array's entry then has a fourth number, and open() turns it back. Nothing is lost. */
import { get } from './net.ts'; // with .ts: tools/cars/drive.mjs reads this file without Vite
export type Arr = Uint8Array | Int8Array | Uint16Array | Int16Array | Uint32Array | Int32Array | Float32Array;
export interface Packed { meta: any; a: Record<string, any> }
const KIND: Record<string, any> = { uint8: Uint8Array, int8: Int8Array, uint16: Uint16Array, int16: Int16Array, uint32: Uint32Array, int32: Int32Array, float32: Float32Array };
/** f: bits 0-3 how many numbers back the difference counts from (0: none), bit 4: first all low bytes, then all higher ones. */
function open(raw: ArrayBuffer, at: number, t: string, n: number, f: number) {
  const K = KIND[t], S = K.BYTES_PER_ELEMENT as number, d = f & 15, b = new Uint8Array(raw, at, n * S), o: any = S === 1 ? new Uint8Array(n) : S === 2 ? new Uint16Array(n) : new Uint32Array(n);
  if (S === 1) o.set(b); else if (f & 16) { if (S === 2) for (let k = 0; k < n; k++) o[k] = b[k] | b[k + n] << 8; else for (let k = 0; k < n; k++) o[k] = b[k] | b[k + n] << 8 | b[k + 2 * n] << 16 | b[k + 3 * n] << 24; } else new Uint8Array(o.buffer).set(b);
  if (d) { if (S === 1) for (let k = d; k < n; k++) o[k] = o[k] + o[k - d]; else { for (let k = 0; k < Math.min(d, n); k++) o[k] = o[k] >>> 1 ^ -(o[k] & 1); for (let k = d; k < n; k++) { const z = o[k]; o[k] = (z >>> 1 ^ -(z & 1)) + o[k - d]; } } }
  return new K(o.buffer);
}
/** Fetches and unpacks here and now. */
export async function unpack(url: string): Promise<Packed> {
  const raw = await get(url, async r => {
    const raw = await r.arrayBuffer(), h = new Uint8Array(raw, 0, 2); if (h[0] !== 0x1f || h[1] !== 0x8b) return raw; // some servers have unpacked it already
    // not by way of a Blob: Chrome puts those on the disk when memory is short, and reading them back can fail. Within the tries: a file that came broken is asked for again
    const z = new DecompressionStream('gzip'), w = z.writable.getWriter(), out = new Response(z.readable).arrayBuffer(); return (await Promise.all([out, w.write(new Uint8Array(raw)).then(() => w.close())]))[0];   // a view, because Node takes no bare buffer; both are waited for, so that no mistake is lost
  });
  const n = new DataView(raw).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))), a: Record<string, any> = {};
  for (const [k, [t, off, count, how]] of Object.entries<any>(head.arrays)) a[k] = how ? open(raw, 4 + n + off, t, count, how) : new KIND[t](raw, 4 + n + off, count);
  return { meta: head.meta, a };
}
