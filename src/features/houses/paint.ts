/** Paint schemes, sRGB: body, trim, accent, sash. The first ones are the quiet ones; bold streets (Haight, Castro, Mission, Alamo Square) use the whole list. */
const S = (t: string) => t.trim().split('\n').map(l => l.trim().split(/\s+/).map(h => { const v = parseInt(h, 16); return [v >> 16, v >> 8 & 255, v & 255] as [number, number, number]; }));
export const VICTORIAN = S(`
d8d0be f0ece0 8d9891 3f4a4e
c6cccb f0eee7 60737f 333e48
e4dac2 f6f2e6 ab8b5a 54382e
e6e1d3 f2f0ea a29c8f 35403c
b6c0ad ece8dc 6d7b5f 4b342e
a9b5bf efede5 50667a 6b3632
cfc8ba efeade 77705f 453b34
d6c2b0 f2ecdf 96614c 403c3a
dfe0dc f3f2ee 8a979e 2f3a45
d5dacb f4f2e8 7e967f 3b5146
ded3a8 f6f2e2 87956d 4b5542
c3b59c efe9da 6b5a45 3d3029
e0c9c2 f5efe7 a0757b 573d44
bcb8b0 ebe8e0 5b5a58 2c2e30
8da0a9 eae8e0 bb9d63 2f3b46
70858f eee9dd bf9b5c 713029
7c8a72 ebe4cf 9c593f 3a2f29
bd8d74 f0e6d6 6a4d42 33424a
cfae70 f3ecd9 855936 3d493d
8f717b ece4dc c4a36c 3b2d35
627087 e6e3d9 b0894f 22282f
535c60 d9d5ca a9553d 202526
a87665 ecdfcd 526258 2e2b29
7f6c5b e5dac5 ab8551 302b27
5f7a72 e8e3d2 c08a55 2b2f2f
95594e eadccb 3f5560 2b2523
c9a0a0 f3ebe4 6d4f5e 3a3036
4c6b86 e9e6dc cf9c4c 1f2a35`);
export const STUCCO = S(`
e4dcc6 f1ede1 b99f79 4a4a48
e9e6dd f3f1eb a9a294 3c4346
dfc3b5 f2eadf a97e6b 5b4a44
d6b69c efe5d6 96684d 4d4640
c3d2c1 eeefe4 7c9680 3f4d46
bfcdd5 eff0ec 748b9a 38454f
e6d8a4 f3eeda a8935a 4f4a39
e4c8a8 f2ead9 ab7c55 544339
d1c2a7 ece6d6 8e7b5c 47403a
c8c7c1 ecebe5 7f7e79 393c3e
ccc4cf efecec 85788c 453f4a
abc1cb ecefec 5f7c8b 34424c
b5c0a5 ebeade 72805f 414a3b
c4b092 eae2d0 7f684c 443a30
e9d6cb f3eee6 b58d7b 5a4a45
d8d9cb efefe5 929781 454b43
c8a18c eddfcf 7e4c3a 41332d
b0c7c0 ecefe8 6a8a82 374744`);
export const BOX = S(`
dbd7cb e9e6dd 8d7a62 a9acab
cec2aa e4ddcb 7c5f45 a9acab
bda88a ddd2bd 654a37 5c4b3d
b9bfb0 e2e3d8 6f7d63 a9acab
b7c3c8 e4e7e5 5f7884 a9acab
b9b8b1 dedcd5 57575a a9acab
938070 d6cbbb 54443a 54483f
c0a26c e2d7b9 735433 5c4b3d
d3b8a8 e9ded2 86594b a9acab
e2dfd6 eceae3 4f6d78 d4d5d2
cfd0c6 e6e6de 9a6a43 54483f`);
export const MODERN = S(`
dcdbd5 c9c8c2 a37c52 2d3033
b4b5b2 d9d8d3 9c6c42 2a2c2f
8a8d8e c6c6c2 b1743f 26282a
4b4f52 9a9b99 b0804f 1f2123
a59d91 d5d0c6 6b4b35 2f2d2b
e2e0d8 6d7276 84583a 303437
67777f cfd2d1 b98b55 24292c
8a6152 c9c4ba 4d4f50 2b2928
7d8370 cccbc0 a37c52 2c2e2b`);
/** Doors of any age. */
export const DOORS = S(`
4a2f25 5d2a27 2f3f3a 2b3a4c
6d4a32 3a2c26 7c2e2a 22282c
31504c 8a5f3a 44352d 283a56`).flat();
export const GARAGES = S(`
e6e2d6 d8d4c8 cfc8b8 b6a88f
8b6a4c 6b4a36 9aa09e e9e7e0`).flat();
/** Seen from the air: tar and felt, gravel, silver and white coats, now and then brown or red. */
export const ROOFS = S(`
3e3d3c 4b4947 5a5855 67635d
736d65 7f776c 8b8578 988f80
a39f97 b4b1aa cbc9c3 dddbd5
8d959a 6b5546 7d5343 5f6a68`).flat();
/** Colour for a vertex: brightness and warmth nudged. */
export const paint = (c: [number, number, number], s = 1, w = 0) => { const q = (v: number) => v < 8 ? 8 : v > 238 ? 238 : v | 0; return q(c[0] * s + w) | q(c[1] * s) << 8 | q(c[2] * s - w) << 16 | 255 << 24; };
export const dim = (p: number, s: number) => ((p & 255) * s | 0) | ((p >> 8 & 255) * s | 0) << 8 | ((p >> 16 & 255) * s | 0) << 16 | 255 << 24;
export const blend = (a: number, b: number, k: number) => ((a & 255) * (1 - k) + (b & 255) * k | 0) | ((a >> 8 & 255) * (1 - k) + (b >> 8 & 255) * k | 0) << 8 | ((a >> 16 & 255) * (1 - k) + (b >> 16 & 255) * k | 0) << 16 | 255 << 24;
/** building:colour from the map: #rrggbb or one of the few names that turn up. */
export function named(s?: string): [number, number, number] | null { if (!s) return null; const m = /^#?([0-9a-f]{6})$/i.exec(s); if (m) { const v = parseInt(m[1], 16), c: [number, number, number] = [v >> 16, v >> 8 & 255, v & 255], hi = Math.max(...c), lo = Math.min(...c), g = (c[0] + c[1] + c[2]) / 3, k = Math.min(1, .3 / ((hi - lo) / (hi || 1) || 1)); return c.map(q => Math.min(228, Math.max(48, g + (q - g) * k))) as [number, number, number]; } const n: Record<string, [number, number, number]> = { white: [226, 224, 217], beige: [212, 200, 174], tan: [196, 175, 142], yellow: [222, 204, 146], brown: [126, 102, 82], grey: [160, 160, 157], gray: [160, 160, 157], blue: [120, 142, 162], green: [140, 158, 132], red: [150, 82, 70], pink: [214, 176, 168], orange: [204, 146, 106], brick: [150, 90, 72], cream: [226, 216, 192] }; return n[s.toLowerCase()] ?? null; }
