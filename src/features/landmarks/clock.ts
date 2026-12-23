/** Hands of the clocks on the landmarks, and what time it is: the hour of the game. */
import * as THREE from 'three/webgpu'; import type { Ctx } from '../../core/types'; import { CLOCK } from './ferry'; import { CLOCKS } from './oracle'; import { CLOCK2 } from './ghirardelli'; import { CLOCK as CHURCH } from './peterpaul';
/** Middle of the tower in the landmark's own frame, how far out the hands stand, which ways the dials look, radius of the dial. */
export interface Clock { of: string; x: number; y: number; z: number; out: number; yaw: number[]; r: number; near: number }
const list: (Clock & { mesh?: THREE.InstancedMesh; at?: THREE.Vector3 })[] = [{ of: 'Ferry Building', ...CLOCK, yaw: [0, 1, 2, 3].map(k => k * Math.PI / 2), near: 900 }, ...CLOCKS, CLOCK2, CHURCH];
const M = new THREE.Matrix4(), side = new THREE.Matrix4(), out = new THREE.Matrix4(), turn = new THREE.Matrix4(); let last = -1;
export function makeHands(group: (name: string) => THREE.Group | undefined) {
  const s = new THREE.Shape(); s.moveTo(-.16, -.55); s.lineTo(.16, -.55); s.lineTo(.12, .7); s.lineTo(.2, .82); s.lineTo(0, 1); s.lineTo(-.2, .82); s.lineTo(-.12, .7); const g = new THREE.ExtrudeGeometry(s, { depth: .06, bevelEnabled: false }), m = new THREE.MeshStandardNodeMaterial({ color: 0x24221f, roughness: .5 });
  for (const c of list) { const p = group(c.of); if (!p) continue; const h = c.mesh = new THREE.InstancedMesh(g, m, c.yaw.length * 2); h.position.set(c.x, c.y, c.z); h.name = `${c.of} clock`; h.boundingSphere = new THREE.Sphere(new THREE.Vector3(), c.out + c.r); h.visible = false; p.add(h); h.updateMatrixWorld(true); c.at = new THREE.Vector3().setFromMatrixPosition(h.matrixWorld); }
}
export function setHands(ctx: Ctx) {
  const h = (ctx as any).hour ?? 10.15, m = Math.floor(h * 60 * 4), e = ctx.camera.position; let turned = false;
  for (const c of list) { if (!c.mesh) continue; const near = c.at!.distanceTo(e) < c.near, was = c.mesh.visible; c.mesh.visible = near; if (!near || was && m === last) continue; turned = true;
    c.yaw.forEach((a, k) => { for (let q = 0; q < 2; q++) { side.makeRotationY(a); out.makeTranslation(0, 0, c.out + .1 + q * .1); turn.makeRotationZ(-(q ? h % 1 : (h % 12) / 12) * Math.PI * 2); const u = c.r / 3.5; M.makeScale((q ? .62 : .95) * u, (q ? 3.15 : 2.15) * u, 1); c.mesh!.setMatrixAt(k * 2 + q, M.premultiply(turn).premultiply(out).premultiply(side)); } }); c.mesh.instanceMatrix.needsUpdate = true; }
  if (turned) last = m;
}
