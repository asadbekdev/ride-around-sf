"""How real buildings look -> src/features/blocks/seen.json. Two parts:
 looks + seen: buildings somebody has seen on an open picture (every pipeline/seen/*.json, format in docs/blocks.md), matched by a point inside the footprint, never by number;
 facts: for all others what the assessor's roll says they are (flats, hotels, masonry or wood), where kind and style alone would draw them wrong. A number for each: code + 8 * (x + 512 * z), x and z in half metres from the tile's corner.
 python pipeline/x_seen.py            writes the file and says what it did (--list: every entry and its building)"""
import sys, glob, collections, zlib
from common import *
from shapely import STRtree, points
from shapely.geometry import Point, Polygon
HOUSES, BLOCKS = (0, 1, 2, 3), (4, 5, 6, 7, 8); NAMES = ['victorian', 'stucco', 'box', 'modern flats', 'old office', 'tower', 'shop', 'works', 'civic', 'shed', 'roof']
B = pickle.load(open(f'{STAGE}/buildings.pkl', 'rb')); G = [b['g'] for b in B]; TREE = STRtree(G)
real = json.load(open(f'{ROOT}/src/features/blocks/real.json')); OWN = [Polygon(list(zip(e[3::2], e[4::2]))) for e in real['own'] if len(e) > 8]; OT = STRtree(OWN)
WORDS = {'use': 'flats hotel office shop church school garage house civic works', 'ground': 'shops garage stoop lobby blank', 'mat': 'stucco clapboard shingle brick stone concrete tile glass terracotta metal', 'type': 'sash casement steel fixed arched ribbon',
         'form': 'square slanted round none', 'corner': 'square|cut|round bay|turret', 'cornice': 'none simple bracketed heavy', 'roof': 'flat gable mansard tile'}; WORDS = {k: v.split('|') if '|' in v else v.split() for k, v in WORDS.items()}
hexa = lambda s: isinstance(s, str) and len(s) == 7 and s[0] == '#' and all(c in '0123456789abcdefABCDEF' for c in s[1:])
def check(e):
    """What is wrong with an entry; wrong parts are left out, a wrong place drops it."""
    bad = []
    def word(d, k, name):
        if d.get(k) is not None and d[k] not in WORDS[name]: bad.append(f'{k} "{d[k]}"'); d.pop(k)
    for k in ('use', 'ground', 'corner', 'cornice', 'roof'): word(e, k, k)
    for k in ('wall', 'base'):
        if isinstance(e.get(k), dict):
            word(e[k], 'mat', 'mat')
            if e[k].get('hex') and not hexa(e[k]['hex']): bad.append(f'{k} hex'); e[k].pop('hex')
        elif e.get(k) is not None: bad.append(k); e.pop(k)
    for k, n in (('windows', 'type'), ('bays', 'form')):
        if isinstance(e.get(k), dict): word(e[k], n, n)
        elif e.get(k) is not None: bad.append(k); e.pop(k)
    for k in ('trim', 'awning', 'recess'):
        if e.get(k) and not hexa(e[k]): bad.append(k); e.pop(k)
    return bad
def centre(g): p = g.centroid; return p if g.contains(p) else g.representative_point()
def look(e, b, china):
    """The short form the game reads, see Look in seen.ts. m = who draws it: h houses, a masonry and flats (apart), else the renderer of its kind k."""
    w, bs, win, by = e.get('wall') or {}, e.get('base') or {}, e.get('windows') or {}, e.get('bays') or {}; L = {}
    def put(k, v):
        if v is not None: L[k] = v
    put('mt', w.get('mat')); put('w', w.get('hex')); put('bm', bs.get('mat')); put('b', bs.get('hex')); put('t', e.get('trim')); put('rc', e.get('recess')); put('wt', win.get('type')); put('f', win.get('frame') if hexa(win.get('frame')) else None); put('x', win.get('across')); put('by', by.get('form')); put('n', by.get('n'))
    put('cn', e.get('corner')); put('c', e.get('cornice')); put('r', e.get('roof')); put('a', e.get('awning')); put('g', e.get('ground')); put('l', int(e['levels']) if e.get('levels') else None); put('y', e.get('year'))
    put('mu', 1 if e.get('mural') else None)
    if 'fire_escape' in e: L['e'] = 1 if e['fire_escape'] else 0
    if china and e.get('roof') == 'tile': s = (e.get('what') or '').lower() + (e.get('note') or '').lower(); L['p'] = 3 if 'balconies' in s else 2 if any(w in s for w in ('balcon', 'associat', 'pagoda', 'family', 'benevol', 'lodge')) else 1
    use, lv, h, k, y = e.get('use'), e.get('levels') or 0, b['h'], b['kind'], e.get('year') or b['y'] or 0; wood = w.get('mat') in ('clapboard', 'shingle'); late = win.get('type') in ('fixed', 'ribbon') or w.get('mat') in ('glass', 'metal'); g = b['g']; wide = g.minimum_rotated_rectangle.exterior.coords; short = min(math.dist(wide[0], wide[1]), math.dist(wide[1], wide[2])) if len(wide) > 3 else 9
    if L.get('p') and h <= 40 and (e.get('corner') == 'turret' or use not in ('church', 'school', 'works', 'garage')): L['m'] = 'a'; L['k'] = 4
    elif use in ('church', 'school', 'works', 'garage') or use == 'civic' and L.get('p') is None and (h < 9 or late): L['k'] = {'church': 8, 'school': 8, 'civic': 8}.get(use, 7)
    elif use == 'office' and (h > 40 or late): L['k'] = k if k in (4, 5) else 4 if y < 1945 else 5
    elif late and y > 1945 or h > 62: L['k'] = (3 if y > 1975 else 2) if k in HOUSES and h <= 30 else k if k == 4 or k == 6 and h <= 24 else 5
    elif use in ('flats', 'house', 'hotel') and h <= 17.5 and not (e.get('corner') in ('round bay', 'turret') and h > 8.5) and (wood or k in HOUSES and w.get('mat') in ('stucco', None) and (short < 8.5 or lv and lv < 3) and L.get('p') is None): L['m'] = 'h'; L['k'] = 0 if wood or k == 0 or by.get('form') == 'slanted' and e.get('cornice') in ('bracketed', 'heavy') else 1
    elif use == 'shop' and (lv == 1 or h < 6): L['k'] = 6
    elif use: L['m'] = 'a'; L['k'] = 4
    return L
def coat(a, b):
    """Colours of a side seen in another coat than the leading one. Two pictures of one wall differ by sun and shade alone (measured: up to 35 of 255 over the three colours), so only a plain difference counts."""
    p, q = ((e.get('wall') or {}).get('hex') for e in (a, b))
    if not p or not q or math.dist(*([int(c[k:k + 2], 16) for k in (1, 3, 5)] for c in (p, q))) < 70: return None
    w, s = b['wall'], b.get('base') or {}; return {k: v for k, v in (('mt', w.get('mat')), ('w', q), ('bm', s.get('mat')), ('b', s.get('hex')), ('t', b.get('trim')), ('a', b.get('awning')), ('mu', 1 if b.get('mural') else None)) if v is not None}
def main():
    T0 = time.time(); files = sorted(glob.glob(f'{ROOT}/pipeline/seen/*.json')); E = []; miss = []; bads = []
    for f in files:
        name = os.path.basename(f)
        try: l = json.load(open(f))
        except ValueError as x: print(f'!! {name} is not JSON: {x}'); continue
        for k, e in enumerate(l):
            tag = f'{name}[{k}] {e.get("what", "")[:60]}'
            try: la, lo = map(float, e['at']); assert 37.6 < la < 37.9 and -122.6 < lo < -122.3
            except Exception: miss.append(tag + ': no place'); continue
            b = check(e)
            if b: bads.append(f'{tag}: {", ".join(b)}')
            x, z = map(float, project(lo, la)); E.append((str(e.get('seen', '')), float(e.get('sure', .5)), tag, e, x, z))
    # one building, one look: the newest entry leads; an entry for another side adds that side's bays and windows, and its colours if it plainly wears another coat
    hit = collections.defaultdict(list); xz = points([[e[4], e[5]] for e in E]); at = collections.defaultdict(list)
    for q, i in zip(*TREE.query(xz, predicate='within')): at[q].append(i)
    for q, (seen, sure, tag, e, x, z) in enumerate(E):
        c = [i for i in at[q] if not B[i].get('gone') and B[i]['kind'] != 10 and B[i]['h'] > 2.5]
        if not c:
            near = [(G[i].distance(Point(x, z)), i) for i in TREE.query(Point(x, z).buffer(1.5)) if not B[i].get('gone') and B[i]['h'] > 2.5]
            if near and min(near)[0] < 1.5: c = [min(near)[1]]
        if not c: miss.append(f'{tag} at {e["at"]}'); continue
        i = max(c, key=lambda i: B[i]['h']); hit[i].append((seen, sure, tag, e))
    looks, rows, kept = {}, [], []; moved = collections.Counter(); taken = set()
    for i, l in sorted(hit.items()):
        b = B[i]; p = centre(G[i])
        if any(OWN[j].contains(p) for j in OT.query(p)): kept += [t for _, _, t, _ in l]; taken.add(i); continue
        l.sort(key=lambda r: (not r[2].startswith('sides.json'), r[0], r[1]), reverse=True); lead = l[0][3]; first = {k: v for k, v in lead.items()}
        for _, _, _, e in l[1:]:
            if e.get('front') is None or e.get('front') == lead.get('front'):
                for k, v in e.items(): first.setdefault(k, v)
        lon, lat = first['at'][1], first['at'][0]; china = 37.7895 < lat < 37.7985 and -122.4105 < lon < -122.4035; L = look(first, b, china); sides = []
        for _, _, _, e in [r for r in l if r[3].get('front') is not None]:
            if len(l) > 1 or e.get('front') is not None: s = {'d': int(e['front'])}; by, wi = e.get('bays') or {}, e.get('windows') or {}; s.update({k: v for k, v in (('by', by.get('form')), ('n', by.get('n')), ('x', wi.get('across'))) if v is not None}); two = e is not lead and e.get('front') != lead.get('front') and coat(lead, e); s.update(two or {}); sides.append(s)
        if sides: L['s'] = sides
        # parts of one building wear the same
        same = [i] + ([j for j in TREE.query(G[i].buffer(.5)) if j != i and B[j].get('part') and B[j].get('own') is not None and B[j].get('own') == b.get('own')] if b.get('part') else [])
        for j in same:
            if j != i and j in hit: continue
            key = json.dumps(L, sort_keys=True); n = looks.setdefault(key, len(looks)); q = centre(G[j]); rows += [round(q.x, 1), round(q.y, 1), n]; taken.add(j); moved[(B[j]['kind'], L.get('m') or '', L.get('k', B[j]['kind']))] += 1
    # facts for the rest
    par = pickle.load(open(f'{STAGE}/parcels.pkl', 'rb')); roll = {r['parcel_number']: r for r in json.load(gzip.open(f'{RAW}/heights_roll.json.gz'))}; PT = STRtree([p[1] for p in par]); reps = [centre(g) for g in G]; ow = {}
    for q, p in zip(*PT.query(reps, predicate='within')): ow.setdefault(q, p)
    num = lambda v: float(v) if v not in (None, '') else 0.; facts = collections.defaultdict(list); why = collections.Counter(); near = collections.Counter(); start = Point(*map(float, project(-122.4095, 37.7925)))
    for i, b in enumerate(B):
        if i in taken or b.get('gone') or b.get('part') or b.get('name') and b['kind'] in (4, 5, 8) or i not in ow or b['kind'] not in (0, 1, 4, 6): continue
        r = roll.get(par[ow[i]][0]); k, h, y = b['kind'], b['h'], b['y'] or 0
        if not r or any(OWN[j].contains(reps[i]) for j in OT.query(reps[i])): continue
        c, con, lv, un = r.get('property_class_code') or '', r.get('construction_type') or '', num(r.get('number_of_stories')), num(r.get('number_of_units')); y = y or int(num(r.get('year_property_built'))); home = c[:1] in 'AHFZ' and c != '' or c in ('RH', 'AC', 'DA', 'TIC'); rnd = zlib.crc32(f'{par[ow[i]][0]}'.encode()) % 1000 / 1000
        x, z = reps[i].x, reps[i].y; china = 1850 < 0 or 37.7895 < unproject(x, z)[1] < 37.7985 and -122.4100 < unproject(x, z)[0] < -122.4035; code = 0
        if not 1895 <= y <= 1948 or b['g'].area < 45 or h > 62: continue
        brick = rnd < ((.62 if y < 1916 else .4 if y < 1926 else .16) if con in 'ABC' and con else .06 if con == 'D' else .2)
        if k == 4 and (home or c == 'C' and china): code = 5 if con == 'D' and h <= 16.5 else 1 if brick else 2
        elif k == 6 and h >= 8.5 and home and h <= 40: code = 5 if con == 'D' and h <= 16.5 else 1 if brick else 2
        elif k == 6 and h >= 9.5 and lv >= 3 and y <= 1930 and china: code = 1 if rnd < .7 else 2
        elif k in (0, 1) and con == 'C' and lv >= 3 and (un >= 3 or home) and h >= 9 and y >= 1900: code = 1 if rnd < (.75 if y < 1920 else .4) else 2
        elif k in (0, 1) and h > 17: code = 1 if brick else 2
        if code == 5 and (y >= 1922 or rnd > .8): code = 6
        if not code: continue
        ti, tj = math.floor(x / T), math.floor(z / T); facts[f'{ti}_{tj}'].append(code + 8 * (int((x - ti * T) * 2) + 512 * int((z - tj * T) * 2))); w = {1: 'brick flats', 2: 'plaster flats', 5: 'wooden flats', 6: 'plaster house'}[code]; why[(NAMES[k], w)] += 1; near[(NAMES[k], w)] += start.distance(reps[i]) < 700
    out = f'{ROOT}/src/features/blocks/seen.json'
    with open(out, 'w') as f: f.write('{"looks":[\n' + ',\n'.join(looks) + '],\n"seen":' + json.dumps(rows, separators=(',', ':')) + ',\n"facts":' + json.dumps({k: sorted(v) for k, v in sorted(facts.items())}, separators=(',', ':')) + '}\n')
    print(f'{len(E)} entries in {len(files)} files -> {len(rows) // 3} buildings, {len(looks)} looks; {os.path.getsize(out) / 1024:.0f} KB, {len(gzip.compress(open(out, "rb").read())) / 1024:.0f} KB packed; {time.time() - T0:.0f} s')
    print('who draws them now:', ', '.join(f'{NAMES[a]} -> {NAMES[k] if m != "a" else "flats and masonry"} {n}' for (a, m, k), n in moved.most_common()))
    print(f'facts for {sum(why.values())} others ({sum(near.values())} within 700 m of the start):', ', '.join(f'{a} -> {w} {n} ({near[(a, w)]})' for (a, w), n in why.most_common()))
    for t, l in (('kept their own look (x_downtown.py)', kept), ('parts not understood, left out', bads), ('HIT NO BUILDING', miss)):
        if l: print(f'{t}: {len(l)}'); [print('  ', q) for q in l]
    if '--list' in sys.argv:
        for i, l in sorted(hit.items()): print(i, NAMES[B[i]['kind']], round(B[i]['h'], 1), [r[2] for r in l])
main()
