/** Hanging on: beside a cable car, G takes hold of one of its poles and the cable pulls the scooter up the hill too. G again, the brake or a turn of the bars lets go. */
import type { Ctx } from '../../core/types'; import { cap } from '../journey/caps'; import { SPIN, type Cable, type Sim } from './sim';
const { abs, atan2, cos, max, min, sin } = Math, clamp = (v: number, a: number, b: number) => min(max(v, a), b), wrap = (a: number) => atan2(sin(a), cos(a));
const CSS = 'position:absolute;left:50%;top:54%;transform:translateX(-50%);border:0;background:none;color:#fffaf0;font:600 16px/1.3 Commissioner,system-ui,sans-serif;text-shadow:0 1px 8px rgba(16,30,33,.8);padding:12px;cursor:pointer;opacity:0;transition:opacity .35s;pointer-events:none;touch-action:manipulation', KBD = 'display:inline-block;font:700 12.5px/1 Commissioner,system-ui,sans-serif;color:#17292c;background:#f7efdf;border-radius:5px;padding:5px 7px 4px;margin-right:8px;box-shadow:0 2px 0 rgba(23,41,44,.55)';
export class Tow {
  car: Cable | null = null; /** Which side of the car (1 its left), and how far ahead of its middle. */ side = 1; along = 0; near: Cable | null = null; times = 0; private label: HTMLButtonElement; private text = ''; private turned = 0;
  constructor(private ctx: Ctx, private sim: Sim) {
    const b = this.label = document.createElement('button'); b.style.cssText = CSS; b.type = 'button'; b.onclick = () => { this.toggle(); b.blur(); }; ctx.ui.append(b); ctx.input.press('KeyG', () => this.toggle());
  }
  toggle() { if (this.car) this.drop(); else if (this.near && !this.ctx.cameraman && !this.ctx.ride.locked) { const c = this.car = this.near, r = this.ctx.ride, dx = r.x - c.x, dz = r.z - c.z; this.along = clamp(dx * c.sy + dz * c.cy, -c.half + .5, c.half - .9); this.side = dx * c.cy - dz * c.sy > 0 ? 1 : -1; this.turned = 0; this.times++; this.ctx.emit('hold', c); } }
  drop() { this.car = null; this.ctx.emit('hold', null); }
  /** After each step of the ride. */
  step(dt: number) {
    const r = this.ctx.ride, c = this.car; if (!c) return; const w = this.ctx.input.want(), dx = r.x - c.x, dz = r.z - c.z, a = dx * c.sy + dz * c.cy, l = dx * c.cy - dz * c.sy, lie = this.side * (c.wide / 2 + .62), base = atan2(c.sy, -c.cy);
    this.turned = abs(w.steer) > .4 ? this.turned + dt : 0; if (w.brake > .3 || this.turned > .3 || c.state === SPIN || !c.live || r.locked || abs(a - this.along) > 2.6 || abs(l - lie) > 1.3 || abs(wrap(r.yaw - base)) > 1) { this.drop(); return; }
    // the arm: pulls as hard as it must, up to a gentle 6 m/s2, and holds the scooter off the running board
    r.speed += clamp((c.speed + (this.along - a) * 1.4 - r.speed) * 8, -6, 6) * dt; if (c.speed < .05 && abs(r.speed) < .25) r.speed = 0; const pace = min(1, max(c.speed, abs(r.speed)) / 1.5); r.yaw += clamp(wrap(base - clamp((lie - l) * .55, -.3, .3) - r.yaw) * 4, -1.4, 1.4) * dt * pace;
  }
  frame() {
    const ctx = this.ctx, r = ctx.ride; this.near = null; if (!this.car && !ctx.cameraman && !r.locked) for (const c of this.sim.cars) { if (!c.live || c.state === SPIN) continue; const dx = r.x - c.x, dz = r.z - c.z; if (abs(dx) > 7 || abs(dz) > 7) continue; const a = dx * c.sy + dz * c.cy, l = abs(dx * c.cy - dz * c.sy); if (abs(a) < c.half && l < c.wide / 2 + 1.35 && cos(r.yaw - atan2(c.sy, -c.cy)) > .8 && abs(r.speed - c.speed) < 4.6) { this.near = c; break; } }
    const t = this.car ? this.times < 3 ? 'let go' : '' : this.near && this.times < 6 ? 'hang on to the cable car' : ''; if (t === this.text) return; this.text = t; this.label.style.opacity = t ? '1' : '0'; this.label.style.pointerEvents = t ? 'auto' : 'none'; if (t) this.label.innerHTML = `<kbd style="${KBD}">${cap('G')}</kbd>${t}`;
  }
}
