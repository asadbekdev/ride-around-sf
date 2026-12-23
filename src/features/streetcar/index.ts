/** The old streetcars of the F line: Castro, Market Street, the Embarcadero, Fisherman's Wharf and back. line.ts knows the track, stops and timetable, sim.ts drives, draw.ts and paint.ts show the cars, crew.ts the people in them. See docs/streetcar.md.
 *  For others: they stand in ctx.traffic.trams while near the rider (type Tram in ../cars/traffic.ts) and so in ctx.traffic.cars, kind 'streetcar'; a stop being served is in ctx.traffic.halts; events 'doors' { x, z, kind, open } and 'streetcar-bell' { x, z, y, vx, vz, times }. */
import type { Ctx, Feature } from '../../core/types'; import { json } from '../../core/net'; import type { TileData } from '../../core/tile'; import type { Halt } from '../../core/guests'; import { lift } from '../../core/tile'; import { Track, type Land } from './line'; import { DOOR, Sim, type Streetcar } from './sim'; import { Show, type Look } from './draw'; import { Crew } from './crew'; import { night } from './paint'; import { inTheWay } from './clear';
const show = new Show(), tiles = new Map<number, TileData>(), key = (x: number, z: number) => (Math.floor(x / 256) + 2048) * 4096 + Math.floor(z / 256) + 2048, signals = import.meta.glob('../furniture/signals.ts'), BELL = { x: 0, y: 0, z: 0, vx: 0, vz: 0, times: 2 }, OPEN = { x: 0, z: 0, kind: 'streetcar' as const, open: true }, rider = { x: 0, z: 0, yaw: 0, speed: 0, on: true }, at = { x: 0, z: 0 }, NONE: any[] = [], Q = [0, 0, 0, 1], LOOK: Look = { coat: 0, roll: 0, doors: 0, brake: false, wheel: 0, front: 0, rear: 0, turn: 0, tip: 0 };
let track: Track | null = null, sim: Sim | null = null, crew: Crew | null = null, light: any = null, land: Land, traffic: any = null, on = false, ticks = 0, late = 0, lastTime = -1, alone = 0; const halts = new Map<Streetcar, Halt>();
const solid = (ctx: Ctx, c: Streetcar, yes: boolean) => { if (c.solid === yes) return; c.solid = yes; for (const o of c.circles) yes ? ctx.world.moving.add(o as any) : ctx.world.moving.delete(o as any); };
/** Yaw, then up the hill, then to the side -> Q. */
function turn(yaw: number, pitch: number, roll: number) { const a = Math.sin(yaw / 2), b = Math.cos(yaw / 2), c = Math.sin(-pitch / 2), d = Math.cos(-pitch / 2), e = Math.sin(roll / 2), f = Math.cos(roll / 2), x = b * c, y = a * d, z = -a * c, w = b * d; Q[0] = x * f + y * e; Q[1] = y * f - x * e; Q[2] = z * f + w * e; Q[3] = w * f - z * e; return Q; }
function run(dt: number, ctx: Ctx) { if (!sim || !on) return; sim.step(dt); if (ticks++ % 12) return; for (const c of sim.cars) solid(ctx, c, c.live && Math.abs(c.x - rider.x) < 80 && Math.abs(c.z - rider.z) < 80); }
/** The parked cars that src/features/cars leaves out for the tracks must not be bumped into either: their lines in the tile's obstacles get no width. */
function unpark(ctx: Ctx, d: TileData) { const n = (ctx.world.slot(d.x0 + 1, d.z0 + 1) as any)?.near; if (!n || n.tram) return; n.tram = true; const f = inTheWay(d.x0, d.z0), s = n.seg; if (f) for (let k = 0; k < n.who.length; k++) if (n.who[k] >= 0 && f((s[k * 4] + s[k * 4 + 2]) / 2, (s[k * 4 + 1] + s[k * 4 + 3]) / 2, Math.atan2(s[k * 4 + 2] - s[k * 4], s[k * 4 + 3] - s[k * 4 + 1]))) n.fat[k] = -99; }
/** A stop is served: tells everybody, and notes where people get on. */
function doors(ctx: Ctx, c: Streetcar, open: boolean) {
  const s = track!.stops[c.si], h = halts.get(c) ?? { x: 0, z: 0, yaw: 0, kind: 'streetcar' as const, waiting: 0 }, l: Halt[] = traffic.halts ??= []; halts.set(c, h); const k = l.indexOf(h); if (open) { h.x = c.x + c.sy * DOOR - c.cy * (s.side + .4); h.z = c.z + c.cy * DOOR + c.sy * (s.side + .4); h.yaw = c.yaw; h.waiting = (c.id * 7 + c.si * 3 + c.trip) % 4; if (k < 0 && Math.hypot(c.x - at.x, c.z - at.z) < 120) l.push(h); } else if (k >= 0) l.splice(k, 1);
  if (Math.hypot(c.x - at.x, c.z - at.z) < 160) { OPEN.x = c.x + c.sy * DOOR - c.cy * 1.3; OPEN.z = c.z + c.cy * DOOR + c.sy * 1.3; OPEN.open = open; ctx.emit('doors', OPEN); }
}
/** What the roll says: the end it is going to, or the part of town it runs through. Rows of ROLL in paint.ts. */
const roll = (c: Streetcar) => { const out = c.s < track!.n * .5 - 60; return out ? (c.k % 3 === 0 ? 2 : c.k % 3 === 1 ? 0 : 1) : c.k % 2 ? 3 : 4; };
export const feature: Feature = {
  name: 'streetcar',
  init(ctx) {
    ctx.wait(show.load(ctx)); for (const k in signals) signals[k]().then((m: any) => { light = m.light; }, () => {}); if (ctx.params.get('streetcars') === '0') return;
    land = { height: (x, z) => { const t = tiles.get(key(x, z)); return t ? t.height(x, z) : ctx.world.height(x, z); }, ground: (x, z) => { const t = tiles.get(key(x, z)); if (!t) return null; const c = t.surface(x, z); return t.height(x, z) + lift(c) - (c ? t.drop(x, z) : 0); } };
    ctx.wait(json(new URL('streetcar/line.json', document.baseURI)).then(d => Track.make(d, ctx.graph, land)).then(t => {
      track = t; for (const t of tiles.values()) track.tile(t.i, t.j, land); traffic = (ctx as any).traffic ??= {};
      sim = new Sim(track, { light: (n, e, t) => light ? light(n, e, t, ctx.graph) : 2, rider, at, get cars() { return traffic.cars ?? NONE; }, solids: ctx.world.moving as any, remove(c) { c.gone = true; }, doors: (c, open) => doors(ctx, c, open), live(c, yes) { const l = traffic.trams ??= [], k = l.indexOf(c); if (yes && k < 0) l.push(c); else if (!yes && k >= 0) l.splice(k, 1); if (!yes) solid(ctx, c, false); },
        bell(c, times) { if (Math.abs(c.x - at.x) > 160 || Math.abs(c.z - at.z) > 160) return; BELL.x = c.x + c.sy * 6; BELL.y = c.y + 1; BELL.z = c.z + c.cy * 6; BELL.vx = c.sy * c.speed; BELL.vz = c.cy * c.speed; BELL.times = times; ctx.emit('streetcar-bell', BELL); } }); sim.reset(ctx.time);
      sim.before = () => { const r = ctx.ride; rider.x = r.x; rider.z = r.z; rider.yaw = r.yaw; rider.speed = r.speed; rider.on = !ctx.cameraman; if (ctx.cameraman) { at.x = ctx.camera.position.x; at.z = ctx.camera.position.z; } else { at.x = r.x; at.z = r.z; } }; crew = new Crew(ctx, sim, track); Object.assign(feature, { sim, track, show, crew });
    })); ctx.on('ready', () => { traffic = (ctx as any).traffic ??= {}; on = true; });
  },
  tile(t, ctx) { const d = t.data as TileData, k = key(d.x0 + 1, d.z0 + 1); tiles.set(k, d); unpark(ctx, d); track?.tile(d.i, d.j, land); return { dispose() { if (tiles.get(k) === d) tiles.delete(k); } }; },
  step(dt, ctx) { if (!ctx.cameraman) run(dt, ctx); },
  frame(dt, ctx) {
    if (!sim || !track || !show.ready) return; if (ctx.cameraman && on && ctx.time !== lastTime) { late = Math.min(late + dt, .1); while (late > 1 / 60) { late -= 1 / 60; run(1 / 60, ctx); } } lastTime = ctx.time; if (on && Math.abs(sim.clock - ctx.time) > .5) { if (Math.abs(sim.clock - ctx.time) > 5) sim.reset(ctx.time); else sim.clock = ctx.time; }
    // the cable cars put all trams into ctx.traffic.cars; without them it is done here
    if (on && alone >= 0) { const c = sim.cars.find(c => c.live); if (c) { if ((traffic.cars ?? NONE).includes(c)) alone = -1; else if (++alone > 5) { alone = -1; join(ctx); } } } merge?.();
    const dark = night.value = Math.min(1, ((ctx as any).night ?? 0) * 1.3); show.begin(ctx.camera as any); crew?.frame(dt, ctx);
    for (const c of sim.cars) { c.lamps = (c.brake ? 1 : 0) | (dark > .1 ? 8 : 0); const a = c.rolled * .55 + c.id, v = Math.min(1, c.speed / 9), l = LOOK; l.coat = c.coat; l.roll = roll(c); l.doors = c.doors; l.brake = c.brake; l.wheel = c.rolled / (c.type ? .34 : .33) % (Math.PI * 2); l.front = c.front; l.rear = c.rear; l.turn = c.turn; l.tip = c.tip; show.car(c.type, c.x, c.y, c.z, turn(c.yaw, c.pitch + Math.sin(a * .7) * .0022 * v - c.acc * .004, c.roll + (Math.sin(a) * .005 + Math.sin(a * 2.3) * .002) * v), l, dark, c.half); }
    show.end();
  }
};
let merge: (() => void) | null = null;
function join(ctx: Ctx) { const t = (ctx as any).traffic, motor = t.cars ?? NONE, all: any[] = []; t.cars = all; merge = () => { let n = 0; for (const c of motor) all[n++] = c; for (const c of t.trams) all[n++] = c; all.length = n; }; merge(); }
