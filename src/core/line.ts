/** A line through the city as other apps want it: degrees, heights, climb, the GPX file. For the way one has ridden (features/trail) and for the route page (https://ridearoundsf.com/routes/). Imports nothing, so that node can run it. */
const KX = 88106.15470887098, KZ = 110992.10220701229, LON = -122.4376, LAT = 37.77;
/** The city is measured in metres from Buena Vista: x to the east, z to the south. */
export const lonlat = (x: number, z: number): [number, number] => [LON + x / KX, LAT - z / KZ];
export const world = (lon: number, lat: number): [number, number] => [(lon - LON) * KX, (LAT - lat) * KZ];
const GRID = 10, WINDOW = 25;
/** Heights every 10 m or so, smoothed over 50 m (the survey has every kerb in it, a rider does not feel them), and what they add up to. D: metres from the start, Y: heights, of n points. `raw` and `h` have m values g metres apart, w of them are 25 m. */
export function ups(D: ArrayLike<number>, Y: ArrayLike<number>, n: number) {
  const d = D[n - 1], m = Math.max(2, Math.ceil(d / GRID) + 1), g = d / (m - 1) || 1, raw = new Float64Array(m), h = new Float64Array(m); for (let i = 0, k = 0; i < m; i++) { const s = i * g; while (k < n - 2 && D[k + 1] < s) k++; raw[i] = Y[k] + (Y[k + 1] - Y[k]) * Math.min(1, (s - D[k]) / (D[k + 1] - D[k] || 1)); }
  const w = Math.round(WINDOW / g); for (let i = 0; i < m; i++) { let s = 0, t = 0; const r = Math.min(w, i, m - 1 - i); for (let j = -r; j <= r; j++) { const f = r + 1 - Math.abs(j); s += raw[i + j] * f; t += f; } h[i] = s / t; }
  // a climb counts once it is 2 m high, so that a flat street does not add up to a hill
  let climb = 0, drop = 0, base = h[0], far = h[0], up = true; for (let i = 1; i < m; i++) { const v = h[i]; if (up ? v > far : v < far) far = v; else if (Math.abs(v - far) > 2) { if (up) climb += Math.max(0, far - base); else drop += Math.max(0, base - far); base = far; far = v; up = !up; } } if (up) climb += Math.max(0, far - base); else drop += Math.max(0, base - far);
  return { m, g, w, raw, h, climb, drop, /** The smoothed height s metres from the start. */ at: (s: number) => { const t = Math.min(m - 1, s / g), i = Math.min(m - 2, Math.floor(t)); return h[i] + (h[i + 1] - h[i]) * (t - i); } };
}
const safe = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/** GPX 1.1: one track with heights and without times. Without them Strava takes it for a route to ride, not for a ride one has done. */
export function gpx(t: { n: number; x: ArrayLike<number>; z: ArrayLike<number>; y: ArrayLike<number> }, name: string, link: string, by = 'Ride Around SF Routes'): string {
  const l: string[] = []; for (let k = 0; k < t.n; k++) { const [lon, lat] = lonlat(t.x[k], t.z[k]); l.push(`<trkpt lat="${lat.toFixed(6)}" lon="${lon.toFixed(6)}"><ele>${t.y[k].toFixed(1)}</ele></trkpt>`); }
  return `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="${by}" xmlns="http://www.topografix.com/GPX/1/1" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">\n<metadata><name>${safe(name)}</name><copyright author="OpenStreetMap contributors"><license>https://www.openstreetmap.org/copyright</license></copyright><link href="${safe(link)}"/></metadata>\n<trk><name>${safe(name)}</name><type>cycling</type><trkseg>\n${l.join('\n')}\n</trkseg></trk>\n</gpx>\n`;
}
/** The name of the file a line goes into. */
export const filed = (name: string) => `${name.normalize('NFD').replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').toLowerCase()}.gpx`;
/** Hands a file over: on a phone straight to an app, if the browser can do that, else as a download. False: the player changed his mind. */
export async function hand(file: File): Promise<boolean> {
  if (matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: [file] })) try { await navigator.share({ files: [file] }); return true; } catch (e) { if ((e as Error).name === 'AbortError') return false; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = file.name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 20000); return true;
}
