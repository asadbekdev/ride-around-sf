/** A route as it travels in the address of the game (#ride=..): its line, its turns, its name. The route page (https://ridearoundsf.com/routes/) writes it, the game reads it. What stands behind the # never leaves the browser. */
export interface Turn { /** Metres from the start. */ d: number; /** Radians, clockwise from straight on. */ angle: number; /** The street it goes on along, or ''. */ name: string }
export interface Way { name: string; /** Metres of climbing in all. */ climb: number; n: number; x: Float64Array; z: Float64Array; /** Metres from the start, for every point. */ d: Float64Array; len: number; turns: Turn[]; /** Metres after which one begins: somebody started from a stop on the way. */ from: number }
/** What encode() wants; k: the point at which it turns. */
export interface Line { name: string; climb: number; x: number[]; z: number[]; turns: { k: number; angle: number; name: string }[] }

/** Points in steps of half a metre, turns in steps of two degrees; the last byte is a check, because messengers like to cut long links. */
const UNIT = 2, TURN = 90 / Math.PI, EDGE = 9000, MOST = 20000, sum = (b: ArrayLike<number>, n: number) => { let s = 7; for (let k = 0; k < n; k++) s = (s * 31 + b[k]) % 251; return s; };

export function encode(l: Line, from = 0): string {
  const o: number[] = [1], num = (v: number) => { while (v > 127) { o.push(v & 127 | 128); v = Math.floor(v / 128); } o.push(v); }, both = (v: number) => num(v < 0 ? -v * 2 - 1 : v * 2), text = (s: string) => { const b = new TextEncoder().encode(s.slice(0, 80)); num(b.length); o.push(...b); };
  text(l.name); num(Math.max(0, Math.round(l.climb))); num(l.x.length); let px = 0, pz = 0; for (let k = 0; k < l.x.length; k++) { const x = Math.round(l.x[k] * UNIT), z = Math.round(l.z[k] * UNIT); both(x - px); both(z - pz); px = x; pz = z; }
  const names = [...new Set(l.turns.map(t => t.name))]; num(names.length); names.forEach(text); num(l.turns.length); let k = 0; for (const t of l.turns) { num(t.k - k); k = t.k; both(Math.round(t.angle * TURN)); num(names.indexOf(t.name)); }
  o.push(sum(o, o.length)); let s = ''; for (const b of o) s += String.fromCharCode(b); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') + (from > 1 ? `,${Math.round(from)}` : '');
}
/** Null for anything that is not a whole route. */
export function decode(code: string): Way | null {
  try {
    const [body, late] = code.split(','), s = atob(body.replace(/-/g, '+').replace(/_/g, '/')), b = Uint8Array.from(s, c => c.charCodeAt(0)), end = b.length - 1; if (end < 8 || b[0] !== 1 || sum(b, end) !== b[end]) return null;
    let i = 1; const num = () => { let v = 0, f = 1; for (;;) { if (i >= end) throw 0; const q = b[i++]; v += (q & 127) * f; if (q < 128) return v; f *= 128; } }, both = () => { const v = num(); return v % 2 ? -(v + 1) / 2 : v / 2; }, text = () => { const n = num(); if (i + n > end) throw 0; const t = new TextDecoder().decode(b.subarray(i, i + n)); i += n; return t; };
    const name = text(), climb = num(), n = num(); if (n < 2 || n > MOST) return null; const x = new Float64Array(n), z = new Float64Array(n), d = new Float64Array(n); let px = 0, pz = 0;
    for (let k = 0; k < n; k++) { x[k] = (px += both()) / UNIT; z[k] = (pz += both()) / UNIT; if (Math.abs(x[k]) > EDGE || Math.abs(z[k]) > EDGE) return null; if (k) d[k] = d[k - 1] + Math.hypot(x[k] - x[k - 1], z[k] - z[k - 1]); }
    const names = Array.from({ length: num() }, text), turns: Turn[] = []; let k = 0; for (let q = num(); q > 0; q--) { k += num(); const angle = both() / TURN, name = names[num()]; if (k >= n || name === undefined) return null; turns.push({ d: d[k], angle, name }); }
    const len = d[n - 1], from = Number(late ?? 0); return len < 20 ? null : { name, climb, n, x, z, d, len, turns, from: from > 0 && from < len - 20 ? from : 0 };
  } catch { return null; }
}
/** The point d metres along, and which way it goes there (dx, dz of length 1). */
export function at(w: Way, d: number) {
  let a = 0, b = w.n - 1; while (b - a > 1) { const m = a + b >> 1; if (w.d[m] <= d) a = m; else b = m; } while (a > 0 && w.d[b] - w.d[a] < .01) a--; while (b < w.n - 1 && w.d[b] - w.d[a] < .01) b++;
  const l = w.d[b] - w.d[a] || 1, f = Math.min(1, Math.max(0, (d - w.d[a]) / l)), dx = (w.x[b] - w.x[a]) / l, dz = (w.z[b] - w.z[a]) / l; return { x: w.x[a] + dx * f * l, z: w.z[a] + dz * f * l, dx, dz };
}
/** The nearest place on the way between a and b metres. Somebody on the move, towards (hx, hz) of length 1, is on the part that goes that way: out and back on the same path are two different places. */
export function nearest(w: Way, x: number, z: number, a = 0, b = w.len, hx = 0, hz = 0) {
  let far = Infinity, best = Infinity, d = a, lo = 0, hi = w.n - 1; while (hi - lo > 1) { const m = lo + hi >> 1; if (w.d[m] <= a) lo = m; else hi = m; }
  for (let k = lo; k < w.n - 1 && w.d[k] <= b; k++) { const ax = w.x[k], az = w.z[k], dx = w.x[k + 1] - ax, dz = w.z[k + 1] - az, l = w.d[k + 1] - w.d[k]; if (l < 1e-6) continue; const t = Math.min(Math.min(1, (b - w.d[k]) / l), Math.max(Math.max(0, (a - w.d[k]) / l), ((x - ax) * dx + (z - az) * dz) / (l * l))), q = Math.hypot(x - ax - dx * t, z - az - dz * t), c = q - (dx * hx + dz * hz) / l * 5; if (c < best - .01) { best = c; far = q; d = w.d[k] + t * l; } }
  return { d, far };
}
