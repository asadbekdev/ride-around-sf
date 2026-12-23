/** Once the graphics card has a picture or a mesh that never changes, the page's own copy of it goes: together they were 360 MB, and an iPhone closes a page that takes too much. If the card is lost, the game starts on a new page (lost.ts), so nobody needs the copies again.
 *  Pictures: all with mipmaps (nobody writes to those), and those marked `userData.still`. Meshes: all that core/mesh.ts makes, unless told otherwise. `?shed=0` keeps everything. */
import type { Ctx } from './types';
/** ms a picture must have been left alone. */ const QUIET = 1500;
export class Shed {
  /** Bytes let go. */ freed = 0; private wait = new Map<any, number>(); private sent: any[] = [];
  constructor(private ctx: Ctx) {
    const b = (ctx.renderer as any).backend; if (!b?.updateTexture || !b.createAttribute || !b.createIndexAttribute) return;
    const update = b.updateTexture; b.updateTexture = (t: any, ...q: any[]) => { if (t.shed) { console.warn('shed: written to after its data was let go:', t.name || t.uuid); return; } update.call(b, t, ...q); if (!t.isRenderTargetTexture && !t.isCubeTexture && (t.userData?.still || t.generateMipmaps && !t.userData?.sparse && !t.userData?.open)) this.wait.set(t, performance.now()); };
    for (const k of ['createAttribute', 'createIndexAttribute']) { const make = b[k]; b[k] = (a: any) => { make.call(b, a); if (a.still) this.sent.push(a); }; }
  }
  /** Call once a frame, before anything is drawn. */
  tidy() {
    let k = 0; for (const a of this.sent) { if (a.hold?.open) { this.sent[k++] = a; continue; } const { still, array } = a; this.freed += array.byteLength; const none = new array.constructor(0); a.array = none; a.still = undefined; if (still.array === array) still.array = none; if (still.index === array) still.index = none; } this.sent.length = k;
    const now = performance.now(), warm = (this.ctx as any).warm; for (const [t, at] of this.wait) {
      if (now - at < QUIET || t.layerUpdates?.size || warm?.sending(t)) continue; this.wait.delete(t); const i = t.image; if (!i) continue; const { width, height } = i;
      if (typeof ImageBitmap === 'function' && i instanceof ImageBitmap) { this.freed += width * height * 4; i.close(); t.source.data = { width, height }; t.shed = true; } else if (i.data) { this.freed += i.data.byteLength; t.source.data = { data: null, width, height, depth: i.depth ?? 1 }; t.shed = true; }
    }
  }
}
