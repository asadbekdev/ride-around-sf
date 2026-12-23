/** Where the scooters stood: the props of kind `scooter` in every tile -> public/journey/scooters.bin, int16 pairs x, z in quarter metres.   node tools/journey/scooters.mjs   (run it again after the pipeline) */
import { writeFileSync, readFileSync } from 'node:fs'; import { ROOT, tiles, unpack } from './city.mjs';
const K = JSON.parse(readFileSync(ROOT + 'public/world/index.json')).props.indexOf('scooter'), out = [];
for (const t of tiles()) { const { a } = unpack(t.f); if (!a.p_kind) continue; for (let k = 0; k < a.p_kind.length; k++) if (a.p_kind[k] === K) out.push([t.i * 256 + a.p_pos[k * 2] / 50, t.j * 256 + a.p_pos[k * 2 + 1] / 50]); }
out.sort((p, q) => p[0] - q[0]); writeFileSync(ROOT + 'public/journey/scooters.bin', Buffer.from(new Int16Array(out.flat().map(v => Math.round(v * 4))).buffer)); console.log(out.length, 'scooters', out.length * 4, 'bytes');
