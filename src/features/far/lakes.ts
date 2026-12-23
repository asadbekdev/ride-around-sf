/** Still water inside the city: Stow Lake, Lake Merced, reservoirs, ponds. One material for all; build.ts cuts the shapes. */
import * as THREE from 'three/webgpu'; import * as TSL from 'three/tsl'; import type { heaven } from './shared';
const { Fn, attribute, select, vec2, vec3, float, texture, positionWorld, cameraPosition, normalize, length, dot, pow, exp, max, abs, smoothstep, mix } = TSL as any;
export function lakes(waves: THREE.Texture, u: any, light: ReturnType<typeof heaven>) {
  const mat = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }), t = u.time;
  mat.colorNode = Fn(() => {
    const p = positionWorld.xz, w = positionWorld.sub(cameraPosition).toVar(), d = length(w).toVar(), view = w.div(d).toVar(), k = smoothstep(500, 60, d), gust = texture(waves, p.div(173).add(t.mul(.004))).b.toVar(), rough = gust.sub(.35).mul(2).clamp(.12, 1).toVar();
    const m = texture(waves, p.div(2.3).sub(t.mul(.05))).xy.add(texture(waves, vec2(p.y, p.x).div(5.9).add(t.mul(.03))).xy).sub(1).mul(rough.mul(k).mul(.16)).toVar(), N = normalize(vec3(m.x.negate(), 1, m.y.negate())), v = rough.mul(rough).mul(k.oneMinus()).mul(.003).add(.0008).toVar(), S = light.dir;
    const c = max(dot(N, view.negate()), .02), F = float(.02).add(pow(float(1).sub(c), 5).mul(.9)).toVar(), r = view.sub(N.mul(dot(view, N).mul(2))).toVar(); r.y.assign(abs(r.y).add(.02)); const up = normalize(r).toVar(), clear = light.through(positionWorld).toVar(), sunny = light.sun.mul(clear).mul(light.shade(positionWorld)).toVar();
    // trees and banks stand all round: low rays meet dark green, not sky
    const bank = smoothstep(.02, .17, up.y.add(gust.sub(.5).mul(.05))), mirror = mix(light.flat.mul(vec3(.05, .066, .035)).add(sunny.mul(vec3(.022, .028, .014))), mix(light.fog(up), light.sky(up, .1), clear.mul(clear)), bank);
    const H = normalize(S.sub(view)), hz = max(H.y, .02), z = vec2(H.x, H.z).div(hz).add(vec2(m.x, m.y)), glint = exp(dot(z, z).div(v.mul(-2))).div(v.mul(6.2832)).mul(.02).div(hz.pow(4).mul(4).mul(max(view.y.negate(), .08)));
    const E0 = light.flat.add(sunny.mul(max(S.y, 0).mul(.7))), shore = vec3(.075, .068, .045).mul(E0).div(Math.PI).mul(gust.add(.4)).mul(attribute('bank', 'float').mul(1.2).sub(.6).clamp(.4, 1));
    const wet = vec3(.03, .043, .028).mul(light.flat.add(sunny.mul(max(S.y, 0)))).div(Math.PI).mul(float(1).sub(F)).add(mirror.mul(F)).add(sunny.mul(glint.min(6))); return select(attribute('bank', 'float').greaterThan(.5), shore, wet);
  })();
  return mat;
}
