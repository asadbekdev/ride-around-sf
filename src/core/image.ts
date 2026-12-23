/** Unpacks pictures and gives everything back at once. Safari keeps the memory of a canvas or an ImageBitmap until some later clean-up, and an iPhone closes the page before that comes. No three.js in here: workers use it too. */
import SMALL from './small.json'; import { get } from './net';
const has = new Set<string>(SMALL);
/** A phone on the light picture: it gets small copies of all large pictures (`x.s.webp`, made by tools/small.py), so that they never lie in its memory at full size. main.ts sets it before anything loads; a worker has to be told. */
export const lean = { on: false };
/** The copy that suits this machine. */
export const suited = (url: string) => { const m = lean.on && /([^/]+\/[^/]+)\.webp$/.exec(url); return m && has.has(m[1]) ? url.slice(0, -5) + '.s.webp' : url; };
/** Whoever takes a bitmap closes it (core/shed.ts does so for textures). */
export async function bitmap(url: string, o: ImageBitmapOptions = {}): Promise<ImageBitmap> {
  const open = async (how?: RequestInit) => createImageBitmap(await get(suited(url), r => r.blob(), how), { colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...o }); try { return await open(); } catch (e) { if (!(e instanceof DOMException)) throw e; return open({ cache: 'reload' }); } // came, but cannot be unpacked: once more from the server
}
/** The bare numbers of a picture, on wish drawn at another size. */
export async function pixels(url: string, w = 0, h = 0): Promise<ImageData> {
  const b = await bitmap(url), W = w || b.width, H = h || b.height, c = new OffscreenCanvas(W, H), x = c.getContext('2d', { willReadFrequently: true })!; x.drawImage(b, 0, 0, W, H); b.close(); const d = x.getImageData(0, 0, W, H); c.width = c.height = 1; return d;
}
