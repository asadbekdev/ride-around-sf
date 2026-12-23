"""Views of stations from the street, for tools/shot.mjs --views. python tools/fuel/views.py OUT.json PREFIX HOUR x,z[,way[,back]] ..."""
import json, math, sys
S = json.load(open('public/fuel/fuel.json')); out, prefix, hour, *places = sys.argv[1:]; views = []
for k, p in enumerate(places):
    v = [float(q) for q in p.split(',')]; s = min(S, key=lambda s: math.hypot(s['x'] - v[0], s['z'] - v[1])); w = s['w'][int(v[2]) if len(v) > 2 else 0]; b = v[3] if len(v) > 3 else 8; side = v[4] if len(v) > 4 else 3
    x = s['x'] + w[0] / 100 - w[2] * b - w[3] * side; z = s['z'] + w[1] / 100 - w[3] * b + w[2] * side; yaw = math.degrees(math.atan2(s['x'] - x, -(s['z'] - z)))
    views.append(dict(out=f'{prefix}{k}.png', at=f'{x:.1f},{z:.1f},{yaw:.0f}', param=[f'hour={hour}'], wait=1.2, eval="(()=>{const f=scoot.features.find?.(f=>f.name==='fuel')??scoot.features.fuel;return f&&{...f.stats,here:f.here?.size,jobs:f.folk?.jobs.length,cars:[...f.cars?.stands.values()??[]].map(l=>l.length)}})()"))
json.dump(views, open(out, 'w'))
