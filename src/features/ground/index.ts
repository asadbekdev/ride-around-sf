/** The ground: skin, paint, kerbs, ramps (build.ts in a worker), one material (shader.ts), grass and litter near the rider (near.ts). */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { geometry } from '../../core/mesh'; import { groundMaterial } from './shader'; import { HIGH, WIDE } from './marks'; import { Near } from './near'; import { picked, tier } from '../../core/tiers'; import { lean, pixels as unpacked } from '../../core/image'; import { uniform } from '../../core/uniform';
const LAYERS = /Mobi|Android|iPhone|iPad/.test(navigator.userAgent) && !/mid|high/.test(picked.q) ? 64 : 128, /* rooms for tiles: a phone on `low` has 40 at most */ SIZE = WIDE * HIGH * 4, COLOURS = 9, base = () => new URL('ground/', document.baseURI).href;
const data = new THREE.DataArrayTexture(new Uint32Array(SIZE * LAYERS), WIDE, HIGH, LAYERS); data.format = THREE.RGBAIntegerFormat; data.type = THREE.UnsignedIntType; data.minFilter = data.magFilter = THREE.NearestFilter; data.needsUpdate = true; data.userData.sparse = true;
const free: number[] = []; for (let k = LAYERS - 1; k > 0; k--) free.push(k);       // layer 0 stays empty: for tiles that find no room
const pixels = async (name: string, w = 0, h = 0) => (await unpacked(base() + name, w, h)).data;
const tuned = <X extends THREE.Texture>(t: X, sharp = 8) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = sharp; t.needsUpdate = true; return t; };
/** One channel of a picture as a texture. */
const grey = (d: Uint8ClampedArray, w: number, h: number, sharp: number) => { const o = new Uint8Array(w * h); for (let k = 0; k < o.length; k++) o[k] = d[k * 4]; const t = new THREE.DataTexture(o, w, h, THREE.RedFormat); return tuned(t, sharp); };
/** Four grey pictures in a square -> one texture, so that one look brings all four. */
const four = (d: Uint8ClampedArray) => { const S = Math.sqrt(d.length) / 4, o = new Uint8Array(S * S * 4); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const k = (y * S + x) * 4, p = (y * 2 * S + x) * 4; o[k] = d[p]; o[k + 1] = d[p + S * 4]; o[k + 2] = d[p + S * 2 * S * 4]; o[k + 3] = d[p + (S * 2 * S + S) * 4]; } return tuned(new THREE.DataTexture(o, S, S, THREE.RGBAFormat), 4); };
/** Tiling noise, four kinds: broad, middling, broad again, fine. */
function noise() {
  const S = 256, out = new Uint8Array(S * S * 4); let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let c = 0; c < 4; c++) { const sum = new Float32Array(S * S); let lo = 9, hi = -9; for (let f = [4, 6, 5, 16][c], a = 1; f <= 128; f *= 2, a *= .55) { const g = Float32Array.from({ length: f * f }, rnd); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const u = x / S * f, v = y / S * f, i = u | 0, j = v | 0, s = u - i, t = v - j, p = s * s * (3 - 2 * s), q = t * t * (3 - 2 * t), I = (i + 1) % f, J = (j + 1) % f; sum[y * S + x] += a * ((g[j * f + i] * (1 - p) + g[j * f + I] * p) * (1 - q) + (g[J * f + i] * (1 - p) + g[J * f + I] * p) * q); } }
    for (const v of sum) { lo = Math.min(lo, v); hi = Math.max(hi, v); } for (let k = 0; k < sum.length; k++) out[k * 4 + c] = (sum[k] - lo) / (hi - lo) * 255; }
  return tuned(new THREE.DataTexture(out, S, S, THREE.RGBAFormat), 2);
}
let mat: THREE.MeshStandardNodeMaterial, near: Near | undefined;
export const feature: Feature & { stats: { full: number; lists: number } } = {
  name: 'ground', stats: { full: 0, lists: 0 },       // most records in one cell (96 fit) and in one tile (11264 fit) so far
  async init(ctx: Ctx) {
    const C = lean.on ? 256 : ctx.quality === 'low' ? 512 : 1024, H = C / 2, colour = new Uint8Array(C * C * 4 * COLOURS), bumps = new Uint8Array(H * H * 4 * COLOURS), sharp = ctx.quality === 'low' ? 2 : 8;
    const all = Array.from({ length: COLOURS }, async (_, k) => { const [c, n] = await Promise.all([pixels(`l${k}.webp`, C, C), pixels(`n${k}.webp`, H * 3, H)]); colour.set(c, C * C * 4 * k); let o = H * H * 4 * k; for (let y = 0; y < H; y++) for (let x = 0; x < H; x++) { const p = (y * H * 3 + x) * 4; bumps[o++] = n[p]; bumps[o++] = n[p + H * 4]; bumps[o++] = n[p + H * 8]; bumps[o++] = 255; } });
    const [marks, wear] = await Promise.all([pixels('marks.webp'), pixels('wear.webp'), ...all]) as Uint8ClampedArray[];
    const hum = noise(), ct = new THREE.DataArrayTexture(colour, C, C, COLOURS); ct.colorSpace = THREE.SRGBColorSpace; const wide = Math.sqrt(marks.length / 2), mt = grey(marks, wide, wide / 2, 4); mt.wrapS = mt.wrapT = THREE.ClampToEdgeWrapping;
    mat = groundMaterial({ colour: tuned(ct, sharp), bumps: tuned(new THREE.DataArrayTexture(bumps, H, H, COLOURS), sharp), marks: mt, wear: four(wear), noise: hum, data }); if (ctx.quality !== 'low') ctx.scene.add((near = new Near(hum, ctx)).group);
  },
  frame(_, ctx) { if (!near) return; near.group.visible = tier(ctx).under; if (near.group.visible) near.frame(ctx); },
  tile(t) {
    const b = t.built.ground; if (!b || !mat) return; t.data.ramps = b.ramps; (t.data as any).kinds = b.kinds;      // the scooter rolls down them too; trees ask what kind of green it is
    const layer = free.pop() ?? 0, stats = feature.stats,  c = b.ground.attrs.cls.array as Uint8Array; for (let k = 3; k < c.length; k += 4) c[k] = layer; stats.full = Math.max(stats.full, b.ground.full); stats.lists = Math.max(stats.lists, b.ground.lists);
    if (layer) { (data.image.data as unknown as Uint32Array).set(b.data, layer * SIZE); data.addLayerUpdate(layer); data.needsUpdate = true; }
    const g = geometry(b.ground, t) /* gas stations and litter look at it, some of them late */, m = new THREE.Mesh(g, mat); m.position.set(t.data.x0, 0, t.data.z0); m.receiveShadow = true; m.matrixAutoUpdate = false; m.updateMatrix(); const key = `${t.i}_${t.j}`; const mine = { data: t.data, litter: b.litter, kinds: b.kinds }; if (t.lod === 0) near?.tiles.set(key, mine); else near?.tiles.delete(key); if (near) near.stale = true;
    return { object: m, dispose() { const n = near; if (n && n.tiles.get(key) === mine) n.tiles.delete(key); g.dispose(); if (layer) free.push(layer); } };
  },
};
