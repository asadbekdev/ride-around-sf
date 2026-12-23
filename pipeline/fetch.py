"""Downloads the open data the city is built from into raw/. Safe to run again: finished files are kept."""
import json, math, os, sys, time, gzip, concurrent.futures as cf
import requests
RAW = os.path.join(os.path.dirname(__file__), '..', 'raw')
S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'
BOX = (-122.525, 37.700, -122.350, 37.840)  # west, south, east, north

def save(name, get):
    p = os.path.join(RAW, name)
    if os.path.exists(p) and os.path.getsize(p) > 0: return print('have', name)
    os.makedirs(os.path.dirname(p), exist_ok=True); t = time.time(); data = get()
    with open(p + '.part', 'wb') as f: f.write(data)
    os.replace(p + '.part', p); print(f'{name} {len(data)/1e6:.1f} MB {time.time()-t:.0f}s', flush=True)

def get(url, **params):
    for n in range(6):
        try:
            r = S.get(url, params=params, timeout=180); r.raise_for_status(); return r.content
        except Exception as e:
            err = e; time.sleep(2 * (n + 1))
    raise err

def soda(id, select, where=None, page=50000):
    out = []; offset = 0
    while True:
        q = {'$select': select, '$limit': page, '$offset': offset, '$order': ':id'}
        if where: q['$where'] = where
        rows = json.loads(get(f'https://data.sf.gov/resource/{id}.json', **q)); out += rows; offset += page
        print('  ', id, len(out), flush=True)
        if len(rows) < page: break
    return gzip.compress(json.dumps(out).encode(), 5)

def terrain(z, box):
    n = 2 ** z
    X = lambda lon: int((lon + 180) / 360 * n); Y = lambda lat: int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    jobs = [(x, y) for x in range(X(box[0]), X(box[2]) + 1) for y in range(Y(box[3]), Y(box[1]) + 1)]
    def one(j): save(f'dem/{z}/{j[0]}_{j[1]}.png', lambda: get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{j[0]}/{j[1]}.png'))
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, jobs))

jobs = {
 'osm': lambda: save('sf.osm.pbf', lambda: get('https://download.bbbike.org/osm/bbbike/SanFrancisco/SanFrancisco.osm.pbf')),
 'footprints': lambda: save('footprints.json.gz', lambda: soda('ynuv-fyni', 'mblr,hgt_median_m,hgt_maxcm,gnd_min_m,peak_1st_m,shape', page=20000)),
 'assessor': lambda: save('assessor.json.gz', lambda: soda('wv5m-vpq2', 'parcel_number,use_code,property_class_code,year_property_built,number_of_stories,number_of_units,construction_type', "closed_roll_year='2023'")),
 'roll': lambda: save('heights_roll.json.gz', lambda: soda('wv5m-vpq2', 'parcel_number,use_code,property_class_code,year_property_built,number_of_stories,number_of_units,construction_type', "closed_roll_year='2025'")),      # the newest one; s4_buildings.py lays it over that of 2023, by which the houses' looks were dealt out
 'finished': lambda: save('heights_finished.json.gz', lambda: soda('i98e-djp9', 'permit_number,number_of_proposed_stories,completed_date,location', "permit_type in('1','2') and status='complete' and completed_date>='2023-01-01'")),      # new buildings, by the day the city signed them off: what the laser surveys cannot know
 'parcels': lambda: save('parcels.json.gz', lambda: soda('acdm-wktn', 'blklot,mapblklot,zoning_code,shape', 'active=true', page=20000)),
 'trees': lambda: save('trees.json.gz', lambda: soda('tkzw-k3nq', 'species,mapdbh,latitude,longitude,planttype')),
 'hoods': lambda: save('hoods.json.gz', lambda: soda('gfpk-269f', '*')),
 'curbs': lambda: save('curbs.json.gz', lambda: soda('emxt-b6yg', '*', page=20000)),      # the real kerbs, public domain (PDDL): s2_kerbs.py
 'dem': lambda: terrain(15, BOX),
 'demfar': lambda: terrain(11, (-123.1, 37.35, -121.9, 38.15)),
}
which = sys.argv[1:] or list(jobs)
with cf.ThreadPoolExecutor(5) as ex:
    fs = {ex.submit(jobs[k]): k for k in which}
    for f in cf.as_completed(fs):
        print('DONE' if not f.exception() else f'FAILED {f.exception()!r}'[:300], fs[f], flush=True)
