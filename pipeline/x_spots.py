"""Ground that is known better than the map has it: floats that are no land, paving where the map has a lawn or a lane, a pier that is flat; and round the parks of x_parks.py the bank behind the pavement, a lawn like the park.
Changes these tiles in public/world/tiles and public/ground/marks.bin. After x_ground.py and x_parks.py, before x_furniture.py; may run again and again. About a minute.   .venv/bin/python -W ignore pipeline/x_spots.py"""
import glob, sys, shapely
from common import *
from scipy.spatial import cKDTree
from x_parks import ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER, MIXED, cut, parks, roofs, tiles
box = shapely.box
def house(cx, cz, yaw, w, d):
    """The ground plan of a landmark: middle, yaw, half length and half depth, as in features/landmarks."""
    a = np.radians(yaw); c, s = np.cos(a), np.sin(a); return shapely.Polygon([(cx + x * c + z * s, cz - x * s + z * c) for x, z in ((-w, -d), (w, -d), (w, d), (-w, d))])
SOFT = (YARD, GRASS, PATH, SAND, WOOD)
# the Music Concourse in its own frame, as in features/landmarks/concourse.ts: z along the axis away from the temple
C0, C1 = np.cos(np.radians(131.78)), np.sin(np.radians(131.78))
def hall(p): p = np.asarray(p, float); return np.stack([-2634.1 + p[..., 0] * C0 + p[..., 1] * C1, -71.9 - p[..., 0] * C1 + p[..., 1] * C0], -1)
def field(*p): return shapely.transform(shapely.union_all(p), hall)
bend = lambda q: shapely.intersection(shapely.Point(q * 33.5, -104).buffer(25.4, quad_segs=24), box(*sorted((q * 33.5, q * 60))[:1], -130, *sorted((q * 33.5, q * 60))[1:], -103.4))
# round basins with their walks, and the walks across: here nothing is paved over and nothing planted
ROUND = shapely.union_all([shapely.Point(0, 0).buffer(14.2), shapely.Point(0, -48.9).buffer(9.4), shapely.Point(0, 48.7).buffer(8.4)])
# outline, what changes there, into what, and what it is made of: bits 0 to 2 of public/ground/marks.bin, paving 0 stone, 2 planks, 4 brick, 6 asphalt, a path 0 asphalt, 1 fine gravel
PAVE = {
    'under the transit center': (house(3587.6, -2121.7, 225, 214.5, 25.5), SOFT, PLAZA, 0),
    'Civic Center Plaza': (shapely.Polygon([(1683, -1129), (1690, -1130), (1808, -1152), (1812, -1130), (1836, -978), (1833, -975), (1717, -955), (1713, -962)]), (YARD, PATH), PLAZA, 0),
    'the lane along Larkin Street': (shapely.Polygon([(1797, -1134), (1812, -1134), (1822, -1084), (1806, -1084)]), (YARD, GRASS, SERVICE), PLAZA, 0),
    'the front of the temple of music': (field(box(-34, -121, 34, -103.4), bend(1), bend(-1)), SOFT, PLAZA, 0),
    'the rows of seats before it': (field(box(-39, -103.4, 39, -50.2) - ROUND, box(-35, -47.4, 34, -1.6) - ROUND), (YARD, GRASS, SAND, WOOD, PLAZA), PATH, 1),
    'the forecourt of the academy': (field(box(-93, 18.5, -77, 44.5)), SOFT, PLAZA, 0),
    'Hallidie Plaza, east': (shapely.Polygon([(2577.4, -1603.5), (2586.3, -1611.8), (2616.9, -1616.7), (2627.5, -1613.8), (2627.9, -1607.9), (2624.7, -1604.6), (2595.6, -1575.7), (2589.6, -1581.6), (2585, -1587.5), (2583, -1594)]), (*SOFT, SERVICE, ROAD, WALK), PLAZA, 4),
    'the corner above it': (box(2571, -1605, 2592, -1582), (YARD, GRASS), PLAZA, 4),
    'the pavement round the western floor': (box(2550, -1584, 2571, -1546), (YARD, GRASS), PLAZA, 0),
    'Hallidie Plaza, west': (shapely.Polygon([(2576.4, -1565.9), (2581, -1558.6), (2571.8, -1548.2), (2566.8, -1548.6), (2560.5, -1551.6), (2557.4, -1571.5), (2558.3, -1572.4), (2567, -1571)]), (*SOFT, SERVICE, ROAD, WALK), PLAZA, 4),
    'the promenade of Aquatic Park': (shapely.Polygon([(1127, -4072), (1140, -4072), (1160, -4067), (1205, -4070), (1232, -4080), (1262, -4098), (1290, -4118), (1322, -4140), (1345, -4155), (1347, -4141), (1316, -4120), (1313.5, -4116.5), (1277, -4091.7), (1273.4, -4088.6), (1259.8, -4079.6), (1245.6, -4070.5), (1240, -4067), (1229, -4067.4), (1206, -4059.8), (1181, -4057.2), (1168.5, -4056.8), (1167, -4052.5), (1150, -4054), (1140, -4056.2), (1135.8, -4057.6), (1129, -4063.2)]), (YARD, GRASS, PATH), PLAZA, 0),
    'the curved pier': (shapely.Polygon([(940, -4236), (985, -4236), (985, -4380), (1050, -4478), (1145, -4490), (1145, -4545), (1030, -4520), (940, -4400)]), (WOOD, PATH), PLAZA, 0),
    'War Memorial Court': (shapely.Polygon([(1385, -1026), (1492, -1032), (1500, -1000), (1494, -975), (1395, -968)]), (YARD, SERVICE), PLAZA, 0),
    'Fulton Street between library and museum': (shapely.Polygon([(1834, -1102), (1970, -1121), (1978, -1052), (1928, -1052), (1928, -1046), (1846, -1046)]), (PATH, SAND, YARD), PLAZA, 0),
    'United Nations Plaza': (shapely.Polygon([(1980, -1112), (2097, -1132), (2101, -1150), (2152, -1153), (2192, -1172), (2190, -1158), (2072, -1048), (2050, -1072), (1985, -1064)]), (PATH, SAND, YARD), PLAZA, 4),
    'the piers and yards of Fort Mason': (shapely.Polygon([(425, -4300), (462, -4300), (486, -4140), (532, -4146), (497, -4345), (562, -4345), (592, -4152), (634, -4158), (597, -4366), (668, -4366), (695, -4172), (668, -4075), (655, -4040), (628, -4029), (546, -3978), (478, -3985)]), (YARD, GRASS), PLAZA, 6)}
# floats and gangways: they swim at the water, no ground 2.5 m above it. Every piece of land in the box that is smaller than so many m2
FLOATS = [(box(2262, -4546, 2322, -4480), 60), (box(2190, -4400, 2246, -4362), 400), (box(2312, -4350, 2336, -4322), 400), (box(2350, -4342, 2374, -4312), 400),
    (box(440, -4076, 472, -3996), 600)]
# the deck of a pier: outline, metres above the sea
FLAT = {'Pier 39': (shapely.Polygon([(2318, -4640), (2430, -4640), (2430, -4560), (2415, -4450), (2453, -4362), (2470, -4350), (2470, -4300), (2388, -4300), (2394, -4362), (2332, -4500), (2325, -4502), (2305, -4541)]).buffer(6), 3.0)}
# where the ground of the map is wrong and the survey saw it right: outline, metres until its heights hold in full. The outlines keep off the shore and the ends of the bridges, whose heights are fixed, and stay 14 m from each other
poly = lambda *p: shapely.Polygon(p)
SURVEY = {
    'Hallidie Plaza': (poly((2552, -1602), (2578, -1618), (2622, -1624), (2634, -1616), (2634, -1604), (2602, -1572), (2590, -1572), (2584, -1546), (2560, -1542), (2552, -1556)), 4),
    'the Mission, 14th to 18th Street': (poly((1290, 440), (2100, 440), (2110, 880), (1290, 900)), 12),
    'Mission Rock': (poly((4226, -730), (4395, -734), (4412, -720), (4416, -645), (4405, -580), (4376, -580), (4376, -525), (4304, -525), (4304, -494), (4226, -494)), 8),
    'Pier 70': (poly((4572, 1285), (4634, 1285), (4634, 1180), (4735, 1188), (4735, 1125), (4766, 1125), (4766, 1180), (4880, 1180), (4870, 1330), (4775, 1330), (4775, 1376), (4600, 1376), (4572, 1335)), 8),
    'Hunters View': (poly((4975, 3670), (5110, 3670), (5260, 3690), (5290, 3790), (5290, 3930), (5000, 3930), (4985, 3860), (4975, 3800)), 8),
    'the top of Yerba Buena': (poly((5955, -4660), (6100, -4685), (6250, -4685), (6302, -4602), (6338, -4620), (6352, -4642), (6418, -4644), (6420, -4560), (6372, -4500), (6360, -4440), (6425, -4400), (6450, -4368), (6536, -4368), (6536, -4312), (6490, -4284), (6440, -4284), (6400, -4300), (6330, -4316), (6300, -4345), (6180, -4345), (5960, -4345), (5930, -4420), (5985, -4480), (5985, -4570)), 8),
    'the circle at Mission Creek': (poly((3590, -95), (3810, -95), (3815, -16), (3950, -16), (3950, 88), (3680, 90), (3630, 30), (3576, 2), (3572, -60)), 8),
    'Alice Griffith': (poly((4500, 5440), (4530, 5440), (4640, 5520), (4655, 5560), (4615, 5590), (4600, 5640), (4560, 5692), (4500, 5725), (4485, 5715), (4560, 5590), (4595, 5540)), 8),
    'Summit Way': (poly((-3536, 6012), (-3440, 6012), (-3300, 6030), (-3230, 6090), (-3196, 6110), (-3225, 6180), (-3225, 6235), (-3262, 6235), (-3310, 6190), (-3400, 6146), (-3536, 6146)), 6),
    'the hill at Yosemite Slough': (poly((4660, 5000), (4720, 4945), (4850, 4940), (4865, 5000), (4850, 5060), (4800, 5085), (4745, 5060), (4680, 5030)), 10),
    'the lawns on top of the Presidio\'s tunnel': (poly((-1772, -3590), (-1772, -3700), (-1690, -3752), (-1600, -3752), (-1488, -3790), (-1454, -3786), (-1442, -3770), (-1440, -3718), (-1424, -3712), (-1424, -3644), (-1464, -3630), (-1470, -3585), (-1500, -3560), (-1560, -3578), (-1700, -3575)), 8)}
# building pits and heaps of soil the survey saw in there: the ground around goes on through them
FILL = [box(4752, 1214, 4850, 1296), box(3728, -52, 3770, -8)]
# piers whose deck lies higher than the map has it: land in the outline, metres above the sea, metres until it has come up from the ground beside
DECK = {'the piers of Fort Mason': (shapely.union_all([poly((425, -4300), (462, -4300), (505, -3985), (478, -3985)), poly((500, -4345), (560, -4345), (590, -4136), (535, -4128)), poly((600, -4365), (668, -4365), (700, -4150), (636, -4136))]), 5.0, 12)}
# trees that stand in a model or on its steps, and a bin and a fountain in a wall: x, z
# trees that would grow through a model of ours: none in these outlines
CLEAR = {'the terrace of Yerba Buena Gardens': shapely.Polygon([(3155, -1652), (3185, -1625), (3110, -1556), (3075, -1590)]), 'the stands of Aquatic Park': shapely.Point(1284.8, -4082.7).buffer(1), 'the tiled steps on Moraga Street': shapely.Point(-3136.58, 1525.14).buffer(.5)}
# houses whose outline lies half on a tall neighbour, so that they got the neighbour's height: x, z, metres as the survey has them
LOW = [(3063.9, -2236.9, 12.3)]
FELL = [(-2749.3, -19.8), (-2757.2, -26.3), (-2755.2, -19.5), (-2696.1, 43.2), (-2561.8, -137.7), (-2555.9, -137.5)]; BIN = [(-5558, -1608.6), (3436.5, -3439.4)]
# where the city's list names the wrong tree: outlines in which every tree is a tall fan palm
PALMS = {'the plaza before the ballpark': shapely.Polygon([(4071, -902), (4094, -922), (4101, -916), (4101, -899), (4092, -880), (4078, -877), (4071, -884)])}
def around(g): return tiles([(g.bounds[0], g.bounds[1]), (g.bounds[2], g.bounds[3])])
def land(m, a):
    P = a['gp'].reshape(-1, 2).astype(float) * T / 65535; k = np.flatnonzero(~np.isin(a['cell'], (MIXED, WATER))); x, z = k % 64 * 4., k // 64 * 4.
    return shapely.union_all(np.r_[shapely.polygons(P[a['gi'].reshape(-1, 3)]), box(x, z, x + 4, z + 4)], grid_size=.01)
def heights(a, f):
    """f(x, z, height) on the grid of a tile, 67 x 67 points 4 m apart from (-4, -4) on, centimetres; stored as steps along the rows."""
    d = a['h'].reshape(67, 67).astype(int).copy(); d[:, 0] = np.cumsum(d[:, 0]); h = np.cumsum(d, 1); z, x = np.mgrid[:67, :67] * 4. - 4; h = np.round(f(x, z, h / 100.) * 100).astype(int); d = np.diff(h, axis=1, prepend=0); d[1:, 0] = np.diff(h[:, 0]); a['h'] = d.astype(np.int16).ravel()
def banks():
    """The pavement the ground feature draws as a dry bank (bit 32 of its marks, beyond 3.3 m from the kerb) becomes real lawn where it runs along a tended park; the bits go."""
    from s1_read import stage; f = os.path.join(ROOT, 'public', 'ground', 'marks.bin'); mm, A = unpack(f); A = dict(A); var = A['var'].reshape(-1, 4096).copy(); run = {(i, j): k for i, j, _, _, k in A['run'].reshape(-1, 5).tolist() if k >= 0}; at = {}; n = 0
    for p in parks().values():
        g = shapely.Polygon(p['edge'])
        if 'only' not in p and not p.get('hard'): [at.setdefault(t, []).append(p['edge']) for t in around(g.buffer(9))]
    road = stage('covers', None)['road']; road = shapely.STRtree(np.array(getattr(road, 'geoms', [road])))
    for (i, j), edges in at.items():
        k = run.get((i, j)); o = np.array((i * T, j * T)); path = f'{OUT}/tiles/{i}_{j}.bin'
        if k is None or not (var[k] & 32 | var[k] & 192).any(): continue
        m, a = unpack(path); a = dict(a); u, v = np.arange(4096) % 64 * 4., np.arange(4096) // 64 * 4.; near = shapely.union_all([shapely.Polygon(np.array(e) - o).buffer(9) for e in edges]); shapely.prepare(near)
        q = ((a['cell'] == WALK) & (var[k] & 224 > 0) | (a['cell'] == MIXED) & (var[k] >> 3 & 7 == 4)) & shapely.contains_xy(near, u + 2, v + 2); clean = lambda: var[k].__setitem__(q, np.where(cell[q] == WALK, var[k][q] & 31, var[k][q] & 223)); cell = a['cell']
        if not q.any(): continue
        B = shapely.union_all(box(u[q], v[q], u[q] + 4, v[q] + 4)); full = box(*(np.r_[o, o + T] + np.array((-5, -5, 5, 5)))); r = shapely.union_all(shapely.intersection(road.geometries[road.query(full)], full)); r = shapely.transform(r, lambda c: c - o).buffer(3.3); E = B - r
        if E.is_empty: clean(); continue
        if cut(m, a, E, lambda c, g: {GRASS: [g & E], WALK: [g - E]} if c == WALK else None): pack(path, m, a); n += 1
        clean()
    A['var'] = var.ravel(); pack(f, mm, A); print('banks along parks are lawn now, in', n, 'tiles')
def stone(g, kind):
    """What the paving or the paths in an outline are made of."""
    f = os.path.join(ROOT, 'public', 'ground', 'marks.bin'); m, A = unpack(f); A = dict(A); var = A['var'].reshape(-1, 4096).copy()
    for i, j, _, _, k in A['run'].reshape(-1, 5).tolist():
        if k < 0 or not g.intersects(box(i * T, j * T, i * T + T, j * T + T)): continue
        c = unpack(f'{OUT}/tiles/{i}_{j}.bin')[1]['cell']; q = np.isin(c, (PATH if kind == 1 else PLAZA, MIXED)) & shapely.contains_xy(g, i * T + np.arange(4096) % 64 * 4 + 2, j * T + np.arange(4096) // 64 * 4 + 2); var[k][q] = var[k][q] & (254 if kind == 1 else 249) | kind
    A['var'] = var.ravel(); pack(f, m, A)
def afloat(g, big):
    """Takes the floats in g out of the land: the piece of ground, the quay wall round it (sp, ss) and the hill it stood on. A float is what its wall says; one that a tile's edge cuts through is an open line in both tiles."""
    all = []
    for i, j in around(g):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); p = np.split(a['sp'].reshape(-1, 2), np.cumsum(a['ss'].astype(int))[:-1]) if len(a['ss']) else []; o = (i * T, j * T); keep = []; U = []
        for q in p:
            r = shapely.Polygon(q / 50.).buffer(0) if len(q) > 2 else shapely.Polygon()
            if 0 < r.area < big and g.contains(shapely.transform(r, lambda c: c + o).centroid): U.append(r)
            else: keep.append(q)
        if not U: continue
        a['sp'] = np.concatenate([*keep, np.zeros((0, 2), np.int16)]).astype(np.int16).ravel(); a['ss'] = np.array([len(q) for q in keep], np.uint16); u = shapely.union_all(U).buffer(.05); cut(m, a, u, lambda k, q: {WATER: [q & u], k: [q - u]}); pack(f, m, a); print('floats taken out of the land:', len(U), 'in', i, j); all.append(shapely.transform(u, lambda c: c + o))
    if not all: return
    U = shapely.union_all(all).buffer(5.7)
    for i, j in around(U.buffer(8)):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); E = shapely.transform(U, lambda c: c - (i * T, j * T)) - land(m, a).buffer(4.5); heights(a, lambda x, z, h: np.where(shapely.contains_xy(E, x, z), np.minimum(h, -4), h)); pack(f, m, a)
def survey(g, soft):
    """The heights of the laser survey inside an outline, its own grid is that of the tiles. At the edge they begin at the ground just outside, which stays as it is: so a second run gives the same."""
    G = np.load(os.path.join(RAW, 'heights.npz'))['ground']; edge = g.exterior; n = 0; out = []
    def see(x, z, h): X, Z = x + i * T, z + j * T; k = ~shapely.contains_xy(g, X, Z) & (shapely.distance(edge, shapely.points(X, Z)) < 14); out.append(np.stack([X[k], Z[k], h[k]], 1)); return h
    for i, j in around(g.buffer(14)): heights(dict(unpack(f'{OUT}/tiles/{i}_{j}.bin')[1]), see)
    out = np.unique(np.concatenate(out).round(3), axis=0); near = cKDTree(out[:, :2])
    def new(x, z, h):
        X, Z = x + i * T, z + j * T; k = shapely.contains_xy(g, X, Z); h = np.array(h, float)
        if k.any(): d, q = near.query(np.stack([X[k], Z[k]], 1), 5); v = 1 / d ** 2; w = np.clip(shapely.distance(edge, shapely.points(X[k], Z[k])) / soft, 0, 1); h[k] = (out[q, 2] * v).sum(1) / v.sum(1) * (1 - w) + G[((Z[k] / T - J0) * 64).astype(int), ((X[k] / T - I0) * 64).astype(int)] / 100. * w
        return h
    for i, j in around(g):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); was = a['h']; heights(a, new)
        if (a['h'] != was).any(): pack(f, m, a); n += 1
    return n
def fill(g):
    """Flat or evenly sloping ground through an outline, after what lies up to 9 m round it."""
    from scipy.interpolate import RBFInterpolator; out = []; edge = g.exterior
    def see(x, z, h): X, Z = x + i * T, z + j * T; k = ~shapely.contains_xy(g, X, Z) & (shapely.distance(edge, shapely.points(X, Z)) < 9); out.append(np.stack([X[k], Z[k], h[k]], 1)); return h
    for i, j in around(g.buffer(9)): heights(dict(unpack(f'{OUT}/tiles/{i}_{j}.bin')[1]), see)
    out = np.unique(np.concatenate(out).round(3), axis=0); by = RBFInterpolator(out[:, :2], out[:, 2], kernel='linear', smoothing=8)
    def new(x, z, h): X, Z = x + i * T, z + j * T; k = shapely.contains_xy(g, X, Z); h = np.array(h, float); h[k] = by(np.stack([X[k], Z[k]], 1)) if k.any() else 0; return h
    for i, j in around(g): f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); heights(a, new); pack(f, m, a)
def deck(g, y, soft):
    """Lifts the land in an outline (what stands more than 1 m over the sea) to one height; the water beside it stays."""
    out = []
    def see(x, z, h): X, Z = x + i * T, z + j * T; k = ~shapely.contains_xy(g, X, Z) & (h > 1); out.append(np.stack([X[k], Z[k], h[k]], 1)); return h
    for i, j in around(g.buffer(14)): heights(dict(unpack(f'{OUT}/tiles/{i}_{j}.bin')[1]), see)
    out = np.unique(np.concatenate(out).round(3), axis=0); near = cKDTree(out[:, :2])
    def new(x, z, h):
        X, Z = x + i * T, z + j * T; k = shapely.contains_xy(g, X, Z) & (h > 1); h = np.array(h, float)
        if k.any(): d, q = near.query(np.stack([X[k], Z[k]], 1), 5); v = 1 / d ** 2; w = np.clip((d[:, 0] - 4) / soft, 0, 1); h[k] = (out[q, 2] * v).sum(1) / v.sum(1) * (1 - w) + y * w
        return h
    for i, j in around(g): f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); heights(a, new); pack(f, m, a)
def settle(G):
    """Houses where the ground has changed: the lowest and highest ground at their wall. A house measured from the air keeps its roof where it is above the sea; one whose height is only known from papers keeps that height above its ground. Which it is, the survey says: the roof that lies nearer to what it saw."""
    Q = np.load(os.path.join(RAW, 'heights.npz')); top, G0 = Q['top'], Q['ground']; n = kept = 0; shapely.prepare(G)
    for i, j in around(G):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); got = []; heights(a, lambda x, z, h: got.append(h) or h); H = got[0]; o = np.array((i * T, j * T)); P = a.get('b_pts', np.zeros(0)).reshape(-1, 2) / 50; p = r = 0
        if not len(P) or not G.intersects(box(*o, *(o + T))): continue
        old = (a['b_lo'].astype(float) + a['b_hi']) / 2; v = {k: a[k].astype(int).copy() for k in ('b_lo', 'b_hi', 'b_h', 'b_min', 'b_cover')}; was = [w.copy() for w in v.values()]
        for b in range(len(a['b_h'])):
            c = int(a['b_ring'][r]); q = P[p:p + c]; first = p; k = int(a['b_rings'][b]); e = int(a['b_ring'][r:r + k].sum()); r += k; p += e
            if c < 3 or not shapely.contains_xy(G, *(q + o).T).any(): continue
            u = np.clip((q + 4) / 4, 0, 65.999); s = u.astype(int); t = u - s; y = (H[s[:, 1], s[:, 0]] * (1 - t[:, 0]) + H[s[:, 1], s[:, 0] + 1] * t[:, 0]) * (1 - t[:, 1]) + (H[s[:, 1] + 1, s[:, 0]] * (1 - t[:, 0]) + H[s[:, 1] + 1, s[:, 0] + 1] * t[:, 0]) * t[:, 1]
            lo, hi = round(y.min() * 50), round(y.max() * 50); up = (lo + hi) / 2 - old[b]
            if max(abs(lo - v['b_lo'][b]), abs(hi - v['b_hi'][b])) < 3: continue
            v['b_lo'][b], v['b_hi'][b] = lo, hi; n += 1; g = shapely.Polygon(q + o).buffer(-1); w = g.bounds
            if g.is_empty: continue
            x, z = [t.ravel() for t in np.meshgrid(np.arange(int(w[0]), int(w[2]) + 1) + .5, np.arange(int(w[1]), int(w[3]) + 1) + .5)]; k = shapely.contains_xy(g, x, z); R = top[((z[k] - J0 * T)).astype(int), ((x[k] - I0 * T)).astype(int)].astype(float); k2 = R > 0
            if k2.sum() < 4: continue
            roof = np.median((G0[((z[k][k2] / T - J0) * 64).astype(int), ((x[k][k2] / T - I0) * 64).astype(int)] / 100 + (R[k2] - 10) / 10)) * 50; stay = old[b] + v['b_h'][b]
            # nothing stood there at the time of the flight, or its roof goes with the ground
            if np.median(R[k2]) < 35 or abs(stay - roof) >= abs(stay + up - roof) or v['b_h'][b] - up < 100: continue
            v['b_h'][b] = round(v['b_h'][b] - up); kept += 1; C = v['b_cover'][first:first + e]; C[C > 0] = np.maximum(C[C > 0] - round(up), 1)
            if v['b_min'][b] > 50: v['b_min'][b] = max(51, round(v['b_min'][b] - up))
        if any((x != w).any() for x, w in zip(v.values(), was)): a |= {k: w.astype(a[k].dtype) for k, w in v.items()}; pack(f, m, a)
    print('houses on changed ground:', n, 'of them with the roof left where it is:', kept)
def orchard():
    """The clipped planes of the Music Concourse: twelve rows along the axis, 6.4 m from tree to tree, walks and fountains left free. The survey says which of them stand, where exactly and how high; the map knows a third of them."""
    top = np.load(os.path.join(RAW, 'heights.npz'))['top']; at = lambda x, z: (int(z - J0 * T), int(x - I0 * T)); free = box(-3.6, -200, -1.1, 200).union(ROUND.buffer(.6)); rows = [-98.5, -92, -85.5, -79, -72.5, -66, -59.5, -53.5, -43.5, -37.5, -31, -25, -18.7, -12, -5.8, 5.8, 12, 19.4, 26, 33, 39, 44.6, 53.6, 60.6, 66.4, 72.5, 78]
    new = []
    for z in rows:
        for x in (-41.6, -35, -28, -21.3, -13.8, -6.6, 2.6, 9.4, 16.4, 23.2, 30.2, 37.2):
            w = hall((x, z)); r, c = at(*w); s = top[r - 3:r + 4, c - 3:c + 4].astype(float); y, u = np.mgrid[-3:4, -3:4]; near = np.hypot(y, u) < 3.2; leaf = near & (s > 32) & (s < 75); hit = near & (s > 0)
            if leaf.sum() < .3 * hit.sum() or leaf.sum() < 5: continue
            p = np.array((c + (u[leaf]).mean() + .5 + I0 * T, r + (y[leaf]).mean() + .5 + J0 * T)); p = w + (p - w) * min(1, 1.3 / max(.01, np.hypot(*(p - w)))); new.append((*p, np.percentile((s[leaf] - 10) / 10, 90)))
    new = np.array(new); g = field(box(-46, -103, 42, 83)); lx = lambda p: np.stack([(p[:, 0] + 2634.1) * C0 - (p[:, 1] + 71.9) * C1, (p[:, 0] + 2634.1) * C1 + (p[:, 1] + 71.9) * C0], 1); new = new[~shapely.contains_xy(free, *lx(new).T)]; n = 0; rng = np.random.default_rng(5)
    for i, j in around(field(box(-70, -145, 70, 115))):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); o = (i * T, j * T); p = a['t_pos'].reshape(-1, 2) / 50 + o; keep = ~(shapely.contains_xy(g, *p.T) & (a['t_high'] < 75)); keep &= cKDTree(FELL).query(p)[0] > .6; q = new[(new[:, 0] >= o[0]) & (new[:, 0] < o[0] + T) & (new[:, 1] >= o[1]) & (new[:, 1] < o[1] + T)]; k = len(q); n += k
        a |= dict(t_pos=np.concatenate([a['t_pos'].reshape(-1, 2)[keep], np.round((q[:, :2] - o) * 50).astype(np.int16)]).ravel(), t_kind=np.concatenate([a['t_kind'][keep], np.full(k, CLIPPED)]).astype(np.uint8), t_size=np.concatenate([a['t_size'][keep], rng.integers(12, 19, k)]).astype(np.uint8), t_high=np.concatenate([a['t_high'][keep], (q[:, 2] * 10).round()]).astype(np.uint16), t_wide=np.concatenate([a['t_wide'][keep], rng.integers(24, 31, k)]).astype(np.uint8)); pack(f, m, a)
    print('clipped planes on the Music Concourse:', n)
def palms(g):
    """Every tree inside is a fan palm (Washingtonia): height, width and middle of the crown from the survey."""
    top = np.load(os.path.join(RAW, 'heights.npz'))['top']; y, x = np.mgrid[-3:4, -3:4]; n = 0
    for i, j in around(g):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = {k: v.copy() for k, v in a.items()}; o = np.array((i * T, j * T)); p = a['t_pos'].reshape(-1, 2)
        if 't_high' not in a: continue
        for k in np.flatnonzero(shapely.contains_xy(g, *(p / 50 + o).T)):
            q = p[k] / 50 + o; r, c = int(q[1] - J0 * T), int(q[0] - I0 * T); s = (top[r - 3:r + 4, c - 3:c + 4].astype(float) - 10) / 10; up = (s > 5) & (np.hypot(x, y) < 3.3)
            if up.sum() < 6 or a['t_kind'][k] == 4: continue      # done before
            p[k] = np.round(((c + x[up].mean() + .5 + I0 * T, r + y[up].mean() + .5 + J0 * T) - o) * 50)
            a['t_kind'][k] = 4; a['t_high'][k] = round(np.sort(s[up])[-3] * 10); a['t_wide'][k] = np.clip(round(np.sqrt(up.sum() / np.pi) * 10), 22, 32); a['t_size'][k] = 18; n += 1
        a['t_pos'] = p.ravel(); pack(f, m, a)
    return n
def twins():
    """Trees that the city's list has several times at one place: the biggest stays. All over the city."""
    n = 0
    for f in sorted(glob.glob(f'{OUT}/tiles/*.bin')):
        m, a = unpack(f)
        if len(a.get('t_kind', ())) < 2: continue
        p = a['t_pos'].reshape(-1, 2) / 50; pair = cKDTree(p).query_pairs(.35, output_type='ndarray')
        if not len(pair): continue
        big = a['t_high'].astype(float) * 1000 + a['t_size'] if 't_high' in a else a['t_size'].astype(float); keep = np.ones(len(p), bool)
        for u, v in pair:
            if keep[u] and keep[v]: keep[u if big[u] < big[v] else v] = False
        pack(f, m, {k: v.reshape(-1, 2)[keep].ravel() if k == 't_pos' else v[keep] if k[:2] == 't_' and len(v) == len(keep) else v for k, v in a.items()}); n += int((~keep).sum())
    print('trees that stood twice at one place:', n)
CLIPPED = 12      # kind of a tree in the tiles: a plane cut back to its knobs every winter
def pollards(g):
    """The planes of the city's list in an outline, no higher than clipped ones are, are clipped ones; one the survey missed gets the height of its row."""
    n = 0
    for i, j in around(g):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a)
        if 't_high' not in a: continue
        k = np.isin(a['t_kind'], (0, CLIPPED)) & (a['t_high'] < 75) & shapely.contains_xy(g, *(a['t_pos'].reshape(-1, 2) / 50 + (i * T, j * T)).T); no = k & (a['t_high'] == 0); n += int(k.sum())
        if k.any(): a |= dict(t_kind=np.where(k, CLIPPED, a['t_kind']).astype(np.uint8), t_high=np.where(no, 55, a['t_high']).astype(np.uint16), t_wide=np.where(no, 19, a['t_wide']).astype(np.uint8)); pack(f, m, a)
    print('clipped planes on Civic Center Plaza:', n)
def gone(places):
    """Takes street furniture away."""
    for x, z in places:
        i, j = int(x // T), int(z // T); f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); d = np.hypot(*(a['p_pos'].reshape(-1, 2) / 50 + (i * T, j * T) - (x, z)).T); n = len(d)
        if n and d.min() < .4: a |= {k: v.reshape(n, -1)[d >= .4].ravel() for k, v in a.items() if k[:2] == 'p_'}; pack(f, m, a); print('out of a wall:', x, z)
def clear(g):
    """Takes the trees in an outline away."""
    n = 0
    for i, j in around(g):
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); k = ~shapely.contains_xy(g, *(a['t_pos'].reshape(-1, 2) / 50 + (i * T, j * T)).T)
        if not k.all(): n += (~k).sum(); q = len(k); a |= {c: v.reshape(q, -1)[k].ravel() for c, v in a.items() if c[:2] == 't_' and len(v)}; pack(f, m, a)
    return n
def changed():
    """Where the ground is another one than in the old height model. Not Hallidie Plaza: the grids of the distance are wider than its pit."""
    return shapely.union_all([g.buffer(soft) for k, (g, soft) in SURVEY.items() if k != 'Hallidie Plaza'] + [g for g, _, _ in DECK.values()])
def now(x, z, old):
    """Heights of the distance's grids at x, z (metres): in the changed places what the tiles have, elsewhere `old`."""
    G = changed(); out = old.copy(); shapely.prepare(G); k = np.flatnonzero(shapely.contains_xy(G, x.ravel(), z.ravel())); had = {}
    for q in k:
        X, Z = x.flat[q], z.flat[q]; t = int(X // T), int(Z // T)
        if t not in had:
            f = f'{OUT}/tiles/{t[0]}_{t[1]}.bin'; had[t] = None
            if os.path.exists(f): got = []; m, a = unpack(f); a = dict(a); heights(a, lambda x, z, h: got.append(h) or h); had[t] = got[0], a['cell'].reshape(64, 64)
        if had[t] is None: continue
        H, C = had[t]; c, r = (X - t[0] * T) / 4, (Z - t[1] * T) / 4
        if C[int(r), int(c)] != WATER: out.flat[q] = H[int(round(r)) + 1, int(round(c)) + 1]
    return out
def distance():
    """The coarse hills of public/world/far.bin (they say how high the ground under a street lamp is, and what hides behind a hill) and its boxes for far houses follow the tiles."""
    f = f'{OUT}/far.bin'; m, a = unpack(f); a = dict(a); w, h, s, x0, z0 = m['hills']; x, z = np.meshgrid(x0 + np.arange(w) * s, z0 + np.arange(h) * s); old = a['hills'].reshape(h, w); new = np.round(now(x, z, old / 10.) * 10).astype(np.int16); print('far hills: points', int((new != old).sum()), 'by up to', abs(new.astype(int) - old).max() / 10, 'm'); a['hills'] = new.ravel()
    G = shapely.union_all([changed()] + [shapely.Point(x, z).buffer(2) for x, z, _ in LOW]); shapely.prepare(G); tree = cKDTree(np.stack([a['x'], a['z']], 1) / 4.); y, hi = a['y'].copy(), a['h'].copy(); n = 0
    for i, j in around(G):
        t = f'{OUT}/tiles/{i}_{j}.bin'
        if not os.path.exists(t) or not G.intersects(box(i * T, j * T, i * T + T, j * T + T)): continue
        _, b = unpack(t); P = b.get('b_pts', np.zeros(0)).reshape(-1, 2) / 50 + (i * T, j * T); p = r = 0
        for k in range(len(b.get('b_h', ()))):
            c, e = int(b['b_ring'][r]), int(b['b_ring'][r:r + b['b_rings'][k]].sum()); q = P[p:p + c]; r += int(b['b_rings'][k]); p += e
            if c < 3 or not G.intersects(shapely.Polygon(q)): continue
            d, at = tree.query(np.asarray(shapely.minimum_rotated_rectangle(shapely.Polygon(q)).exterior.coords)[:4].mean(0))
            if d > .5: continue
            lo, up, mn, H = b['b_lo'][k] / 50, b['b_hi'][k] / 50, b['b_min'][k] / 50, b['b_h'][k] / 50; v = round((lo + mn) * 10), round((up + H - lo - mn if not b['b_part'][k] else H - mn) * 10)
            if abs(v[0] - y[at]) > 2 or abs(v[1] - hi[at]) > 2: y[at], hi[at] = v; n += 1
    a |= dict(y=y, h=hi); pack(f, m, a); print('far boxes', n)
def lower(X, Z, h):
    """Gives the house at a place its height; the walls beside it, which it hid up to its old roof, are hidden no higher than the new one."""
    i, j = int(X // T), int(Z // T); f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); P = a['b_pts'].reshape(-1, 2) / 50 + (i * T, j * T); p = r = 0; B = []
    for k in a['b_rings']: c, e = int(a['b_ring'][r]), int(a['b_ring'][r:r + k].sum()); B.append((p, c, shapely.Polygon(P[p:p + c]) if c > 2 else shapely.Polygon())); r += k; p += e
    b = next(k for k, q in enumerate(B) if q[2].contains(shapely.Point(X, Z))); H, C = a['b_h'].copy(), a['b_cover'].copy(); less = int(H[b]) - round(h * 50)
    if less < 25: return
    H[b] -= less; g = B[b][2].buffer(1.2)
    for k, (p, c, q) in enumerate(B):
        if k == b or not q.intersects(g): continue
        for e in range(c):      # a wall goes from its point to the next one
            if C[p + e] > less + 50 and g.intersection(shapely.LineString(P[[p + e, p + (e + 1) % c]])).length > 2: print('  wall', k, e, 'hidden up to', C[p + e] / 50, '->', (C[p + e] - less) / 50); C[p + e] -= less
    a |= dict(b_h=H, b_cover=C); pack(f, m, a); print('house at', X, Z, 'now', h, 'm high')
def main():
    for name, (g, old, new, kind) in PAVE.items():
        for i, j in around(g):
            f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); E = shapely.transform(g, lambda c: c - (i * T, j * T))
            if cut(m, a, E, lambda k, q: {new: [q & E], k: [q - E]} if k in old else None): pack(f, m, a); print(name, i, j)
        stone(g, kind)
    for name, (g, soft) in SURVEY.items(): print(name, 'as surveyed in', survey(g, soft), 'tiles')
    for g in FILL: fill(g)
    for g, big in FLOATS: afloat(g, big)   # before the piers, which look at the land beside them
    for g, y, soft in DECK.values(): deck(g, y, soft)
    # the houses round Hallidie Plaza stand on the street above it and stay as they are
    settle(shapely.union_all([g for k, (g, _) in SURVEY.items() if k != 'Hallidie Plaza'] + [g for g, _, _ in DECK.values()]))
    orchard(); twins(); gone(BIN)
    for name, g in CLEAR.items(): print('trees out of', name + ':', clear(g))
    for q in LOW: lower(*q)
    for name, g in PALMS.items(): print('fan palms on', name + ':', palms(g))
    for name, (g, y) in FLAT.items():
        for i, j in around(g.buffer(8)):
            f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); was = a['h']; E = shapely.transform(g, lambda c: c - (i * T, j * T)); heights(a, lambda x, z, h: np.where(shapely.contains_xy(E, x, z), y, h))
            if (a['h'] != was).any(): pack(f, m, a); print(name, 'flat in', i, j)
    banks(); pollards(box(1712, -1081, 1806, -1025))
    distance()
if __name__ == '__main__': main()
