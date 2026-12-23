/** People and animals. See docs/people.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature } from '../../core/types'; import { settings } from '../../core/settings'; import { BARE, tier } from '../../core/tiers'; import { Herd, TEX } from './gpu'; import { plain } from './cast'; import { Ways } from './ways'; import { Crowd, FAR, FULL, HAND } from './crowd'; import { Zoo } from './zoo'; import { Lender } from './lend'; import { Player } from './player';
let herd: Herd, ctx: Ctx, ways: Ways, crowd: Crowd, zoo: Zoo, guests: Lender, player: Player, lab: any = null, stepped = false, last = -1, up = false, due = false, begun = false, ox = 0, oz = 0, told = 0; const dir = new THREE.Vector3(), eye = new THREE.Vector3(); let cosine = .6;
/** For looking at figures: a row of them, nobody else. what: [{f, clip, x, z, yaw, at (share of the clip), flags, fat, puffer, look, lod}] in world metres. */
function line(what: any[]) { crowd.ready = false; crowd.clear(); lab = what; what.forEach((w, k) => { plain(herd, k, herd.figures[w.f]); const o = k * TEX * 4, t = herd.table; if (w.flags) t[o + 13] = w.flags; if (w.fat) t[o + 14] = w.fat; if (w.puffer) t[o + 15] = w.puffer; w.set?.(t, o); }); }
/** Is a ball of radius r at this place in the picture? */
const seen = (x: number, y: number, z: number, d: number, r: number) => d < r + 1 || (x - eye.x) * dir.x + (y - eye.y) * dir.y + (z - eye.z) * dir.z > d * cosine - r * 1.4;
/** Hangs in the scene for one reason: its turn comes when all features have had their `frame` and before anything is drawn. Then guests stand where their borrowers have put them. */
class Last extends THREE.Object3D { updateMatrixWorld() { if (!due) return; due = false; const dt = Math.max(0, Math.min(.1, ctx.time - told)); told = ctx.time; player.frame(dt); if (!up || !begun) return; begun = false; if (!lab) guests.frame(dt, ox, oz, eye, seen, tier(ctx).peopleShade); herd.end(); } }
const signals = import.meta.glob('../furniture/signals.ts');
export const feature: Feature = {
  name: 'people',
  init(c) {
    ctx = c; herd = new Herd(); ways = new Ways(c); const cap = Math.round((BARE[c.quality] ?? tier(c)).people * 1.6); crowd = new Crowd(c, herd, ways, cap); zoo = new Zoo(c, herd, ways, crowd, cap); guests = crowd.guests = c.guests = new Lender(c, herd, ways, zoo.base); player = new Player(c); c.scene.add(herd.group, player.group, new Last()); const tune = () => { const q = tier(c); herd.near = q.near; herd.mid = q.middling; crowd.cap = Math.min(cap, q.people); crowd.more = settings.people; }; tune(); c.on('quality', tune);
    const base = new URL('people/', document.baseURI).href; c.wait(player.load(base)); c.wait(herd.load(base, c.quality === 'low').then(() => { zoo.open(herd.group); up = guests.ready = true; })); for (const f of Object.values(signals)) f().then((m: any) => { crowd.signals = m; }).catch(() => {});
    (c as any).crowd = { people: crowd.people, zoo }; Object.assign(feature, { player, herd, line, crowd, zoo, ways, guests }); c.on('ready', () => { if (!lab) { crowd.ready = true; crowd.fill(); } });
  },
  step(dt) { stepped = true; if (!up) return; crowd.step(dt); zoo.step(dt); },
  frame(dt) {
    due = true; if (!up) return; const cam = ctx.camera; cam.getWorldDirection(dir); eye.setFromMatrixPosition(cam.matrixWorld); eye.copy(cam.position); cosine = Math.cos(Math.atan(Math.tan(cam.fov * Math.PI / 360) * Math.hypot(1, cam.aspect))); const flat = Math.hypot(dir.x, dir.z) || 1; crowd.eyeX = eye.x; crowd.eyeZ = eye.z; crowd.fwdX = dir.x / flat; crowd.fwdZ = dir.z / flat;
    // while something else moves the camera nobody calls step(): keep the street alive
    if (!stepped && ctx.cameraman && ctx.time !== last && !lab) { const n = Math.min(12, Math.max(1, Math.round(dt * 120))); for (let k = 0; k < n; k++) { crowd.step(dt / n); zoo.step(dt / n); } } stepped = false; last = ctx.time;
    herd.begin(); begun = true; const t = herd.table; ox = Math.round(eye.x / 16) * 16; oz = Math.round(eye.z / 16) * 16; herd.group.position.set(ox, 0, oz); herd.group.updateMatrixWorld();
    if (lab) { lab.forEach((w: any, k: number) => { const f = herd.figures[w.f], c = f.rig.clips[w.clip], o = k * TEX * 4; t[o] = w.x - ox; t[o + 1] = w.y ?? ctx.world.ground(w.x, w.z).y; t[o + 2] = w.z - oz; t[o + 3] = w.yaw ?? 0; t[o + 4] = c.start + (w.at ?? 0) * c.n; t[o + 5] = t[o + 4]; t[o + 6] = 0; t[o + 7] = w.scale ?? 1; t[o + 10] = w.look ?? 0; t[o + 11] = 1; herd.add(k, f, w.lod !== undefined ? [1, 20, 80][w.lod] : Math.hypot(w.x - eye.x, w.z - eye.z), true, true); }); return; }
    const shade = tier(ctx).peopleShade; for (const p of crowd.people) {
      const m = p.lead && !p.loose ? p.lead : p, e = crowd.clock - p.at, u = crowd.clock - m.at, by = m === p ? 0 : HAND, x = m.x + m.vx * u - Math.cos(m.yaw) * by, z = m.z + m.vz * u + Math.sin(m.yaw) * by, d = Math.hypot(x - eye.x, z - eye.z), s = seen(x, p.y + .9, z, d, 1.1); if (!s && d > 24) continue; const o = p.id * TEX * 4, c = p.clip; t[o] = x - ox; t[o + 1] = p.y; t[o + 2] = z - oz; t[o + 3] = m.yaw; t[o + 4] = c.start + ((p.ph + p.rate * e) % 1) * c.n; if (p.mix > 0) t[o + 5] = p.old.start + ((p.oph + p.orate * e) % 1) * p.old.n; const f = Math.max(0, p.mix - e / (p.due || 1)); t[o + 6] = f * f * (3 - 2 * f); t[o + 7] = p.scale; t[o + 8] = p.sx; t[o + 9] = p.sz; t[o + 10] = p.look; t[o + 11] = Math.max(0, p.fade) * Math.min(1, (FAR + 4 - d) / (FAR - FULL)); t[o + 13] = p.flags;
      herd.add(p.id, p.f, d, s, d < shade);
    }
    zoo.frame(dt, ox, oz, eye, seen);
  }
};
