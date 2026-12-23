/** Everything that stands on the pavements and hangs over the streets, except the scooters. Data: the tiles' p_* arrays plus public/furniture/city.bin (pipeline/x_furniture.py). See docs/furniture.md. */
import * as THREE from 'three/webgpu'; import type { Ctx, Feature, Tile } from '../../core/types'; import type { Solid } from '../../core/world'; import { loadPacked } from '../../core/pack'; import { KERB, PATH, PLAZA, T, WALK } from '../../core/tile'; import { rnd } from '../../core/shapes';
import { tier } from '../../core/tiers'; import { bitmap } from '../../core/image'; import { Kit } from './kit'; import * as M from './models'; import { materials } from './material'; import { across, turn, type Turn } from './signals';
export * from './signals';
const S = 16;
/** Each model with how far its fine, middle and coarse versions are used (metres), and whether it throws a shadow. */
const MODELS: Record<string, { make: (k: Kit) => void; far: number[]; shadow?: number; glass?: boolean }> = {
  signalPole: { make: M.signalPole, far: [30, 190], shadow: 1 }, signalTall: { make: M.signalTall, far: [40, 420], shadow: 1 }, signalArm: { make: M.signalArm, far: [40, 420], shadow: 1 }, signalHead: { make: M.signalHead, far: [32, 130, 520], shadow: 1 }, pedHead: { make: M.pedHead, far: [26, 90, 190] },
  stop: { make: M.stopSign, far: [24, 190], shadow: 1 }, namePost: { make: M.namePost, far: [24, 150] }, blade: { make: M.blade, far: [30, 190] },
  cobra: { make: M.cobra, far: [36, 160, 900], shadow: 2 }, lampArm: { make: M.lampArm, far: [36, 160, 700], shadow: 2 }, gold: { make: M.pathOfGold, far: [40, 150, 900], shadow: 2 }, twin: { make: M.twinGlobe, far: [36, 130, 700], shadow: 2 }, pagoda: { make: M.pagoda, far: [36, 130, 500], shadow: 2 }, parkLamp: { make: M.parkLamp, far: [30, 120, 600], shadow: 2 },
  steelPole: { make: M.steelPole, far: [32, 130, 700], shadow: 2 }, woodPole: { make: M.woodPole, far: [40, 190, 800], shadow: 2 }, transformer: { make: M.transformer, far: [40, 260], shadow: 1 },
  hydrant: { make: M.hydrant, far: [18, 150], shadow: 1 }, goldHydrant: { make: k => M.hydrant(k, true), far: [30, 240], shadow: 1 }, bench: { make: M.bench, far: [20, 150], shadow: 1 }, postbox: { make: M.postbox, far: [20, 170], shadow: 1 }, bin: { make: M.bin, far: [20, 160], shadow: 1 }, shelter: { make: M.shelter, far: [34, 230], shadow: 1 }, shelterGlass: { make: M.shelterGlass, far: [50, 230], glass: true }, busFlag: { make: M.busFlag, far: [22, 170], shadow: 1 },
  meter: { make: M.meter, far: [16, 120], shadow: 1 }, meterTwin: { make: M.meterTwin, far: [16, 120] }, rack: { make: M.rack, far: [22, 120], shadow: 1 }, cabinet: { make: M.cabinet, far: [22, 200], shadow: 1 }, fountain: { make: M.fountain, far: [18, 110] }, newsRack: { make: M.newsRack, far: [22, 160], shadow: 1 }, plate: { make: M.plate, far: [22, 120] }, wide: { make: M.wide, far: [30, 160] }
};
const NAMES = Object.keys(MODELS), TALL = new Set(['signalTall', 'signalArm', 'signalHead', 'cobra', 'lampArm', 'gold', 'twin', 'pagoda', 'parkLamp', 'steelPole', 'woodPole']);
/** Fixed to something above the pavement. */ const HUNG = new Set(['signalHead', 'pedHead', 'signalArm', 'blade', 'wide', 'plate', 'lampArm', 'transformer', 'shelterGlass']);
/** Cells of the sheet of pictures. */ const DECAL = { mural: 8, poster: 24, clean: 32, park: 36, bus: 40, news: 44, right: 48, left: 49 };
interface Pool { name: string; mesh: THREE.Mesh; buf: THREE.InstancedInterleavedBuffer; n: number; geo: THREE.InstancedBufferGeometry }
interface Part { x: number; z: number; tall: boolean; lists: (Float32Array | undefined)[]; solids: Float32Array; halo: Float32Array }
let city: any, font: any, names: [string, string][] = [], lines: string[] = [], runs = new Map<string, Int32Array>(), mats: ReturnType<typeof materials>, pools: Pool[][] = [], parts = new Set<Part>(), root: THREE.Group, halo: THREE.Mesh, hbuf: THREE.InstancedInterleavedBuffer, strips: THREE.BufferGeometry[] = [], card: THREE.BufferGeometry;
const PI = Math.PI;

function pool(name: string, geo: THREE.BufferGeometry, mat: THREE.Material, size: number, shadow: boolean): Pool {
  const g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const [k, a] of Object.entries(geo.attributes)) g.setAttribute(k, a as any); const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(size * S), S); buf.setUsage(THREE.StreamDrawUsage); for (let k = 0; k < 4; k++) g.setAttribute(`i${k}`, new THREE.InterleavedBufferAttribute(buf, 4, k * 4)); g.instanceCount = 0;
  const mesh = new THREE.Mesh(g, mat); mesh.name = `furniture ${name}`; mesh.frustumCulled = false; mesh.castShadow = shadow; mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; mesh.visible = false; root.add(mesh); return { name, mesh, buf, n: 0, geo: g };
}
/** Makes room: a new buffer twice the size. */
function grow(p: Pool) { const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(p.buf.array.length * 2), S); (buf.array as Float32Array).set(p.buf.array as any); buf.setUsage(THREE.StreamDrawUsage); const g = new THREE.InstancedBufferGeometry(); g.index = p.geo.index; for (const k of ['position', 'normal', 'paint', 'kind', 'uv']) g.setAttribute(k, p.geo.attributes[k] as any); for (let k = 0; k < 4; k++) g.setAttribute(`i${k}`, new THREE.InterleavedBufferAttribute(buf, 4, k * 4)); p.buf = buf; p.geo = g; p.mesh.geometry = g; }

const tex = async (file: string, colour: boolean) => { const b = await bitmap(new URL(`furniture/${file}`, document.baseURI).href); const t = new THREE.Texture(b as any); t.colorSpace = colour ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.anisotropy = 8; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; };

/** Puts words together from letters. Adds [x, y, letter, width px, cap height, squeeze] to out, returns the width in metres. */
function write(s: string, x: number, y: number, cap: number, out: number[], ink = 0, squeeze = 1) { const k = cap / font.cap; for (const c of s) { if (c === ' ') { x += 34 * k * squeeze; continue; } const g = font.glyphs[c]; if (!g) continue; out.push(x, y, GLYPH.get(c)! + ink * 64, g[2], cap, squeeze); x += (g[3] + 7) * k * squeeze; } return x; }
const GLYPH = new Map<string, number>(), span = (s: string, cap: number) => { let w = 0; for (const c of s) w += c === ' ' ? 34 : (font.glyphs[c]?.[3] ?? 0) + 7; return Math.max(0, w - 7) * cap / font.cap; };
const boards = new Map<number, { l: number; ink: number[] }>();
/** A street name's plate: the name large, on its right the kind of street above the number of the block. */
function board(name: number, num: number) {
  const key = name * 128 + num / 100; let b = boards.get(key); if (b) return b; const [main, suf] = names[name], ink: number[] = [], no = num ? String(num) : '', cap = .132, sm = .056, w = span(main, cap), right = Math.max(span(suf, sm), span(no, sm)), q = Math.min(1, 1.12 / Math.max(w, .01)), gap = right ? .032 : 0, l = Math.max(.61, w * q + gap + right + .085), x = (-w * q - gap - right) / 2;
  write(main, x, -cap / 2, cap, ink, 0, q); if (suf) write(suf, x + w * q + gap, no ? .012 : -sm / 2, sm, ink); if (no) write(no, x + w * q + gap, suf ? -.068 : -sm / 2, sm, ink); b = { l, ink }; if (boards.size > 4000) boards.clear(); boards.set(key, b); return b;
}
const flags = new Map<number, number[]>();
/** The lines that stop here, two abreast; the number of the stop where the map does not know them. */
function flag(routes: number, ref: number) {
  const key = routes ? routes : -ref; let o = flags.get(key); if (o) return o; o = []; const l = lines[routes]?.split(' ').filter(Boolean).slice(0, 6) ?? []; if (l.length) { const rows = Math.ceil(l.length / 2), cap = rows > 2 ? .046 : .066; l.forEach((t, i) => { const w = span(t, cap), q = Math.min(1, .19 / w), X = l.length === 1 ? 0 : i % 2 ? .108 : -.108; write(t, X - w * q / 2, .02 - (Math.floor(i / 2) + .5) * (.3 / rows) - cap / 2, cap, o!, 0, q); }); }
  else if (ref) { write('STOP', -span('STOP', .04) / 2, -.09, .04, o); write(String(ref), -span(String(ref), .055) / 2, -.18, .055, o); } flags.set(key, o); return o;
}
const STOP: number[] = [], ALL: number[] = [];

function assemble(t: Tile, ctx: Ctx) {
  const d = t.data, a = d.a, X0 = d.x0, Z0 = d.z0, near = t.lod === 0, L: number[][] = NAMES.map(() => []), glyph: number[] = [], solids: number[] = [], lamps: number[] = [], r = runs.get(`${t.i}_${t.j}`), base = r?.[2] ?? 0, known = !!r && r[3] === (a.p_kind?.length ?? 0), seedOf = (k: number) => t.i * 7919 + t.j * 104729 + k;
  const put = (m: string, x: number, y: number, z: number, yaw: number, o: { c?: number; cell?: number; sx?: number; sy?: number; sz?: number; seed?: number; turn?: Turn | null; ped?: boolean; lx?: number; lz?: number } = {}) => { if (!near && !TALL.has(m)) return; const c = o.c ?? 0xffffff, u = o.turn; L[ID.get(m)!].push(x, y, z, yaw, (c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255, (o.cell ?? -1) + 1, o.sx ?? 1, o.sy ?? 1, o.sz ?? 1, HUNG.has(m) ? -1 - (o.seed ?? 0) : o.seed ?? 0, u ? u.cycle : o.lx ?? 0, u ? u.start : o.lz ?? 0, u ? u.green : 0, u ? u.clear : 0); };
  const text = (ink: number[], x: number, y: number, z: number, yaw: number, off: number) => { const c = Math.cos(yaw), s = Math.sin(yaw); for (let k = 0; k < ink.length; k += 6) glyph.push(x + ink[k] * c + s * off, y + ink[k + 1], z - ink[k] * s + c * off, yaw, ink[k + 3], ink[k + 4], ink[k + 2], ink[k + 5]); };
  const shine = (x: number, y: number, z: number, size: number, warm: number) => lamps.push(x, y, z, size, warm ? 1 : 1, warm ? .62 : .76, warm ? .28 : .46, 0), G = ctx.graph;
  if (a.p_kind) for (let k = 0; k < a.p_kind.length; k++) {
    const kind = a.p_kind[k], x = X0 + a.p_pos[k * 2] / 50, z = Z0 + a.p_pos[k * 2 + 1] / 50, yaw = a.p_yaw[k] / 65536 * PI * 2, v = a.p_var[k], id = seedOf(k), s = rnd(id), y = d.height(x, z) + KERB; if (kind === 9 || (!near && kind !== 0 && kind !== 2)) continue;
    if (kind === 0) {
      const node = known ? city.v_node[base + k] : -1, edge = known ? city.v_edge[base + k] : -1, arm = known ? city.v_arm[base + k] / 10 : 0, go = known ? turn(node, edge, G) : null, over = known ? across(node, edge, G) : null, f = yaw + PI, dx = Math.sin(yaw), dz = Math.cos(yaw), tm = go ?? OFF, still = { ...tm, clear: 0 };
      put(arm ? 'signalTall' : 'signalPole', x, y, z, f, { seed: s }); put('signalHead', x, y + 3.3, z, f, { turn: still, seed: s });
      if (arm) { put('signalArm', x, y, z, f, { sx: arm, seed: s }); for (const q of arm > 5.6 ? [.97, .52] : [.95]) put('signalHead', x + dz * arm * q, y + 5.72 + .42 * Math.sin(q * PI / 2), z - dx * arm * q, f, { turn: still, seed: s + q }); }
      put('pedHead', x, y + 2.42, z, v ? f : yaw, { turn: tm, seed: s }); if (!v) put('pedHead', x, y + 2.42, z, Math.atan2(dz, -dx), { turn: over ?? OFF, seed: s });
      if (v && known && near) for (const m of G.out[node]) { const e = G.edges[m]; if (!e.oneway || m === edge) continue; const p = G.along(e, e.a === node ? 6 : e.len - 6); if (Math.abs(p.dx * dz - p.dz * dx) < .75) continue; put('wide', x, y + 1.98, z, f, { cell: p.dx * -dz + p.dz * dx > 0 ? DECAL.right : DECAL.left, seed: s }); break; }
    } else if (kind === 1) { const f = yaw + PI + (s - .5) * .16; put('stop', x, y, z, f, { seed: s, lx: (rnd(id, 1) - .5) * .03, lz: (rnd(id, 2) - .5) * .03 }); const X = x + (rnd(id, 1) - .5) * .03 * 2.4, Z = z + (rnd(id, 2) - .5) * .03 * 2.4; text(STOP, X, y + 2.42, Z, f, .0445); text(ALL, X, y + 1.93, Z, f, .0435); }
    else if (kind === 2) {
      const st = known ? city.v_style[base + k] : 0, tall = 1 + (v ? .13 : 0), sx = Math.sin(yaw), cz = Math.cos(yaw);
      if (st === 1) { put('gold', x, y, z, yaw + PI / 2, { seed: s }); shine(x, y + 9, z, 1.5, 1); shine(x + sx * .7, y + 8.35, z + cz * .7, 1, 1); shine(x - sx * .7, y + 8.35, z - cz * .7, 1, 1); } else if (st === 2) { put('twin', x, y, z, yaw, { seed: s }); shine(x + sx * .58, y + 4.58, z + cz * .58, .9, 1); shine(x - sx * .58, y + 4.58, z - cz * .58, .9, 1); } else if (st === 3) { put('pagoda', x, y, z, yaw, { seed: s }); shine(x, y + 4.7, z, 1.2, 1); }
      else if (st > 3) { const lx = (rnd(id, 3) - .5) * .02, lz = (rnd(id, 4) - .5) * .02; put(st === 4 ? 'woodPole' : 'steelPole', x, y, z, yaw, { seed: s, lx, lz }); put('lampArm', x, y, z, yaw, { seed: s, lx, lz }); shine(x + sx * 2.36, y + 7.83, z + cz * 2.36, 1.1, 0); } else { put('cobra', x, y, z, yaw, { seed: s, sy: tall, c: [0xffffff, 0xf2f4ee, 0xdfe6df, 0xffffff][s * 4 | 0] }); shine(x + sx * 2.42, y + 8.6 * tall, z + cz * 2.42, 1.1, 0); }
      if (near && (st === 0 || st >= 4) && rnd(id, 5) < .42) put('plate', x, y, z, yaw + PI / 2, { cell: (v ? DECAL.park : DECAL.clean) + (rnd(id, 6) * 4 | 0), seed: s });
    } else if (kind === 3) put(Math.hypot(x - GOLDEN[0], z - GOLDEN[1]) < 2 ? 'goldHydrant' : 'hydrant', x, y, z, yaw + (s - .5) * .3, { c: [0xffffff, 0xffffff, 0xffffff, 0x2f62a8, 0x2f62a8, 0xb33a2c, 0x3f8a58, 0x3f8a58, 0xd8b23c][rnd(id, 1) * 9 | 0], seed: s });
    else if (kind === 4) put('bench', x, y, z, yaw, { seed: s }); else if (kind === 5) put('postbox', x, y, z, yaw + (s - .5) * .1, { seed: s }); else if (kind === 6) put('bin', x, y, z, yaw + s, { seed: s });
    else if (kind === 7) { const c = Math.cos(yaw), q = Math.sin(yaw), ok = (lx: number, lz: number) => { const w = d.surface(x + lx * c + lz * q, z - lx * q + lz * c); return w === WALK || w === PLAZA || w === PATH; }; const cell = DECAL.poster + (rnd(id, 2) * 8 | 0), info = known ? city.v_style[base + k] : 0; if ((info & 2 || !(info & 1) && rnd(id, 1) < .3) && ok(-2.2, -.95) && ok(2.2, -.95) && ok(-2.2, .7) && ok(2.2, .7) && ok(0, -1.7)) { put('shelter', x, y, z, yaw, { cell, seed: s }); put('shelterGlass', x, y, z, yaw, { seed: s }); } else { const f = yaw + PI / 2 + (s - .5) * .1, cf = Math.cos(f), sf = Math.sin(f), b = flag(known ? city.v_edge[base + k] : 0, known ? city.v_node[base + k] : 0); put('busFlag', x, y, z, f, { cell: DECAL.bus, seed: s }); text(b, x + .27 * cf, y + 2.62, z - .27 * sf, f, .0105); text(b, x + .27 * cf, y + 2.62, z - .27 * sf, f + PI, .0105); } }
    else if (kind === 10) put('rack', x, y, z, yaw, { seed: s }); else if (kind === 11) put('cabinet', x, y, z, yaw, { seed: s, cell: rnd(id, 1) < .72 ? DECAL.mural + (rnd(id, 2) * 8 | 0) : -1, c: [0xffffff, 0xcfe0cf, 0xe6dcc6][rnd(id, 3) * 3 | 0] }); else if (kind === 13) put('fountain', x, y, z, yaw, { seed: s });
  }
  if (r) for (let k = r[6]; k < r[6] + r[7]; k++) {
    const kind = city.q_k[k], x = X0 + city.q_x[k] / 50, z = Z0 + city.q_z[k] / 50, yaw = city.q_yaw[k] / 65536 * PI * 2, v = city.q_v[k], s = rnd(k, 9), y = d.height(x, z) + KERB; if (kind === 5) { put('parkLamp', x, y, z, yaw, { seed: s, lx: (rnd(k, 1) - .5) * .012, lz: (rnd(k, 2) - .5) * .012 }); shine(x, y + 4.18, z, .85, 0); if (near) solids.push(x, z, .14); continue; }
    if (!near && kind > 1) continue; if (near && kind < 4) solids.push(x, z, [.13, .15, .05, .06][kind]); else if (near) for (const q of [-.5, 0, .5]) solids.push(x + Math.cos(yaw) * q, z - Math.sin(yaw) * q, .24);
    if (kind === 0) put('steelPole', x, y, z, yaw, { seed: s, lx: (rnd(k, 1) - .5) * .014, lz: (rnd(k, 2) - .5) * .014 }); else if (kind === 1) { const o = { seed: s, lx: (rnd(k, 1) - .5) * .03, lz: (rnd(k, 2) - .5) * .03 }; put('woodPole', x, y, z, yaw, o); if (v & 1) put('transformer', x, y, z, yaw + (v & 2 ? PI : 0), o); if (near && v & 2) put('plate', x, y, z, yaw + PI / 2, { cell: DECAL.clean + (s * 4 | 0), seed: s }); }
    else if (kind === 2) put('namePost', x, y, z, yaw, { seed: s }); else if (kind === 3) put(v ? 'meterTwin' : 'meter', x, y, z, yaw + (s - .5) * .25, { seed: s, lx: (rnd(k, 1) - .5) * .024, lz: (rnd(k, 2) - .5) * .024 }); else put('newsRack', x, y, z, yaw, { seed: s, cell: DECAL.news + (v & 3) });
  }
  if (r && near) for (let k = r[8]; k < r[8] + r[9]; k++) {
    let x = X0 + city.n_x[k] / 50, z = Z0 + city.n_z[k] / 50, h = city.n_h[k] / 40; const kind = city.n_k[k], a0 = city.n_yaw[k] / 65536 * PI * 2, b = board(city.n_name[k], city.n_num[k]), y = d.height(x, z) + KERB + h + .12, big = kind === 3 ? 1.75 : 1, yaw = kind === 3 ? a0 + PI : a0 - PI / 2; if (kind === 3) { x += Math.cos(a0) * 1.75; z -= Math.sin(a0) * 1.75; }
    put('blade', x, y, z, yaw, { sx: b.l * big, sy: big, seed: rnd(k, 3) }); const ink = big > 1 ? b.ink.map((v, i) => i % 6 === 0 || i % 6 === 1 || i % 6 === 4 ? v * big : v) : b.ink; text(ink, x, y, z, yaw, .0085); text(ink, x, y, z, yaw + PI, .0085);
  }
  return { L, glyph, solids, lamps, run: r };
}
/** Where the golden hydrant stands: south-east corner of Church and 20th (the first story in public/journey/finds.json). */ const GOLDEN = [850.5, 1332.1];
const ID = new Map(NAMES.map((n, k) => [n, k])), OFF: Turn = { cycle: 60, start: 0, green: 26, cross: 12, clear: 10 };

/** Ribbons for the wires of a tile: [straight, sagging]. */
function wires(r: Int32Array, X0: number, Z0: number) {
  const A: number[][] = [[], []], add = (h: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, d: number, sag: number, tone: number) => { A[h].push(ax, ay, az, Math.round(sag * 100) + d, bx, by, bz, tone); };
  for (let k = r[4]; k < r[4] + r[5]; k++) {
    const t = city.w_t[k], ax = X0 + city.w_ax[k] / 50, az = Z0 + city.w_az[k] / 50, ay = city.w_ay[k] / 50, dx = city.w_bx[k] / 50, dz = city.w_bz[k] / 50, bx = ax + dx, bz = az + dz, by = ay + city.w_by[k] / 50, l = Math.hypot(dx, dz) || 1;
    if (t === 0) add(0, ax, ay, az, bx, by, bz, .016, 0, .35); else if (t === 1) add(0, ax, ay, az, bx, by, bz, .014, 0, .5); else if (t === 2) add(0, ax, ay, az, bx, by, bz, .034, 0, .1); else if (t === 3) add(0, ax, ay, az, bx, by, bz, .055, 0, .8);
    else if (t === 4) { const nx = -dz / l, nz = dx / l, w = l * l / 1150, wob = rnd(k, 1); for (const o of [-1.1, -.42, 1.1]) add(1, ax + nx * o, ay + 10.8, az + nz * o, bx + nx * o, by + 10.8, bz + nz * o, .011, w * .55, .3); for (const o of [-.3, .75]) if (o < 0 || wob < .6) add(1, ax + nx * o, ay + 9.6, az + nz * o, bx + nx * o, by + 9.6, bz + nz * o, .012, w * .7, .1); add(1, ax, ay + 8.5, az, bx, by + 8.5, bz, .026, w * .9, 0); add(1, ax, ay + 6.75, az, bx, by + 6.75, bz, .034, w * .8, 0); if (wob > .35) add(1, ax + nx * .1, ay + 6.35, az + nz * .1, bx + nx * .1, by + 6.35, bz + nz * .1, .022, w * 1.15, 0); }
    else add(1, ax, ay, az, bx, by, bz, .017, Math.min(.9, l * .024), 0);
  }
  return A;
}
function strip(n: number) { const p: number[] = [], ix: number[] = []; for (let k = 0; k <= n; k++) { p.push(k / n, -1, 0, k / n, 1, 0); if (k < n) ix.push(k * 2, k * 2 + 1, k * 2 + 2, k * 2 + 2, k * 2 + 1, k * 2 + 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g; }
function copies(shape: THREE.BufferGeometry, data: number[], a: string, b: string, mat: THREE.Material, name: string, order: number) {
  const g = new THREE.InstancedBufferGeometry(); g.index = shape.index!.clone(); g.setAttribute('position', shape.attributes.position.clone()); const buf = new THREE.InstancedInterleavedBuffer(new Float32Array(data), 8); g.setAttribute(a, new THREE.InterleavedBufferAttribute(buf, 4, 0)); g.setAttribute(b, new THREE.InterleavedBufferAttribute(buf, 4, 4)); g.instanceCount = data.length / 8;
  const bb = new THREE.Box3(), v = new THREE.Vector3(); for (let k = 0; k < data.length; k += 8) { bb.expandByPoint(v.set(data[k], data[k + 1], data[k + 2])); if (a === 'wa') bb.expandByPoint(v.set(data[k + 4], data[k + 5], data[k + 6])); } bb.expandByScalar(1); g.boundingBox = bb; g.boundingSphere = bb.getBoundingSphere(new THREE.Sphere()); const m = new THREE.Mesh(g, mat); m.name = name; m.renderOrder = order; m.matrixAutoUpdate = false; return m;
}

// --- which copies are drawn, and how finely: looked at again when the eye has moved a few metres or turned a few degrees
const last = { x: 1e9, y: 0, z: 0, fx: 0, fz: 0, n: -1 }; let stale = true, haloN = 0; export const stats = { shown: 0, ms: 0, culls: 0 };
function choose(ctx: Ctx) {
  const c = ctx.camera, e = c.matrixWorld.elements, x = e[12], y = e[13], z = e[14], l = Math.hypot(e[8], e[10]) || 1, fx = -e[8] / l, fz = -e[10] / l; const moved = Math.hypot(x - last.x, (y - last.y) * .5, z - last.z), level = Math.abs(e[9]) < .82; if (!stale && moved < 3 + Math.max(0, y - 200) * .02 && fx * last.fx + fz * last.fz > .9945) return;
  const t0 = performance.now(); stale = false; last.x = x; last.y = y; last.z = z; last.fx = fx; last.fz = fz; for (const p of pools) for (const q of p) q.n = 0; haloN = 0; const half = Math.atan(Math.tan(c.fov * PI / 360) * c.aspect) + .22, cs = Math.cos(Math.min(half, PI * .9)), k = tier(ctx).things, night = (ctx.u as any).night?.value > .02; let shown = 0;
  for (const p of parts) {
    const px = Math.max(p.x - x, 0, x - p.x - T), pz = Math.max(p.z - z, 0, z - p.z - T), off = Math.hypot(px, pz); if (off > 1000) continue; if (off > 60 && level) { const mx = p.x + 128 - x, mz = p.z + 128 - z, m = Math.hypot(mx, mz); if ((mx * fx + mz * fz) / m < cs - 190 / m) continue; }
    for (let m = 0; m < p.lists.length; m++) {
      const a = p.lists[m]; if (!a) continue; const def = MODELS[NAMES[m]], far = def.far, n = far.length, end = far[n - 1] * k; if (off > end) continue; const o = pools[m];
      for (let i = 0; i < a.length; i += S) {
        const dx = a[i] - x, dy = a[i + 1] - y, dz = a[i + 2] - z, d = Math.sqrt(dx * dx + dy * dy + dz * dz); if (d > end || (level && d > 42 && dx * fx + dz * fz < cs * Math.hypot(dx, dz))) continue; let q = 0; while (d > far[q] * k) q++; const w = o[q]; if ((w.n + 1) * S > w.buf.array.length) grow(w); const b = w.buf.array as Float32Array; let j = w.n++ * S; for (let s = 0; s < S; s++) b[j++] = a[i + s]; shown++;
      }
    }
    if (night) { const a = p.halo, b = hbuf.array as Float32Array; for (let i = 0; i < a.length && haloN * 8 < b.length; i += 8) { const dx = a[i] - x, dz = a[i + 2] - z; if (level && dx * fx + dz * fz < cs * Math.hypot(dx, dz) - 4) continue; let j = haloN++ * 8; for (let s = 0; s < 8; s++) b[j++] = a[i + s]; } }
  }
  for (const p of pools) for (const q of p) { q.mesh.visible = q.n > 0; q.geo.instanceCount = q.n; if (q.n) { q.buf.clearUpdateRanges(); q.buf.addUpdateRange(0, q.n * S); q.buf.needsUpdate = true; } }
  halo.visible = night && haloN > 0; (halo.geometry as THREE.InstancedBufferGeometry).instanceCount = haloN; if (haloN) { hbuf.clearUpdateRanges(); hbuf.addUpdateRange(0, haloN * 8); hbuf.needsUpdate = true; } stats.shown = shown; stats.ms = performance.now() - t0; stats.culls++;
}

// --- things to bump into: the few poles and meters of our own next to the rider
const solid: Solid[] = Array.from({ length: 20 }, () => ({ x: 1e9, z: 1e9, r: 0, kind: 'pole' })), at = { x: 1e9, z: 1e9 };
function bump(ctx: Ctx) { const { x, z } = ctx.ride; if (Math.hypot(x - at.x, z - at.z) < 2.5) return; at.x = x; at.z = z; let n = 0; for (const p of parts) { if (x < p.x - 9 || z < p.z - 9 || x > p.x + T + 9 || z > p.z + T + 9) continue; const a = p.solids; for (let k = 0; k < a.length && n < solid.length; k += 3) if (Math.abs(a[k] - x) < 8 && Math.abs(a[k + 1] - z) < 8) { const s = solid[n++]; s.x = a[k]; s.z = a[k + 1]; s.r = a[k + 2]; ctx.world.moving.add(s); } } for (let k = n; k < solid.length; k++) if (ctx.world.moving.delete(solid[k])) solid[k].x = 1e9; }

export const feature: Feature = {
  name: 'furniture',
  async init(ctx) {
    root = new THREE.Group(); root.name = 'furniture'; ctx.scene.add(root);
    const [c, letters, decals] = await Promise.all([loadPacked(new URL('furniture/city.bin', document.baseURI).href), tex('glyphs.png', false), tex('decals.webp', true)]); city = c.a; names = c.meta.names; lines = c.meta.lines ?? []; font = c.meta.glyphs; for (const [g, q] of Object.entries<number[]>(font.glyphs)) GLYPH.set(g, q[1] / 128 * 10 + q[0] / 100); for (let k = 0; k < city.run.length; k += 10) runs.set(`${city.run[k]}_${city.run[k + 1]}`, city.run.subarray(k, k + 10));
    { const w = span('STOP', .254), a = .57 / w; write('STOP', -.285, -.127, .254, STOP, 1, a); const q = span('ALL WAY', .09), b = .37 / q; write('ALL WAY', -.185, -.045, .09, ALL, 1, b); }
    mats = materials(ctx, decals, letters, font); strips = [strip(1), strip(9)]; card = new THREE.BufferGeometry(); card.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0], 3)); card.setIndex([0, 1, 2, 0, 2, 3]); (ctx as any).warm.early(copies(strips[0], [0, 0, 0, 0, 0, 0, 0, 0], 'wa', 'wb', mats.wire, 'furniture wires', 4));
    pools = NAMES.map(n => { const m = MODELS[n]; return m.far.map((_, q) => { const k = new Kit(m.far.length === 2 && q === 1 ? 1 : q); m.make(k); const p = pool(`${n} ${q}`, k.done(), m.glass ? mats.sheer : mats.solid, 64, q < (m.shadow ?? 0)); if (m.glass) p.mesh.renderOrder = 3; return p; }); });
    { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); hbuf = new THREE.InstancedInterleavedBuffer(new Float32Array(8 * 6000), 8); hbuf.setUsage(THREE.StreamDrawUsage); g.setAttribute('h0', new THREE.InterleavedBufferAttribute(hbuf, 4, 0)); g.setAttribute('h1', new THREE.InterleavedBufferAttribute(hbuf, 4, 4)); g.instanceCount = 0; halo = new THREE.Mesh(g, mats.halo); halo.name = 'furniture halos'; halo.frustumCulled = false; halo.visible = false; halo.renderOrder = 6; root.add(halo); }
    ctx.on('light', () => { stale = true; }); ctx.on('quality', () => { stale = true; }); (feature as any).stats = stats; (feature as any).mats = mats; (feature as any).pools = pools; (feature as any).parts = parts; (feature as any).names = NAMES;
  },
  tile(t, ctx) {
    if (!city) return; const { L, glyph, solids, lamps, run } = assemble(t, ctx), p: Part = { x: t.data.x0, z: t.data.z0, tall: t.lod === 1, lists: L.map(l => l.length ? new Float32Array(l) : undefined), solids: new Float32Array(solids), halo: new Float32Array(lamps) }; parts.add(p); stale = true; at.x = 1e9;
    let g: THREE.Group | undefined; if (t.lod === 0) { g = new THREE.Group(); if (glyph.length) g.add(copies(card, glyph, 'g0', 'g1', mats.text, 'furniture letters', 2)); if (run) wires(run, t.data.x0, t.data.z0).forEach((a, k) => { if (a.length) g!.add(copies(strips[k], a, 'wa', 'wb', mats.wire, 'furniture wires', 4)); }); }
    return { object: g, dispose() { parts.delete(p); stale = true; at.x = 1e9; g?.traverse((o: any) => o.geometry?.dispose()); } };
  },
  frame(_, ctx) { if (city) choose(ctx); },
  step(_, ctx) { if (city) bump(ctx); }
};
