"""Where the traffic of the freeways runs: carriageways of motorways, their ramps and the two great bridges strung together, a point every 12 m, and the lamps beside them. Writes public/freeway/freeway.bin.
   .venv/bin/python pipeline/x_freeway.py      (after x_bridges.py and whatever changes the ground; needs graph.bin, bridges.bin, the tiles and the heights in raw/stage)"""
import collections, os
import numpy as np, shapely
from common import *
from s1_read import dem, H_at
STEP = 12.; LAMP = 62.; PUB = os.path.join(ROOT, 'public')

def whose(name, p, long):
    """2: the Golden Gate Bridge has lamps of its own; 1: the western half of the Bay Bridge is lit but has no masts of ours."""
    return 2 if name == 'Golden Gate Bridge' else 1 if 'Eisenhower' in name and max(p[0, 0], p[-1, 0]) < 6290 and long > 2000 else 0

class Land:
    """The ground as it is drawn: heights out of the tiles, from the survey where there is no tile."""
    def __init__(s, H): s.H, s.t = H, {}
    def tile(s, i, j):
        if (i, j) not in s.t:
            f = os.path.join(PUB, 'world', 'tiles', f'{i}_{j}.bin'); s.t[i, j] = None
            if os.path.exists(f): d = unpack(f)[1]['h'].reshape(67, 67).astype(np.int64); d[:, 0] = np.cumsum(d[:, 0]); s.t[i, j] = np.cumsum(d, 1) / 100
        return s.t[i, j]
    def __call__(s, X, Z):
        out = np.array(H_at(s.H, X, Z), float)
        for k, (x, z) in enumerate(zip(X, Z)):
            i, j = int(x // T), int(z // T); h = s.tile(i, j)
            if h is None: continue
            u, v = (min(max(q / 4 + 1, 0), 65.999) for q in (x - i * T, z - j * T)); c, r = int(u), int(v); f, g = u - c, v - r; out[k] = (h[r, c] * (1 - f) + h[r, c + 1] * f) * (1 - g) + (h[r + 1, c] * (1 - f) + h[r + 1, c + 1] * f) * g
        return out

def lamps(runs, H):
    """Masts every 62 m along the right edge, on wide roads along the left one too, half way between; none in the lanes of another road, none in tunnels. x, y, z of the foot, where its arm points (256 = once round), kind: 1 light only, 2 on a deck."""
    lines = [shapely.LineString(np.c_[x, z]) for x, y, z, w, h, own, link in runs]; tree = shapely.STRtree(lines); out = []
    for i, (x, y, z, w, h, own, link) in enumerate(runs):
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))]); tx, tz = np.gradient(x, s), np.gradient(z, s)
        for side in (1, -1):
            for t in np.arange(LAMP / 2 if side > 0 else LAMP, s[-1] - 18, LAMP):
                at = lambda v: float(np.interp(t, s, v)); k = min(int(np.searchsorted(s, t)), len(s) - 1); W, X, Y, Z = at(w), at(x), at(y), at(z)
                if h[max(k - 1, 0):k + 2].any() or own[k] == 2 or side < 0 and W < 15: continue
                a, b = at(tx), at(tz); l = np.hypot(a, b); a, b = a / l * side, b / l * side; high = Y - float(H(np.array([X]), np.array([Z]))[0]) > 1.6; v = W / 2 + (.33 if high else .9); p = (X - b * v, Z + a * v); g = float(H(np.array([p[0]]), np.array([p[1]]))[0]); Y1 = g if not high and abs(g - Y) < 2 else Y; q = shapely.Point(p)
                clash = lambda j: (lambda e: abs(np.interp(e, np.concatenate([[0], np.cumsum(np.hypot(np.diff(runs[j][0]), np.diff(runs[j][2])))]), runs[j][1]) - Y) < 5 and lines[j].distance(q) < np.interp(e, np.linspace(0, lines[j].length, len(runs[j][3])), runs[j][3]) / 2 + .5)(lines[j].project(q))
                if any(clash(j) for j in tree.query(q, 'dwithin', 14) if j != i): continue
                out.append((p[0], Y1 + (.85 if high else 0), p[1], round(np.degrees(np.arctan2(-a, b)) / 360 * 256) % 256, int(own[k] == 1) | 2 * int(high)))
    return np.array(out)

def main():
    m, a = unpack(os.path.join(PUB, 'world', 'graph.bin')); _, b = unpack(os.path.join(PUB, 'bridges', 'bridges.bin')); H = Land(dem()); C = m['classes']; o = np.concatenate([[0], np.cumsum(a['e_n'].astype(int) * 2)]); q = np.concatenate([[0], np.cumsum(b['e_n'].astype(int))]); deck = {int(i): b['y'][q[k]:q[k + 1]] / 100 for k, i in enumerate(b['e_id'])}; E = {}
    for k in range(len(a['e_n'])):
        c, f = C[a['e_cls'][k]], int(a['e_flag'][k])
        if c not in ('motorway', 'motorway_link', 'trunk') or not f & 128: continue
        p = a['e_pts'][o[k]:o[k + 1]].reshape(-1, 2) / 10; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        if s[-1] < .5: continue
        E[k] = dict(p=p, s=s, a=int(a['e_ab'][k * 2]), b=int(a['e_ab'][k * 2 + 1]), link=c == 'motorway_link', n=max(1, int(a['e_lanes'][k])), w=(int(a['e_wl'][k]) + int(a['e_wr'][k])) / 10, y=deck.get(k), hid=bool(f & 4), own=whose(m['names'][a['e_name'][k]], p, s[-1]))
    way = lambda e, end: (lambda d: d / (np.hypot(*d) or 1))(e['p'][-1] - e['p'][-2] if end else e['p'][1] - e['p'][0]); out = collections.defaultdict(list); [out[e['a']].append(k) for k, e in E.items()]; into = collections.defaultdict(list); [into[e['b']].append(k) for k, e in E.items()]
    # who goes on into whom: straight on, and of the same kind before the other
    nxt, pre, pairs = {}, {}, []
    for n, l in into.items():
        for i in l:
            for j in out.get(n, []):
                d = way(E[i], True) @ way(E[j], False)
                if d > .8: pairs.append((-d - .5 * (E[i]['link'] == E[j]['link']) - .02 * min(E[i]['n'], E[j]['n']), i, j))
    for _, i, j in sorted(pairs):
        if i not in nxt and j not in pre: nxt[i] = j; pre[j] = i
    seen, runs = set(), []
    for k in sorted(E, key=lambda k: k in pre):
        if k in seen: continue
        r = [k]; seen.add(k)
        while r[-1] in nxt and nxt[r[-1]] not in seen: r.append(nxt[r[-1]]); seen.add(r[-1])
        runs.append(r)
    X, Y, Z, N, W, F, R, all, DL, DR = [], [], [], [], [], [], [], [], [], []
    for r in runs:
        L = sum(E[k]['s'][-1] for k in r)
        if L < 70: continue
        g = max(3, int(round(L / STEP)) + 1); t = np.linspace(0, L, g); x, y, z, n, w, h, own, dk = (np.zeros(g) for _ in range(8)); at = 0
        for k in r:
            e = E[k]; i = (t >= at - 1e-6) & (t <= at + e['s'][-1] + 1e-6); u = np.clip(t[i] - at, 0, e['s'][-1]); x[i] = np.interp(u, e['s'], e['p'][:, 0]); z[i] = np.interp(u, e['s'], e['p'][:, 1])
            y[i] = np.interp(u / e['s'][-1], np.linspace(0, 1, len(e['y'])), e['y']) if e['y'] is not None else H(x[i], z[i]); dk[i] = e['y'] is not None; n[i] = e['n']; w[i] = e['w']; h[i] = e['hid']; own[i] = e['own']; at += e['s'][-1]
        k = np.array([1, 2, 3, 2, 1]) / 9; soft = lambda v: np.convolve(np.pad(v, 2, 'edge'), k, 'valid')
        x[1:-1], z[1:-1], y[1:-1] = soft(x)[1:-1], soft(z)[1:-1], np.where(h, y, soft(y))[1:-1]
        # on the ground a road leans as the land does, up to a metre from edge to edge: how much higher the outer lanes lie than the middle, on the left and on the right
        flat = (dk + h) > 0; near = np.convolve(np.pad(flat, 1, 'edge'), [1, 1, 1], 'valid') > 0; y = np.where(near, y, H(x, z)); tx, tz = np.gradient(x), np.gradient(z); l = np.hypot(tx, tz) + 1e-9; v = np.maximum(w / 2 - 1.6, .5); dl, dr = (np.where(flat, 0, np.clip(H(x - s * tz / l * v, z + s * tx / l * v) - y, -1.5, 1.5)) for s in (-1, 1)); dl, dr = (np.where(flat, 0, soft(q)) for q in (dl, dr)); DL.append(dl); DR.append(dr); R += [g, int(E[r[0]]['link'])]; X.append(x); Y.append(y); Z.append(z); N.append(n); W.append(w); F.append(h); all.append((x, y, z, w, h, own, E[r[0]]['link']))
    P = lamps(all, H); c = lambda l: np.concatenate(l); d = os.path.join(PUB, 'freeway'); os.makedirs(d, exist_ok=True)
    n = pack(os.path.join(d, 'freeway.bin'), {'step': STEP}, dict(run=np.array(R, np.uint16), x=np.round(c(X) * 4).astype(np.int32), z=np.round(c(Z) * 4).astype(np.int32), y=np.round(c(Y) * 100).astype(np.int16), n=c(N).astype(np.uint8), w=np.round(c(W) * 10).astype(np.uint8), hid=c(F).astype(np.uint8), dl=np.round(c(DL) * 100).astype(np.int16), dr=np.round(c(DR) * 100).astype(np.int16), lx=np.round(P[:, 0] * 10).astype(np.int32), lz=np.round(P[:, 2] * 10).astype(np.int32), ly=np.round(P[:, 1] * 100).astype(np.int16), la=P[:, 3].astype(np.uint8), lk=P[:, 4].astype(np.uint8)))
    print('runs', len(R) // 2, 'points', len(c(X)), 'km', round(len(c(X)) * STEP / 1000, 1), 'lane km', round((c(N) * STEP).sum() / 1000), 'links', sum(R[1::2]), 'kB', round(n / 1000) if n else '', 'lamps', len(P), 'on decks', int((P[:, 4] >= 2).sum())); print('longest', sorted(((g - 1) * 12 for g in R[::2]))[::-1][:12])
if __name__ == '__main__': main()
