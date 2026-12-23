/** Light that moves through the streets at night: head lamps, tail lamps, the scooter's own. Whoever carries one puts it on this list every frame; features/light/lamps.ts paints them all, added up, into one small picture from above that every material of the city reads. */
export const HEAD = 0, TAIL = 1, OWN = 2, /** lit saloons of cable cars and streetcars */ ROOM = 3, /** numbers of one light: x, y, z; the way it looks: x, z; kind; strength 0..1; half its length (ROOM) */ STEP = 8, MOST = 96;
export const beams = { n: 1, a: new Float32Array(MOST * STEP) };
const set = (k: number, kind: number, x: number, y: number, z: number, fx: number, fz: number, power: number, long = 0) => { const o = k * STEP, a = beams.a; a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = fx; a[o + 4] = fz; a[o + 5] = kind; a[o + 6] = power; a[o + 7] = long; };
/** The list starts anew once it is painted. The first place always belongs to the scooter. */ export const clear = () => { beams.n = 1; };
export function put(kind: number, x: number, y: number, z: number, fx: number, fz: number, power: number, long = 0) { if (beams.n < MOST && power > .004) set(beams.n++, kind, x, y, z, fx, fz, power, long); }
/** The same for something whose turn stands in a quaternion: its lamps in front, its lit windows. */
export function tram(x: number, y: number, z: number, q: ArrayLike<number>, half: number, power: number) { const u = 2 * (q[0] * q[2] + q[3] * q[1]), v = 1 - 2 * (q[0] * q[0] + q[1] * q[1]), l = Math.hypot(u, v) || 1, fx = u / l, fz = v / l; put(HEAD, x + fx * half, y, z + fz * half, fx, fz, power); put(ROOM, x, y, z, fx, fz, power, half); }
export const own = (x: number, y: number, z: number, fx: number, fz: number, power: number) => set(0, OWN, x, y, z, fx, fz, power);
