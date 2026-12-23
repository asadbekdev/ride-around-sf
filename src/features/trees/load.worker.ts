/** Fetches and unpacks everything the trees need, off the page: pictures into layers, models into meshes, light models into one table. */
import { loadPacked } from '../../core/pack'; import { lean, pixels } from '../../core/image'; import { COLS, LAYERS, mesh, type Verts } from './grow';
export const TABLE_W = 1024;
export interface Loaded { models: any[]; /** Pixels of a layer: SIZE, half of it on a phone. */ size: number; cut: Float32Array; color: Uint8Array; normal: Uint8Array; near: Verts[]; table: Float32Array; tableH: number; stride: number }
self.onmessage = async (e: MessageEvent) => {
  try {
    lean.on = e.data.small; const base: string = e.data.base, [p, c, n, m] = await Promise.all([loadPacked(base + 'trees.bin'), pixels(base + 'color.webp'), pixels(base + 'normal.webp'), pixels(base + 'mask.webp')]);
    const SIZE = c.width / COLS, S2 = SIZE * SIZE, color = new Uint8Array(LAYERS * S2 * 4), normal = new Uint8Array(LAYERS * S2 * 2), C = new Uint32Array(c.data.buffer), M = new Uint32Array(m.data.buffer), N = new Uint32Array(n.data.buffer), O = new Uint32Array(color.buffer), Q = new Uint16Array(normal.buffer);
    for (let l = 0; l < LAYERS; l++) { const x0 = l % COLS * SIZE, y0 = (l / COLS | 0) * SIZE; for (let y = 0; y < SIZE; y++) { let s = (y0 + y) * c.width + x0, o = l * S2 + y * SIZE; for (let x = 0; x < SIZE; x++, s++, o++) { O[o] = C[s] & 0xffffff | (M[s] & 255) << 24; Q[o] = N[s] & 0xffff; } } }
    const near: Verts[] = [], light: Verts[] = []; for (let k = 0; k < p.meta.models.length; k++) { near.push(mesh(p, k, 0)); light.push(mesh(p, k, 1, true)); }
    // light trees: four numbers three times for every corner; all trees take the same room, the rest stays zero and draws nothing
    const stride = Math.max(...light.map(v => v.n)), tableH = Math.ceil(stride * light.length * 3 / TABLE_W), table = new Float32Array(TABLE_W * tableH * 4);
    light.forEach((v, k) => { for (let i = 0; i < v.n; i++) { const o = (k * stride + i) * 12; table[o] = v.pos[i * 3]; table[o + 1] = v.pos[i * 3 + 1]; table[o + 2] = v.pos[i * 3 + 2]; table[o + 3] = v.misc[i * 4] / 255; table[o + 4] = v.nor[i * 4] / 127; table[o + 5] = v.nor[i * 4 + 1] / 127; table[o + 6] = v.nor[i * 4 + 2] / 127; table[o + 7] = v.misc[i * 4 + 3]; table[o + 8] = v.uv[i * 2]; table[o + 9] = v.uv[i * 2 + 1]; table[o + 10] = v.misc[i * 4 + 1] / 255; table[o + 11] = v.misc[i * 4 + 2] / 255; } });
    const out: Loaded = { size: SIZE, models: p.meta.models, cut: new Float32Array(p.meta.cut.flat()), color, normal, near, table, tableH, stride }; const move: any[] = [color.buffer, normal.buffer, table.buffer]; for (const v of near) move.push(v.pos.buffer, v.nor.buffer, v.uv.buffer, v.misc.buffer, v.index.buffer);
    (self as any).postMessage({ ok: out }, move);
  } catch (x: any) { (self as any).postMessage({ error: String(x?.stack ?? x) }); }
};
