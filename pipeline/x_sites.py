"""Where San Francisco is being built today: large sites (cleared lot, skeleton, front half on) and small ones (scaffold, skip, van in front of a house).
Fetches the city's list of projects in construction (DataSF 6jgi-cpb4) and the storeys of their permits (i98e-djp9), matches them to our lots, houses and pavements, works out how far each has come by today,
and writes public/sites/sites.json and src/features/sites/taken.json. No names, addresses of people, telephone numbers or descriptions are asked for, kept or written.
  .venv/bin/python pipeline/x_sites.py            fetch anew (falls back on raw/sites.json when the net is away)
  .venv/bin/python pipeline/x_sites.py --kept     use raw/sites.json as it is
Run again after a change to the city data, houses, shops or blocks. See docs/sites.md."""
import collections, datetime, hashlib, pickle, re, subprocess, sys, urllib.parse, urllib.request
import numpy as np, shapely, shapely.ops
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon
from common import *
ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER = range(11)
KEPT, DEST, TAKEN = os.path.join(RAW, 'sites.json'), os.path.join(ROOT, 'public', 'sites', 'sites.json'), os.path.join(ROOT, 'src', 'features', 'sites', 'taken.json')
STAGES = ['dig', 'frame', 'clad', 'small']; TODAY = datetime.date.today(); num = lambda v: float(v or 0)
rnd = lambda *a: int.from_bytes(hashlib.blake2b(repr(a).encode(), digest_size=6).digest(), 'big') / 2**48
# ------------------------------------------------------------------ what was seen: update this table from time to time
# at: a place on the lot. lot: 'osm' the area OpenStreetMap marks as under construction, 'lot' the parcel, or corners. foot: a place on the parcel the house itself takes. keep: places of standing houses that stay.
# seen: day, and what was reported: 'dig', 'foundation', a number of storeys up, 'top' (full height), 'inside' (work on the rooms, front on), 'stopped'. more: weeks the foundation still takes. sure=1: a source says it is at this stage now as well.
SEEN = [
    dict(name='300 De Haro Street', at=(3133, 474), lot='osm', floors=11, make='concrete', seen=('2026-12-02', 'top'), crane=1),                       # SF Standard, 2 Dec 2026
    dict(name='1101-1123 Sutter Street', at=(1630, -1956), lot='lot', keep=[(1670, -1960)], floors=22, make='concrete', seen=('2026-06-29', 8), crane=1, rate=.5),   # SF YIMBY 29 Jun 2026. The garage of 1920 on the corner stays
    dict(name='1515 South Van Ness Avenue', at=(1949, 2341), lot='osm', floors=9, make='concrete', seen=('2026-03-24', 'top')),                             # topped out 24 Mar, work on the rooms from May
    dict(name='160 Freelon Street', at=(3471, -916), lot='osm', foot='osm', floors=9, make='concrete', seen=('2026-04-30', 'top'), row='BRYANT'),                         # topped out 30 Apr 2026
    dict(name='2970 16th Street', at=(1645, 505), lot='osm', foot=(1645, 517), floors=9, make='concrete', seen=('2026-08-26', 'foundation'), more=8, crane=1),
    dict(name='967 Mission Street', at=(2633, -1254), lot='lot', floors=9, make='concrete', seen=('2026-08-20', 'foundation'), more=8, crane=1),
    dict(name='1687 Market Street', at=(1391, -298), lot='osm', floors=15, make='concrete', seen=('2026-08-19', 'foundation'), more=18),
    dict(name='850 Turk Street', at=(1272, -1324), lot='lot', floors=8, make='concrete', seen=('2026-08-24', 'inside')),
    dict(name='750 Golden Gate Avenue', at=(1298, -1219), lot='lot', floors=8, make='concrete', seen=('2026-07-21', 'inside')),
    dict(name='1721 15th Street', at=(1302, 414), lot='lot', floors=6, make='timber', seen=('2026-07-28', 2)),
    dict(name='159 Fell Street', at=(1501, -664), lot='lot', floors=7, make='concrete', seen=('2026-05-11', 2), rate=.2),
    dict(name='401 Parnassus Avenue', at=(-1680, 740), lot='osm', floors=15, make='steel', seen=('2026-09-15', 5), crane=2, sure=1, homes=0),               # hospital; steel goes on until the middle of 2027
    dict(name='11 Frida Kahlo Way A', at=(-1475, 4968), lot=[(-1505, 4945), (-1445, 4945), (-1445, 4990), (-1505, 4990)], floors=6, make='timber', seen=('2026-07-24', 'foundation'), more=10, homes=159, row='FRIDA'),
    dict(name='11 Frida Kahlo Way E', at=(-1475, 4882), lot=[(-1505, 4860), (-1445, 4860), (-1445, 4905), (-1505, 4905)], floors=7, make='timber', seen=('2026-08-18', 'foundation'), more=10, homes=128, row='FRIDA'),
    dict(name='1501 Sunnydale Avenue', at=(1784, 6524), lot=[(1760, 6503), (1816, 6522.8), (1808, 6545.4), (1752, 6525.6)], floors=5, make='timber', seen=('2026-07-21', 'inside')),
    dict(name='3300 Mission Street', at=(1441, 2902), lot='osm', floors=6, make='timber', seen=('2026-03-16', 'inside')),
    dict(name='3637-3657 Sacramento Street', at=(-1338, -1906), lot='lot', floors=4, make='timber', seen=('2026-07-17', 'inside')),
    dict(name='733 Treat Avenue', at=(2146, 1291), lot='lot', floors=5, make='timber', seen=('2026-06-26', 'foundation'), more=10),
    dict(name='811 Valencia Street', at=(1451, 1128), lot='lot', floors=5, make='timber', seen=('2026-06-18', 'inside'), homes=19),
    dict(name='400 Bay Street', at=(2093, -3974), lot='osm', floors=4, make='timber', seen=('2026-07-21', 'dig'), more=16),
    dict(name='2918 Mission Street', at=(1687, 2181), lot='assessor', floors=8, make='concrete', seen=('2026-07-08', 'dig'), more=30, homes=75, extra=1),
    dict(name='50 First Street', at=(3454, -2204), lot='osm', keep='all', floors=56, make='steel', seen=('2026-09-16', 'stopped'), extra=1, sure=1, homes=0),   # the hole at First and Mission: work stopped in 2019, plans for a new tower
    dict(name='30 Van Ness Avenue', at=(1643, -677), lot='osm', floors=47, make='concrete', seen=('2025-07-15', 'stopped'), extra=1, homes=333),                 # foundation begun 2022, on hold since 2023
]
# done, not begun, or not to be found on our map: words in the address
DONE = {'1633 VALENCIA': 'open since 2026', '1035 VAN NESS': 'open since 2026', 'LA SALLE': 'not begun', 'OAKDALE': 'not begun', '1652 SUNNYDALE': 'lot not on our map', '1310 JUNIPERO': 'lot not on our map', '2095 JERROLD': 'lot not on our map', '555 PARNASSUS': 'part of the hospital', 'UCSF PARNASSUS': 'the hospital itself is in the table'}
RATE = dict(concrete=.32, steel=.25, timber=.35)   # storeys a week
HIGH = dict(concrete=3.15, steel=4.5, timber=3.0)

def progress(s):
    """Storeys up and storeys with a front today, and how sure that is: 2 seen, 1 the stage is known but not the storeys, 0 worked out from dates."""
    day, what = s['seen']; w = (TODAY - datetime.date.fromisoformat(day)).days / 7; n, r = s['floors'], s.get('rate') or RATE[s['make']]
    if what == 'stopped': return 0, 0, 2 if s.get('sure') else 1
    if what == 'inside': return n, n, 2
    if what == 'top': up, over = n, w
    else: up = what + w * r if isinstance(what, (int, float)) else max(0, w - s.get('more', 12)) * r; over = max(0, up - n) / r; up = int(min(n, up))
    clad = min(n, over * .3 + max(0, up - (8 if n > 12 else 6))); clad = clad if s['seen'][1] == 'top' or n < 2 else min(clad, n - 1); sure = 2 if what == 'top' or w < 6 else 1 if s.get('sure') else 0; return up, int(clad), sure

def soda(id, **q):
    r = urllib.request.Request(f'https://data.sfgov.org/resource/{id}.json?' + urllib.parse.urlencode({'$' + k: v for k, v in q.items()}), headers={'User-Agent': 'city-build/0.1'}); return json.load(urllib.request.urlopen(r, timeout=60))
STREET = re.compile(r"(\d+(?:\s*(?:-|&|AND|/)\s*\d+)*\s+(?:[A-Z0-9'.]+\s+){0,3}?[A-Z0-9']+\s+(?:STREET|ST|AVENUE|AVE|AV|BOULEVARD|BLVD|DRIVE|DR|WAY|WY|LANE|LN|PLACE|PL|COURT|CT|TERRACE|TER|ROAD|RD|HWY|CIRCLE|CIR))\b")
def fetch():
    rows = soda('6jgi-cpb4', select='blklot,nameaddr,current_status_date,net_pipeline_units,non_residential_net_gsf,non_residential_total_gsf,bpa_no,bpa_form_no,adu,legalization,latitude,longitude', where="current_status='Construction'", limit=5000); assert len(rows) > 100
    ids = sorted({r['bpa_no'] for r in rows if r.get('bpa_no')}); st = {}
    for k in range(0, len(ids), 90):
        for p in soda('i98e-djp9', select='permit_number,number_of_proposed_stories,issued_date', where='permit_number in(' + ','.join(f"'{i}'" for i in ids[k:k+90]) + ')', limit=5000): st[p['permit_number']] = [int(num(p.get('number_of_proposed_stories'))), (p.get('issued_date') or '')[:10]]
    out = []
    for r in rows:
        a = STREET.search(r['nameaddr'].upper()); n, i = st.get(r.get('bpa_no'), [0, '']); x, z = project(num(r['longitude']), num(r['latitude']))      # only the address itself: some entries carry more than that
        out.append(dict(lot=r['blklot'], address=a.group(1) if a else '', since=(r.get('current_status_date') or i or '')[:10], homes=int(num(r.get('net_pipeline_units'))), sqft=int(num(r.get('non_residential_net_gsf'))), all=int(num(r.get('non_residential_total_gsf'))), form=int(num(r.get('bpa_form_no'))), flat=bool(r.get('adu') or r.get('legalization')), floors=n, x=round(float(x), 1), z=round(float(z), 1)))
    return dict(fetched=TODAY.isoformat(), rows=sorted(out, key=lambda r: (r['lot'], r['address'], r['x'])))
def rows():
    if '--kept' not in sys.argv:
        try: d = fetch(); json.dump(d, open(KEPT, 'w'), separators=(',', ':')); print('fetched', len(d['rows']))
        except Exception as e: print('no answer from data.sfgov.org, using the kept list:', repr(e)[:200])
    return json.load(open(KEPT))
# ------------------------------------------------------------------ the city
class City:
    def __init__(s):
        s.tiles = {}; c = unpack(os.path.join(ROOT, 'public', 'furniture', 'city.bin'))[1]; s.posts = collections.defaultdict(list)
        for q in c['run'].reshape(-1, 10): s.posts[int(q[0]), int(q[1])] = [(q[0] * T + c['q_x'][k] / 50, q[1] * T + c['q_z'][k] / 50, .55 if c['q_k'][k] == 4 else .16) for k in range(q[6], q[6] + q[7])]
        for f, get in (('camps/camps.bin', s.camps), ('market/market.json', s.market)):
            try: get(os.path.join(ROOT, 'public', f))
            except (OSError, KeyError, ValueError) as e: print('without', f, repr(e)[:80])
        par = pickle.load(open(os.path.join(STAGE, 'parcels.pkl'), 'rb')); s.lots = [(k, g) for k, g, _ in par if g.geom_type == 'Polygon']; s.by = collections.defaultdict(list); [s.by[k].append(g) for k, g in s.lots]; s.tree = shapely.STRtree([g for _, g in s.lots])
        s.osm = [(g, t) for _, g, t in pickle.load(open(os.path.join(STAGE, 'osm.pkl'), 'rb'))[2] if t.get('building') == 'construction' or t.get('landuse') == 'construction']
    def camps(s, f): m, a = unpack(f); [s.posts[int(r[0]), int(r[1])].append((r[0] * T + a['o_x'][k] / 250, r[1] * T + a['o_z'][k] / 250, .7 + max(m['size'][a['o_kind'][k]]) / 2)) for r in a['run'].reshape(-1, 6) for k in range(r[2], r[2] + r[3])]
    def market(s, f):
        for t, l in json.load(open(f))['tiles'].items(): s.posts[tuple(map(int, t.split('_')))] += [(q[1], q[2], q[4] / 2 + .6) for q in l]
    def tile(s, i, j):
        if (i, j) in s.tiles: return s.tiles[i, j]
        p = f'{OUT}/tiles/{i}_{j}.bin'; t = s.tiles[i, j] = None
        if not os.path.exists(p): return None
        m, a = unpack(p); h = a['h'].reshape(67, 67).astype(np.int64).copy(); h[1:, 0] = h[0, 0] + np.cumsum(h[1:, 0]); t = dict(m=m, a=a, h=np.cumsum(h, 1) / 100, b=[]); o = r = 0
        if 'b_h' in a:
            P = a['b_pts'].reshape(-1, 2) / 50 + [i * T, j * T]
            for b in range(len(a['b_h'])):
                R = []
                for g in range(int(a['b_rings'][b])): n = int(a['b_ring'][r]); r += 1; R.append((P[o:o+n], a['b_face'][o:o+n])); o += n
                t['b'].append(dict(id=int(a['b_id'][b]), i=i, j=j, n=b, pts=R[0][0], face=R[0][1], g=shapely.make_valid(Polygon(R[0][0])), h=a['b_h'][b] / 50, lo=a['b_lo'][b] / 50, hi=a['b_hi'][b] / 50, min=a['b_min'][b] / 50, kind=int(a['b_kind'][b]), trade=int(a['b_trade'][b])))
        t['c'] = [(i * T + a['c_pos'][2*k] / 50, j * T + a['c_pos'][2*k+1] / 50, a['c_yaw'][k] / 65536 * 2 * np.pi) for k in range(len(a['c_yaw']))] if 'c_yaw' in a else []
        s.tiles[i, j] = t; return t
    def around(s, x0, z0, x1, z1): return [t for i in range(int(x0 // T), int(x1 // T) + 1) for j in range(int(z0 // T), int(z1 // T) + 1) if (t := s.tile(i, j))]
    def houses(s, g): b = g.bounds; return [q for t in s.around(b[0] - 60, b[1] - 60, b[2] + 60, b[3] + 60) for q in t['b'] if q['g'].intersects(g)]
    def height(s, x, z):
        t = s.tile(int(x // T), int(z // T))
        if not t: return 0.
        u, v = np.clip([(x % T) / CELL + 1, (z % T) / CELL + 1], 0, 65.999); c, r = int(u), int(v); f, g = u - c, v - r; h = t['h']; return float((h[r, c] * (1 - f) + h[r, c+1] * f) * (1 - g) + (h[r+1, c] * (1 - f) + h[r+1, c+1] * f) * g)
S = 8
class Window:
    """What is underfoot and in the way around a place, 12.5 cm a pixel."""
    def __init__(s, city, x0, z0, x1, z1, gone=()):
        s.x0, s.z0 = x0, z0; W, H = int((x1 - x0) * S), int((z1 - z0) * S); im = Image.new('L', (W, H), WATER); d = ImageDraw.Draw(im); wl = Image.new('L', (W, H), 0); wd = ImageDraw.Draw(wl); st = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(st); px = lambda q: [((a - x0) * S, (b - z0) * S) for a, b in q]
        dot = lambda x, z, r: sd.ellipse([(x - x0 - r) * S, (z - z0 - r) * S, (x - x0 + r) * S, (z - z0 + r) * S], 1); s.cars, s.stops, s.hydrants, s.house, s.dots = [], [], [], [], []; roads = []
        for i in range(int(x0 // T), int(x1 // T) + 1):
            for j in range(int(z0 // T), int(z1 // T) + 1):
                t = city.tile(i, j)
                if not t: continue
                a, X, Z = t['a'], i * T, j * T; c = a['cell'].reshape(64, 64); r0, r1, q0, q1 = (int(np.clip((v - o) / 4 + e, 0, 64)) for v, o, e in ((z0, Z, -1), (z1, Z, 2), (x0, X, -1), (x1, X, 2)))
                for r in range(r0, r1):
                    for q in range(q0, q1):
                        if c[r, q] != 255: d.rectangle([(X + q * 4 - x0) * S, (Z + r * 4 - z0) * S, (X + q * 4 + 4 - x0) * S - 1, (Z + r * 4 + 4 - z0) * S - 1], int(c[r, q]))
                P, I = a['gp'].reshape(-1, 2) * (T / 65535) + [X, Z], a['gi']
                for cls, o, n in sorted(t['m']['groups'], key=lambda g: g[0] == ROAD):
                    F = P[I[o:o+n].astype(int)].reshape(-1, 3, 2); lo, hi = F.min(1), F.max(1)
                    for f in F[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > z0) & (lo[:, 1] < z1)]:
                        d.polygon(px(f), int(cls))
                        if cls == ROAD: roads.append(f)
                more = [(X + a['t_pos'][2*k] / 50, Z + a['t_pos'][2*k+1] / 50, .2 + a['t_size'][k] * .012) for k in range(len(a['t_size']))] if 't_size' in a else []
                if 'p_kind' in a:
                    for k, q in enumerate(a['p_kind']):
                        x, z = X + a['p_pos'][2*k] / 50, Z + a['p_pos'][2*k+1] / 50; more.append((x, z, [.12, .06, .12, .25, .7, .35, .35, .8, .08, .3, .45, .4, .06, .25, .4][q]))
                        if q == 7: s.stops.append((x, z))
                        if q == 3: s.hydrants.append((x, z))
                for x, z, r in more + city.posts[i, j]:
                    if x0 < x < x1 and z0 < z < z1: dot(x, z, r); s.dots.append((x, z, r))
                s.cars += [q for q in t['c'] if x0 - 9 < q[0] < x1 + 9 and z0 - 9 < q[1] < z1 + 9]
        for i in range(int((x0 - 60) // T), int((x1 + 60) // T) + 1):
            for j in range(int((z0 - 60) // T), int((z1 + 60) // T) + 1):
                t = city.tile(i, j)
                for b in t['b'] if t else ():
                    p = b['pts']
                    if b['id'] in gone or b['min'] > 2.5 or p[:, 0].max() < x0 or p[:, 0].min() > x1 or p[:, 1].max() < z0 or p[:, 1].min() > z1: continue
                    s.house.append(b); wd.polygon(px(p), len(s.house) if len(s.house) < 256 else 255)
        s.road = [Polygon(f) for f in roads]; s.cls, s.wall, s.things = np.asarray(im), np.asarray(wl), np.asarray(st).astype(bool)
    def at(s, x, z): return np.clip(((np.asarray(z) - s.z0) * S).astype(int), 0, s.cls.shape[0] - 1), np.clip(((np.asarray(x) - s.x0) * S).astype(int), 0, s.cls.shape[1] - 1)
    def box(s, x, z, ux, uz, a0, a1, b0, b1, step=.2):
        """Classes, walls and things in a rectangle: a along u, b along the way to the right hand of it (nx, nz) = (-uz, ux)."""
        A, B = np.meshgrid(np.arange(a0, a1 + .01, step), np.arange(b0, b1 + .01, step)); k = s.at(x + A * ux - B * uz, z + A * uz + B * ux); return s.cls[k], s.wall[k], s.things[k]
# ------------------------------------------------------------------ large sites
def straight(g, tol=.5):
    g = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda p: p.area); g = shapely.geometry.polygon.orient(Polygon(g.exterior).simplify(tol), 1.); p = np.asarray(g.exterior.coords)[:-1]; keep = [k for k in range(len(p)) if np.hypot(*(p[k] - p[k - 1])) > 1.2]; return p[keep] if len(keep) > 2 else p
def grow(p, w):
    """Moves each side of a lot out to the pavement or the neighbour's wall (or back to it)."""
    n = len(p); L = []
    for k in range(n):
        a, b = p[k], p[(k + 1) % n]; l = np.hypot(*(b - a)); u = (b - a) / l; o = np.array([u[1], -u[0]]); s = np.arange(min(.6, l / 3), l - min(.5, l / 3) + .01, .4); t = np.arange(-3.2, 4.4, .1); P = a + s[:, None, None] * u + t[None, :, None] * o; r, c = w.at(P[..., 0], P[..., 1]); bad = (w.wall[r, c] > 0) | np.isin(w.cls[r, c], (ROAD, WALK, PLAZA, WATER)); first = np.where(bad.any(1), t[bad.argmax(1)], 9.); d = np.percentile(first, 12); L.append((a + o * (d - .1 if d < 4 else .2), u))
    out = []
    for k in range(n):
        (a, u), (b, v) = L[k - 1], L[k]; q = u[0] * v[1] - u[1] * v[0]
        if abs(q) < .12: out.append(b); continue
        m = ((b[0] - a[0]) * v[1] - (b[1] - a[1]) * v[0]) / q; out.append(a + u * m)
    g = Polygon(out); return g if g.is_valid and .75 < g.area / Polygon(p).area < 1.7 and max(np.hypot(*(np.array(out) - p).T)) < 9 else Polygon(p).buffer(-.1)
def retreat(g, w):
    """OpenStreetMap draws some sites over a lane that is closed: ours stay behind the pavement."""
    p = straight(g)
    for k in range(len(p)):
        a, b = p[k], p[(k + 1) % len(p)]; l = np.hypot(*(b - a)); u = (b - a) / l; o = np.array([u[1], -u[0]])
        if l < 6: continue
        s = np.arange(2, l - 2, .4); t = np.arange(.2, 14, .1); P = a + s[:, None, None] * u - t[None, :, None] * o; cl = w.cls[w.at(P[..., 0], P[..., 1])]; street = np.isin(cl, (ROAD, WALK)).mean(0) > .3
        if (np.isin(cl[:, :14], (ROAD, WALK)).mean() > .5 or (cl[:, :14] == ROAD).mean() > .3) and not street.all(): d = t[len(street) - 1 - street[::-1].argmax()] if street[-1] == False else 0; g = g.difference(Polygon([a - u * 3 + o, b + u * 3 + o, b + u * 3 - o * d, a - u * 3 - o * d])) if d else g
    g = g.buffer(-1.5, join_style='mitre').buffer(1.5, join_style='mitre'); return g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area)
def grid(city, b, m=6):
    i0, j0, i1, j1 = int((b[0] - m) // 4), int((b[1] - m) // 4), int((b[2] + m) // 4) + 1, int((b[3] + m) // 4) + 1; return [i0, j0, i1 - i0 + 1, j1 - j0 + 1, *(round(city.height(i * 4 + .001, j * 4 + .001) * 100) for j in range(j0, j1 + 1) for i in range(i0, i1 + 1))]
def frontage(w, p, k):
    """How deep the pavement is along a side, and what stands on it: list of (s, metres to the road, nearest thing)."""
    a, b = p[k], p[(k + 1) % len(p)]; l = np.hypot(*(b - a)); u = (b - a) / l; o = np.array([u[1], -u[0]]); s = np.arange(.25, l, .25); t = np.arange(.1, 9, .1); P = a + s[:, None, None] * u + t[None, :, None] * o; r, c = w.at(P[..., 0], P[..., 1]); cl = w.cls[r, c]; road = cl == ROAD; deep = np.where(road.any(1), t[road.argmax(1)], 9.); th = w.things[r, c] | (w.wall[r, c] > 0); first = np.where(th.any(1), t[th.argmax(1)], 9.); walk = (np.isin(cl[:, 2:14], (WALK, PLAZA, YARD, SERVICE)).mean(1) > .8); return s, deep, first, walk, l, u, o
def runs(ok, s):
    out, k = [], 0
    while k < len(ok):
        if not ok[k]: k += 1; continue
        e = k
        while e + 1 < len(ok) and ok[e + 1]: e += 1
        out.append((float(s[k]), float(s[e]))); k = e + 1
    return out
def juts(w, a, u, o, s, t=np.arange(.4, 5, .1)):
    """How far a wall reaches over the pavement at one spot along a side."""
    hit = w.wall[w.at(a[0] + u[0] * s + o[0] * t, a[1] + u[1] * s + o[1] * t)] > 0; return t[len(hit) - 1 - hit[::-1].argmax()] if hit[:4].any() else 0
def flush(g, w):
    """Where a neighbour's front stands further out than the lot, the lot is brought out to it (if enough pavement is left): else the covered walkway would end at that wall."""
    p = straight(g, .5); add = []
    for k in range(len(p)):
        a, b = p[k], p[(k + 1) % len(p)]; l = np.hypot(*(b - a)); u = (b - a) / l; o = np.array([u[1], -u[0]])
        if l < 5: continue
        _, deep, _, walk, *_ = frontage(w, p, k)
        if (deep < 9).mean() < .5 or walk.mean() < .4: continue
        jut = max(juts(w, a, u, o, s) for s in (-.7, l + .7))
        if jut > .8 and np.percentile(deep, 25) - jut > 2.3: add.append(Polygon([a, b, b + o * (jut - .1), a + o * (jut - .1)])); print('   brought out', round(jut, 1), 'of', round(float(np.median(deep)), 1), 'side', k)
    q = shapely.unary_union([g, *(v.buffer(.02) for v in add)]); return q if q.geom_type == 'Polygon' else g
r2 = lambda v: round(float(v), 2)
def build(city, s, row, taken):
    at = Point(*s['at']); hold = [g for g, _ in city.osm if g.contains(at)]; lot = s['lot']
    if lot == 'osm' and hold: g = min((q for q in hold if q.area > 200), key=lambda q: q.area) if s.get('foot') != 'osm' else max(hold, key=lambda q: q.area)
    elif isinstance(lot, list): g = Polygon(lot)
    elif isinstance(lot, Polygon): g = lot
    else: ks = city.tree.query(at, 'intersects'); g = min((city.lots[k][1] for k in ks), key=lambda q: q.area) if len(ks) else None
    if g is None: print('no lot for', s['name']); return None
    g = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area); keep, gone, hs = s.get('keep', []), [], city.houses(g)
    for b in hs:
        if keep == 'all' or any(b['g'].contains(Point(*k)) for k in keep) or b['g'].intersection(g).area < .45 * b['g'].area and b['g'].intersection(g).area < .4 * g.area: continue
        gone.append(b)
    if s.get('wide'): g = shapely.unary_union([g, *(b['g'].buffer(.05) for b in gone)])
    x0, z0, x1, z1 = g.bounds; w = Window(city, x0 - 14, z0 - 14, x1 + 14, z1 + 14, {b['id'] for b in gone}); left = shapely.unary_union([b['g'].buffer(.12, join_style='mitre') for b in w.house])
    g = retreat(g, w); g = g.difference(left.buffer(.3)).buffer(-.6, join_style='mitre').buffer(.6, join_style='mitre'); p = straight(g); g = grow(p, w).difference(left).buffer(-.4, join_style='mitre').buffer(.4, join_style='mitre'); g = max(getattr(g.difference(shapely.unary_union(w.road).buffer(.35)).buffer(-1).buffer(1, join_style='mitre'), 'geoms', [g]), key=lambda q: q.area) if any(q.intersects(g) for q in w.road) else g; g = flush(g, w).difference(left).buffer(-.4, join_style='mitre').buffer(.4, join_style='mitre'); g = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area); p = straight(g, .5); g = Polygon(p) if Polygon(p).is_valid else g
    if g.area < 60: print('too small', s['name'], g.area); return None
    for b in gone: m = b['pts'].mean(0); taken.append(dict(x=r2(m[0]), z=r2(m[1]), r=1, note='under construction: ' + s['name']))
    up, clad, sure = progress(s); stage = 0 if up < 1 else 1 if up < s['floors'] else 2; n = len(p); edges, walks, best = [], [], None
    for k in range(n):
        S_, deep, first, walk, l, u, o = frontage(w, p, k); near = w.wall[w.at(p[k][0] + u[0] * S_ + o[0] * .5, p[k][1] + u[1] * S_ + o[1] * .5)] > 0; kind = 0 if near.mean() > .6 else 1 if (deep < 9).mean() > .5 and walk.mean() > .4 else 2; edges.append(kind)
        if kind != 1 or l < 6: continue
        if best is None or l > best[1]: best = (k, l)
        # the covered walkway: posts stand .15 m from the hoarding and `d` out; trees and posts must stay outside, and the road half a metre away
        for d in (2.5, 2.1, 1.8):
            q = [(a, b) for a, b in runs((deep > d + .4) & (first > d + .25) & walk & ~near, S_) if b - a > 5]
            if sum(b - a for a, b in q) > .35 * l or d == 1.8: break
        q = [(a + 2.1 * (juts(w, p[k], u, o, a - .9) > .8), b - 2.1 * (juts(w, p[k], u, o, b + .9) > .8)) for a, b in q]      # where a wall stands in the way at its end, one steps out before it
        walks += [[k, r2(a + .1), r2(b - .1), d] for a, b in sorted(q, key=lambda e: e[0] - e[1])[:2] if b - a > (5 if l < 15 else 8)]
    # the gate, on the longest side with a street, away from the walkway's posts if there is room
    gate = None
    if best: k, l = best; gw = 6. if l > 16 else 4.; gate = [k, r2(l * (.28 if rnd(s['name'], 1) < .5 else .72) - gw / 2), gw]
    foot = None
    if isinstance(s.get('foot'), tuple): ks = city.tree.query(Point(*s['foot']), 'intersects'); foot = min((city.lots[k][1] for k in ks), key=lambda q: q.area).intersection(g.buffer(-.6, join_style='mitre')) if len(ks) else None
    elif s.get('foot') == 'osm': foot = min(hold, key=lambda q: q.area).intersection(g.buffer(-.5, join_style='mitre'))
    foot = foot if foot is not None and foot.area > 90 else g.buffer(-.9, join_style='mitre'); foot = foot.buffer(-1.5, join_style='mitre').buffer(1.5, join_style='mitre'); fp = straight(foot, .6)
    if s.get('house') and best:      # a house of its own: it leaves the back of the lot open
        k = best[0]; a = p[k]; u = p[(k + 1) % n] - a; u /= np.hypot(*u); q = Polygon([a - u * 60, a + u * 60, a + u * 60 + np.array([-u[1], u[0]]) * 17, a - u * 60 + np.array([-u[1], u[0]]) * 17]).intersection(Polygon(fp)); q = q if q.geom_type == 'Polygon' else max(q.geoms, key=lambda v: v.area); fp = straight(q, .6) if q.area > 40 else fp
    foot = Polygon(fp); hole = None
    if s['floors'] < 13 and s['make'] != 'steel':
        q = foot.buffer(-15.5 if foot.area > 2200 else -13, join_style='mitre'); q = q if q.geom_type == 'Polygon' else max(q.geoms, key=lambda v: v.area) if len(q.geoms) else q
        if q.area > 70: hole = straight(q, 1.2)
    k = max(range(len(fp)), key=lambda k: np.hypot(*(fp[(k + 1) % len(fp)] - fp[k])) * (1 if s['make'] != 'steel' else 1)); u = fp[(k + 1) % len(fp)] - fp[k]; u /= np.hypot(*u); base = max(city.height(*q) for q in fp); low = min(city.height(*q) for q in fp); base = base * .55 + low * .45 + .14; H = HIGH[s['make']]; top = 4.4 + (s['floors'] - 1) * H; now = 4.4 + (up - 1) * H if up else 0
    c = np.asarray(foot.centroid.coords[0]); out = dict(name=s['name'], stage=stage, sure=sure, seen=s['seen'][0], floors=s['floors'], up=up, clad=clad, make=['concrete', 'steel', 'timber'].index(s['make']), homes=s.get('homes', row['homes'] if row else 0), idle=int(s['seen'][1] == 'stopped'), tile=[int(c[0] // T), int(c[1] // T)], seed=int(rnd(s['name']) * 65535), lot=[r2(v) for v in p.ravel()], edge=edges, foot=[r2(v) for v in fp.ravel()], base=r2(base), floor=H, ax=[round(float(u[0]), 4), round(float(u[1]), 4)], walk=walks, gate=gate, hg=grid(city, g.bounds))
    if hole is not None: out['hole'] = [r2(v) for v in hole.ravel()]
    if s.get('crane'):
        cr = []; inner = foot.buffer(-4.5); inner = inner if not inner.is_empty else foot
        for q in range(s['crane']): f = [.32, .7][q] if s['crane'] > 1 else .3 + rnd(s['name'], 5) * .4; m = c + u * (f - .5) * np.ptp((fp - c) @ u) * .8; m = np.asarray(shapely.ops.nearest_points(inner, Point(*m))[0].coords[0]); cr.append([r2(m[0]), r2(m[1]), r2(base + (top if s['floors'] > 12 or stage == 2 else max(now, top * .8)) + 13 + q * 9), [52, 46][q] if s['floors'] > 8 else 42, int(rnd(s['name'], 7, q) * 6283) / 1000])
        out['crane'] = cr
    # the pit: the largest rectangle along the main side
    if stage == 0:
        inn = g.buffer(-1.6, join_style='mitre'); v = np.array([-u[1], u[0]]); hit = None; lp = p @ np.stack([u, v], 1); a0, b0 = lp.min(0); a1, b1 = lp.max(0)
        for W_ in np.arange(6, min(a1 - a0, 70), 2):
            for D_ in np.arange(6, min(b1 - b0, 70), 2):
                if hit and W_ * D_ <= hit[0]: continue
                for a in np.arange(a0 + W_ / 2, a1 - W_ / 2 + .1, 2):
                    for b in np.arange(b0 + D_ / 2, b1 - D_ / 2 + .1, 2):
                        if hit and W_ * D_ <= hit[0]: break
                        q = [u * (a + e * W_ / 2) + v * (b + f * D_ / 2) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                        if inn.contains(Polygon(q)): hit = (W_ * D_, a, b, W_, D_)
        if hit:
            _, a, b, W_, D_ = hit; deep = 9. if s['floors'] > 25 else 5. if s['floors'] > 5 else 2.6
            if W_ > D_ and W_ > 20: cut = .34; a -= W_ * cut / 2; W_ *= 1 - cut            # room at one end for the machines
            elif D_ > 20: cut = .34; b -= D_ * cut / 2; D_ *= 1 - cut
            m = u * a + v * b; out['pit'] = [r2(m[0]), r2(m[1]), r2(W_), r2(D_), deep]; g2 = g.difference(Polygon([u * (a + e * (W_ / 2 + 1.5)) + v * (b + f * (D_ / 2 + 1.5)) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
        else: g2 = g
    else: g2 = g.difference(foot.buffer(.8))
    # where the digger stands and swings
    if stage < 2 and not out['idle']:
        q = g2.buffer(-3.4)
        if not q.is_empty:
            q = max(getattr(q, 'geoms', [q]), key=lambda v: v.area); m = shapely.ops.polylabel(q, .5); out['dig'] = [r2(m.x), r2(m.y), round(rnd(s['name'], 9) * 6.28, 2)]
        # a crawler crane where there is no tower crane and room enough
        q = g2.buffer(-3.7).difference(Point(*out['dig'][:2]).buffer(9.5)) if 'dig' in out else g2.buffer(-3.7)
        if 'crane' not in out and not s.get('house') and not q.is_empty:
            q = max(getattr(q, 'geoms', [q]), key=lambda v: v.area); m = shapely.ops.polylabel(q, .5) if q.area > .5 else q.representative_point(); aim = out['pit'][:2] if 'pit' in out else c; out['rig'] = [r2(m.x), r2(m.y), round(float(np.arctan2(aim[0] - m.x, aim[1] - m.y)), 2)]; g2 = g2.difference(m.buffer(4.6))
    spots = []; free = g2.buffer(-1.3)
    if not free.is_empty:      # places for men, piles and huts in the open part of the lot
        fx0, fz0, fx1, fz1 = free.bounds
        for k in range(160):
            m = Point(fx0 + rnd(s['name'], 'x', k) * (fx1 - fx0), fz0 + rnd(s['name'], 'z', k) * (fz1 - fz0))
            if free.contains(m) and all(np.hypot(m.x - a[0], m.y - a[1]) > 3.4 for a in spots) and ('dig' not in out or np.hypot(m.x - out['dig'][0], m.y - out['dig'][1]) > 8.5): spots.append((r2(m.x), r2(m.y)))
            if len(spots) == 9: break
    out['spots'] = [v for q in spots for v in q]; print(f"{s['name'][:30]:30} {STAGES[stage]:5} sure {sure} up {up}/{s['floors']} front {clad} lot {g.area:.0f} m2 foot {foot.area:.0f} sides {edges} walks {[(k, round(b - a), d) for k, a, b, d in walks]} gone {len(gone)} {'crane ' + str(len(out['crane'])) if 'crane' in out else ''} {'pit ' + str(out['pit'][2:]) if 'pit' in out else ''} {'rig' if 'rig' in out else ''}", flush=True)
    size = np.sqrt(g.area) / 2; return out, [r2(c[0]), r2(c[1]), stage, r2(size), r2(now if up else 2.5), 0 if out['idle'] else [.8, 1, .45][stage]]
# ------------------------------------------------------------------ small ones
SCAFFOLD, SKIP, VAN, TOILET, TIMBER, CONES, BAGS = range(7)
def front_of(b, at):
    """The straight face of a house towards its street: start, way along, way out, length."""
    p, f = b['pts'], b['face']; n = len(p); L = []
    A = 0.; 
    for k in range(n): A += p[k][0] * p[(k + 1) % n][1] - p[(k + 1) % n][0] * p[k][1]
    for k in range(n):
        if f[k] != 1: continue
        d = p[(k + 1) % n] - p[k]; l = np.hypot(*d)
        if l > .4: L.append((l, d / l, p[k], p[(k + 1) % n]))
    if not L: return None
    l, u, *_ = max(L, key=lambda e: sum(q[0] for q in L if abs(q[1] @ e[1]) > .985)); o = np.array([u[1], -u[0]]) * (1 if A > 0 else -1); q = [e for e in L if abs(e[1] @ u) > .985]; out = max(max(e[2] @ o, e[3] @ o) for e in q); q = [e for e in q if min(e[2] @ o, e[3] @ o) > out - 2.]; t = [v @ u for e in q for v in (e[2], e[3])]; a, b_ = min(t), max(t); return u * a + o * out, u, o, b_ - a
def kerb(w, x, z, u, o, reach):
    """Free kerb spaces before a front: middle and direction of a car there. Only where cars park on both sides or the line of parked cars goes on, and nobody's gate is blocked but the site's own."""
    out = []; near = [(c, (np.array(c[:2]) - [x, z]) @ u, (np.array(c[:2]) - [x, z]) @ o) for c in w.cars]; line = [(a, d, c) for c, a, d in near if 1.5 < d < 9.5 and abs(np.sin(c[2]) * u[0] + np.cos(c[2]) * u[1]) > .97]
    if not line: return out
    d0 = min(d for a, d, c in line); line = sorted((a, d, c) for a, d, c in line if d < d0 + 1.); A = [a for a, _, _ in line]
    for m in np.arange(-reach, reach + .1, .5):
        if any(abs(a - m) < 5.7 for a in A): continue
        left, right = [a for a in A if a < m], [a for a in A if a > m]
        if not left or not right or right[0] - left[-1] > 24: continue
        e = min(line, key=lambda c: abs(c[0] - m)); d = np.interp(m, A, [c[1] for c in line]); q = np.array([x, z]) + u * m + o * d
        if any(np.hypot(*(np.array(h) - q)) < 5.5 for h in w.hydrants) or any(np.hypot(*(np.array(h) - q)) < 16 for h in w.stops): continue
        cl, wl, _ = w.box(q[0], q[1], u[0], u[1], -3.3, 3.3, -.8, .8)
        if (cl != ROAD).mean() > .02 or wl.any(): continue
        out.append((abs(m), q, e[2][2]))
    return sorted(out, key=lambda v: v[0])
def small(city, rows, done, taken):
    cand = []
    for r in rows:
        at = Point(r['x'], r['z'])
        if any(g.distance(at) < 6 for g in done): continue
        lots = city.by.get(r['lot']) or [city.lots[k][1] for k in city.tree.query(at, 'intersects')]
        if not lots: continue
        g = min(lots, key=lambda q: q.distance(at)); hs = [b for b in city.houses(g) if b['min'] < 2.5 and b['g'].intersection(g).area > .5 * b['g'].area and b['g'].area > 30]
        if not hs: continue
        fr = [(f, b) for b in hs if (f := front_of(b, at))]
        if not fr: continue
        f, b = max(fr, key=lambda e: e[1]['g'].area); cand.append((r, b, f, g.area))
    ask = [dict(tile=[b['i'], b['j']], a=[r2(v) for v in f[0]], u=[round(float(v), 5) for v in f[1]], o=[round(float(v), 5) for v in f[2]], l=r2(f[3]), lo=b['lo']) for _, b, f, _ in cand]; q = subprocess.run(['node', os.path.join(ROOT, 'tools', 'sites', 'fronts.mjs')], input=json.dumps(ask), capture_output=True, text=True, cwd=ROOT)
    try: ans = json.loads(q.stdout)
    except ValueError: raise SystemExit('sites: tools/sites/fronts.mjs does not answer, sites.json stays as it was\n' + q.stderr[-1500:])
    if q.stderr.strip(): print(q.stderr[-600:])
    out, places, count = [], [], collections.Counter()
    for (r, b, f, area), sh in zip(cand, ans):
        a, u, o, l = f; mid = a + u * l / 2; w = Window(city, mid[0] - 24, mid[1] - 24, mid[0] + 24, mid[1] + 24); L = []; key = (r['lot'], r['address']); big = r['homes'] >= 5 or r['sqft'] >= 8000 or r['all'] > 30000; own = r2(b['lo'])
        s_ = np.arange(.2, l, .25); t = np.arange(.15, 9, .1); P = a + s_[:, None, None] * u + t[None, :, None] * o; k = w.at(P[..., 0], P[..., 1]); road = w.cls[k] == ROAD; deep = np.where(road.any(1), t[road.argmax(1)], 9.); th = w.things[k]; first = np.where(th.any(1), t[th.argmax(1)], 9.); walk = float(np.median(deep)); H = (b['lo'] + b['hi']) / 2 + b['h']
        scaf = False
        if (not r['flat'] or big) and sh['ok'] and 4.4 < l and b['h'] < 24 and rnd(*key, 'sc') < (1 if big else .72):
            off = max(.3, sh['up'] + .16); d = 1.05; e = off + d                    # clear of bays and cornices
            room = [q for q in runs((first > e + .15) & (deep > e + 1.45), s_) if q[1] - q[0] > 3.8]; ok = sh['foot'] < 1.7
            if room and ok and walk < 8.9:
                p0, p1 = max(room, key=lambda q: q[1] - q[0]); full = p1 - p0 > l - .9; p0, p1 = (0, l) if full else (p0, p1); q = a + u * p0; L.append([SCAFFOLD, r2(q[0]), r2(q[1]), r2(p1 - p0), r2(off), d, r2(H + (1. if rnd(*key, 'h') < .7 else -1.5)), 1 if rnd(*key, 'net') < .72 else 0]); scaf = True
        ks = kerb(w, *mid, u, o, min(9, l / 2 + 2)); road_y = lambda q: r2(city.height(*q))
        for kind, p in ((SKIP, .75 if big else .34 if scaf else .3), (VAN, .85)):
            if not ks or rnd(*key, 'k', kind) > p: continue
            _, q, yaw = ks[0]; L.append([kind, r2(q[0]), r2(q[1]), round(float(yaw), 3)]); ks = [v for v in ks if np.hypot(*(v[1] - q)) > 7.2]
        # on the pavement against the wall, or in the front yard: always 1.45 m free beside it
        side = []
        for kind, p, wide, dep in ((TOILET, .3 if not scaf else .22, 1.15, 1.15), (TIMBER, .42, 3.4, .85), (BAGS, .4, 1.2, 1.)):
            if rnd(*key, 's', kind) > p or not sh['ok']: continue
            for m in sorted(np.arange(wide / 2 + .1, l - wide / 2, .3), key=lambda m: rnd(*key, kind, int(m * 10))):
                on = (s_ > m - wide / 2 - .1) & (s_ < m + wide / 2 + .1); near = max((v for x_, v in zip(sh['at'], sh['low']) if m - wide / 2 - .2 < x_ < m + wide / 2 + .2), default=0)
                if near > .5 or not on.any() or deep[on].min() < near + dep + 1.65 or first[on].min() < near + dep + .3 or any(abs(m - e[0]) < (wide + e[1]) / 2 + .3 for e in side) or any(m + wide / 2 > g0 and m - wide / 2 < g1 for g0, g1 in sh['doors']): continue
                q = a + u * m + o * (near + .12 + dep / 2); side.append((m, wide)); L.append([kind, r2(q[0]), r2(q[1]), round(float(np.arctan2(o[0], o[1])), 3)]); break
        if not L: continue
        for e in L: count[e[0]] += 1
        i, j = int(mid[0] // T), int(mid[1] // T); out.append(dict(tile=[i, j], seed=int(rnd(*key) * 65535), u=[round(float(v), 4) for v in u], o=[round(float(v), 4) for v in o], things=L)); places.append([r2(mid[0]), r2(mid[1]), 3, r2(l / 2), r2(b['h'] if scaf else 2), .3 if scaf else .15])
    print('small', len(cand), 'with a street front ->', len(out), dict(zip(('scaffold', 'skip', 'van', 'toilet', 'timber', 'cones', 'bags'), (count[k] for k in range(7))))); return out, places
def main():
    d = rows(); R = d['rows']; city = City(); taken, big, places, done, left = [], [], [], [], []
    seen = list(SEEN)
    def match(r):
        for s in seen:
            if s.get('extra'): continue
            if (s['row'] in r['address'] and np.hypot(s['at'][0] - r['x'], s['at'][1] - r['z']) < 200) if s.get('row') else np.hypot(s['at'][0] - r['x'], s['at'][1] - r['z']) < 45 and (not r['address'] or re.match(r'\d+', s['name']).group() in r['address']): return s
    hit = {}
    for r in R:
        if any(k in r['address'] for k in DONE) or r['lot'] == '2634A011': r['out'] = 1; continue
        s = match(r)
        if s: hit.setdefault(s['name'], r); r['out'] = 1
    hosp = next((s for s in seen if s['name'].startswith('401 Par')), None)
    for s in seen:
        row = hit.get(s['name'])
        if not row and not s.get('extra') and not s.get('row') and s is not hosp: print('no longer on the city\'s list, taken as finished:', s['name']); continue
        if s['lot'] == 'assessor': s = {**s, 'lot': 'lot', 'wide': 1}
        q = build(city, s, row, taken)
        if q: big.append(q[0]); places.append(q[1]); done.append(Polygon(np.array(q[0]['lot']).reshape(-1, 2)))
    # the rest of the large ones and all new houses on empty lots: worked out from the permit
    for r in R:
        if r.get('out'): continue
        at = Point(r['x'], r['z']); large = r['homes'] >= 5 or r['sqft'] >= 8000; lots = city.by.get(r['lot']) or [city.lots[k][1] for k in city.tree.query(at, 'intersects')]
        if not lots or any(g.distance(at) < 6 for g in done): continue
        g = min(lots, key=lambda q: q.distance(at)); hs = [b for b in city.houses(g) if b['g'].intersection(g).area > .4 * b['g'].area and b['g'].area > 25]; new = r['form'] in (1, 2) or large and not r['form'] and not hs
        if not new or not large and hs or not 90 < g.area < 6000 or not r['since']: continue
        n = r['floors'] or max(2, min(6, round(r['homes'] * 90 / max(1, g.area * .7)))) or 3; s = dict(name=r['address'].title() or 'A house', at=(r['x'], r['z']), lot=g, floors=n if large else min(n, 4), make='steel' if not r['homes'] and large else 'timber' if n < 7 else 'concrete', seen=(r['since'], 'dig'), more=20 if large else 26, rate=None if large else .12, house=not large)
        q = build(city, s, r, taken)
        if q: r['out'] = 1; q[0]['house'] = int(not large); big.append(q[0]); places.append(q[1]); done.append(Polygon(np.array(q[0]['lot']).reshape(-1, 2)))
    for r in R:
        if not r.get('out') and (r['homes'] >= 5 or r['sqft'] >= 8000 or r['all'] > 30000): left.append(r['address'])
    print('large projects inside standing houses (scaffold):', left); sm, pl = small(city, [r for r in R if not r.get('out')], done, taken)
    os.makedirs(os.path.dirname(DEST), exist_ok=True); f = json.dumps(dict(made=TODAY.isoformat(), fetched=d['fetched'], stages=STAGES, places=places + pl, big=big, small=sm), separators=(',', ':')); open(DEST + '.part', 'w').write(f); os.replace(DEST + '.part', DEST); json.dump(taken, open(TAKEN, 'w'), indent=0); c = collections.Counter((STAGES[b['stage']], b['sure']) for b in big); print('large', len(big), dict(c), 'small', len(sm), f'{len(f) / 1024:.0f} KB', f'{time.time() - T0:.0f} s')
T0 = time.time()
if __name__ == '__main__': main()
