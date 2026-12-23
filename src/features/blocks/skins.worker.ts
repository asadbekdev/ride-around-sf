/** Unpacks the wall textures: each file is one grey sheet of four pictures (brightness, height, normal x, normal y), which become the four channels of one layer. */
import { lean, pixels } from '../../core/image';
self.onmessage = async (e: MessageEvent) => {
  const { urls, size: n, small } = e.data as { urls: string[]; size: number; small: boolean }; lean.on = small; const out = new Uint8Array(n * n * 4 * urls.length);
  await Promise.all(urls.map(async (u, l) => {
    const p = (await pixels(u, n * 2, n * 2)).data, o = l * n * n * 4; for (let r = 0; r < n; r++) for (let q = 0; q < n; q++) { const k = o + (r * n + q) * 4, a = (r * n * 2 + q) * 4, d = ((r + n) * n * 2 + q) * 4; out[k] = p[a]; out[k + 1] = p[a + n * 4]; out[k + 2] = p[d]; out[k + 3] = p[d + n * 4]; }
  }));
  (self as any).postMessage(out, [out.buffer]);
};
