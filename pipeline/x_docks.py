"""Marinas: the floating docks as the map has them, line by line, and a boat in nearly every berth between their fingers -> public/boats/docks.bin.
.venv/bin/python pipeline/x_docks.py [--look raw/docks]   (pictures of the plan)"""
import sys, os, math, collections
import numpy as np, osmium, shapely, shapely.ops
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree
from common import RAW, ROOT, SEA, project, pack, stage
from s2_streets import H_at
# name, square of the map (x0, x1, z0, z1), deck (0 grey timber, 1 pale concrete), share of sailing boats
PLACES = [('west', -1120, 60, -4330, -3900, 1, .66), ('east', 100, 470, -4240, -3960, 0, .6), ('south', 4330, 4660, -1360, -930, 1, .68), ('pier39', 2280, 2640, -4660, -4310, 0, .55), ('fishing', 1370, 1560, -4520, -4285, 0, -1), ('wharf', 1780, 1900, -4340, -4250, 0, -1)]
SPINE, FINGER, DECK = 2.3, 1.05, .48   # widths of the docks; deck above the water
def h01(*k):
    v = 2166136261
    for a in k: v = ((v ^ (int(a) & 0xffffffff)) * 16777619) & 0xffffffff
    v ^= v >> 13; v = (v * 1274126177) & 0xffffffff; return ((v ^ v >> 16) & 0xffffffff) / 2**32
class Read(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.w = []
    def way(s, w):
        if w.tags.get('man_made') == 'pier' and not w.is_closed():
            try: p = np.stack(project([n.lon for n in w.nodes], [n.lat for n in w.nodes]), 1)
            except osmium.InvalidLocationError: return
            s.w.append(p)
def lines(): r = Read(); r.apply_file(os.path.join(RAW, 'sf.osm.pbf'), locations=True); return r.w
def rect(c, d, l, w): n = np.array([-d[1], d[0]]); return Polygon([c + d * l / 2 + n * w / 2, c - d * l / 2 + n * w / 2, c - d * l / 2 - n * w / 2, c + d * l / 2 - n * w / 2])
def marina(m, P, whole):
    name, x0, x1, z0, z1, deck, sails = PLACES[m]; Q = [p for p in P if x0 < p[:, 0].mean() < x1 and z0 < p[:, 1].mean() < z1]; G = [LineString(p) for p in Q]; tree = STRtree(G)
    # what others grow out of is a spine
    met = [[j for j in tree.query(g.buffer(1.2)) if j != i and g.distance(G[j]) < 1.2] for i, g in enumerate(G)]; stub = [g.length < 42 and len(Q[i]) < 4 for i, g in enumerate(G)]
    grows = lambda i, j: min(Point(e).distance(G[i]) for e in (Q[j][0], Q[j][-1])) < 1.2 or G[i].crosses(G[j]); spine = [sum(grows(i, j) and stub[j] and G[j].length < G[i].length for j in met[i]) >= 3 or not stub[i] for i in range(len(G))]
    float_, pile, berth, ramp, legs, taken = [], [], [], [], collections.defaultdict(list), []
    for i, p in enumerate(Q):
        if not spine[i]: continue
        for a, b in zip(p, p[1:]):
            l = np.hypot(*(b - a))
            if l < .8: continue
            s = LineString([a, b]).difference(whole.buffer(-.5))
            for g in getattr(s, 'geoms', [s]):
                if g.length > 1: c = np.asarray(g.coords); float_.append((*c[0], *c[-1], SPINE))
        # down from the quay: where an end of it comes near land
        for e, t in ((p[0], 22), (p[-1], G[i].length - 22)):
            d = whole.distance(Point(e))
            if G[i].length < 26 or d > 9 or any(G[j].distance(Point(e)) < 1.2 and spine[j] and G[j].length > G[i].length for j in met[i]): continue
            f = np.asarray(G[i].interpolate(t).coords[0]); u = (f - e) / np.hypot(*(f - e)); s = LineString([e - u * 12, f]).difference(whole); s = max(getattr(s, 'geoms', [s]), key=lambda g: g.length); c = np.asarray(s.coords) if s.length > 12 else None
            if c is not None: c = c if np.hypot(*(c[0] - e)) < np.hypot(*(c[-1] - e)) else c[::-1]
            if c is not None and whole.distance(Point(c[0])) < .3: q = c[0] - u * .8; k = min(16., s.length * .5)
            elif d > 3.5: near = np.asarray(shapely.ops.nearest_points(whole, Point(e))[0].coords[0]); u = (e - near) / d; q = near - u * .8; k = d + .8
            else: continue
            y = float(H_at(HT, np.array([q[0] - u[0] * .8]), np.array([q[1] - u[1] * .8]))[0]); ramp.append((q[0], max(y, SEA + .6), q[1], *(q + u * k), k))
    for i, p in enumerate(Q):
        if spine[i]: continue
        a, b = p[0], p[-1]; host = [j for j in met[i] if spine[j]]
        if not host: float_.append((*a, *b, FINGER)); continue
        j = min(host, key=lambda j: G[j].distance(G[i])); g = G[j]; da, db = g.distance(Point(a)), g.distance(Point(b)); X = G[i].intersection(g); root = np.asarray(X.coords[0]) if X.geom_type == 'Point' and not X.is_empty and min(da, db) > 1.6 else a if da < db else b
        for t in (a, b):
            l = np.hypot(*(t - root))
            if l < 3.5: continue
            d = (t - root) / l; s = g.project(Point(root)); near = np.asarray(g.interpolate(min(g.length, s + 1)).coords[0]) - np.asarray(g.interpolate(max(0, s - 1)).coords[0]); near = near / (np.hypot(*near) or 1); side = np.sign(near[0] * d[1] - near[1] * d[0]); legs[j, side].append((s, root, d, l, near))
    for (j, side), L in legs.items():
        L.sort(key=lambda e: e[0]); span = G[j].length
        for k, (s, root, d, l, u) in enumerate(L):
            float_.append((*(root + d * SPINE * .4), *(root + d * l), FINGER)); pile.append(root + d * (l + .25)); key = (round(root[0] * 4), round(root[1] * 4), int(side) + 2)
            if h01(*key, 1) < .5: pile.append(root + d * 1.6 + u * .8)
            for way in (-1, 1):                       # towards the finger before, towards the one after
                o = k + way; gap = abs(L[o][0] - s) if 0 <= o < len(L) else None; both = True
                if gap is None: beam = 4.4; gap = span - s if way > 0 else s
                elif gap < 3.4: continue
                elif gap < 7.4: both = False; beam = gap - FINGER - .7
                else: beam = (gap - FINGER - 1.3) / 2
                if gap is not None and not both and way > 0 and h01(*key, 7) < .5 or not both and way < 0 and h01(round(L[o][1][0] * 4), round(L[o][1][1] * 4), int(side) + 2, 7) >= .5: continue
                r = lambda q: h01(*key, way + 5, q); beam = min(beam, 4.8); n = np.array([-d[1], d[0]]); n = n if n @ u * way > 0 else -n
                if r(2) < .09: continue                # out sailing
                sail = r(3) < sails; work = sails < 0 and r(3) < .8; size = min(l * 1.1 + .8, beam * (3.45 if sail else 3.05), 17) * (1 - .24 * r(4) ** 1.6)
                if size < 5.4: continue
                kind = 0 if sail else 3 if work and size > 7.5 else 2 if size < 9 and r(5) < .5 else 1; wide = size * [.3, .325, .32, .315][kind]; c = root + d * (SPINE / 2 + .55 + size / 2) + n * (FINGER / 2 + .3 + wide / 2); inn = r(6) < .68; f = -d if inn else d; R = rect(c, d, size, wide)
                if whole.distance(Point(c)) < size * .5 and whole.intersects(R) or any(R.intersects(t) for t in taken): continue
                taken.append(R); berth.append((*c, math.atan2(f[0], f[1]), size, kind, r(8)))
    # long docks without fingers: larger boats lie along them
    bare = [LineString([(f[0], f[1]), (f[2], f[3])]) for f in float_]; T = STRtree(bare)
    for q, f in enumerate(list(float_)):
        a, b = np.array(f[:2]), np.array(f[2:4]); l = np.hypot(*(b - a))
        if f[4] != SPINE or l < 30: continue
        u = (b - a) / l; n = np.array([-u[1], u[0]])
        for side in (-1, 1):
            s = 3.
            while s < l - 14:
                key = (round(a[0]), round(a[1]), round(s), side + 2); size = 10 + 8 * h01(*key, 1); kind = 0 if h01(*key, 2) < sails else 3 if sails < 0 else 1; size = min(size, 14) if kind == 3 else size; wide = size * [.3, .325, 0, .315][kind]; c = a + u * (s + size / 2) + n * side * (SPINE / 2 + .35 + wide / 2); R = rect(c, u, size + 1.2, wide); room = R.buffer(.5)
                if h01(*key, 3) < .72 and s + size < l - 2 and not whole.intersects(R.buffer(1.5)) and not any(room.intersects(t) for t in taken) and all(bare[e].distance(Point(c)) > wide / 2 or e == q for e in T.query(room)) and not any(e != q and bare[e].intersects(room) for e in T.query(room)): taken.append(R); f2 = u if h01(*key, 4) < .5 else -u; berth.append((*c, math.atan2(f2[0], f2[1]), size, kind, h01(*key, 5)))
                s += size + 2 if h01(*key, 6) < .85 else 14
            if side > 0:
                for s in np.arange(6, l, 13): pile.append(a + u * s + n * (SPINE / 2 + .2))
    pile = [p for p in pile if whole.distance(Point(p)) > .3 and not any(t.contains(Point(p)) for t in taken)]
    print(name, 'docks', len(float_), 'berths', len(berth), dict(collections.Counter(int(b[4]) for b in berth)), 'piles', len(pile), 'ramps', len(ramp)); return float_, berth, pile, ramp
if __name__ == '__main__':
    HT = stage('dem', None); whole = stage('covers', None)['whole']; P = lines(); out = collections.defaultdict(list); first = []
    for m in range(len(PLACES)):
        _, x0, x1, z0, z1, deck, _s = PLACES[m]; near = whole.intersection(shapely.box(x0 - 60, z0 - 60, x1 + 60, z1 + 60)); shapely.prepare(near); parts = marina(m, P, near); first.append({'deck': deck, **{k: [len(out[k]), len(v)] for k, v in zip(('dock', 'boat', 'pile', 'ramp'), parts)}}); [out[k].extend(v) for k, v in zip(('dock', 'boat', 'pile', 'ramp'), parts)]
        if '--look' in sys.argv:
            from PIL import Image, ImageDraw
            k = 1500 / (x1 - x0); im = Image.new('RGB', (1500, int((z1 - z0) * k)), (30, 60, 80)); d = ImageDraw.Draw(im); q = lambda c: [((x - x0) * k, (z - z0) * k) for x, z in c]
            for g in getattr(near, 'geoms', [near]):
                if g.geom_type == 'Polygon': d.polygon(q(g.exterior.coords), (120, 120, 110)); [d.polygon(q(h.coords), (30, 60, 80)) for h in g.interiors]
            for a, b, c, e, w in parts[0]: d.line(q([(a, b), (c, e)]), (220, 200, 140), max(1, int(w * k)))
            for x, z, y, l, kd, s in parts[1]: f = np.array([math.sin(y), math.cos(y)]); R = rect(np.array([x, z]), f, l, l * .3); d.polygon(q(R.exterior.coords)[:-1], [(240, 240, 240), (240, 150, 90), (120, 220, 120), (240, 220, 60)][int(kd)]); e = np.array([x, z]) + f * l * .5; d.ellipse([(e[0] - x0) * k - 2, (e[1] - z0) * k - 2, (e[0] - x0) * k + 2, (e[1] - z0) * k + 2], (200, 0, 0))
            for x, z in parts[2]: d.point(q([(x, z)]), (0, 0, 0))
            for r in parts[3]: d.line(q([(r[0], r[2]), (r[3], r[4])]), (255, 60, 200), 3)
            im.save(sys.argv[sys.argv.index('--look') + 1] + f'-{PLACES[m][0]}.png')
    n = pack(os.path.join(ROOT, 'public', 'boats', 'docks.bin'), {'places': first, 'deck': DECK}, {k: np.asarray(v, np.float32).reshape(-1) for k, v in out.items()}); print('docks.bin', n, {k: len(v) for k, v in out.items()})
