/** The air over the city, worked out on the CPU: where the sun stands, how the air scatters its light, and the small table of sky colours every shader reads.
 *  Single scattering (Rayleigh, haze, ozone) plus the multiple-scattering term of Hillaire 2020. Lengths in km, light in units of the sun above the air = 1. */
const RG = 6360, RT = 6420, RAY = [.005802, .013558, .0331], OZO = [.00065, .001881, .000085], HAZE = .0052, HAZE_EXT = .0058, HR = 8, HH = 1.1, PI = Math.PI;
/** Sea fog keeps the light over the city a little blue-green, land a little warm: what the ground gives back. */
const LAND = [.17, .165, .15];
export type V3 = [number, number, number];
export const LAT = 37.77, LON = -122.44, /** 1 October: the clearest weeks of the year. */ DEC = -3.1 * PI / 180, NOON = 12 + (105 + LON) / -15 - .17;
/** Direction to the sun (x east, y up, z south) at a clock hour, Pacific daylight time. */
export function sunAt(hour: number, out: V3 = [0, 0, 0]): V3 {
  const H = (hour - NOON) / 12 * PI, la = LAT * PI / 180, s = Math.sin(DEC), c = Math.cos(DEC), up = Math.sin(la) * s + Math.cos(la) * c * Math.cos(H), north = Math.cos(la) * s - Math.sin(la) * c * Math.cos(H), east = -c * Math.sin(H);
  out[0] = east; out[1] = up; out[2] = -north; return out;
}
const TH = 32, TM = 128, trans = new Float32Array(TH * TM * 3), MH = 12, MM = 32, multi = new Float32Array(MH * MM * 3); let ready = false;
const exitDist = (r: number, mu: number, R: number) => { const d = r * r * (mu * mu - 1) + R * R; return d < 0 ? -1 : -r * mu + Math.sqrt(d); }, hitsGround = (r: number, mu: number) => mu < 0 && r * r * (mu * mu - 1) + RG * RG >= 0;
const ozone = (h: number) => Math.max(0, 1 - Math.abs(h - 25) / 15);
// mu is stored so that the horizon, where everything happens, gets most of the table
const muOf = (v: number) => { const s = v * 2 - 1; return Math.sign(s) * s * s; }, vOf = (mu: number) => (Math.sign(mu) * Math.sqrt(Math.abs(mu)) + 1) / 2;
function tables() {
  for (let i = 0; i < TH; i++) for (let j = 0; j < TM; j++) {
    const h = (i / (TH - 1)) ** 2 * (RT - RG - .01) + .001, r = RG + h, mu = muOf(j / (TM - 1)), o = (i * TM + j) * 3; if (hitsGround(r, mu)) { trans[o] = trans[o + 1] = trans[o + 2] = 0; continue; }
    const L = exitDist(r, mu, RT), n = 40; let R = 0, M = 0, O = 0; for (let k = 0; k < n; k++) { const a = (k / n) ** 2 * L, b = ((k + 1) / n) ** 2 * L, t = (a + b) / 2, y = Math.sqrt(r * r + t * t + 2 * r * mu * t) - RG; R += Math.exp(-y / HR) * (b - a); M += Math.exp(-y / HH) * (b - a); O += ozone(y) * (b - a); }
    for (let c = 0; c < 3; c++) trans[o + c] = Math.exp(-(RAY[c] * R + HAZE_EXT * M + OZO[c] * O));
  }
  const T: V3 = [0, 0, 0], N = 32, S = 16;
  for (let i = 0; i < MH; i++) for (let j = 0; j < MM; j++) {
    const r0 = RG + (i / (MH - 1)) ** 2 * (RT - RG - .1) + .01, ms = muOf(j / (MM - 1)), ss = Math.sqrt(1 - ms * ms), L = [0, 0, 0], F = [0, 0, 0];
    for (let q = 0; q < N; q++) {
      const z = 1 - (2 * q + 1) / N, s = Math.sqrt(1 - z * z), a = q * 2.399963, dx = Math.cos(a) * s, g = hitsGround(r0, z), len = g ? -r0 * z - Math.sqrt(r0 * r0 * (z * z - 1) + RG * RG) : exitDist(r0, z, RT), t3 = [1, 1, 1];
      for (let k = 0; k < S; k++) {
        const t = (k + .3) / S * len, dt = len / S, x = dx * t, y = r0 + z * t, w = Math.sin(a) * s * t, r = Math.sqrt(x * x + y * y + w * w), h = r - RG, dR = Math.exp(-h / HR), dM = Math.exp(-h / HH), oz = ozone(h); sunT(h, (x * ss + y * ms) / r, T);
        for (let c = 0; c < 3; c++) { const sc = RAY[c] * dR + HAZE * dM, ex = RAY[c] * dR + HAZE_EXT * dM + OZO[c] * oz + 1e-9, st = Math.exp(-ex * dt), w2 = t3[c] * (1 - st) / ex * sc; L[c] += w2 * T[c] / (4 * PI); F[c] += w2; t3[c] *= st; }
      }
      if (g) { const x = dx * len, y = r0 + z * len, r = Math.sqrt(x * x + y * y + (Math.sin(a) * s * len) ** 2), m = (x * ss + y * ms) / r; if (m > 0) { sunT(0, m, T); for (let c = 0; c < 3; c++) L[c] += t3[c] * T[c] * m * LAND[c] / PI; } }
    }
    for (let c = 0; c < 3; c++) multi[(i * MM + j) * 3 + c] = L[c] / N / (1 - Math.min(.9, F[c] / N));
  }
  ready = true;
}
/** How much of the sun reaches height h (km) when it stands at cos(zenith) mu there. */
export function sunT(h: number, mu: number, out: V3): V3 {
  const u = Math.sqrt(Math.max(0, Math.min(1, h / (RT - RG)))) * (TH - 1), v = vOf(Math.max(-1, Math.min(1, mu))) * (TM - 1), i = Math.min(TH - 2, u | 0), j = Math.min(TM - 2, v | 0), f = u - i, g = v - j, a = (i * TM + j) * 3, b = a + TM * 3;
  for (let c = 0; c < 3; c++) out[c] = (trans[a + c] * (1 - g) + trans[a + 3 + c] * g) * (1 - f) + (trans[b + c] * (1 - g) + trans[b + 3 + c] * g) * f; return out;
}
function many(h: number, mu: number, out: V3) {
  const u = Math.sqrt(Math.max(0, Math.min(1, h / (RT - RG)))) * (MH - 1), v = vOf(Math.max(-1, Math.min(1, mu))) * (MM - 1), i = Math.min(MH - 2, u | 0), j = Math.min(MM - 2, v | 0), f = u - i, g = v - j, a = (i * MM + j) * 3, b = a + MM * 3;
  for (let c = 0; c < 3; c++) out[c] = (multi[a + c] * (1 - g) + multi[a + 3 + c] * g) * (1 - f) + (multi[b + c] * (1 - g) + multi[b + 3 + c] * g) * f; return out;
}
/** The table: W columns by (1 - cos(azimuth from the sun)) / 2, H rows by sqrt(sin(height above the horizon)). rgb = sky without the haze's glow, a = the glow's strength (times GLOW colour and haze phase). */
export const SW = 40, SH = 56;
export interface Air { sky: Float32Array; /** Sun on a surface facing it, at street level. */ sun: V3; /** The same high up, on the clouds. */ high: V3; /** Colour of the haze's glow, largest part 1. */ glow: V3; /** Light from the whole upper sky on flat ground. */ flat: V3; /** Mean of the sky near the horizon. */ rim: V3 }
export const hazePhase = (c: number, g = .78) => 3 / (8 * PI) * (1 - g * g) * (1 + c * c) / ((2 + g * g) * Math.pow(1 + g * g - 2 * g * c, 1.5));
export function air(sun: V3, out?: Air): Air { const g = airs(sun, out); for (;;) { const r = g.next(); if (r.done) return r.value; } }
/** The same in 56 rows, a pause after each, so that a slowly moving sun can be worked out bit by bit over many frames. */
export function* airs(sun: V3, out?: Air): Generator<void, Air> {
  if (!ready) tables(); const o = out ?? { sky: new Float32Array(SW * SH * 4), sun: [0, 0, 0], high: [0, 0, 0], glow: [1, 1, 1], flat: [0, 0, 0], rim: [0, 0, 0] } as Air, r0 = RG + .06, S = 22, T: V3 = [0, 0, 0], M: V3 = [0, 0, 0], sy = sun[1], sh = Math.sqrt(Math.max(0, 1 - sy * sy)), sky = o.sky;
  sunT(.06, sy, o.sun); sunT(8, sy, o.high); const gl = [0, 0, 0]; o.flat.fill(0); o.rim.fill(0); let rn = 0;
  const mie = new Float32Array(SW * SH * 3);
  for (let j = 0; j < SH; j++) {
    const z = Math.min(.99999, (j / (SH - 1)) ** 2 + 1e-4), s = Math.sqrt(1 - z * z), len = exitDist(r0, z, RT);
    for (let i = 0; i < SW; i++) {
      const ca = 1 - 2 * i / (SW - 1), cs = z * sy + s * sh * ca, pr = 3 / (16 * PI) * (1 + cs * cs), t3 = [1, 1, 1], L = [0, 0, 0], G = [0, 0, 0]; // the sun in the x-y plane
      for (let k = 0; k < S; k++) {
        const a = (k / S) ** 2 * len, b = ((k + 1) / S) ** 2 * len, t = a + (b - a) * .45, dt = b - a, x = s * ca * t, y = r0 + z * t, w = s * Math.sqrt(Math.max(0, 1 - ca * ca)) * t, r = Math.sqrt(x * x + y * y + w * w), h = Math.max(0, r - RG), dR = Math.exp(-h / HR), dM = Math.exp(-h / HH), oz = ozone(h), ms = (x * sh + y * sy) / r; sunT(h, ms, T); many(h, ms, M);
        for (let c = 0; c < 3; c++) { const ex = RAY[c] * dR + HAZE_EXT * dM + OZO[c] * oz + 1e-9, st = Math.exp(-ex * dt), f = t3[c] * (1 - st) / ex; L[c] += f * (RAY[c] * dR * (T[c] * pr + M[c]) + HAZE * dM * M[c]); G[c] += f * HAZE * dM * T[c]; t3[c] *= st; }
      }
      const q = j * SW + i; for (let c = 0; c < 3; c++) { sky[q * 4 + c] = L[c]; mie[q * 3 + c] = G[c]; if (j > 14 && j < 40) gl[c] += G[c]; }
    }
    yield;
  }
  const gm = Math.max(gl[0], gl[1], gl[2], 1e-9); for (let c = 0; c < 3; c++) o.glow[c] = gl[c] / gm; const gs = o.glow[0] + o.glow[1] + o.glow[2] + 1e-6; for (let q = 0; q < SW * SH; q++) sky[q * 4 + 3] = (mie[q * 3] + mie[q * 3 + 1] + mie[q * 3 + 2]) / gs;
  // totals, for exposure, fog and the light the ground throws back
  for (let j = 0; j < SH; j++) { const z = (j / (SH - 1)) ** 2, dz = 2 * (j / (SH - 1)) / (SH - 1), s = Math.sqrt(1 - z * z); for (let i = 0; i < SW; i++) { const a0 = Math.acos(1 - 2 * Math.max(0, i - .5) / (SW - 1)), a1 = Math.acos(1 - 2 * Math.min(SW - 1, i + .5) / (SW - 1)), dA = 2 * (a1 - a0), q = (j * SW + i) * 4, ph = Math.min(1, hazePhase(z * sy + s * sh * (1 - 2 * i / (SW - 1)))); for (let c = 0; c < 3; c++) { const v = sky[q + c] + sky[q + 3] * o.glow[c] * ph; o.flat[c] += v * z * dz * dA; if (j > 6 && j < 16) { o.rim[c] += v * dA; if (!c) rn += dA; } } } }
  for (let c = 0; c < 3; c++) o.rim[c] /= rn; return o;
}
