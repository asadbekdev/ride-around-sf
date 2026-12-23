"""What the search on the map can find: public/journey/search.bin, read by src/features/journey/search.ts. Shops come from shops.bin, streets and corners from graph.bin.
  addresses  DataSF 3mea-di5p (Enterprise Addressing System, PDDL). Asked for: number, street, position. Nothing else: no units, no parcels, nobody's name.
  spots      parks, museums, theatres, schools, stations, peaks, named buildings .. of the street map (raw/sf.osm.pbf). No shelters, no help for the sick, nothing private.
Run:  .venv/bin/python pipeline/x_search.py [fetch]      (fetch = ask the city for its addresses anew)"""
import sys, re, collections
import requests
from common import *
SRC = os.path.join(RAW, 'addresses.json.gz')
def fetch():
    S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'; out = []; page = 50000
    while True:
        r = S.get('https://data.sf.gov/resource/3mea-di5p.json', params={'$select': 'address_number as n,address_number_suffix as a,street_name as s,street_type as t,longitude as x,latitude as y', '$where': 'address_number is not null and longitude is not null', '$limit': page, '$offset': len(out), '$order': ':id'}, timeout=300); r.raise_for_status(); r = r.json(); out += r
        if len(r) < page: break
    rows = [[int(float(q['n'])), q.get('a', ''), q.get('s', ''), q.get('t', ''), round(float(q['x']), 6), round(float(q['y']), 6)] for q in out]
    with gzip.open(SRC, 'wt') as f: json.dump(rows, f)
    print('addresses', len(rows))
TYPES_ = {'ST': 'Street', 'AVE': 'Avenue', 'DR': 'Drive', 'WAY': 'Way', 'BLVD': 'Boulevard', 'TER': 'Terrace', 'CT': 'Court', 'LN': 'Lane', 'PL': 'Place', 'RD': 'Road', 'CIR': 'Circle', 'HWY': 'Highway', 'ALY': 'Alley', 'PARK': 'Park', 'LOOP': 'Loop', 'STWY': 'Stairway', 'HL': 'Hill', 'PLZ': 'Plaza', 'ROW': 'Row', 'WALK': 'Walk', 'XING': 'Crossing', 'PSGE': 'Passage', 'TUNL': 'Tunnel', '': ''}
key = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\b(saint|st\.?)(?= \w)', 'st', re.sub(r'\bjunior\b', 'jr', re.sub(r'\bmount\b', 'mt', s.lower()))))
# the city's register and the street map do not always agree
ALIAS = {}
def streets():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); return sorted({m['names'][k] for k in a['e_name']} - {''})
def named(s, t, known):
    """The street as the map writes it, or as it would."""
    s = re.sub(r'^0+(?=\d)', '', s.strip()); full = (s + ' ' + TYPES_.get(t, t.title())).strip(); k = key(full)
    if k in ALIAS: return ALIAS[k], True
    if k in known: return known[k], True
    m = re.match(r'(.*?) (NORTH|SOUTH|EAST|WEST|N|S|E|W)$', s)
    if m:
        d = {'N': 'North', 'S': 'South', 'E': 'East', 'W': 'West'}[m[2][0]]
        for q in (f'{m[1]} {TYPES_.get(t, "")} {d}', f'{d} {m[1]} {TYPES_.get(t, "")}'):
            if key(q) in known: return known[key(q)], True
    if key(s) in known: return known[key(s)], True
    return re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda q: q[1] + q[2].lower(), full.title()), False
# what a spot is, by its tags; the words stand in search.ts in the same order
KINDS = ['', 'park', 'museum', 'theatre', 'school', 'library', 'station', 'hill', 'beach', 'church', 'building', 'sight', 'sports', 'hospital', 'pier', 'garden', 'playground', 'civic']
def kind(t):
    g = t.get
    if g('access') in ('private', 'no') or g('social_facility') or g('amenity') in ('social_facility', 'shelter') or any(k.startswith(('disused', 'abandoned', 'demolished', 'razed', 'was:')) for k in t): return ''
    if g('railway') in ('station', 'halt') or g('amenity') == 'ferry_terminal' or g('public_transport') == 'station': return 'station'
    if g('leisure') in ('park', 'nature_reserve', 'dog_park'): return 'park'
    if g('leisure') == 'garden': return 'garden'
    if g('leisure') == 'playground': return 'playground'
    if g('leisure') in ('stadium', 'golf_course', 'marina', 'swimming_pool', 'ice_rink', 'sports_centre', 'pitch', 'track'): return 'sports'
    if g('tourism') in ('museum', 'aquarium', 'zoo'): return 'museum'
    if g('tourism') in ('attraction', 'viewpoint', 'theme_park') or g('historic') in ('monument', 'ship', 'fort', 'castle'): return 'sight'
    if g('amenity') in ('theatre', 'cinema', 'concert_hall', 'music_venue', 'arts_centre', 'conference_centre', 'events_venue'): return 'theatre'
    if g('amenity') in ('school', 'university', 'college'): return 'school'
    if g('amenity') == 'library': return 'library'
    if g('amenity') == 'hospital': return 'hospital'
    if g('amenity') == 'place_of_worship': return 'church'
    if g('amenity') in ('townhall', 'courthouse', 'fire_station', 'police', 'marketplace', 'community_centre'): return 'civic'
    if g('natural') == 'peak': return 'hill'
    if g('natural') == 'beach': return 'beach'
    if g('man_made') in ('pier', 'tower', 'lighthouse', 'bridge') or g('bridge') and g('man_made') == 'bridge': return 'pier' if g('man_made') == 'pier' else 'sight'
    if g('place') in ('square', 'island'): return 'sight'
    lv = re.match(r'\d+', g('building:levels') or ''); h = re.match(r'\d+', g('height') or ''); known = g('wikidata') or g('wikipedia') or lv and int(lv[0]) >= 9 or h and int(h[0]) >= 30
    return 'building' if known and g('building') and g('building') not in ('house', 'detached', 'semidetached_house', 'terrace', 'garage', 'shed', 'hut', 'yes;no') and not any(g(k) for k in ('shop', 'office', 'healthcare', 'craft')) else ''
def roads():
    """Is there a street to stand on within 250 m?"""
    import shapely; m, a = unpack(os.path.join(OUT, 'graph.bin')); P = a['e_pts'].reshape(-1, 2) / 10; o = 0; L = []
    for k, n in enumerate(map(int, a['e_n'])):
        if not a['e_flag'][k] & (128 | 4) and n > 1: L.append(shapely.LineString(P[o:o + n]))
        o += n
    t = shapely.STRtree(L); return lambda X, Z: np.isin(np.arange(len(X)), t.query(shapely.points(np.stack([X, Z], 1)), 'dwithin', 250.)[0])
def spots():
    import osmium, shapely
    fab = osmium.geom.WKBFactory(); P = []
    def add(t, lon, lat, size):
        n = (t.get('name:en') if re.search(r'[\u3040-\u9fff]', t.get('name', '')) else '') or t.get('name', ''); k = kind(t) if 1 < len(n) < 60 else ''
        if k and not re.fullmatch(r'[\d\s\-A-Z]{1,5}', n) and not re.match(r"\d+[-\s\d]* .*(Street|St|Avenue|Ave|Boulevard|Blvd|Drive|Way|Road)\.?$", n) and not re.search(r'house of|residence|shelter|recovery|rehab|garage|women|pylon|senior', n, re.I):
            x, z = project(lon, lat)
            if I0 * T < x < I1 * T and J0 * T < z < J1 * T: P.append((n + ('|' + a if (a := (t.get('short_name') or t.get('alt_name') or '').split(';')[0]) and a.lower() != n.lower() and len(a) < 40 else ''), KINDS.index(k), float(x), float(z), size))
    class H(osmium.SimpleHandler):
        def node(s, n):
            if 'name' in n.tags: add(dict(n.tags), n.location.lon, n.location.lat, 0.)
        def area(s, a):
            if 'name' not in a.tags: return
            try: g = shapely.from_wkb(fab.create_multipolygon(a)); c = g.representative_point() if not g.contains(g.centroid) else g.centroid
            except Exception: return
            add(dict(a.tags), c.x, c.y, g.area * KX * KZ)
    H().apply_file(os.path.join(RAW, 'sf.osm.pbf'), locations=True); ok = roads()(np.array([p[2] for p in P]), np.array([p[3] for p in P])); print('spots without a street', [p[0] for p, q in zip(P, ok) if not q][:40]); P = [p for p, q in zip(P, ok) if q]; P.sort(key=lambda p: -p[4]); out = []      # the biggest of the same name nearby stands for all
    seen = collections.defaultdict(list)
    for p in P:
        if any(abs(q[2] - p[2]) + abs(q[3] - p[3]) < 350 for q in seen[p[0].lower()]): continue
        seen[p[0].lower()].append(p); out.append(p)
    return sorted(out)
def write():
    A = json.load(gzip.open(SRC)); known = {key(n): n for n in streets()}; by = collections.defaultdict(dict); lost = collections.Counter(); out = 0
    X, Z = project([r[4] for r in A], [r[5] for r in A])
    for r, x, z, near in zip(A, X, Z, roads()(X, Z)):
        if not near or not (I0 * T < x < I1 * T and J0 * T < z < J1 * T) or not 0 < r[0] < 20000: out += 1; continue
        n, ok = named(r[2], r[3], known)
        if not ok: lost[n] += 1
        o = by[n].get(r[0])
        if o is None or o[2] and not r[1]: by[n][r[0]] = (float(x), float(z), r[1])      # 12 before 12A
    names = sorted(by); N, num, xs, zs = [], [], [], []
    for n in names:
        l = sorted(by[n].items(), key=lambda q: (q[0] % 2, q[0])); N.append(len(l)); num += [q[0] for q in l]; xs += [round(q[1][0]) for q in l]; zs += [round(q[1][1]) for q in l]
    d = lambda v: np.diff(np.array(v, np.int32), prepend=0).astype(np.int16)
    S = spots(); print(len(S), 'spots', collections.Counter(KINDS[p[1]] for p in S).most_common()); print([p[0] for p in S[::23]][:150])
    k = pack(os.path.join(ROOT, 'public', 'journey', 'search.bin'), dict(streets=names, spots=[p[0] for p in S]), dict(n=np.array(N, np.uint16), num=d(num), x=d(xs), z=d(zs), kind=np.array([p[1] for p in S], np.uint8), size=np.array([min(255, round(p[4] ** .5 / 8)) for p in S], np.uint8), sx=np.array([round(p[2]) for p in S], np.int16), sz=np.array([round(p[3]) for p in S], np.int16)))
    print(len(num), 'numbers on', len(names), 'streets,', k // 1024, 'KB; outside', out, '; streets the map does not have', len(lost), 'with', sum(lost.values()), lost.most_common(70))
if __name__ == '__main__':
    if 'fetch' in sys.argv or not os.path.exists(SRC): fetch()
    write()
