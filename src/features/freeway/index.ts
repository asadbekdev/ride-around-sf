/** Traffic on the freeways, their ramps and the two great bridges, where nobody rides. Within about 900 m the cars are those of features/cars, beyond that simple ones (draw.ts). See docs/freeway.md. */
import type { Ctx, Feature } from '../../core/types'; import { rnd } from '../../core/shapes'; import { KINDS, colour } from '../cars/kinds'; import { quat } from '../cars/build'; import { busy, FADE, look, net, type Net, type Track } from './tracks'; import { Draw } from './draw';
const code = import.meta.glob('../cars/index.ts'), GAP = { high: 40, mid: 52, low: 80 }, FAR = { high: 3000, mid: 2200, low: 1000 }, Q = new Float32Array(4), X = [0, 0, 0], Y = [0, 0, 0], F = [0, 0, 0]; let N: Net | null = null, draw: Draw | null = null, /** The feature 'cars'. Its fleet is asked for each time: this file may be there before the cars have begun. */ cars: any = null, near: Track[] = [], ox = 1e9, oz = 1e9, C: Ctx, share = 1;
/** The cars close enough for real bodies, put into the fleet's list while it is being made. */
function close(dark: number, lit: number) {
  const fleet = cars?.fleet; if (!N || !fleet?.ready) return; const R = fleet.far[3] * fleet.scale + 60, e = C.camera.position, P = N.p, time = C.time, ride = C.ride; if (Math.hypot(e.x - ox, e.z - oz) > 60) { ox = e.x; oz = e.z; near = look(N, ox, oz, R + 60); }
  for (const t of near) for (let i = 0; i < t.near.length; i += 2) {
    const go = time * t.v, n = t.to - t.from, k0 = Math.floor((t.near[i] - go) / t.gap) - 1, k1 = Math.min(k0 + n - 1, Math.ceil((t.near[i + 1] - go) / t.gap) + 1); for (let k = k0; k <= k1; k++) {
      const c = t.from + ((k % n) + n) % n, on = Math.min(1, (share - N.rank[c]) * 30); if (on <= 0) continue; let s = (N.at[c] + go) % t.len; const u = s / t.step, j = Math.min(u | 0, t.n - 2), f = u - j, o = (t.start + j) * 4; if (!P[o + 3] || !P[o + 7]) continue; const x = P[o] + (P[o + 4] - P[o]) * f, y = P[o + 1] + (P[o + 5] - P[o + 1]) * f, z = P[o + 2] + (P[o + 6] - P[o + 2]) * f;
      const g = (m: number, q: number) => { const w = (t.start + Math.min(t.n - 1, Math.max(0, m))) * 4 + q; return P[w]; }, d = (q: number) => (g(j + 1, q) - g(j - 1, q)) * (1 - f) + (g(j + 2, q) - g(j, q)) * f; let fx = d(0), fy = d(1), fz = d(2); const l = Math.hypot(fx, fy, fz) || 1; fx /= l; fy /= l; fz /= l; const h = Math.hypot(fx, fz) || 1;
      let here = Math.min(on, s / FADE, (t.len - s) / FADE); const rx = ride.x - x, rz = ride.z - z; if (rx * rx + rz * rz < 3600 && Math.abs(rx * fz - rz * fx) < 2.6 && Math.abs((ride as any).y - y) < 4) here = Math.min(here, (Math.hypot(rx, rz) - 25) / 30); if (here <= 0) continue;      // nobody is run over: who stands in a lane has it to himself
      X[0] = fz / h; X[1] = -(N.lean[t.start + j] * (1 - f) + N.lean[t.start + j + 1] * f); X[2] = -fx / h; F[0] = fx; F[1] = fy; F[2] = fz; { const d = X[0] * fx + X[1] * fy + X[2] * fz, m = 1 / Math.hypot(X[0] - fx * d, X[1] - fy * d, X[2] - fz * d); X[0] = (X[0] - fx * d) * m; X[1] = (X[1] - fy * d) * m; X[2] = (X[2] - fz * d) * m; } Y[0] = F[1] * X[2] - F[2] * X[1]; Y[1] = F[2] * X[0] - F[0] * X[2]; Y[2] = F[0] * X[1] - F[1] * X[0]; quat(X, Y, F, Q, 0); const kd = N.kind[c], sd = N.seed[c]; fleet.add(kd, x, y, z, Q, 0, colour(kd, rnd(sd, 6)) + Math.min(.998, rnd(sd, 7)), 0, s / KINDS[kd].r % 6.28318, lit, here); if (lit) fleet.beam(kd, x, y, z, Q, dark * here, false);
    } }
}
export const feature: Feature = {
  name: 'freeway',
  init(ctx) {
    C = ctx; for (const k in code) code[k]().then((m: any) => { cars = m.feature; (cars.guests as Set<any>)?.add(close); }, () => {});
    ctx.wait(net(GAP[ctx.quality]).then(n => { N = n; draw = new Draw(n, ctx.u.time, Math.min(n.cars, 9000)); draw.hi.value = FAR[ctx.quality]; ctx.scene.add(draw.root); Object.assign(feature, { net: n, draw }); }).catch(e => console.error('freeway', e)));
    ctx.on('quality', () => { if (draw) { draw.hi.value = FAR[ctx.quality]; draw.frame(1e9, 1e9); } });
  },
  frame(_dt, ctx) {
    share = busy(ctx.hour ?? 12); if (!draw) return; const fleet = cars?.fleet; const cam = ctx.camera, dark = ctx.night ?? 0; draw.share.value = share; draw.night.value = dark; draw.lamps.visible = dark > .04; draw.road.visible = dark > .04 && ctx.quality !== 'low'; draw.lo.value = fleet?.ready ? fleet.far[3] * fleet.scale - 60 : 0; draw.px.value = 2 * Math.tan(cam.fov * Math.PI / 360) / Math.max(1, ctx.renderer.domElement.height); draw.frame(cam.position.x, cam.position.z);
  }
};
