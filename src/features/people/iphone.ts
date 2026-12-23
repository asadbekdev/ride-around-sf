/** The phone in the player's hand: an iPhone 18 Pro in black, built after its data sheet (71.9 x 150.0 x 8.75 mm; the picture 66.6 x 144.8 mm). Millimetres here, metres when it is done; x to the right, y up along the phone, z out of the screen. No mark of its maker on the back. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { painted } from '../rider/stuff';
const { uniform, uv, vec2, vec3, float, mix, step, smoothstep, abs, max, length } = TSL as any, W = 71.9, H = 150, D = 8.75;
/** A rectangle with round corners, its middle at (x, y). */
function round(w: number, h: number, r: number, x = 0, y = 0) { const s = new THREE.Shape(), a = w / 2, b = h / 2; s.moveTo(x - a + r, y - b); s.lineTo(x + a - r, y - b); s.absarc(x + a - r, y - b + r, r, -Math.PI / 2, 0, false); s.lineTo(x + a, y + b - r); s.absarc(x + a - r, y + b - r, r, 0, Math.PI / 2, false); s.lineTo(x - a + r, y + b); s.absarc(x - a + r, y + b - r, r, Math.PI / 2, Math.PI, false); s.lineTo(x - a, y - b + r); s.absarc(x - a + r, y - b + r, r, Math.PI, Math.PI * 1.5, false); return s; }
export class Handy {
  group = new THREE.Group(); /** 1: an app is open, light; 0: the home screen. */ app = uniform(0); tris = 0;
  constructor() {
    const pos: number[] = [], nor: number[] = [], paint: number[] = [];
    const put = (g: THREE.BufferGeometry, c: [number, number, number], rough: number) => { const n = g.index ? g.toNonIndexed() : g, p = n.attributes.position, q = n.attributes.normal; for (let i = 0; i < p.count; i++) { pos.push(p.getX(i) / 1000, p.getY(i) / 1000, p.getZ(i) / 1000); nor.push(q.getX(i), q.getY(i), q.getZ(i)); paint.push(Math.sqrt(c[0]), Math.sqrt(c[1]), Math.sqrt(c[2]), rough); } };
    const slab = (s: THREE.Shape, z0: number, z1: number, bevel: number, seg = 5) => { const g = new THREE.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * bevel, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 2, curveSegments: seg }); g.translate(0, 0, z0 + bevel); return g; };
    const METAL: [number, number, number] = [.016, .0165, .018], GLASS: [number, number, number] = [.003, .003, .0035], RING: [number, number, number] = [.035, .036, .039];
    put(slab(round(W, H, 13), -D / 2, D / 2, 1.5), METAL, .38); { const g = new THREE.ShapeGeometry(round(W - 2.6, H - 2.6, 11.7), 5); g.translate(0, 0, D / 2 + .06); put(g, GLASS, .06); }
    // buttons: action, louder, quieter on the left, the side button on the right (as one looks at the screen)
    for (const [x, a, b] of [[-W / 2, 31, 38], [-W / 2, 43, 54.4], [-W / 2, 57.3, 68.6], [W / 2, 47, 64.7]]) { const g = new THREE.BoxGeometry(1, b - a, 2.6); g.translate(x, H / 2 - (a + b) / 2, 0); put(g, RING, .3); }
    // the back: the raised part with three lenses, the flash; seen from behind the lenses are on the left
    { const g = slab(round(W - 5, 40, 12, 0, H / 2 - 23), 0, 2.6, .9); g.rotateY(Math.PI); g.translate(0, 0, -D / 2 + .2); put(g, METAL, .42); }
    const disc = (x: number, y: number, r: number, h: number, c: [number, number, number], rough: number) => { const g = new THREE.CylinderGeometry(r, r, h, 16); g.rotateX(Math.PI / 2); g.translate(-x, y, -D / 2 - 2.2 - h / 2); put(g, c, rough); };
    for (const [x, y] of [[-21.5, 60.6], [-21.5, 41.4], [-3.4, 51]]) { disc(x, y, 8.4, 1.6, RING, .28); disc(x, y, 7.1, 1.8, GLASS, .05); } disc(23, 60, 3, .3, [.6, .58, .5], .4);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('paint', new THREE.Float32BufferAttribute(paint, 4)); g.setAttribute('shade', new THREE.Float32BufferAttribute(new Float32Array(pos.length / 3).fill(1), 1)); const body = new THREE.Mesh(g, painted()); body.name = 'phone';
    // the picture: a few patches of light, enough for some twenty pixels
    const face = new THREE.PlaneGeometry(.0666, .1448); face.translate(0, 0, D / 2000 + .0005); const m = new THREE.MeshBasicNodeMaterial(), p = uv().sub(.5).mul(vec2(66.6, 144.8)), box = (x: number, y: number, w: number, h: number, r: number) => { const q = abs(p.sub(vec2(x, y))).sub(vec2(w / 2 - r, h / 2 - r)); return smoothstep(.5, -.5, length(max(q, 0)).sub(r)); };
    const home = mix(vec3(.52, .22, .08), vec3(.05, .10, .24), smoothstep(-40, 50, p.y)).add(box(-20, -52, 14, 14, 3.5).mul(.7)).add(box(0, -52, 14, 14, 3.5).mul(.5)).add(box(20, -52, 14, 14, 3.5).mul(.2)), map = mix(vec3(.62, .66, .7), vec3(1), max(step(abs(p.x.add(p.y.mul(.2)).mod(15).sub(7)), 1.3), step(abs(p.y.sub(p.x.mul(.2)).mod(19).sub(9)), 1.3))), page = mix(mix(map, vec3(.95), step(p.y, -18)), vec3(.0, .13, .75), box(0, -54, 56, 13, 6.5));
    m.colorNode = mix(mix(home, page, this.app), vec3(0), box(0, 66.9, 15.6, 6.2, 3.1)).mul(float(.85)); m.maskNode = box(0, 0, 66.6, 144.8, 10.5).greaterThan(.5); const screen = new THREE.Mesh(face, m); screen.name = 'phone screen';
    this.group.name = 'phone'; this.group.add(body, screen); this.group.visible = false; this.group.matrixAutoUpdate = false; this.tris = pos.length / 9 + 2;
  }
}
