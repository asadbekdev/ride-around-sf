"""Where the painted bicycle lanes run, for the way along a route (docs/guide.md): public/guide/lanes.bin. Reads the bicycles painted on the ground (ground/marks.bin) and hangs them on the
streets of graph.bin: for every edge with a lane, how far to the right of its line the lane lies, in decimetres, ridden along the edge (f) and against it (b); -128: no lane. 5 s, after x_ground.py and x_valencia.py."""
import os, sys, collections, numpy as np
from shapely import STRtree, LineString, Point
sys.argv = sys.argv[:1]; import x_ground as G; from common import ROOT, OUT, T, pack, unpack
def main():
    run, w0, w1, w2, _ = G.read_marks(); at = lambda w, i, j: np.stack([(w & 65535) / 200 - 32 + i * T, (w >> 16) / 200 - 32 + j * T], 1); P, D = [], []
    for i, j, a, n, _ in run:
        a0, a1, w = w0[a:a + n], w1[a:a + n], w2[a:a + n]; k = ((w & 255) == G.SYM) & ((w >> 8 & 31) == G.BIKE); p, q = at(a0[k].astype(np.int64), i, j), at(a1[k].astype(np.int64), i, j); P.append((p + q) / 2); D.append(q - p)
    P, D = np.concatenate(P), np.concatenate(D); _, k = np.unique(np.round(P * 2), axis=0, return_index=True); P, D = P[k], D[k] / np.hypot(*D[k].T)[:, None]
    m, g = unpack(os.path.join(OUT, 'graph.bin')); n = len(g['e_n']); o = np.r_[0, np.cumsum(g['e_n'].astype(int))]; pts = g['e_pts'].reshape(-1, 2) / 10; L = [LineString(pts[o[k]:o[k + 1]]) for k in range(n)]; name = g['e_name']; ab = g['e_ab'].reshape(-1, 2); tun = g['e_flag'] & 4; tree = STRtree(L)
    got = collections.defaultdict(list); lost = 0
    for p, d in zip(P, D):
        best = None
        for k in tree.query(Point(p).buffer(14)):
            if tun[k]: continue
            l = L[k]; s = l.project(Point(p)); a, b = [np.array(l.interpolate(np.clip(s + q, 0, l.length)).coords[0]) for q in (-1, 1)]; t = (b - a) / max(np.hypot(*(b - a)), 1e-6); c = t @ d; v = (p - (a + b) / 2) @ np.array([-t[1], t[0]]); far = l.distance(Point(p)); room = (g['e_wr'][k] if v > 0 else g['e_wl'][k]) / 10
            if abs(c) > .95 and far < room and 0 < s < l.length and (best is None or far / room < best[0]): best = far / room, k, 0 if c > 0 else 1, v * (1 if c > 0 else -1)
        if best: got[best[1], best[2]].append(best[3])
        else: lost += 1
    F = np.full((n, 2), np.nan)
    for (k, w), v in got.items(): F[k, w] = np.median(v)
    # pieces too short for a painted bicycle take the lane of the piece before or after them
    out = collections.defaultdict(list); bike = g['e_flag'] >> 3 & 3; first = np.isfinite(F).any(1).sum()
    for k, (a, b) in enumerate(ab): out[a].append(k); out[b].append(k)
    for _ in range(3):
        N = F.copy()
        for k in np.flatnonzero(bike > 0):
            for w in (0, 1):
                if np.isfinite(F[k, w]): continue
                v = [F[q, w if (ab[q][0] == ab[k][1]) or (ab[q][1] == ab[k][0]) else 1 - w] for x in ab[k] for q in out[x] if q != k and name[q] == name[k]]; v = [q for q in v if np.isfinite(q)]
                if v: N[k, w] = np.mean(v)
        F = N
    e = np.flatnonzero(np.isfinite(F).any(1)); q = np.where(np.isfinite(F[e]), np.clip(np.round(F[e] * 10), -127, 127), -128).astype(np.int8); os.makedirs(os.path.join(ROOT, 'public', 'guide'), exist_ok=True)
    s = pack(os.path.join(ROOT, 'public', 'guide', 'lanes.bin'), {}, dict(e=np.diff(e, prepend=0).astype(np.uint16), f=q[:, 0], b=q[:, 1])); print('painted bicycles', len(P), 'not on a street', lost, 'edges', first, '->', len(e), 'bytes', s)
    fell = [k for k in e if m['names'][name[k]] == 'Fell Street']; print('Fell Street', [tuple(np.round(F[k], 1)) for k in fell][:6], 'the lanes lie', np.nanpercentile(F, [1, 25, 50, 75, 99]).round(1))
if __name__ == '__main__': main()
