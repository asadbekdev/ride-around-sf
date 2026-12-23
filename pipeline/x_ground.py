"""Everything painted on, set into or cut from the streets -> public/ground/marks.bin. Needs the cached stages in raw/stage (s1, s2, s3, s4, s5).
One record = 4 x u32. w0, w1: both ends of its axis, u16 pairs, (metres from the tile's corner + 32) * 200. w2: type | what << 8 | half width in mm << 16. w3: by type. src/features/ground/build.ts and shader.ts read them."""
import collections, sys
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point
from shapely.ops import linemerge
from common import *
from s1_read import osm
import s2_streets as S
from s4_buildings import buildings, road_cells
from s5_things import things, Kerbs, at_len
BED, LINE, DOUBLE, DISC, SYM, TRACK, SURF, RAMP, KERB, LAMP = 0, 1, 2, 3, 4, 5, 6, 40, 41, 42                      # 40 and up are for the worker only
WHITE, YELLOW, GREEN, RED, RAINBOW, ORANGE, BLUE = range(7); ASPHALT, CONCRETE, BRICK, SETT = range(4)
BIKE, SHARROW, AHEAD, LEFT, RIGHT, AHEAD_LEFT, AHEAD_RIGHT, LEFT_RIGHT, STOP, ONLY, BUS, TAXI, SLOW, SCHOOL, XING, KEEP, LID, SPOKES, GRATE, METER, PLATE, VALVE, SPRAY, STALL = range(24)
PARK = 2.15; MARKET = 1150.          # Market Street has its brick pavements east of here
REC = []; LEN = []; rng = np.random.default_rng(5)
u8 = lambda v: int(np.clip(round(v), 0, 255)); hsh = lambda a, k=0: ((a * 2654435761 + k * 40503) % 4294967296 >> 7) % 1000 / 1000
def put(t, what, hw, x0, z0, x1, z1, w3=0, rank=0): REC.append((x0, z0, x1, z1, t, what, hw, w3, rank))
dash = lambda phase, on=0., period=0.: int(round(phase * 100)) % max(1, int(round(period * 100))) & 65535 | u8(on * 20) << 16 | u8(period * 20) << 24
def offset(q, l, s0, s1, v):
    """The street's line from s0 to s1, moved v(s) metres to the right: points and lengths along the street."""
    s = np.unique(np.concatenate([[s0, s1], l[(l > s0 + .05) & (l < s1 - .05)], np.linspace(s0, s1, max(2, int((s1 - s0) / 8) + 1)) if callable(v) else []])); out = []
    for a in s:
        i = int(np.clip(np.searchsorted(l, a, 'right') - 1, 0, len(q) - 2)); d = (q[i+1] - q[i]) / (l[i+1] - l[i] or 1); p = q[i] + d * (a - l[i]); n = np.array([-d[1], d[0]])
        j = int(np.argmin(np.abs(l - a)))
        if abs(l[j] - a) < .02 and 0 < j < len(q) - 1: e = (q[j] - q[j-1]) / (l[j] - l[j-1] or 1); f = (q[j+1] - q[j]) / (l[j+1] - l[j] or 1); m = np.array([-e[1] - f[1], e[0] + f[0]]); k = np.hypot(*m); n = m / k / max(k / 2, .55) if k > .1 else n
        w = v(a) if callable(v) else v; out.append(p + n * w)
    P = np.array(out); keep = np.r_[True, np.hypot(*(P[1:] - P[:-1]).T) > .03]
    return P[keep], s[keep]
def line(q, l, s0, s1, v, hw, col, on=0., period=0., t=LINE, rank=30, back=False):
    if s1 - s0 < .3: return
    P, s = offset(q, l, s0, s1, v); s = s - s0; merged = [0]
    for i in range(1, len(P)):              # straight runs become one record
        if i == len(P) - 1: merged.append(i); break
        a, b = P[merged[-1]], P[i+1]; d = b - a; n = np.hypot(*d) or 1; far = np.abs(((P[merged[-1]+1:i+1] - a) * [-d[1], d[0]]).sum(1) / n).max()
        if far > .025 or n > 150: merged.append(i)
    for a, b in zip(merged[:-1], merged[1:]): put(t, col, hw, *P[a], *P[b], dash(s[a], on, period), rank)
def symbol(cell, col, p, d, w, h, rank=40, wear=0): put(SYM, cell | col << 5, w / 2, *(p - d * h / 2), *(p + d * h / 2), wear, rank)

def way_tags():
    """Tags of the way each edge was cut from: the same walk over the ways as make_graph()."""
    nodes, ways, _ = osm(); use = collections.Counter(); W = []
    for id, ids, pts, t in ways:
        if t.get('highway') not in S.DRIVE or t.get('area') == 'yes': continue
        W.append((ids, pts, t))
        for i in ids: use[i] += 1
        use[ids[0]] += 1; use[ids[-1]] += 1
    out = []
    for ids, pts, t in W:
        s = 0
        for k in range(1, len(ids)):
            if use[ids[k]] > 1 or k == len(ids) - 1:
                if np.hypot(*np.diff(pts[s:k+1], axis=0).T).sum() > .5: out.append(t)
                s = k
    return out

def lanes_of(t, way, ow):       # what every lane in one direction may do, left to right
    k = t.get('turn:lanes' + ('' if ow else ':' + way)); return k.split('|') if k else []
def bus_lane(t, way, ow, n):
    """Index of the bus lane among n lanes from the left, or None."""
    for k in ('bus:lanes', 'psv:lanes'):
        v = t.get(k + ('' if ow else ':' + way)) or (t.get(k + ':' + way))
        if v and '|' in v:
            for i, a in enumerate(v.split('|')):
                if a == 'designated': return min(i, n - 1)
    keys = ('lanes:psv', 'lanes:bus'); one = [k for k in keys if t.get(k + ':' + way) or (ow and t.get(k))]
    if one: return n - 1 if n > 1 else None
    if t.get('name') == 'Mission Street' and n > 1 and not t.get('psv:lanes'): return n - 1
    return None

def main():
    nodes, ways, areas = osm(); P, E, rail = S.graph(); T_ = way_tags(); assert len(T_) == len(E) and all(t.get('name', '') == e['name'] for t, e in zip(T_, E)); X = things(); ctl = X['ctl']
    for e, (a, b) in zip(E, X['setb']): e['sa'], e['sb'] = a, b
    at = collections.defaultdict(list)
    for k, e in enumerate(E):
        e['l'] = np.cumsum(np.r_[0, np.hypot(*np.diff(e['p'], axis=0).T)])
        if not e['tunnel']: at[e['a']].append(k); at[e['b']].append(k)
    flat = [k for k, e in enumerate(E) if not (e['bridge'] or e['tunnel'] or e['c'] == 0 and e['layer'] > 0)]; geom = np.array([LineString(E[k]['p']) for k in flat], object); et = STRtree(geom)
    rc = road_cells(); rt = STRtree(rc); K = Kerbs(S.road())
    school = STRtree([g for _, g, t in areas if t.get('amenity') == 'school'] + [Point(x, z).buffer(20) for x, z, g in nodes if g.get('amenity') == 'school'])
    # --- crosswalks as the map has them, cut to the road
    marked = collections.defaultdict(list); plain = []
    for _, _, p, t in ways:
        if t.get('footway') != 'crossing' or t.get('bridge', 'no') != 'no' or t.get('tunnel', 'no') != 'no': continue
        m, c = t.get('crossing:markings'), t.get('crossing'); sig = 'traffic_signals' in (c or '')
        if m in ('no',) or (not m and c in ('unmarked', None)): plain.append(LineString(p)); continue
        kind = 'zebra' if m and m.startswith('zebra') else 'ladder' if m and 'ladder' in m else 'lines' if m in ('lines', 'dashes') else 'brick' if m == 'surface' else ('zebra' if hsh(int(abs(p[0][0]) * 7 + abs(p[0][1])), 1) < .55 else 'ladder' if sig else 'lines')
        col = RAINBOW if t.get('colour') == 'rainbow' else YELLOW if 'yellow' in (t.get('crossing:markings:colour', '') + t.get('colour', '')) else WHITE
        if t.get('surface') in ('paving_stones', 'brick', 'bricks', 'sett') and kind != 'zebra': kind = 'brick'
        marked[kind, col].append(LineString(p))
    def in_road(ls):
        ls = [g for l in [linemerge(ls) if len(ls) > 1 else ls[0]] for g in getattr(l, 'geoms', [l])]; i, j = rt.query(np.array(ls, object), 'intersects'); parts = collections.defaultdict(list)
        for a, g in zip(i, shapely.intersection(np.array(ls, object)[i], np.array(rc, object)[j])):
            for q in getattr(g, 'geoms', [g]):
                if q.geom_type == 'LineString' and q.length > .02: parts[a].append(LineString(np.round(np.asarray(q.coords), 3)))
        for v in parts.values():
            m = linemerge(v) if len(v) > 1 else v[0]; ps = [np.asarray(g.coords) for g in getattr(m, 'geoms', [m])]
            for c in ps:
                if np.hypot(*(c[-1] - c[0])) > 2.2: yield c
    CW = []                             # (p0, p1, kind, colour)
    for (kind, col), ls in marked.items():
        for c in in_road(ls):
            n = np.hypot(*(c[-1] - c[0])); bend = np.abs(((c - c[0]) * [-(c[-1] - c[0])[1], (c[-1] - c[0])[0]]).sum(1) / n).max()
            for a, b in ([(c[0], c[-1])] if bend < .5 else [(c[0], c[len(c)//2]), (c[len(c)//2], c[-1])]):
                if np.hypot(*(b - a)) > 1.5: CW.append((a, b, kind, col))
    have = STRtree(shapely.linestrings(np.array([[a, b] for a, b, *_ in CW]))); lone = [(x, z, g) for x, z, g in nodes if g.get('highway') == 'crossing' and g.get('crossing:markings') not in (None, 'no') or g.get('highway') == 'crossing' and g.get('crossing') in ('marked', 'zebra')]
    xy = np.array([project(x, z) for x, z, _ in lone]); far = np.ones(len(xy), bool); far[have.query(shapely.points(xy), 'dwithin', 4)[0]] = False; i, j = et.query_nearest(shapely.points(xy), max_distance=1.5, all_matches=False); extra = 0
    for a, b in zip(i, j):
        if not far[a]: continue
        e = E[flat[b]]; s = geom[b].project(Point(xy[a])); q, d = at_len(e['p'], e['l'], s); r = np.array([-d[1], d[0]]); CW.append((q - r * e['wl'], q + r * e['wr'], 'zebra' if 'zebra' in (lone[a][2].get('crossing:markings') or '') else 'lines', WHITE)); extra += 1
    # where each street is crossed, marked or not
    cross = collections.defaultdict(list); allc = [(LineString([a, b]), True) for a, b, *_ in CW] + [(l, False) for l in plain]; i, j = et.query(np.array([g for g, _ in allc], object), 'intersects')
    for a, b in zip(i, j):
        x = allc[a][0].intersection(geom[b])
        for p in getattr(x, 'geoms', [x]):
            if p.geom_type == 'Point': cross[flat[b]].append((geom[b].project(p), allc[a][1]))
    mk = [k for k in flat if E[k]['name'] == 'Market Street' and P[E[k]['a']][0] > MARKET and P[E[k]['b']][0] > MARKET]; market = STRtree([LineString(E[k]['p']) for k in mk]); print('Market', len(mk), min(P[E[k]['a']][0] for k in mk), max(P[E[k]['a']][0] for k in mk))
    for k in mk: e = E[k]; line(e['p'], e['l'], 0, e['l'][-1], 0., max(e['wl'], e['wr']) + 9.5, BRICK + 4, t=SURF, rank=6)
    mids = shapely.points(np.array([(a + b) / 2 for a, b, *_ in CW])); near_school = np.zeros(len(CW), bool); near_school[school.query(mids, 'dwithin', 45)[0]] = True; i, j = et.query_nearest(mids, max_distance=9, all_matches=False); own = dict(zip(i, j)); y = 0
    for k, (a, b, kind, col) in enumerate(CW):
        n = np.hypot(*(b - a)); d = (b - a) / n; r = np.array([-d[1], d[0]]); st = E[flat[own[k]]]['name'] if k in own else ''; names = {E[q]['name'] for q in at[E[flat[own[k]]]['a']] + at[E[flat[own[k]]]['b']]} if k in own else set()
        if col == WHITE and near_school[k] and not st.startswith('Market'): col = YELLOW; y += 1
        mid = (a + b) / 2; wide = 3.3 if n > 14 else 2.9
        if col != RAINBOW and market.query(Point(mid), 'dwithin', 21).size: kind = 'brick'
        if kind == 'brick': put(SURF, BRICK, wide / 2, *a, *b, 0, 6)
        if kind in ('zebra', 'ladder'):
            period = 1.36 if kind == 'zebra' else 1.24; m = max(2, round((n - .3) / period)); period = (n - .3) / m; period = round(period * 20) / 20; lead = (n - (m - 1) * period - .62) / 2; put(LINE, RAINBOW if col == RAINBOW else col, wide / 2, *(a + d * max(lead, .05)), *(b - d * .05), dash(0, .62, period), 34)
        if kind != 'zebra':
            for s in (-1, 1): put(LINE, col if col != RAINBOW else WHITE, .15, *(a + r * s * wide / 2 + d * .1), *(b + r * s * wide / 2 - d * .1), dash(0), 33)
    print('crosswalks', len(CW), 'of them from lone nodes', extra, 'yellow', y, collections.Counter(k for _, _, k, _ in CW))
    # --- rails
    for l, kind in rail:
        c = np.asarray(l.coords); s = 0
        for a, b in zip(c[:-1], c[1:]):
            n = np.hypot(*(b - a))
            if n > .05: d = (b - a) / n; e = min(.12, n / 4); put(TRACK, kind - 1, 1.25 if kind == 1 else 1.0, *(a - d * e), *(b + d * e), dash(s - e + 1), 20); s += n
    # --- streets
    B = buildings(); tr = STRtree(shapely.points([(b['g'].centroid.x, b['g'].centroid.y) for b in B if b['trade'] > 0 and not b['gone']])); cars = X['cars']; ct = STRtree(shapely.points(cars[:, :2])); props = X['props']; stats = collections.Counter()
    def layout(k):
        e, t = E[k], T_[k]
        if 'lay' in e: return e['lay']
        ow, wl, wr = e['ow'], e['wl'], e['wr']; spare = wl + wr - e['lanes'] * 3.0 - (1.7 if e['bike'] else 0) - (3 if e['rail'] == 1 and e['lanes'] < 3 else 0); nocar = e['c'] in (0, 1, 8, 13); pr, pl = (PARK if spare >= 1.9 and not nocar else 0), (PARK if spare >= 3.8 and not nocar else 0)
        both = t.get('cycleway:both'); base = t.get('cycleway'); cr = t.get('cycleway:right') or both or base; cl = t.get('cycleway:left') or both or (base if not ow else None); val = {'lane': 1, 'track': 2, 'separate': 2, 'shared_lane': 3, 'share_busway': 3}; br, bl = val.get(cr, 0), val.get(cl, 0); BW = 1.65
        R = wr - pr - (BW if br in (1, 2) else 0) - (.35 if not pr else 0); L = -wl + pl + (BW if bl in (1, 2) else 0) + (.35 if not pl else 0)
        if R - L < 2.6 * (1 if ow else 2): br = br if br == 3 else 0; bl = bl if bl == 3 else 0; R, L = wr - pr, -wl + pl
        n = int(max(1, e['lanes'])); nb = 0 if ow else int(num(t.get('lanes:backward'), max(1, n // 2))); nf = n if ow else int(num(t.get('lanes:forward'), max(1, n - nb))); mid = 0 if ow or not t.get('lanes:both_ways') else 3.1
        while nf > 1 and (R - (L if ow else mid / 2)) / nf < 2.55: nf -= 1
        while nb > 1 and (-L - mid / 2) / nb < 2.55: nb -= 1
        if mid and min(R, -L) < 4.6: mid = 0
        c0 = 0.
        if not ow and not mid and nf != nb and min(R, -L) > 2.5: c0 = float(np.clip(L + (R - L) * nb / (nf + nb), -abs(L) * .5, R * .5))
        e['lay'] = dict(L=L, R=R, pl=pl, pr=pr, bl=bl, br=br, nf=nf, nb=nb, mid=mid, c0=c0, ow=ow, BW=BW); return e['lay']
    def put_bed(k, sf, x0, z0, x1, z1, a): g = layout(k); put(BED, sf, 0, x0, z0, x1, z1, u8(max(-g['L'], 0) * 10) | u8(max(g['R'], 0) * 10) << 8 | (min(g['nf'] + g['nb'], 7) | (8 if g['pl'] else 0) | (16 if g['pr'] else 0) | (32 if g['ow'] else 0)) << 16 | u8(((a + hsh(k) * 90) % 128) * 2) << 24, 5 if sf else 0); REC[-1] = REC[-1][:6] + ((E[k]['wl'], E[k]['wr']),) + REC[-1][7:]
    num = S.num; surf = {'concrete': CONCRETE, 'concrete:plates': CONCRETE, 'brick': BRICK, 'bricks': BRICK, 'paving_stones': BRICK, 'sett': SETT, 'unhewn_cobblestone': SETT, 'cobblestone': SETT}
    for k in flat:
        e, t = E[k], T_[k]; q, l = e['p'], e['l']; n = l[-1]; g = layout(k); ow, wl, wr, L, R, c0, mid = e['ow'], e['wl'], e['wr'], g['L'], g['R'], g['c0'], g['mid']; c = e['c']; seed = k
        sf = surf.get(t.get('surface'), ASPHALT); alley = wl + wr < 7.4 and n < 170 and c in (5, 6, 7) and e['ow'] | (n < 120)
        if alley and sf == ASPHALT and P[e['a']][0] > 900 and P[e['a']][1] < 1200 and hsh(k, 3) < .07: sf = SETT
        # the bed: where wheels run, where cars stand, what it is paved with. Special paving stops at the crossing and overlaps itself in bends
        s0, s1 = (min(e['sa'], n * .45), n - min(e['sb'], n * .45)) if sf else (0, n); ss = [s0, *l[(l > s0 + .1) & (l < s1 - .1)], s1]; stats['paved ' + str(sf)] += 1
        if not sf:
            pts = np.array([at_len(q, l, x)[0] for x in ss]); go = [0]
            for i in range(1, len(ss) - 1):
                a, b = pts[go[-1]], pts[i + 1]; d = b - a; far = np.abs(((pts[go[-1] + 1:i + 1] - a) * [-d[1], d[0]]).sum(1) / (np.hypot(*d) or 1)).max()
                if far > .05 or np.hypot(*d) > 120: go.append(i)
            ss = [ss[i] for i in go] + [ss[-1]]
        for a, b in zip(ss[:-1], ss[1:]):
            if not sf: put_bed(k, sf, *at_len(q, l, a)[0], *at_len(q, l, b)[0], a); continue
            pa, d = at_len(q, l, (a + b) / 2); pa, pb = pa - d * (b - a) / 2, pa + d * (b - a) / 2; ex = min(2.2, wl) if sf else 0; pa = pa - d * (ex if a > s0 + .01 else 0); pb = pb + d * (ex if b < s1 - .01 else 0)
            put_bed(k, sf, *pa, *pb, a)
        if c in (0, 13) and e['layer'] != 0: continue
        # ends: crosswalk, stop line, or open where the way merely goes on
        ends = []
        for end in (0, 1):
            nd = e['b'] if end else e['a']; sx = e['sb'] if end else e['sa']; deg = len(at[nd]); near = sorted((n - s if end else s, m) for s, m in cross[k]); near = [(s, m) for s, m in near if s < sx + 9 and s < n * .6]
            if deg <= 2 and not (ctl[nd] or near): ends.append((0., False, False)); continue
            if deg <= 2 and near: ends.append((0., False, False)); continue
            s, m = near[-1] if near else (max(sx, 2) + .3, False); ends.append((s + (2.75 if m else 1.2 if near else 1.6), bool(ctl[nd]), m))
        a0, b0 = ends[0][0], n - ends[1][0]
        if b0 - a0 < 1.5: continue
        def ease(key, side=1):           # line up with the next piece of the same street
            own_ = g[key]; go = []
            for end in (0, 1):
                nd = e['b'] if end else e['a']; o = [j for j in at[nd] if j != k and j in fl]; w = own_
                if len(o) == 1 and E[o[0]]['name'] == e['name']:
                    f = E[o[0]]; h = layout(o[0]); same = (f['a'] == e['b']) if end else (f['b'] == e['a'])
                    if same and h['ow'] == ow: w = (own_ + h[key]) / 2
                    elif not ow and not h['ow']: w = (own_ - h[{'L': 'R', 'R': 'L', 'c0': 'c0'}[key]]) / 2
                go.append(w if abs(w - own_) < 2.2 else own_)
            if abs(go[0] - own_) < .04 and abs(go[1] - own_) < .04: return own_
            r = min(9., n / 2.2); return lambda s: own_ + (go[0] - own_) * max(0, 1 - s / r) ** 2 * (1 + 0) + (go[1] - own_) * max(0, 1 - (n - s) / r) ** 2
        mark = t.get('lane_markings'); big = c in (1, 2, 3) or c == 4 and wl + wr > 7.5; bikes = g['bl'] in (1, 2) or g['br'] in (1, 2); painted = mark != 'no' and (big or mark == 'yes' or bikes or e['rail'] == 2 or e['lanes'] >= 3) and wl + wr > 6.4 and sf != BRICK; stats['painted' if painted else 'bare'] += 1
        yellow_, nf, nb = 0, g['nf'], g['nb']; LL, RR, C0 = ease('L'), ease('R'), ease('c0'); val = lambda f, s: f(s) if callable(f) else f; mix = lambda a, b, u: (lambda s: val(a, s) + (val(b, s) - val(a, s)) * u) if callable(a) or callable(b) else a + (b - a) * u
        if painted:
            if not ow and wl > 2.7 and wr > 2.7:
                if mid:
                    for sd in (-1, 1): line(q, l, a0, b0, C0 + sd * mid / 2 if not callable(C0) else (lambda s, sd=sd: C0(s) + sd * mid / 2), .05, YELLOW); line(q, l, a0, b0, C0 + sd * (mid / 2 - .2) if not callable(C0) else (lambda s, sd=sd: C0(s) + sd * (mid / 2 - .2)), .05, YELLOW, 3.05, 12.2)
                else: line(q, l, a0, b0, C0, .16, YELLOW, t=DOUBLE)
            for way, m, x0, x1 in (('forward', nf, C0 if not mid else mid / 2, RR), ('backward', nb, C0 if not mid else -mid / 2, LL)):
                if way == 'backward' and ow: continue
                if ow: x0 = LL
                stop = ends[1] if way == 'forward' else ends[0]; solid = min(18., (b0 - a0) * .4) if stop[1] else 0
                for i in range(1, m):
                    v = mix(x0, x1, i / m)
                    if way == 'forward': line(q, l, a0, b0 - solid, v, .055, WHITE, 3.05, 12.2); line(q, l, b0 - solid, b0, v, .055, WHITE)
                    else: line(q, l, a0 + solid, b0, v, .055, WHITE, 3.05, 12.2); line(q, l, a0, a0 + solid, v, .055, WHITE)
                bus = bus_lane(t, way, ow, m)
                if e['name'] == 'Market Street' and ow and c <= 3 and P[e['a']][0] > 1150 and m > 1: bus = 0
                if bus is not None and not (c == 8):
                    v = mix(x0, x1, (bus + .5) / m); w = abs(val(x1, n / 2) - val(x0, n / 2)) / m; line(q, l, a0, b0, v, w / 2 - .12, RED, rank=10); words(q, l, a0, b0, v, way == 'forward', (BUS, TAXI, ONLY) if hsh(k, 5) < .4 else (BUS, ONLY), min(w * .62, 2.1), c0); stats['red'] += 1
                    if bus > 0 and m > 1: line(q, l, a0, b0, mix(x0, x1, bus / m), .075, WHITE)
                turns = lanes_of(t, way, ow); pic = {'left': LEFT, 'right': RIGHT, 'slight_right': RIGHT, 'slight_left': LEFT, 'left;through': AHEAD_LEFT, 'through;left': AHEAD_LEFT, 'through;right': AHEAD_RIGHT, 'right;through': AHEAD_RIGHT, 'left;right': LEFT_RIGHT, 'through': AHEAD}
                if len(turns) == m and stop[1] and b0 - a0 > 14:
                    w = abs(val(x1, n / 2) - val(x0, n / 2)) / m
                    for i, u in enumerate(turns):
                        if u not in pic: continue
                        v = val(mix(x0, x1, (i + .5) / m), n / 2)
                        for back in ((4.2, 24) if b0 - a0 > 40 else (4.2,)):
                            s = b0 - back if way == 'forward' else a0 + back; p, d = at_len(q, l, s); r = np.array([-d[1], d[0]]); hh = 2.9; ww = {LEFT: 1.75, RIGHT: 1.75, AHEAD: .85, AHEAD_LEFT: 1.5, AHEAD_RIGHT: 1.5, LEFT_RIGHT: 2.2}[pic[u]]; symbol(pic[u], WHITE, p + r * v, d if way == 'forward' else -d, ww, hh); stats['arrows'] += 1
                        if u in ('left', 'right') and hsh(k, i + 9) < .5 and b0 - a0 > 34: s = b0 - 10 if way == 'forward' else a0 + 10; p, d = at_len(q, l, s); symbol(ONLY, WHITE, p + np.array([-d[1], d[0]]) * v, d if way == 'forward' else -d, min(2.1, w * .65), 2.4)
        elif c in (4, 5, 6) and not ow and wl + wr > 8 and mark != 'no' and sf == ASPHALT:           # quiet streets: a short tail of double yellow before some crossings
            for end in (0, 1):
                if ends[end][1] and (ctl[e['b'] if end else e['a']] == 2 or hsh(k, end + 20) < .3) and b0 - a0 > 30: line(q, l, b0 - 14 if end else a0, b0 if end else a0 + 14, 0., .16, YELLOW, t=DOUBLE)
        if c == 8 and sf != BRICK: line(q, l, a0, b0, (L + R) / 2, min((R - L) / 2, 3.2), RED, rank=10)
        # bicycles: lines on both sides, green where cars cross or all along, the rider every 60 m
        for side, kind in ((1, g['br']), (-1, g['bl'])):
            if not kind: continue
            fw = side > 0 or ow; edge = RR if side > 0 else LL; BW = g['BW']; sh = (lambda x: (lambda s: val(edge, s) + side * x)) if callable(edge) else (lambda x: edge + side * x); A, Z = a0, b0; appr = ends[1][1] if fw else ends[0][1]
            if kind in (1, 2):
                line(q, l, A, Z, sh(0.), .075, WHITE); line(q, l, A, Z, sh(BW), .05, WHITE); stats['bike lanes'] += 1; full = kind == 2 or hsh(k, 7) < .16 or e['name'] in ('Market Street', 'Valencia Street', 'Folsom Street', 'Howard Street', '8th Street', '7th Street')
                if full: line(q, l, A, Z, sh(BW / 2), BW / 2 - .1, GREEN, rank=11)
                elif appr and Z - A > 40: (line(q, l, Z - 17, Z, sh(BW / 2), BW / 2 - .1, GREEN, 1.2, 2.4, rank=11) if fw else line(q, l, A, A + 17, sh(BW / 2), BW / 2 - .1, GREEN, 1.2, 2.4, rank=11))
                spots = np.arange(A + 5 if fw else A + 9, Z - 4, 62.)
                for s in spots: p, d = at_len(q, l, s); v = val(sh(BW / 2), s); r = np.array([-d[1], d[0]]); d2 = d if fw else -d; symbol(BIKE, WHITE, p + r * v, d2, 1.0, 1.9); symbol(AHEAD, WHITE, p + r * v + d2 * 2.7, d2, .5, 1.75)
            elif Z - A > 16:
                m = nf if fw else nb; inner = (L if ow else c0 + side * mid / 2); edge0 = R if side > 0 else L; v = edge0 - side * min(1.5, abs(edge0 - inner) / m / 2)
                for s in np.arange(A + 7, Z - 5, 70.): p, d = at_len(q, l, s); r = np.array([-d[1], d[0]]); d2 = d if fw else -d; symbol(SHARROW, WHITE, p + r * v, d2, 1.05, 2.8); stats['sharrows'] += 1
        # stop lines, STOP, SLOW SCHOOL XING
        for end, way in ((1, 1), (0, -1)):
            if ow and not end: continue
            s, stop, m = ends[end]
            if not stop: continue
            nd = e['b'] if end else e['a']; p, d = at_len(q, l, n - s if end else s); d2 = d * way; r = np.array([-d2[1], d2[0]]); hi = (R if end else -L) + (0 if (g['br'] if end else g['bl']) == 3 else 0); lo = (-R if False else (-L if ow else 0)) if end else 0; lo = L if ow and end else (c0 + mid / 2 if end else -c0 + mid / 2); w = hi - lo; v = (hi + lo) / 2
            if w < 2: continue
            # everyone stops: a white line from the middle of the street to the parked cars
            if ctl[nd] == 1 or hsh(k, end + 30) < .8: a, b = p + r * (lo + .2), p + r * hi; put(LINE, WHITE, .16, *(a - d2 * .16), *(b - d2 * .16), dash(0), 32)
            nn = (nf if end else nb)
            if ctl[nd] == 1 and n > 16 and hsh(k, end + 40) < .85 and sf != BRICK:
                for i in range(nn): v = lo + w * (i + .5) / nn; symbol(STOP, WHITE, p + r * v - d2 * 2.9, d2, min(2.3, w / nn * .78), 2.45); stats['STOP'] += 1
            if m and n > 60 and c in (4, 5, 6) and school.query(Point(p), 'dwithin', 45).size and hsh(k, end + 50) < .6:
                for i, z in enumerate((XING, SCHOOL, SLOW)): symbol(z, YELLOW, p + r * v - d2 * (30 - i * 4.9 if i else 30), d2, min(2.4, w * .75), 2.45)
        # parking stalls where there are shops
        shops = len(tr.query(geom[idx[k]], 'dwithin', 26)) / max(n, 20) * 25; e['shops'] = shops
        if shops > .9 and c not in (0, 1, 8, 13) and b0 - a0 > 14:
            for side, pk in ((1, g['pr']), (-1, g['pl'])):
                if not pk: continue
                w = wr if side > 0 else wl; near = ct.query(geom[idx[k]], 'dwithin', w); ss = sorted(geom[idx[k]].project(Point(cars[i, :2])) for i in near if side * ((cars[i, 1] - q[0][1]) * (q[-1] - q[0])[0] - (cars[i, 0] - q[0][0]) * (q[-1] - q[0])[1]) > 0); T = []; s = a0 + 3
                for x in ss + [b0 + 2.6]:
                    while x - s > 9: T.append(s); s += 6.1
                    if x - s > 2: T.append(max(x - 3.0, s if not T else T[-1] + 4)); s = x + 3
                for s in T:
                    if a0 + 1 < s < b0 - 1: p, d = at_len(q, l, s); r = np.array([-d[1], d[0]]) * side; symbol(STALL, WHITE, p + r * (w - PARK + .3), -r, .95, .78, 31); stats['stalls'] += 1
        # iron: a grate in the gutter at the lower end (manholes and valves are strewn by build.ts)
        if hsh(k, 60) < .5: p, d = at_len(q, l, b0 - 1.5); r = np.array([-d[1], d[0]]); symbol(GRATE, 0, p + r * (wr - .27), d, .5, .95, 24)
        if hsh(k, 61) < .35 and b0 - a0 > 20:
            s0, v = rng.uniform(a0, b0 - 9), rng.uniform(-wl + 1, wr - 1); cc = int(rng.choice([ORANGE, BLUE, WHITE, ORANGE]))
            for i in range(rng.integers(1, 4)): p, d = at_len(q, l, s0 + i * 2.6); r = np.array([-d[1], d[0]]); symbol(SPRAY, cc, p + r * (v + rng.uniform(-.2, .2)), d if rng.random() < .5 else r, rng.uniform(.35, .7), rng.uniform(.25, .4), 41)
        # colours of the kerb: 1 red, 2 white, 3 yellow, 4 green, 5 blue
        def kerb(s, half, side, col): a, d = at_len(q, l, max(s - half, 0)); b, _ = at_len(q, l, min(s + half, n)); r = np.array([-d[1], d[0]]) * side * (wr if side > 0 else wl); put(KERB, col, 1.7, *(a + r), *(b + r), 0, 60)
        for end in (0, 1):
            if ends[end][0] <= 0 or c in (0, 13): continue
            for side in (1, -1):
                if hsh(k, 70 + end * 2 + side) < (.75 if shops > .3 or big else .35): kerb(b0 + .5 if end else a0 - .5, rng.uniform(1.6, 3.6), side, 1)
        for side in (1, -1):
            if shops > .5 and b0 - a0 > 30:
                s = a0 + rng.uniform(8, 30)
                while s < b0 - 8:
                    col, h = [(3, 5.5), (3, 4), (2, 4), (4, 3.2), (5, 3.1), (1, 3)][rng.choice(6, p=[.27, .13, .22, .16, .09, .13])]; kerb(s, h, side, col); s += rng.uniform(16, 60)
            elif shops <= .5 and rng.random() < .05: kerb(rng.uniform(a0, b0), 3.2, side, int(rng.choice([2, 5, 1])))
    for col, half, kind in ((1, 2.4, 3), (1, 9.5, 7)):
        p = props[props[:, 0] == kind][:, 1:3]; i, c, nn, s, d = K.near(p, 4)
        for a, m in zip(c, nn): t = np.array([-m[1], m[0]]); put(KERB, col, 1.0, *(a - t * half), *(a + t * half), 0, 61)
    # --- ways into gas stations (x_fuel.py, which runs first): as wide as they are, before all other ramps, and no colour on their kerb
    f = os.path.join(ROOT, 'public', 'fuel', 'fuel.json'); fw = np.array([(s_['x'] + w[0] / 100, s_['z'] + w[1] / 100, w[4] / 100) for s_ in json.load(open(f)) for w in s_['w']]) if os.path.exists(f) else np.zeros((0, 3)); i, c0_, n0_, s, d = K.near(fw[:, :2], 2.5); fuel = [(a, m, 1.2, float(h), 2) for a, m, h in zip(c0_, n0_, fw[i, 2])]
    if fuel: ft = STRtree([Point(a).buffer(h) for a, _, _, h, _ in fuel]); n0 = len(REC); REC[:] = [r for r in REC if r[4] != KERB or not len(ft.query(LineString([r[:2], r[2:4]]), 'intersects'))]; print('ways into gas stations', len(fuel), 'of', len(fw), 'painted kerbs dropped there', n0 - len(REC))
    # --- ramps: where the map has a lowered kerb, and where a drive meets the road
    kn = [(project(x, z), g) for x, z, g in nodes if g.get('barrier') == 'kerb' and g.get('kerb', 'lowered') not in ('raised', 'no', 'rolled')]; p = np.array([a for a, _ in kn]); i, c, nn, s, d = K.near(p, 3.2); RP = list(fuel)
    for j, a, m in zip(i, c, nn): RP.append((a, m, 1.45, .72, 1 if kn[j][1].get('tactile_paving') != 'no' else 0))
    ends_ = np.array([q for a, b, *_ in CW for q in (a, b)]); has = STRtree(shapely.points(c)); far = np.ones(len(ends_), bool); far[has.query(shapely.points(ends_), 'dwithin', 3.4)[0]] = False; p = ends_[far]; i, c2, n2, s, d = K.near(p, 1.5)
    for a, m in zip(c2, n2): RP.append((a, m, 1.45, .72, 1))
    sv = np.array([LineString(p) for _, _, p, t in ways if t.get('highway') == 'service' and t.get('tunnel', 'no') == 'no' and t.get('bridge', 'no') == 'no'], object); kl = shapely.linestrings(np.stack([K.a, K.b], 1)); i, j = K.t.query(sv, 'intersects'); x = shapely.centroid(shapely.intersection(sv[i], kl[j])); xy = np.stack([shapely.get_x(x), shapely.get_y(x)], 1); i, c3, n3, s, d = K.near(xy[np.isfinite(xy).all(1)], .5)
    for a, m in zip(c3, n3): RP.append((a, m, 1.2, 2.3, 2))
    # one by one, none over another; short where the pavement is too narrow. Settled here, so that tiles on both sides of a border agree
    inroad = np.zeros(len(RP), bool); inroad[rt.query(shapely.points(np.array([a + m * l * .98 for a, m, l, _, _ in RP])), 'intersects')[0]] = True; grid = collections.defaultdict(list); kept = 0
    for (a, m, l, h, w), short in zip(RP, inroad):
        g = (int(a[0] // 8), int(a[1] // 8)); close = [q for u in (-1, 0, 1) for v in (-1, 0, 1) for q in grid[g[0] + u, g[1] + v]]
        if any(np.hypot(*(a - b)) < h + k + .5 for b, k in close): continue
        grid[g].append((a, h)); kept += 1; put(RAMP, 0 if short else w, h, *a, *(a + m * (.55 if short else l)), 0, 50)
    print('ramps kept', kept, 'of', len(RP))
    print('ramps', len(c), len(c2), len(c3), dict(stats))
    # --- pools of light under the street lamps: the lamp hangs 2.2 m out from its pole
    L = X['props'][X['props'][:, 0] == 2]
    for _, x, z, yaw, _ in L: put(LAMP, 0, 20., x + 2.2 * np.sin(yaw), z + 2.2 * np.cos(yaw), x + 2.2 * np.sin(yaw), z + 2.2 * np.cos(yaw), 0, 60)
    print('lamps', len(L)); courts(areas); write(areas, ways)

def words(q, l, a0, b0, v, fw, ws, width, c0):
    """BUS ONLY and such, first word nearest to who drives up to it, every 75 m."""
    for s in np.arange(9, b0 - a0 - 14, 75.):
        for i, w in enumerate(ws):
            at_ = a0 + s + i * 4.6 if fw else b0 - s - i * 4.6
            if a0 + 2 < at_ < b0 - 2: p, d = at_len(q, l, at_); x = v(at_) if callable(v) else v; symbol(w, WHITE, p + np.array([-d[1], d[0]]) * x, d if fw else -d, width, 2.45)

def courts(areas):
    """White lines of basketball and tennis courts, dirt of the ball fields."""
    n = 0
    for _, g, t in areas:
        if t.get('leisure') != 'pitch': continue
        sp = t.get('sport', ''); r = np.asarray(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4] if g.area > 60 else None
        if r is None: continue
        c = r.mean(0); e1, e2 = r[1] - r[0], r[2] - r[1]; a, b = (e1, e2) if np.hypot(*e1) > np.hypot(*e2) else (e2, e1); la, lb = np.hypot(*a), np.hypot(*b); a, b = a / la, b / lb; ln = lambda x0, y0, x1, y1, h=.03, col=WHITE: put(LINE, col, h, *(c + a * x0 + b * y0), *(c + a * x1 + b * y1), 0, 30)
        def rect(x, y, col=WHITE): ln(-x, -y, x, -y, col=col); ln(-x, y, x, y, col=col); ln(-x, -y, -x, y, col=col); ln(x, -y, x, y, col=col)
        if 'tennis' in sp and la / lb > 1.3 and 15 < la < 42: n += 1; rect(11.9, 5.48); ln(-11.9, -4.1, 11.9, -4.1); ln(-11.9, 4.1, 11.9, 4.1); ln(-6.4, -4.1, -6.4, 4.1); ln(6.4, -4.1, 6.4, 4.1); ln(-6.4, 0, 6.4, 0)
        elif 'basketball' in sp and 12 < la < 36:
            n += 1; X, Y = min(la / 2 - .5, 14), min(lb / 2 - .4, 7.6); rect(X, Y); ln(0, -Y, 0, Y)
            for s in (-1, 1): ln(s * X, -1.8, s * (X - 5.8), -1.8); ln(s * X, 1.8, s * (X - 5.8), 1.8); ln(s * (X - 5.8), -1.8, s * (X - 5.8), 1.8)
        elif 'soccer' in sp or 'football' in sp:
            if la > 40: n += 1; X, Y = la / 2 - 2.5, lb / 2 - 2.5; ln(-X, -Y, X, -Y, .06); ln(-X, Y, X, Y, .06); ln(-X, -Y, -X, Y, .06); ln(X, -Y, X, Y, .06); ln(0, -Y, 0, Y, .06)
        elif 'baseball' in sp or 'softball' in sp:
            p = np.asarray(g.simplify(1.5).exterior.coords)[:-1]; best = None
            for i in range(len(p)):
                u, v = p[i-1] - p[i], p[(i+1) % len(p)] - p[i]; lu, lv = np.hypot(*u), np.hypot(*v); k = abs(u @ v / (lu * lv)); s = min(lu, lv) - k * 60
                if k < .5 and min(lu, lv) > 22 and (best is None or s > best[0]): best = (s, p[i], (u / lu + v / lv) / np.hypot(*(u / lu + v / lv)))
            if best: n += 1; h, d = best[1], best[2]; m = h + d * 15.5; put(DISC, 0, 16.5, *(m - d * .01), *(m + d * .01), 0, 7); put(DISC, 1, 0, *(h + d * 14), *(h + d * 14.02), 0, 8); REC[-1] = REC[-1][:6] + (8.6,) + REC[-1][7:]
    print('courts', n)

def variants(areas, ways, tiles):
    """One byte for every 4 m cell: 1 path is dirt | plaza 0 concrete 1 planks 2 brick 3 asphalt << 1 | pitch 0 asphalt 1 green court 2 blue court 3 turf 4 grass 5 sand 6 rubber << 3 | green 0 lawn 1 wild grass, dry in autumn 2 shrubs and flowers 3 coastal brush on wild ground << 6."""
    A = [[], []]; PL = {1: [], 2: [], 3: []}; PT = {k: [] for k in range(1, 7)}; GR = {1: [], 2: []}; LAWN, BRUSH = [], []
    green = STRtree([g.buffer(-6) for _, g, t in areas if t.get('leisure') in ('park', 'golf_course') and g.area > 25000])
    for _, _, p, t in ways:
        h, s = t.get('highway'), t.get('surface', '')
        if h in ('footway', 'path', 'track', 'cycleway', 'bridleway') and (s in ('dirt', 'ground', 'compacted', 'gravel', 'fine_gravel', 'unpaved', 'woodchips', 'sand', 'earth', 'grass', 'pebblestone') or not s and h in ('path', 'track')): A[0].append(LineString(p).buffer(2.6, quad_segs=2))
        elif h in ('footway', 'path', 'cycleway') and t.get('footway') not in ('sidewalk', 'crossing') and (s == 'asphalt' or not s and green.query(LineString(p), 'intersects').size): PL[3].append(LineString(p).buffer(2.2, quad_segs=2))
        if h == 'pedestrian': k = {'wood': 1, 'brick': 2, 'bricks': 2, 'asphalt': 3}.get(s); PL[k].append(LineString(p).buffer(3.2)) if k else None
    for _, g, t in areas:
        s = t.get('surface', ''); sp = t.get('sport', ''); r = np.hypot(*np.subtract(g.bounds[2:], g.bounds[:2])) if t.get('man_made') == 'pier' else 0; x = int(abs(g.bounds[0]) * 3)
        if t.get('man_made') == 'pier': PL[1 if s == 'wood' or not s and g.area < 2600 else 3 if s == 'asphalt' or not s and g.area > 9000 else 0 or 3 if hsh(x) < .4 else 1].append(g)
        elif t.get('highway') == 'pedestrian' and (k := {'wood': 1, 'brick': 2, 'bricks': 2, 'asphalt': 3}.get(s)): PL[k].append(g)
        if t.get('leisure') in ('pitch', 'track', 'playground'):
            k = 3 if 'turf' in s or 'soccer' in sp and s != 'grass' else 4 if s == 'grass' or 'baseball' in sp or 'softball' in sp or 'soccer' in sp else 5 if s in ('sand', 'dirt', 'compacted') or 'boules' in sp or 'beach' in sp else 6 if s in ('rubber', 'tartan') or t['leisure'] != 'pitch' else (1 if hsh(x, 2) < .6 else 2) if 'tennis' in sp or 'pickleball' in sp else (1 if hsh(x, 2) < .18 else 0); PT[k].append(g) if k else None
        na, lu, le = t.get('natural'), t.get('landuse'), t.get('leisure')
        if na in ('grassland', 'heath', 'wetland') or le == 'nature_reserve' or t.get('name') in WILD: GR[1].append(g)
        elif lu == 'grass' or le in ('golf_course', 'garden', 'pitch', 'playground') or lu in ('cemetery', 'recreation_ground', 'village_green'): LAWN.append(g)
        if na == 'shrubbery' or lu == 'flowerbed' or na == 'scrub' and g.centroid.within(TENDED): GR[2].append(g)
        elif na in ('scrub', 'heath'): BRUSH.append(g)
    W = {t: np.zeros(4096, np.uint8) for t in tiles}; ax = np.arange(64) * CELL
    def burn(gs, v, mask):
        if not gs: return
        for g in gs:
            x0, z0, x1, z1 = g.bounds; shapely.prepare(g)
            for i in range(int(x0 // T), int(x1 // T) + 1):
                for j in range(int(z0 // T), int(z1 // T) + 1):
                    if (i, j) not in W: continue
                    c0, c1 = int(max((x0 - i * T) // CELL, 0)), int(min((x1 - i * T) // CELL, 63)); r0, r1 = int(max((z0 - j * T) // CELL, 0)), int(min((z1 - j * T) // CELL, 63)); X, Z = np.meshgrid(i * T + np.arange(c0, c1 + 1) * CELL, j * T + np.arange(r0, r1 + 1) * CELL); hit = shapely.intersects(g, shapely.box(X, Z, X + CELL, Z + CELL)); idx = (np.arange(r0, r1 + 1)[:, None] * 64 + np.arange(c0, c1 + 1))[hit]; W[i, j][idx] = W[i, j][idx] & ~np.uint8(mask) | v
    burn(A[0], 1, 1)
    for k, g in PL.items(): burn(g, k << 1, 6)
    for k, g in PT.items(): burn(g, k << 3, 56)
    burn(GR[1], 64, 192); burn(LAWN, 0, 192); wild(W); burn(BRUSH, 192, 192); folds(W); burn(GR[2], 128, 192)
    from s3_ground import ground; G = ground(); tree = STRtree(BRUSH)
    for t, w in W.items():          # true woods and groves on the hills keep their floor of leaves and their trees; brush that the city's data calls a wood does not
        if t not in G: continue
        g = G[t][0]['cell']; low = np.zeros(4096, bool); X, Z = np.meshgrid((t[0] * 64 + np.arange(64) + .5) * CELL, (t[1] * 64 + np.arange(64) + .5) * CELL)
        for k in tree.query(shapely.box(X[0, 0] - 2, Z[0, 0] - 2, X[-1, -1] + 2, Z[-1, -1] + 2)): low |= shapely.dwithin(BRUSH[k], shapely.points(X.ravel(), Z.ravel()), 2.9)
        m = (g == 6) & ~low & (w >> 6 != 2); w[m] &= 63
    from scipy import ndimage
    for _, g, t in areas:           # a garage under a square is no car park to those who stand on the square: 192 on such cells is stone, not asphalt
        if t.get('amenity') != 'parking' or t.get('parking') != 'underground': continue
        x0, z0, x1, z1 = g.bounds; shapely.prepare(g)
        for i in range(int(x0 // T), int(x1 // T) + 1):
            for j in range(int(z0 // T), int(z1 // T) + 1):
                if (i, j) not in W or (i, j) not in G: continue
                c = G[i, j][0]['cell'].reshape(64, 64); X, Z = np.meshgrid((i * 64 + np.arange(64)) * CELL, (j * 64 + np.arange(64)) * CELL); hit = shapely.intersects(g, shapely.box(X, Z, X + CELL, Z + CELL)) & ((c == 9) | (c == 255) & ~ndimage.maximum_filter(np.isin(c, (3, 6)), 3)); W[i, j][hit.ravel()] |= 192
    lots(W, G); verges(W, G); banks(W, G, areas); return W
WILD = {'Presidio of San Francisco', 'Bernal Heights Park', 'Corona Heights Park', 'Mount Davidson Park', 'Glen Canyon Park', 'John McLaren Park', 'Bayview Park', 'Tank Hill', 'Kite Hill Open Space', 'Billy Goat Hill', 'Grand View Park', 'Golden Gate Heights Park', 'Hawk Hill Park', 'Rocky Outcrop', 'Edgehill Mountain Open Space', 'Starr King Open Space', 'Lands End', 'Candlestick Point State Recreation Area', 'Yosemite Slough', 'Pier 94 Wetlands', "Heron's Head Park", 'India Basin Open Space', 'Bosworth Street Open Space', 'Dorothy W. Erskine Park', 'Palou Phelps Mini Park', 'Bayshore Heights Park', 'Twin Peaks'}
TENDED = shapely.box(-6400, -700, -500, 700)          # Golden Gate Park and the Panhandle: its brush stands under trees and is watered
def wild(W):
    """Land beyond the city's edge (the Marin side of the Gate): no lawns there."""
    import s3_ground; c = s3_ground.city(); shapely.prepare(c)
    for (i, j), w in W.items():
        if j * T > 4000 or c.contains(shapely.box(i * T, j * T, (i + 1) * T, (j + 1) * T)): continue
        X, Z = np.meshgrid(i * T + (np.arange(64) + .5) * CELL, j * T + (np.arange(64) + .5) * CELL); m = ~shapely.contains_xy(c, X.ravel(), Z.ravel()); w[m] = w[m] & 63 | 64
def lots(W, G):
    """Yards that nobody gardens: round shops, works, offices and sheds, by the water, and wide open lots. 128 asphalt, 192 concrete, 160 a slope of dry weeds."""
    B = [b for b in buildings() if not b['gone'] and b['kind'] != 10]; K = np.array([b['kind'] for b in B]); tree = STRtree([b['g'] for b in B]); shore = S.land().boundary; shapely.prepare(shore); n = 0; from s1_read import dem; from scipy import ndimage; H = dem(); s = np.hypot(*np.gradient(ndimage.gaussian_filter(H, 2.), CELL))
    for t, w in W.items():
        if t not in G: continue
        c = G[t][0]['cell'].reshape(64, 64); green = ndimage.maximum_filter(np.isin(c, (3, 6)), 3); k = np.flatnonzero(((c == 2) | (c == 255) & ~green).ravel() & (w == 0)); whole = (c == 2).ravel()
        if not len(k): continue
        p = shapely.points((t[0] * 64 + k % 64 + .5) * CELL, (t[1] * 64 + k // 64 + .5) * CELL); near = np.full(len(k), -1); a, b = tree.query_nearest(p, max_distance=45., all_matches=False); near[a] = K[b]; sea = shapely.dwithin(shore, p, 130.) if shore.distance(shapely.box(t[0] * T, t[1] * T, (t[0] + 1) * T, (t[1] + 1) * T)) < 130 else np.zeros(len(k), bool)
        hard = np.isin(near, (7, 9, 6)) | (near < 0) | sea; stone = np.isin(near, (4, 5, 8)); w[k[hard]] = 128; w[k[stone & ~hard]] = 192; q = s[((t[1] - J0) * 64 + k // 64).clip(0, s.shape[0] - 1), ((t[0] - I0) * 64 + k % 64).clip(0, s.shape[1] - 1)]; w[k[(hard | stone) & (q > .14) & whole[k]]] = 160; n += hard.sum() + stone.sum()
    print('paved lots', round(n * 16 / 1e4), 'ha')
def verges(W, G):
    """What no one claims is pavement to the city's data. Where that runs on far from any kerb it is a bank or a verge: dry grass and brush. Bit 32: green beyond 3.3 m from the kerb; with 64 the cell is green all over (192: thick brush)."""
    from x_far import Paint, noise; from s1_read import dem; from scipy import ndimage; P = Paint(2.); road = P.mask([stage('covers', None)['road']]); d = ndimage.distance_transform_edt(~road).astype(np.float32) * 2; d = d[:8192, :8192].reshape(4096, 2, 4096, 2); lo, d = d.min((1, 3)), d.mean((1, 3))
    c = np.full((4096, 4096), 10, np.uint8); H = dem(); s = np.hypot(*np.gradient(ndimage.gaussian_filter(H, 2.), CELL)); S4 = np.zeros((4096, 4096), np.float32); at = lambda t: (slice(t[1] * 64 + 2048, t[1] * 64 + 2112), slice(t[0] * 64 + 2048, t[0] * 64 + 2112))
    for t in W:
        if t not in G: continue
        c[at(t)] = G[t][0]['cell'].reshape(64, 64); q = s[(t[1] - J0) * 64:(t[1] - J0) * 64 + 64, (t[0] - I0) * 64:(t[0] - I0) * 64 + 64]
        if q.shape == (64, 64): S4[at(t)] = q
    shops = Paint(4.).mask([b['g'] for b in buildings() if not b['gone'] and b['kind'] in (4, 5, 6, 7, 8)]); town = ndimage.distance_transform_edt(~shops[:4096, :4096]) * 4 < 26; ok = ~town | (S4 > .2)
    deep = (c == 1) & (d > 6.6) & ok; deep = ndimage.binary_opening(deep, iterations=1); some = ndimage.binary_dilation(deep, iterations=2) & ((c == 1) | (c == 255)); full = (c == 1) & (lo > 4.6) & some; z = noise(4096, 9, 43, 3)
    for t, w in W.items():
        a, f, k = some[at(t)].ravel(), full[at(t)].ravel(), z[at(t)].ravel(); w[a & (w >> 3 & 7 == 0)] |= 32; w[f] = w[f] & 63 | np.where(k[f] > .5, 192, 64).astype(np.uint8)
    print('verges', round(some.sum() * 16 / 1e4), 'ha')
def banks(W, G, areas):
    """Steep grass that belongs to no park has no sprinklers: dry grass, and brush where the noise says so."""
    from x_far import noise; from s1_read import dem; from scipy import ndimage; H = dem(); s = np.hypot(*np.gradient(ndimage.gaussian_filter(H, 1.6), CELL)); z = noise(4096, 6, 47, 3); n = 0
    kept = [g for _, g, t in areas if t.get('leisure') in ('park', 'golf_course', 'garden', 'pitch', 'playground', 'dog_park', 'track') or t.get('landuse') in ('cemetery', 'recreation_ground') or t.get('amenity') in ('school', 'university', 'college')]; tree = STRtree(kept)
    for t, w in W.items():
        if t not in G: continue
        c = G[t][0]['cell'].reshape(64, 64); q = s[(t[1] - J0) * 64:(t[1] - J0) * 64 + 64, (t[0] - I0) * 64:(t[0] - I0) * 64 + 64]
        if q.shape != (64, 64): continue
        m = (c == 3) & (q > .24)
        if not m.any(): continue
        m = ndimage.binary_dilation(m, iterations=2) & ((c == 3) | (c == 255) & ~ndimage.maximum_filter(c == 2, 3)) & (w.reshape(64, 64) >> 6 == 0); r, k = np.nonzero(m); p = shapely.points((t[0] * 64 + k + .5) * CELL, (t[1] * 64 + r + .5) * CELL)
        a, _ = tree.query(p, 'within'); free = np.ones(len(p), bool); free[a] = False; r, k = r[free], k[free]; i = r * 64 + k; w[i] = w[i] & 63 | np.where(z[t[1] * 64 + 2048 + r, t[0] * 64 + 2048 + k] > .35, 192, 64).astype(np.uint8); n += len(i)
    print('banks', round(n * 16 / 1e4), 'ha')
def folds(W):
    """Brush keeps to the hollows and to slopes that look north; ridges and sunny sides carry grass."""
    from s1_read import dem; from x_far import noise; from scipy import ndimage; H = dem()[:(J1 - J0) * 64, :(I1 - I0) * 64]; n = max(H.shape); a = ndimage.gaussian_filter(H, 3.); hol = np.clip((ndimage.gaussian_filter(H, 9.) - a) / 1.1, -1, 1); north = np.clip(-np.gradient(a, CELL, axis=0) * -2.2, -.6, .6); z = noise(n, 14, 41, 3)[:H.shape[0], :H.shape[1]] * .26; k = hol * .55 + north * .5 + z
    for (i, j), w in W.items():
        r, c = (j - J0) * 64, (i - I0) * 64; v = k[r:r+64, c:c+64]
        if v.shape != (64, 64): continue
        v = v.ravel(); g = w >> 6; w[(g == 1) & (v > .42)] |= 192; thin = (g == 3) & (v < -.12); w[thin] = w[thin] & 63 | 64

def spread(have):
    """Every record goes to all tiles it touches, cut to what lies near them."""
    tiles = {tuple(t): [] for t in have}; M = 24.
    for x0, z0, x1, z1, t, what, hw, w3, rank in REC:
        wide = max(hw) if isinstance(hw, tuple) else hw; m = wide + (2.4 if t in (RAMP, KERB) else 4.0 if t == BED else .3); L = np.hypot(x1 - x0, z1 - z0)
        for i in range(int((min(x0, x1) - m) // T), int((max(x0, x1) + m) // T) + 1):
            for j in range(int((min(z0, z1) - m) // T), int((max(z0, z1) + m) // T) + 1):
                r = tiles.get((i, j))
                if r is None: continue
                a, b = 0., 1.; dx, dz = x1 - x0, z1 - z0; bx, bz = i * T, j * T
                for p, d, o in ((x0, dx, bx), (z0, dz, bz)):
                    if abs(d) > 1e-6: u, v = sorted(((o - M - p) / d, (o + T + M - p) / d)); a, b = max(a, u), min(b, v)
                    elif not o - M < p < o + T + M: b = -1
                if b <= a: continue
                if t in (SYM, DISC) or L < M: a, b = 0., 1.
                ph = w3
                if a > 0:
                    if t in (LINE, DOUBLE, TRACK): per = (w3 >> 24) * 5 or 65536; ph = w3 & ~65535 | int(round((w3 & 65535) + a * L * 100)) % per
                    elif t == BED: ph = w3 & 0xffffff | int((w3 >> 24) + a * L * 2) % 256 << 24
                enc = lambda v, o: int(np.clip(round((v - o + 32) * 200), 0, 65535)); w2 = t | what << 8 | (u8(hw[0] * 10) << 16 | u8(hw[1] * 10) << 24 if t == BED else min(int(round(hw * 1000)), 65535) << 16)
                r.append((rank, enc(x0 + dx * a, bx) | enc(z0 + dz * a, bz) << 16, enc(x0 + dx * b, bx) | enc(z0 + dz * b, bz) << 16, w2, ph))
    return tiles
def write(areas, ways):
    tiles = spread(json.load(open(os.path.join(OUT, 'index.json')))['tiles']); V = variants(areas, ways, tiles); run, rec, var = [], [], []
    for (i, j), r in sorted(tiles.items()):
        r.sort(key=lambda v: v[0]); v = V[i, j]; run += [i, j, len(rec), len(r), len(var) if v.any() else -1]; rec += [q[1:] for q in r]
        if v.any(): var.append(v)
    n = save(np.array(rec, np.uint32), run, np.concatenate(var)); print('records', len(rec), 'most in a tile', max(len(r) for r in tiles.values()), 'variants', len(var), 'MB', n / 1e6)
def save(R, run, var):
    """What compresses well: every start as the way from the last end, every end as the way from its start, bytes of a kind together."""
    ax, az, bx, bz = [v.astype(np.uint16) for v in (R[:, 0] & 65535, R[:, 0] >> 16, R[:, 1] & 65535, R[:, 1] >> 16)]; planes = {}
    def way(name, a, b): d = (a - b).astype(np.int16); z = ((d.astype(np.int32) << 1) ^ (d.astype(np.int32) >> 15)).astype(np.uint16); planes[name] = np.concatenate([z & 255, z >> 8]).astype(np.uint8)
    way('ax', ax, np.r_[np.uint16(0), bx[:-1]]); way('az', az, np.r_[np.uint16(0), bz[:-1]]); way('bx', bx, ax); way('bz', bz, az); planes['w'] = np.concatenate([(R[:, c] >> s & 255) for c in (2, 3) for s in (0, 8, 16, 24)]).astype(np.uint8)
    return pack(os.path.join(ROOT, 'public', 'ground', 'marks.bin'), {}, dict(run=np.array(run, np.int32), **planes, var=var))
def read_marks():
    """(run, w0..w3) again, for looking things up."""
    _, a = unpack(os.path.join(ROOT, 'public', 'ground', 'marks.bin')); n = len(a['ax']) // 2; un = lambda k: (lambda z: ((z >> 1) ^ -(z & 1)) & 65535)(a[k][:n].astype(np.int32) | a[k][n:].astype(np.int32) << 8); W = a['w'].reshape(8, n).astype(np.uint32); X = []
    for k, m in (('ax', 'bx'), ('az', 'bz')): p, d = un(k).astype(np.int64), un(m).astype(np.int64); e = np.cumsum(p + d) & 65535; X.append(((e - d) & 65535, e))
    return a['run'].reshape(-1, 5), (X[0][0] | X[1][0] << 16), (X[0][1] | X[1][1] << 16), sum(W[k] << 8 * k for k in range(4)), sum(W[4 + k] << 8 * k for k in range(4))
if __name__ == '__main__':
    fl = set(); idx = {}
    _, E0, _ = S.graph(); f0 = [k for k, e in enumerate(E0) if not (e['bridge'] or e['tunnel'] or e['c'] == 0 and e['layer'] > 0)]; fl = set(f0); idx = {k: i for i, k in enumerate(f0)}; main()
