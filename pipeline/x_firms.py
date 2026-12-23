"""Companies, buildings, restaurants and other places by name, for the search of the big map and of the route page: public/journey/firms.bin, read by src/features/journey/search.ts. Only what search.bin (x_search.py) and shops.bin (x_shops.py) do not have already.
Source: Overture Maps (raw/overture.json.gz, made by x_overture.py; CDLA Permissive 2.0, Apache 2.0, CC0) and the city's addresses (raw/addresses.json.gz, PDDL).
Left out on purpose: whoever works alone or at home (doctors, therapists, lawyers, agents, craftsmen), child care, and every kind of help for people in need: some of those places must not be found. A company that only stands in a register of companies has to run in the city's register too.
KNOWN: well-known firms whose place in the data is old or wrong, by the address they give themselves.
Run:  .venv/bin/python -W ignore pipeline/x_firms.py [name ..]      (names: only show what is known of them)"""
import sys, re, collections
from common import *
KINDS = ['Tech company', 'Company', 'Finance', 'Science', 'Media', 'Design', 'Office space', 'Event space', 'Club', 'Building', 'Hotel', 'Government', 'Culture', 'Restaurant', 'Bar', 'Café', 'Shop', 'Sports', 'School', 'Sight', 'Station', 'Union', 'Research']
K = {k: n for n, k in enumerate(KINDS)}
WHAT = {
  'Tech company': 'software_development information_technology_company internet_service_provider e_commerce_service telecommunications_service it_consultant event_technology_service',
  'Company': 'corporate_or_business_office b2b_service b2b_business_management_service manufacturer industrial_equipment_manufacturer wholesaler freight_and_cargo_service airline home_developer commercial_real_estate party_and_event_planning energy_company robotics',
  'Finance': 'financial_service investment_management_company investing bank_or_credit_union bank credit_union stock_and_bond_broker', 'Science': 'b2b_scientific_lab biotechnology_company', 'Research': 'research_institute medical_research_institute',
  'Media': 'publisher print_media media_news_company media_agency broadcasting_media_production radio_station video_film_production music_production television_station theatrical_production', 'Design': 'product_design architect architectural_designer engineering_service structural_engineer advertising_agency design_service landscape_architect',
  'Office space': 'coworking_space shared_office_space office_building', 'Event space': 'event_venue auditorium convention_center', 'Club': 'social_club private_association dance_club', 'Building': 'apartment condominium campus_building historic_site', 'Hotel': 'hotel lodging motel hostel resort bed_and_breakfast', 'Government': 'government_office courthouse embassy post_office',
  'Culture': 'art_gallery art_museum museum history_museum science_museum cultural_center music_venue theatre_venue performing_arts_venue movie_theater arts_and_entertainment jazz_and_blues_venue comedy_club recording_and_rehearsal_studio', 'Bar': 'bar cocktail_bar wine_bar sports_bar dive_bar pub irish_pub gay_bar lounge brewery winery beer_garden beer_bar hotel_bar tiki_bar karaoke_bar sake_bar distillery gastropub',
  'Café': 'cafe coffee_shop tea_room bubble_tea_shop bakery ice_cream_shop dessert_shop donut_shop bagel_shop coffee_roastery patisserie_cake_shop', 'Restaurant': 'restaurant delicatessen sandwich_shop food_court steakhouse diner smoothie_juice_bar food_truck_stand', 'Sports': 'gym yoga_studio pilates_studio climbing_gym rock_climbing_gym boxing_gym martial_arts_club dance_studio sport_or_fitness_facility sports_and_recreation stadium_arena swimming_pool tennis_court bowling_alley golf_course baseball_field',
  'School': 'college_university art_school language_school cooking_school music_school', 'Shop': 'bookstore bike_store grocery_store supermarket hardware_store shopping_mall department_store farmers_market florist cannabis_dispensary shopping record_store bike_rental toy_store', 'Sight': 'monument public_plaza botanical_garden aquarium', 'Union': 'labor_union'}
KIND = {c: K[k] for k, v in WHAT.items() for c in v.split()}
STREET = {K[k] for k in ('Restaurant', 'Bar', 'Café', 'Shop')}
# a list of companies without a door for the public: only with a second witness
SOFT = {K[k] for k in ('Company', 'Design', 'Media', 'Finance', 'Tech company', 'Science', 'Research')}
NOT = re.compile(r'shelter|homeless|recovery|rehab|sober|detox|addict|abuse|violence|refug|asylum|crisis|suicid|hospice|foster|orphan|abortion|planned parenthood|pregnan|hiv\b|aids\b|methadone|needle|women.?s|madres|battered|survivor|senior|elder|nursing|housing|navigation center|navigation centre|parole|probation|jail|immigra|day ?care|child ?care|preschool|pre-school|kindergarten|nursery school|escort|massage|bail bonds?|notary|tax prep|lcsw|lmft|psy\.?d|ph\.?d|m\.?d\.?$|d\.?d\.?s|\besq\b|attorney|law office|realtor|real estate agent|insurance|mortgage|loans?\b|plumb|electrician|handyman|cleaning|janitor|moving compan|movers|locksmith|towing|limo|taxi|\batm\b|parking|garage|storage|closed|coming soon|test\b|virtual|by appointment|consultant|freelance|\bsuite \d|\bfloor\b|trauma|psycho|therap|counsel|oakland|berkeley|monterey|daly city|new delhi|fresno|palm desert|marin headlands|\bcpa\b|^dr\.? |\bsro\b|collection point|access point|- (?:morgan stanley|raymond james|merrill|ubs|financial advisor|private wealth)|\bunit \d', re.I)
SELF = re.compile(r"^[A-Z][a-z]+ (?:[A-Z]\.? )?[A-Z][a-z'\-]+(?:,? (?:Photography|Consulting|Design|Designs|Productions|Studio|Architect|Architects|Films?|Music|Art|Coaching|Events|Media|Yoga|Fitness))?$")
FIRST = set('aaron adam alan albert alex alexander alice alison allison amanda amy andrea andrew andy angela angie anita ann anna anne annie anthony ashley barbara ben benjamin beth betty bill bob bonnie brad brandon brenda brian bruce carl carla carlos carol caroline catherine cathy charles charlie cheryl chris christian christina christine christopher cindy claire claudia craig cynthia dan daniel danielle dave david dawn debbie deborah debra denise dennis diana diane don donald donna doug douglas ed edward eileen elaine elena elizabeth ellen emily emma eric erica erik erin eugene eva evan frank fred gail gary george gina glenn grace greg gregory hannah heather heidi helen henry holly howard ian irene jack jackie jacob james jamie jan jane janet janice jason jay jean jeff jeffrey jennifer jenny jeremy jerry jesse jessica jill jim joan joanna joe joel john jon jonathan jordan jose joseph joshua joyce juan judith judy julia julie justin karen karl kate katherine kathleen kathryn kathy katie keith kelly ken kenneth kevin kim kimberly kristen kristin kurt kyle larry laura lauren laurie lawrence lee leslie linda lisa liz lori louis louise lucy luis lynn marc marcus margaret maria marie marilyn mark martha martin mary matt matthew megan melissa michael michele michelle mike miriam molly monica nancy naomi natalie nathan neil nicholas nick nicole nina olivia pam pamela pat patricia patrick paul paula pauline peggy peter phil philip rachel ralph randy ray raymond rebecca renee rich richard rick rita rob robert roberta robin roger ron ronald rose roy russell ruth ryan sally sam samantha samuel sandra sandy sara sarah scott sean shannon sharon shawn sheila shirley simon stacy stan stephanie stephen steve steven stuart sue susan suzanne sylvia ted teresa terry theresa thomas tiffany tim timothy tina todd tom tony tracy valerie vanessa victor victoria vincent virginia walter wayne wendy will william yvonne zachary'.split())
FIRM = re.compile(r'&|\band\b|architect|partners|associates|group|capital|company|gallery|bank|foundation|school|studios|publish|theat|market|advisors|schwab|hancock|raymond james|diller|ward hall|apartments', re.I)
def person(t):
    """The name of somebody who works alone, not of a firm."""
    w = t.replace(',', ' ').split(); return len(w) > 1 and w[0].lower() in FIRST and w[1][:1].isupper() and not FIRM.search(t)
# name: (address or metres east and south, kind, other name), looked up on 2026-12-23 in reports of their leases and on their own pages; None: gone from the city
T_, F_ = 'Tech company', 'Finance'
KNOWN = {'Anthropic': ('500 Howard ST', T_, ''), 'OpenAI': ('1455 3rd ST', T_, ''), 'Harvey': ('201 3rd ST', T_, ''), 'Ramp': ('235 2nd ST', T_, ''), 'Brex': ('270 Brannan ST', T_, ''), 'Waymo': ('555 Market ST', T_, ''), 'Perplexity': ('181 Fremont ST', T_, 'Perplexity AI'), 'Sierra': ('185 Berry ST', T_, 'Sierra AI'), 'Lyft': ('185 Berry ST', T_, ''), 'Coinbase': ('1090 Dr Maya Angelou LN', T_, ''), 'Nvidia': ('1090 Dr Maya Angelou LN', T_, ''), 'Visa': ('300 Toni Stone XING', F_, ''), 'Uber': ('1725 3rd ST', T_, ''), 'Notion': ('685 Market ST', T_, ''), 'Vercel': ('201 Mission ST', T_, ''), 'Reddit': ('303 2nd ST', T_, ''), 'Slack': ('415 Mission ST', T_, ''), 'Salesforce': ('415 Mission ST', T_, ''), 'Asana': ('633 Folsom ST', T_, ''), 'Twitch': ('350 Bush ST', T_, ''), 'Gusto': ('525 20th ST', T_, ''), 'Andreessen Horowitz': ('180 Townsend ST', F_, 'a16z'), 'Founders Fund': ('1 Letterman DR', F_, ''), 'Founders Inc': ('2 Marina BLVD', 'Office space', ''), 'Frontier Tower': ('995 Market ST', 'Office space', ''), 'Stripe': None,
  'Golden Gate Bridge': ((-3348, -4189), 'Sight', '')}  # its plaza at the city's end
# good places whose kind is otherwise left out
YES = {'shack15': 'Office space', 'south park commons': 'Office space'}
ALSO = {'Y Combinator': 'YC'}
SPELL = {'openai': 'OpenAI', 'github': 'GitHub', 'linkedin': 'LinkedIn', 'youtube': 'YouTube', 'ucsf': 'UCSF'}
TAIL = re.compile(r"(?:,?\s+(?:inc|incorporated|llc|l\.l\.c|lp|llp|ltd|corp|corporation|co|pbc|gmbh|plc)\.?|\s*[-–|,(]*\s*\b(?:hq|headquarters|head office|san francisco(?: office| hq| headquarters)?(?:,? ca(?:lifornia)?)?|sf(?: office| hq)?|office)\b\)?)$", re.I)
def title(n):
    n = re.sub(r'\s+', ' ', re.sub(r'[\u2122\u00ae\u00a9]|\s*\(.*?\)\s*$', '', n)).strip(' -–|,.')
    while True:
        q = TAIL.sub('', n).strip(' -–|,.')
        if q == n or len(q) < 2 or re.search(r'\b(of|the|in|at|and|&|for)$', q, re.I): break
        n = q
    n = re.sub(r'\s+[|–]\s+.*$', '', n)
    if plain(n) in SPELL: return SPELL[plain(n)]
    if n.isupper() and len(n) > 5 or n.islower(): n = re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda m: m[0].capitalize(), n)
    return n.strip(' :/')
plain = lambda s: re.sub(r'[^a-z0-9\u3040-\u9fff]+', ' ', re.sub(r"['’.]", '', ''.join(c for c in __import__('unicodedata').normalize('NFD', s) if not 0x300 <= ord(c) < 0x370)).lower().replace('&', ' and ')).strip()
bare = lambda s: re.sub(r'^(the|san francisco|sf) | (san francisco|sf|building|hotel|restaurant|cafe|bar)$', '', plain(s))
def have():
    """What the search finds already: names with their places."""
    H = collections.defaultdict(list); m, a = unpack(os.path.join(ROOT, 'public', 'journey', 'search.bin'))
    for n, x, z in zip(m['spots'], a['sx'], a['sz']): [H[bare(q)].append((float(x), float(z), 700)) for q in n.split('|')]
    m, a = unpack(os.path.join(ROOT, 'public', 'shops', 'shops.bin')); r = a['run'].reshape(-1, 4)
    for i, j, k, n in r:
        for q in range(k, k + n):
            if a['name'][q]: H[bare(m['names'][a['name'][q] - 1].split('|')[0])].append((i * T + a['x'][q] / 50, j * T + a['z'][q] / 50, 160))
    # names that belong to one thing in the city: whatever else is called so stands in the wrong place
    m, _ = unpack(os.path.join(ROOT, 'public', 'world', 'graph.bin')); one = {'golden gate bridge', 'bay bridge', 'alcatraz', 'alcatraz prison', 'san francisco', 'pier', 'embarcadero', 'fishermans wharf'}
    for l in m.values():
        if isinstance(l, list) and l and all(isinstance(n, str) for n in l): one |= {bare(n) for n in l} | {bare(re.sub(r' (Street|Avenue|Boulevard|Road|Way|Drive|Plaza)$', '', n)) for n in l if re.search(r'(Avenue|Boulevard|Road|Drive)$', n)}
    one |= {bare(p['n']) for p in json.load(open(os.path.join(ROOT, 'public', 'journey', 'places.json')))}
    return H, one | {n for n, l in H.items() if any(q[2] == 700 for q in l)}
def address(text):
    """Where the city puts an address."""
    global A
    if 'A' not in globals(): A = json.load(gzip.open(os.path.join(RAW, 'addresses.json.gz')))
    m = re.match(r'(\d+) (.+?) (\w+)$', text); n, s = int(m[1]), re.sub(r'^(\d)(st|nd|rd|th)$', r'0\1\2', m[2].lower()).upper(); l = [r for r in A if r[0] == n and r[2].upper() == s and r[3].upper() == m[3].upper()]
    if not l: raise SystemExit(f'the city has no address {text}')
    return [float(v) for v in project(l[0][4], l[0][5])]
def firms():
    P = json.load(gzip.open(os.path.join(RAW, 'overture.json.gz')))['places']; H, one = have(); lost = collections.Counter(); G = collections.defaultdict(list); known = {bare(n) for n in KNOWN}
    for p in P:
        n, c, sure, state, lon, lat, src = p[:7]; reg = p[7] if len(p) > 7 else 0; t = title(n); k = KIND.get(c, K['Restaurant'] if c.endswith('restaurant') else None); b = bare(t)
        if b in YES: k = K[YES[b]]
        why = 'closed' if state == 'permanently_closed' or reg < 0 else 'kind' if k is None else 'unsure' if sure < .7 else 'left out' if NOT.search(n) else 'name' if not 1 < len(t) < 46 or len(re.findall(r'[A-Za-z\u3040-\u9fff]', t)) < 2 or not b or re.match(r'\d+[-\s\d]* .*(street|st|avenue|ave|blvd|way|road|drive)$', t, re.I) else 'known' if b in known else ''
        alone = not {'meta', 'Foursquare', 'Microsoft', 'AllThePlaces'} & set(src)
        if not why and k in SOFT and (alone and reg < 1 or SELF.match(t) and reg < 1 or alone and SELF.match(t)): why = 'one witness'
        if not why and k in SOFT | {K['Hotel'], K['Sports'], K['School'], K['Office space'], K['Event space']} and person(t) and b not in known: why = 'person'
        if not why and k in STREET and sure < .8 and reg < 1: why = 'unsure'
        if why: lost[why] += 1; continue
        x, z = map(float, project(lon, lat))
        if not (I0 * T < x < I1 * T and J0 * T < z < J1 * T): lost['outside'] += 1; continue
        if b in one and KINDS[k] in ('Sight', 'Building', 'Culture', 'Government', 'Event space', 'Sports', 'School', 'Station', 'Club'): lost['another place of that name'] += 1; continue
        if any(np.hypot(x - q[0], z - q[1]) < q[2] for q in H.get(b, ())): lost['there already'] += 1; continue
        G[b].append(dict(t=t, k=k, x=x, z=z, s=sure + .3 * (reg > 0) + .1 * len(set(src) - {'Overture', 'Overture-signals'}) + .1 * (state == 'open')))
    out = []
    for b, l in G.items():
        while l:      # the same name within 700 m is one place: of three or more the one in the middle, else the surest
            a = max(l, key=lambda q: q['s']); C = [q for q in l if np.hypot(q['x'] - a['x'], q['z'] - a['z']) < 700]; l = [q for q in l if q not in C]
            if len(C) > 2: m = min(C, key=lambda q: sum(np.hypot(q['x'] - r['x'], q['z'] - r['z']) for r in C)); a = dict(a, x=m['x'], z=m['z'])
            out.append(dict(a, big=min(255, round(40 * a['s'] + 12 * (len(C) - 1)))))
    for n, v in KNOWN.items():
        if not v: continue
        where, kind, alt = v; x, z = address(where) if isinstance(where, str) else where; out.append(dict(t=n + (f'|{alt}' if alt else ''), k=K[kind], x=x, z=z, big=200))
    for f in out:
        if f['t'] in ALSO: f['t'] += '|' + ALSO[f['t']]; f['big'] = 200
    from x_search import roads
    ok = roads()(np.array([f['x'] for f in out]), np.array([f['z'] for f in out])); out = [f for f, q in zip(out, ok) if q]; print(len(P), 'places; left out', dict(lost)); return sorted(out, key=lambda f: (f['k'], f['t'].lower()))
def write():
    F = firms(); ar = lambda k, t: np.array([round(f[k]) for f in F], t)
    n = pack(os.path.join(ROOT, 'public', 'journey', 'firms.bin'), dict(kinds=KINDS, names=[f['t'] for f in F]), dict(x=ar('x', np.int16), z=ar('z', np.int16), kind=ar('k', np.uint8), size=ar('big', np.uint8))); print(len(F), 'names', n // 1024, 'KB', collections.Counter(KINDS[f['k']] for f in F).most_common()); return F
if __name__ == '__main__':
    F = write()
    for q in sys.argv[1:]: print('##', q, [(f['t'], KINDS[f['k']], round(f['x']), round(f['z']), f['big']) for f in F if q.lower() in f['t'].lower()][:6])
