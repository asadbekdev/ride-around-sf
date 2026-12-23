"""Which shops stand at which street front today: public/shops/shops.bin, read by src/features/shops/list.ts.
  1 places   every shop, restaurant, bank, gym, hotel .. of the street map, points and outlines (raw/sf.osm.pbf), each as one of our own TRADES, with its name (`called()`: the business as it is known, never a doctor's or lawyer's own name) and what is cooked there (FOODS)
  2 fronts   the street wall each belongs to, by the walls of public/world/tiles, the address' street and the distance; what lies deep inside or upstairs is left out
  3 register the city's register of businesses (DataSF g8m3-pdis): kind of business, position, first and last day, nothing else. It closes what is gone and adds what the map lacks, but only where there is a commercial front already
Run again after the city was rebuilt, or whenever the list should be fresh:  .venv/bin/python pipeline/x_shops.py [fetch]      (fetch = ask for the register anew; for a newer street map delete raw/sf.osm.pbf and run pipeline/fetch.py osm)
Then pipeline/x_tags.py and pipeline/x_market.py, which look at the fronts."""
import sys, re, collections, difflib
import shapely, osmium, requests
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from common import *
PUB = os.path.join(ROOT, 'public', 'shops'); REG = os.path.join(RAW, 'shops', 'register.json.gz'); TODAY = '2026-12-22'
# the first sixteen are those of the tiles (s4_buildings.py); the same list stands in src/features/shops/list.ts
TRADES = ['', 'cafe', 'restaurant', 'bar', 'grocery', 'clothes', 'beauty', 'laundry', 'bakery', 'bank', 'books', 'general', 'pharmacy', 'hotel', 'bike', 'flowers',
          'coffee', 'lunch', 'boba', 'sweets', 'super', 'gym', 'phone', 'clinic', 'optician', 'cannabis', 'post', 'cowork', 'office', 'gallery', 'pet', 'hardware', 'gift', 'home', 'jewelry', 'deli', 'wine', 'cleaner', 'studio', 'tattoo', 'auto', 'vacant']
N = {t: k for k, t in enumerate(TRADES)}
SHOP = {'convenience': 'grocery', 'greengrocer': 'grocery', 'grocery': 'grocery', 'kiosk': 'grocery', 'tobacco': 'grocery', 'e-cigarette': 'grocery', 'newsagent': 'grocery', 'farm': 'grocery', 'supermarket': 'super', 'wholesale': 'super', 'department_store': 'clothes',
        'alcohol': 'wine', 'wine': 'wine', 'beverages': 'wine', 'deli': 'deli', 'butcher': 'deli', 'seafood': 'deli', 'cheese': 'deli', 'dairy': 'deli', 'pasta': 'deli', 'food': 'deli', 'spices': 'deli', 'health_food': 'deli',
        'clothes': 'clothes', 'shoes': 'clothes', 'boutique': 'clothes', 'fashion_accessories': 'clothes', 'fashion': 'clothes', 'bag': 'clothes', 'leather': 'clothes', 'second_hand': 'clothes', 'charity': 'clothes', 'fabric': 'clothes', 'baby_goods': 'clothes', 'sewing': 'clothes', 'outdoor': 'clothes', 'sports': 'clothes', 'tailor': 'cleaner', 'shoe_repair': 'cleaner',
        'jewelry': 'jewelry', 'watches': 'jewelry', 'pawnbroker': 'jewelry', 'hairdresser': 'beauty', 'beauty': 'beauty', 'massage': 'beauty', 'cosmetics': 'beauty', 'perfumery': 'beauty', 'nails': 'beauty', 'hairdresser_supply': 'beauty', 'tattoo': 'tattoo', 'psychic': 'tattoo', 'piercing': 'tattoo', 'laundry': 'laundry', 'dry_cleaning': 'cleaner',
        'bakery': 'bakery', 'pastry': 'bakery', 'confectionery': 'sweets', 'chocolate': 'sweets', 'ice_cream': 'sweets', 'tea': 'boba', 'coffee': 'cafe', 'books': 'books', 'music': 'books', 'video': 'books', 'comics': 'books', 'stationery': 'gift', 'gift': 'gift', 'toys': 'gift', 'games': 'gift', 'craft': 'gift', 'party': 'gift', 'souvenir': 'gift', 'candles': 'gift', 'art_supplies': 'gift', 'variety_store': 'gift', 'collector': 'gift', 'model': 'gift', 'hobby': 'gift', 'religion': 'gift', 'erotic': 'gift',
        'chemist': 'pharmacy', 'medical_supply': 'pharmacy', 'herbalist': 'general', 'funeral_directors': 'office', 'nutrition_supplements': 'pharmacy', 'bicycle': 'bike', 'scooter': 'bike', 'florist': 'flowers', 'garden_centre': 'flowers', 'mobile_phone': 'phone', 'electronics': 'phone', 'computer': 'phone', 'hifi': 'phone', 'camera': 'phone', 'appliance': 'home', 'telecommunication': 'phone', 'optician': 'optician', 'hearing_aids': 'optician', 'cannabis': 'cannabis',
        'copyshop': 'post', 'outpost': 'post', 'storage_rental': 'post', 'printing': 'post', 'art': 'gallery', 'frame': 'gallery', 'antiques': 'gallery', 'photo': 'gallery', 'pet': 'pet', 'pet_grooming': 'pet', 'hardware': 'hardware', 'doityourself': 'hardware', 'paint': 'hardware', 'trade': 'hardware', 'locksmith': 'hardware', 'electrical': 'hardware', 'tool_hire': 'hardware', 'glaziery': 'hardware', 'building_materials': 'hardware', 'plumbing': 'hardware',
        'furniture': 'home', 'interior_decoration': 'home', 'bed': 'home', 'houseware': 'home', 'kitchen': 'home', 'carpet': 'home', 'bathroom_furnishing': 'home', 'lighting': 'home', 'tiles': 'home', 'flooring': 'home', 'curtain': 'home', 'window_blind': 'home', 'fireplace': 'home', 'travel_agency': 'office', 'ticket': 'office', 'lottery': 'office', 'estate_agent': 'office', 'insurance': 'office', 'tax': 'office', 'money_lender': 'office',
        'car_repair': 'auto', 'car_parts': 'auto', 'tyres': 'auto', 'motorcycle': 'auto', 'motorcycle_repair': 'auto', 'car': 'home', 'vacant': 'vacant'}
AMEN = {'cafe': 'cafe', 'ice_cream': 'sweets', 'restaurant': 'restaurant', 'fast_food': 'lunch', 'food_court': 'lunch', 'bar': 'bar', 'pub': 'bar', 'nightclub': 'bar', 'biergarten': 'bar', 'stripclub': 'bar', 'bank': 'bank', 'bureau_de_change': 'bank', 'money_transfer': 'office', 'payment_centre': 'office', 'pharmacy': 'pharmacy', 'dentist': 'clinic', 'doctors': 'clinic', 'clinic': 'clinic', 'veterinary': 'clinic', 'post_office': 'post', 'coworking_space': 'cowork',
        'dojo': 'studio', 'music_school': 'studio', 'language_school': 'studio', 'training': 'studio', 'prep_school': 'studio', 'driving_school': 'studio', 'dancing_school': 'studio', 'childcare': 'studio', 'kindergarten': 'studio', 'studio': 'studio', 'arts_centre': 'gallery', 'internet_cafe': 'phone', 'car_rental': 'office', 'animal_grooming': 'pet', 'animal_boarding': 'pet', 'car_wash': 'auto'}
OFFICE = {'coworking': 'cowork', 'estate_agent': 'office', 'insurance': 'office', 'tax_advisor': 'office', 'travel_agent': 'office', 'employment_agency': 'office', 'moving_company': 'office', 'accountant': 'office', 'financial': 'office', 'financial_advisor': 'office', 'lawyer': 'office', 'property_management': 'office'}
LUNCH = {'sandwich', 'salad', 'poke', 'bowl', 'juice', 'wrap', 'soup', 'bagel', 'hot_dog', 'smoothie'}
UPSTAIRS = {'clinic', 'office', 'cowork', 'studio', 'gym', 'beauty', 'gallery', 'tattoo', 'post'}      # what may well be on a floor above
def trade(t):
    """Our trade of a place on the map, '' = not a shop."""
    a, s, c = t.get('amenity', ''), t.get('shop', ''), set(re.split(r'[;, ]+', t.get('cuisine', '')))
    if t.get('tourism') in ('hotel', 'hostel', 'motel'): return 'hotel'
    if s in ('mall', 'no'): return ''
    if a in ('cafe', 'restaurant', 'fast_food') and c & {'bubble_tea', 'boba'}: return 'boba'
    if a == 'cafe' and c & {'ice_cream', 'frozen_yogurt', 'dessert'} or a == 'fast_food' and c & {'ice_cream', 'frozen_yogurt', 'donut', 'dessert'}: return 'sweets'
    if a == 'restaurant' and c & LUNCH and len(c) == 1: return 'lunch'
    if a in ('cafe', 'bar') or a in AMEN and not s: return 'bakery' if a == 'cafe' and s in ('bakery', 'pastry') else 'bank' if a == 'bank' else AMEN[a]
    if s: return SHOP.get(s, 'general')
    if a in AMEN: return AMEN[a]
    if t.get('healthcare') in ('dentist', 'doctor', 'clinic', 'physiotherapist', 'alternative', 'chiropractor', 'optometrist', 'psychotherapist'): return 'clinic'
    if t.get('leisure') in ('fitness_centre', 'sports_centre') and t.get('access') != 'private': return 'gym'
    if t.get('leisure') in ('dance', 'escape_game', 'amusement_arcade', 'hackerspace'): return 'studio'
    if t.get('tourism') == 'gallery': return 'gallery'
    if t.get('office') in OFFICE: return OFFICE[t['office']]
    if t.get('craft'): return 'studio' if t['craft'] in ('photographer', 'pottery', 'jeweller') else 'cleaner' if t['craft'] in ('tailor', 'shoemaker', 'dressmaker') else 'hardware' if t['craft'] in ('key_cutter', 'locksmith', 'electrician', 'plumber', 'glaziery') else ''
    gone = next((v for k, v in t.items() if re.match(r'(disused|was|abandoned|closed):(shop|amenity)$', k)), None)
    return 'vacant' if gone and (gone in SHOP or gone in AMEN or gone == 'yes') else ''
def floor(t):
    """Is it upstairs, or in the basement?"""
    l = re.findall(r'-?\d+', t.get('level', '')); f = re.findall(r'\d+', t.get('addr:floor', '')); u = re.findall(r'\d+', t.get('addr:unit', '') + ' ' + t.get('addr:suite', ''))
    return bool(l and min(map(int, l)) > 1 or l and max(map(int, l)) < 0 or f and int(f[0]) > 1 or u and 200 <= int(u[0]) < 10000)
# what is cooked there, the first of a place's cuisines that is in this list; the words for it stand in src/features/shops/names.ts (COOKS), in the same order
FOODS = ['', 'coffee_shop', 'chinese', 'mexican', 'sandwich', 'pizza', 'japanese', 'burger', 'italian', 'american', 'bubble_tea', 'sushi', 'vietnamese', 'thai', 'indian', 'seafood', 'mediterranean', 'korean', 'chicken', 'breakfast', 'ice_cream', 'salad', 'juice', 'french', 'noodle', 'donut', 'barbecue', 'tea', 'ramen', 'hawaiian', 'filipino', 'bagel', 'peruvian', 'salvadoran', 'steak_house', 'dessert', 'wings', 'greek', 'pastry', 'brunch', 'pasta', 'curry', 'spanish', 'burmese', 'pakistani', 'dim_sum', 'hotpot', 'latin_american', 'burrito', 'nepalese', 'poke', 'german', 'crepe', 'dumpling', 'middle_eastern', 'tapas', 'kebab', 'turkish', 'southern', 'brazilian', 'ethiopian', 'cantonese', 'moroccan', 'taiwanese', 'irish', 'persian', 'pho', 'tacos', 'fish_and_chips', 'deli']
def food(t): return next((FOODS.index(c) for c in re.split(r'[;, ]+', t.get('cuisine', '').lower()) if c in FOODS[1:]), 0)
TITLE = re.compile(r"\b(D\.? ?D\.? ?S|M\.? ?D|D\.? ?M\.? ?D|O\.? ?D|Ph\.? ?D|L\.? ?Ac|Esq|Dr|D\.? ?C|D\.? ?P\.? ?M|D\.? ?O|LMFT|MFT|LCSW|PsyD|CPA|DVM|Attorney|Notary|Agent)\b|Law (Offices?|Firm)|Associates|Insurance - ", re.I)
HOUSE = re.compile(r"[&+\d]|'s\b|\b(the|of|and|a|la|el|sf|dent\w*|smile\w*|clinic\w*|medic\w*|health\w*|care|center|centre|group|hospital|\w*therapy|wellness|acupunc\w*|chiro\w*|ortho\w*|pet\w*|vet\w*|animal\w*|eye\w*|optic\w*|vision|surg\w*|skin|spa|lab\w*|bank|realty|real|estate|propert\w*|insurance|travel\w*|tours?|tax\w*|financial|capital|legal|law|services?|agency|company|co|inc|llc|corp\w*|office\w*|studios?|school|academy|dance|music|yoga|pilates|arts?|martial|kids?|child\w*|pre\w*school|learning|montessori|day|language|education\w*|institute|club|gym|bikram|karate|jiu|judo|boxing|ballet|piano|guitar|photo\w*|print\w*|design\w*|san|francisco|bay|city|golden|gate|pacific|mission|castro|marina|sunset|richmond|noe|union|market|street|west|east|north|south|american|chinese|international|planned|kaiser|sutter|ucsf|one|carbon|urgent)\b", re.I)
# a first name in front of a surname: with a practice or an office that is a person ("Herbert Wong Optometry")
FIRST = re.compile(r"\b(?:Drs?\.?|Doctor|Ann|Anna|Arthur|Carol|David|Fred|Frank|George|Herbert|Irene|James|Jeffrey|Jessica|Jimmy|John|Karen|Kevin|Laina|Larry|Lawrence|Linda|Lisa|Mark|Mary|Michael|Mike|Nelson|Paul|Peter|Richard|Robert|Scott|Stephen|Steven|Susan|Thomas|Tony|William|Gong Hui) (?:[A-Z]\. ?)?[A-Z][a-z]+|^(?:[A-Z]\. ?)+[A-Z][a-z]+|\b[A-Z][a-z]+ [A-Z]\. ?[A-Z][a-z]+|\w[.,] Orthodontist")
def called(n, k):
    """What is on the sign: without a branch, a town or a remark. Names of single doctors, lawyers and teachers stay out, they are people."""
    if not n or re.search(r'closed|coming soon|vacant|for (lease|rent)|former', n, re.I) or k == 'vacant': return ''
    n = re.sub(r'\s*[(（\[].*?[)）\]]', '', n); n = max(re.split(r'\s*[|;]\s*', n), key=len); n = n.replace('’', "'").replace('‘', "'").replace('´', "'").replace('`', "'").replace('–', '-').replace('—', '-').replace('™', '').replace('®', '')
    a = re.split(r'\s+[-:]\s*|:\s+', n)
    if len(a) > 1 and (len(n) > 30 or re.match(r"(san|sf\b|noe|mission|castro|marina|fidi|soma|downtown|union|hayes|van ness|dogpatch|burlingame|north beach|chinatown|embarcadero)", a[1], re.I)): n = a[0]
    n = re.sub(r'[,\s]+(inc|llc|llp|corp|ltd|p\.? ?c)\.?$', '', n, flags=re.I); n = re.sub(r'(?<=.{5})[\s,-]+(in |of )?San Francisco\b.*$', '', n) if len(n) > 24 or re.search(r'[,-] ?San Francisco', n) else n; n = re.sub(r'\s+', ' ', n).strip(' -,.•')
    if k in ('clinic', 'office', 'cowork', 'optician') and FIRST.search(n) and not re.search(r'center|city|health serv', n, re.I): return ''
    if k in ('clinic', 'office', 'studio', 'cowork') and (TITLE.search(n) or not HOUSE.search(n) and 1 < len(n.split()) < 5 and all(w[:1].isupper() for w in n.split())): return ''
    if len(n) > 40: n = re.split(r',\s|\s/\s|\s-\s', n)[0]
    return n if 1 < len(n) <= 44 and re.search(r'[\w]', n) else ''
ATLAS = None
def script(t):
    """Its Chinese name, if the letters of our signs can write it."""
    global ATLAS
    if ATLAS is None: f = json.load(open(os.path.join(ROOT, 'src', 'features', 'shops', 'glyphs.json')))['fonts']; ATLAS = set(f['z']['g']) & set(f['Z']['g'])
    z = t.get('name:zh-Hant') or t.get('name:zh') or ''.join(re.findall(r'[\u3040-\u9fff]+', t.get('name', ''))); return z if 1 < len(z) < 9 and set(z) <= ATLAS else ''
def brand(t): return t.get('brand:wikidata') or t.get('brand') or ''

def places():
    P = []; fab = osmium.geom.WKBFactory(); keys = ('shop', 'amenity', 'tourism', 'leisure', 'office', 'healthcare', 'craft', 'disused:shop', 'disused:amenity', 'was:shop', 'was:amenity', 'abandoned:shop')
    def add(t, g, key):
        k = trade(t)
        if k: P.append(dict(k=k, g=g, name=t.get('name', ''), food=food(t), zh=script(t), brand=brand(t), street=t.get('addr:street', ''), no=t.get('addr:housenumber', ''), up=floor(t), inside=t.get('indoor') == 'yes' or 'level' in t and t['level'] not in ('0', '1'), t=key))
    class H(osmium.SimpleHandler):
        def node(s, n):
            if not len(n.tags) or not any(k in n.tags for k in keys): return
            x, z = project(n.location.lon, n.location.lat); add(dict(n.tags), Point(float(x), float(z)), 'n')
        def area(s, a):
            if not any(k in a.tags for k in keys): return
            try: g = shapely.from_wkb(fab.create_multipolygon(a))
            except Exception: return
            g = shapely.transform(g, lambda c: np.stack(project(c[:, 0], c[:, 1]), 1)); add(dict(a.tags), max(g.geoms, key=lambda p: p.area), 'a')
    H().apply_file(os.path.join(RAW, 'sf.osm.pbf'), locations=True)
    P = [p for p in P if I0 * T < p['g'].centroid.x < I1 * T and J0 * T < p['g'].centroid.y < J1 * T]; print('on the map', len(P), 'of them outlines', sum(p['t'] == 'a' for p in P))
    # the same shop mapped twice: once as a point, once as an outline
    c = shapely.points([(p['g'].centroid.x, p['g'].centroid.y) for p in P]); tr = STRtree(c); dead = set()
    for a, b in zip(*tr.query(c, 'dwithin', 60.)):
        p, q = P[a], P[b]
        if a >= b or a in dead or b in dead: continue
        d = shapely.distance(p['g'], q['g'])
        if p['name'] and p['name'] == q['name'] and d < 12 or p['k'] == q['k'] and p['t'] != q['t'] and d < .5 and not (p['name'] and q['name'] and p['k'] != 'hotel'): dead.add(a if p['t'] == 'n' else b)
    print('twice', len(dead)); return [p for k, p in enumerate(P) if k not in dead]

def city():
    """Buildings of the tiles that stand on the ground, and their walls on streets."""
    B, W = [], []
    for n in sorted(os.listdir(os.path.join(OUT, 'tiles'))):
        i, j = map(int, n[:-4].split('_')); _, a = unpack(os.path.join(OUT, 'tiles', n))
        if 'b_h' not in a: continue
        r = p = 0; xz = a['b_pts'].reshape(-1, 2) / 50
        for k in range(len(a['b_h'])):
            for q in range(a['b_rings'][k]):
                c = int(a['b_ring'][r]); r += 1
                if q == 0 and a['b_min'][k] <= 50 and a['b_kind'][k] != 10 and a['b_h'][k] >= 130:
                    v = xz[p:p + c] + (i * T, j * T); f = a['b_face'][p:p + c]; b = len(B); B.append(dict(g=shapely.make_valid(Polygon(v)), i=i, j=j, trade=int(a['b_trade'][k]), h=a['b_h'][k] / 50, kind=int(a['b_kind'][k]), id=int(a['b_id'][k]), walls=[]))
                    for e in np.flatnonzero(f == 1):
                        s, t = v[e], v[(e + 1) % c]; l = float(np.hypot(*(t - s)))
                        if l > .3: B[b]['walls'].append(len(W)); W.append((b, *s, *t, (t[1] - s[1]) / l, -(t[0] - s[0]) / l, l))
                p += c
    return B, np.array(W)
def streets():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); P = a['e_pts'].reshape(-1, 2) / 10; o = 0; L, names = [], []
    for k in range(m['counts'][1]):
        n = int(a['e_n'][k]); p = P[o:o + n]; o += n; s = m['names'][a['e_name'][k]]
        if s and len(p) > 1: L.append(LineString(p)); names.append(s)
    return L, names

plain = lambda s: re.sub(r'\b(st|street|ave|avenue|blvd|boulevard|the)\b\.?', '', s.lower()).strip()
def fronts(P, B, W):
    """Gives every place the wall it belongs to: p['w'] = building, x, z on the wall, way out, width if the outline tells one, how deep inside it lies."""
    bt = STRtree([b['g'] for b in B]); wl = np.array([LineString([(w[1], w[2]), (w[3], w[4])]) for w in W], object); wt = STRtree(wl); L, names = streets(); st = STRtree(L); mid = np.stack([(W[:, 1] + W[:, 3]) / 2, (W[:, 2] + W[:, 4]) / 2], 1)
    # the street each wall looks at
    q = shapely.points(mid + W[:, 5:7] * 7); a, b = st.query(q, 'dwithin', 24.); d = shapely.distance(q[a], np.array(L, object)[b]); near = {}; [near.setdefault(int(i), []).append((float(v), plain(names[k]))) for i, k, v in zip(a, b, d)]; on = {i: {s for v, s in l if v < min(l)[0] + 5} for i, l in near.items()}
    G = [p['g'] for p in P]; c = shapely.points([(g.centroid.x, g.centroid.y) if g.geom_type != 'Point' else (g.x, g.y) for g in G]); home = collections.defaultdict(list); a, b = bt.query(c, 'intersects'); [home[int(i)].append(int(k)) for i, k in zip(a, b)]; why = collections.Counter()
    a, b = wt.query(np.array(G, object), 'dwithin', 45.); by = collections.defaultdict(list); [by[int(i)].append(int(k)) for i, k in zip(a, b)]
    for i, p in enumerate(P):
        x, z = shapely.get_coordinates(c[i])[0]; best = None; s0 = plain(p['street']); mine = set(home.get(i, ())); g = p['g']; area = g.geom_type == 'Polygon'
        for k in by.get(i, ()):
            w = W[k]; e = np.array([w[3] - w[1], w[4] - w[2]]) / w[7]; u = (x - w[1]) * e[0] + (z - w[2]) * e[1]; back = -((x - w[1]) * w[5] + (z - w[2]) * w[6])       # metres behind the wall
            if area: c2 = shapely.get_coordinates(g); us = (c2 - w[1:3]) @ e; ds = -(c2 - w[1:3]) @ w[5:7]; gap = float(ds.min()); u0, u1 = max(0., us.min()), min(w[7], us.max()); over = u1 - u0
            else: gap = back; over = 0.
            d = shapely.distance(g, wl[k]) if area else max(np.hypot(max(-u, u - w[7], 0), back), 0); other = bool(mine) and int(w[0]) not in mine
            if back < -9: continue
            cost = d + (8 if other else 0) + (3 if back < -1.5 else 0) + (0 if not s0 or k not in on or s0 in on[k] else 18) - min(over, 8) * .25 - min(w[7], 8) * .15
            if best is None or cost < best[0]: best = (cost, k, d, u, over, area and (u0 + u1) / 2, back)
        if best is None: why['no wall'] += 1; continue
        cost, k, d, u, over, um, back = best; w = W[k]; e = np.array([w[3] - w[1], w[4] - w[2]]) / w[7]
        if d > 26 and not (area and g.area > 500): why['deep inside'] += 1; continue
        if not mine and d > 14: why['out in the open'] += 1; continue
        u = min(max(um if area else u, .05), w[7] - .05); p.update(w=k, b=int(w[0]), x=float(w[1] + e[0] * u), z=float(w[2] + e[1] * u), nx=w[5], nz=w[6], wide=round(float(over), 1) if area and over > 2.2 and (g.area < .8 * B[int(w[0])]['g'].area) else 0., whole=area and g.area > .8 * B[int(w[0])]['g'].area, deep=float(d))
    out = [p for p in P if 'w' in p]; print('at a front', len(out), 'not:', dict(why)); return out

# ---- the register: NAICS code -> group, and the trades of the map that belong to a group
GROUP = {**dict.fromkeys(('restaurant', 'cafe', 'bar', 'lunch', 'boba', 'sweets', 'bakery'), 'food'), **dict.fromkeys(('beauty', 'tattoo'), 'beauty'), **dict.fromkeys(('grocery', 'super', 'deli', 'wine'), 'market'), **dict.fromkeys(('laundry', 'cleaner'), 'wash'), 'bank': 'bank', 'gym': 'gym',
         **dict.fromkeys(('clothes', 'jewelry', 'books', 'gift', 'home', 'general', 'phone', 'hardware', 'pharmacy', 'optician', 'bike', 'flowers', 'cannabis', 'gallery', 'pet'), 'retail')}
CODES = [('722511', 'food', 'restaurant'), ('722513', 'food', 'lunch'), ('722515', 'food', 'cafe'), ('7224', 'food', 'bar'), ('7225', 'food', 'restaurant'), ('445132', '', ''), ('4453', 'market', 'wine'), ('44532', 'market', 'wine'), ('4452', 'market', 'deli'), ('4451', 'market', 'grocery'), ('812113', 'beauty', 'beauty'), ('812112', 'beauty', 'beauty'), ('812111', 'beauty', 'beauty'), ('81231', 'wash', 'laundry'), ('81232', 'wash', 'cleaner'), ('8123', '', ''),
         ('522110', 'bank', 'bank'), ('522130', 'bank', 'bank'), ('713940', 'gym', 'gym'), ('45611', 'retail', 'pharmacy'), ('44611', 'retail', 'pharmacy'), ('45613', 'retail', 'optician'), ('44613', 'retail', 'optician'), ('4581', 'retail', 'clothes'), ('4582', 'retail', 'clothes'), ('4481', 'retail', 'clothes'), ('4583', 'retail', 'jewelry'), ('4592', 'retail', 'books'), ('4593', 'retail', 'flowers'), ('45942', 'retail', 'gift'), ('45991', 'retail', 'pet'), ('45992', 'retail', 'gallery'), ('4491', 'retail', 'home'), ('4492', 'retail', 'phone'), ('4441', 'retail', 'hardware'), ('4591', 'retail', 'general')]
def code(n):
    """Group and trade of a NAICS code; '' = not a shop, or a kind that is mostly run from a kitchen table."""
    return next(((g, t) for c, g, t in CODES if n.startswith(c)), ('', ''))
def fetch():
    """Kind of business, place, first and last day. Nothing else is asked for: no names, no addresses, no owners."""
    S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'; W = 'location is not null and (location_end_date is null or location_end_date > \'2022-01-01\') and (' + ' or '.join(f"starts_with(self_reported_naics_code,'{c}')" for c in ('44', '45', '7224', '7225', '812', '522', '7139')) + ')'; out = []; page = 50000
    while True:
        r = S.get('https://data.sf.gov/resource/g8m3-pdis.json', params={'$select': 'self_reported_naics_code as n,location as p,location_start_date as a,location_end_date as b,dba_end_date as c,administratively_closed as d', '$where': W, '$limit': page, '$offset': len(out), '$order': ':id'}, timeout=300); r.raise_for_status(); r = r.json(); out += r
        if len(r) < page: break
    rows = [[q['n'], round(q['p']['coordinates'][0], 6), round(q['p']['coordinates'][1], 6), (q.get('a') or '')[:10], min([x[:10] for x in (q.get('b'), q.get('c')) if x] or ['']), int(bool(q.get('d')))] for q in out]; os.makedirs(os.path.dirname(REG), exist_ok=True)
    with gzip.open(REG, 'wt') as f: json.dump(rows, f)
    print('register', len(rows), 'entries')
def register(F, B, W):
    """Holds the map against the register: who has closed, what a `vacant` place has become, and what is missing where there is a commercial front."""
    R = [(*code(r[0]), *project(r[1], r[2]), r[3], r[4], r[5]) for r in json.load(gzip.open(REG))]; R = [r for r in R if r[0]]; live = lambda r: r[4] <= TODAY and not (r[5] and r[5] <= TODAY) and not r[6]
    # one address, one kind of business: many entries (chairs of a salon, old owners) are one shop
    seen = {}; [seen.setdefault((r[0], round(float(r[2])), round(float(r[3]))), []).append(r) for r in R]; op = [max((r for r in v if live(r)), key=lambda r: r[4]) for v in seen.values() if any(map(live, v))]; shut = [max(v, key=lambda r: r[5]) for v in seen.values() if not any(map(live, v)) and max(r[5] or '0' for r in v) >= '2024-01-01']; count = collections.Counter()
    at = lambda L: shapely.points([(float(r[2]), float(r[3])) for r in L]); ot, ct = STRtree(at(op)), STRtree(at(shut)); Q = shapely.points([(p['x'], p['z']) for p in F]); grp = [GROUP.get(p['k'], '') for p in F]
    def pair(tree, L, who, far):      # nearest first, each only once
        a, b = tree.query(Q[who], 'dwithin', far); c = sorted((float(shapely.distance(Q[who[i]], tree.geometries[k])), who[i], int(k)) for i, k in zip(a, b)); x, y = {}, set()
        for d, i, k in c:
            if i not in x and k not in y and L[k][0] == grp[i]: x[i] = k; y.add(k)
        return x, y
    known, used = pair(ot, op, [i for i, g in enumerate(grp) if g], 32.); gone, _ = pair(ct, shut, [i for i, g in enumerate(grp) if g and i not in known], 14.)
    for i in known: F[i]['sure'] = True
    for i in gone: F[i]['k'] = 'vacant'; F[i]['was'] = F[i]['name']; F[i]['name'] = ''; count['closed since'] += 1
    # a place that stood empty when it was mapped and has a new tenant in the register
    left = [k for k in range(len(op)) if k not in used]; tree = STRtree(ot.geometries[left]); took = set()
    for i, p in enumerate(F):
        if p['k'] != 'vacant' or i in gone: continue
        for k in sorted(tree.query(Q[i], 'dwithin', 16.), key=lambda k: float(shapely.distance(Q[i], tree.geometries[k]))):
            r = op[left[k]]
            if k in took or r[4] < '2021-06': continue
            took.add(k); p['k'] = r[1]; p['sure'] = True; p['brand'] = p['name'] = ''; p['food'] = 0; count['let again'] += 1; break
    # what the map does not know
    bt = STRtree([b['g'] for b in B]); trades = collections.defaultdict(list); [trades[p['b']].append(p) for p in F]; new = []
    for k, g in enumerate(left):
        r = op[g]
        if k in took or r[0] in ('retail', 'gym') and r[1] not in ('pharmacy', 'optician'): continue
        c = [int(b) for b in bt.query(tree.geometries[k], 'dwithin', 9.) if B[b]['walls'] and (B[b]['trade'] > 0 or any(p['k'] not in UPSTAIRS for p in trades[int(b)]))]
        if not c: count['no front there'] += 1; continue
        b = min(c, key=lambda b: float(shapely.distance(tree.geometries[k], B[b]['g']))); w = min(B[b]['walls'], key=lambda w: Point(float(r[2]), float(r[3])).distance(LineString([W[w][1:3], W[w][3:5]])) - min(W[w][7], 8) * .2); L = sum(W[q][7] for q in B[b]['walls'] if W[q][5:7] @ W[w][5:7] > .95)
        if L < 6. * (1 + sum(W[p['w']][5:7] @ W[w][5:7] > .95 for p in trades[b])): count['no room'] += 1; continue
        e = (W[w][3:5] - W[w][1:3]) / W[w][7]; u = min(max(float((np.array([float(r[2]), float(r[3])]) - W[w][1:3]) @ e), .05), W[w][7] - .05); p = dict(k=r[1], w=w, b=b, x=float(W[w][1] + e[0] * u), z=float(W[w][2] + e[1] * u), nx=W[w][5], nz=W[w][6], wide=0., whole=False, deep=0., up=False, inside=False, brand='', street='', no='', name='', added=True); new.append(p); trades[b].append(p); count['added'] += 1
    count['confirmed'] = len(known); print('register: open', len(op), 'closed', len(shut), dict(count)); return F + new

# ---- Overture Maps (raw/overture.json.gz, made by x_overture.py): its kinds -> ours, only what has a door at the street. No doctors, lawyers, offices, schools or help for people in need
KINDS = {**{k: 'cafe' for k in ('cafe', 'tea_room')}, 'coffee_shop': 'coffee', **{k: 'bakery' for k in ('bakery', 'bagel_shop', 'donut_shop')}, **{k: 'bar' for k in ('bar', 'cocktail_bar', 'wine_bar', 'sports_bar', 'dive_bar', 'pub', 'irish_pub', 'gay_bar', 'lounge', 'beer_bar', 'brewery', 'tapas_bar', 'karaoke_venue', 'gastropub', 'dance_club')},
         **{k: 'lunch' for k in ('sandwich_shop', 'fast_food_restaurant', 'burger_restaurant', 'delicatessen', 'smoothie_juice_bar', 'salad_bar', 'taco_restaurant', 'poke_restaurant')}, 'bubble_tea_shop': 'boba', **{k: 'sweets' for k in ('ice_cream_shop', 'dessert_shop', 'candy_store', 'chocolatier')}, **{k: 'restaurant' for k in ('diner', 'steakhouse')},
         **{k: 'grocery' for k in ('grocery_store', 'convenience_store', 'tobacco_shop', 'specialty_foods_store', 'food_and_beverage_store')}, **{k: 'deli' for k in ('butcher_shop', 'fishmonger')}, 'liquor_store': 'wine', **{k: 'beauty' for k in ('hair_salon', 'beauty_salon', 'nail_salon', 'barber', 'spa', 'day_spa', 'waxing', 'massage_therapy', 'hair_removal')}, 'tattoo_and_piercing': 'tattoo',
         **{k: 'laundry' for k in ('laundromat', 'laundry_service')}, **{k: 'cleaner' for k in ('dry_cleaning', 'shoe_repair', 'sewing_and_alterations')}, **{k: 'bank' for k in ('bank_or_credit_union', 'bank', 'credit_union')}, **{k: 'gym' for k in ('gym', 'yoga_studio', 'pilates_studio', 'martial_arts_club')}, 'pharmacy': 'pharmacy', **{k: 'optician' for k in ('eyewear_store', 'optometry')},
         **{k: 'clothes' for k in ('clothing_store', 'womens_clothing_store', 'mens_clothing_store', 'fashion_boutique', 'shoe_store', 'second_hand_clothing_store', 'childrens_clothing_store', 'lingerie_store', 'sportswear_store', 'bridal_shop', 't_shirt_store', 'fashion_accessories_store')}, 'jewelry_store': 'jewelry', 'bookstore': 'books', **{k: 'gift' for k in ('gift_shop', 'toy_store')},
         **{k: 'flowers' for k in ('florist', 'flowers_and_gifts_store')}, **{k: 'home' for k in ('furniture_store', 'antique_store', 'home_decor_store', 'home_goods_store', 'kitchen_supply_store', 'carpet_store')}, **{k: 'phone' for k in ('mobile_phone_store', 'electronics_store')}, 'bike_store': 'bike', **{k: 'pet' for k in ('pet_store', 'pet_groomer')}, 'hardware_store': 'hardware', 'cannabis_dispensary': 'cannabis', 'art_gallery': 'gallery',
         **{k: 'general' for k in ('discount_store', 'second_hand_store', 'arts_crafts_and_hobby_store', 'sporting_goods_store', 'musical_instrument_store', 'fabric_store', 'music_and_dvd_store')}}
DISH = {'dim_sum': 'chinese', 'pizza': 'pizza', 'taco': 'mexican', 'breakfast_and_brunch': 'breakfast', 'vietnamese': 'vietnamese', 'sandwich_shop': 'sandwich', 'delicatessen': 'sandwich', 'smoothie': 'juice', 'bagel': 'bagel', 'donut': 'donut', 'ice_cream': 'ice_cream', 'dessert': 'dessert', 'bubble_tea': 'bubble_tea', 'steakhouse': 'steak_house', 'coffee_shop': 'coffee_shop'}
OVER = os.path.join(RAW, 'overture.json.gz'); bare = lambda n: re.sub(r'[^a-z0-9\u3040-\u9fff]+', ' ', re.sub(r"['’.]", '', n.lower().replace('&', ' and '))).strip()
FILL = {'the', 'and', 'san', 'francisco', 'sf', 'restaurant', 'cafe', 'coffee', 'bar', 'salon', 'shop', 'store', 'co', 'inc', 'llc', 'market', 'of', 'nails', 'spa', 'hair', 'grill', 'kitchen', 'street', 'st', 'beauty', 'cleaners', 'pizza', 'bakery'}
def alike(a, b):
    """Two spellings of one name? Its own words count, not "Cafe" or "San Francisco"."""
    a, b = bare(a), bare(b); x, y = set(a.split()) - FILL, set(b.split()) - FILL
    return a == b or bool(a and b) and difflib.SequenceMatcher(None, a.replace(' ', ''), b.replace(' ', '')).ratio() > .8 or bool(x and y) and (x <= y or y <= x) and max(map(len, x & y)) > 2
def overture(F, B, W):
    """What the street map leaves open: the name of a front without one, a shop where there is a front and room for it, and what has shut for good (unless the city's register still has it)."""
    if not os.path.exists(OVER): print('no', OVER, '(x_overture.py fetches it)'); return F
    O = []
    for n, c, sure, state, lo, la, src, *reg in json.load(gzip.open(OVER))['places']:
        k = KINDS.get(c) or ('restaurant' if c.endswith('restaurant') else ''); q = [f for d, f in DISH.items() if c.startswith(d)] or [f for f in FOODS[1:] if c.startswith(f)]; k = 'lunch' if c == 'chicken_restaurant' else k
        if not k or not set(src) & {'meta', 'Foursquare', 'Microsoft'}: continue        # BrightQuery is a register of companies, not of doors
        x, z = project(lo, la); O.append(dict(n=n, k=k, food=FOODS.index(q[0]) if q else 0, sure=sure, shut=state == 'permanently_closed', reg=reg[0] if reg else 0, x=float(x), z=float(z)))
        if c == 'flowers_and_gifts_store' and not re.search(r'flor|flower|bloom|bouquet|rose|petal|botan', n, re.I): O[-1]['k'] = 'gift'
    fine = lambda o: not o['shut'] and o['reg'] == 1;        # Overture alone still has RadioShack and Tower Records
    count = collections.Counter(); ot = STRtree(shapely.points([(o['x'], o['z']) for o in O])); fp = shapely.points([(p['x'], p['z']) for p in F]); ft = STRtree(fp)
    near = lambda tree, x, z, d: [int(k) for k in tree.query(Point(x, z), 'dwithin', d)]; used = set()
    # the ones both maps know; and what is shut
    for i, p in enumerate(F):
        if not p['name'] or p['k'] == 'vacant': continue
        l = [k for k in near(ot, p['x'], p['z'], 90.) if alike(p['name'], O[k]['n'])]; used.update(l)
        if l and all(O[k]['shut'] for k in l) and not p.get('sure') and GROUP.get(p['k']) and any(np.hypot(O[k]['x'] - p['x'], O[k]['z'] - p['z']) < 40 for k in l): p['k'] = 'vacant'; p['was'] = p['name']; p['name'] = p['brand'] = ''; count['shut'] += 1
        elif any(fine(O[k]) for k in l): count['on both maps'] += 1
    def sign(o):
        """The name as it may stand on a sign, '' if it is a person or an advert."""
        n = re.sub(r'\s*[\u3040-\u9fff].*$', '', o['n']) or o['n']; n = called(n, o['k']); n = re.sub(r'\s+(de|of|in|at|by|and|&)$', '', n)
        if o['k'] == 'bank' and (re.search(r'\batm\b|loan|mortgage|trust|production', n, re.I) or not re.search(r'bank|credit union|chase|wells|citi|schwab|fidelity', n, re.I)): return ''
        if not n or len(n) > 34 or FIRST.search(n) or TITLE.search(n) or re.search(r'\b(by|at|with|appointment|mobile|online|catering|events?|delivery|services?|llc|wholesale|studio [a-z\d]|private|personal|consult\w*|https?|www|com|atm|downtown|first republic|kona ice)\b|[@#|•*]', n, re.I): return ''
        if o['k'] in ('beauty', 'gallery', 'gym', 'tattoo', 'jewelry', 'optician') and not re.search(r'salon|nail|hair|barber|spa\b|beaut|lash|brow|studio|wax|cuts?\b|gym|fitness|yoga|pilates|gallery|art|jewel|tattoo|ink|massage|skin|karate|jiu|kung|boxing|club|optom|optic|eye|vision|spectacle|sunglass|&|\bthe\b|\d', n, re.I): return ''
        return n
    # a front whose name nobody knew: the nearest of the same group, each only once
    want = [i for i, p in enumerate(F) if not p['name'] and p['k'] != 'vacant' and GROUP.get(p['k'])]; c = sorted((float(np.hypot(O[k]['x'] - F[i]['x'], O[k]['z'] - F[i]['z'])) + (0 if O[k]['k'] == F[i]['k'] else 5), i, k) for i in want for k in near(ot, F[i]['x'], F[i]['z'], 24.) if k not in used and fine(O[k]) and GROUP.get(O[k]['k']) == GROUP[F[i]['k']]); done = set()
    for d, i, k in c:
        n = sign(O[k])
        if i in done or k in used or not n: continue
        done.add(i); used.add(k); F[i].update(name=n, k=O[k]['k'], food=O[k]['food']); used.update(q for q in near(ot, O[k]['x'], O[k]['z'], 60.) if alike(O[q]['n'], O[k]['n'])); count['named'] += 1
    # shops that no list has yet, the surest first, where there is a shopfront and room for one more
    bt = STRtree([b['g'] for b in B]); trades = collections.defaultdict(list); [trades[p['b']].append(p) for p in F]; new = []
    for k in sorted(range(len(O)), key=lambda k: -O[k]['sure']):
        o = O[k]; n = '' if k in used or not fine(o) or o['k'] in UPSTAIRS and o['k'] != 'beauty' else sign(o)
        if not n: continue
        at = Point(o['x'], o['z']); used.update(q for q in near(ot, o['x'], o['z'], 60.) if alike(O[q]['n'], o['n']))
        c = [int(b) for b in bt.query(at, 'dwithin', 9.) if B[b]['walls'] and (B[b]['trade'] > 0 or any(p['k'] not in UPSTAIRS for p in trades[int(b)]))]
        if not c: count['no front there'] += 1; continue
        b = min(c, key=lambda b: float(shapely.distance(at, B[b]['g']))); w = min(B[b]['walls'], key=lambda w: at.distance(LineString([W[w][1:3], W[w][3:5]])) - min(W[w][7], 8) * .2)
        if at.distance(LineString([W[w][1:3], W[w][3:5]])) > 26: count['deep inside'] += 1; continue
        L = sum(W[q][7] for q in B[b]['walls'] if W[q][5:7] @ W[w][5:7] > .95); e = (W[w][3:5] - W[w][1:3]) / W[w][7]; u = min(max(float((np.array([o['x'], o['z']]) - W[w][1:3]) @ e), .05), W[w][7] - .05); x, z = float(W[w][1] + e[0] * u), float(W[w][2] + e[1] * u)
        void = [p for p in trades[b] if p['k'] == 'vacant' and np.hypot(p['x'] - x, p['z'] - z) < 9 and not p.get('sure')]
        if any(p['k'] == 'vacant' and alike(p.get('was') or p['name'] or '-', n) and np.hypot(p['x'] - x, p['z'] - z) < 40 for p in F): count['closed, says the city'] += 1; continue
        if void: p = min(void, key=lambda p: np.hypot(p['x'] - x, p['z'] - z)); p.update(k=o['k'], name=n, food=o['food'], sure=True, brand=''); count['let again'] += 1; continue
        if L < 6. * (1 + sum(W[p['w']][5:7] @ W[w][5:7] > .95 for p in trades[b])): count['no room'] += 1; continue
        p = dict(k=o['k'], w=w, b=b, x=x, z=z, nx=W[w][5], nz=W[w][6], wide=0., whole=False, deep=0., up=False, inside=False, brand='', street='', no='', name=n, food=o['food'], added=True); new.append(p); trades[b].append(p); count['added'] += 1
    print('overture: in question', len(O), dict(count)); return F + new

def settle(F, B, W):
    """Leaves out what is upstairs, sorts out places drawn on top of each other, and says how sure each one is: 0 sure, 1 on the map, 2 perhaps not at the street, 3 empty."""
    n = len(F); by = collections.defaultdict(list); F = [p for p in F if not p['up']]; [by[p['b']].append(p) for p in F]; out = []; why = collections.Counter(upstairs=n - len(F)); num = collections.defaultdict(list)
    for p in F:
        m = re.match(r'\d+', p['no'])
        if m and p['street']: num[plain(p['street'])].append((p['x'], p['z'], int(m[0])))
    num = {s: np.array(v, float) for s, v in num.items()}
    for b, l in by.items():
        tall = B[b]['h'] > 13; seen = collections.Counter()
        for p in sorted(l, key=lambda p: (p['k'] in UPSTAIRS, p.get('added', False), p['deep'])):
            p['rank'] = 3 if p['k'] == 'vacant' else 2 if p.get('added') or p['inside'] or p['k'] in UPSTAIRS and (tall or len(l) > 2) or p['deep'] > 14 else 0 if p.get('sure') or p['wide'] or p['whole'] else 1
            if p['k'] in ('clinic', 'office', 'studio') and tall:      # doctors and lawyers of a tall house: one door at the street stands for all
                seen[p['k']] += 1
                if seen[p['k']] > 1: why['offices above'] += 1; continue
            if p['k'] == 'hotel' and any(q['k'] == 'hotel' for q in out[-12:] if q['b'] == b): why['same hotel'] += 1; continue
            if p['k'] == 'vacant' and any(q is not p and q['k'] != 'vacant' and np.hypot(q['x'] - p['x'], q['z'] - p['z']) < 2.6 for q in l): why['no longer empty'] += 1; continue
            out.append(p)
    # places on top of each other: the house numbers say who comes first
    wall = collections.defaultdict(list); [wall[p['w']].append(p) for p in out]; ties = 0
    for w, l in wall.items():
        e = (W[w][3:5] - W[w][1:3]) / W[w][7]; l.sort(key=lambda p: (p['x'] - W[w][1]) * e[0] + (p['z'] - W[w][2]) * e[1])
        for p, q in zip(l, l[1:]):
            m, o = re.match(r'\d+', p['no']), re.match(r'\d+', q['no'])
            if np.hypot(p['x'] - q['x'], p['z'] - q['z']) > 1.5 or not m or not o or m[0] == o[0] or p['street'] != q['street'] or plain(p['street']) not in num: continue
            v = num[plain(p['street'])]; v = v[np.hypot(v[:, 0] - p['x'], v[:, 1] - p['z']) < 220]
            if len(v) < 4 or v[:, 2].std() == 0: continue
            u = v[:, :2] @ e; c = np.corrcoef(u, v[:, 2])[0, 1] if u.std() > 0 else 0
            if abs(c) > .6 and (int(o[0]) - int(m[0])) * c < 0: p['x'], q['x'] = q['x'], p['x']; p['z'], q['z'] = q['z'], p['z']; p['x'] += e[0] * .4; p['z'] += e[1] * .4; q['x'] -= e[0] * .4; q['z'] -= e[1] * .4; ties += 1
    print('settled', len(out), 'left out', dict(why), 'put in order by house number', ties); return out
def write(F, B):
    chains = collections.defaultdict(collections.Counter)
    for p in F:
        if p['brand'] and p['k'] == 'cafe': p['k'] = 'coffee'
        if p['brand']: chains[p['k']][p['brand']] += 1
    names = {}; [p.update(sign=called(p['name'], p['k'])) for p in F]; [p.update(sign=p['sign'] + '|' + p['zh']) for p in F if p['sign'] and p.get('zh')]; order = {k: {b: 1 + n for n, (b, _) in enumerate(sorted(c.items(), key=lambda v: (-v[1], v[0])))} for k, c in chains.items()}; tiles = collections.defaultdict(list); [tiles[B[p['b']]['i'], B[p['b']]['j']].append(p) for p in F]; run, L = [], []
    for (i, j), l in sorted(tiles.items()): l.sort(key=lambda p: (p['b'], p['w'], p['x'], p['z'])); run += [i, j, len(L), len(l)]; L += [(p, i, j) for p in l]
    a = dict(run=np.array(run, np.int32), x=np.array([round((p['x'] - i * T) * 50) for p, i, j in L], np.int16), z=np.array([round((p['z'] - j * T) * 50) for p, i, j in L], np.int16), yaw=np.array([round(np.arctan2(p['nx'], p['nz']) / (2 * np.pi) * 256) % 256 for p, _, _ in L], np.uint8), kind=np.array([N[p['k']] for p, _, _ in L], np.uint8),
             wide=np.array([255 if p['whole'] else min(round(p['wide'] * 10), 250) for p, _, _ in L], np.uint8), chain=np.array([min(order.get(p['k'], {}).get(p['brand'], 0), 63) | p['rank'] << 6 for p, _, _ in L], np.uint8),
             name=np.array([names.setdefault(p['sign'], len(names) + 1) if p['sign'] else 0 for p, _, _ in L], np.uint16), food=np.array([p.get('food', 0) for p, _, _ in L], np.uint8))
    n = pack(os.path.join(PUB, 'shops.bin'), dict(trades=TRADES, foods=len(FOODS), day=TODAY, names=list(names)), a); print(len(L), 'places on', len(tiles), 'tiles,', n // 1024, 'KB,', sum(bool(p['sign']) for p in F), 'with their name'); print(dict(collections.Counter(p['k'] for p in F).most_common()))
def districts(F, B):
    """How many by district, of them in houses that carry a front in the tiles as they are now."""
    H = []
    for r in json.load(gzip.open(os.path.join(RAW, 'hoods.json.gz'))):
        g = next(v for v in r.values() if isinstance(v, dict) and 'coordinates' in v); H += [(next(v for k, v in r.items() if k in ('name', 'nhood', 'neighborho')), shapely.make_valid(Polygon(np.stack(project(*np.array(q[0])[:, :2].T), 1)))) for q in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']])]
    a, b = STRtree([h[1] for h in H]).query(shapely.points([(p['x'], p['z']) for p in F]), 'intersects'); all_ = collections.Counter(H[k][0] for k in b); now = collections.Counter(H[k][0] for i, k in zip(a, b) if B[F[i]['b']]['trade'] > 0); empty = collections.Counter(H[k][0] for i, k in zip(a, b) if F[i]['k'] == 'vacant'); print('district: places, in houses with a front now, empty'); print('; '.join(f'{k} {v}, {now[k]}, {empty[k]}' for k, v in all_.most_common(45)))

if __name__ == '__main__':
    if 'fetch' in sys.argv or not os.path.exists(REG): fetch()
    B, W = city(); F = settle(overture(register(fronts(places(), B, W), B, W), B, W), B, W); write(F, B); districts(F, B)
