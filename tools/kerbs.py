"""How far the walls stand from the kerbs, all over the finished city, and which parked cars touch a wall or stand on the pavement. Run it after every change of the city data (20 s):
  .venv/bin/python -W ignore tools/kerbs.py [--out shots/kerbs/now.json] [--top 20]
Reads public/world only; where the real city has a pavement say the city's kerbs and lots (raw/curbs.json.gz, raw/parcels.json.gz): real = from the last kerb to the lot line.
bad = a stretch over 6 m long with less than 1.2 m between kerb and wall, where the real one has 1.2 m or more. alley = the same, but the real city has none there either."""
import sys, os, glob, collections, argparse, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline'))
import numpy as np, shapely
from shapely import STRtree
from common import *
from s2_kerbs import real, meet, shoot
STEP, LEAST, RUN, REACH = 2., 1.2, 6., 22.; CAR = (4.5, 1.82)
def read(f):
    i, j = map(int, os.path.basename(f)[:-4].split('_')); m, a = unpack(f); o = np.array((i * T, j * T)); K, W, C = [], [], []
    p = a['kp'].reshape(-1, 2) / 50 + o; e = np.r_[0, np.cumsum(a['ks'].astype(int))]
    for s, t in zip(e[:-1], e[1:]): K += [np.stack([p[s:t - 1], p[s + 1:t]], 1)] if t - s > 1 else []
    if 'b_pts' in a:
        p = a['b_pts'].reshape(-1, 2) / 50 + o; r = np.r_[0, np.cumsum(a['b_ring'].astype(int))]; q = 0
        for k, n in enumerate(a['b_rings'].astype(int)):
            if a['b_min'][k] < 150 and a['b_kind'][k] != 10 and r[q + 1] - r[q] > 2: W.append((int(a['b_id'][k]), p[r[q]:r[q + 1]]))      # stands on the ground, and is no mere roof
            q += n
    if 'c_seed' in a: n = len(a['c_seed']) - m.get('lot', 0); C = np.c_[a['c_pos'].reshape(-1, 2)[:n] / 50 + o, a['c_yaw'][:n] / 65536 * 2 * np.pi]
    return (np.concatenate(K) if K else np.zeros((0, 2, 2))), W, (C if len(C) else np.zeros((0, 3)))
def city():
    with cf.ProcessPoolExecutor(4) as ex: R = list(ex.map(read, sorted(glob.glob(os.path.join(OUT, 'tiles', '*.bin'))), chunksize=60))
    return np.concatenate([r[0] for r in R]), [w for r in R for w in r[1]], np.concatenate([r[2] for r in R])
def edges():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); n = a['e_n'].astype(int); off = np.r_[0, np.cumsum(n)]; P = a['e_pts'].reshape(-1, 2) / 10; f = a['e_flag']; deck = set(unpack(os.path.join(ROOT, 'public', 'bridges', 'bridges.bin'))[1]['e_id'].tolist()); E = []
    for k in range(len(n)):
        c = m['classes'][a['e_cls'][k]]
        if f[k] & 6 or k in deck or c in ('motorway', 'motorway_link', 'path', 'cycleway', 'pedestrian'): continue
        E.append(dict(id=k, p=P[off[k]:off[k + 1]], name=m['names'][a['e_name'][k]], cls=c, wl=a['e_wl'][k] / 10, wr=a['e_wr'][k] / 10, sa=a['e_sa'][k] / 10, sb=a['e_sb'][k] / 10))
    w, d, s, x0, z0 = m['hood']; H = a['hood'].reshape(d, w); hood = lambda x, z: m['hoods'][H[int(np.clip((z - z0) // s, 0, d - 1)), int(np.clip((x - x0) // s, 0, w - 1))]] or '-'; return E, hood
def lots():
    f = os.path.join(RAW, 'lots.npz')
    if not os.path.exists(f): from s2_streets import make_parcels; L = [np.asarray(q.exterior.coords) for _, p, _ in make_parcels() for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon']; np.savez_compressed(f, p=np.concatenate(L).astype(np.float32), n=[len(l) for l in L])
    with np.load(f) as z: return shapely.polygons(shapely.linearrings(z['p'].astype(float), indices=np.repeat(np.arange(len(z['n'])), z['n'])))
def samples(E):
    who, side, at, o, n = [], [], [], [], []
    for i, e in enumerate(E):
        p = e['p']; l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s = np.arange(e['sa'] + 1.5, l[-1] - e['sb'] - 1.5, STEP)
        if not len(s): continue
        j = np.clip(np.searchsorted(l, s, 'right') - 1, 0, len(p) - 2); d = (p[j + 1] - p[j]) / np.maximum(l[j + 1] - l[j], 1e-6)[:, None]; q = p[j] + d * (s - l[j])[:, None]
        for sd in (1, -1): who.append(np.full(len(s), i)); side.append(np.full(len(s), sd)); at.append(s); o.append(q); n.append(np.stack([-d[:, 1], d[:, 0]], 1) * sd)      # 1 = right of the edge
    return map(np.concatenate, (who, side, at, o, n))
def boxes(C, l=CAR[0], w=CAR[1]):
    f = np.stack([np.sin(C[:, 2]), np.cos(C[:, 2])], 1) * l / 2; r = np.stack([f[:, 1], -f[:, 0]], 1) * w / l; c = C[:, :2]; return shapely.polygons(np.stack([c + f + r, c + f - r, c - f - r, c - f + r], 1))
def measure():
    K, W, C = city(); E, hood = edges(); who, side, at, o, n = samples(E); walls = shapely.polygons([shapely.linearrings(p) for _, p in W]); wt = STRtree(walls); ids = np.array([i for i, _ in W]); kt = STRtree(shapely.linestrings(K)); R = real(); rt = STRtree(shapely.linestrings(R)) if len(R) else None
    kerb = shoot(kt, o, n, np.full(len(o), REACH), .3); wall = shoot(wt, o, n, np.where(np.isfinite(kerb), kerb + LEAST + .1, REACH), .8); true = np.full(len(o), np.nan)
    if rt:
        q = np.flatnonzero(np.isfinite(wall)); far = np.minimum(wall[q], REACH) + 8; lot = shoot(STRtree(lots()), o[q], n[q], far, .8); c = shoot(rt, o[q], n[q], far, .5, np.where(np.isfinite(lot), lot + .1, 0)); true[q] = np.where(np.isfinite(lot) & np.isfinite(c), lot - np.where(np.isfinite(c), c, 0), np.nan)
    return dict(K=K, W=walls, ids=ids, C=C, E=E, hood=hood, who=who, side=side, at=at, o=o, n=n, kerb=kerb, wall=wall, true=true, wt=wt, kt=kt)
def runs(M):
    gap = M['wall'] - M['kerb']; low = np.isfinite(M['wall']) & ((gap < LEAST) | ~np.isfinite(M['kerb'])); key = M['who'] * 4 + M['side'] + 1; cut = np.flatnonzero((np.diff(key) != 0) | (np.diff(low.astype(int)) != 0)) + 1; out = []
    for q in np.split(np.arange(len(low)), cut):
        if not low[q[0]] or len(q) * STEP <= RUN: continue
        e = M['E'][M['who'][q[0]]]; w, r = M['wall'][q], M['true'][q]; here = np.minimum(M['kerb'][q], w); ok = np.isfinite(r); rw = float(np.median(r[ok])) if ok.mean() > .3 else None; m = M['o'][q[len(q) // 2]]; lon, lat = unproject(*m)
        out.append(dict(edge=e['id'], side=int(M['side'][q[0]]), a=round(float(M['at'][q[0]]), 1), len=len(q) * STEP, walk=round(float(np.median(w - here)), 2), real=None if rw is None else round(rw, 2), kerb=round(float(np.median(here)), 1), wall=round(float(np.median(w)), 1), name=e['name'], cls=e['cls'], hood=M['hood'](*m), x=round(float(m[0]), 1), z=round(float(m[1]), 1), ll=f'{lat:.5f},{lon:.5f}'))
    return out
def cars(M):
    B = boxes(M['C']); a, b = M['wt'].query(B, 'dwithin', .5); wall = np.zeros(len(B), bool); wall[a] = True; S = boxes(M['C'], CAR[0] - .5, CAR[1] - .3); a, b = M['kt'].query(S, 'intersects'); kerb = np.zeros(len(B), bool); kerb[a] = True; return wall, kerb
if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('--out', default='shots/kerbs/now.json'); q.add_argument('--top', type=int, default=20); q = q.parse_args(); t0 = time.time(); M = measure(); R = runs(M); wall, kerb = cars(M); S = collections.defaultdict(lambda: [0., 0, 0., 0., 0, 0]); hit = set(); houses = collections.Counter()
    bad = [r for r in R if r['real'] is not None and r['real'] >= LEAST]; none = [r for r in R if r['real'] is None]; alley = [r for r in R if r['real'] is not None and r['real'] < LEAST]
    for r in bad:
        s = S[r['hood']]; s[0] += r['len']; s[1] += 1
    ray = {(M['E'][w]['id'], s, round(a, 1)): i for i, (w, s, a) in enumerate(zip(M['who'], M['side'], M['at']))}
    for r in bad:
        for k in range(int(r['len'] / STEP)):
            i = ray.get((r['edge'], r['side'], round(r['a'] + k * STEP, 1)))
            if i is None: continue
            p = shapely.Point(M['o'][i] + M['n'][i] * (M['wall'][i] + .2))
            for b in M['wt'].query(p, 'intersects'): hit.add((r['hood'], int(M['ids'][b])))
    for h, _ in hit: S[h][4] += 1
    for r in alley: S[r['hood']][2] += r['len']
    for r in none: S[r['hood']][3] += r['len']
    for c, w, k in zip(M['C'], wall, kerb):
        if w or k: S[M['hood'](c[0], c[1])][5] += 1
    n = lambda v: round(sum(r['len'] for r in v)); print(f'sides of streets measured {len(M["who"]) * STEP / 1000:.0f} km\nbad {n(bad)} m in {len(bad)} places, {len(hit)} houses | no pavement in the real city either {n(alley)} m | not known {n(none)} m\nparked cars {len(M["C"])}: at a wall {int(wall.sum())}, over the kerb {int(kerb.sum())}')
    print(f'{"":28}{"bad m":>8}{"places":>8}{"houses":>8}{"alley m":>9}{"unknown":>9}{"cars":>6}'); [print(f'{h:28}{s[0]:8.0f}{s[1]:8}{s[4]:8}{s[2]:9.0f}{s[3]:9.0f}{s[5]:6}') for h, s in sorted(S.items(), key=lambda v: -v[1][0])]
    bad.sort(key=lambda r: -r['len'] * (LEAST + .5 - r['walk'])); [print(r['len'], 'm', r['name'], r['cls'], r['hood'], r['ll'], 'walk', r['walk'], 'real', r['real'], 'edge', r['edge'], 'side', r['side']) for r in bad[:q.top]]
    os.makedirs(os.path.dirname(q.out) or '.', exist_ok=True); json.dump(dict(bad=bad, alley=alley, unknown=none, cars=[[round(float(v), 2) for v in c] + [int(w), int(k)] for c, w, k in zip(M['C'], wall, kerb) if w or k]), open(q.out, 'w')); print(round(time.time() - t0), 's')
