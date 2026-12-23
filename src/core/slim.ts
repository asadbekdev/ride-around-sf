/** For machines with little memory (a page that began on `low`): once a picture has been given to the card and nobody has touched it for a while, its largest size is thrown away and the next smaller one takes its place. That is three quarters of its bytes, and `low` draws so few pixels that it is hardly missed.
 *  Pictures that are written to again get their full size back and keep it. */
import type { Ctx } from './types';
/** Bytes from which it is worth it; ms a picture must have been left alone; ms after which nothing drawn still uses the old one. */
const LEAST = 1.3e6, QUIET = 1200, GONE = 1500, DEEP: Record<string, number> = { r8unorm: 1, rg8unorm: 2, 'rgba8unorm': 4, 'rgba8unorm-srgb': 4 };
export class Slim {
  /** Bytes saved. */ saved = 0; private wait = new Map<any, number>(); private gone: { t: any; at: number }[] = []; private off = new WeakMap<object, any>(); private r: any; private b: any;
  constructor(ctx: Ctx) {
    this.r = ctx.renderer; const b = this.b = this.r.backend; if (!b?.generateMipmaps || !this.r._textures) return; const mips = b.generateMipmaps, update = b.updateTexture;
    b.generateMipmaps = (t: any, ...q: any[]) => { mips.call(b, t, ...q); if (!t.isRenderTargetTexture && !t.isStorageTexture && !t.isFramebufferTexture && !t.isCubeTexture && !t.userData?.whole) this.wait.set(t, performance.now()); };
    b.updateTexture = (t: any, ...q: any[]) => { if (t.closed) return; if (this.off.has(t) && !t.shed) this.back(t); return update.call(b, t, ...q); };
  }
  /** Call once a frame, before anything is drawn: at most two pictures at a time. */
  tidy() {
    const now = performance.now(); while (this.gone.length && now - this.gone[0].at > GONE) { const { t } = this.gone.shift()!; if (this.b.isWebGPUBackend) t.destroy(); else this.b.gl.deleteTexture(t); }
    let n = 2; for (const [t, at] of this.wait) { if (now - at < QUIET) continue; this.wait.delete(t); try { if (this.half(t) && !--n) return; } catch (e) { console.warn('slim:', e); } }
  }
  private half(t: any) {
    const { b, r } = this, d = b.get(t), i = t.image ?? {}, w = i.width | 0, h = i.height | 0, n = i.depth ?? 1; if (Math.min(w, h) < 256 || t.layerUpdates?.size) return false; if (b.isWebGPUBackend) {
      const old = d.texture as GPUTexture, deep = DEEP[old?.format]; if (!deep || old.mipLevelCount < 4 || old.width !== w || w * h * n * deep < LEAST) return false;
      const full = d.textureDescriptorGPU, size = { width: w >> 1, height: h >> 1, depthOrArrayLayers: n }, now = b.device.createTexture({ label: full.label, size, mipLevelCount: full.mipLevelCount - 1, dimension: full.dimension, format: full.format, usage: full.usage }) as GPUTexture, e = b.device.createCommandEncoder();
      for (let k = 0; k < now.mipLevelCount; k++) e.copyTextureToTexture({ texture: old, mipLevel: k + 1 }, { texture: now, mipLevel: k }, { width: Math.max(1, size.width >> k), height: Math.max(1, size.height >> k), depthOrArrayLayers: n }); b.device.queue.submit([e.finish()]);
      for (const k in d) if (k.startsWith('view-')) delete d[k]; d.texture = now; this.off.set(t, full); this.gone.push({ t: old, at: performance.now() }); this.saved += w * h * n * deep;
    } else {
      const gl = b.gl as WebGL2RenderingContext, kind = d.glTextureType, form = d.glInternalFormat, deep = ({ [gl.RGBA8]: 4, [gl.SRGB8_ALPHA8]: 4, [gl.RG8]: 2, [gl.R8]: 1 } as any)[form], flat = kind === gl.TEXTURE_2D; if (!deep || !flat && kind !== gl.TEXTURE_2D_ARRAY || w * h * n * deep < LEAST) return false;
      const levels = Math.floor(Math.log2(Math.max(w, h))), now = gl.createTexture()!, fb = gl.createFramebuffer(); b.state.bindTexture(kind, now); b.textureUtils.setTextureParameters(kind, t); if (flat) gl.texStorage2D(kind, levels, form, w >> 1, h >> 1); else gl.texStorage3D(kind, levels, form, w >> 1, h >> 1, n); b.state.bindFramebuffer(gl.READ_FRAMEBUFFER, fb);
      for (let k = 0; k < levels; k++) { const x = Math.max(1, w >> k + 1), y = Math.max(1, h >> k + 1); for (let l = 0; l < n; l++) { if (flat) { gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, d.textureGPU, k + 1); gl.copyTexSubImage2D(kind, k, 0, 0, 0, 0, x, y); } else { gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, d.textureGPU, k + 1, l); gl.copyTexSubImage3D(kind, k, 0, 0, l, 0, 0, x, y); } } }
      b.state.bindFramebuffer(gl.READ_FRAMEBUFFER, null); gl.deleteFramebuffer(fb); this.gone.push({ t: d.textureGPU, at: performance.now() }); d.textureGPU = now; this.off.set(t, true); this.saved += w * h * n * deep;
    }
    if (typeof ImageBitmap === 'function' && i instanceof ImageBitmap) { i.close(); t.source.data = { width: w, height: h }; t.closed = true; } // the unpacked picture in the page's own memory
    // everybody who shows this picture asks for it anew
    const own = r._textures.get(t); t.version++; own.version = own.generation = t.version; r.era = (r.era | 0) + 1; return true;
  }
  /** Written to again: the full size comes back. */
  private back(t: any) {
    const { b, r } = this, full = this.off.get(t), d = b.get(t); this.off.delete(t); (t.userData ??= {}).whole = true; t.clearLayerUpdates?.(); if (b.isWebGPUBackend) { this.gone.push({ t: d.texture, at: performance.now() }); for (const k in d) if (k.startsWith('view-')) delete d[k]; d.texture = b.device.createTexture(full); }
    else { this.gone.push({ t: d.textureGPU, at: performance.now() }); const i = t.image, { width, height } = i, depth = i.depth ?? 1; b.textureUtils.createTexture(t, { width, height, depth, levels: Math.floor(Math.log2(Math.max(width, height))) + 1 }); } r._textures.get(t).generation = t.version; r.era = (r.era | 0) + 1;
  }
}
