/** node tools/cars/thin.mjs in.bin out.bin   thins groups of triangles for waymo.py, each to its own error. File: uint32 length, JSON [{n, err (metres), least, wn, border}], then for each group n * 9 float32 places and n * 9 directions of the corners. */
import { readFileSync, writeFileSync } from 'node:fs'; import { MeshoptSimplifier as S } from 'meshoptimizer';
await S.ready; S.useExperimentalFeatures = true; const b = readFileSync(process.argv[2]), l = b.readUInt32LE(0), G = JSON.parse(b.subarray(4, 4 + l).toString()), B = b.buffer.slice(b.byteOffset + 4 + l, b.byteOffset + b.length); let o = 0; const out = [], head = [];
for (const g of G) {
  const P = new Float32Array(B, o, g.n * 9), N = new Float32Array(B, o + g.n * 36, g.n * 9); o += g.n * 72; const map = new Map(), v = [], ix = new Uint32Array(g.n * 3);
  for (let i = 0; i < g.n * 3; i++) { const k = `${Math.round(P[i * 3] * 2e4)},${Math.round(P[i * 3 + 1] * 2e4)},${Math.round(P[i * 3 + 2] * 2e4)},${Math.round(N[i * 3] * 24)},${Math.round(N[i * 3 + 1] * 24)},${Math.round(N[i * 3 + 2] * 24)}`; let j = map.get(k); if (j === undefined) { map.set(k, j = v.length); v.push(i); } ix[i] = j; }
  const p = new Float32Array(v.length * 3), n = new Float32Array(v.length * 3); v.forEach((i, j) => { for (let q = 0; q < 3; q++) { p[j * 3 + q] = P[i * 3 + q]; n[j * 3 + q] = N[i * 3 + q]; } }); const w = g.wn ?? .02;
  let r = ix; if (g.err > 0 && g.n > (g.least ?? 12)) r = S.simplifyWithAttributes(ix, p, 3, n, 3, [w, w, w], null, (g.least ?? 12) * 3, g.err, ['ErrorAbsolute', 'Permissive', ...(g.border ? ['LockBorder'] : ['Prune'])])[0];
  const a = new Float32Array(r.length * 3), c = new Float32Array(r.length * 3); r.forEach((j, k) => { for (let q = 0; q < 3; q++) { a[k * 3 + q] = p[j * 3 + q]; c[k * 3 + q] = n[j * 3 + q]; } }); head.push(r.length / 3); out.push(Buffer.from(a.buffer), Buffer.from(c.buffer));
}
const h = Buffer.from(JSON.stringify(head).padEnd(Math.ceil(JSON.stringify(head).length / 4) * 4)), q = Buffer.alloc(4); q.writeUInt32LE(h.length); writeFileSync(process.argv[3], Buffer.concat([q, h, ...out]));
