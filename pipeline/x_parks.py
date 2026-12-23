"""The trees of famous parks as they stand: every crown the laser survey saw from the air (raw/heights.npz) becomes one tree with its own height and width, in place of the trees s5_things.py deals out over
what the map calls a wood; the wood itself becomes lawn. Changes the few tiles of these parks in public/world/tiles, after s6_pack.py and before whatever puts things under trees; may run again and again. Takes seconds.
In a tile: t_high (height, decimetres) and t_wide (radius of the crown, decimetres), 0 = nothing known, place.ts grows the tree by its trunk."""
import sys, functools, shapely, mapbox_earcut as earcut
from multiprocessing import Pool
from scipy import ndimage; from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from common import *
ROAD, WALK, YARD, GRASS, PATH, SAND, WOOD, PITCH, PLAZA, SERVICE, WATER = range(11); MIXED = 255; PLANE, EVER, BLOSSOM, GINKGO, FAN, DATE, GUM, CYPRESS, PINE, OLIVE, CORD, REDWOOD = range(12)
GROW = {PLANE: (4.2, .42), EVER: (3.5, .30), BLOSSOM: (3.1, .26), FAN: (3.6, .95), DATE: (5., .27), GUM: (7., 1.), CYPRESS: (4.6, .36), PINE: (4.6, .62), OLIVE: (3.1, .20), REDWOOD: (5., .92), CORD: (2.5, .24)}      # as in place.ts: height from the trunk
# edge: outline of the park (OpenStreetMap), metres. tall, mid, low: what stands there from 13 m, from 7 m, below. here: x, z, radius, kind: what is known better.
# paved: x, z, radius of round places that become paved. plant: x, z, height, radius, kind: trees too slim for crowns(), read from the survey by eye; no crown within 3 m of one (6 m of a tall one) counts. play: outline of a playground, and of its floor (the same as FLOOR in features/landmarks/playground.ts): paved inside, beds of plants around.
PARKS = {
    'Alamo Square': dict(edge=[(106.8, -772.5), (135.4, -593.8), (138.3, -591.6), (404.8, -634.3), (376.1, -815.6), (372.2, -820.3), (110.8, -778.1), (107.3, -777.4)],
        tall=[CYPRESS, CYPRESS, CYPRESS, PINE, CYPRESS], mid=[PINE, EVER, EVER, CYPRESS], low=[EVER, OLIVE, EVER, BLOSSOM], here=[]),
    # the tall fan palms by Dolores Street, date palms round the circle, Chilean palms at the gate, a redwood beside it, low fan palms round the playground
    'Mission Dolores Park': dict(edge=[(816, 979), (841.1, 1310.7), (842.3, 1314), (845.5, 1315.4), (1028.6, 1302.9), (1002.4, 957.4), (831.1, 970.3)],
        tall=[CYPRESS, PINE, EVER, GUM], mid=[EVER, EVER, PINE, EVER], low=[EVER, OLIVE, EVER, BLOSSOM],
        here=[(999, 1243, 12, EVER), (992, 1117, 6, REDWOOD), (1008, 1130, 14, DATE), (925, 1138, 46, DATE), (889, 1163, 12, DATE), (905, 1235, 34, FAN), (945, 1250, 40, FAN)],
        plant=[(989, 1215, 20.5, 2.6, FAN), (996.2, 1214.8, 21, 2.6, FAN), (1001.8, 1215.4, 22, 2.7, FAN), (1004.6, 1221, 21.3, 2.6, FAN), (1007, 1212, 20.4, 2.6, FAN), (1011.5, 1217, 19, 2.6, FAN), (917.5, 1105, 17.5, 2.6, FAN), (831, 1019, 16, 2.4, FAN),
            (930, 1229.5, 10.5, 2.3, FAN), (914.5, 1238.6, 11, 2.3, FAN), (951.5, 1264.5, 11, 2.4, FAN), (965, 1266.5, 8, 2.2, FAN), (921.5, 1221.7, 4.4, 1.8, FAN), (914.5, 1251.5, 5.8, 2.1, FAN), (919.3, 1251, 5, 2, FAN), (923.6, 1255, 5.2, 2, FAN), (914.5, 1260.5, 8, 2.2, FAN), (918.8, 1259.3, 7.2, 2.2, FAN), (935.4, 1244.4, 6, 2.1, FAN), (937.6, 1247.2, 5.4, 2, FAN), (946.4, 1247.2, 5.6, 2, FAN), (968.6, 1264.6, 5.2, 2, FAN), (928.6, 1263.6, 4.8, 1.9, FAN), (932.6, 1271.6, 5, 1.9, FAN)],
        play=([(913.8, 1237.5), (914.8, 1242.7), (918.9, 1250.9), (930.1, 1264), (930.1, 1266.2), (927.9, 1270.6), (927.9, 1274.7), (929.8, 1278.4), (933.1, 1280.7), (937.6, 1281.2), (944.4, 1279.1), (952.6, 1279.5), (958.3, 1278.7), (963.8, 1276.4), (973.1, 1268.5), (975.2, 1263.6), (976.2, 1257.9), (973.5, 1244.9), (970.4, 1238.9), (964, 1230.6), (955.1, 1224.6), (948.8, 1222), (938.9, 1220.3), (925.7, 1221.3), (921, 1223.4), (917.5, 1226.4), (914.1, 1232.9)],
            [(917, 1229), (921, 1225.5), (928, 1223), (938, 1222), (948, 1223.8), (955, 1226.5), (962, 1231.5), (967.5, 1238), (971, 1245), (973.5, 1254), (973, 1260), (966, 1262.5), (957, 1262), (949, 1261.5), (940, 1261), (933, 1258.5), (927, 1253), (923, 1247), (920, 1240), (917, 1234)])),
    # only the trees of `plant` stand here: palms at the four corners, small trees on the terrace by Geary Street, three evergreens behind the stage. raised: the parts of features/landmarks/unionsquare.ts that nobody walks on
    'Union Square': dict(edge=[(2583.5, -2022), (2707.5, -2042.2), (2713, -2014), (2713.7, -1956.8), (2595.8, -1938)], tall=[EVER], mid=[EVER], low=[EVER], here=[], only=True,
        plant=[(2602.7, -2012.2, 9.4, 3.5, DATE), (2598.4, -2004, 8.6, 3.4, DATE), (2590.8, -1995.1, 9, 3.4, DATE), (2686.1, -2034.3, 10.3, 3.7, DATE), (2687.9, -2026.1, 11, 3.8, DATE), (2694.5, -2020.9, 9.8, 3.6, DATE), (2702.8, -2022, 10.6, 3.7, DATE), (2708.8, -1979.2, 10.9, 3.8, DATE), (2701.5, -1978.1, 10.2, 3.6, DATE), (2696.7, -1970.5, 11, 3.8, DATE), (2697.9, -1962.8, 9.7, 3.6, DATE),
            (2596.7, -1961.1, 10.8, 3.8, DATE), (2605.5, -1961.8, 10.1, 3.6, DATE), (2611.8, -1957.1, 11, 3.8, DATE), (2617.1, -1948.8, 8.8, 3.5, DATE), (2630.4, -1952.6, 3.4, 1.5, EVER), (2640.7, -1954.5, 3.1, 1.4, EVER), (2628.6, -1960.2, 3.2, 1.4, EVER), (2638.9, -1961.8, 3.3, 1.5, EVER), (2653.7, -2022.7, 6.7, 3, EVER), (2636, -2019.7, 7.5, 3.2, EVER), (2666.9, -2024.7, 9.5, 3.6, EVER)],
        raised=[[(2635.3, -1998.3), (2662.4, -2002.6), (2661.2, -2010), (2657.7, -2017.8), (2635, -2014.1), (2634.1, -2005.7)],
            [(2642.1, -1973), (2663.1, -1976.4), (2664.6, -1966.9), (2643.6, -1963.6)],
            [(2610.5, -2004.5), (2630.4, -2007.7), (2629.9, -2010.7), (2610, -2007.5)],
            [(2665.6, -2018.6), (2684.2, -2021.6), (2683.8, -2024.4), (2665.2, -2021.4)],
            [(2635.9, -2015.6), (2638.7, -2016.4), (2635.5, -2026.4), (2634.2, -2026.2)],
            [(2652.3, -2018.5), (2656.8, -2018.9), (2655.1, -2029.5), (2653.2, -2029.2)],
            [(2616.8, -1969.1), (2647.8, -1974.1), (2648.4, -1970.8), (2617.4, -1965.8)],
            [(2658.5, -1975.8), (2691.3, -1981), (2691.8, -1977.7), (2659, -1972.5)],
            [(2609.2, -2010.2), (2605.4, -2009.4), (2604.2, -2009.5), (2602.8, -2010.3), (2601.6, -2011.2), (2600.6, -2012.7), (2599.8, -2015), (2599.8, -2018.4), (2602, -2020), (2607.5, -2021.1)],
            [(2596.3, -2006.2), (2598.2, -2005.7), (2599.6, -2004.8), (2600.5, -2003.7), (2600.4, -2002.6), (2595, -1998.8), (2592.6, -1999.3), (2591.8, -2002.6), (2593.2, -2005.1)],
            [(2588.9, -1998.1), (2591.8, -1998.5), (2592.8, -1992.1), (2589.9, -1991.6)],
            [(2683.3, -2034.6), (2688.7, -2035.4), (2693.2, -2034.6), (2694.8, -2032.6), (2692.2, -2029), (2690.9, -2025.1), (2689.5, -2023.9), (2686.5, -2023.6), (2684.9, -2024.9)],
            [(2692.6, -2022.3), (2694.8, -2024.3), (2699.4, -2025.2), (2703.8, -2026.8), (2704.9, -2024.2), (2705.6, -2020.4), (2696.9, -2018.8), (2693.3, -2019)],
            [(2699.7, -1977.1), (2700.6, -1978.4), (2706, -1980.6), (2711, -1981.7), (2712.4, -1972.9), (2711.6, -1970.7), (2703.9, -1975.3)],
            [(2695.1, -1972.3), (2699, -1973.1), (2701.5, -1971.3), (2706.9, -1966.9), (2709, -1964.2), (2706.6, -1962.2), (2702.5, -1960.2), (2697.2, -1959.4)],
            [(2612.3, -1959.7), (2617.4, -1960.5), (2619.9, -1947.1), (2612, -1946), (2609.7, -1946.3), (2609.7, -1950.3), (2610.5, -1955.5)],
            [(2606.9, -1962.8), (2604.8, -1963.3), (2600.2, -1964.8), (2594.4, -1963.9), (2595.6, -1956), (2602.8, -1958.2), (2606.9, -1960)],
            [(2618.1, -1959.6), (2643, -1963.6), (2645.1, -1950.4), (2620.2, -1946.5)],
            [(2664.8, -1967), (2678.2, -1969.2), (2680.3, -1956.1), (2666.9, -1953.9)],
            [(2678.9, -1965.9), (2695.2, -1968.5), (2696.7, -1959.5), (2680.4, -1956.9)],
            [(2647.3, -1992.8), (2652.4, -1993.6), (2653.2, -1988.5), (2648.1, -1987.7)]]),
    # the lawns before the mansion on Nob Hill, a wide round magnolia on each side of the stair
    'Nob Hill lawn, east': dict(edge=[(2317, -2431.5), (2336, -2432.8), (2347.8, -2433.4), (2348.6, -2436.5), (2344.6, -2455), (2342.2, -2461.5), (2317.5, -2458.5)], tall=[EVER], mid=[EVER], low=[EVER], here=[], only=True, plant=[(2335.7, -2443.7, 8.9, 5.8, EVER)]),
    'Nob Hill lawn, west': dict(edge=[(2281, -2424), (2311, -2428.5), (2309, -2441.5), (2278.5, -2445)], tall=[EVER], mid=[EVER], low=[EVER], here=[], only=True, plant=[(2287.6, -2436.3, 9.9, 5.6, EVER)]),
    # paved: the round place of the fountain
    'Huntington Park': dict(edge=[(2207.6, -2498.2), (2219, -2420), (2221.8, -2413.6), (2240, -2417.6), (2273, -2421.5), (2258.6, -2506.2)], tall=[PINE], mid=[EVER, EVER, PINE, EVER], low=[EVER, OLIVE, BLOSSOM, EVER], here=[], paved=[(2240, -2461.3, 8)]),
}
# every other named park of the street map from 1,200 m2 on is done the same way (tended), save wild hills (WILD in x_ground.py), Golden Gate Park and these: real woods, gardens of beds, roofs
LEAVE = {'Buena Vista Park', 'Pioneer Park', 'Sigmund Stern Recreation Grove', 'Pine Lake Park', 'Mountain Lake Park', 'Sutro Heights Park', 'Broderick-Terry Duel Landmark Park', 'China Beach', 'Alcatraz Island', 'Salesforce Park', 'Living Roof', 'Grace Marchant Garden', 'Sunset Dunes', 'Marchbank Park', 'Fairmount Open Space', 'Edgewood Park'}
# what grows there, where the map and the city's list do not say: tall, mid, low as above; the rest of the city: ANY
ANY = ([CYPRESS, PINE, GUM, PINE], [EVER, PINE, EVER, PLANE], [EVER, OLIVE, EVER, BLOSSOM]); TOWN = ([PLANE, EVER, PINE], [PLANE, EVER, PLANE, EVER], [EVER, PLANE, BLOSSOM]); FIR = ([REDWOOD, PINE, REDWOOD], [EVER, REDWOOD, PLANE, PINE], [EVER, OLIVE, BLOSSOM])
MIX = {'Panhandle': ([GUM, CYPRESS, GUM, PINE], [EVER, CYPRESS, PLANE, EVER], ANY[2]), 'Transamerica Redwood Park': ([REDWOOD],) * 2 + (ANY[2],), 'Esprit Park': FIR, 'Allyne Park': FIR, 'Jackson Park': FIR, 'Mission Creek Park': TOWN, 'Mission Bay Commons': TOWN, 'Koret Quad': TOWN, 'Yerba Buena Gardens': TOWN, 'Sue Bierman Park': TOWN, 'South Park': TOWN, "Levi's Plaza": TOWN, 'Sydney G. Walton Square': TOWN, 'Civic Center Plaza': TOWN, 'Victoria Manalo Draves Park': TOWN, 'Duboce Park': TOWN, 'Embarcadero Plaza': TOWN, 'Precita Park': TOWN, 'Rincon Park': TOWN, "Saint Mary's Square": TOWN, "Patricia's Green": TOWN, 'Emerald Park': TOWN}
# paved squares: the soil at their edge is paving, no lawn (x_spots.py)
HARD = {'Civic Center Plaza', 'War Memorial Court', 'Embarcadero Plaza', "Levi's Plaza", "Patricia's Green", 'Japan Town Peace Plaza', 'The Crossing at East Cut', 'Rincon Park', 'Yerba Buena Gardens', "Saint Mary's Square", 'Transamerica Redwood Park'}
@functools.cache
def parks():
    """PARKS and the tended parks of the map. wood: groves so dense that no lawn grows under them stay woods; town: trees of the map and of the city's list stay where they are."""
    from s1_read import osm; from x_ground import WILD, TENDED; from s5_things import tree_kind
    out = dict(PARKS); mine = shapely.union_all([shapely.Polygon(p['edge']) for p in PARKS.values()])
    for _, g, t in osm()[2]:
        n = t.get('name'); g = max(getattr(g, 'geoms', [g]), key=lambda q: q.area)
        if t.get('leisure') not in ('park', 'garden', 'recreation_ground', 'playground') or not n or n in LEAVE | WILD or n in out or 'Community Garden' in n or not 1200 < g.area < 260000 or n != 'Panhandle' and TENDED.contains(g.centroid) or mine.intersection(g).area > .5 * g.area: continue
        a, b, c = MIX.get(n, ANY); turn = sum(map(ord, n)); rest = lambda l: l[turn % len(l):] + l[:turn % len(l)]; out[n] = dict(edge=list(g.exterior.coords)[:-1], tall=rest(a), mid=rest(b), low=rest(c), here=[], town=True, hard=n in HARD, wood=g.area > 20000 and n != 'Panhandle')
    return out
@functools.cache
def known():
    """Every tree of the city's list and of the street map."""
    from s1_read import osm; t = [t for t in json.load(gzip.open(os.path.join(RAW, 'trees.json.gz'))) if t.get('latitude') and t.get('longitude')]; n = [q for q in osm()[0] if q[2].get('natural') == 'tree']
    return cKDTree(np.concatenate([np.stack(project([float(q['longitude']) for q in t], [float(q['latitude']) for q in t]), 1), np.stack(project([q[0] for q in n], [q[1] for q in n]), 1)]))
def roofs(edge, m=12):
    """Where houses stand around a park, a metre wider: their roofs are no leaves. The same outline and margin as in crowns()."""
    e = np.array(edge); x0, z0 = np.floor(e.min(0)).astype(int) - m; x1, z1 = np.ceil(e.max(0)).astype(int) + m; im = Image.new('1', (x1 - x0, z1 - z0)); d = ImageDraw.Draw(im)
    for i, j in {(int(x // T), int(z // T)) for x in (*range(x0 - 60, x1 + 60, 60), x1 + 60) for z in (*range(z0 - 60, z1 + 60, 60), z1 + 60)}:
        if not os.path.exists(f := f'{OUT}/tiles/{i}_{j}.bin'): continue
        a = unpack(f)[1]
        if 'b_h' not in a or not len(a['b_h']): continue
        P = a['b_pts'].reshape(-1, 2) / 50 + (i * T - x0 - .5, j * T - z0 - .5); o = np.r_[0, np.cumsum(a['b_ring'].astype(int))]; [d.polygon(P[o[b]:o[b + 1]].ravel().tolist(), fill=1) for b in np.r_[0, np.cumsum(a['b_rings'].astype(int))][:-1]]
    return ndimage.binary_dilation(np.asarray(im), np.ones((3, 3), bool))
# lamps and bins of the pavement that would stand in the wall of a model: x, z. After a change here: x_furniture.py
GONE = [(2434, -2535.4), (2366.9, -2524.7), (2474.6, -2541.9)]
def gone():
    for x, z in GONE:
        i, j = int(x // T), int(z // T); f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(a); d = np.hypot(*(a['p_pos'].reshape(-1, 2) / 50 + (i * T, j * T) - (x, z)).T); n = len(d)
        if n and d.min() < .4: a |= {k: v.reshape(n, -1)[d >= .4].ravel() for k, v in a.items() if k[:2] == 'p_'}; pack(f, m, a); print('out of a wall:', x, z)
def crowns(H, edge, roof=None):
    """x, z, height and radius of every crown in an outline. roof: where leaves cannot be."""
    e = np.array(edge); x0, z0 = np.floor(e.min(0)).astype(int) - 12; x1, z1 = np.ceil(e.max(0)).astype(int) + 12; cut = np.s_[z0 - int(J0 * T):z1 - int(J0 * T), x0 - int(I0 * T):x1 - int(I0 * T)]
    top = H['top'][cut].astype(float); hit = top > 0; h = np.where(top > 1, (top - 10) / 10, 0)
    i = ndimage.distance_transform_edt(~hit, return_distances=False, return_indices=True); h = h[tuple(i)]; h = ndimage.median_filter(h, 3); h = h if roof is None else np.where(roof, 0, h)      # every other cell was not hit: take the nearest; wires and birds go
    s = ndimage.gaussian_filter(h, 1.1); W = 2 + np.clip(s * .11, 0, 3); peak = np.zeros(h.shape, bool)
    for r in (2, 3, 4, 5): y, x = np.mgrid[-r:r + 1, -r:r + 1]; peak |= (ndimage.maximum_filter(s, footprint=x * x + y * y <= r * r + .5) == s) & (W.round() == r)
    peak &= s > 2.2; lab, n = ndimage.label(peak, np.ones((3, 3))); c0 = np.array(ndimage.center_of_mass(peak, lab, range(1, n + 1))); leaf = h > np.maximum(2, .35 * ndimage.maximum_filter(s, 9))
    im = Image.new('1', h.shape[::-1]); ImageDraw.Draw(im).polygon([(x - x0, z - z0) for x, z in edge], fill=1); inn = np.asarray(im); lab, n = ndimage.label(leaf); out = []
    for q, box in zip(range(1, n + 1), ndimage.find_objects(lab)):       # one patch of leaves after the other: its crowns, none a sliver, none wider than such a tree grows
        p = np.argwhere(lab[box] == q); o = (box[0].start, box[1].start); hp = h[box][tuple(p.T)]; c = np.array([v - o for v in c0 if lab[tuple(v.round().astype(int))] == q] or [p.mean(0)]); most = lambda v: np.pi * (2.2 + .24 * v) ** 2
        for _ in range(40):
            d = np.hypot(*(p[:, None] - c[None]).transpose(2, 0, 1)); near = d.argmin(1); A = np.bincount(near, minlength=len(c)); t = np.array([hp[near == k].max(initial=0) for k in range(len(c))]); big = A > most(t); thin = (A < .22 * most(t)) & (len(c) > 1)
            if thin.any(): c = np.delete(c, np.argmin(np.where(thin, A / most(t), 9)), 0); continue
            if big.any():
                k = np.argmax(np.where(big, A / most(t), 0)); v = p[near == k] - c[k]; e = np.linalg.eigh(v.T @ v)[1][:, 1] * np.sqrt(A[k]) * .28; c = np.r_[np.delete(c, k, 0), [c[k] + e, c[k] - e]]
            c = np.array([p[near == k].mean(0) if (near == k).any() else c[k] for k in range(len(c))]) if not big.any() else c
        near = np.hypot(*(p[:, None] - c[None]).transpose(2, 0, 1)).argmin(1)
        for k in range(len(c)):
            m = near == k
            if m.sum() >= 5 and hp[m].max() >= 2.5 and inn[tuple((c[k] + o).round().astype(int).clip(0, np.array(h.shape) - 1))]: out.append((c[k][1] + o[1] + x0 + .5, c[k][0] + o[0] + z0 + .5, np.percentile(hp[m], 97), np.sqrt(m.sum() / np.pi)))
    return np.array(out)
def tiles(edge):
    e = np.array(edge); a, b = np.floor(e.min(0) / T).astype(int), np.floor(e.max(0) / T).astype(int); return [(i, j) for i in range(a[0], b[0] + 1) for j in range(a[1], b[1] + 1) if os.path.exists(f'{OUT}/tiles/{i}_{j}.bin')]
def lawn(m, a, i, j, edge, play=None, Q=8, dense=None, verge=None):
    """The wood in the outline becomes lawn, but not where dense(x, z), and so does bare soil where verge(x, z). Returns where a trunk may stand, Q points a metre."""
    N = int(T) // 4; o = np.array((i * T, j * T)); im = Image.new('1', (N, N)); ImageDraw.Draw(im).polygon([tuple((np.array(p) - o) / 4 - .5) for p in edge], fill=1); inn = np.asarray(im).ravel(); inn = inn if dense is None else inn & ~dense(i * T + np.arange(4096) % 64 * 4 + 2, j * T + np.arange(4096) // 64 * 4 + 2); c = a['cell'].copy(); c[(c == WOOD) & inn] = GRASS; u = (i * T + np.arange(4096) % 64 * 4 + 2, j * T + np.arange(4096) // 64 * 4 + 2); c[(c == YARD) & (verge(*u) if verge else False)] = GRASS; a['cell'] = c
    P = a['gp'].reshape(-1, 2).astype(float) * T / 65535; tri = a['gi'].reshape(-1, 3); cls = np.concatenate([np.full(n // 3, k) for k, _, n in m['groups']]); assert [s for _, s, _ in m['groups']] == np.cumsum([0] + [n for *_, n in m['groups']])[:-1].tolist()
    mid = P[tri].mean(1); g = Image.new('1', (1024, 1024)); ImageDraw.Draw(g).polygon([tuple((np.array(p) - o) * 4) for p in edge], fill=1); q = np.clip((mid * 4).astype(int), 0, 1023); cls[(cls == WOOD) & np.asarray(g)[q[:, 1], q[:, 0]] & (True if dense is None else ~dense(*(mid + o).T))] = GRASS; cls[(cls == YARD) & (verge(*(mid + o).T) if verge else False)] = GRASS
    if play:
        yard, floor = (shapely.Polygon(np.array(q) - o) for q in play); u, v = np.arange(4096) % 64 * 4., np.arange(4096) // 64 * 4.; box = shapely.box(u, v, u + 4, v + 4); was = np.isin(c, (PITCH, PLAZA, WOOD, GRASS)) & shapely.intersects(yard, shapely.centroid(box)); c = np.where(was, np.where(shapely.contains(floor, box), PLAZA, WOOD), c).astype(np.uint8); a['cell'] = c
        g3 = shapely.polygons(P[tri]); was = np.isin(cls, (PITCH, PLAZA, WOOD, GRASS)) & shapely.contains(yard.buffer(.8), shapely.points(mid)) | (cls == PITCH) & shapely.contains(yard.buffer(3), shapely.points(mid)); cls = np.where(was, np.where(shapely.contains(floor, g3), PLAZA, WOOD), cls)
    order = [k for k, *_ in m['groups']]; order += [k for k in (GRASS, WOOD, PLAZA) if k not in order]; at = 0; gs, parts = [], []
    for k in order:
        t = tri[cls == k]
        if len(t): gs.append([k, at, t.size]); parts.append(t); at += t.size
    gi = np.concatenate(parts).ravel().astype(np.int64); who = np.repeat([k for k, *_ in gs], [n for *_, n in gs]); pair, back = np.unique(gi * 16 + who, return_inverse=True); own = pair // 16; twin = np.r_[False, own[1:] == own[:-1]]      # a corner belongs to one class: the shader would blend 3 and 6 over 4 and 5
    to = own.copy(); to[twin] = len(P) + np.arange(twin.sum()); a['gp'] = np.concatenate([a['gp'], a['gp'].reshape(-1, 2)[own[twin]].ravel()]); P = np.r_[P, P[own[twin]]]; assert len(P) <= np.iinfo(a['gi'].dtype).max; a['gi'] = to[back.ravel()].astype(a['gi'].dtype); m['groups'] = gs
    free = Image.new('1', (int(T) * Q // 2,) * 2); d = ImageDraw.Draw(free); q = Q / 2
    for r, w in zip(*np.nonzero(np.isin(c.reshape(N, N), (GRASS, WOOD, YARD)))): d.rectangle([w * 4 * q, r * 4 * q, (w + 1) * 4 * q, (r + 1) * 4 * q], fill=1)
    for k, s, n in gs:
        if k in (GRASS, WOOD, YARD): [d.polygon(t, fill=1) for t in (P[a['gi'][s:s + n]] * q).reshape(-1, 6).tolist()]
    for t in a['gi'][np.concatenate([np.arange(s, s + n) for k, s, n in gs if k not in (GRASS, WOOD, YARD)])].reshape(-1, 3): d.polygon((P[t] * q).ravel().tolist(), fill=0)
    for x, z in a['p_pos'].reshape(-1, 2) / 50 * q if 'p_pos' in a else []: d.ellipse((x - .5 * q, z - .5 * q, x + .5 * q, z + .5 * q), fill=0)      # benches, bins, racks
    return ndimage.distance_transform_edt(np.asarray(free)) / q
def cut(m, a, E, rule):
    """Cuts the ground of the 4 m cells that E (metres from the tile's corner) touches anew. rule(class, its ground in the cell) says what it becomes: {class: [ground, ..]}, or None: it stays. WATER is where no ground is. False: nothing changed."""
    P = a['gp'].reshape(-1, 2).astype(float) * T / 65535; tri = a['gi'].reshape(-1, 3); cls = np.concatenate([np.full(n // 3, k) for k, _, n in m['groups']]); cell = a['cell'].copy()
    x, z = np.arange(4096) % 64 * 4., np.arange(4096) // 64 * 4.; B = shapely.box(x, z, x + 4, z + 4); shapely.prepare(E); hit = np.flatnonzero(shapely.intersects(E, B)); T3 = shapely.polygons(P[tri]); home = np.floor(P[tri].mean(1) / 4).astype(int).clip(0, 63); home = home[:, 1] * 64 + home[:, 0]; by = np.argsort(home, kind='stable'); lo, hi = np.searchsorted(home[by], hit), np.searchsorted(home[by], hit, 'right'); drop = np.zeros(len(tri), bool); more = {}
    flat = lambda g: [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .004]
    for c, l, r in zip(hit.tolist(), lo.tolist(), hi.tolist()):
        if cell[c] == WATER: continue
        t = by[l:r]; was = {int(k): shapely.union_all(T3[t[cls[t] == k]], grid_size=.004) for k in np.unique(cls[t])} if cell[c] == MIXED else {int(cell[c]): B[c]}; now = {}
        for k, g in was.items(): [now.setdefault(q, []).extend(v) for q, v in (rule(k, g) or {k: [g]}).items()]
        now.pop(WATER, 0); now = {k: flat(shapely.union_all(v, grid_size=.004)) for k, v in now.items()}; now = {k: v for k, v in now.items() if v}; same = lambda k: abs(sum(q.area for q in now.get(k, [])) - was.get(k, shapely.Polygon()).area) < .02
        if all(same(k) for k in {*now, *was}): continue
        drop[t] = True; cell[c] = WATER if not now else next(iter(now)) if len(now) == 1 and sum(q.area for v in now.values() for q in v) > 15.98 else MIXED
        if cell[c] == MIXED: [more.setdefault(k, []).append(q) for k, v in now.items() for q in v]
    if not drop.any() and not more: return False
    V, I, gs, nv, ni = [P], [], [], len(P), 0
    for k in dict.fromkeys([*(k for k, *_ in m['groups']), *more]):
        ix = [tri[(cls == k) & ~drop].astype(np.int64)]
        for q in more.get(k, []):
            l = [np.asarray(h.coords)[:-1] for h in (q.exterior, *q.interiors)]; v = np.concatenate(l); ix.append(earcut.triangulate_float64(v, np.cumsum([len(h) for h in l]).astype(np.uint32)).reshape(-1, 3).astype(np.int64) + nv); V.append(v); nv += len(v)
        ix = np.concatenate(ix)
        if len(ix): gs.append([int(k), ni, int(ix.size)]); I.append(ix.ravel()); ni += ix.size
    I = np.concatenate(I); used, I = np.unique(I, return_inverse=True); V = np.concatenate(V)[used]; a['gp'] = np.clip(np.round(V * 65535 / T), 0, 65535).astype(np.uint16).ravel(); a['gi'] = I.ravel().astype(np.uint32 if len(V) > 65535 else np.uint16); a['cell'] = cell; m['groups'] = gs; return True
def raised(m, a, i, j, edge, parts, paved=None):
    """A paved square: what lies between it and the pavement is paved too, and its raised parts become YARD, where nobody walks; benches and bins under them go.
    paved: round places instead, in a park: only they change, to paving, and what stands on them stays."""
    o = np.array((i * T, j * T)); U = shapely.union_all([shapely.Point(x - o[0], z - o[1]).buffer(r, 12) for x, z, r in paved] if paved else [shapely.Polygon(np.array(q) - o) for q in parts]); E = U if paved else shapely.Polygon(np.array(edge) - o)
    def rule(k, g):
        if k == ROAD: return
        if paved: return {PLAZA: [g & U], k: [g - U]} if k != PATH else None
        rest = g - U; return {YARD: [g & U, rest - E], PLAZA: [rest & E]} if k == YARD else {YARD: [g & U], k: [rest]}
    if cut(m, a, E, rule) and 'p_pos' in a and not paved:
        q = a['p_pos'].reshape(-1, 2) / 50; keep = ~shapely.contains_xy(U, q[:, 0], q[:, 1]); n = len(q)
        for k in [k for k in a if k[:2] == 'p_']: a[k] = a[k].reshape(n, -1)[keep].ravel()
        print('  square', i, j, 'props out', int((~keep).sum()))
def huts(a, i, j, edge):
    """Small houses under the trees of a park are kiosks and toilets of one floor: the survey measured the leaves above them."""
    if 'b_h' not in a: return
    g = shapely.Polygon(edge); P = a['b_pts'].reshape(-1, 2) / 50 + (i * T, j * T); o = r = 0; h, kind = a['b_h'].copy(), a['b_kind'].copy()
    for b in range(len(h)):
        n = int(a['b_ring'][r]); p = shapely.Polygon(P[o:o + n]); rings = a['b_ring'][r:r + a['b_rings'][b]]; o += int(rings.sum()); r += len(rings)
        if p.area < 200 and g.contains(p.centroid): h[b] = min(h[b], 165); kind[b] = 9 if p.area < 60 else 8
    a['b_h'], a['b_kind'] = h, kind
def green(m, a):
    """Which cells of a tile are lawn or wood, or have a piece of it."""
    c = a['cell']; g = np.isin(c, (GRASS, WOOD)); P = a['gp'].reshape(-1, 2).astype(float) * 64 / 65535
    for k, s, n in m['groups']:
        if k in (GRASS, WOOD): q = np.floor(P[a['gi'][s:s + n]].reshape(-1, 3, 2).mean(1)).astype(int).clip(0, 63); g[q[:, 1] * 64 + q[:, 0]] = True
    return g
def beds(edges):
    """No beds of shrubs where the survey saw a lawn: public/ground/marks.bin says for every 4 m what kind of green it is (bits 6 and 7, see x_ground.py)."""
    f = os.path.join(ROOT, 'public', 'ground', 'marks.bin'); m, a = unpack(f); a = dict(a); var = a['var'].reshape(-1, 4096).copy(); at = {}; [at.setdefault(t, []).append(e) for e in edges for t in tiles(e)]
    for i, j, _, _, k in a['run'].reshape(-1, 5).tolist():
        if k < 0 or (i, j) not in at: continue
        im = Image.new('1', (64, 64)); d = ImageDraw.Draw(im); [d.polygon([((x - i * T) / 4 - .5, (z - j * T) / 4 - .5) for x, z in e], fill=1) for e in at[i, j]]; var[k][np.asarray(im).ravel() & green(*unpack(f'{OUT}/tiles/{i}_{j}.bin'))] &= 63      # the same bits say of a drive that it is stone
    a['var'] = var.ravel(); pack(f, m, a)
def bare(top):
    """No tree in a wood of the map where the survey saw nothing higher than a bush (3 m) within 3 m: summits, bluffs and clearings are open. Trees of streets and gardens stay, and every tree of the city's own list: some were planted since."""
    known = [t for t in json.load(gzip.open(os.path.join(RAW, 'trees.json.gz'))) if t.get('latitude') and t.get('longitude')]; known = cKDTree(np.stack(project([float(t['longitude']) for t in known], [float(t['latitude']) for t in known]), 1))
    high = ndimage.maximum_filter(top, 7); seen = ndimage.uniform_filter((top > 0).astype(np.float32), 7) > .12; gone = files = 0; N = int(T) * 2
    for i, j in json.load(open(os.path.join(OUT, 'index.json')))['tiles']:
        f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f)
        if not len(a.get('t_kind', ())): continue
        p = a['t_pos'].reshape(-1, 2) / 50; r, q = (np.floor(p[:, 1] + (j - J0) * T).astype(int).clip(0, top.shape[0] - 1), np.floor(p[:, 0] + (i - I0) * T).astype(int).clip(0, top.shape[1] - 1)); no = seen[r, q] & (high[r, q] < 40) & ~famous(p[:, 0] + i * T, p[:, 1] + j * T)
        if not no.any(): continue
        im = Image.fromarray(np.kron(a['cell'].reshape(64, 64) == WOOD, np.ones((8, 8), bool)).astype(np.uint8)); d = ImageDraw.Draw(im); P = a['gp'].reshape(-1, 2) * (N / 65535); [d.polygon(t, fill=1) for k, b, n in m['groups'] if k == WOOD for t in P[a['gi'][b:b + n]].reshape(-1, 6).tolist()]
        u = (p * 2).astype(int).clip(0, N - 1); no &= np.asarray(im)[u[:, 1], u[:, 0]] > 0
        if no.any(): no[no] = known.query(p[no] + (i * T, j * T))[0] > 1
        if no.any(): a = {k: v.reshape(-1, 2)[~no].ravel() if k == 't_pos' else v[~no] if k[:2] == 't_' and len(v) == len(no) else v for k, v in a.items()}; pack(f, m, a); gone += int(no.sum()); files += 1
    print('trees on bare ground taken out:', gone, 'in', files, 'tiles')
def floor(top):
    """What the map calls a wood, told apart by the survey, 4 m by 4 m: open ground, less than half of it under leaves over 3 m, becomes a wild hill with dry grass, or brush where the survey saw bushes, and its few trees stand on it; a grove on a wild hill becomes a wood again, with its trees and its leaves on the ground.
    Writes the kind of green into public/ground/marks.bin (bits 6 and 7, see x_ground.py). Golden Gate Park and the Panhandle keep theirs: they are watered."""
    from x_ground import TENDED
    path = os.path.join(ROOT, 'public', 'ground', 'marks.bin'); m, a = unpack(path); a = dict(a); var = list(a['var'].reshape(-1, 4096).copy()); run = a['run'].reshape(-1, 5).copy(); Z, X = (n // 4 for n in top.shape); sums = lambda v: v.reshape(Z, 4, X, 4).sum((1, 3)).astype(np.float32); near = lambda v, n: ndimage.uniform_filter(v, n, mode='constant') * n * n
    hits, high, tall, dm = sums(top > 0), sums(top >= 40), sums(top >= 60), sums(np.maximum(top, 10).astype(np.float32) - 10); wood, mixed, tree = (np.zeros((Z, X), bool) for _ in range(3)); green = np.zeros((Z, X), np.uint8); at = {}
    for i, j in json.load(open(os.path.join(OUT, 'index.json')))['tiles']:
        r, q = int(j - J0) * 64, int(i - I0) * 64
        if r < 0 or q < 0 or r + 64 > Z or q + 64 > X or TENDED.contains(shapely.Point((i + .5) * T, (j + .5) * T)): continue
        _, b = unpack(f'{OUT}/tiles/{i}_{j}.bin'); s = np.s_[r:r + 64, q:q + 64]; c = b['cell'].reshape(64, 64); wood[s] = c == WOOD; mixed[s] = c == MIXED; at[i, j] = s
        if len(b.get('t_kind', ())): u = (b['t_pos'].reshape(-1, 2)[b.get('t_high', np.zeros(len(b['t_kind']))) == 0] // 200).clip(0, 63); tree[s][u[:, 1], u[:, 0]] = True
    for n, (i, j, _, _, k) in enumerate(run.tolist()):
        if k >= 0 and (i, j) in at: green[at[i, j]] = var[k].reshape(64, 64) >> 6
    eight = np.ones((3, 3), bool); big = lambda v, n: (lambda lab: np.isin(lab, np.flatnonzero(np.bincount(lab.ravel()) >= n)[1:]))(ndimage.label(v, eight)[0]); n9 = np.maximum(near(hits, 3), 1)
    grove = big(wood & (green & 1 > 0) & (near(tall, 3) > .5 * n9) & (near(hits, 3) > 17), 12); open_ = big(wood & (green == 0) & (high <= .5 * hits) & (near(high, 3) < .45 * n9) & (near(hits, 3) > 17) & ~ndimage.binary_dilation(tree, eight), 8)
    edge = mixed & (green == 0) & ndimage.binary_dilation(open_, eight) & ~ndimage.binary_dilation(tree, eight); brush = near(dm, 5) > 6 * np.maximum(near(hits, 5), 1); green[grove] = 0; green[open_ | edge] = np.where(brush, 3, 1)[open_ | edge]; new = 0
    for n, (i, j, _, _, k) in enumerate(run.tolist()):
        if (i, j) not in at: continue
        s = at[i, j]; ch = (grove | open_ | edge)[s].ravel()
        if not ch.any(): continue
        if k < 0: run[n, 4] = k = len(var); var.append(np.zeros(4096, np.uint8)); new += 1
        var[k][ch] = var[k][ch] & 63 | green[s].ravel()[ch] << 6
    a['var'] = np.concatenate(var); a['run'] = run.ravel(); pack(path, m, a); print('open ground', int(open_.sum()), 'cells and', int(edge.sum()), 'at its edge, brush on', int((brush & (open_ | edge)).sum()), '| groves', int(grove.sum()), '| new blocks', new)
# as in place.ts: a kind grows no higher than TOP metres by its trunk; in a wood of the map a kind is dealt, not known: outside LOW..HIGH metres it cannot be right
TOP = np.array([16, 12.5, 7, 16, 24, 15, 36, 17, 23, 8, 6.5, 33, 6]); LOW = np.array([0, 0, 0, 0, 0, 0, 9, 3, 5, 0, 0, 10, 0]); HIGH = np.array([99, 15, 8, 18, 30, 24, 60, 26, 30, 9, 8, 60, 99]); STEM = np.array([GROW[PLANE], GROW[EVER], GROW[BLOSSOM], (3.9, .47)] + [GROW[k] for k in range(FAN, REDWOOD + 1)] + [GROW[PLANE]])      # the last, 12: clipped planes, set by x_spots.py
def famous(x, z):
    """Which points lie in one of PARKS: every crown there is known already."""
    return np.logical_or.reduce([shapely.contains_xy(shapely.Polygon(p['edge']), x, z) for p in parks().values()])
def sizes(top, M=12):
    """Every other tree gets the height and the width that the survey saw at its place: t_high, t_wide. Leaves belong to the nearest trunk, houses are cut out, a wire is too thin to count. Nothing seen, or below 2.5 m: 0, place.ts grows it by its trunk."""
    names = json.load(open(os.path.join(OUT, 'index.json')))['tiles']; D = {}; house = np.zeros((top.shape[0] + 2 * 32, top.shape[1] + 2 * 32), bool); N = int(T)
    for i, j in names:
        m, a = unpack(f'{OUT}/tiles/{i}_{j}.bin'); r, q = int(j - J0) * N, int(i - I0) * N
        if r < 0 or q < 0 or r + N > top.shape[0] or q + N > top.shape[1]: continue
        if len(a.get('t_kind', ())): D[i, j] = (m, a, r, q)
        if 'b_h' not in a or not len(a['b_h']): continue
        im = Image.new('1', (N + 64, N + 64)); d = ImageDraw.Draw(im); P = a['b_pts'].reshape(-1, 2) / 50 + 31.5; ring = a['b_ring'].astype(int); o = np.r_[0, np.cumsum(ring)]; first = np.r_[0, np.cumsum(a['b_rings'].astype(int))][:-1]
        for b in first: d.polygon(P[o[b]:o[b + 1]].ravel().tolist(), fill=1)
        house[r:r + N + 64, q:q + N + 64] |= np.asarray(im)
    house = ndimage.binary_dilation(house[32:-32, 32:-32], np.ones((3, 3), bool)); at = {k: a['t_pos'].reshape(-1, 2) / 50 + (q, r) for k, (m, a, r, q) in D.items()}; every = np.concatenate(list(at.values())); tree = cKDTree(every); base = np.cumsum([0] + [len(v) for v in at.values()]); disk = np.argwhere(np.hypot(*np.mgrid[-4:5, -4:5]) < 4.7) - 4; tally = [0] * 5
    for n, (k, (m, a, r, q)) in enumerate(D.items()):
        s = np.s_[max(r - M, 0):r + N + M, max(q - M, 0):q + N + M]; y0, x0 = s[0].start, s[1].start; t = top[s].astype(np.float32); hit = t > 0; raw = np.maximum(t - 10, 0) / 10; hs = house[s]
        if not hit.any(): continue
        h = raw[tuple(ndimage.distance_transform_edt(~hit, return_distances=False, return_indices=True))]; h = np.where(hs, 0, ndimage.median_filter(h, 3)); raw = np.where(hs, 0, raw); p = at[k]; c, kind, size = a['cell'].reshape(64, 64), a['t_kind'].copy(), a['t_size']
        u = ((p - (q, r)) / 4).astype(int).clip(0, 63); wood = c[u[:, 1], u[:, 0]] == WOOD; own = famous(p[:, 0] + I0 * T, p[:, 1] + J0 * T) & (a.get('t_high', np.zeros(len(p))) > 0); cells = np.floor(p).astype(int)[:, None] + disk[None]; far = np.hypot(*(cells + .5 - p[:, None]).transpose(2, 0, 1)); yy, xx = (cells[..., 1] - y0).clip(0, h.shape[0] - 1), (cells[..., 0] - x0).clip(0, h.shape[1] - 1)
        near = tree.query(cells + .5)[1] == base[n] + np.arange(len(p))[:, None]; v = np.where((far < np.where(wood, 2.6, 3.2)[:, None]) & near & (h[yy, xx] > 2), h[yy, xx], np.nan); few = (~np.isnan(v)).sum(1) < 4; v[few] = 0; high = np.nanpercentile(v, 88, axis=1) * 1.02      # the list is up to 3 m off, so a wide look, at the leaves nearest to this trunk only
        slim = np.sort(np.where((far < 3.9) & near, raw[yy, xx], 0), 1)[:, -3]; palm = (kind == FAN) | (kind == DATE); high[palm] = slim[palm]      # palms are slim: the third highest point
        as_ = np.where(kind == OLIVE, EVER, kind); grown = np.minimum(TOP[as_], STEM[as_, 0] + STEM[as_, 1] * size); high = np.where(wood, np.minimum(high, 55), np.minimum(high, np.minimum(2.4 * grown + 1, 1.35 * TOP[as_]))); high[high < 2.5] = 0
        leaf = np.argwhere(h > 2) + .5; dist, who = tree.query(leaf[:, ::-1] + (x0, y0), distance_upper_bound=9); mine = (who >= base[n]) & (who < base[n + 1]); leaf, who = leaf[mine].astype(int), who[mine] - base[n]; mine = h[leaf[:, 0], leaf[:, 1]] > .4 * high[who]; wide = np.sqrt(np.bincount(who[mine], minlength=len(p)) / np.pi); wide = np.clip(wide, .14 * high, np.minimum(9, 2.2 + .3 * high))
        dice = np.abs(np.sin(np.floor((p[:, 0] + I0 * T) / 30) * 12.9898 + np.floor((p[:, 1] + J0 * T) / 30) * 78.233) * 43758.5453 % 1 * .7 + np.abs(np.sin(p[:, 0] * 7.1 + p[:, 1] * 3.3) * 951.13) % 1 * .3); new = np.where(high > 20, np.choose((dice * 5).astype(int).clip(0, 4), [GUM, np.where(high > HIGH[CYPRESS], GUM, CYPRESS), GUM, np.where(high > HIGH[PINE], GUM, PINE), GUM]), np.where(high > 9, np.choose((dice * 4).astype(int).clip(0, 3), [GUM, CYPRESS, PINE, CYPRESS]), np.choose((dice * 3).astype(int).clip(0, 2), [EVER, OLIVE, EVER]))); odd = wood & ~own & (high > 0) & ((high < LOW[kind]) | (high > HIGH[kind])); kind[odd] = new[odd]; big = ~wood & ~own & (kind == OLIVE) & (high > 8.5); kind[big] = EVER      # a small round tree of that height is another one: its trunk would be a barrel
        old = [a[f].astype(int) if f in a else np.zeros(len(p), int) for f in ('t_high', 't_wide')]; a = dict(a); a['t_kind'] = kind.astype(np.uint8); a['t_high'] = np.where(own, old[0], (high * 10).round()).astype(np.uint16); a['t_wide'] = np.where(own, old[1], np.where(high > 0, wide * 10, 0).round().clip(0, 255)).astype(np.uint8); pack(f'{OUT}/tiles/{k[0]}_{k[1]}.bin', m, a)
        tally = [x + int(y) for x, y in zip(tally, (len(p), (high > 0).sum(), (wood & (high > 0)).sum(), odd.sum(), own.sum()))]
    print('trees', tally[0], 'measured', tally[1], 'of them in woods', tally[2], 'other kind', tally[3], 'in famous parks', tally[4])
def groves(top, edge):
    """dense(x, z): over three quarters of the ground within 14 m lie under leaves."""
    e = np.array(edge); x0, z0 = np.floor(e.min(0)).astype(int) - 20; x1, z1 = np.ceil(e.max(0)).astype(int) + 20; t = top[z0 - int(J0 * T):z1 - int(J0 * T), x0 - int(I0 * T):x1 - int(I0 * T)]; mean = lambda v: ndimage.uniform_filter(v.astype(np.float32), 28); g = mean(t >= 40) > .75 * np.maximum(mean(t > 0), .02)
    lab, n = ndimage.label(g); g = np.isin(lab, np.flatnonzero(np.bincount(lab.ravel()) > 700)[1:])
    return lambda x, z: g[np.clip(np.floor(z - z0).astype(int), 0, g.shape[0] - 1), np.clip(np.floor(x - x0).astype(int), 0, g.shape[1] - 1)]
@functools.cache
def masts():
    """Sports grounds, and the masts of the map: floodlights look like slim trees from the air."""
    from s1_read import osm; n, _, a = osm(); return shapely.STRtree([g for _, g, t in a if t.get('leisure') == 'pitch']), cKDTree([project(x, z) for x, z, t in n if t.get('man_made') in ('mast', 'flagpole') or t.get('tower:type') == 'lighting'])
def strip(edge):
    """verge(x, z): the soil between a park and the pavement, up to 6 m from its outline; not beside houses."""
    g = shapely.Polygon(edge).buffer(6); shapely.prepare(g); r = roofs(edge); x0, z0 = np.floor(np.array(edge).min(0)).astype(int) - 12
    return lambda x, z: shapely.contains_xy(g, x, z) & ~r[np.clip(np.floor(z - z0).astype(int), 0, r.shape[0] - 1), np.clip(np.floor(x - x0).astype(int), 0, r.shape[1] - 1)]
TOPS = {}
def survey(name):
    """The crowns of one park; None: a real wood, or outside the survey; it stays as it is."""
    if not TOPS: TOPS['top'] = np.load(os.path.join(RAW, 'heights.npz'))['top']
    p = parks()[name]
    if 'only' in p: return np.zeros((0, 4))
    if 'town' not in p: return crowns(TOPS, p['edge'])
    g = shapely.Polygon(p['edge']); x0, z0, x1, z1 = (int(v) for v in np.array(g.bounds) - np.tile((I0 * T, J0 * T), 2)); t = TOPS['top']
    if min(x0, z0) < 20 or x1 + 20 > t.shape[1] or z1 + 20 > t.shape[0] or (t[z0:z1, x0:x1] > 0).mean() < .2: return None      # not flown over
    C = crowns(TOPS, p['edge'], roofs(p['edge'])).reshape(-1, 4); q, poles = masts(); slim = (C[:, 2] > 11) & (C[:, 3] < .135 * C[:, 2]); near = np.zeros(len(C), bool); near[q.query(shapely.points(C[:, :2]), 'dwithin', 30)[0]] = True; C = C[~(slim & near) & (poles.query(C[:, :2])[0] > 3)] if len(C) else C
    return None if name != 'Panhandle' and g.area > 5000 and (C[:, 3] ** 2 * np.pi).sum() > .65 * g.area else C
def main(names):
    gone(); names, every = names or list(parks()), not names; known(); masts(); H = np.load(os.path.join(RAW, 'heights.npz'))['top']
    with Pool(6) as pool: found = dict(zip(names, pool.imap(survey, names)))
    print('left as they are:', [n for n in names if found[n] is None]); names = [n for n in names if found[n] is not None]
    for name in names:
        p = parks()[name]; C = found[name]; town = 'town' in p; seen = 0; rng = np.random.default_rng(7); kinds = []; wide = list(shapely.Polygon(p['edge']).buffer(2.5, join_style='mitre').exterior.coords)[:-1] if town else p['edge']; dense = groves(H, p['edge']) if p.get('wood') else None; verge = strip(p['edge']) if town and not p['hard'] else None
        for x, z, h, r in C:
            k = next((k for a, b, d, k in p['here'] if np.hypot(x - a, z - b) < d), None); grove = int(np.floor(x / 34) * 7 + np.floor(z / 34) * 13)      # neighbours are often of a kind
            l = p['tall'] if h >= 13 else p['mid'] if h >= 7 else p['low']; kinds.append(l[(grove if rng.random() < .6 else rng.integers(99)) % len(l)] if k is None else k)
        plant = np.array(p.get('plant', [])).reshape(-1, 5); far = np.array([not len(plant) or (np.hypot(plant[:, 0] - x, plant[:, 1] - z) > np.where(plant[:, 2] > 15, 6, 3)).all() for x, z, *_ in C], bool) & (~shapely.contains_xy(shapely.Polygon(p['play'][0]).buffer(1), C[:, :2]) if 'play' in p else True)
        C = np.r_[C[far], plant[:, :4]]; kinds = np.r_[np.array(kinds)[far], plant[:, 4]].astype(int); sure = np.arange(len(C)) >= far.sum()
        for i, j in tiles(list(shapely.Polygon(wide).buffer(4).exterior.coords)):
            f = f'{OUT}/tiles/{i}_{j}.bin'; m, a = unpack(f); a = dict(t_pos=np.zeros(0, np.int16), t_kind=np.zeros(0, np.uint8), t_size=np.zeros(0, np.uint8)) | dict(a); o = np.array((i * T, j * T)); 'raised' in p and raised(m, a, i, j, p['edge'], p['raised']); 'paved' in p and raised(m, a, i, j, p['edge'], None, p['paved']); room = lawn(m, a, i, j, wide, p.get('play'), dense=dense, verge=verge); 'only' in p or huts(a, i, j, p['edge']); g = Image.new('1', (1024, 1024)); ImageDraw.Draw(g).polygon([tuple((np.array(q) - o) * 4) for q in p['edge']], fill=1); g = np.asarray(g)
            old = a['t_pos'].reshape(-1, 2); q = np.clip(old.astype(int) * 4 // 50, 0, 1023); keep = ~g[q[:, 1], q[:, 0]]
            if town: keep |= known().query(old / 50 + o)[0] < .6
            hi = a.get('t_high', np.zeros(len(old), np.uint16))[keep]; wi = a.get('t_wide', np.zeros(len(old), np.uint8))[keep]
            n = (C[:, 0] >= o[0]) & (C[:, 0] < o[0] + T) & (C[:, 1] >= o[1]) & (C[:, 1] < o[1] + T); at = C[n, :2] - o; ok = np.ones(len(at), bool)
            if town and keep.any(): ok = cKDTree(old[keep] / 50).query(at)[0] > np.clip(.7 * C[n, 3], 2.5, 4.5)      # that tree is known, and stands there already
            for k, (x, z) in enumerate(at):       # a trunk stands beside the path its crown hangs over
                w = 14; u, v = int(x * 4), int(z * 4); s = np.s_[max(v - w, 0):v + w + 1, max(u - w, 0):u + w + 1]; y, xx = np.nonzero(room[s] > .7)
                if room[min(v, 1023), min(u, 1023)] > .7 or sure[n][k] and ('only' in p or shapely.contains_xy(shapely.Polygon(p['play'][1]) if 'play' in p else shapely.Polygon(), x + o[0], z + o[1])): continue
                if not len(y) or town and C[n, 2][k] < 4.5: ok[k] = False; continue      # low and not on green: a slide, a fence
                y, xx = y + max(v - w, 0), xx + max(u - w, 0); b = np.argmin((y - v) ** 2 + (xx - u) ** 2); at[k] = (xx[b] + .5) / 4, (y[b] + .5) / 4
            at, h, r, k = at[ok], C[n, 2][ok], C[n, 3][ok], kinds[n][ok]; size = np.array([np.clip((u - GROW[v][0]) / GROW[v][1], 4, 44) for u, v in zip(h, k)]); seen += len(at)
            a |= dict(t_pos=np.concatenate([old[keep], np.round(at * 50).astype(np.int16)]).ravel(), t_kind=np.concatenate([a['t_kind'][keep], k]).astype(np.uint8), t_size=np.concatenate([a['t_size'][keep], size.round()]).astype(np.uint8), t_high=np.concatenate([hi, (h * 10).round()]).astype(np.uint16), t_wide=np.concatenate([wi, (r * 10).round().clip(0, 255)]).astype(np.uint8))
            pack(f, m, a); town or print(name, i, j, 'trees before', len(old), 'taken', int((~keep).sum()), 'now', len(a['t_kind']))
        print(name, seen, 'trees of', len(C), 'crowns; tallest', C[:, 2].max(initial=0).round(1), 'widest', C[:, 3].max(initial=0).round(1), flush=True)
    beds([shapely.Polygon(parks()[n]['edge']).buffer(6 if 'town' in parks()[n] else .01).exterior.coords for n in names])
    if every: bare(H); sizes(H); floor(H)
if __name__ == '__main__': main(sys.argv[1:])
