"""Places of the Overture Maps Foundation in the city -> raw/overture.json.gz, read by x_shops.py. Licences: CDLA Permissive 2.0, Apache 2.0, CC0 1.0 (docs.overturemaps.org/attribution).
Asked for: name, kind, how sure Overture is, whether it is open, position, which source. No phone numbers, mail or web addresses, no street addresses.
Overture keeps calling shops open that closed years ago, so each one is held against the city's register of businesses (DataSF g8m3-pdis, PDDL): is a business of that name running there today? Only the answer is written down (1 yes, -1 it has ended, 0 not known), never a name from the register.
  .venv/bin/python pipeline/x_overture.py [release]      (needs pyarrow; a minute)"""
import collections, gzip, json, os, sys, time
from datetime import date
import numpy as np, requests
import pyarrow.compute as pc, pyarrow.dataset as ds
from pyarrow import fs
from common import RAW, project
from x_shops import KINDS, alike
RELEASE = sys.argv[1] if len(sys.argv) > 1 else '2026-11-18.0'; BOX = (-122.53, 37.70, -122.35, 37.84)
def register():
    """Name, place and whether it has ended, of every business with a place; stays in memory."""
    S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'; out = []; page = 50000; today = date.today().isoformat()
    while True:
        r = S.get('https://data.sf.gov/resource/g8m3-pdis.json', params={'$select': 'dba_name as n,location as p,location_end_date as b,dba_end_date as c,administratively_closed as d', '$where': 'location is not null and dba_name is not null', '$limit': page, '$offset': len(out), '$order': ':id'}, timeout=120); r.raise_for_status(); r = r.json(); out += r
        if len(r) < page: break
    G = collections.defaultdict(list)
    for q in out:
        x, z = map(float, project(*q['p']['coordinates'][:2])); G[int(x // 60), int(z // 60)].append((x, z, q['n'], not (q.get('d') or min([v[:10] for v in (q.get('b'), q.get('c')) if v] or ['9']) <= today)))
    print('register', len(out)); return G
def check(G, n, lo, la):
    x, z = map(float, project(lo, la)); l = [q[3] for i in (-1, 0, 1) for j in (-1, 0, 1) for q in G.get((int(x // 60) + i, int(z // 60) + j), ()) if np.hypot(q[0] - x, q[1] - z) < 60 and alike(n, q[2])]; return 1 if any(l) else -1 if l else 0
def main():
    t = time.time(); d = ds.dataset(f'overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/', filesystem=fs.S3FileSystem(anonymous=True, region='us-west-2'), format='parquet'); have = set(d.schema.names); print(sorted(have))
    b = lambda k: pc.field('bbox', k); cut = (b('xmin') > BOX[0]) & (b('xmax') < BOX[2]) & (b('ymin') > BOX[1]) & (b('ymax') < BOX[3])
    cols = [c for c in ('names', 'categories', 'taxonomy', 'basic_category', 'confidence', 'operating_status', 'bbox', 'sources') if c in have]; rows = d.to_table(columns=cols, filter=cut).to_pylist(); out = []
    for r in rows:
        n = (r.get('names') or {}).get('primary'); c = (r.get('categories') or {}).get('primary') or (r.get('taxonomy') or {}).get('primary') or r.get('basic_category') or ''
        if n: out.append([n, c, round(r['confidence'] or 0, 3), r.get('operating_status') or '', round(r['bbox']['xmin'], 6), round(r['bbox']['ymin'], 6), sorted({s['dataset'] for s in r.get('sources') or []})])
    G = register(); [p.append(check(G, p[0], p[4], p[5])) for p in out if p[2] >= .75 and p[3] == 'open' and (p[1] in KINDS or p[1].endswith('restaurant'))]; print('in the register', collections.Counter(p[7] for p in out if len(p) > 7))
    with gzip.open(os.path.join(RAW, 'overture.json.gz'), 'wt') as f: json.dump(dict(release=RELEASE, places=out), f, ensure_ascii=False)
    print(len(rows), 'places,', len(out), 'with a name,', round(time.time() - t), 's')
if __name__ == '__main__': main()
