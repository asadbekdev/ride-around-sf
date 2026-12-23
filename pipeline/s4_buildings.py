"""Stage 4: every building: footprint, height, age, kind, and what each of its walls looks onto.
Heights (docs/heights.md): the laser surveys of 2025 and 2023 (x_heights.py) where they saw a roof; for what was built since, the map; else the survey of 2010; else a guess."""
import collections, re
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import Polygon, Point
from common import *
from s1_read import osm, dem, H_at
import s2_streets as S
from s3_ground import PAVED
HIGH = [(3279.5, -2510, 204), (3291, -2511.5, 204), (3261.5, -2507, 204), (3250, -2505.5, 204), (3271, -2504.5, 196), (3270, -2512.5, 196), (3271, -2508.5, 196), (3272, -2501.5, 162), (3269.5, -2516, 162)]      # 345 California Street: the map gives every part the height of the tower's shoulder
# Buildings whose yard or sheds pulled the middle height down, or which trees hid: latitude, longitude, metres over the middle of the ground around it, floors. The height is the survey's in the six metres behind the street wall (docs/heights.md).
LOW = [ # the floors were counted on an open picture (pipeline/seen)
    (37.795415, -122.424233, 11.6, 4), (37.795457, -122.427830, 16, 5), (37.795514, -122.427652, 16, 5), (37.796338, -122.421110, 12.4, 4), (37.758072, -122.418667, 8.2, 2),
    (37.750196, -122.420768, 7.4, 2), (37.764660, -122.423093, 7.4, 2), (37.781640, -122.394534, 7.4, 2), (37.780782, -122.403163, 6.5, 2), (37.777617, -122.407214, 6.3, 2),
    (37.774289, -122.411409, 7.2, 2), (37.778739, -122.408868, 5.8, 2), (37.777373, -122.410596, 6, 2), (37.775806, -122.412585, 6.3, 2), (37.781884, -122.398663, 6, 2),
    (37.779007, -122.402506, 6.4, 2), (37.777810, -122.403812, 6.2, 2), (37.777762, -122.403999, 6.4, 2),
    # both tax rolls say these floors, and the survey behind the street wall agrees
    (37.772347, -122.416792, 6, 2), (37.769871, -122.449734, 11.9, 3), (37.763809, -122.464719, 10.9, 3), (37.774240, -122.412673, 7.7, 2), (37.765987, -122.417201, 10.3, 3),
    (37.780002, -122.426409, 9.3, 3), (37.755760, -122.425901, 9.6, 3), (37.791541, -122.400207, 38, 11), (37.756306, -122.415260, 7.6, 2), (37.768874, -122.429453, 10.9, 3),
    (37.794694, -122.437644, 10.8, 4), (37.751547, -122.440009, 11.7, 4), (37.757183, -122.451303, 10.1, 3), (37.761819, -122.393269, 9.5, 3), (37.750166, -122.411015, 6.7, 2),
    (37.744636, -122.470657, 8.2, 3), (37.744420, -122.425084, 9.5, 3), (37.742934, -122.429488, 7.1, 2), (37.800259, -122.436460, 8.2, 2), (37.804078, -122.446565, 9.2, 3),
    (37.726924, -122.427448, 6.8, 3), (37.721810, -122.428016, 8.8, 3), (37.762486, -122.507445, 6.9, 2), (37.715177, -122.459876, 7.5, 2), (37.779816, -122.405345, 7.2, 2),
    (37.776130, -122.413117, 6.6, 2), (37.762189, -122.406905, 6.9, 2)]
KINDS = ['victorian','stucco','box','modern_res','old_office','tower','shop','industrial','civic','shed','roof']
TRADES = ['', 'cafe', 'restaurant', 'bar', 'grocery', 'clothes', 'beauty', 'laundry', 'bakery', 'bank', 'books', 'general', 'pharmacy', 'hotel', 'bike', 'flowers']
def trade(t):
    a, s = t.get('amenity'), t.get('shop')
    if a in ('cafe', 'ice_cream'): return 1
    if a in ('restaurant', 'fast_food'): return 2
    if a in ('bar', 'pub', 'nightclub'): return 3
    if a == 'bank': return 9
    if a == 'pharmacy': return 12
    if t.get('tourism') in ('hotel', 'hostel'): return 13
    if not s or s == 'vacant': return 0
    return {'convenience':4,'supermarket':4,'greengrocer':4,'alcohol':4,'deli':4,'clothes':5,'shoes':5,'jewelry':5,'boutique':5,'hairdresser':6,'beauty':6,'massage':6,'cosmetics':6,'tattoo':6,'laundry':7,'dry_cleaning':7,'bakery':8,'pastry':8,'books':10,'stationery':10,'chemist':12,'bicycle':14,'florist':15}.get(s, 11)
def fnum(s, d=0.):
    m = re.search(r'-?\d+(\.\d+)?', str(s or '')); return float(m.group()) if m else d

def road_cells():
    """The road surface cut into small squares, so that asking about one spot does not look at the whole city."""
    out = []
    def cut(g, x0, z0, x1, z1):
        if g.is_empty: return
        if x1 - x0 <= 130: out.extend(p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon'); return
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
        for a, b, c, d in ((x0, z0, xm, zm), (xm, z0, x1, zm), (x0, zm, xm, z1), (xm, zm, x1, z1)): cut(shapely.clip_by_rect(g, a, b, c, d), a, b, c, d)
    cut(S.road(), -8192, -8192, 8192, 8192); return out

def air():
    """The laser surveys as grids (x_heights.py)."""
    with np.load(os.path.join(RAW, 'heights.npz')) as f: return f['top'], f['flag'], f['ground'].astype(np.float32) / 100
def look(G, grids, guess, give):
    """What the surveys saw within each outline, 70 cm in from its walls. n: cells of a square metre; hit: share of them that was hit; of these bare: share of open ground, leaf: of leaves, soft: where a pulse came back more than once (leaves, edges), new: seen by the newer survey, marked: called a building by it;
    y, lo, hi, crest: the roof's height above the sea, middle, lower and upper quarter, 92nd of a hundred; flat: the largest share of it within 1.5 m of height, plate: the highest level that holds a sixth of it, above: share at that level or higher; near: share as high as guess, give or take; floor: how high the ground lies there, by the survey."""
    top, flag, ground = grids; NZ, NX = top.shape; out = {k: np.zeros(len(G)) for k in ('n', 'hit', 'bare', 'leaf', 'soft', 'new', 'marked', 'flat', 'above', 'near')} | {k: np.full(len(G), np.nan) for k in ('y', 'lo', 'hi', 'crest', 'plate', 'floor')}
    G = np.array(G, object); s = shapely.buffer(G, -.7, quad_segs=1); s = np.where(shapely.area(s) > 6, s, G); shapely.prepare(s); b = np.nan_to_num(shapely.bounds(s) - np.array([I0 * T, J0 * T] * 2))
    x0, z0 = np.maximum(np.floor(b[:, 0]), 1).astype(int) - 1, np.maximum(np.floor(b[:, 1]), 1).astype(int) - 1; w, h = np.maximum(np.minimum(np.ceil(b[:, 2]) + 1, NX).astype(int) - x0, 0), np.maximum(np.minimum(np.ceil(b[:, 3]) + 1, NZ).astype(int) - z0, 0)      # with a rim of one cell that is never inside
    for part in np.split(np.arange(len(G)), np.flatnonzero(np.diff(np.cumsum(w * h) // 3_000_000)) + 1):      # three million cells at a time
        n = w[part] * h[part]; at = np.repeat(np.arange(len(part)), n); k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); i = part[at]; x, z = x0[i] + k % w[i], z0[i] + k // w[i]; inn = shapely.contains_xy(s[i], x + .5 + I0 * T, z + .5 + J0 * T); v = np.where(inn, top[z, x], 0).astype(np.int32); f = flag[z, x]; wood = (f & 8) > 0
        count = lambda q: np.bincount(at[q], minlength=len(part)); cells, hit = count(inn), count(v > 0); some = np.maximum(hit, 1); out['n'][part] = cells; out['hit'][part] = hit / np.maximum(cells, 1)
        for key, q in (('bare', v == 1), ('leaf', wood & (v > 1)), ('soft', (f & 1) > 0), ('new', (f & 4) > 0), ('marked', (f & 2) > 0)): out[key][part] = count(q & (v > 0)) / some
        gx, gz = np.minimum((x + .5) / 4, ground.shape[1] - 1).astype(int), np.minimum((z + .5) / 4, ground.shape[0] - 1).astype(int); out['floor'][part] = np.bincount(at, np.where(inn, ground[gz, gx], 0), len(part)) / np.maximum(cells, 1)
        v[wood & (v > 1)] = 0; r = np.flatnonzero(v > 1)
        if not len(r): continue
        most = v[r].copy()      # on a tower the highest of the nine cells around: half the hits are on the walls below the roof
        for a in (-1, 0, 1):
            for e in (-1, 0, 1): most = np.maximum(most, v[np.clip(r + a * w[i[r]] + e, 0, len(v) - 1)])
        d = np.where(most > 210, most, v[r]); gx, gz = (x[r] + .5) / 4, (z[r] + .5) / 4; ax, az = gx.astype(int), gz.astype(int); bx, bz = np.minimum(ax + 1, ground.shape[1] - 1), np.minimum(az + 1, ground.shape[0] - 1); ux, uz = gx - ax, gz - az
        y = (ground[az, ax] * (1 - ux) + ground[az, bx] * ux) * (1 - uz) + (ground[bz, ax] * (1 - ux) + ground[bz, bx] * ux) * uz + (d - 10) / 10; o = np.lexsort((y, at[r])); y = y[o]; w_ = at[r][o]; c = np.bincount(at[r], minlength=len(part)); first = np.cumsum(c) - c; has = c > 2
        for key, p in (('y', .5), ('lo', .25), ('hi', .75), ('crest', .92)): out[key][part[has]] = y[(first + (c - 1) * p).astype(int)[has]]
        key = w_ * 1e4 + y; up = np.searchsorted(key, key + 1.5, 'right'); j = np.arange(len(y)); s_ = (up - j) / c[w_]; f_ = np.zeros(len(part)); np.maximum.at(f_, w_, s_); out['flat'][part] = f_; high = s_ > .16; q = np.full(len(part), -1); np.maximum.at(q, w_[high], j[high]); q_ = q >= 0; out['plate'][part[q_]] = y[((q + up[q]) // 2)[q_]]; out['above'][part[q_]] = ((first + c - q) / np.maximum(c, 1))[q_]
        np.add.at(out['near'], part[w_], (np.abs(y - guess[part][w_]) < give[part][w_]) / c[w_])
    return out
FLOWN = {0: 1164266280, 1: 1427000000}      # the first number the map gave to an outline after each survey: April 2023, September 2025
DOWNTOWN = Polygon([project(*p) for p in ((-122.4075, 37.7990), (-122.3930, 37.7990), (-122.3870, 37.7900), (-122.3865, 37.7780), (-122.3840, 37.7690), (-122.3840, 37.7580), (-122.3960, 37.7580), (-122.3990, 37.7715), (-122.4030, 37.7760), (-122.4090, 37.7850))])
polys = lambda g, least=6: sorted((p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > least), key=lambda p: -p.area)
stout = lambda g: polys(g.buffer(-.5, join_style='mitre').buffer(.5, join_style='mitre'), 12)      # without slivers
def tax():
    """The tax roll of 2023 and the same brought up to date: what the newest roll leaves blank stays."""
    a, b = ({}, {})
    for d, f in ((a, 'assessor.json.gz'), (b, 'heights_roll.json.gz')):
        for r in json.load(gzip.open(os.path.join(RAW, f))): d.setdefault(r['parcel_number'], r)
    return a, a | {k: a.get(k, {}) | {q: v for q, v in r.items() if v and v not in ('0', '0.0')} for k, r in b.items()}
def kind_of(t, a, zone, h, y, area, luck):
    use = a.get('use_code', ''); b = t.get('building', 'yes'); res = use in ('SRES', 'MRES') or b in ('house', 'apartments', 'residential', 'terrace', 'detached')
    if b in ('roof', 'carport'): return 10
    if h <= 16 and (area < 28 or b in ('shed', 'garage', 'garages') or h < 3.3 and area < 70): return 9
    if b in ('church', 'cathedral', 'school', 'university', 'college', 'hospital', 'civic', 'public', 'government', 'museum', 'chapel', 'temple', 'synagogue') or use == 'GOVT': return 8
    if b in ('industrial', 'warehouse') or use == 'IND' or zone.startswith(('PDR', 'M-')) and not res: return 7
    if h > 38: return 4 if 0 < y < 1942 else 5
    if res or use == 'MISC' or not use and h < 16: return 0 if 0 < y <= 1914 else 1 if y and y <= 1946 else 2 if y and y <= 1979 else 3 if y else (1 if luck() < .6 else 0)
    if h > 15 and 0 < y < 1942: return 4
    return 6
def towers(g, ks, part):
    """An outline whose parts cover only some of it: the podium is what the parts leave over, higher parts are cut out of lower ones. -> pieces of the podium, [(piece, tags)]"""
    got, up = [], Polygon(); top = lambda t: fnum(t.get('height')) or fnum(t.get('building:levels')) * 3.3
    for k in sorted(ks, key=lambda k: -top(part[k][1])):
        p, t = part[k]
        if t['building:part'] in ('roof', 'canopy', 'carport', 'porch', 'balcony', 'steps', 'column', 'columns', 'arch', 'corridor') or top(t) and top(t) < (fnum(t.get('min_height')) or fnum(t.get('building:min_level')) * 3.3) + 2.5: continue
        new = stout(p.intersection(g.buffer(1)).difference(up.buffer(.05)))
        got += [(q, {a: b for a, b in t.items() if a not in ('min_height', 'building:min_level')}) for q in new]; up = shapely.unary_union([up, *new])
    return (stout(g.difference(up.buffer(.05))) if got else [g]), got
def height(t, area, h0, lv, s, born, kept, fin, tall):
    """Metres over the middle of the ground around it, and where that comes from. h0 is what the map or the survey of 2010 say, s what the laser surveys saw, fin (storeys, day) what the city signed off,
    tall the height of its highest other part, None for a house in one piece."""
    tag = fnum(t.get('height')); y, crest, plate = s['y'], s['crest'], s['plate']; top = plate if plate == plate and plate > y else y; new = s['new'] > .5; year = '2025' if new else '2023'; lv = max(lv, fin[0]) if fin else lv; said = tag or (lv * 3.3 + 1 if lv else 0); since = born > FLOWN[int(new)] or fnum(t.get('start_date')) >= (2026 if new else 2024) or t.get('building') == 'construction'
    if kept: return h0, 'landmark'
    if fin and fin[1] > ('2025-09' if new else '2023-04') and not top > .7 * fin[0] * 3.2: return max(fin[0] * 3.2 + 1, h0), 'permit'      # signed off after the flight
    if s['n'] < 4 or s['hit'] < .2: return h0, 'unseen'
    if s['bare'] > .7 and (s['floor'] > 2.6 or t.get('building') == 'parking'): return s['floor'], year      # a flat roof, or a parking deck, that was taken for ground
    if not y == y and s['bare'] < .5: return h0, 'trees'
    if s['bare'] > .7 or not y == y or crest < 1.8 and s['bare'] > .3: return (said or h0, 'since') if since else (h0, 'unseen') if tall is not None or t.get('building') in ('roof', 'carport') else (0, 'gone')
    if since and said and top < .7 * said: return said, 'since'
    if abs(y - h0) < 1: return h0, 'same'
    if tall is None and not lv * 3 > .6 * top and (area < 60 and y > h0 + 3 or top > 12 and top > 1.8 * h0 and (area < 150 or area < 1200 and s['near'] > .15 and s['lo'] < h0 + 4) or not new and area < 250 and top > h0 + 5 and s['soft'] > .5): return h0, 'trees'      # a hut under trees, a house under a bridge
    whole = s['near'] < .1 and (s['flat'] > .5 or tall and s['flat'] > .3) and (s['lo'] > .6 * y or area > 500) and (area > 120 or y < 30)      # nothing at the height it had, but most of a roof elsewhere
    if whole: pass
    elif top > 30 and top > 2 * h0 and not lv * 3 > .6 * top and (area < 300 or tall and tall > .7 * top) or tall and tag and tall > .7 * top > .9 * h0: return h0, 'beside'      # the tower next to it leans in, or the map tells the parts apart
    if s['hi'] - s['lo'] < max(2.5, .12 * y) or s['flat'] > .5:      # one roof
        if not new and y > h0 + 2 and s['soft'] > .55 and h0 < 20 and s['flat'] < .35 and not lv * 3.2 > h0 + 3: return h0, 'trees'
        return y, year
    # steps, a tower on a podium, or a tower of which mostly the walls were hit: the height it had stays if there is a roof at that height and none above it
    if s['leaf'] > .5 or not new and y > h0 + 2 and s['soft'] > .55 and h0 < 20 and s['flat'] < .3 and not lv * 3.2 > h0 + 3: return h0, 'trees'
    if s['near'] > .1 and not top > h0 + max(3, .1 * h0) or .85 * crest < h0 < 1.12 * crest and h0 > 20: return h0, 'steps'
    return (top if s['above'] > .3 or top < 1.3 * y else y), year

def make():
    nodes, _, areas = osm(); land = S.land(); shapely.prepare(land); H = dem()
    full = [(g, {**t, 'sunk': 1} if t.get('location') == 'underground' or t.get('building') == 'train_station' and str(t.get('layer', '')).startswith('-') else t) for _, g, t in areas if t.get('building', 'no') != 'no' and g.area > 7]; part = [(g, t) for _, g, t in areas if 'building:part' in t and t['building:part'] != 'no' and g.area > 2]
    born = [i for i, g, t in areas if t.get('building', 'no') != 'no' and g.area > 7]
    ft = STRtree([g for g, _ in full]); area = collections.Counter(); inside = collections.defaultdict(list)
    pc = [g.representative_point() for g, _ in part]
    for k, i in zip(*ft.query(pc, 'within')): inside[i].append(k); area[i] += part[k][0].area
    B = []
    dress = lambda i, t: {**{a: b for a, b in full[i][1].items() if a in ('name', 'building', 'sunk')}, **t}
    for i, (g, t) in enumerate(full):
        if inside[i] and area[i] > g.area * .6:
            for k in inside[i]: B.append((part[k][0], dress(i, part[k][1]), i, True))
        else: B.append((g, t, i, False))
    B = [b for b in B if land.contains(b[0].representative_point())]; first = len(B); was = [b[0] for b in B]; print('buildings', first, flush=True); print('towers in parts', sum(1 for v in inside.values() if v))
    # parts that cover less than that: the podium is cut back by them and keeps the number; the towers, and all that is added from here on, come after everything else
    split = 0
    for n in range(first):
        g, t, i, p = B[n]
        if p or not inside[i]: continue
        podium, up = towers(g, inside[i], part)
        if not up: continue
        split += 1; B[n] = (podium[0] if podium else g, {**t, 'none': not podium}, i, True); B += [(q, t, i, True) for q in podium[1:]] + [(q, dress(i, s), i, True) for q, s in up]
    geo = [b[0] for b in B]; cen = [(was[n] if n < first else g).representative_point() for n, g in enumerate(geo)]; print('podiums with towers', split, 'pieces', len(B) - first)
    # the survey of 2010
    fp = []
    for r in json.load(gzip.open(os.path.join(RAW, 'footprints.json.gz'))):
        if not r.get('shape'): continue
        for ring in r['shape']['coordinates']:
            x, z = project(*np.array(ring[0]).T[:2]); fp.append((shapely.make_valid(Polygon(np.stack([x, z], 1))), fnum(r.get('hgt_median_m')), fnum(r.get('hgt_maxcm')) / 100))
    sv = np.zeros(len(B)); q = STRtree([f[0] for f in fp]).query(cen, 'within')
    for i, k in zip(*q): sv[i] = max(sv[i], fp[k][1])
    # who owns it: year, use, storeys
    par = S.parcels(); lot = {}; ass23, ass = tax()
    for i, k in zip(*STRtree([p for _, p, _ in par]).query(cen, 'within')): lot[i] = k
    out = []; rng = np.random.default_rng(7); square = [g for _, g, t in areas if t.get('name') in PAVED and not t.get('building')]
    # shops: points of the map go to the nearest house; outlines that are a house or lie inside one
    shops = [(project(x, z), trade(t), t.get('name', '')) for x, z, t in nodes if trade(t)]; tree = STRtree(geo); near = tree.query_nearest([Point(*p) for p, _, _ in shops], max_distance=9, all_matches=False); tr = {}
    for a, b in zip(*near): tr.setdefault(b, []).append(shops[a][1])
    halls = [(g.representative_point(), trade(t)) for _, g, t in areas if trade(t) and t.get('amenity') != 'fuel' and 'building:part' not in t]; a, b = tree.query([p for p, _ in halls], 'intersects'); print('shops', len(shops), 'and as outlines', len(set(a.tolist())))
    for a, b in zip(a, b): tr.setdefault(b, []).append(halls[a][1])
    base = np.zeros((len(B), 2)); simple = [shapely.simplify(g, .12) for g in geo]
    for i, g in enumerate(simple): c = np.asarray(g.exterior.coords); y = H_at(H, c[:, 0], c[:, 1]); base[i] = y.min(), y.max()
    # what stood here before the surveys were read
    h0 = np.zeros(len(B))
    for i, (g, t, _, _) in enumerate(B):
        l = fnum(t.get('building:levels')) or fnum(ass23.get(par[lot[i]][0], {}).get('number_of_stories') if i in lot else 0); l = 0 if l > 70 else l; v = fnum(t.get('height'))
        h0[i] = min(max(v if v > 0 else sv[i] if sv[i] > 2.2 else l * 3.3 + 1 if l else 7.5 if (was[i] if i < first else g).area > 40 else 3, 2.4), 330)
    # a part is measured where no higher part stands on it
    mid = base.mean(1); bare = list(geo); kin = collections.defaultdict(list)
    for i, b in enumerate(B):
        if b[3]: kin[b[2]].append(i)
    for ks in kin.values():
        for i in ks:
            on = [geo[k] for k in ks if h0[k] > h0[i] + 2 and geo[k].intersects(geo[i])]
            if on: left = polys(geo[i].difference(shapely.unary_union(on).buffer(.3)), 12); bare[i] = shapely.MultiPolygon(left) if left else Polygon()
    seen = look(bare, air(), mid + h0, np.clip(h0 * .05, 2.5, 7)); seen = {k: v - mid if k in ('y', 'lo', 'hi', 'crest', 'plate', 'floor') else v for k, v in seen.items()}; print('joined', flush=True)
    mine = [q for n in ('landmarks', 'bridges') for q in json.load(open(os.path.join(ROOT, 'src', 'features', n, 'taken.json')))]; cx = shapely.get_coordinates(cen); kept = np.zeros(len(B), bool)
    for q in mine: kept |= np.hypot(cx[:, 0] - q['x'], cx[:, 1] - q['z']) < q['r']
    fin = {}; done = [(fnum(r.get('number_of_proposed_stories')), r['completed_date'][:10], Point(*project(*r['location']['coordinates']))) for r in json.load(gzip.open(os.path.join(RAW, 'heights_finished.json.gz'))) if r.get('location')]
    for a, b in zip(*tree.query_nearest([p for *_, p in done], max_distance=15, all_matches=False)):      # the city's point may lie beside the outline: that counts where the survey saw an empty site
        if done[a][0] > 2 and geo[b].area > 60 and (done[a][2].distance(geo[b]) < 4 or done[a][0] > 3 and geo[b].area > 300 and seen['hit'][b] > .2 and not seen['hi'][b] > 4): fin[b] = max(fin.get(b, (0, '')), done[a][:2])
    low = {i: LOW[k][2:] for k, i in zip(*tree.query([Point(*project(q[1], q[0])) for q in LOW], 'within')) if not B[i][3]}; print('heights by place', len(low), 'of', len(LOW))
    stat = collections.Counter(); town = shapely.contains_xy(DOWNTOWN, cx[:, 0], cx[:, 1])
    for i, (g, t, own, ispart) in enumerate(B):
        k = lot.get(i); blk = par[k][0] if k is not None else ''; zone = par[k][2] if k is not None else ''; a = ass.get(blk, {}); luck = lambda: np.random.default_rng(i).random()
        lv = fnum(t.get('building:levels')) or fnum(a.get('number_of_stories')); lv = 0 if lv > 70 else lv
        mn = fnum(t.get('min_height')) or fnum(t.get('building:min_level')) * 3.3; built = lambda a: (lambda y: y if 1850 < y < 2027 else 0)(int(fnum(a.get('year_property_built')))); y = built(a)
        # the same dice for the same house as before the surveys were read, so that nothing changes its looks without a reason
        a0 = ass23.get(blk, {}); g0 = was[i] if i < first else g
        if i < first: dice = []; k0 = kind_of(t, a0, zone, h0[i], built(a0), g0.area, lambda: dice.append(rng.random()) or dice[0]); luck = (lambda: dice[0]) if dice else luck
        high = ispart and abs(h0[i] - 84.7) < .5; h, src = (h0[i], 'landmark') if high else height(t, g.area, h0[i], lv, {k: v[i] for k, v in seen.items()}, born[own], kept[i], fin.get(i), max((h0[k] for k in kin[own] if k != i), default=0) if ispart else None)
        if i in low: (h, lv), src = low[i], 'front'
        stat[src] += 1; h = min(max(h, 2.4), 330)
        if h > max(1.5 * h0[i], h0[i] + 6) and 0 < y < 2008 and sv[i] > 2.2 and not ispart and not lv * 3 > .6 * h: y = 2015      # the roll still tells of the house that stood here before
        if lv and not 2.4 < h / lv < 6.5 and src in ('2025', '2023'): lv = round(h / 3.4)
        kind = kind_of(t, a, zone, h, y, g0.area, luck)
        if kind in (6, 9) and g.area < 200 and any(p.contains(cen[i]) for p in square): kind = 8      # what stands on a square is public
        if town[i] and 'Transit Center' not in t.get('name', '') and (kind < 4 and (h > 14 and g.area > 300 or h > 8 and g.area > 800) or ispart and (kind < 4 or kind == 9 and h > 6) and full[own][0].area > 800): kind = 4 if 0 < y < 1942 else 5
        elif not town[i] and kind < 4 and h > 20 and g.area > 500 and (not 0 < y < 1947 or lv > 5 or h > 24): kind = 4 if 0 < y < 1942 else 5      # elsewhere only blocks of flats of seven floors, no Victorians
        if high: h = next((q[2] for q in HIGH if np.hypot(*(np.asarray(g.exterior.coords)[:-1].mean(0) - q[:2])) < 2), h)
        w = tr.get(i, []); w = max(set(w), key=w.count) if w else 0
        out.append(dict(g=simple[i], h=float(h), mn=float(mn), y=y, kind=kind, trade=w, part=ispart, own=own, gone=bool(t.get('sunk') or t.get('none')) or src == 'gone' or ispart and h > 16 and g.area < 12, lv=int(lv), units=int(fnum(a.get('number_of_units'))), name=t.get('name', ''), shape=t.get('roof:shape', ''), rh=fnum(t.get('roof:height')), colour=t.get('building:colour', ''), wall=t.get('building:material', ''), h0=float(h0[i]), src=src, lo=float(base[i, 0]), hi=float(base[i, 1])))
    print('heights from', dict(stat))
    # what lies under the street, or stands in the middle of it by a slip of the map, is kept in the list (numbers stay the same) but not built
    rc = STRtree(road_cells())
    def on_road(G): v = np.zeros(len(G)); a, b = rc.query(G, 'intersects'); np.add.at(v, a, shapely.area(shapely.intersection(np.array(G, object)[a], rc.geometries[b]))); return v
    def street(b, v):
        """A house and the street: b as it is built, and the further pieces of it. A street through a house: what is left of the ground floor stands beside it, the floors above go across."""
        b = dict(b); g = b['g']
        if b['mn'] < 3 and (v > .5 * g.area or b['h'] < 3.3 and b['part'] and (v > 100 or 'Transit Center' in b['name'])): b['gone'] = True
        elif b['mn'] >= 3 and b['h'] < b['mn'] + 2: b['h'] = b['mn'] + max(b['h'], 3.) if b['part'] else b['h']
        if b['gone'] or v < .05: return b, []
        if b['mn'] >= 3: b['mn'] = max(b['mn'], min(5., b['h'] - 2.5)); return b, []
        way = shapely.unary_union(rc.geometries[rc.query(g, 'intersects')]); rest = polys(g.difference(way.buffer(.12, join_style='mitre')).buffer(-.2, join_style='mitre').buffer(.2, join_style='mitre')); across = g.intersection(way.buffer(.12, join_style='mitre'))
        if not rest: b['gone'] = True; return b, []
        more = [{**b, 'g': shapely.simplify(p, .12), 'mn': 4.8, 'part': True, 'trade': 0} for p in polys(across)] if b['h'] > 7.4 and v > 14 and across.buffer(-1.4).area > 3 else []
        b['g'] = shapely.simplify(rest[0], .05); return b, more + [{**b, 'g': shapely.simplify(p, .05), 'part': True} for p in rest[1:] if p.area > 20]
    over = on_road([b['g'] for b in out]); more, late, cut = [], [], 0
    for i in range(len(out)):
        b = out[i]; out[i], new = street(b, over[i]); cut += len(new) > 0
        if i >= first: late += new; continue
        if B[i][0] is was[i] and over[i] < .05: continue
        sw = shapely.simplify(was[i], .12)
        # as many numbers as this house took before: pieces that are no longer there leave an empty place, new ones go to the end
        s0 = b if b['h'] == b['h0'] and b['g'].equals(sw) else {**b, 'g': sw, 'h': b['h0'], 'part': (p := B[i][3] and 'none' not in B[i][1]), 'gone': bool(B[i][1].get('sunk')) or p and b['h0'] > 16 and sw.area < 12}
        n = len(new) if s0 is b else len(street(s0, on_road([sw])[0])[1]); more += new[:n] + [{**out[i], 'gone': True}] * (n - len(new)); late += new[n:]
    podiums, out = out[first:], out[:first]; out += more + podiums + late; print('not built', sum(b['gone'] for b in out), 'cut back from the street', cut, 'pieces', len(more), 'then new', len(podiums) + len(late))
    G = [b['g'] for b in out]; none = Polygon()
    for b in out[first:]: c = np.asarray(b['g'].exterior.coords); y = H_at(H, c[:, 0], c[:, 1]); b['lo'], b['hi'] = float(y.min()), float(y.max())
    # walls: a wall touching a neighbour is blank up to that neighbour's roof; one that looks onto a street carries the front
    m, o, who = [], [], []
    for i, g in enumerate(G):
        g = shapely.geometry.polygon.orient(g, 1.0); rings = [np.asarray(r.coords) for r in [g.exterior, *g.interiors]]; out[i]['rings'] = [r[:-1] for r in rings]
        for r in rings: d = np.diff(r, axis=0); n = np.hypot(*d.T) + 1e-9; m.append((r[:-1] + r[1:]) / 2); o.append(np.stack([d[:, 1], -d[:, 0]], 1) / n[:, None]); who.append(np.full(len(d), i))
    m, o, who = map(np.concatenate, (m, o, who)); tree = STRtree([none if b['gone'] else g for g, b in zip(G, out)]); top = np.array([b['hi'] * .5 + b['lo'] * .5 + b['h'] for b in out]); cover = np.zeros(len(m)); blocked = np.zeros(len(m), bool); street = np.zeros(len(m), bool)
    pt = STRtree([p for _, p, _ in par]); rp = road_cells(); rt = STRtree(rp)
    for d in (.35, 1.0, 2.5, 5, 9, 14):
        p = shapely.points(m + o * d); a, b = tree.query(p, 'intersects'); k = who[a] != b; a, b = a[k], b[k]
        if d <= 1: np.maximum.at(cover, a, top[b])
        hit = np.zeros(len(m), bool); hit[a] = True; blocked |= hit & (d > .5)
        pub = np.ones(len(m), bool); pub[pt.query(p, 'intersects')[0]] = False
        if d >= 2.5: rd = np.zeros(len(m), bool); rd[rt.query(p, 'dwithin', 3.5)[0]] = True; street |= pub & rd & ~blocked
    at = 0
    for i, b in enumerate(out):
        n = sum(len(r) for r in b['rings']); s = slice(at, at + n); at += n; b['cover'] = np.maximum(cover[s] - b['lo'], 0); b['face'] = np.where(street[s], 1, np.where(cover[s] > 0, 2, 0)).astype(np.uint8)
    print('kinds', {KINDS[k]: v for k, v in collections.Counter(b['kind'] for b in out).items()}, 'shops', sum(b['trade'] > 0 for b in out), 'street walls', int(street.sum()), 'of', len(m)); return out
buildings = lambda: stage('buildings', make)
if __name__ == '__main__': buildings()
