"""Lamp posts away from the streets: parks, squares, promenades. First the real ones of the street map (highway=street_lamp), where it knows them; then posts along every path it calls lit, GAP metres apart, on alternate sides, where no known lamp is near.
Called by x_furniture.py, which keeps them in public/furniture/city.bin (things of kind PARKLAMP); tools/night/lamps.mjs lights them. Looks at the trees of the tiles: after x_parks.py. Seconds."""
import shapely; from scipy.spatial import cKDTree; from PIL import Image, ImageDraw
from common import *; from s1_read import osm
LAMP, GAP = 2, 27.; ROAD, WALK, PATH, SERVICE, PLAZA, WATER, MIXED = 0, 1, 4, 9, 8, 10, 255; Q = 2      # Q: points a metre of the picture of a tile's ground
CARS = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'busway'}; CARS |= {k + '_link' for k in CARS}
def level(t): return t.get('level', '0') not in ('0', '') or t.get('layer', '0') not in ('0', '') or t.get('tunnel', 'no') != 'no' or t.get('bridge', 'no') != 'no' or t.get('indoor', 'no') != 'no' or t.get('covered', 'no') != 'no'
class Ground:
    """One tile: what a place is made of, what stands there."""
    def __init__(s, i, j, taken):
        m, a = unpack(f'{OUT}/tiles/{i}_{j}.bin'); s.o = np.array((i * T, j * T)); n = int(T) * Q; im = Image.fromarray(np.kron(a['cell'].reshape(64, 64), np.ones((4 * Q, 4 * Q), np.uint8))); d = ImageDraw.Draw(im)
        p = a['gp'].reshape(-1, 2) * (n / 65535); [d.polygon(t, fill=k) for k, b, c in m['groups'] for t in p[a['gi'][b:b + c]].reshape(-1, 6).tolist()]; s.k = np.asarray(im); g = []; o = r = 0; P = a['b_pts'].reshape(-1, 2) / 50 if 'b_pts' in a else []
        for b in range(len(a.get('b_h', []))): c = int(a['b_ring'][r]); g.append(shapely.Polygon(P[o:o + c])); rings = a['b_ring'][r:r + a['b_rings'][b]]; o += int(rings.sum()); r += len(rings)
        s.b = shapely.STRtree(g)
        s.things = [a.get(k, np.zeros(0)).reshape(-1, 2) / 50 for k in ('p_pos', 't_pos')]; s.things[0] = np.r_[s.things[0], taken.get((i, j), np.zeros((0, 2)))]
    def free(s, p, bad):
        q = p - s.o
        if not (.5 < q[0] < T - .5 and .5 < q[1] < T - .5): return False
        x, z = (q * Q).astype(int); near = s.k[max(z - 1, 0):z + 2, max(x - 1, 0):x + 2]
        return not np.isin(near, bad).any() and all(not len(t) or np.hypot(*(t - q).T).min() > r for t, r in zip(s.things, (.9, 1.1))) and not len(s.b.query(shapely.Point(q), 'dwithin', .6))
    def put(s, p): s.things[0] = np.r_[s.things[0], (p - s.o)[None]]
def posts(others):
    """x, z, yaw of every post; others: x, z of what else will stand in the city and is not in the tiles."""
    taken = {}; q = np.floor(others / T).astype(int); [taken.setdefault(tuple(k), []).append(p) for k, p in zip(q.tolist(), others - q * T)]; taken = {k: np.array(v) for k, v in taken.items()}
    nodes, ways, areas = osm(); have = {tuple(t) for t in json.load(open(os.path.join(OUT, 'index.json')))['tiles']}; G = {}; tile = lambda p: (int(p[0] // T), int(p[1] // T)); ground = lambda p: G.get(tile(p)) or (G.setdefault(tile(p), Ground(*tile(p), taken)) if tile(p) in have else None)
    from x_parks import PARKS; up = shapely.union_all([shapely.Polygon(q) for p in PARKS.values() for q in p.get('raised', [])]).buffer(.4); flat = lambda p: not shapely.contains_xy(up, *p)      # no post grows out of a stage or a bed
    street = []
    for i, j in have:
        a = unpack(f'{OUT}/tiles/{i}_{j}.bin')[1]
        if 'p_kind' in a: street.append(a['p_pos'].reshape(-1, 2)[a['p_kind'] == LAMP] / 50 + (i * T, j * T))
    street = cKDTree(np.concatenate(street)); cars = shapely.STRtree([shapely.LineString(w[2]) for w in ways if w[3].get('highway') in CARS and len(w[2]) > 1 and w[3].get('tunnel', 'no') == 'no']); far = lambda p, r: not len(cars.query(shapely.Point(p), 'dwithin', r))
    rails = shapely.STRtree([shapely.LineString(w[2]) for w in ways if w[3].get('railway') in ('tram', 'light_rail', 'rail') and len(w[2]) > 1 and w[3].get('tunnel', 'no') == 'no'])
    turns = [np.array([np.sin(a), np.cos(a)]) for a in np.arange(8) * np.pi / 4]; real, rows = [], []
    for lon, lat, t in nodes:       # known ones: within 2.5 m of where the map has them
        if t.get('highway') != 'street_lamp' or level(t) or 'power' in t or t.get('lamp_mount') in ('high_mast', 'wall', 'wall_mounted', 'suspended'): continue      # power: hung on a pole of the tram's wires
        p = np.array(project(lon, lat), float); g = ground(p) if far(p, 8) and street.query(p)[0] > 9 and not len(rails.query(shapely.Point(p), 'dwithin', 3.2)) else None
        if g is None or real and np.hypot(*(np.array(real) - p).T).min() < 5: continue
        q = next((p + r * u for r in (0, .7, 1.4, 2.4) for u in turns[:8 if r else 1] if flat(p + r * u) and g.free(p + r * u, (ROAD, SERVICE, WATER, PATH) if r < 2 else (ROAD, SERVICE, WATER))), None)
        if q is not None: g.put(q); real.append(q); rows.append((*q, 0))
    known = cKDTree(np.array(real)); grid = {}; near = lambda p, r: any(np.hypot(*(p - q)) < r for u in (-1, 0, 1) for v in (-1, 0, 1) for q in grid.get((int(p[0] // 32) + u, int(p[1] // 32) + v), ()))
    for w in sorted(ways, key=lambda w: w[0]):
        t = w[3]
        if t.get('highway') not in ('footway', 'path', 'pedestrian', 'cycleway', 'steps') or t.get('lit') not in ('yes', 'dusk-dawn', 'sunset-sunrise', 'automatic', '24/7') or t.get('footway') in ('sidewalk', 'crossing') or t.get('cycleway') == 'crossing' or level(t) or len(w[2]) < 2: continue
        l = shapely.LineString(w[2]); n = max(1, round(l.length / GAP))
        for k in range(n):
            at = (k + .5) * l.length / n
            if l.length < 7: continue
            for go in (0, 3, -3, 6, -6):
                a, b = (np.array(l.interpolate(np.clip(at + go + e, 0, l.length)).coords[0]) for e in (-.5, .5)); c, d = (a + b) / 2, (b - a) / max(np.hypot(*(b - a)), 1e-6)
                if not far(c, 9) or street.query(c)[0] < 17 or known.query(c)[0] < 20 or near(c, 18): break       # lit from somewhere else: no post here at all
                g = ground(c); sides = (1, -1) if (k + w[0]) % 2 else (-1, 1); q = None
                if g is None: break
                for s in sides: q = next((e for r in np.arange(1.2, 6.3, .4) if flat(e := c + s * np.array([-d[1], d[0]]) * r) and g.free(e, (ROAD, WALK, SERVICE, WATER, PATH))), None) if q is None else q
                if q is None: q = next((e for s in sides for r in (3, 2.2) if flat(e := c + s * np.array([-d[1], d[0]]) * r) and g.free(e, (ROAD, SERVICE, WATER))), None)
                if q is not None: g.put(q); rows.append((*q, np.arctan2(*(c - q)))); grid.setdefault((int(q[0] // 32), int(q[1] // 32)), []).append(q); break
    print('lamps away from streets: known', len(real), 'along lit paths', len(rows) - len(real), 'in', len({tile(r) for r in rows}), 'tiles'); return np.array(rows)
