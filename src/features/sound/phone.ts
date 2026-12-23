/** The small noises of the phone in the hand (features/phone): worked out here from a few sines and a puff of noise, nothing to load. All of them quiet: they are for the one who holds it. */
import { rnd, type Mix } from './mix';
let puff: AudioBuffer | null = null;
/** A tone that dies away, gliding from one pitch to another. */
function tone(m: Mix, t: number, f0: number, f1: number, level: number, len: number, type: OscillatorType = 'sine') { const o = m.ac.createOscillator(), g = m.gain(0, m.own); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + len); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + .003); g.gain.exponentialRampToValueAtTime(level * .001, t + len); o.connect(g); o.start(t); o.stop(t + len + .02); }
/** A breath of noise through a band: a click when it is short, cloth when it is long. */
function brush(m: Mix, t: number, f: number, q: number, level: number, up: number, len: number) { if (!puff || puff.sampleRate !== m.ac.sampleRate) { puff = new AudioBuffer({ length: m.ac.sampleRate >> 1, numberOfChannels: 1, sampleRate: m.ac.sampleRate }); const x = puff.getChannelData(0); for (let i = 0; i < x.length; i++) x[i] = Math.random() * 2 - 1; } const s = m.ac.createBufferSource(), b = m.filter('bandpass', f, q), g = m.gain(0, m.own); s.buffer = puff; s.connect(b).connect(g); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + up); g.gain.exponentialRampToValueAtTime(level * .002, t + len); s.start(t, rnd() * .1, len + .02); }
/** What it is that happens: `phone` events of features/phone and features/cab. */
export function phone(m: Mix, what: string, t: number) {
  switch (what) {
    case 'up': brush(m, t, 1500, .5, .05, .07, .24); brush(m, t + .2, 3200, 2, .05, .001, .03); tone(m, t + .2, 1150, 1050, .012, .05); break;      // out of the pocket, and it lights up
    case 'down': brush(m, t, 2400, 2.5, .09, .001, .022); tone(m, t + .001, 620, 480, .03, .03); brush(m, t + .06, 1100, .5, .045, .07, .26); break;
    case 'tick': brush(m, t, 3600, 3, .028, .001, .012); break;
    case 'tap': brush(m, t, 2300, 2, .055, .001, .018); tone(m, t, 900, 700, .016, .03); break;
    case 'sent': [659.3, 987.8, 1318.5].forEach((f, k) => { tone(m, t + k * .085, f, f, .034, .42); tone(m, t + k * .085, f * 4, f * 4, .006, .09); }); break;
    case 'no': [523.3, 392].forEach((f, k) => tone(m, t + k * .13, f, f * .995, .034, .3)); break;
    case 'buzz': for (const a of [0, .27]) { const o = m.ac.createOscillator(), l = m.filter('lowpass', 620, .8), g = m.gain(0, m.own); o.type = 'sawtooth'; o.frequency.value = 158; g.gain.setValueAtTime(0, t + a); g.gain.linearRampToValueAtTime(.05, t + a + .02); g.gain.setValueAtTime(.05, t + a + .16); g.gain.linearRampToValueAtTime(0, t + a + .2); o.connect(l).connect(g); o.start(t + a); o.stop(t + a + .22); } [1046.5, 1568].forEach((f, k) => tone(m, t + .02 + k * .12, f, f, .022, .5)); break;
  }
}
