/** Back gardens: the fences between them, decks, sheds, bushes. Where they are: pipeline/x_yards.py; what each one looks like: core/yards.ts and build.ts. The ground of a garden is drawn by features/ground, its trees by features/trees. See docs/yards.md. */
import * as THREE from 'three/webgpu'; import type { Feature } from '../../core/types'; import { geometry } from '../../core/mesh'; import { material } from './material';
let mat: THREE.Material | undefined, turn = 0; const all = new Set<THREE.Mesh>();
/** Metres from the middle of a tile within which phones still draw it. */
const REACH = 330;
export const feature: Feature = {
  name: 'yards', init(ctx) { mat = material(ctx.quality === 'low'); },
  tile(t) { const b = t.built.yards; if (!b || !mat) return; const m = new THREE.Mesh(geometry(b, t), mat); m.name = 'yards'; m.position.set(t.data.x0, 0, t.data.z0); m.receiveShadow = true; m.castShadow = true; all.add(m); return { object: m, dispose() { all.delete(m); m.geometry.dispose(); } }; },
  frame(_, ctx) { if (turn++ % 12) return; const e = ctx.camera.position, low = ctx.quality === 'low'; for (const m of all) m.visible = !low || Math.hypot(m.position.x + 128 - e.x, m.position.z + 128 - e.z, e.y > 120 ? e.y : 0) < REACH; }
};
