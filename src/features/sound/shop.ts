/** Plays the scores of songs.ts: a small band made of arithmetic, then the shop's little loudspeaker and the room it hangs in. Runs in the worker of bake.ts, 24 kHz, mono.
 *  Everything is laid round a ring as long as the loop, and every filter has already gone once past the end when it starts, so there is no seam. */
import { MR } from './rates'; import { SONGS, type Style } from './songs'; import { rand } from './rand'; import BAND from './band.json';
type F = Float32Array; const TAU = Math.PI * 2, { exp, sin, cos, min, max, round, floor, tanh, abs } = Math, hz = (m: number) => 440 * 2 ** ((m - 69) / 12), room = (s: number) => new Float32Array(max(1, round(s * MR)));
/** Adds a stroke to the ring, past its end and on at its beginning. */
const lay = (o: F, x: F, at: number, g: number) => { const L = o.length; let p = round(at * MR) % L; if (p < 0) p += L; for (let i = 0; i < x.length; i++) { o[p] += x[i] * g; if (++p === L) p = 0; } };
/** A filter over the ring. First over its last `run` seconds without writing, to be in full swing at the start. */
function eq(x: F, type: 'lp' | 'hp' | 'bp' | 'pk', f: number, q = .707, db = 0, run = .3) {
  const w = TAU * min(f, MR * .48) / MR, c = cos(w), al = sin(w) / (2 * q), A = 10 ** (db / 40); let b0 = al, b1 = 0, b2 = -al, a0 = 1 + al, a2 = 1 - al; const a1 = -2 * c;
  if (type === 'lp') { b0 = b2 = (1 - c) / 2; b1 = 1 - c; } else if (type === 'hp') { b0 = b2 = (1 + c) / 2; b1 = -1 - c; } else if (type === 'pk') { b0 = 1 + al * A; b1 = a1; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; }
  b0 /= a0; b1 /= a0; b2 /= a0; a2 /= a0; const k1 = a1 / a0, n = x.length; let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = run ? max(0, n - round(run * MR)) : n; i < n; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - k1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; }
  for (let i = 0; i < n; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - k1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y; } return x;
}
const once = (x: F, type: 'lp' | 'hp' | 'bp' | 'pk', f: number, q = .707, db = 0) => eq(x, type, f, q, db, 0);
/** Ways a thing rings, each worked out from its last two values: [Hz, loudness, seconds to fall by 60 dB]. */
function modes(x: F, m: number[][], g: () => number) { for (const [f, a, d] of m) { if (f > MR * .47) continue; const w = TAU * f / MR, r = 10 ** (-3 / (d * MR)), c = 2 * r * cos(w), r2 = r * r, p = g() * .4; let y1 = a * sin(p - w) / r, y2 = a * sin(p - 2 * w) / r2; const n = min(x.length, round(d * 1.3 * MR)); for (let i = 0; i < n; i++) { const y = c * y1 - r2 * y2; y2 = y1; y1 = y; x[i] += y; } } return x; }
const puff = (s: number, g: () => number, up: number, down: number, a = 1) => { const x = room(s); for (let i = 0; i < x.length; i++) { const t = i / MR; x[i] = (g() * 2 - 1) * a * min(1, t / up) * exp(-max(0, t - up) / down); } return x; };
const mix = (x: F, y: F, a = 1, at = 0) => { const o = round(at * MR); for (let i = 0; i < y.length && i + o < x.length; i++) x[i + o] += y[i] * a; return x; };
const soften = (x: F, up: number, down: number) => { const n = x.length, u = max(1, up * MR), d = max(1, down * MR); for (let i = 0; i < n; i++) x[i] *= min(1, i / u, (n - 1 - i) / d); return x; };
const even = (x: F, p = 1) => { let m = 1e-9; for (const v of x) m = max(m, v < 0 ? -v : v); for (let i = 0; i < x.length; i++) x[i] *= p / m; return x; };

/** One turn of a wave from its overtones: [number, loudness]. */
const T = 2048; function wave(h: [number, number][], g: () => number) { const t = new Float32Array(T + 1); for (const [n, a] of h) { const p = g() * TAU, w = TAU * n / T; for (let i = 0; i < T; i++) t[i] += a * sin(w * i + p); } t[T] = t[0]; return t; }
/** Reads a wave at a pitch that may slide and tremble. */
function read(o: F, t: F, f: number, a: number, start: number, bend: (s: number) => number = () => 1) { let p = start * T, k = f * T / MR, b = 1; for (let i = 0; i < o.length; i++) { if (i % 48 === 0) b = bend(i / MR); p += k * b; while (p >= T) p -= T; const j = p | 0, u = p - j; o[i] += (t[j] * (1 - u) + t[j + 1] * u) * a; } }

// ---- the instruments: (pitch, seconds, loudness 0..1, dice, which of its two or three takes) => a stroke of about 1 at its peak
type Play = (m: number, s: number, v: number, g: () => number) => F;
const flute: Play = (m, s, v, g) => { const f = hz(m), w = wave([[1, 1], [2, .42 * v], [3, .2 * v], [4, .07], [5, .03]], g), o = room(s + .05); read(o, w, f, .8, 0, t => (1 - .012 * exp(-t / .022)) * (1 + .0045 * min(1, max(0, t - .12) / .2) * sin(TAU * 5.3 * t))); const a = once(puff(s + .05, g, .01, 9), 'bp', min(6500, f * 2.4), 1.1), c = once(puff(.05, g, .003, .014), 'bp', min(6000, f * 3), .9), n = o.length; for (let i = 0; i < n; i++) { const t = i / MR; o[i] = (o[i] * (1 - exp(-t / .016)) * (1 + .1 * min(1, max(0, t - .12) / .2) * sin(TAU * 5.3 * t - .8)) + a[i] * .1) * min(1, (n - i) / (.045 * MR)); } return mix(o, c, .22); };
/** Drawbars 16', 5 1/3', 8', 4', 2 2/3'; the wave is an octave down, the cabinet turns later. */
const drawbars: Play = (() => { const made = new Map<number, F>(); return (m: number, s: number, _v: number, g: () => number) => { let w = made.get(m); if (!w) made.set(m, w = wave([[1, .55], [3, .45], [2, 1], [4, .5], [6, .2], [8, .12]], rand(9))); const o = room(s + .06); read(o, w, hz(m) / 2, .5, (m * .37) % 1); mix(o, once(puff(.006, g, .0003, .002), 'lp', 5000), .12); return soften(o, .012, .055); }; })();
/** Real instruments, one note at a time (tools/sound/instruments.py), as they arrive from the page. */
const tapes = new Map<string, { x: Int16Array; notes: { what: string | number; at: number; n: number }[] }>();
export function learn(name: string, x: F) { const t = (BAND as unknown as Record<string, { first: number; notes: [string | number, number, number][] }>)[name]; if (!t) return; let k = 0; while (k < x.length && (x[k] < 0 ? -x[k] : x[k]) <= .1) k++; const off = k / MR - t.first; tapes.set(name, { x: Int16Array.from(x, v => max(-32767, min(32767, v * 32767))), notes: t.notes.map(([what, at, len]) => ({ what, at: round((at + off) * MR), n: round(len * MR) })) }); }
/** A stretch of tape at another speed, read through four points at a time. */
function reel(x: Int16Array, at: number, n: number, step: number, len: number) { const o = new Float32Array(max(1, min(len, floor((n - 3) / step)))); for (let i = 0, p = at + 1; i < o.length; i++, p += step) { const j = p | 0, u = p - j, a = x[j - 1], b = x[j], c = x[j + 1], d = x[j + 2]; o[i] = (b + .5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))) / 32767; } return o; }
/** The nearest recorded note, now and then the one beside it; `off` = how fast it is damped at the end. */
const taped = (name: string, gain: number, off: number): Play => (m, s, _v, g) => { const t = tapes.get(name); if (!t) throw new Error('shop: no ' + name); const l = t.notes.slice().sort((a, b) => abs(+a.what - m) - abs(+b.what - m)), q = l[1] && abs(+l[1].what - m) < 3 && g() < .4 ? l[1] : l[0], o = reel(t.x, q.at, q.n, 2 ** ((m - +q.what) / 12), round((s + off) * MR)), e = min(o.length, round(off * MR)), n = o.length; for (let i = 0; i < n; i++) o[i] *= gain; for (let i = 0; i < e; i++) o[n - 1 - i] *= .5 - .5 * cos(Math.PI * i / e); return o; };
/** A real skin or stick, one of its takes. */
const struck = (what: string, rate = 1) => (g: () => number) => { const t = tapes.get('skins'); if (!t) throw new Error('shop: no skins'); const l = t.notes.filter(n => n.what === what), q = l[g() * l.length | 0]; return reel(t.x, q.at, q.n, rate, 1e9); };
const reedy = taped('accordion', 1.9, .045), gutstring = taped('nylon', 2, .09), steel = taped('electric', 2, .08), hammers = taped('piano', 1.9, .06), fingers = taped('bass', 2, .06);
const TUNED: Record<string, Play | undefined> = { accordion: reedy, button: reedy, requinto: gutstring, nylon: gutstring, bajo: (m, s, v, g) => mix(steel(m, s, v, g), steel(m + 12, s, v, g), .5, .004), chop: steel, guitar: steel, bass: fingers, upright: fingers, piano: hammers, keys: hammers, flute, organ: drawbars };
/** Skins, sticks and seeds. */
const skin = (f: number, d: number, slap: number, tone: number, len = .5) => (g: () => number) => { const o = modes(room(len), [[f, 1, d], [f * 1.02, .3, d * .8], [f * 1.59, .5 * tone, d * .55], [f * 2.14, .4 * tone, d * .42], [f * 2.65, .25 * tone, d * .3], [f * 3.6, .16 * tone, d * .2]], g); mix(o, once(puff(.05, g, .0004, .006), 'bp', 1500, .5), slap); return even(soften(o, .0006, .03)); };
/** A stick drawn over ribs: so many ticks, a little faster towards the end. */
const scrape = (len: number, n: number, f: number) => (g: () => number) => { const o = room(len + .03); for (let k = 0; k < n; k++) { const u = (k + g() * .3) / n, a = .4 + .6 * sin(Math.PI * min(1, u * .8 + .25)); mix(o, modes(once(puff(.012, g, .0002, .0018), 'bp', f, .7), [[f * .82, .22, .008], [f * 1.31, .16, .006]], g), a * (.7 + g() * .6), len * u ** .92); } return even(soften(o, .0005, .01)); };
const seeds = (len: number, up: number, down: number, f: number) => (g: () => number) => even(soften(once(once(puff(len, g, up, down), 'hp', f), 'pk', f * 1.5, 1.2, 5), .001, .01));
const DRUM: Record<string, (g: () => number) => F> = {
  congaOpen: struck('congaOpen'), congaMute: struck('congaMute'), congaHeel: g => { const o = struck('congaMute', .84)(g); return eq(o, 'lp', 1500, .7, 0, 0); }, congaSlap: g => even(mix(struck('congaMute', 1.32)(g), once(puff(.06, g, .0003, .011), 'bp', 2300, .8), .8)), bongo: struck('bongo'), bongoLow: struck('bongoLow'),
  guacharaca: scrape(.2, 17, 3300), guachaquita: scrape(.062, 7, 3700), maraca: struck('maraca'), hat: seeds(.07, .001, .013, 4600), clave: struck('clave'), shell: g => even(mix(modes(room(.09), [[880, .8, .05], [1740, 1, .045], [2950, .5, .03]], g), puff(.01, g, .0002, .0014), .5)), rim: g => even(mix(modes(room(.12), [[420, .8, .05], [1130, 1, .05], [1720, .6, .035]], g), puff(.012, g, .0002, .002), .6)),
  cowbell: g => even(mix(modes(room(.3), [[562, 1, .2], [845, .9, .18], [1420, .35, .1], [2210, .25, .07]], g), puff(.008, g, .0002, .0014), .5)), timbal: skin(318, .24, 1.2, 1.3, .3), snare: g => even(mix(skin(196, .1, .8, .8, .2)(g), once(puff(.16, g, .0006, .045), 'hp', 1300), .7)),
  kick: g => { const o = room(.3); let p = 0; for (let i = 0; i < o.length; i++) { const t = i / MR; p += TAU * (52 + 95 * exp(-t * 40)) / MR; o[i] = sin(p) * exp(-t * 15); } return soften(mix(o, once(puff(.02, g, .0004, .003), 'lp', 2500), .25), .0005, .02); }
};
/** The cabinet turns: slow, a little louder and sharper each time the horn comes round. Whole turns to a loop. */
function turning(x: F, rate: number) { const n = x.length, c = x.slice(), k = TAU * round(rate * n / MR) / n; for (let i = 0; i < n; i++) { const s = sin(k * i), d = 14 + 9 * s, j = d | 0, u = d - j; let a = i - j; if (a < 0) a += n; const b = a ? a - 1 : n - 1; x[i] = (c[a] * (1 - u) + c[b] * u) * (.84 + .16 * cos(k * i + .5)); } return x; }
const tremble = (x: F, rate: number, deep: number) => { const n = x.length, k = TAU * round(rate * n / MR) / n; for (let i = 0; i < n; i++) x[i] *= 1 - deep * (.5 + .5 * sin(k * i)); return x; };
const BUS: Record<string, ((x: F) => void) | undefined> = { bajo: x => { eq(x, 'pk', 190, 2, 4); eq(x, 'pk', 2400, 1, 3); }, chop: x => { eq(x, 'lp', 3000); eq(x, 'hp', 200); }, guitar: x => { eq(x, 'lp', 4200, .7); tremble(x, 5.6, .24); }, organ: x => { turning(x, .9); eq(x, 'lp', 4200); }, piano: x => { eq(x, 'pk', 1800, .8, 3); }, bass: x => { eq(x, 'lp', 1500); } };

/** Little loudspeakers: lowest and highest note they manage, where the cone breaks up, how hard they are driven, how much shop one hears. */
const SPEAKER: Record<Style, { from: number; to: number; honk: number; push: number; wet: number }> = { cumbia: { from: 165, to: 5600, honk: 1500, push: 1.5, wet: .2 }, bolero: { from: 185, to: 4300, honk: 1150, push: 1.1, wet: .27 }, norteno: { from: 175, to: 5200, honk: 1700, push: 1.6, wet: .18 }, salsa: { from: 150, to: 6000, honk: 1350, push: 1.4, wet: .22 }, oldies: { from: 160, to: 4700, honk: 1000, push: 1.3, wet: .26 } };
/** The bare walls of a small shop: a few single echoes, then a short cloud. */
function shop(x: F, wet: number) {
  const n = x.length, y = new Float32Array(n), dry = x.slice(), run = round(1.1 * MR), T = [.0031, .0067, .0113, .0174, .0231], G = [.5, -.42, .36, .3, -.24]; for (let k = 0; k < 5; k++) { const d = round(T[k] * MR); for (let i = 0; i < n; i++) y[i] += dry[i >= d ? i - d : i - d + n] * G[k] * .55; }
  for (const [s, side] of [[.0297, 1], [.0371, -1], [.0411, 1], [.0437, -1]]) { const d = round(s * MR), l = new Float32Array(d), back = 10 ** (-3 * s / .42); let p = 0, z = 0; for (let i = n - run; i < n * 2; i++) { const q = i % n, v = l[p]; z += .42 * (v - z); l[p] = dry[q] + z * back; if (++p === d) p = 0; if (i >= n) y[q] += v * side * .22; } }
  for (const s of [.0051, .0017]) { const d = round(s * MR), l = new Float32Array(d); let p = 0; for (let i = n - run; i < n * 2; i++) { const q = i % n, a = i < n ? dry[q] * .3 : y[q], v = l[p], o = v - .6 * a; l[p] = a + v * .6; if (++p === d) p = 0; if (i >= n) y[q] = o; } }
  eq(y, 'lp', 3000, .6); eq(y, 'hp', 220); for (let i = 0; i < n; i++) x[i] = dry[i] * (1 - wet * .45) + y[i] * wet * 1.5; return x;
}
/** One loop, .1 RMS. `raw`: the band alone, without loudspeaker and shop, for checking. `only`: one voice, and with `raw` at the loudness it has in the band. */
export function song(style: Style, raw = false, only = ''): F {
  const S = SONGS[style](), L = round(S.bars * S.beats * 60 / S.bpm * MR), out = new Float32Array(L), beat = L / MR / (S.bars * S.beats), g = rand(style.length * 101 + 7), takes = new Map<string, F[]>(), buses = new Map<string, F>();
  for (const p of S.parts) {
    if (only && p.voice !== only) continue; const tuned = TUNED[p.voice], late = (p.late ?? 0) / 1000; let bus: F = out; if (tuned && BUS[p.voice]) { bus = buses.get(p.voice) ?? new Float32Array(L); buses.set(p.voice, bus); } 
    for (const [b, m, d, v] of p.notes) { // hands are not clocks: a few milliseconds, a little louder and softer; a struck thing has three takes, a held note two
      const s = d * beat * (tuned ? .97 : 1), key = tuned ? `${p.voice} ${m} ${round(s * 50)}` : p.voice, n = tuned ? 2 : 4; let l = takes.get(key); if (!l) takes.set(key, l = []); const k = g() * n | 0; let x = l[k]; if (!x) x = l[k] = tuned ? tuned(m, s, v, g) : DRUM[p.voice](g); lay(bus, x, b * beat + late + (g() - .5) * .011, p.gain * v * (.92 + g() * .16)); }
  }
  for (const [n, b] of buses) { BUS[n]!(b); for (let i = 0; i < L; i++) out[i] += b[i]; } const c = SPEAKER[style]; if (!raw) { level(out, .16); for (let i = 0; i < L; i++) out[i] = tanh(out[i] * c.push + .05) - .04996; eq(out, 'hp', c.from, 1.05); eq(out, 'hp', c.from * .8, .7); eq(out, 'pk', c.honk, 1.1, 3.5); eq(out, 'pk', c.honk * 2.3, 1.8, 3); eq(out, 'lp', c.to, .8); eq(out, 'lp', c.to * 1.15, .6); shop(out, c.wet); }
  if (only && raw) return out; level(out, .1); for (let i = 0; i < L; i++) { const v = out[i], a = v < 0 ? -v : v; if (a > .4) out[i] = (v < 0 ? -1 : 1) * (.4 + .2 * tanh((a - .4) / .2)); } return out;
}
function level(x: F, to: number) { let s = 0; for (const v of x) s += v * v; const k = to / Math.sqrt(s / x.length + 1e-12); for (let i = 0; i < x.length; i++) x[i] *= k; return x; }
/** One stroke of one instrument, for tuning them. */
export const stroke = (voice: string, m: number, s: number): F => { const g = rand(3); return TUNED[voice]?.(m, s, .8, g) ?? DRUM[voice](g); }, voices = { tuned: Object.keys(TUNED), drums: Object.keys(DRUM) };
