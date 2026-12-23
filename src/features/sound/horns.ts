/** Car horns (made in street.ts, `horn0` to `horn10`): which car has which, and how it is pressed. The same car always has the same horn at the same pitch. */
import { rnd, type Mix } from './mix';
const OF: Record<string, number[]> = { fit: [0, 1], hatch: [1, 0, 2], electric: [1, 3], robo: [1], cyber: [1], zoox: [3], hybrid: [2, 1], sedan: [2, 3, 6], wagon: [6, 5], cuv: [4, 2], suv: [4, 3], minivan: [7, 4], van: [7, 5], pickup: [5, 6], taxi: [8], truck: [9], bus: [10], trolleybus: [10], coach: [10] }, ANY = [1, 2, 3, 4, 5, 7];
export const hornOf = (kind: string, id: number) => { const l = OF[kind] ?? ANY; return 'horn' + l[(Math.imul(id | 0, 40503) >>> 3) % l.length]; }, pitchOf = (id: number) => .965 + ((id * 37 | 0) % 15 + 15) % 15 * .005;
/** Seconds pressed, let go, pressed ... */
export const TAP = [.13], SHORT = [.3], TWO = [.11, .13, .17], FIRM = [.55], LONG = [1.9], ANGRY = [.28, .16, 2.3];
/** A friendly tap far more often than anything else. */
export const polite = () => { const q = rnd(); return q < .45 ? TAP : q < .75 ? TWO : q < .93 ? SHORT : FIRM; };
/** Presses a horn once in the pattern given; air horns come up slowly, and their pitch with them. */
export function blow(m: Mix, name: string, to: AudioNode, level: number, rate: number, how: number[], t: number) {
  const b = m.lib[name]; if (!b) return null; const s = m.ac.createBufferSource(), g = m.gain(0, to), air = name === 'horn9' || name === 'horn10', up = air ? .07 : .012, down = air ? .12 : .045; s.buffer = b; s.loop = true; s.connect(g); let at = t + .005; s.playbackRate.setValueAtTime(rate * (air ? .95 : .985), at);
  for (let k = 0; k < how.length; k += 2) { const l = Math.max(how[k], air ? .3 : 0), e = at + l; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(level, at + up); g.gain.setValueAtTime(level, e - .005); g.gain.linearRampToValueAtTime(level * .12, e + down); g.gain.linearRampToValueAtTime(0, e + down * 2.4); if (!k) s.playbackRate.linearRampToValueAtTime(rate, at + up * 1.5); at = e + Math.max(how[k + 1] ?? 0, down * 2.5); }
  s.start(t); s.stop(at + .05); return { s, end: at + .05 };
}
