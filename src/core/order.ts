/** Phones: solid things are drawn kind by kind, not from near to far. Changing the shader, its pictures and its numbers is most of what a draw call costs there (18 calls of WebGL for each), and things of one kind share them. The order from near to far saves nothing: the chip in a phone finds out by itself what is hidden before it paints. What has holes (leaves, nets) comes last, because there it cannot. */
import type { Material } from 'three'; import { lean } from './image';
interface Item { id: number; groupOrder: number; renderOrder: number; z: number; material: Material & { alphaTestNode?: any; maskNode?: any }; object: any }
const holes = ({ material: m }: Item) => m.alphaTest > 0 || m.alphaTestNode || m.maskNode ? 1 : 0;
export function kinds(renderer: any) {
  if (!lean.on || renderer.backend.isWebGPUBackend) return;
  renderer.setOpaqueSort((a: Item, b: Item) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || holes(a) - holes(b) || a.material.id - b.material.id || +!!a.object.isInstancedMesh - +!!b.object.isInstancedMesh || a.z - b.z || a.id - b.id);
  // three.js sends every short row of numbers again for every picture, changed or not (about 45 times downtown): only those that are different go
  const B = renderer.backend, send = B.updateBinding, had = new WeakMap<object, { to: any; a: any }>(); B.updateBinding = (b: any) => {
    const a = b.isNodeUniformBuffer ? b.buffer : null; if (!a || !(a.length <= 64) || b.updateRanges.length) return send.call(B, b);
    const to = B.get(b).bufferGPU, h = had.get(b); if (h && h.to === to && h.a.length === a.length) { let k = a.length; while (k-- && h.a[k] === a[k]); if (k < 0) return; h.a.set(a); } else had.set(b, { to, a: a.slice() });
    send.call(B, b); };
}
