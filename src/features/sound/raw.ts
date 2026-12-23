/** What the worked-out sounds are made of: noise, filters, rings, engines, reeds. Used by bake.ts and street.ts, in the worker: no DOM. */
import { PER_M, R } from './rates';
export const TAU = Math.PI * 2;
export type Sound = Float32Array[]; type F = Float32Array;
export const rand = (seed: number) => () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const buf = (s: number, r = R) => new Float32Array(Math.round(s * r)), each = (x: F, f: (t: number, i: number) => number, r = R) => { for (let i = 0; i < x.length; i++) x[i] = f(i / r, i); return x; };
export const add = (x: F, y: F, at = 0, g = 1, r = R) => { const o = Math.round(at * r); for (let i = Math.max(0, -o); i < y.length && i + o < x.length; i++) x[i + o] += y[i] * g; return x; };
export const peak = (x: F, p = .8) => { let m = 1e-9; for (const v of x) m = Math.max(m, Math.abs(v)); m = p / m; for (let i = 0; i < x.length; i++) x[i] *= m; return x; };
export const rms = (p = .1, ...c: F[]) => { let s = 0, n = 0; for (const x of c) { for (const v of x) s += v * v; n += x.length; } const m = p / Math.sqrt(s / n + 1e-18); for (const x of c) for (let i = 0; i < x.length; i++) x[i] *= m; return c; };
/** One second-order filter over a whole buffer. */
export function eq(x: F, type: 'lp' | 'hp' | 'bp' | 'pk' | 'hs', f: number, q = .707, db = 0, r = R): F {
  const w = TAU * Math.min(f, r * .49) / r, c = Math.cos(w), al = Math.sin(w) / (2 * q), A = 10 ** (db / 40); let b0, b1, b2, a0 = 1 + al, a1 = -2 * c, a2 = 1 - al;
  if (type === 'lp') { b0 = b2 = (1 - c) / 2; b1 = 1 - c; } else if (type === 'hp') { b0 = b2 = (1 + c) / 2; b1 = -1 - c; } else if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; } else if (type === 'pk') { b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a2 = 1 - al / A; }
  else { const s = 2 * Math.sqrt(A) * al; b0 = A * (A + 1 + (A - 1) * c + s); b1 = -2 * A * (A - 1 + (A + 1) * c); b2 = A * (A + 1 + (A - 1) * c - s); a0 = A + 1 - (A - 1) * c + s; a1 = 2 * (A - 1 - (A + 1) * c); a2 = A + 1 - (A - 1) * c - s; }
  b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y; } return x;
}
export const white = (s: number, g: () => number, r = R) => each(buf(s, r), () => g() * 2 - 1, r);
export const pink = (s: number, g: () => number) => { let a = 0, b = 0, c = 0, d = 0, e = 0, f = 0; return each(buf(s), () => { const w = g() * 2 - 1; a = .99886 * a + w * .0555179; b = .99332 * b + w * .0750759; c = .969 * c + w * .153852; d = .8665 * d + w * .3104856; e = .55 * e + w * .5329522; f = -.7616 * f - w * .016898; return (a + b + c + d + e + f + w * .5362) * .11; }); };
/** Slow wandering between 0 and 1 with about `hz` turns a second. */
export const drift = (s: number, hz: number, g: () => number) => { const n = Math.ceil(s * hz) + 3, k = Float32Array.from({ length: n }, () => g()); return each(buf(s), t => { const u = t * hz, i = u | 0, f = u - i, q = f * f * (3 - 2 * f); return k[i] * (1 - q) + k[i + 1] * q; }); };
export const mul = (x: F, y: F, lo = 0, hi = 1) => { for (let i = 0; i < x.length; i++) x[i] *= lo + (hi - lo) * y[i]; return x; };
/** Folds the end over the start, so that the loop has no seam. */
export const seam = (x: F, s = .25) => { const n = Math.round(s * R), m = x.length - n, y = x.slice(0, m); for (let i = 0; i < n; i++) { const a = i / n * Math.PI / 2; y[i] = x[i] * Math.sin(a) + x[m + i] * Math.cos(a); } return y; };
/** Something struck: [frequency, loudness, seconds to fall by 60 dB] for each way it rings, plus the click of the blow. */
export const ring = (s: number, modes: number[][], g: () => number, click = 0, clickHz = 3000, soft = .0006) => { const x = buf(s); for (const [f, a, d] of modes) { const p = g() * .5, k = 6.9 / d; for (let i = 0; i < x.length; i++) { const t = i / R; if (t > d * 1.4) break; x[i] += a * Math.sin(TAU * f * t + p) * Math.exp(-k * t) * Math.min(1, t / soft); } } if (click) add(x, eq(each(buf(.03), t => (g() * 2 - 1) * Math.exp(-t * 260)), 'lp', clickHz), 0, click); return x; };
export const burst = (s: number, g: () => number, up: number, down: number) => each(buf(s), t => (g() * 2 - 1) * Math.min(1, t / up) * Math.exp(-Math.max(0, t - up) / down));
export const env = (x: F, up: number, down: number) => { const n = x.length; for (let i = 0; i < n; i++) x[i] *= Math.min(1, i / R / up, (n - 1 - i) / R / down); return x; };

/** What a street gives back: single echoes [seconds, loudness, side -1..1], then a cloud that dies away, its highs first. Energy 1. */
export function echo(s: number, seed: number, taps: number[][], cloud: number, from: number, rt: number, top: number, low?: [number, number]) {
  const o: F[] = []; for (const side of [-1, 1]) {
    const g = rand(seed + side), x = buf(s), n = white(s, g); for (const [t, a, p] of taps) add(x, eq(burst(.012, g, .0004, .0022), 'lp', top * 1.4), t + (g() - .5) * .0016, a * (1 + .55 * side * p));
    let y = 0; for (let i = 0; i < x.length; i++) { const t = i / R, k = 1 - Math.exp(-TAU * Math.max(350, top * Math.exp(-t / rt * 2.6)) / R); y += k * (n[i] - y); if (t > from) x[i] += y * cloud * Math.exp(-6.9 * (t - from) / rt) * Math.min(1, (t - from) / .02); }
    if (low) eq(x, 'pk', low[0], 1.1, low[1]); eq(x, 'hp', 70); for (let i = 0; i < 2400; i++) x[x.length - 1 - i] *= i / 2400; let e = 0; for (const v of x) e += v * v; e = 1 / Math.sqrt(e); for (let i = 0; i < x.length; i++) x[i] *= e; o.push(x);
  } return o;
}
/** The floor as the wheel feels it: 4000 samples a metre, 44 m, front and back wheel together. */
export function floor(seed: number, g: () => number, lay: (put: (at: number, deep: number, wide: number) => void) => void, grain: number) {
  const x = new Float32Array(44 * PER_M), L = x.length, put = (at: number, deep: number, wide: number) => { const n = Math.round(wide * PER_M) | 1, o = Math.round(at * PER_M); for (let i = 0; i < n; i++) { const u = i / n; x[(o + i + L * 2) % L] += deep * Math.sin(TAU * u) * (1 - u) * 1.6; } };
  lay((at, d, w) => { put(at, d, w); put(at + 1.12, d * .75, w); }); let y = 0; for (let i = 0; i < L; i++) { y += .25 * ((g() * 2 - 1) - y); x[i] += y * grain; } return [peak(x, .8)];
}
/** A petrol engine: `n` firings in two turns, none quite like the others, over the hiss of the exhaust and the clatter on top of the block; 2 s at 1000 rpm, whole turns, so it loops. */
export function engine(seed: number, n: number, rough: number, deep: number, top: number, knock = 0) {
  const g = rand(seed), turns = 32, s = turns * 60 / 1000, x = buf(s), L = x.length, q = Array.from({ length: n }, () => [1 + (g() - .5) * rough, (g() - .5) * rough * .25]), fire = turns / 2 * n, hiss = new Float32Array(L);
  for (let k = 0; k < fire; k++) { const [a, d] = q[k % n], at = (k + d + (g() - .5) * .16) / fire * L | 0, one = a * (1 + (g() - .5) * (rough + .35)), m = .05 * R | 0, w = .8 + g() * .4; for (let i = 0; i < m; i++) { const t = i / R, j = (at + i + L) % L, r = g() - .5; x[j] += one * (Math.sin(TAU * deep * w * t) * Math.exp(-t * 95) + .4 * Math.sin(TAU * deep * 2.7 * t + 1) * Math.exp(-t * 150) + r * 1.5 * Math.exp(-t * 120)); hiss[j] += one * r * Math.exp(-t * 60) + (knock ? knock * one * (g() - .5) * 5 * Math.exp(-t * 520) : 0); } }
  const twice = (v: F) => { const y = new Float32Array(L * 2); y.set(v); y.set(v, L); return y; }, y = twice(x); eq(y, 'lp', top, .7); eq(y, 'hp', 38); eq(y, 'pk', 310, .9, 5); const h = twice(hiss); eq(h, 'bp', 1700, .45); eq(h, 'hs', 3500, .7, -5); rms(.1, y); rms(knock ? .055 : .036, h); add(y, h); return rms(.1, y.slice(L));      // filtered twice round: the seam stays clean
}
/** Metal that sings under a rubbing load: noise through sharp resonances, never a pure note. */
export const sing = (s: number, g: () => number, notes: number[][]) => { const o = buf(s); for (const [f, a, q] of notes) add(o, rms(.1, eq(eq(white(s, g), 'bp', f, q), 'bp', f, q * .6))[0], 0, a); return o; };
/** A tone from its overtones, with a formant of the horn that makes it. */
export const reed = (s: number, notes: number[], g: () => number, up: number, down: number, fm: number, bright = .9, air = .02) => { const x = buf(s); for (const f of notes) for (let h = 1; h * f < 7000 && h < 34; h++) { const a = h ** -bright * (1 + 2.2 / (1 + ((h * f - fm) / (fm * .4)) ** 2)), p = g() * TAU, w = 1 + (g() - .5) * .0006; for (let i = 0; i < x.length; i++) { const t = i / R; x[i] += a * Math.sin(TAU * f * h * w * t + p); } } if (air) add(x, eq(white(s, g), 'bp', fm * 1.6, .8), 0, air * 12); return env(x, up, down); };
export const gliss = (s: number, f: (t: number) => number, h: number[], r = R) => { const x = buf(s, r); let p = 0; for (let i = 0; i < x.length; i++) { p += TAU * f(i / r) / r; for (let k = 0; k < h.length; k++) x[i] += h[k] * Math.sin(p * (k + 1)); } return x; };
