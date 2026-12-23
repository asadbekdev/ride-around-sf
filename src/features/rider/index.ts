/** The scooter in your hands, the rider on it, and the scooters parked about the city. See docs/rider.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { tier } from '../../core/tiers'; import { MPH } from '../../core/ride'; import { GRASS, PATH, SAND, WOOD } from '../../core/tile'; import { maps, pack } from './stuff'; import { Scooter } from './scooter'; import { Body, type Stance } from './body'; import { Parked, plain } from './parked'; import { Lamp, type Lit } from './lamp'; import { Mark } from './mark'; import { Afoot, pose, OFF, ON, RIDES } from './afoot'; import { beam } from './parked'; import { LEG } from './scooter';
const root = new THREE.Group(), eye = new THREE.Vector3(), inv = new THREE.Matrix4(), S: Stance = { eye: null, cam: eye, home: new THREE.Vector3(), bar: inv, dy: 0, pitch: 0, lean: 0, steer: 0, bounce: 0, bump: 0, brake: 0, gas: 0, kick: 0, look: 0, stoop: 0, off: 0, gone: 0, side: -1, dt: 0 };
/** The scooter as it is drawn, and what its display says. */ const P = pose(), lit: Lit = { x: 0, y: 0, z: 0, yaw: 0, steer: 0, brake: 0, power: 1, flash: 0 }, told = { mph: 0, battery: .8, arrow: 0, north: true, brake: false, lamp: false, km: 0, hour: 12 };
let scooter: Scooter | null = null, body: Body | null = null, parked: Parked | null = null, lamp: Lamp | null = null, afoot: Afoot | null = null, roll = 0, last = 0, clock = 0, rough = 0, tall = 0, away = false; const early: (() => void)[] = [];
const sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Where the scooter was left when the map opened. */ const from = { x: 0, z: 0 };
const wrap = (x: number) => Math.atan2(Math.sin(x), Math.cos(x));
/** The eyes: behind the bar when looking ahead, over the deck when looking down. On a hill the bar tips towards the rider, who gives way. */
function eyes(ctx: Ctx) {
  const e = (ctx as any).eyes; if (!e) return; const down = sm(-.45, -1.1, e.tilt), r = ctx.ride, c = ctx.camera as THREE.PerspectiveCamera, slim = Math.min(1, Math.max(0, (1 - c.aspect) * 1.7)), up = Math.sin(r.pitch);
  const a = -.42 - .10 * slim - .9 * up; e.back = a + (-.05 - .9 * up - a) * down; e.height = 1.61 - .28 * Math.max(0, up) * (1 - down); S.stoop = down; S.home.set(0, e.height, -e.back);
}
export const feature: Feature = {
  name: 'rider', init(ctx) {
    root.name = 'rider'; root.rotation.order = 'YXZ'; ctx.scene.add(root); eyes(ctx);
    ctx.wait((async () => {
      const [p, m, q, arms, cloth, jeans, shoes] = await Promise.all([pack('scooter.bin'), maps('scoot'), pack('rider.bin'), maps('arms'), maps('jacket'), maps('jeans'), maps('shoes')]); scooter = new Scooter(p, m, ctx.scene); body = new Body(q, { arms, cloth, jeans, shoes }, ctx.scene); const own = scooter, tune = () => own.plain(tier(ctx).plain, p, ctx.rest); await ctx.rest(); await tune(); await ctx.rest(); ctx.on('quality', tune); root.add(scooter.group, body.group);
      lamp = new Lamp(p.meta.lamp, root); parked = new Parked(ctx, p, plain(m, ctx, true), plain(m, ctx, false), ctx.scene); ctx.scene.add(parked.group); afoot = new Afoot(ctx, parked, new Mark(p.meta, lamp, ctx.scene)); for (const f of early) f(); early.length = 0; Object.assign(feature, { scooter, body, parked, lamp, root, afoot, drawn: P });
    })());
    // the map: picked another one (the own one stays where it stands), parked (the camera goes up, the scooter is left), back to riding
    ctx.on('scooter', (v: any) => { if (!parked) return; if (parked.own && away) { const s = parked.own; parked.show(null); parked.leave(s); } else afoot!.picked(); parked.take(v.x, v.z); });
    ctx.on('park', (v: any) => { if (!parked || !afoot) return; afoot.rest(v.x, ctx.ride.y, v.z, v.yaw, P); parked.show(parked.put(P.x, P.y, P.z, P.rx, P.ry, P.rz, 7)); away = true; from.x = v.x; from.z = v.z; }); ctx.on('journey', (s: string) => { if (s === 'ride') away = false; });
  },
  tile(t, ctx) { let v: any = null, dead = false; const go = () => { if (!dead) v = parked!.tile(t, ctx); }; if (parked) go(); else early.push(go); return { dispose() { dead = true; v?.dispose?.(); } }; },
  frame(dt, ctx) {
    if (!scooter || !body || !parked || !afoot) return; const r = ctx.ride; if (away && Math.hypot(r.x - from.x, r.z - from.z) > 5) away = false; if (parked.own && !away && !ctx.cameraman && afoot.mode === RIDES) parked.show(null); const still = ctx.paused, f = ctx.foot, q = afoot; q.frame(still ? 0 : dt, P); const rides = q.mode === RIDES, off = q.mode === OFF, fp = !ctx.cameraman && !(rides || !f ? (ctx as any).eyes?.third : f.third), c = ctx.camera.position; parked.frame(dt, ctx); if (!off) eyes(ctx);
    const step = off ? 0 : r.odo - last; last = r.odo; if (step > 0 && step < 9) roll = (roll - step * Math.sign(r.speed || 1) / .14) % (Math.PI * 2); if (!still) clock += dt; const t = clock, v = off ? 0 : Math.abs(r.speed); let jolt = 0, twist = 0;
    if (!off) {
      // the road in the bar: a fine buzz that grows with speed and roughness, and a kick from every bump
      const soft = r.cls === GRASS || r.cls === SAND || r.cls === WOOD ? 3.2 : r.cls === PATH ? 1.8 : 1; rough += (soft - rough) * Math.min(1, dt * 5); const w = Math.min(1, v / 7) * rough, buzz = (Math.sin(t * 71) + Math.sin(t * 113 + 1) * .8 + Math.sin(t * 43.7) * .7) * .00042 * w; twist = (Math.sin(t * 57 + 2) + Math.sin(t * 91)) * .0011 * w + r.bump * Math.sin(t * 46) * .035; jolt = r.bump * Math.sin(t * 38) * .012;
      tall += ((r.gas - r.brake) * .006 - tall) * Math.min(1, dt * 5); P.x = r.x; P.y = r.y + buzz + Math.max(-.004, jolt); P.z = r.z; P.rx = r.pitch + tall + jolt * .4; P.ry = -r.yaw; P.rz = -r.lean; P.steer = r.steer + twist; P.stand = 0; P.leg = LEG;
    }
    const wasX = P.x, wasZ = P.z; q.shape(still ? 0 : dt, P); if (off && f && !still) { const d = (P.x - wasX) * -Math.sin(P.ry) - (P.z - wasZ) * Math.cos(P.ry); if (Math.abs(d) < .3) roll -= d / .14; }
    const seen = !away && !q.far && (fp && rides || (c.x - P.x) ** 2 + (c.y - P.y) ** 2 + (c.z - P.z) ** 2 < 260 * 260); root.visible = seen; if (!seen) { lamp!.out(); return; } root.position.set(P.x, P.y, P.z); root.rotation.set(P.rx, P.ry, P.rz); root.updateMatrixWorld();
    // on foot the player is drawn by features/people; the hands are gone when they have left the picture
    const m = rides || !f ? 0 : f.mix, there = m < (fp ? .5 : .3), push = q.push < .75 ? Math.sin(Math.PI * Math.min(1, .5 + q.push / 1.5)) : 0, brake = off ? 0 : r.brake, gas = off ? 0 : r.gas; S.bar = scooter.bar; S.steer = P.steer; S.dy = off ? 0 : r.bounce * .3 - .006 * push; scooter.set({ steer: P.steer, roll, brake, gas, dy: S.dy, stand: P.stand, leg: P.leg });
    body.group.visible = there; body.cast.visible = m < .3; if (there) { eye.copy(c).applyMatrix4(inv.copy(root.matrixWorld).invert()); S.eye = fp ? eye : null; S.pitch = P.rx; S.lean = -P.rz; S.bounce = off ? 0 : r.bounce; S.bump = off ? 0 : r.bump; S.brake = brake; S.gas = gas; S.kick = off ? 0 : Math.max(r.kicking, push, q.mode === ON ? q.off : 0); S.off = fp && off ? Math.min(1, m / .5) : q.off; S.side = q.side; S.gone = off ? S.off : 0; S.look = 0; S.dt = still ? 0 : dt; body.pose(S); }
    lit.x = P.x; lit.y = P.y; lit.z = P.z; lit.yaw = -P.ry; lit.steer = P.steer; lit.brake = brake; lit.power = q.power; lit.flash = q.flash; lamp!.frame(ctx, scooter.bar, scooter.bones.bones[0].matrixWorld, lit, seen); scooter.screen.glow.value = q.power; beam.value = off ? 0 : q.power;
    if (off) { told.mph = 0; told.brake = false; } else { const goal = (ctx as any).goal as { x: number; z: number } | undefined; told.mph = v * MPH; told.battery = Math.max(.04, .82 - (r.odo / 40000) % .6); told.arrow = goal ? wrap(Math.atan2(goal.x - r.x, r.z - goal.z) - r.yaw) : wrap(-r.yaw); told.north = !goal; told.brake = r.brake > .3; told.lamp = ((ctx as any).night ?? 0) > .4; told.km = r.odo / 1000; told.hour = (ctx as any).hour ?? 16.5; } if (q.power > .01) scooter.screen.show(told);
  }
};
