/** Nobody parks on a streetcar's track. For the worker that sets down the parked cars (cars/build.ts), like ../cablecar/clear.ts; tracks.json is written by tools/streetcar/track.py. */
import tracks from './tracks.json';
/** For the square of 256 m whose corner is x0, z0: says whether a car (middle, and which way it looks) would be touched by a streetcar. */
export function inTheWay(x0: number, z0: number, room = 2.42): ((x: number, z: number, yaw: number) => boolean) | null {
  const l: number[] = []; for (const t of tracks) for (let i = 0; i + 3 < t.length; i += 2) { const ax = t[i] / 10, az = t[i + 1] / 10, bx = t[i + 2] / 10, bz = t[i + 3] / 10; if (Math.max(ax, bx) < x0 - 4 || Math.min(ax, bx) > x0 + 260 || Math.max(az, bz) < z0 - 4 || Math.min(az, bz) > z0 + 260) continue; l.push(ax, az, bx - ax, bz - az, 1 / ((bx - ax) ** 2 + (bz - az) ** 2 || 1)); }
  const at = (x: number, z: number) => { for (let i = 0; i < l.length; i += 5) { const px = x - l[i], pz = z - l[i + 1], u = Math.min(1, Math.max(0, (px * l[i + 2] + pz * l[i + 3]) * l[i + 4])), dx = px - l[i + 2] * u, dz = pz - l[i + 3] * u; if (dx * dx + dz * dz < room * room) return true; } return false; };
  return l.length ? (x, z, yaw) => { const s = Math.sin(yaw) * 1.9, c = Math.cos(yaw) * 1.9; return at(x, z) || at(x + s, z + c) || at(x - s, z - c); } : null;
}
