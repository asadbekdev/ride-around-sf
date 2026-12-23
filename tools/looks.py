"""Pictures of the whole city from the rider's eyes, for the inspector.
.venv/bin/python tools/looks.py list out.json [folder] [seed]     one place in every neighbourhood + the famous ones, along the street, four hours, some looking up, sideways, back
.venv/bin/python tools/looks.py sheet out_prefix cols width a.png b.png ..     sheets of cols x cols with the names written in"""
import sys, os, json, math, random; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pipeline')); from common import unpack, unproject, ROOT
FAMOUS = [('alamo', 37.7762, -122.4328, 90), ('lombard', 37.8021, -122.4187, 90), ('lombard_foot', 37.80195, -122.4180, 270), ('hyde', 37.8030, -122.4192, 355), ('castro', 37.7614, -122.4350, 350), ('mission24', 37.7522, -122.4180, 90), ('valencia', 37.7599, -122.4213, 0),
  ('chinatown', 37.7946, -122.4066, 180), ('fidi', 37.7936, -122.4000, 0), ('market', 37.7855, -122.4058, 45), ('ferry', 37.7947, -122.3951, 60), ('embarcadero', 37.7990, -122.3975, 320), ('sunset', 37.7550, -122.4900, 270), ('ggb_mid', 37.8180, -122.4783, 345), ('ggb_toll', 37.8068, -122.4752, 340), ('ggpark', 37.7700, -122.4700, 270), ('greathwy', 37.7600, -122.5095, 0), ('dolores', 37.7596, -122.4269, 0),
  ('twinpeaks', 37.7525, -122.4477, 40), ('bernal', 37.7440, -122.4150, 60), ('corona', 37.7655, -122.4395, 150), ('wharf', 37.8080, -122.4153, 90), ('pier39', 37.8087, -122.4103, 300), ('northbeach', 37.8000, -122.4095, 320), ('coit', 37.8022, -122.4062, 0), ('union_sq', 37.7879, -122.4080, 90), ('cityhall', 37.7793, -122.4180, 270), ('haight', 37.7699, -122.4470, 270), ('pofa', 37.8027, -122.4478, 180), ('marina_green', 37.8063, -122.4400, 270), ('crissy', 37.8035, -122.4650, 270), ('fortpoint', 37.8095, -122.4760, 0), ('presidio_main', 37.7995, -122.4590, 180), ('ballpark', 37.7790, -122.3905, 90), ('oracle_embarc', 37.7830, -122.3880, 200), ('japantown', 37.7853, -122.4297, 90), ('chase', 37.7680, -122.3880, 180), ('potrero', 37.7599, -122.3990, 0), ('powell', 37.7925, -122.4093, 180), ('california', 37.7919, -122.4100, 90), ('filbert', 37.8008, -122.4180, 90), ('seacliff', 37.7885, -122.4860, 270), ('landsend', 37.7800, -122.5110, 200), ('ftmason', 37.8065, -122.4300, 0), ('baybridge', 37.7895, -122.3885, 60), ('mtdavidson', 37.7395, -122.4540, 200), ('treasure', 37.8235, -122.3710, 180), ('ucsf', 37.7631, -122.4580, 90), ('broadway', 37.7980, -122.4060, 270), ('columbus', 37.7965, -122.4048, 325)]
def places(seed=1):
    m, a = unpack(os.path.join(ROOT, 'public/world/graph.bin')); w, h, s, x0, z0 = m['hood']; R = random.Random(seed); by = {}; o = 0; cls = m['classes']
    for k, n in enumerate(a['e_n'].tolist()):
        p = a['e_pts'][o:o + n * 2].reshape(-1, 2) / 10; o += int(n) * 2; f = int(a['e_flag'][k])
        if f & (128 | 4 | 2) or cls[a['e_cls'][k]] not in ('primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'service') or not m['names'][a['e_name'][k]]: continue
        L = [math.dist(p[q], p[q + 1]) for q in range(n - 1)]
        if sum(L) < 60: continue
        t = sum(L) * R.uniform(.2, .8); q = 0
        while t > L[q]: t -= L[q]; q += 1
        d = (p[q + 1] - p[q]) / L[q]; x, z = p[q] + d * t
        if not (0 <= (z - z0) // s < h and 0 <= (x - x0) // s < w): continue
        b = m['hoods'][a['hood'][int((z - z0) // s) * w + int((x - x0) // s)]]; by.setdefault(b, []).append((x, z, math.degrees(math.atan2(d[0], -d[1])), m['names'][a['e_name'][k]]))
    for b in sorted(by):
        x, z, y, name = R.choice(by[b]); y += R.choice((0, 180)); lon, lat = unproject(x, z); yield (b or 'none').split(' / ')[0].replace(' ', '_').replace('.', ''), float(lat), float(lon), y % 360, name
if sys.argv[1] == 'list':
    out, folder, seed = sys.argv[2], (sys.argv[3:] + ['shots/looks/a'])[0], int((sys.argv[4:] + ['1'])[0]); H = [9, 13, 18.5, 13, 9, 21, 16, 13]; V = []
    for k, (n, la, lo, y, *st) in enumerate(list(FAMOUS) * (seed == 1) + list(places(seed))):
        h = H[k % 8]; extra = {3: dict(tilt=22), 9: dict(turn=80), 15: dict(turn=-80), 21: dict(turn=180)}.get(k % 24, {}) if st else {}; y2 = y + extra.pop('turn', 0)
        V.append({'out': f'{folder}/{k:03d}_{n}_{h}.png', 'll': f'{la:.6f},{lo:.6f},{y:.1f}', 'param': f'hour={h}', **extra, **({'eval': f"scoot.ctx.eyes.yaw={math.radians(y2 - y):.3f}"} if y2 != y else {}), 'street': (st or [''])[0]})
    json.dump(V, open(out, 'w'), indent=0); print(len(V), 'places')
else:
    from PIL import Image, ImageDraw
    pre, cols, w = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); F = sys.argv[5:]
    for c in range(0, len(F), cols * cols):
        P = [(f, Image.open(f).convert('RGB')) for f in F[c:c + cols * cols] if os.path.exists(f)]
        if not P: continue
        h = round(P[0][1].height * w / P[0][1].width); S = Image.new('RGB', (cols * w, -(-len(P) // cols) * h)); D = ImageDraw.Draw(S)
        for k, (f, p) in enumerate(P): x, y = k % cols * w, k // cols * h; S.paste(p.resize((w, h), Image.LANCZOS), (x, y)); t = os.path.basename(f)[:-4]; D.rectangle((x, y, x + 7 * len(t) + 6, y + 13), fill=(0, 0, 0)); D.text((x + 3, y + 1), t, fill=(255, 255, 90))
        S.save(f'{pre}{c // (cols * cols):02d}.jpg', quality=88)
