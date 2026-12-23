/** Head lamp and tail lamp of the scooter. What they throw into the street stands on the list of core/beams.ts. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { Ctx } from '../../core/types'; import { v3 } from './stuff'; import { own } from '../../core/beams';
const { uniform, vec3 } = TSL as any;
/** Where the scooter is, for its light: place, way it looks (as ctx.ride), light of the lamps 0..1, a short flash. */ export interface Lit { x: number; y: number; z: number; yaw: number; steer: number; brake: number; power: number; flash: number }
export class Lamp {
  front: THREE.Mesh; rear: THREE.Mesh; power = uniform(0); private red = uniform(0); private white = uniform(1); rest = new THREE.Matrix4(); tail = new THREE.Matrix4();
  constructor(lamp: number[], group: THREE.Group) {
    const disc = (r: number, w: number, c: any, f: any, n: string) => { const k = new THREE.MeshBasicNodeMaterial(); k.colorNode = c.mul(f); k.name = n; const o = new THREE.Mesh(new THREE.CircleGeometry(r, 20).scale(w, 1, 1), k); o.matrixAutoUpdate = false; o.name = n; group.add(o); return o; };
    const L = v3(lamp); this.rest.makeRotationX(.157 - .03).multiply(new THREE.Matrix4().makeRotationY(Math.PI)).setPosition(L.x, L.y, L.z - .0012); this.front = disc(.0165, 1.12, vec3(1, .95, .86), this.white, 'lamp'); this.rear = disc(.0085, 2.6, vec3(1, .012, .006), this.red, 'tail lamp'); this.tail.makeRotationX(-52 * Math.PI / 180).setPosition(0, .2805, .6695); this.rear.matrix.copy(this.tail);
  }
  frame(ctx: Ctx, bar: THREE.Matrix4, body: THREE.Matrix4, r: Lit, seen: boolean) {
    const n = (ctx as any).night ?? 0, p = r.power; this.power.value = n * p; this.white.value = .12 + p * (.98 + n * 7) + r.flash * 9; this.red.value = .03 + p * (.05 + n * .9) + r.brake * (.9 + n * .9) + r.flash * 2; this.front.matrix.multiplyMatrices(bar, this.rest); this.rear.matrix.multiplyMatrices(body, this.tail); this.front.matrixWorldNeedsUpdate = this.rear.matrixWorldNeedsUpdate = true; this.front.visible = this.rear.visible = p > .01 || r.flash > .01 || r.brake > .01;      // dark: the lamps of the model itself, as on the parked ones
    if (!seen || n * p < .02) return this.out(); const y = r.yaw + r.steer * .9, X = Math.sin(y), Z = -Math.cos(y); own(r.x + X * .5, r.y, r.z + Z * .5, X, Z, n * p);
  }
  out() { own(0, 0, 0, 0, 1, 0); }
}
