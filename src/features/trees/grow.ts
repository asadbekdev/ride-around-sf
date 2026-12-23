/** Turns public/trees/trees.bin (chains of rings, cards, loose triangles) back into meshes. No three.js: runs in the loader's worker and in tools/trees/bake.html. */
export interface Packed { meta: any; a: Record<string, any> }
/** pos 3 floats, nor 4 bytes (-1..1), uv 2 floats, misc 4 bytes: shade, flutter, own number, layer. */
export interface Verts { n: number; pos: Float32Array; nor: Int8Array; uv: Float32Array; misc: Uint8Array; index: Uint16Array | Uint32Array }
export const LAYERS = 27, SIZE = 512, COLS = 7, LEAF = 12, UNDER = 24, LITTER = 25;
const oct = (x: number, y: number, o: Float64Array) => { let z = 1 - Math.abs(x) - Math.abs(y); if (z < 0) { const a = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1), b = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } const l = Math.hypot(x, y, z) || 1; o[0] = x / l; o[1] = y / l; o[2] = z / l; };
/** One tree, lod 0 (near) or 1 (light). quads: four corners for every two triangles and no index (the light trees are drawn by looking corners up). */
export function mesh(p: Packed, m: number, lod: 0 | 1, quads = false): Verts {
  const M = p.meta.models[m], L = M.lods[lod], a = p.a, S = M.ext / 32767, leaf = M.leaf ?? LEAF + M.kind; let nv = 0, ni = 0;
  if (L.w) { let c = 0; for (let k = 0; k < L.w[1]; k++) { const n = a.w_len[L.w[0] + k], s = a.w_side[L.w[0] + k]; nv += quads ? (n - 1) * s * 4 : n * (s + 1); ni += (n - 1) * s * 6; c += n; } } if (L.l) { nv += L.l[1] * 4; ni += L.l[1] * 6; } if (L.r) { nv += quads ? L.r[3] / 6 * 4 : L.r[1]; ni += L.r[3]; }
  const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), uv = new Float32Array(nv * 2), misc = new Uint8Array(nv * 4), index = quads ? new Uint16Array(0) : new Uint16Array(ni); let v = 0, i = 0;
  const put = (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, w: number, ao: number, fl: number, id: number, layer: number) => { pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = z; nor[v * 4] = nx * 127; nor[v * 4 + 1] = ny * 127; nor[v * 4 + 2] = nz * 127; uv[v * 2] = u; uv[v * 2 + 1] = w; misc[v * 4] = ao; misc[v * 4 + 1] = fl; misc[v * 4 + 2] = id; misc[v * 4 + 3] = layer; return v++; };
  if (L.w) {
    let o = L.w[2], ao = o; // w_node and w_ao run in step
    for (let k = 0; k < L.w[1]; k++) {
      const n = a.w_len[L.w[0] + k], s = a.w_side[L.w[0] + k], P = a.w_node as Int16Array, R: number[][] = []; let sx = 1, sy = 0, sz = 0, len = 0, rm = 0; for (let q = 0; q < n; q++) rm = Math.max(rm, P[(o + q) * 4 + 3] / 20000); const round = Math.max(1, Math.round(6.283 * rm * .8 / M.tile));
      for (let q = 0; q < n; q++) {
        const c = (o + q) * 4, b = (o + Math.max(q - 1, 0)) * 4, d = (o + Math.min(q + 1, n - 1)) * 4; let tx = P[d] - P[b], ty = P[d + 1] - P[b + 1], tz = P[d + 2] - P[b + 2]; const l = Math.hypot(tx, ty, tz) || 1; tx /= l; ty /= l; tz /= l; let e = sx * tx + sy * ty + sz * tz; if (Math.abs(e) > .95 && q === 0) { sx = 0; sz = 1; e = tz; } sx -= tx * e; sy -= ty * e; sz -= tz * e; const f = Math.hypot(sx, sy, sz) || 1; sx /= f; sy /= f; sz /= f; const bx = ty * sz - tz * sy, by = tz * sx - tx * sz, bz = tx * sy - ty * sx, r = P[c + 3] / 20000;
        if (q) len += Math.hypot(P[c] - P[c - 4], P[c + 1] - P[c - 3], P[c + 2] - P[c - 2]) * S; const ring: number[] = [];
        for (let j = 0; j <= s; j++) { const t = j / s * 6.28318, x = Math.cos(t), y = Math.sin(t), nx = sx * x + bx * y, ny = sy * x + by * y, nz = sz * x + bz * y; ring.push(P[c] * S + nx * r, P[c + 1] * S + ny * r, P[c + 2] * S + nz * r, nx, ny, nz, j / s * round, len / M.tile, a.w_ao[ao + q]); } R.push(ring);
      }
      const at = (r: number[], j: number) => put(r[j * 9], r[j * 9 + 1], r[j * 9 + 2], r[j * 9 + 3], r[j * 9 + 4], r[j * 9 + 5], r[j * 9 + 6], r[j * 9 + 7], r[j * 9 + 8], 0, 0, M.kind);
      if (quads) { for (let q = 0; q < n - 1; q++) for (let j = 0; j < s; j++) { at(R[q], j + 1); at(R[q], j); at(R[q + 1], j + 1); at(R[q + 1], j); } }
      else { const v0 = v; for (const r of R) for (let j = 0; j <= s; j++) at(r, j); for (let q = 0; q < n - 1; q++) for (let j = 0; j < s; j++) { const b = v0 + q * (s + 1) + j, d = b + s + 1; index[i++] = b + 1; index[i++] = b; index[i++] = d + 1; index[i++] = b; index[i++] = d; index[i++] = d + 1; } }
      o += n; ao += n;
    }
  }
  if (L.l) {
    const U = new Float64Array(3), F = new Float64Array(3), N = new Float64Array(3), D = a.l_dir as Int8Array, Q = a.l_misc as Uint8Array, P = a.l_pos as Int16Array;
    for (let k = L.l[0]; k < L.l[0] + L.l[1]; k++) {
      oct(D[k * 6] / 127, D[k * 6 + 1] / 127, U); oct(D[k * 6 + 2] / 127, D[k * 6 + 3] / 127, F); oct(D[k * 6 + 4] / 127, D[k * 6 + 5] / 127, N); const z = Q[k * 3] / 255 * M.zmax, q = Q[k * 3 + 1], ao = Q[k * 3 + 2], x = P[k * 3] * S, y = P[k * 3 + 1] * S, w = P[k * 3 + 2] * S; let rx = U[1] * F[2] - U[2] * F[1], ry = U[2] * F[0] - U[0] * F[2], rz = U[0] * F[1] - U[1] * F[0]; const l = Math.hypot(rx, ry, rz) || 1; rx /= l; ry /= l; rz /= l;
      const id = (k * 97 + (k >> 3) * 31) & 255, u0 = (q & 1) * .5 + .003, v0 = (q >> 1) * .5 + .003, b = v;
      for (let c = 0; c < 4; c++) { const s = (c & 1) - .5, t = c >> 1, nx = N[0] + rx * s * .7 + U[0] * (t - .5) * .5, ny = N[1] + ry * s * .7 + U[1] * (t - .5) * .5, nz = N[2] + rz * s * .7 + U[2] * (t - .5) * .5, e = Math.hypot(nx, ny, nz) || 1; put(x + rx * s * z + U[0] * t * z, y + ry * s * z + U[1] * t * z, w + rz * s * z + U[2] * t * z, nx / e, ny / e, nz / e, u0 + (c & 1) * .494, v0 + (1 - t) * .494, ao * (t ? 1 : .8), t ? 255 : 40, id, leaf); }
      if (!quads) { index[i++] = b; index[i++] = b + 1; index[i++] = b + 2; index[i++] = b + 1; index[i++] = b + 3; index[i++] = b + 2; }
    }
  }
  if (L.r) {
    const P = a.r_pos as Int16Array, D = a.r_nor as Int8Array, Q = a.r_misc as Uint8Array, I = a.r_ix as Uint16Array, N = new Float64Array(3), one = (k: number) => { const j = L.r[0] + k; oct(D[j * 2] / 127, D[j * 2 + 1] / 127, N); return put(P[j * 3] * S, P[j * 3 + 1] * S, P[j * 3 + 2] * S, N[0], N[1], N[2], Q[j * 4] / 255, 1 - Q[j * 4 + 1] / 255, Q[j * 4 + 2], Q[j * 4 + 3], ((k / L.r[4] | 0) * 61 + 17) & 255, leaf); };
    if (quads) for (let t = L.r[2]; t < L.r[2] + L.r[3]; t += 6) { one(I[t]); one(I[t + 1]); one(I[t + 2]); one(I[t + 4]); } else { const b = v; for (let k = 0; k < L.r[1]; k++) one(k); for (let t = 0; t < L.r[3]; t++) index[i++] = b + I[L.r[2] + t]; }
  }
  return { n: v, pos, nor, uv, misc, index };
}
