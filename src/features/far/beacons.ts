/** Red lights for the aeroplanes on the roofs of all towers from HIGH metres on, on Sutro Tower and on the tall landmarks: one draw for the whole city, at night only. */
import type * as THREE from 'three/webgpu'; import { glow } from '../../core/glow'; import { uniform } from '../../core/uniform'; import { taken } from '../../core/taken';
const HIGH = 105;
/** Landmarks that draw themselves: x, y, z of the light, metres; the numbers after a line's first are its towers' own. Sutro Tower: masts, belts and waist (src/features/landmarks/sutro.ts). */
const OWN: number[][][] = [[[3583.3, 332.5, -2195]], [[3067.35, 266.6, -2793.2]], [[2972, 250.5, -2446], [2995, 250.5, -2461]], [[-1343.9, 298, 0], [-1343.9, 291, 1], [-1343.9, 294, 2], [-1343.9, 232.5, 0], [-1343.9, 232.5, 1], [-1343.9, 232.5, 2], [-1343.9, 169, 0], [-1343.9, 169, 1], [-1343.9, 169, 2], [-1343.9, 116, 0], [-1343.9, 116, 1], [-1343.9, 116, 2]]];
const LEG = [[-1, 0], [.5, -.866], [.5, .866]], own = (k: number) => 8 + (k * .618034 + .05) % .9;
interface Boxes { n: number; x: Float32Array; y: Float32Array; z: Float32Array; w: Float32Array; d: Float32Array; h: Float32Array; yaw: Float32Array }
export function beacons(a: Boxes, u: any) {
  const list: number[] = [], tops: number[] = []; for (let q = 0; q < a.n; q++) if (a.h[q] > HIGH && !taken(a.x[q], a.z[q])) tops.push(q); tops.sort((p, q) => a.y[q] + a.h[q] - a.y[p] - a.h[p]);
  // only the highest part of a tower
  const done: number[] = []; for (const q of tops) { if (done.some(p => Math.hypot(a.x[p] - a.x[q], a.z[p] - a.z[q]) < (a.w[p] + a.d[p]) / 4 + 8)) continue; done.push(q); const c = Math.cos(a.yaw[q]), s = Math.sin(a.yaw[q]); for (const e of a.w[q] * a.d[q] > 500 ? [-1, 1] : [0]) { const x = a.w[q] * .38 * e, z = a.d[q] * .38 * e; list.push(a.x[q] + x * c - z * s, a.y[q] + a.h[q] + 3, a.z[q] + x * s + z * c, own(done.length)); } }
  OWN.forEach((l, k) => { for (const [x, y, z] of l) { if (k < 3) { list.push(x, y, z, own(k + 400)); continue; } /* on the masts, or outside on the legs */ const r = y > 240 ? 18.95 : (y < 169.8 ? 27.75 - y * .1015 : 10.52 + (y - 169.8) * .136) + 2.4; list.push(x + LEG[z][0] * r, 255.1 + y + (y > 240 ? 1 : .8), 1638.1 + LEG[z][1] * r, own(403)); } });
  const px = uniform(.001), mesh = glow(list, px, u.night, u.time); mesh.name = 'tower lights'; mesh.visible = false; return { mesh, count: list.length / 4, look(c: THREE.PerspectiveCamera, h: number) { px.value = 2 * Math.tan(c.fov * Math.PI / 360) / c.zoom / h; mesh.visible = u.night.value > .02; } };
}
