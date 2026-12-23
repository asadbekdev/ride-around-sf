/** Nobody parks on a cable car's track. Runs in the worker that sets down the parked cars (cars/build.ts); tracks.json is written by tools/cablecar/track.py. */
import tracks from './tracks.json';
/** For the square of 256 m whose corner is x0, z0: says whether a car (middle, and which way it looks) would stand in the way of a cable car. */
export function inTheWay(x0: number, z0: number, room = 2.6): ((x: number, z: number, yaw: number) => boolean) | null {
  const near: number[] = []; for (const t of tracks) for (let i = 0; i + 3 < t.length; i += 2) { const ax = t[i] / 10, az = t[i + 1] / 10, bx = t[i + 2] / 10, bz = t[i + 3] / 10; if (Math.max(ax, bx) < x0 - 3 || Math.min(ax, bx) > x0 + 259 || Math.max(az, bz) < z0 - 3 || Math.min(az, bz) > z0 + 259) continue; near.push(ax, az, bx - ax, bz - az, 1 / ((bx - ax) ** 2 + (bz - az) ** 2 || 1)); }
  const at = (x: number, z: number, room: number) => { for (let i = 0; i < near.length; i += 5) { const px = x - near[i], pz = z - near[i + 1], u = Math.min(1, Math.max(0, (px * near[i + 2] + pz * near[i + 3]) * near[i + 4])), dx = px - near[i + 2] * u, dz = pz - near[i + 3] * u; if (dx * dx + dz * dz < room * room) return true; } return false; };
  return near.length ? (x, z, yaw) => { const s = Math.sin(yaw) * 1.9, c = Math.cos(yaw) * 1.9; return at(x, z, room) || at(x + s, z + c, room - .35) || at(x - s, z - c, room - .35); } : null;
}
