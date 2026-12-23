/** The long quiet layers under everything. A bed is never looped: it goes from one random stretch of its recording to another through a slow crossfade. */
import { Knob, rnd, type Ear, type Mix } from './mix';
const OVER = 4, N = 48, UP = Float32Array.from({ length: N }, (_, i) => Math.sin(i / (N - 1) * Math.PI / 2)), DOWN = Float32Array.from({ length: N }, (_, i) => Math.cos(i / (N - 1) * Math.PI / 2));
export class Bed {
  level = 0; private g: GainNode; private lp: BiquadFilterNode; private pan: StereoPannerNode; private k: Knob; private kp: Knob; private kf: Knob; private next = 0; private at = 0; private live = false;
  constructor(private m: Mix, public name: string, private want: (n: string) => void, private trim: number, slow = .5, echo = 0) { this.g = m.gain(0); this.lp = m.filter('lowpass', 18000, .3); this.pan = m.ac.createStereoPanner(); this.g.connect(this.lp).connect(this.pan).connect(m.dry); if (echo) this.g.connect(m.gain(echo, m.wet)); this.k = new Knob(this.g.gain, slow); this.kp = new Knob(this.pan.pan, .12); this.kf = new Knob(this.lp.frequency, .2); }
  /** Loudness now, and, for what lies to one side, the way to it (x, z) and how much it is to one side (0..1). */
  set(v: number, t: number, e?: Ear, x = 0, z = 0, side = 0, cut = 18000) {
    this.level = v; this.k.to(v < .003 ? 0 : v * this.trim, t); if (e) { const f = x * e.fx + z * e.fz, r = z * e.fx - x * e.fz; this.kp.to(r * side * .85, t); this.kf.to(cut * (1 - side * .45 * Math.max(0, -f)), t); } else this.kf.to(cut, t);
    if (v < .003) { this.live = false; return; } const b = this.m.lib[this.name]; if (!b) { this.want(this.name); return; } if (this.live && t < this.next - .5) return;
    const D = b.duration, len = Math.min(D - .2, 14 + rnd() * (D * .55)), room = Math.max(0, D - len - .1); let o = rnd() * room; if (Math.abs(o - this.at) < D * .18) o = (o + room * .5) % (room || 1); const t0 = this.live ? Math.max(t, this.next) : t, s = this.m.ac.createBufferSource(), g = this.m.gain(0, this.g); s.buffer = b; s.connect(g); s.start(t0, o, len);
    const over = this.live ? OVER : .3; g.gain.setValueCurveAtTime(UP, t0, over); g.gain.setValueCurveAtTime(DOWN, t0 + len - OVER, OVER - .01); this.at = o + len; this.next = t0 + len - OVER; this.live = true;
  }
}
