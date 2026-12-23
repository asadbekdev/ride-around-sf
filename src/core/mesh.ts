import * as THREE from 'three/webgpu'; import type { Mesh } from './tile';
/** Plain arrays from a worker -> geometry. Positions are metres from the tile's corner: put the object at (tile.data.x0, 0, tile.data.z0). The arrays are let go once the card has them (core/shed.ts); `keep`: for ever, for a mesh that is changed or read later, or as long as that tile is `open`. */
export function geometry(m: Mesh, keep: boolean | { open?: boolean } = false): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(m.attrs)) { const v = new THREE.BufferAttribute(a.array as any, a.size, !!a.norm); if (keep !== true) { (v as any).still = a; (v as any).hold = keep; } g.setAttribute(k, v); } if (m.index) { const v = new THREE.BufferAttribute(m.index as any, 1); if (keep !== true) { (v as any).still = m; (v as any).hold = keep; } g.setIndex(v); } if (m.parts) g.userData.parts = m.parts;
  const b = m.bounds; if (b) { g.boundingBox = new THREE.Box3(new THREE.Vector3(b[0], b[1], b[2]), new THREE.Vector3(b[3], b[4], b[5])); g.boundingSphere = new THREE.Sphere(g.boundingBox.getCenter(new THREE.Vector3()), b[6]); } else { g.computeBoundingSphere(); g.computeBoundingBox(); } return g;
}
/** The same for a geometry made elsewhere: never changed, never read again. */
export function still<G extends THREE.BufferGeometry>(g: G): G { for (const a of [...Object.values(g.attributes), g.index] as any[]) if (a && !a.isInterleavedBufferAttribute) a.still ??= {}; return g; }
