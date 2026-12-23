"""Close views: python tools/fuel/near.py OUT.json PREFIX HOUR x,z ... : under the canopy, a pump, the sign, the shop, from above."""
import json, math, sys
S = json.load(open('public/fuel/fuel.json')); out, prefix, hour, *places = sys.argv[1:]; V = []
def look(name, x, z, tx, tz, eye=None, tilt=0): V.append(dict(out=f'{prefix}{name}.png', at=f'{x:.2f},{z:.2f},{math.degrees(math.atan2(tx - x, -(tz - z))):.1f}', param=[f'hour={hour}'], wait=1.2, tilt=tilt, **({'eye': eye} if eye else {})))
for k, p in enumerate(places):
    v = [float(q) for q in p.split(',')[:2]]; what = p.split(',')[2] if p.count(',') > 1 else 'upsm'; s = min(S, key=lambda s: math.hypot(s['x'] - v[0], s['z'] - v[1])); X, Z = s['x'], s['z']; i = s['i'][0]; a = i[2]; x, z = X + i[0] / 100, Z + i[1] / 100; n = (math.cos(a), -math.sin(a)); d = (math.sin(a), math.cos(a)); q = (i[4] - 1) / 2 * i[5] / 100
    if 'p' in what: look(f'{k}p', x + n[0] * 3.4 - d[0] * (q - 1.2), z + n[1] * 3.4 - d[1] * (q - 1.2), x + d[0] * -q, z + d[1] * -q, tilt=-6)
    if 'u' in what: look(f'{k}u', x + n[0] * 6 - d[0] * 12, z + n[1] * 6 - d[1] * 12, x, z, tilt=4)
    if 's' in what: g = s['sign']; sx, sz = X + g[0] / 100, Z + g[1] / 100; f = (math.sin(g[2]), math.cos(g[2])); look(f'{k}s', sx + f[0] * 9 , sz + f[1] * 9, sx, sz, tilt=8)
    b = next((b for b in s['b'] if 2 in b['f']), None)
    if 'm' in what and b: e = b['f'].index(2); P = b['p']; m = (e + 1) % (len(P) // 2); ax, az, bx, bz = P[e * 2] / 100, P[e * 2 + 1] / 100, P[m * 2] / 100, P[m * 2 + 1] / 100; L = math.hypot(bx - ax, bz - az); nx, nz = (bz - az) / L, -(bx - ax) / L; cx, cz = X + (ax + bx) / 2, Z + (az + bz) / 2; look(f'{k}m', cx + nx * 7.5 + (bx - ax) / L * 2.5, cz + nz * 7.5 + (bz - az) / L * 2.5, cx, cz, tilt=2)
    if 'a' in what: look(f'{k}a', X + d[0] * 32, Z + d[1] * 32, X, Z, eye=24, tilt=-34)
json.dump(V, open(out, 'w'))
