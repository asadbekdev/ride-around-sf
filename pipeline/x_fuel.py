"""Gas stations: which are there today, their canopies, rows of pumps, shop, price sign, ways in from the street.
Reads raw/ (street map, parcels, surveyed footprints) and public/world (tiles), writes public/fuel/fuel.json and src/features/fuel/taken.json. Run again after a change to the city data:
  .venv/bin/python pipeline/x_fuel.py [--map dir]     (--map draws plans to look at)
All lengths in fuel.json are centimetres from the station's middle. Heights are not in there. See docs/fuel.md."""
import collections, pickle, sys, zlib
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from common import *
ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER = range(11); FT = os.path.join(RAW, 'fuel', 'footprints.pkl')
hsh = lambda *s: zlib.crc32('/'.join(map(str, s)).encode()) / 2**32
# ------------------------------------------------------------------ what the map does not say. Places in metres (x, z); the nearest station within 25 m is meant
CLOSED = {}      # (x, z): why it is left out. Looked up on 22 Dec 2026: 16th and Guerrero was shut from Dec 2025 for new tanks, 1501 Van Ness was rebuilt; both go on. Oak and Divisadero (shut, being pulled down) is not on the map any more
#   canopy / shop / no: places on the buildings that are one, or have nothing to do with it (the rest is worked out); split: this building is a shop with a canopy grown on, cut it at its inner corner
MEND = {(552, 4546): dict(shop=[(546, 4530)]), (-11, 5123): dict(shop=[(-29, 5112)], canopy=[(-5, 5108), (-21, 5125)]), (-4196, -1512): dict(split=1), (1527, 170): dict(split=1), (3095, 5087): dict(split=1), (2699, 7134): dict(split=1), (-1872, -1761): dict(shop=[(-1871, -1779)]),
    (3947, 1501): dict(canopy=[(3947, 1501)]), (159, -2045): dict(canopy=[(159, -2045)]), (-610, -3173): dict(canopy=[(-614, -3173)], no=[(-632, -3172), (-630, -3173), (-629, -3170)]), (541, -3403): dict(shop=[(542, -3410)], no=[(524.5, -3403.7), (523, -3404)])}
poly = lambda g: [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .01]
def biggest(g): p = poly(g); return max(p, key=lambda q: q.area) if p else Polygon()
def rect(g):
    """Smallest box around a shape: middle, unit vector along its long side, half length, half width."""
    c = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = c[1] - c[0], c[2] - c[1]; la, lb = np.hypot(*a), np.hypot(*b); m = c.mean(0); return (m, a / la, la / 2, lb / 2) if la >= lb else (m, b / lb, lb / 2, la / 2)
def tidy(g, tol=.35):
    """Corners that matter, turning so that outside is on the side of (dz, -dx), like walls of the tiles."""
    p = np.asarray(shapely.geometry.polygon.orient(Polygon(g.exterior).simplify(tol), 1.).exterior.coords)[:-1]; keep = [k for k in range(len(p)) if np.hypot(*(p[k] - p[k - 1])) > .3]; return p[keep] if len(keep) > 2 else p
class City:
    def __init__(s): s.t = {}
    def tile(s, i, j):
        if (i, j) not in s.t: f = f'{OUT}/tiles/{i}_{j}.bin'; s.t[i, j] = unpack(f) if os.path.exists(f) else None
        return s.t[i, j]
    def around(s, x, z, r):
        for i in range(int((x - r) // T), int((x + r) // T) + 1):
            for j in range(int((z - r) // T), int((z + r) // T) + 1):
                if (t := s.tile(i, j)): yield i, j, *t
    def ground(s, x, z, r=48):
        """Shapes of road, pavement and the rest around a place."""
        out = collections.defaultdict(list); w = box(x - r, z - r, x + r, z + r)
        for i, j, m, a in s.around(x, z, r):
            X, Z = i * T, j * T; c = a['cell'].reshape(64, 64)
            for q in np.argwhere(c != 255): u, v = X + q[1] * 4, Z + q[0] * 4; abs(u + 2 - x) < r + 2 and abs(v + 2 - z) < r + 2 and out[int(c[q[0], q[1]])].append(box(u, v, u + 4, v + 4))
            P = a['gp'].reshape(-1, 2) * (T / 65535) + [X, Z]
            for cls, o, n in m['groups']:
                F = P[a['gi'][o:o + n].astype(int)].reshape(-1, 3, 2); F = F[(np.abs(F.mean(1) - [x, z]) < r + 2).all(1)]; out[int(cls)] += [g for g in shapely.polygons(F) if g.area > 1e-4] if len(F) else []
        return {k: unary_union([g.buffer(.004, join_style='mitre') for g in v]).intersection(w) for k, v in out.items()}
    def houses(s, x, z, r=60):
        for i, j, m, a in s.around(x, z, r):
            if 'b_h' not in a: continue
            P = a['b_pts'].reshape(-1, 2) / 50 + [i * T, j * T]; o = q = 0
            for b in range(len(a['b_h'])):
                R = [];
                for k in range(int(a['b_rings'][b])): n = int(a['b_ring'][q]); q += 1; R.append(P[o:o + n]); o += n
                p = R[0]
                if abs(p[:, 0].mean() - x) < r and abs(p[:, 1].mean() - z) < r: yield dict(p=p, g=shapely.make_valid(Polygon(p)), at=p.mean(0), min=a['b_min'][b] / 50, h=a['b_h'][b] / 50, kind=int(a['b_kind'][b]))
    def things(s, x, z, r=48):
        """Trees, lamps, signals, hydrants on the pavement: what a way in should not run into."""
        for i, j, m, a in s.around(x, z, r):
            for n, w in (('t_pos', .9), ('p_pos', .7)):
                if n in a:
                    p = a[n].reshape(-1, 2) / 50 + [i * T, j * T]; k = a['p_kind'] if n[0] == 'p' else None; ok = (np.abs(p - [x, z]) < r).all(1)
                    for q in np.flatnonzero(ok): yield (*p[q], 9 if k is not None and k[q] in (0, 1, 7) else 3 if n[0] == 't' else 2 if k is not None and k[q] in (2, 3) else 1)
def footprints(where):
    """The survey's outlines near the stations, with their heights (the whole list takes a minute to read: kept)."""
    key = [(round(x), round(z)) for x, z in where]
    if os.path.exists(FT):
        k, v = pickle.load(open(FT, 'rb'))
        if k == key: return v
    tree = STRtree([Point(*p) for p in where]); out = []
    for r in json.load(gzip.open(os.path.join(RAW, 'footprints.json.gz'))):
        for ring in (r.get('shape') or {}).get('coordinates', ()):
            x, z = project(*np.array(ring[0]).T[:2])
            if len(tree.query(Point(x.mean(), z.mean()), 'dwithin', 65)): out.append((shapely.make_valid(Polygon(np.stack([x, z], 1))), float(r.get('hgt_median_m') or 0)))
    os.makedirs(os.path.dirname(FT), exist_ok=True); pickle.dump((key, out), open(FT, 'wb')); return out
def cut_L(g, at):
    """A building with an arm: the parts left when it is cut at its inner corners; [the arm at `at`, the rest]."""
    p = tidy(g, .8); best = None; n = len(p)
    for k in range(n):
        a, b, c = p[k - 1], p[k], p[(k + 1) % n]; e, f = b - a, c - b
        if e[0] * f[1] - e[1] * f[0] > -.5: continue       # only inner corners
        for d in (e / np.hypot(*e), -f / np.hypot(*f)):
            q = [x for x in poly(shapely.ops.split(biggest(g), LineString([b - d * .01, b + d * 90])))]
            if len(q) < 2: continue
            q.sort(key=lambda x: x.distance(Point(*at))); arm = q[0]; fill = arm.area / (arm.minimum_rotated_rectangle.area + 1e-6); v = fill * 2 - abs(arm.area - 130) / 200
            if arm.area > 45 and (best is None or v > best[0]): best = (v, arm, unary_union(q[1:]))
    return (best[1], biggest(best[2])) if best else (g, None)

def stations():
    nodes, ways, areas = pickle.load(open(os.path.join(STAGE, 'osm.pkl'), 'rb')); tiles = {tuple(t) for t in json.load(open(os.path.join(OUT, 'index.json')))['tiles']}; F = []
    for a, b, t in nodes:
        if t.get('amenity') == 'fuel': x, z = project(a, b); F.append((float(x), float(z), None, t))
    F += [(g.centroid.x, g.centroid.y, g, t) for _, g, t in areas if t.get('amenity') == 'fuel']; total = len(F); F = [f for f in F if (int(f[0] // T), int(f[1] // T)) in tiles]
    B = [(biggest(g), t) for _, g, t in areas if t.get('building', 'no') != 'no' and g.area > 5]; bt = STRtree([g for g, _ in B]); par = [(k, g) for k, g, _ in pickle.load(open(os.path.join(STAGE, 'parcels.pkl'), 'rb'))]; pt = STRtree([g for _, g in par])
    wash = [g for _, g, t in areas if t.get('amenity') == 'car_wash']; N = [(Point(*map(float, project(a, b))), t) for a, b, t in nodes if t.get('amenity') in ('car_wash', 'charging_station', 'compressed_air') or t.get('shop')]; N += [(g.centroid, t) for _, g, t in areas if t.get('amenity') == 'charging_station' or t.get('shop')]; nt = STRtree([p for p, _ in N])
    serv = [LineString(p) for _, _, p, t in ways if t.get('highway') == 'service' and len(p) > 1]; st = STRtree(serv); main = [(LineString(p), t) for _, _, p, t in ways if t.get('highway') in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified') and t.get('tunnel', 'no') == 'no']; mt = STRtree([l for l, _ in main])
    # one station may be on the map several times: every canopy, or a point and an area
    F.sort(key=lambda f: (f[2] is None, f[0])); own = list(range(len(F))); lotof = [set(int(k) for k in pt.query(Point(f[0], f[1]), 'within')) for f in F]
    for a in range(len(F)):
        for b in range(a):
            d = np.hypot(F[a][0] - F[b][0], F[a][1] - F[b][1])
            if d < 20 or d < 45 and lotof[a] & lotof[b]: own[a] = own[b]; break
    G = collections.defaultdict(list); [G[own[k]].append(F[k]) for k in range(len(F))]; groups = list(G.values()); fp = footprints([(f[0][0], f[0][1]) for f in groups]); ft = STRtree([g for g, _ in fp]); city = City(); out = []; taken = []; print('on the map', total, 'inside the city', len(F), 'stations', len(groups))
    for grp in groups:
        x0, z0 = float(np.mean([f[0] for f in grp])), float(np.mean([f[1] for f in grp])); near = lambda D: next((v for (a, b), v in D.items() if np.hypot(a - x0, b - z0) < 25), None)
        if (why := near(CLOSED)): print(f'left out ({x0:.0f},{z0:.0f}): {why}'); continue
        mend = near(MEND) or {}; at = Point(x0, z0); pts = [Point(f[0], f[1]) for f in grp]; site = unary_union([f[2] for f in grp if f[2] is not None and 'building' not in f[3] and 'height' not in f[3]] or [Polygon()]); own_ = [f[2] for f in grp if f[2] is not None and ('building' in f[3] or 'height' in f[3])]
        # --- the lot: parcels under the station, and empty ones that belong to it
        R = [int(k) for k in bt.query(at, 'dwithin', 42)]; roofs = [B[k][0] for k in R if B[k][1]['building'] in ('roof', 'carport')]; seed = unary_union([*pts, *own_, site.buffer(-1), *[g for g in roofs if g.distance(unary_union(pts)) < 14]]); lot = [k for k in pt.query(seed, 'intersects') if par[k][1].intersection(seed.buffer(1)).area > .12 * min(par[k][1].area, 60)]; big = lambda k: [b for b in R if B[b][1]['building'] not in ('roof',) and B[b][0].intersection(par[k][1]).area > .3 * B[b][0].area and (B[b][0].area > 330 or float(str(B[b][1].get('height', '4')).split()[0] or 4) > 7)]
        L = unary_union([par[k][1] for k in lot]) if lot else at.buffer(24)
        if lot and L.area < 700:
            for k in pt.query(L, 'dwithin', .6):
                if k not in lot and par[k][1].distance(at) < 24 and par[k][1].area < 1100 and not big(k) and (any(B[b][0].intersection(par[k][1]).area > 20 for b in R if B[b][1]['building'] == 'roof') or st.query(par[k][1].buffer(-2), 'intersects').size and any(serv[q].intersects(L.buffer(-1.5)) for q in st.query(par[k][1].buffer(-2), 'intersects'))): L = L.union(par[k][1])
        L = unary_union([L.buffer(.5, join_style='mitre'), site]).buffer(-.5, join_style='mitre')
        gr = city.ground(x0, z0); road = gr.get(ROAD, Polygon()); walk = unary_union([gr.get(WALK, Polygon())]); L = biggest(L.difference(road.buffer(1.2))) if L.area else L
        # --- which building is what
        cand = []; seen = set()
        for k in R:
            g, t = B[k]; g = g if g.is_valid else biggest(shapely.make_valid(g))
            if g.intersection(L).area < .55 * g.area: continue
            q = [h for f, h in (fp[i] for i in ft.query(g, 'intersects')) if f.intersection(g).area > .4 * g.area]; h = float(str(t.get('height', '')).split()[0] or 0) if t.get('height') else 0; n = [N[i][1] for i in nt.query(g.buffer(1.5), 'intersects')]
            shop = any('shop' in v for v in n) or t.get('shop') or t['building'] in ('retail', 'commercial', 'industrial', 'apartments'); m, _, hl, hw = rect(g); cand.append(dict(g=g, t=t, h=h or (max(q) if q else 4), med=max(q) if q else h, shop=shop, repair=any(v.get('shop') == 'car_repair' for v in n), fill=g.area / (4 * hl * hw), me=any(p.within(g) for p in pts), roof=t['building'] in ('roof', 'carport'), wash=t.get('amenity') == 'car_wash' or any(w.intersection(g).area > .4 * g.area for w in wash)))
        [cand.append(dict(g=biggest(g), t={}, h=5, med=5, shop=False, repair=False, fill=1, me=True, roof=True, wash=False)) for g in own_ if not any(c['g'].intersection(g).area > .6 * g.area for c in cand)]
        hit = lambda c, k: any(c['g'].buffer(.8).contains(Point(*q)) for q in mend.get(k, ())); cand = [c for c in cand if not hit(c, 'no')]; can = [c for c in cand if hit(c, 'canopy') or c['roof'] and c['g'].area > 24 and not hit(c, 'shop')]
        if 'split' in mend:
            c = min((c for c in cand if c['g'].area > 90), key=lambda c: c['g'].distance(at), default=None)
            if c: a, b = cut_L(c['g'], (x0, z0)); c['parts'] = 1; can = [{**c, 'g': a}]; cand = [d for d in cand if d is not c] + ([{**c, 'g': b, 'shop': True, 'me': False}] if b is not None else [])
        if not can: can = [c for c in cand if c['me'] and not c['shop'] and c['g'].area > 30 and not hit(c, 'shop')]
        if not any(c['roof'] for c in can) and 'canopy' not in mend and 'split' not in mend: can += [c for c in cand if c not in can and not c['shop'] and not c['wash'] and not hit(c, 'shop') and (c['h'] == 5 or c['med'] >= 4.9) and 4.4 < max(c['h'], c['med']) < 7 and 34 < c['g'].area < 330 and c['fill'] > .9]
        rest = [c for c in cand if not any(c is d for d in can) and c['g'].area > 5 and not any(c['g'].intersection(d['g']).area > .6 * c['g'].area and c['g'].area > 40 for d in can)]; C = [c['g'] for c in can]
        if not C: print(f'no canopy ({x0:.0f},{z0:.0f})', [(round(c["g"].area), c["h"], c["med"], c["me"]) for c in cand]); q = biggest(L.buffer(-3)); m, u, hl, hw = rect(q) if q.area > 20 else (np.array([x0, z0]), np.array([1., 0]), 6, 4); C = [Polygon([m + u * a * min(hl * .6, 8) + np.array([-u[1], u[0]]) * b * min(hw * .5, 4.2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])]
        C = [biggest(g.difference(road.buffer(.4))) for g in C]; U = unary_union(C); shops = [c for c in rest if c['g'].distance(U) < 26 and max(c['h'], c['med']) < 6.8 and c['g'].area < 420 and not c['wash']]; W = [c for c in rest if c['wash'] and c['g'].area < 420 and c not in shops]
        # --- the ground that gets a new floor: the lot around canopy and shop, without other houses
        H = [h for h in city.houses(x0, z0) if h['min'] < 2.5]; mine = lambda h: any(h['g'].intersection(g).area > .45 * min(h['g'].area, g.area) for g in [*C, *[c['g'] for c in cand if c.get('parts')], *[c['g'] for c in shops + W]]); gone = [h for h in H if mine(h) and h['g'].area < 700]; stay = unary_union([h['g'].buffer(.02) for h in H if not mine(h)] or [Polygon()])
        ring = unary_union([U, *[c['g'] for c in shops]]); ring = ring.convex_hull.buffer(13) if False else L if lot and L.area < 2300 else ring.minimum_rotated_rectangle.buffer(9.5, join_style='mitre'); floor = L.intersection(ring).difference(stay).difference(road.buffer(.05)); floor = biggest(floor.buffer(-.35, join_style='mitre').buffer(.35, join_style='mitre').simplify(.12)); hard = unary_union([U.buffer(1.7, join_style='mitre'), *[c['g'].buffer(1.2, join_style='mitre') for c in shops]])
        # --- ways in: where the map has a drive across the pavement, else one or two for each side that lies on a street
        kerbs = shapely.boundary(road).intersection(floor.buffer(9)); K = [np.asarray(l.coords) for l in getattr(kerbs, 'geoms', [kerbs]) if l.geom_type == 'LineString' and l.length > .05]; kl = shapely.line_merge(shapely.MultiLineString(K)) if K else LineString(); lines = [l for l in getattr(kl, 'geoms', [kl]) if l.length > 5]; tk = list(city.things(x0, z0)); cuts = []; low = [g.buffer(.6) for g in (floor, )][0]
        def way_in(l, s, hw):
            p, a, b = (np.array(l.interpolate(np.clip(q, 0, l.length)).coords[0]) for q in (s, s - 1.2, s + 1.2)); t = b - a; k = np.hypot(*t)
            if k < 1.8: return None
            t /= k; n = np.array([-t[1], t[0]]); n = -n if road.contains(Point(*(p + n * .5))) else n; r = LineString([p + n * .3, p + n * 9]).intersection(floor)
            if r.is_empty or road.contains(Point(*(p + n * .5))): return None
            far = Point(*p).distance(r)
            for v in (-hw, hw):      # the kerb runs straight as far as it is let down, and the lot lies behind all of it
                if road.boundary.distance(Point(*(p + t * v))) > .45 or LineString([p + t * v * .8 + n * .3, p + t * v * .8 + n * 9]).intersection(floor).is_empty: return None
            if far > 7.5: return None
            bad = sum(w for x, z, w in tk if abs((x - p[0]) * t[0] + (z - p[1]) * t[1]) < hw + .7 and -1 < (x - p[0]) * n[0] + (z - p[1]) * n[1] < far + .5) + 4 * unary_union([stay, *[c['g'] for c in shops + W]]).intersection(Polygon([p - t * hw, p + t * hw, p + t * hw + n * (far + 5), p - t * hw + n * (far + 5)])).area / 20
            return dict(p=p, n=n, t=t, hw=hw, far=far, bad=bad)
        box_ = lambda c: Polygon([c['p'] + c['t'] * v * c['hw'] + c['n'] * u for v, u in ((-1, 0), (1, 0), (1, c['far']), (-1, c['far']))]); free = lambda c: all(np.hypot(*(c['p'] - d['p'])) > c['hw'] + d['hw'] + 1.6 and box_(c).distance(box_(d)) > 1 for d in cuts); real = 0
        for k in st.query(floor, 'intersects'):
            q = serv[k].intersection(shapely.boundary(road)); v = [g for g in getattr(q, 'geoms', [q]) if g.geom_type == 'Point']
            for g in v:
                for l in lines:
                    if l.distance(g) > .4: continue
                    s = l.project(g); o = [c for hw in (3.9, 3.3, 2.7) for d in (0, .8, -.8, 1.6, -1.6) if (c := way_in(l, s + d, hw)) and free(c)]
                    if o: cuts.append(min(o, key=lambda c: c['bad'] - c['hw'] * 1.2)); real += 1
        for l in sorted(lines, key=lambda l: -l.length):
            o = [c for s in np.arange(3, l.length - 3, .7) if (c := way_in(l, s, 3.9))]; o.sort(key=lambda c: c['bad'] + .12 * Point(*c['p']).distance(U) + hsh(round(c['p'][0]), 'c') * .5)
            for c in o:
                same = [d for d in cuts if d['n'] @ c['n'] > .8]
                if len(cuts) < 5 and len(same) < 2 and free(c) and all(np.hypot(*(c['p'] - d['p'])) > 12 for d in same) and c['bad'] < 8: cuts.append(c)
        aprons = [Polygon([c['p'] - c['t'] * c['hw'], c['p'] + c['t'] * c['hw'], c['p'] + c['t'] * (c['hw'] - .1) + c['n'] * (c['far'] + .25), c['p'] - c['t'] * (c['hw'] - .1) + c['n'] * (c['far'] + .25)]).difference(road).difference(floor) for c in cuts]
        # --- rows of pumps: cars stand along d
        busy = unary_union([c['g'] for c in shops + W] + [stay]); isl = []; posts = []; lanes = []
        for ci, g in enumerate(C):
            m, u, hl, hw = rect(g); v = np.array([-u[1], u[0]]); d = u if hw < 4.9 or hl < 5.2 else v; w = [0., 0.]
            for k in st.query(g, 'intersects'):
                q = serv[k].intersection(g); q = np.concatenate([np.diff(np.asarray(l.coords), axis=0) for l in getattr(q, 'geoms', [q]) if l.geom_type == 'LineString'] or [np.zeros((1, 2))]); [w.__setitem__(i, w[i] + float((np.abs(q @ a) * (np.abs(q @ a) > .8 * np.hypot(*q.T))).sum())) for i, a in enumerate((u, v))]
            if max(w) > 5 and max(w) > 1.8 * min(w): d = u if w[0] > w[1] else v
            if d is v and hw < 3.2: d = u
            c = np.array([-d[1], d[0]]); W2, D2 = (hl, hw) if d is v else (hw, hl); n = max(1, round(2 * W2 / 7.7)); inner = g.buffer(-.75, join_style='mitre')
            for i in range(n):
                s = (i + .5) * 2 * W2 / n - W2; q = LineString([m + c * s - d * 60, m + c * s + d * 60]).intersection(inner)
                for q in getattr(q, 'geoms', [q]):
                    if q.geom_type != 'LineString' or q.length < 2.6: continue
                    a, b = np.array(q.coords[0]), np.array(q.coords[-1]); ln = q.length; k = int(np.clip(round((ln + 1.2) / 6.4), 1, 4)); step = min(6.6, ln / k) if k > 1 else 0; mid = (a + b) / 2; hln = (k - 1) * step / 2 + min(1.9, ln / 2 if k == 1 else 1.9); bx = Polygon([mid + d * p * (hln + .2) + c * r * .8 for p, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                    if bx.intersects(busy) or not floor.buffer(1.).contains(bx): continue
                    isl.append(dict(m=mid, d=d, hl=hln, k=k, step=step, c=ci))
        # --- price sign: at the corner by the street, free of everything
        block = unary_union([U.buffer(1.4), busy.buffer(1.), road.buffer(.25), *[a.buffer(1.5) for a in aprons], *[LineString([c['p'], c['p'] + c['n'] * (c['far'] + 5)]).buffer(c['hw'] + .3) for c in cuts]]); room = floor.buffer(-.7).difference(block); room = room if room.area > .3 else floor.buffer(-.4).difference(unary_union([U.buffer(.4), busy.buffer(.5)])); sign = None; best = -9
        for x in np.arange(room.bounds[0], room.bounds[2], .7) if room.area > .05 else ():
            for z in np.arange(room.bounds[1], room.bounds[3], .7):
                p = Point(x, z)
                if room.contains(p):
                    v = road.intersection(p.buffer(15, 6)).area / 700 - .035 * road.distance(p) - .1 * max(0, p.distance(U) - 9) / 9
                    if v > best: best, sign = v, np.array([x, z])
        if sign is None: sign = np.array(min((q for q in np.asarray(floor.exterior.coords)), key=lambda q: road.distance(Point(*q)))); sign = sign + (np.array([x0, z0]) - sign) * .06
        rank = ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified'); e = min((main[k] for k in mt.query(Point(*sign), 'dwithin', 34)), key=lambda e: (rank.index(e[1]['highway']) * 5 + e[0].distance(Point(*sign))), default=None)
        if e: s = e[0].project(Point(*sign)); q = np.array(e[0].interpolate(min(e[0].length, s + 2)).coords[0]) - np.array(e[0].interpolate(max(0, s - 2)).coords[0])
        else: q = np.array([1., 0.])
        # --- the shop: walls that look to the pumps get windows
        def walls(c):
            p = tidy(c['g']); f = []; o = unary_union([stay, *[q['g'] for q in shops + W if q is not c]])
            for k in range(len(p)):
                a, b = p[k], p[(k + 1) % len(p)]; w = b - a; ln = np.hypot(*w); n = np.array([w[1], -w[0]]) / max(ln, 1e-6); mm = (a + b) / 2; tc = np.array(U.centroid.coords[0]) - mm; f.append(0 if ln < 1.6 or o.distance(Point(*(mm + n * .8))) < .3 else round(float(n @ tc / (np.hypot(*tc) + 1e-6)), 2))
            if max(f) > 0: b = max(range(len(f)), key=lambda k: f[k] * (np.hypot(*(p[(k + 1) % len(p)] - p[k])) > 2.2)); f = [2 if k == b else 1 if f[k] > .45 else 0 for k in range(len(f))]
            return p, [int(max(0, v)) for v in f]
        S = []
        for c in sorted(shops, key=lambda c: -c['g'].area):
            a = c['g'].area; p, f = walls(c); S.append(dict(p=p, f=f, k='bays' if c['repair'] and a > 70 else 'kiosk' if a < 30 else 'mart' if len(S) == 0 or c['shop'] or hit(c, 'shop') else 'shed', h=float(np.clip(min(c['h'], c['med']) if c['med'] > 2.4 else c['h'], 2.9, 5.2))))
        for c in W: p, f = walls(c); S.append(dict(p=p, f=f, k='wash', h=float(np.clip(c['h'], 3.4, 5))))
        if not S and isl:      # a booth for the cashier: beside the pumps, else under the end of the canopy
            i = isl[0]; d = i['d']; cc = np.array([-d[1], d[0]]); fr = floor.buffer(-.3).difference(unary_union([road.buffer(2.5), *[Polygon([j['m'] + j['d'] * a * (j['hl'] + 1.2) + np.array([-j['d'][1], j['d'][0]]) * b * 3.6 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for j in isl], *[LineString([q_['p'], q_['p'] + q_['n'] * (q_['far'] + 6)]).buffer(q_['hw']) for q_ in cuts], busy.buffer(.05), Point(*sign).buffer(1.6)])); o = []
            for x in np.arange(-22, 22.1, 1.):
                for z in np.arange(-22, 22.1, 1.):
                    for sw in (0, 1):
                        a, b = (2.4, 1.5) if sw else (1.5, 2.4); g = Polygon([np.array([x0 + x, z0 + z]) + d * a * p + cc * b * r for p, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                        if fr.contains(g): o.append((g.distance(U) + .2 * g.distance(L.boundary) + .05 * np.hypot(x, z), len(o), g))
            if o: c = dict(g=min(o)[2]); shops = [c]; p, f = walls(c); S.append(dict(p=p, f=f, k='kiosk', h=3.1)); busy = busy.union(c['g'])
        # --- small things along the edges: air and water, bottles of gas, ice, bins, chargers; lids of the tanks; cars and people
        keep = unary_union([U.buffer(.3), busy.buffer(.25), Point(*sign).buffer(2.), *[LineString([c['p'], c['p'] + c['n'] * (c['far'] + 5)]).buffer(c['hw'] + .4) for c in cuts]]); extra = []; edge = floor.buffer(-.75); ringl = edge.exterior if edge.geom_type == 'Polygon' and not edge.is_empty else biggest(edge).exterior
        def place(kind, r, score, turn=0.):
            nonlocal keep
            best = None
            for s in np.arange(0, ringl.length, .8):
                p = np.array(ringl.interpolate(s).coords[0]); q_ = Point(*p)
                if keep.distance(q_) < r: continue
                a, b = (np.array(ringl.interpolate((s + k) % ringl.length).coords[0]) for k in (-.6, .6)); t = b - a; ln = np.hypot(*t)
                if ln < .9: continue
                n = np.array([-t[1], t[0]]) / ln; n = n if floor.contains(Point(*(p + n * 1.2))) else -n; v = score(q_, p)
                if best is None or v > best[0]: best = (v, p, n)
            if best is None: return False
            extra.append([kind, *best[1], float(np.arctan2(best[2][0], best[2][1]) + turn)]); keep = keep.union(Point(*best[1]).buffer(r + .5)); return True
        place('air', .9, lambda q, p: min(road.distance(q), 9) - .3 * abs(q.distance(U) - 6) - hsh(round(p[0]), 'a'))
        for a, t in ((N[k]) for k in nt.query(floor.buffer(6), 'intersects')):
            if t.get('amenity') == 'charging_station':
                for k in range(int(np.clip(int((t.get('capacity') or '2').split(';')[0]) if (t.get('capacity') or '2').split(';')[0].isdigit() else 2, 1, 4))): place('ev', .7, lambda q, p: -q.distance(a))
        place('vent', .5, lambda q, p: min(road.distance(q), 14) - .1 * q.distance(U)); place('bin', .9, lambda q, p: min(road.distance(q), 12) - .2 * q.distance(U) - hsh(round(p[1]), 'b') * 2)
        for c, s_ in zip(shops, S):
            if s_['k'] in ('wash', 'shed'): continue
            P = s_['p']; w = [k for k in range(len(P)) if s_['f'][k] == 2]
            if w: k = w[0]; a, b = P[k], P[(k + 1) % len(P)]; t = b - a; ln = np.hypot(*t); t /= ln; n = np.array([t[1], -t[0]]); [extra.append([kind, *(a + t * (off if off > 0 else ln + off) + n * dp), float(np.arctan2(n[0], n[1]))]) for kind, off, dp, need in (('propane', .85, .42, 5.2), ('ice', -.85, .42, 7.2)) if ln > need]
            break
        lids = room_ = floor.buffer(-1.6).difference(unary_union([busy.buffer(1.), *[Polygon([j['m'] + j['d'] * a * (j['hl'] + 1) + np.array([-j['d'][1], j['d'][0]]) * b * 1.5 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for j in isl]])); lid = None
        if room_.area > 6: q_ = min((p for p in shapely.points(np.random.default_rng(int(abs(x0 * 7 + z0))).uniform((room_.bounds[0], room_.bounds[1]), (room_.bounds[2], room_.bounds[3]), (300, 2))) if room_.contains(p)), key=lambda p: abs(p.distance(U) - 2.5), default=None); lid = [q_.x, q_.y] if q_ else None
        # --- cut into triangles for the floor: [kind, corners]: 0 asphalt lot, 1 slab under the canopy, 2 way across the pavement
        tris = []
        for kind, g in ((0, floor.difference(hard)), (1, floor.intersection(hard)), (2, unary_union(aprons))):
            for p in poly(g):
                for q_ in shapely.constrained_delaunay_triangles(p.simplify(.05)).geoms: c = np.asarray(shapely.geometry.polygon.orient(q_, 1.).exterior.coords)[:3]; q_.area > .02 and tris.append((kind, c))
        mid = np.array([U.centroid.x, U.centroid.y]); i = lambda v: int(round(float(v) * 100)); xy = lambda p: [i(p[0] - mid[0]), i(p[1] - mid[1])]; seed = int(hsh(round(x0 / 5), round(z0 / 5)) * 65535)
        cc = [dict(p=[v for q_ in tidy(g) for v in xy(q_)], h=i(4.45 + .35 * hsh(x0, k))) for k, g in enumerate(C)]
        out.append(dict(x=round(float(mid[0]), 2), z=round(float(mid[1]), 2), s=seed, c=cc, i=[[*xy(j['m']), round(float(np.arctan2(j['d'][0], j['d'][1])), 3), i(j['hl']), j['k'], i(j['step']), j['c']] for j in isl], b=[dict(p=[v for q_ in s['p'] for v in xy(q_)], f=s['f'], k=s['k'], h=i(s['h'])) for s in S], sign=[*xy(sign), round(float(np.arctan2(q[0], q[1])), 3)], w=[[*xy(c['p']), round(float(c['n'][0]), 3), round(float(c['n'][1]), 3), i(c['hw']), i(c['far'])] for c in cuts], e=[[k, *xy((a, b)), round(y, 3)] for k, a, b, y in extra], l=xy(lid) if lid else None, t=[[k, *[v for q_ in c for v in xy(q_)]] for k, c in tris], r=round(float(max(np.hypot(*(np.asarray(floor.exterior.coords) - mid).T))), 1)))
        lon, lat = unproject(*mid); out[-1]['_'] = dict(floor=floor, U=U, road=road, stay=stay, ll=(float(lat), float(lon)), real=real, gone=gone)
        for h in gone: taken.append(dict(x=round(float(h['at'][0]), 2), z=round(float(h['at'][1]), 2), r=.6, note='gas station'))
        print(f'{len(out)-1:3d} ({mid[0]:6.0f},{mid[1]:6.0f}) {lat:.5f},{lon:.5f} canopies {[round(g.area) for g in C]} islands {[(j["k"]) for j in isl]} houses {[(s["k"], round(Polygon(s["p"]).area)) for s in S]} ways in {len(cuts)} ({real} mapped) extras {"".join(e[0][0] for e in extra)} floor {floor.area:.0f} gone {len(gone)} tris {len(tris)}', flush=True)
    return out, taken
def schemes(S):
    """Eight invented houses of colour, no two neighbours alike."""
    for k, s in enumerate(S): near = sorted((np.hypot(s['x'] - o['x'], s['z'] - o['z']), o['n']) for o in S[:k])[:4]; free = [n for n in range(8) if n not in [b for d, b in near if d < 900 or near.index((d, b)) < 2]] or list(range(8)); s['n'] = free[int(hsh(s['s'], 'n') * len(free))]
def plans(S, d):
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True); R, K = 27, 10; W = 2 * R * K; ims = []
    for n, s in enumerate(S):
        im = Image.new('RGB', (W, W), '#dde3cc'); q = ImageDraw.Draw(im); px = lambda c: [((a - s['x'] + R) * K, (b - s['z'] + R) * K) for a, b in c]; cm = lambda l: [((l[k] / 100 + R) * K, (l[k + 1] / 100 + R) * K) for k in range(0, len(l), 2)]; _ = s['_']
        for g, c in ((_['road'], '#666'), (_['stay'], '#a99')): [q.polygon(px(p.exterior.coords), c) for p in poly(g)]
        for t in s['t']: q.polygon(cm(t[1:]), ['#9aa', '#cfcdc4', '#b9c9d9'][t[0]], '#aaa')
        for b in s['b']: q.polygon(cm(b['p']), {'kiosk': '#c84', 'mart': '#c66', 'bays': '#a6c', 'wash': '#4bd', 'shed': '#987'}[b['k']]); m = len(b['f']); [q.line(cm([*b['p'][k * 2:k * 2 + 2], *b['p'][(k + 1) % m * 2:(k + 1) % m * 2 + 2]]), '#ff0' if f == 2 else '#8f8', 4) for k, f in enumerate(b['f']) if f]
        for c in s['c']: q.line(cm(c['p'] + c['p'][:2]), '#f60', 3)
        for x, z, y, hl, k, st, c in s['i']:
            d_ = np.array([np.sin(y), np.cos(y)]); e = np.array([-d_[1], d_[0]]); m = np.array([x, z]) / 100; q.polygon([((v[0] + R) * K, (v[1] + R) * K) for v in (m + d_ * hl / 100 * a + e * .6 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)))], '#fff', '#000')
            for i in range(k): v = m + d_ * (i - (k - 1) / 2) * st / 100; q.ellipse([(v[0] + R) * K - 5, (v[1] + R) * K - 5, (v[0] + R) * K + 5, (v[1] + R) * K + 5], '#d00')
        x, z, y = s['sign']; q.line([((x / 100 + a * np.cos(y) * 1.2 + R) * K, (z / 100 - a * np.sin(y) * 1.2 + R) * K) for a in (-1, 1)], '#00f', 6)
        for k, x, z, y in s['e']: q.text(cm([x, z])[0], k, '#000'); q.line([cm([x, z])[0], cm([x + np.sin(y) * 90, z + np.cos(y) * 90])[0]], '#000')
        if s['l']: q.ellipse([cm(s['l'])[0][0] - 6, cm(s['l'])[0][1] - 6, cm(s['l'])[0][0] + 6, cm(s['l'])[0][1] + 6], '#333')
        q.rectangle([0, 0, W, 13], '#000'); q.text((3, 1), f"{n} ({s['x']:.0f},{s['z']:.0f}) {_['ll'][0]:.5f},{_['ll'][1]:.5f}", '#fff'); ims.append(im)
    for p in range(0, len(ims), 20):
        q = ims[p:p + 20]; sh = Image.new('RGB', (5 * W, ((len(q) + 4) // 5) * W)); [sh.paste(im, ((k % 5) * W, (k // 5) * W)) for k, im in enumerate(q)]; sh.resize((1900, sh.height * 1900 // sh.width)).save(os.path.join(d, f'fuel{p // 20}.png'))
if __name__ == '__main__':
    S, taken = stations(); schemes(S)
    if '--map' in sys.argv: plans(S, sys.argv[sys.argv.index('--map') + 1])
    [s.pop('_') for s in S]; os.makedirs(os.path.join(ROOT, 'public', 'fuel'), exist_ok=True); f = os.path.join(ROOT, 'public', 'fuel', 'fuel.json'); json.dump(S, open(f, 'w'), separators=(',', ':')); json.dump(taken, open(os.path.join(ROOT, 'src', 'features', 'fuel', 'taken.json'), 'w'), indent=0); print(len(S), 'stations', sum(len(s['i']) for s in S), 'islands', sum(i[4] for s in S for i in s['i']), 'pumps', len(taken), 'houses taken', os.path.getsize(f), 'bytes')
