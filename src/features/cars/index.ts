/** Cars: parked along the kerbs (build.ts, in the worker) and driving on the streets (traffic.ts); fleet.ts draws both. See docs/cars.md.
 *  For others: ctx.traffic.cars is the list of moving cars { id, x, y, z, yaw, speed, kind, lamps }, always the same array; forward = (sin yaw, cos yaw). Events: 'honk' {x, z}, 'car-near' {id, x, z, speed} once for each car that comes close. */
import type { Ctx, Feature } from '../../core/types'; import type { TileData } from '../../core/tile'; import { tier } from '../../core/tiers'; import { Fleet, type Lot } from './fleet'; import { BRAKE, night, SLOW } from './paint'; import { EMPTY, HAIL, KINDS } from './kinds'; import { Fares } from './fares'; import { Traffic, type Around, type Car, type Wheel } from './traffic'; import { Stops, clearKerb, inZone, type Stop } from './stops'; import { ROAD, YARD } from '../../core/tile';
const fleet = new Fleet(), ground = new Map<number, Lot>(), key = (x: number, z: number) => (Math.floor(x / 256) + 2048) * 4096 + Math.floor(z / 256) + 2048, NEAR = { id: 0, x: 0, z: 0, speed: 0 }, signals = import.meta.glob('../furniture/signals.ts');
const DOORS = { x: 0, z: 0, kind: 'bus', open: false }, KERBS: Stop[] = [], list: any = { cars: [], wheels: [], trams: [], halts: [] }, wheels: Wheel[] = []; let stops: Stops | null = null, flag = -1;
let traffic: Traffic | null = null, light: ((node: number, edge: number, time: number, graph?: any) => number) | null = null, ticks = 0, late = 0, lastTime = -1, stepped = false, cx = 0, cz = 0, fx = 0, fz = 1, wide = .5;
/** Without the lamps of the furniture feature: a plain minute, north-south and east-west in turn. */
const plain = (ctx: Ctx, node: number, edge: number, t: number) => { const g = ctx.graph, e = g.edges[edge], a = e.a === node ? 0 : e.pts.length - 2, b = e.a === node ? 2 : e.pts.length - 4, ns = Math.abs(e.pts[b + 1] - e.pts[a + 1]) > Math.abs(e.pts[b] - e.pts[a]), u = (t + (node % 7) * 9 + (ns ? 0 : 30)) % 60; return u < 25 ? 2 : u < 28.5 ? 1 : 0; };
const solid = (ctx: Ctx, c: Car, on: boolean) => { if (c.solid === on) return; c.solid = on; for (const o of c.circles) on ? ctx.world.moving.add(o as any) : ctx.world.moving.delete(o as any); };
/** Everything that moves -> ctx.traffic.cars; and the bicycles and scooters among them, wherever they were put, for the motor cars. */
function gather(ctx: Ctx) {
  const all = list.own as any[], cars = traffic!.cars, more = list.wheels as Wheel[]; let n = 0, m = 0; for (const c of cars) all[n++] = c; for (const w of more) { all[n++] = w; if (isFinite(w.x + w.z + w.yaw + w.speed)) wheels[m++] = w; } all.length = n;
  const shown = (ctx as any).traffic.cars; if (shown !== all) for (const c of shown) if ((c.kind === 'bicycle' || c.kind === 'scooter') && !more.includes(c)) wheels[m++] = c; wheels.length = m;
}
/** The stop a bus is at, for others (Halt in core/guests.ts): the place at the kerb beside its front door. */
function halt(c: Car) {
  const s = c.stop!, h = c.halt ??= { x: 0, z: 0, yaw: 0, kind: 'bus', waiting: 0, open: 0, car: c, id: 0 }, front = c.mark - c.s - c.len / 2 + (KINDS[c.k].doors[0] ?? c.len / 2 - 1.7), dx = c.x + c.sy * front - s.x, dz = c.z + c.cy * front - s.z, along = Math.min(6, Math.max(-14, dz * s.fx - dx * s.fz)), out = s.back - .7; h.x = s.x - s.fz * along + s.fx * out; h.z = s.z + s.fx * along + s.fz * out; h.yaw = Math.atan2(-s.fz, s.fx); h.kind = c.role === 2 ? 'coach' : 'bus'; h.id = s.id; h.open = c.open;
  const u = Math.sin(s.id * 12.99 + c.id) * 43758.5, f = u - Math.floor(u); h.waiting = c.role === 2 ? 1 + (f * 4 | 0) : f * 6 | 0; return h;
}
function halts(ctx: Ctx, c: Car, yes: boolean) { const l = list.halts as any[], k = c.halt ? l.indexOf(c.halt) : -1; if (yes && k < 0) l.push(halt(c)); else if (!yes && k >= 0) l.splice(k, 1); }
function run(dt: number, ctx: Ctx) {
  if (!traffic || !traffic.on) return; gather(ctx); traffic.step(dt); if (ticks++ % 12) return; const r = ctx.ride;
  for (const c of traffic.cars) { const dx = c.x - r.x, dz = c.z - r.z, d = dx * dx + dz * dz; solid(ctx, c, d < 8100); if (c.stop) halts(ctx, c, d < 14400); if (c.fare) continue; if (d < 200 && !c.near) { c.near = true; NEAR.id = c.id; NEAR.x = c.x; NEAR.z = c.z; NEAR.speed = c.speed; ctx.emit('car-near', NEAR); } else if (d > 500) c.near = false; }
}
/** Nobody parks at a bus stop: takes the cars there out of the picture and out of the obstacles. */
function redZone(ctx: Ctx, lot: Lot, by: Stop[]) {
  if (!by.length) return; if (lot.p) clearKerb(lot.x, lot.z, lot.p, by); const n = (ctx.world.slot(lot.x + 1, lot.z + 1) as any)?.near; if (!n?.who) return;
  for (let k = 0; k < n.who.length; k++) if (n.who[k] >= 0 && n.fat[k] > 0) { const x = (n.seg[k * 4] + n.seg[k * 4 + 2]) / 2, z = (n.seg[k * 4 + 1] + n.seg[k * 4 + 3]) / 2; for (const s of by) if (inZone(s, x, z)) { n.fat[k] = -99; break; } }
}
/** Others who have cars to draw (freeway): called with how dark it is and the bit for lit lamps, between the fleet's begin() and end(). */
const guests = new Set<(dark: number, lit: number) => void>();
export const feature: Feature & { guests: typeof guests } = {
  name: 'cars', guests,
  init(ctx) {
    ctx.wait(fleet.load(ctx)); for (const k in signals) signals[k]().then((m: any) => { light = m.light; }, () => {}); list.own = list.cars; (ctx as any).traffic = list; Object.assign(feature, { fleet, ground }); stops = new Stops(ctx.graph); flag = ctx.index.props.indexOf('bus_stop');
    const drive = Number(ctx.params.get('traffic') ?? tier(ctx).traffic); if (!drive) return;
    const height = (x: number, z: number) => { const t = ground.get(key(x, z)); return t ? t.data!.height(x, z) : ctx.world.height(x, z); }, rider = { x: 0, z: 0, yaw: 0, speed: 0, on: true }, at = { x: 0, z: 0 };
    const around: Around = { height, has: (x, z) => ground.has(key(x, z)), light: (n, e, t) => light ? light(n, e, t, ctx.graph) : plain(ctx, n, e, t), rider, at, lots: () => fleet.lots.values(), solids: ctx.world.moving as any,
      seen(x, z) { const dx = x - cx, dz = z - cz, d = Math.hypot(dx, dz); return d < 12 || dx * fx + dz * fz > d * wide; }, 
      /** Is there a house in between? */ hides(x, z) { const dx = x - cx, dz = z - cz, n = Math.hypot(dx, dz) / 3; let m = 0; for (let k = 1; k < n; k++) { const u = cx + dx * k / n, v = cz + dz * k / n; if (ground.get(key(u, v))?.data!.surface(u, v) === YARD && ++m > 2) return true; } return false; }, honk(c) { ctx.emit('honk', c); }, join() {}, leave(c) { solid(ctx, c, false); c.near = false; },
      road: (x, z) => ground.get(key(x, z))?.data!.surface(x, z) === ROAD, serve(c, what) { const near = Math.hypot(c.x - ctx.ride.x, c.z - ctx.ride.z) < 120; if (what < 2) halts(ctx, c, what === 1 && near); else { if (c.halt) c.halt.open = c.open; const f = KINDS[c.k].doors[0] ?? c.len / 2 - 1.7; DOORS.x = c.x + c.sy * f - c.cy * c.wide / 2; DOORS.z = c.z + c.cy * f + c.sy * c.wide / 2; DOORS.kind = c.role === 2 ? 'coach' : 'bus'; DOORS.open = what === 2; if (near) ctx.emit('doors', DOORS); } } }; traffic = new Traffic(ctx.graph, around);
    const many = (n: number) => { traffic!.want = n; traffic!.buses = n > 55 ? 5 : n > 45 ? 4 : 2; }; many(drive); traffic.stops = stops; traffic.wheels = wheels; traffic.trams = list.trams; Object.assign(feature, { traffic, stops, fares: new Fares(traffic) }); ctx.on('ready', () => { traffic!.on = true; }); ctx.on('quality', () => { if (!ctx.params.has('traffic')) many(tier(ctx).traffic); });
    traffic.before = () => { const r = ctx.ride; (around as any).hour = ctx.hour; rider.x = r.x; rider.z = r.z; rider.yaw = r.yaw; rider.speed = r.speed; rider.on = !ctx.foot?.seated; if (ctx.cameraman) { at.x = ctx.camera.position.x; at.z = ctx.camera.position.z; } else { at.x = r.x; at.z = r.z; if (!stepped) { cx = r.x; cz = r.z; } } };
  },
  tile(t, ctx) { const lot: Lot = { x: t.data.x0, z: t.data.z0, p: t.built.cars ?? null, data: t.data as TileData }, k = key(lot.x + 1, lot.z + 1); ground.set(k, lot); if (lot.p) fleet.lots.set(lot, lot);
    if (stops && flag >= 0) { const own = stops.tile(lot.data!, flag); KERBS.length = 0; for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const l = ground.get(key(lot.x + 1 + i * 256, lot.z + 1 + j * 256)); if (!l) continue; if (l !== lot && own.some(s => s.x < l.x + 281 && s.x > l.x - 25 && s.z < l.z + 281 && s.z > l.z - 25)) redZone(ctx, l, own); for (const s of stops.tile(l.data!, flag)) KERBS.push(s); } redZone(ctx, lot, KERBS); } return { dispose() { fleet.lots.delete(lot); if (ground.get(k) === lot) ground.delete(k); } }; },
  step(dt, ctx) { if (!ctx.cameraman) { run(dt, ctx); stepped = true; } },
  frame(dt, ctx) {
    const cam = ctx.camera, m = cam.matrixWorld.elements; cx = cam.position.x; cz = cam.position.z; const l = Math.hypot(m[8], m[10]) || 1; fx = -m[8] / l; fz = -m[10] / l; wide = Math.cos(Math.min(1.5, Math.atan(Math.tan(cam.fov * Math.PI / 360) * cam.aspect) + .12)); stepped = false;
    if (traffic?.on) { if (ctx.cameraman && ctx.time !== lastTime) { late = Math.min(late + dt, .1); while (late > 1 / 60) { late -= 1 / 60; run(1 / 60, ctx); } } lastTime = ctx.time; traffic.clock = ctx.time; }      // lights and cars go by the same clock
    if (!fleet.ready) return; const dark = night.value = (ctx as any).night ?? 0, lit = dark > .25 ? 24 : 0; fleet.begin(cam); fleet.parked();
    if (traffic) for (const c of traffic.cars) { traffic.settle(c); fleet.add(c.k, c.x, c.y, c.z, c.q, 0, c.look, c.steer, c.spin, c.lamps | lit | (c.hazard > 0 ? SLOW : 0) | (c.fare ? HAIL | EMPTY : 0), c.here, false, c.doors); if (lit) fleet.beam(c.k, c.x, c.y, c.z, c.q, dark * c.here, !!(c.lamps & BRAKE)); } for (const g of guests) g(dark, lit); fleet.end();
  }
};
