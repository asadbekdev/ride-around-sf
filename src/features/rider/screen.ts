/** The display: speed, battery, an arrow, drawn on a small canvas and only when something changed; dark glass over it. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import { NearGlass, v3 } from './stuff'; import { lean } from '../../core/image'; import { metric } from '../../core/settings';
const { texture, uv, float, uniform } = TSL as any; const W = 448, H = 320; /** Phones show it 40 pixels wide: a quarter of the bytes, for it goes to the card about five times a second. */ const FINE = () => lean.on ? .5 : 1;
export interface Shown { mph: number; battery: number; /** Clockwise from straight ahead, or null. */ arrow: number | null; /** The arrow is a compass: a small N goes with it. */ north: boolean; brake: boolean; lamp: boolean; km: number; hour: number }
export class Screen {
  /** 1 on, 0 dark glass: `glow.value`. */ mesh: THREE.Mesh; rest = new THREE.Matrix4(); private c = document.createElement('canvas'); private g: CanvasRenderingContext2D; private t: THREE.CanvasTexture; private last = ''; glow = uniform(1);
  constructor(m: { at: number[]; right: number[]; up: number[]; size: number[] }) {
    this.c.width = W * FINE(); this.c.height = H * FINE(); this.g = this.c.getContext('2d')!; this.t = new THREE.CanvasTexture(this.c); this.t.colorSpace = THREE.SRGBColorSpace; this.t.anisotropy = 8; this.t.generateMipmaps = true; this.t.minFilter = THREE.LinearMipmapLinearFilter;
    // a rounded plate, very slightly domed
    const [w, h] = m.size, s = new THREE.Shape(), r = .0085, x = w / 2, y = h / 2; s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0, false); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2, false); s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI, false); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5, false);
    const g = new THREE.ExtrudeGeometry(s, { depth: .0004, bevelEnabled: true, bevelSize: .0006, bevelThickness: .0005, bevelOffset: -.0006, bevelSegments: 2, curveSegments: 6 }), p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5);
    const k = new NearGlass(); k.roughness = .07; k.metalness = 0; k.color.setRGB(.012, .013, .015); k.ior = 1.5; const q = uv(), e = texture(this.t, q); k.emissiveNode = e.rgb.mul(this.glow); (k as any).roughnessNode = float(.07);
    this.mesh = new THREE.Mesh(g, k); this.mesh.name = 'display'; this.mesh.matrixAutoUpdate = false; this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; const R = v3(m.right), U = v3(m.up); this.rest.makeBasis(R, U, new THREE.Vector3().crossVectors(R, U)).setPosition(v3(m.at));
  }
  place(bar: THREE.Matrix4) { this.mesh.matrix.multiplyMatrices(bar, this.rest); this.mesh.matrixWorldNeedsUpdate = true; }
  show(s: Shown) {
    const a = s.arrow === null ? 'x' : Math.round(s.arrow * 24 / Math.PI) + (s.north ? 'n' : ''), k = `${Math.round(s.mph)} ${Math.round(s.battery * 50)} ${a} ${s.brake} ${s.lamp} ${s.km.toFixed(1)} ${Math.floor(s.hour * 60)} ${metric()}`; if (k === this.last) return; this.last = k; const g = this.g, F = 'ui-rounded, "SF Pro Rounded", "Avenir Next", "Segoe UI", system-ui, sans-serif'; g.setTransform(FINE(), 0, 0, FINE(), 0, 0); g.fillStyle = '#05080a'; g.fillRect(0, 0, W, H); const ink = '#e9f2ee', dim = '#7d8a87', lime = '#b6f05a';
    g.textBaseline = 'alphabetic'; g.fillStyle = dim; g.font = `600 27px ${F}`; g.textAlign = 'left'; const hh = Math.floor(s.hour) % 24, mm = Math.floor(s.hour * 60) % 60; g.fillText(`${(hh + 11) % 12 + 1}:${String(mm).padStart(2, '0')}`, 30, 50);
    // battery
    const bx = W - 98, by = 27; g.strokeStyle = dim; g.lineWidth = 3; rr(g, bx, by, 58, 27, 7); g.stroke(); g.fillStyle = dim; g.fillRect(bx + 61, by + 9, 4, 9); g.fillStyle = s.battery < .2 ? '#ff6b4a' : lime; rr(g, bx + 5, by + 5, Math.max(5, 48 * s.battery), 17, 3.5); g.fill(); g.fillStyle = dim; g.textAlign = 'right'; g.fillText(String(Math.round(s.battery * 100)), bx - 12, 50);
    // speed
    g.fillStyle = ink; g.textAlign = 'center'; g.font = `700 186px ${F}`; const n = String(Math.round(metric() ? s.mph * 1.609344 : s.mph)), cx = 172; g.fillText(n, cx, 222); g.fillStyle = dim; g.font = `600 30px ${F}`; g.fillText(metric() ? 'km/h' : 'mph', cx, 268);
    // arc of speed along the bottom
    const f = Math.min(1, s.mph / 18); g.lineCap = 'round'; g.lineWidth = 7; g.strokeStyle = '#1c2524'; g.beginPath(); g.moveTo(32, 294); g.lineTo(W - 32, 294); g.stroke(); if (f > .01) { g.strokeStyle = s.brake ? '#ff6b4a' : lime; g.beginPath(); g.moveTo(32, 294); g.lineTo(32 + (W - 64) * f, 294); g.stroke(); }
    // arrow
    const ax = 350, ay = 158; g.lineWidth = 3; g.strokeStyle = '#1c2524'; g.beginPath(); g.arc(ax, ay, 56, 0, 7); g.stroke(); if (s.arrow !== null) { g.save(); g.translate(ax, ay); g.rotate(s.arrow); g.fillStyle = lime; g.beginPath(); g.moveTo(0, -38); g.lineTo(23, 24); g.quadraticCurveTo(0, 8, -23, 24); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 6; g.strokeStyle = lime; g.stroke(); g.fill(); g.restore(); if (s.north) { g.fillStyle = '#0b1210'; g.beginPath(); g.arc(ax + Math.sin(s.arrow) * 56, ay - Math.cos(s.arrow) * 56, 17, 0, 7); g.fill(); g.fillStyle = ink; g.font = `700 24px ${F}`; g.fillText('N', ax + Math.sin(s.arrow) * 56, ay - Math.cos(s.arrow) * 56 + 9); } } g.fillStyle = dim; g.font = `600 27px ${F}`; g.fillText(metric() ? `${s.km.toFixed(1)} km` : `${(s.km / 1.609344).toFixed(1)} mi`, ax, 262);
    this.t.needsUpdate = true;
  }
}
function rr(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) { g.beginPath(); g.roundRect(x, y, w, h, r); }
