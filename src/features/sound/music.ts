/** What drifts out of the bars and cafes. Made up as it goes: every call with another seed is another chorus, so nothing comes round again.
 *  0 a slow jazz trio (piano, double bass, brushes), 1 a guitar alone in a bolero step, 2 a garage band heard through the wall. Mono, 24 kHz. */
import { MR } from './rates'; const TAU = Math.PI * 2; type F = Float32Array;
const rand = (seed: number) => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const hz = (m: number) => 440 * 2 ** ((m - 69) / 12);
/** A plucked string: a short burst going round and round, losing its edge. */
function pluck(o: F, at: number, m: number, len: number, a: number, g: () => number, soft = .5, damp = .996) {
  const f = hz(m), P = MR / f, n = Math.floor(P - .5), fr = P - .5 - n, d = new Float32Array(n + 2), s = Math.round(at * MR), N = Math.min(Math.round(len * MR), o.length - s); let y = 0; for (let i = 0; i < d.length; i++) { y += (1 - soft * .8) * ((g() * 2 - 1) - y); d[i] = y; } const nut = Math.max(1, n * .17 | 0); for (let i = d.length - 1; i >= nut; i--) d[i] -= d[i - nut] * .8;
  let k = 0, last = 0; const L = d.length; for (let i = 0; i < N; i++) { const p = d[k], q = d[(k + 1) % L], v = p * (1 - fr) + q * fr, w = (v + last) * .5 * damp; last = v; const e = Math.min(1, (N - i) / 1200); o[s + i] += v * a * e; d[(k + n) % L] = w; k = (k + 1) % L; }
}
function key(o: F, at: number, m: number, len: number, a: number, g: () => number) {     // a small upright, felt a little worn
  const f = hz(m), s = Math.round(at * MR), n = Math.min(Math.round((len + .5) * MR), o.length - s), p = [0, 1, 2, 3, 4, 5].map(() => g() * TAU); for (let h = 1; h <= 6 && f * h < 9000; h++) { const w = TAU * f * h * Math.sqrt(1 + .0004 * h * h) / MR, b = a * [1, .55, .3, .2, .1, .07][h - 1] * (.7 + a * h * .3), k = (1.1 + h * .75 + f / 700) / MR; for (let i = 0; i < n; i++) { const t = i / MR, off = t > len ? Math.exp(-(t - len) * 14) : 1; o[s + i] += b * Math.sin(w * i + p[h - 1]) * Math.exp(-k * i) * Math.min(1, t / .003) * off; } }
}
const noise = (o: F, at: number, len: number, a: number, g: () => number, lo: number, hi: number, up = .002) => { const s = Math.round(at * MR), n = Math.min(Math.round(len * MR), o.length - s); let l = 0, h = 0; const kl = 1 - Math.exp(-TAU * hi / MR), kh = 1 - Math.exp(-TAU * lo / MR); for (let i = 0; i < n; i++) { const w = g() * 2 - 1; l += kl * (w - l); h += kh * (l - h); const t = i / MR; o[s + i] += (l - h) * a * Math.min(1, t / up) * Math.exp(-3.5 * t / len); } };
const kick = (o: F, at: number, a: number) => { const s = Math.round(at * MR); let p = 0; for (let i = 0; i < MR * .28 && s + i < o.length; i++) { const t = i / MR; p += TAU * (48 + 110 * Math.exp(-t * 38)) / MR; o[s + i] += a * Math.sin(p) * Math.exp(-t * 14); } };
const done = (o: F, to = .1) => { let s = 0; for (const v of o) s += v * v; const k = to / Math.sqrt(s / o.length + 1e-12); for (let i = 0; i < o.length; i++) { const v = o[i] * k; o[i] = Math.tanh(v * 1.1) / 1.1; } const n = 300; for (let i = 0; i < n; i++) { o[i] *= i / n; o[o.length - 1 - i] *= i / n; } return o; };
export function piece(kind: number, seed: number): F { const g = rand(seed * 7919 + kind * 31 + 5); return kind === 0 ? trio(g) : kind === 1 ? bolero(g) : garage(g); }

function trio(g: () => number) {
  // root, quality; turns through the sort of changes a trio leans on. Eight bars, two chords each, twice through
  const Q: Record<string, number[]> = { m7: [3, 7, 10, 14], 7: [4, 10, 14, 21], M7: [4, 7, 11, 14], b9: [4, 10, 13, 20], h: [3, 6, 10, 17] }, S: Record<string, number[]> = { m7: [0, 2, 3, 5, 7, 9, 10], 7: [0, 2, 4, 5, 7, 9, 10], M7: [0, 2, 4, 6, 7, 9, 11], b9: [0, 1, 3, 4, 6, 8, 10], h: [0, 1, 3, 5, 6, 8, 10] };
  const songs = [[[2, 'm7'], [7, '7'], [0, 'M7'], [9, 'b9'], [2, 'm7'], [7, '7'], [4, 'm7'], [9, 'b9'], [5, 'm7'], [10, '7'], [0, 'M7'], [9, 'b9'], [2, 'm7'], [7, 'b9'], [0, 'M7'], [7, '7']], [[0, 'm7'], [0, 'm7'], [5, 'm7'], [10, '7'], [3, 'M7'], [8, 'M7'], [2, 'h'], [7, 'b9'], [0, 'm7'], [5, 'm7'], [3, 'M7'], [8, 'M7'], [2, 'h'], [7, 'b9'], [0, 'm7'], [7, 'b9']]] as [number, string][][];
  const ch = songs[g() * songs.length | 0], tr = [0, 3, 5, -2][g() * 4 | 0], b = 60 / (66 + g() * 12), o = new Float32Array(Math.round(ch.length * 2 * 2 * b * MR)); let mel = 74 + tr, prev = 38;
  for (let turn = 0; turn < 2; turn++) for (let c = 0; c < ch.length; c++) {
    const [r, q] = ch[c], t = (turn * ch.length + c) * 2 * b, root = r + tr, next = ch[(c + 1) % ch.length][0] + tr, human = () => (g() - .5) * .022, bass = (n: number) => { while (n > 45) n -= 12; while (n < 33) n += 12; return Math.abs(n - 12 - prev) < Math.abs(n - prev) && n - 12 >= 28 ? n - 12 : n; };
    prev = bass(root + 36); pluck(o, Math.max(0, t + human()), prev, b * 1.05, 1.1, g, .93, .9975); const step = g() < .7 ? bass(next + 36) + (g() < .5 ? 1 : -1) : bass(root + 36 + Q[q][1]); pluck(o, t + b + human(), step, b * .95, .95, g, .93, .997); if (g() < .16) pluck(o, t + b * 1.67, step, b * .3, .6, g, .93, .996);
    // left hand and shells: late, short or long
    const at = g() < .45 ? 0 : g() < .6 ? b * .66 : b * 1.66, len = at > b ? b * .3 : b * (.5 + g() * 1.2); for (const i of Q[q]) { let n = 48 + root + i; while (n > 67) n -= 12; key(o, Math.max(0, t + at + g() * .018), n, len, .1 + g() * .04, g); }
    // the tune: a few notes, then room
    if (g() < .62) { const sc = S[q]; let u = [0, b * .66, b][g() * 3 | 0]; while (u < 2 * b) { mel += [-2, -1, -1, 1, 1, 2, 3, -4][g() * 8 | 0]; mel = Math.min(86, Math.max(67, mel)); let best = mel, d = 9; for (let n = mel - 3; n <= mel + 3; n++) if (sc.includes(((n - root) % 12 + 12) % 12) && Math.abs(n - mel) < d) { d = Math.abs(n - mel); best = n; } mel = best; const l = [b * .33, b * .66, b, b * 1.6][g() * 4 | 0]; key(o, Math.max(0, t + u + human()), mel, l, .15 + g() * .13, g); u += l; if (g() < .3) break; } }
    for (let k = 0; k < 2; k++) { noise(o, t + k * b, b * .8, .2, g, 1800, 7000, b * .3); if (k) noise(o, t + k * b, .09, .34, g, 1500, 9000); noise(o, t + (k + .67) * b, .05, .13, g, 3000, 10000); }
  } return done(o);
}
function bolero(g: () => number) {
  const song = [[[45, 57, 60, 64], [45, 57, 60, 64], [50, 57, 62, 65], [50, 57, 62, 65], [40, 56, 62, 64], [40, 56, 59, 64], [45, 57, 60, 64], [45, 57, 60, 64], [43, 55, 59, 65], [43, 55, 59, 65], [48, 55, 60, 64], [48, 55, 60, 64], [41, 57, 60, 65], [47, 57, 62, 65], [40, 56, 62, 64], [40, 56, 59, 64]], [[40, 55, 59, 64], [45, 57, 60, 64], [47, 57, 63, 66], [40, 55, 59, 64], [48, 55, 60, 64], [47, 57, 63, 66], [40, 55, 59, 64], [47, 57, 63, 66]]][g() * 2 | 0], home = song === undefined ? 9 : song.length > 8 ? 9 : 4, b = 60 / (88 + g() * 10), bars = song.length > 8 ? song : [...song, ...song], o = new Float32Array(Math.round((bars.length * 4 * b) * MR)), sc = [0, 2, 3, 5, 7, 8, 11]; let m = 76;
  for (let c = 0; c < bars.length; c++) { const h = bars[c], t = c * 4 * b, v = () => .62 + g() * .3;
    // the step: bass, three up, bass again, two and one
    const pat: [number, number][] = [[0, 0], [.5, 1], [1, 2], [1.5, 3], [2, 0], [2.5, 2], [3, 3], [3.5, 2]]; for (const [u, s] of pat) pluck(o, Math.max(0, t + u * b + (g() - .5) * .014), h[s] + (s === 0 && u === 2 ? 7 : 0), s ? b * 1.5 : b * 2, (s ? .6 : 1) * v(), g, s ? .55 : .75, .9955); if (g() < .3) for (let s = 1; s < 4; s++) pluck(o, t + 3 * b + s * .022, h[s], b, .5, g, .4, .995);
    if (g() < .72) { let u = g() < .5 ? 0 : .5; while (u < 3.6) { m += [-2, -1, -1, 1, 1, 2, -3, 3][g() * 8 | 0]; m = Math.min(86, Math.max(69, m)); while (!sc.includes(((m - home) % 12 + 12) % 12)) m += g() < .5 ? 1 : -1; const l = [.5, .5, 1, 1, 1.5, 2][g() * 6 | 0]; pluck(o, t + u * b + (g() - .5) * .018, m, l * b * 1.3, .85 * v(), g, .35, .9965); if (l >= 1.5) for (let k = 1; k < l * 5; k++) pluck(o, t + (u + k * .19) * b, m, b * .25, .4, g, .5, .994); u += l; if (g() < .18) break; } }
  } return done(body(o));
}
/** The guitar's box: air at 105 Hz, top plate at 210 and 430, and no more highs than wood gives. */
function body(o: F) { for (const [f, q, a] of [[105, 5, .55], [212, 6, .5], [432, 5, .3]]) { const w = TAU * f / MR, r = 1 - w / q / 2, c = 2 * r * Math.cos(w); let y1 = 0, y2 = 0; const k = a * (1 - r * r); for (let i = 0; i < o.length; i++) { const y = o[i] * k + c * y1 - r * r * y2; y2 = y1; y1 = y; o[i] += y * 6; } } let l = 0; for (let i = 0; i < o.length; i++) { l += .58 * (o[i] - l); o[i] = l; } return o; }
function garage(g: () => number) {
  const roots = [[40, 40, 43, 45], [40, 43, 38, 40], [45, 43, 40, 40]][g() * 3 | 0], b = 60 / (142 + g() * 16), bars = 16, o = new Float32Array(Math.round(bars * 4 * b * MR)), a = new Float32Array(o.length), riff = Array.from({ length: 8 }, (_, k) => k === 0 || g() < .62 ? (g() < .25 ? [0, 3, 5, 7, 10][g() * 5 | 0] : 0) : -1);
  for (let c = 0; c < bars; c++) { const r = roots[(c >> 1) % 4], t = c * 4 * b, fill = c % 8 === 7; for (let k = 0; k < 8; k++) { const at = t + k * b / 2; if (riff[k] >= 0) for (const i of [0, 7, 12]) pluck(a, at + i * .0004, r + riff[k] + i, b * .55, .8, g, .2, .994); pluck(o, at, r - 12 + (riff[k] > 0 ? riff[k] : 0), b * .5, 1.6, g, .8, .996); noise(o, at, .06, .22, g, 5000, 11000); }
    kick(o, t, 1.5); kick(o, t + 1.5 * b, 1.1); kick(o, t + 2 * b, 1.4); for (const u of fill ? [1, 2, 2.5, 3, 3.25, 3.5, 3.75] : [1, 3]) { noise(o, t + u * b, .19, 1.5, g, 700, 8000); kick(o, t + u * b, .45); } if (c % 8 === 0) noise(o, t, 1.2, .7, g, 3000, 11000); }
  let y = 0, z = 0; for (let i = 0; i < o.length; i++) { const f = Math.tanh(a[i] * 16) * .8 + Math.tanh(a[i] * 3 + .3) * .2; y += .42 * (f - y); z += .02 * (y - z); o[i] += (y - z) * .62; } return done(o);
}
