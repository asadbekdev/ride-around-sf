/** Lit windows seen from afar. Rooms next to each other on a floor are lit together, so light lies in short bands; where windows get smaller than a pixel, bands share a light in ever larger groups, few bright and many dark. The city goes on twinkling instead of turning into an even grey. */
import * as TSL from 'three/tsl'; const { vec2, vec3, vec4, float, floor, fract, sin, dot, max, min, log2, exp2, mix, step, smoothstep, select } = TSL as any;
const hash = (p: any, s: any) => fract(sin(dot(p, vec2(12.9898, 78.233)).add(s)).mul(43758.5453));
/** Light of the band around window x on floor y, 1 on average. wx, wy: windows and floors a pixel covers; run: windows in a band; seed: of the building. */
export const bands = (x: any, y: any, wx: any, wy: any, run: any, seed: any) => {
  const l = max(log2(max(wx.div(run), wy).mul(1.5).max(1e-3)), 0), at = (n: any) => { const s = exp2(n), row = floor(y.div(s)), shift = hash(vec2(row, 3), seed.mul(91)); return hash(vec2(floor(x.div(run.mul(s)).add(shift)), row), seed.mul(371).add(n.mul(17.3))).pow(3.2).mul(4.2); };
  return mix(at(floor(l)), at(floor(l).add(1)), fract(l));
};
/** Colour of a building's lamps. home: 1 for flats and houses. */
export const hue = (seed: any, home: any, own: any = float(.5)) => { const h = fract(seed.mul(53.7)), flat = mix(vec3(1, .5, .19), vec3(1, .74, .44), own), work = mix(mix(vec3(1, .64, .33), vec3(1, .8, .56), step(.55, h)), vec3(.8, .9, 1), step(.93, h)); return mix(work, flat, home); };
/** What a pane mirrors where it does not mirror the sky: the row of houses across the street, cars at the kerb, the street. They stand still while one rides by, so they slide over the glass as in truth.
 *  P: the place in the world, N the way the wall faces, T along it, R the mirrored look, low: metres above the street, f: metres a pixel covers on the glass. xyz: light that comes from there, w: 1 where it hides the sky. */
export const across = (P: any, N: any, T: any, R: any, low: any, f: any, u: { sunDir: any; sunColor: any; skyColor: any; night: any }) => {
  const LOT = 7.6, t = float(17).div(max(dot(R, N), .07)).toVar(), row = floor(dot(P, N).div(30)), hx = dot(P, T).add(dot(R, T).mul(t)).div(LOT).add(hash(vec2(row, 1), 5)).toVar(), hy = low.add(R.y.mul(t)).toVar(), lot = floor(hx).toVar(), a = hash(vec2(lot, row), 1.7).toVar(), b = hash(vec2(lot, row), 9.1).toVar(), roof = a.mul(5.5).add(7.6).toVar(), soft = t.mul(.007).add(f.mul(3)).add(.06).toVar(), edge = (d: any) => smoothstep(soft.negate(), soft, d);
  const x = fract(hx).mul(LOT).toVar(), up = hy.sub(.9).div(3.2), fy = fract(up).mul(3.2), side = select(b.lessThan(.5), float(1.1), float(1.7)), pane = edge(side.mul(.5).sub(fract(x.div(LOT / 2)).sub(.5).abs().mul(LOT / 2))).mul(edge(fy.sub(.75))).mul(edge(float(2.65).sub(fy))).mul(edge(roof.sub(hy).sub(1))).mul(smoothstep(2.6, .5, soft)).toVar();
  const paint = mix(mix(vec3(.6, .55, .45), vec3(.43, .47, .41), step(.35, b)), mix(vec3(.4, .46, .52), vec3(.52, .36, .27), step(.86, b)), step(.62, b)).toVar(); paint.assign(mix(paint, vec3(.66, .64, .59), edge(hy.sub(roof).add(.7)))); paint.mulAssign(edge(x.sub(.12)).mul(.35).add(.65)); paint.assign(mix(paint, vec3(.075, .085, .1), pane.mul(.85)));
  const n = hash(vec2(floor(hx.mul(1.35)), row), 3.3), car = step(.22, n).mul(edge(float(1.42).sub(hy))).toVar(); paint.assign(mix(paint, mix(vec3(.05), select(n.greaterThan(.75), vec3(.6), vec3(.22, .24, .27)), edge(float(.95).sub(hy))), car));
  const sun = u.sunColor.mul(max(dot(u.sunDir, N).negate(), 0)).mul(smoothstep(0, 7, hy).mul(.65).add(.3)), wall = paint.mul(sun.add(u.skyColor.mul(.8))), road = vec3(.105, .105, .11).mul(u.sunColor.mul(max(u.sunDir.y, 0)).mul(.6).add(u.skyColor.mul(.9))), warm = vec3(1, .62, .28).mul(pane.mul(step(.55, hash(vec2(floor(up), floor(hx.mul(2))), a.mul(9)))).mul(.5).add(paint.mul(.03))).mul(u.night);
  return vec4(mix(road, wall, edge(hy)).div(Math.PI).add(warm), edge(roof.sub(hy)));
};
