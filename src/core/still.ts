/** three.js works out the place of every thing in the world anew for each picture, moved or not (1,500 products of matrices a frame here). With this only what has moved, what hangs on it, and what has just been hung up. */
import { Object3D } from 'three'; const P = Object3D.prototype, make = P.updateMatrix, add = P.add, was = new Float64Array(16);
P.updateMatrix = function () { const e = this.matrix.elements, due = this.matrixWorldNeedsUpdate; for (let k = 0; k < 16; k++) was[k] = e[k]; make.call(this); if (due) return; for (let k = 0; k < 16; k++) if (was[k] !== e[k]) return; this.matrixWorldNeedsUpdate = false; };
P.add = function (...o) { for (const c of o) if (c?.isObject3D) c.matrixWorldNeedsUpdate = true; return add.apply(this, o); };
