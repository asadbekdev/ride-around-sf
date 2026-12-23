"""Roofs of the city from the air, for s4_buildings.py. Two laser surveys, both free of rights:
  2025  NOAA, San Francisco Bay - Delta Estuary (flown 22 August to 6 October 2025, CC0): the eastern half of the city, points on buildings are marked
  2023  USGS, CA_SanFrancisco_1_B23 (flown 20 April 2023, public domain): the whole city, buildings and trees are not told apart; read where the newer one does not reach
Runs once, by hand, and not with .venv, because it needs laspy and lazrs: python3 -m venv /tmp/v; /tmp/v/bin/pip install numpy scipy requests laspy lazrs pyproj pillow; /tmp/v/bin/python pipeline/x_heights.py [2025] [2023]
Reads the upper levels of the point trees (about a point a square metre, a square at a time, finished squares are kept in raw/heights.part), 1 GB each, and keeps only one set of grids, raw/heights.npz:
  top   1 m cells, decimetres above the ground + 10 of the highest first return (not of leaves, if anything else was hit); 1 = ground, water or a bridge; 0 = nothing was hit
  flag  1 m cells: 1 a pulse came back more than once here (leaves, edges, wires), 2 marked as a building (many a high roof is not), 4 from the newer survey, 8 marked as leaves and nothing else (newer survey only)
  ground 4 m nodes, centimetres NAVD88, holes filled from what is near"""
import io, collections, sys
from concurrent.futures import ThreadPoolExecutor
import requests, laspy
from pyproj import Transformer
from scipy import ndimage
from common import *
SURVEYS = {'2025': ('https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/entwine/geoid18/14673/', 'EPSG:32610', 10, 7), '2023': ('https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanFrancisco_1_B23/', 'EPSG:3857', 6, 3)}      # address, projection, deepest level (1.0 and 2.0 m between points), level of the squares
PART = os.path.join(RAW, 'heights.part'); NX, NZ = int((I1 - I0) * T), int((J1 - J0) * T); GX, GZ = NX // 4, NZ // 4
S = requests.Session(); S.headers['User-Agent'] = 'city-build/0.1'; seen = collections.Counter(); pool = ThreadPoolExecutor(8)
def get(url):
    for n in range(7):
        try: r = S.get(url, timeout=60); r.raise_for_status(); seen['bytes'] += len(r.content); return r.content
        except Exception as e: err = e; time.sleep(1.5 * (n + 1))
    raise err
def grids(got):
    """Only the cells that were hit: [cell, ..] and what was found there."""
    P, c, first, many = map(np.concatenate, zip(*got)); cell = np.minimum(P[:, 1].astype(np.uint32), NZ - 1) * NX + np.minimum(P[:, 0].astype(np.uint32), NX - 1); flat = np.isin(c, (2, 9, 17, 20)); z = P[:, 2]; no = np.isin(c, (80, 81, 90))
    def best(m, v, f, none): u, i = np.unique(cell[m], return_inverse=True); o = np.full(len(u), none, np.float32); f.at(o, i, v[m]); return u, o
    g = c == 2; gc = (P[g, 1] / 4).round().clip(0, GZ - 1).astype(np.uint32) * GX + (P[g, 0] / 4).round().clip(0, GX - 1).astype(np.uint32); u, i = np.unique(gc, return_inverse=True); b = c == 6
    leaf = np.isin(c, (3, 4, 5)); tu, tv = best(first & ~flat & ~no, z, np.maximum, -99); hu, hv = best(first & ~flat & ~no & ~leaf, z, np.maximum, -99); tv[np.searchsorted(tu, hu)] = hv
    return dict(tu=tu, tv=tv, hu=hu, bu=np.unique(cell[first & b]), fu=np.unique(cell[flat]), mu=np.unique(cell[many]), gu=u, gs=np.bincount(i, z[g], len(u)).astype(np.float32), gn=np.bincount(i, minlength=len(u)).astype(np.uint16))
def survey(year):
    url, crs, deep, top_ = SURVEYS[year]; go = Transformer.from_crs('EPSG:4326', crs, always_xy=True); come = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True); FILE = os.path.join(PART, f'all_{year}.npz')
    tiles = [tuple(t) for t in json.load(open(os.path.join(OUT, 'index.json')))['tiles']]
    if year == '2023' and os.path.exists(os.path.join(PART, 'all_2025.npz')):      # only where the newer survey found next to nothing, and one tile around that
        n = np.load(os.path.join(PART, 'all_2025.npz'))['top'].reshape(J1 - J0, int(T), I1 - I0, int(T)); n = (n > 0).mean((1, 3)); full = ndimage.binary_erosion(n > .25); tiles = [t for t in tiles if not full[t[1] - J0, t[0] - I0]]
    a = np.array(tiles) * T; q = [np.stack(go.transform(*unproject(a[:, 0] + u, a[:, 1] + v))) for u in (0, T) for v in (0, T)]; lo, hi = np.min(q, 0), np.max(q, 0); X0, Y0, _, X1, *_ = json.loads(get(url + 'ept.json'))['bounds']; W = X1 - X0
    def wanted(k): l, i, j, _ = map(int, k.split('-')); w = W / 2 ** l; return l <= deep and bool(((X0 + i * w < hi[0]) & (X0 + (i + 1) * w > lo[0]) & (Y0 + j * w < hi[1]) & (Y0 + (j + 1) * w > lo[1])).any())
    H, todo = {}, ['0-0-0-0']
    while todo:
        pages = list(pool.map(lambda k: json.loads(get(url + f'ept-hierarchy/{k}.json')), todo)); todo = []
        for k, v in ((k, v) for p in pages for k, v in p.items() if v and wanted(k)):
            if v == -1: todo.append(k)
            else: H[k] = v
    def points(k):
        l = laspy.read(io.BytesIO(get(url + f'ept-data/{k}.laz'))); x, z = project(*come.transform(np.asarray(l.x), np.asarray(l.y))); c = np.asarray(l.classification); n = np.asarray(l.number_of_returns); r = np.asarray(l.return_number)
        ok = ~np.asarray(l.withheld).astype(bool) & (c != 7) & (c != 18) & (x >= I0 * T) & (x < I1 * T) & (z >= J0 * T) & (z < J1 * T)      # 7, 18: noise below and above
        return np.stack([x - I0 * T, z - J0 * T, np.asarray(l.z)], 1)[ok].astype(np.float32), c[ok].astype(np.uint8), (r == 1)[ok], (n > 1)[ok]
    jobs = collections.defaultdict(list)
    for k in sorted(H): l, i, j, _ = map(int, k.split('-')); jobs[f'{i >> l - top_}_{j >> l - top_}' if l >= top_ else 'coarse'].append(k)
    east = lambda n: -int(n.split('_')[0]) if '_' in n else -999; jobs = {n: jobs[n] for n in sorted(jobs, key=east)}; os.makedirs(PART, exist_ok=True); print(year, 'boxes', len(H), 'points', round(sum(H.values()) / 1e6), 'M, squares', len(jobs), flush=True); path = lambda n: os.path.join(PART, f'{year}_{n}.npz')
    for n, (name, ks) in enumerate(jobs.items()):
        if os.path.exists(path(name)): continue
        t = time.time(); np.savez_compressed(path(name) + '.tmp.npz', **grids(list(pool.map(points, ks)))); os.replace(path(name) + '.tmp.npz', path(name)); print(n + 1, name, len(ks), 'boxes', round(seen['bytes'] / 1e6), 'MB so far', f'{time.time() - t:.0f}s', flush=True)
    def parts():
        for n in jobs: q = np.load(path(n)); a = q['tu'] < NX * NZ; yield {k: q[k] for k in q.files} | {'tu': q['tu'][a], 'tv': q['tv'][a]} | {k: q[k][q[k] < NX * NZ] for k in ('hu', 'bu', 'fu', 'mu') if k in q}
    gs, gn = np.zeros(GX * GZ), np.zeros(GX * GZ)
    for q in parts(): np.add.at(gs, q['gu'], q['gs']); np.add.at(gn, q['gu'], q['gn'])
    has = (gn > 0).reshape(GZ, GX); g = np.where(gn > 0, gs / np.maximum(gn, 1), 0).reshape(GZ, GX); i = ndimage.distance_transform_edt(~has, return_distances=False, return_indices=True); near = g[tuple(i)]
    w = ndimage.gaussian_filter(has.astype(float), 2.5); soft = ndimage.gaussian_filter(np.where(has, g, 0), 2.5) / np.maximum(w, 1e-9); ground = np.where(has, g, np.where(w > .02, soft, near)).astype(np.float32)
    top, flag = np.zeros(NX * NZ, np.uint16), np.zeros(NX * NZ, np.uint8)
    def above(u, z): x, y = u % NX + .5, u // NX + .5; h = z - ndimage.map_coordinates(ground, [y / 4, x / 4], order=1, mode='nearest'); return np.where(h < 1, 1, np.clip(np.round(h * 10) + 10, 1, 9999)).astype(np.uint16)
    for q in parts():
        u = q['fu']; top[u] = np.maximum(top[u], 1); u = q['tu']; v = above(u, q['tv']); leaf = ~np.isin(u, q.get('hu', u)); had = (top[u] > 1) & ((flag[u] & 8) == 0); wood = (flag[u] & 8) > 0; top[u] = np.where(leaf & had, top[u], np.where(~leaf & wood, v, np.maximum(top[u], v))); flag[u] = np.where(leaf & ~had, flag[u] | 8, np.where(leaf, flag[u], flag[u] & 247)); flag[q['bu']] |= 2
        flag[q['mu']] |= 1
    np.savez_compressed(FILE + '.tmp.npz', top=top.reshape(NZ, NX), flag=flag.reshape(NZ, NX), ground=np.round(ground * 100).astype(np.int16)); os.replace(FILE + '.tmp.npz', FILE); print(FILE, round(os.path.getsize(FILE) / 1e6), 'MB; hit', round(float((top > 0).mean()), 3), 'of all cells', flush=True)
def merge():
    """The newer survey wherever it looked, the older one elsewhere."""
    a, b = (np.load(os.path.join(PART, f'all_{y}.npz')) for y in ('2025', '2023')); FILE = os.path.join(RAW, 'heights.npz'); dense = lambda t: ndimage.uniform_filter((t > 0).reshape(NZ // 8, 8, NX // 8, 8).mean((1, 3)), 5); n, o = dense(a['top']), dense(b['top'])
    new = ndimage.binary_erosion(n > .3, iterations=2) | (n > o); big = new.repeat(8, 0).repeat(8, 1); half = new.repeat(2, 0).repeat(2, 1)      # the rim of the newer one is thin
    np.savez_compressed(FILE + '.tmp.npz', top=np.where(big, a['top'], b['top']), flag=np.where(big, a['flag'] | 4, b['flag']), ground=np.where(half, a['ground'], b['ground'])); os.replace(FILE + '.tmp.npz', FILE); print(FILE, round(os.path.getsize(FILE) / 1e6), 'MB, of that new', round(float(big.mean()), 3), '; raw/heights.part can go')
if __name__ == '__main__':
    for y in sys.argv[1:] or ('2025', '2023'): survey(y)
    if not sys.argv[1:]: merge()
