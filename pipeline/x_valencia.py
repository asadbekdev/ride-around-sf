"""Valencia Street, 15th to 23rd: the bicycle lane runs along the kerb (since 2025), then a buffer with posts, then the parked cars, then the traffic.
Changes only this stretch, all of it at once, and nothing if it is done already (a second run leaves every byte as it is):
  public/world/graph.bin      the middle line of the street, which the map has up to 2 m too far west, goes to the real middle between the kerbs (cars, riders and paint go by it); the side streets end there
  public/world/tiles/5_1..7   the cars parked there stand OUT metres further from the kerb: same cars, same order
  public/ground/marks.bin     the paint; public/ground/posts.bin the posts, drawn by src/features/wheels/posts.ts
Must run after x_ground.py, x_parks.py, x_spots.py and x_yards.py, before x_wear.py (broken glass lies beside parked cars) and x_lots.py.
  .venv/bin/python -W ignore pipeline/x_valencia.py [--dry]      (--dry only says what it would do)
Widths: SFMTA, staff report on the Mid-Valencia Curbside Protected Bikeway (sfmta.com/media/41107), 15th to 19th: lane 5 ft, buffer 3 ft, parking 8 ft, traffic 10 to 11 ft each way. Our street is 15.3 m from kerb to kerb, 0.7 m less than that needs, so each is a little narrower."""
import sys
import numpy as np, shapely
from shapely.geometry import LineString, Point
from common import *
import x_ground as G
BIKE, BUFFER, PARK = 1.45, .75, 2.15; OUT_ = BIKE + BUFFER          # from the kerb outwards
NAME, Z0, Z1, I, JS = 'Valencia Street', 382.8, 1808.9, 5, range(1, 8)      # 15th Street, 23rd Street; the tiles it lies in
GUTTER = .42; tile = lambda j: os.path.join(OUT, 'tiles', f'{I}_{j}.bin'); u8 = G.u8

class Street:
    """The edges of the stretch, north to south (every one of them is drawn that way), with the kerbs beside them."""
    def __init__(s, m, a, kerbs):
        s.m, s.a = m, a; s.n = a['e_n'].astype(int); s.off = np.r_[0, np.cumsum(s.n * 2)]; s.ab = a['e_ab'].reshape(-1, 2).astype(int); s.names = np.array([m['names'][k] for k in a['e_name']]); s.pts = a['e_pts'].copy(); s.pos = a['n_pos'].copy()
        E = [k for k in np.nonzero(s.names == NAME)[0] if s.line(k)[:, 1].min() > Z0 - .5 and s.line(k)[:, 1].max() < Z1 + .5]; s.E = sorted(E, key=lambda k: s.line(k)[0, 1]); s.nodes = [s.ab[s.E[0], 0]] + [s.ab[k, 1] for k in s.E]
        assert len(s.E) == 15 and all(s.ab[p, 1] == s.ab[q, 0] for p, q in zip(s.E[:-1], s.E[1:])), 'the street has other pieces than before: look at it again'
        s.t = shapely.STRtree(kerbs); s.k = kerbs
    def line(s, k): return s.pts[s.off[k]:s.off[k + 1]].reshape(-1, 2) / 10
    def wide(s, k):
        """Metres from the line of an edge to the kerb on its right and left, in the middle of what is measured every 2 m."""
        l = LineString(s.line(k)); v = []
        for d in np.arange(1, l.length, 2):
            p, q, r = (np.array(l.interpolate(x).coords[0]) for x in (d, max(d - .5, 0), min(d + .5, l.length))); u = (r - q) / np.hypot(*(r - q)); n = np.array([-u[1], u[0]]); one = []
            for w in (1, -1): ray = LineString([p, p + n * w * 13]); one.append(min((Point(p).distance(ray.intersection(s.k[i])) for i in s.t.query(ray, 'intersects')), default=np.nan))
            v.append(one)
        v = np.array(v); v = v[np.isfinite(v).all(1) & (np.abs(v.sum(1) - 15.33) < .25)]; return np.median(v, 0) if len(v) > 1 else None

def kerbs():
    K = []
    for j in JS:
        _, a = unpack(tile(j)); p = a['kp'].reshape(-1, 2) / 50 + (I * T, j * T); o = 0
        for n in a['ks'].astype(int): K.append(LineString(p[o:o + n])) if n > 1 else None; o += n
    return K

def middle(s):
    """Puts the line of the street between the kerbs, and the ends of the side streets on it. The two nodes at the ends stay where they are: the street beyond them is as it was."""
    w = {k: s.wide(k) for k in s.E}; at = np.array([(s.line(k)[0, 1] + s.line(k)[-1, 1]) / 2 for k in s.E if w[k] is not None]); by = np.array([(w[k][1] - w[k][0]) / 2 for k in s.E if w[k] is not None])
    if np.abs(by).max() < .25: return None
    old = {k: s.line(k).copy() for k in s.E}; whole = np.concatenate([old[k][:-1] for k in s.E] + [old[s.E[-1]][-1:]]); way = np.gradient(whole, axis=0); way /= np.hypot(*way.T)[:, None]; go = np.interp(whole[:, 1], at, by); go[[0, -1]] = 0; new = whole + np.stack([way[:, 1], -way[:, 0]], 1) * go[:, None]; o = 0       # east = left of a street that runs south
    e = {f: s.a[f].copy() for f in ('e_wl', 'e_wr', 'e_sa', 'e_sb')}
    for k in s.E: n = s.n[k]; s.pts[s.off[k]:s.off[k + 1]] = np.round(new[o:o + n] * 10).astype(s.pts.dtype).ravel(); o += n - 1
    for q in s.nodes[1:-1]:
        for k in np.nonzero((s.ab == q).any(1))[0]:
            if k in s.E: here = s.line(k)[0 if s.ab[k, 0] == q else -1]
        was = s.pos[q * 2:q * 2 + 2] / 10; s.pos[q * 2:q * 2 + 2] = np.round(here * 10).astype(s.pos.dtype)
        for k in np.nonzero((s.ab == q).any(1))[0]:
            if k in s.E: continue
            for end in (0, 1):
                if s.ab[k, end] != q: continue
                p = s.line(k); a, b = (p[0], p[1]) if end == 0 else (p[-1], p[-2]); d = (b - a) / (np.hypot(*(b - a)) or 1); f = 'e_sb' if end else 'e_sa'; e[f][k] = u8(e[f][k] - (here - was) @ d * 10); i = s.off[k] if end == 0 else s.off[k + 1] - 2; s.pts[i:i + 2] = np.round(here * 10).astype(s.pts.dtype)      # as far from the crossing as before
    for k in s.E:
        v = s.wide(k); v = np.array([7.67, 7.67]) if v is None else v; e['e_wr'][k], e['e_wl'][k] = u8(v[0] * 10), u8(v[1] * 10)
    print('middle line moved', np.round(by, 2).tolist(), 'm east; now to the kerbs', sorted({(int(e['e_wl'][k]) / 10, int(e['e_wr'][k]) / 10) for k in s.E})); a = dict(s.a); a.update(e, e_pts=s.pts, n_pos=s.pos); return a, old

class Rail:
    """Where something lies along the whole stretch: edge, metres along it, metres to the right of it."""
    def __init__(s, lines): s.l = lines
    def at(s, p):
        best = (np.inf, 0, 0., None)
        for k, q in s.l.items():
            d = q[1:] - q[:-1]; n = np.hypot(*d.T); g = np.r_[0, np.cumsum(n)]; r = p - q[:-1]; t = np.clip((r * d).sum(1) / n ** 2, 0, 1); e = np.hypot(*(r - d * t[:, None]).T); i = int(e.argmin())
            if e[i] < best[0]: best = (e[i], k, g[i] + t[i] * n[i], (d[i] / n[i], ((p - q[i])[1] * d[i][0] - (p - q[i])[0] * d[i][1]) / n[i]))
        return best[1], best[2], best[3][1], best[3][0], best[0]

def park(s, old):
    """The cars at these kerbs, further out."""
    rail = Rail(old); T_ = {}; moved = 0
    for j in JS:
        m, a = unpack(tile(j)); a = dict(a); c = a['c_pos'].reshape(-1, 2) / 50 + (I * T, j * T); own = len(c) - m.get('lot', 0); yaw = a['c_yaw'] / 65536 * 2 * np.pi; new = a['c_pos'].copy(); n = 0
        for i in range(own):
            if not Z0 - 5 < c[i, 1] < Z1 + 5: continue
            k, d, side, u, far = rail.at(c[i]); w = s.a['e_wr' if side > 0 else 'e_wl'][k] / 10; gap = w - abs(side)
            if abs(far - abs(side)) > .05 or not .5 < gap < 1.7 or abs(np.array([np.sin(yaw[i]), np.cos(yaw[i])]) @ u) < .95: continue
            q = c[i] - np.array([-u[1], u[0]]) * np.sign(side) * OUT_; new[i * 2:i * 2 + 2] = np.clip(np.round((q - (I * T, j * T)) * 50), 0, 12799).astype(new.dtype); n += 1
        if n: a['c_pos'] = new; T_[j] = (m, a); moved += n
    print('cars moved', moved, 'in tiles', sorted(T_)); return T_

RANK = lambda w2: (lambda t, what, hw: 0 if t == G.BED and not what else 5 if t == G.BED else 6 if t == G.SURF else 10 if t == G.LINE and what == G.RED else 11 if t == G.LINE and what == G.GREEN else 20 if t == G.TRACK else 24 if t == G.SYM and what & 31 == G.GRATE else 31 if t == G.SYM and what & 31 == G.STALL else 41 if t == G.SYM and what & 31 == G.SPRAY else 40 if t == G.SYM else 50 if t == G.RAMP else 60 if t >= G.KERB else 34 if t == G.LINE and hw > 1000 else 33 if t == G.LINE and hw == 150 else 32 if t == G.LINE and hw == 160 else 30)(int(w2 & 255), int(w2 >> 8 & 255), int(w2 >> 16))
def paint(s, old, a):
    """Takes the old lines of the stretch out of the marks and puts the new ones in, each where its kind lies in the list."""
    run, w0, w1, w2, w3 = G.read_marks(); W = np.stack([w0, w1, w2, w3], 1).astype(np.uint32); _, A = unpack(os.path.join(ROOT, 'public', 'ground', 'marks.bin')); rail = Rail(old); keep = {}; ends = {k: [99., 0.] for k in s.E}; stop, stall, drive, word = set(), set(), set(), set(); gone = {}
    for i, j, at, n, v in run:
        t = W[at:at + n]; keep[i, j] = t
        if i != I or j not in JS: continue
        ok = np.ones(n, bool); P = np.stack([(t[:, 0] & 65535), (t[:, 0] >> 16), (t[:, 1] & 65535), (t[:, 1] >> 16)], 1) / 200 - 32 + (i * T, j * T, i * T, j * T)
        for r in range(n):
            p, q = P[r, :2], P[r, 2:]; m = (p + q) / 2
            if not Z0 - 3 < m[1] < Z1 + 3 or abs(m[0] - np.interp(m[1], (Z0, Z1), (1368.6, 1478.1))) > 14: continue
            k, d, side, u, far = rail.at(m); ty, what, hw = int(t[r, 2] & 255), int(t[r, 2] >> 8 & 255), int(t[r, 2] >> 16); f = (q - p) / (np.hypot(*(q - p)) or 1); par = abs(f @ u); inside = far - abs(side) < .05
            if ty == G.RAMP and what == 2 and inside and abs(side) < 11: drive.add((k, round(d, 1), 1 if side > 0 else -1, hw / 1000))
            if not inside or abs(side) > 10: continue
            kind = None
            if ty == G.BED and par > .98 and abs(side) < .6: kind = 'bed'
            elif ty == G.DOUBLE and par > .98 and abs(side) < .6: kind = 'middle'; e = [rail.at(x) for x in (p, q)]; [ends[y[0]].__setitem__(slice(None), [min(ends[y[0]][0], y[1]), max(ends[y[0]][1], y[1])]) for y in e if y[0] == k]
            elif ty == G.LINE and par > .98 and (what, hw) in ((G.WHITE, 75), (G.WHITE, 50), (G.GREEN, 725)): kind = 'lane'
            elif ty == G.LINE and par < .2 and (what, hw) == (G.WHITE, 160) and min(abs(rail.at(p)[2]), abs(rail.at(q)[2])) < 1: kind = 'stop'; stop.add((k, round(d, 1), 1 if side > 0 else -1))
            elif ty == G.SYM and par > .98 and what in (G.BIKE, G.AHEAD): kind = 'sign'
            elif ty == G.SYM and par > .98 and what == G.STOP: kind = 'word'; word.add((k, round(d, 1), 1 if side > 0 else -1))
            elif ty == G.SYM and par < .2 and what == G.STALL: kind = 'stall'; stall.add((k, round(d, 1), 1 if side > 0 else -1))
            if kind: ok[r] = False; gone[kind] = gone.get(kind, 0) + 1
        keep[i, j] = t[ok]
    print('old records out', gone, 'stop lines', len(stop), 'stalls', len(stall), 'drives', len(drive))
    # --- the new street. Everything is measured from the kerb on its side; H = from the middle to it
    G.REC.clear(); posts = []; once = lambda S_, near: [x for i, x in enumerate(sorted(S_)) if not any(y[0] == x[0] and y[2] == x[2] and abs(y[1] - x[1]) < near for y in sorted(S_)[:i])]; stop, stall, drive, word = once(stop, .6), once(stall, .6), once(drive, .6), once(word, .6); L = {k: s.line(k) for k in s.E}; along = {k: np.r_[0, np.cumsum(np.hypot(*np.diff(L[k], axis=0).T))] for k in s.E}
    H = lambda k, side: a['e_wr' if side > 0 else 'e_wl'][k] / 10
    def ln(k, s0, s1, side, d, hw, col, on=0., per=0., rank=30): G.line(L[k], along[k], s0, s1, side * (H(k, side) - d), hw, col, on, per, rank=rank)
    def pt(k, d, side, v): p, u = G.at_len(L[k], along[k], d); return p + np.array([-u[1], u[0]]) * side * v, u
    def alleys(node):
        """On which sides a street comes in there: 1 = right (west), -1 = left."""
        o = set()
        for k in np.nonzero((s.ab == node).any(1))[0]:
            if k in s.E or s.names[k] == NAME: continue
            p = s.line(k); p = p if s.ab[k, 0] == node else p[::-1]; c = s.pos[node * 2:node * 2 + 2] / 10; f = p[min(1, len(p) - 1)] - c; o.add(1 if f[0] < 0 else -1)
        return o
    ctl = a['n_ctl']
    for x, k in enumerate(s.E):
        n = along[k][-1]; a0, b0 = max(ends[k][0], 0), min(ends[k][1], n); na, nb = s.ab[k]
        if b0 - a0 < 1: a0, b0 = 0., n
        lane = {side: round(H(k, side) - OUT_ - PARK, 2) for side in (1, -1)}
        for beds, (w, flag) in enumerate(((None, 0), (OUT_, 24))):        # all of the street, then once more as far as the parked cars stand, for their oil
            for p, q, g in zip(L[k][:-1], L[k][1:], along[k]): hw = (H(k, -1), H(k, 1)) if w is None else (H(k, -1) - w - .2, H(k, 1) - w - .2); G.put(G.BED, 0, hw, *p, *q, u8(lane[-1] * 10) | u8(lane[1] * 10) << 8 | (2 | flag) << 16 | u8(((g + G.hsh(int(k)) * 90) % 128) * 2) << 24, 0)
        G.line(L[k], along[k], a0, b0, 0., .16, G.YELLOW, t=G.DOUBLE)
        for side in (1, -1):
            # past an alley on the other side the lane goes on; where one comes in, and over the crossings, the green is broken into bars
            open_a, open_b = side in alleys(na) or ctl[na] == 2, side in alleys(nb) or ctl[nb] == 2; s0, s1 = a0 if open_a else 0., b0 if open_b else n; mid = GUTTER + (BIKE - .07 - GUTTER) / 2; hw = (BIKE - .07 - GUTTER) / 2
            ln(k, s0, s1, side, mid, hw, G.GREEN, rank=11); ln(k, s0, s1, side, BIKE, .05, G.WHITE); ln(k, s0, s1, side, OUT_, .05, G.WHITE)
            for node, u0, u1, isopen in ((na, 0., s0, open_a), (nb, s1, n, open_b)):
                if not isopen or u1 - u0 < .4 or node in (s.nodes[0], s.nodes[-1]): continue
                cut = 4.6 if ctl[node] == 2 else 0.; v0, v1 = (u0, u1 - cut) if node == na else (u0 + cut, u1)
                if v1 - v0 > .6: ln(k, v0, v1, side, mid, hw, G.GREEN, .6, 1.2, rank=11)
            shut = [d for e, d, sd, _ in drive if e == k and sd == side]; fw = side > 0       # the right side rides south, as the edge runs
            for d in np.arange(s0 + 2.2, s1 - 2, 3.):        # stripes across the buffer
                if any(abs(d - x_) < 3.2 for x_ in shut): continue
                p, _ = pt(k, d, side, H(k, side) - BIKE - .06); q, _ = pt(k, d + (.55 if fw else -.55), side, H(k, side) - OUT_ + .06); G.put(G.LINE, G.WHITE, .06, *p, *q, G.dash(0), 30)
            for d in np.arange(s0 + .9, s1 - .6, 6.):
                if any(abs(d - x_) < 3.4 for x_ in shut) or G.hsh(int(k) * 977 + int(d * 10) * 2 + (side > 0), 3) < .05: continue        # here and there one is gone
                posts.append(pt(k, d, side, H(k, side) - BIKE - BUFFER / 2)[0])
            for d in np.arange(a0 + 5 if fw else a0 + 9, b0 - 4, 62.): p, u = pt(k, d, side, H(k, side) - mid); u = u if fw else -u; G.symbol(G.BIKE, G.WHITE, p, u, .86, 1.65); G.symbol(G.AHEAD, G.WHITE, p + u * 2.5, u, .46, 1.6)
        for e, d, side in stop:
            if e != k: continue
            u = pt(k, d, side, 0)[1]
            for v0, v1 in ((.2, lane[side]), (H(k, side) - BIKE, H(k, side) - GUTTER)): G.put(G.LINE, G.WHITE, .16, *pt(k, d, side, v0)[0], *pt(k, d, side, v1)[0], G.dash(0), 32)
        for e, d, side in word:
            if e == k: p, u = pt(k, d, side, lane[side] / 2); G.symbol(G.STOP, G.WHITE, p, u if side > 0 else -u, min(2.3, lane[side] * .78), 2.45)
        for e, d, side in stall:
            if e == k: p, u = pt(k, d, side, lane[side] + .3); G.symbol(G.STALL, G.WHITE, p, np.array([u[1], -u[0]]) * side, .95, .78, 31)
    new = G.spread(keep); most = 0; rec, R = [], []; at = 0
    for i, j, _, n, v in run:
        t = keep[i, j]; add = sorted(new.get((i, j), []), key=lambda r: r[0]); out = []; x = 0
        if add:
            assert i == I and j in JS, (i, j)
            for r in t:
                rank = RANK(r[2])
                while x < len(add) and add[x][0] < rank: out.append(add[x][1:]); x += 1
                out.append(tuple(int(c) for c in r))
            out += [r[1:] for r in add[x:]]; t = np.array(out, np.uint32).reshape(-1, 4); most = max(most, len(t))
        R += [i, j, at, len(t), v]; at += len(t); rec.append(t)
    print('new records', sum(len(r) for r in new.values()), 'most in a tile', most, 'posts', len(posts)); return np.concatenate(rec), R, A['var'], np.array(posts)

def painted():
    """Is the new lane in the marks? Not if x_ground.py has been run again on its own."""
    run, _, _, w, _ = G.read_marks(); mine = [w[at:at + n] for i, j, at, n, _ in run if i == I and j in JS]; return any(((r & 255) == G.LINE).any() and (((r & 255) == G.LINE) & ((r >> 8 & 255) == G.GREEN) & (r >> 16 == round((BIKE - .07 - GUTTER) * 500))).any() for r in mine)

def main():
    m, a = unpack(os.path.join(OUT, 'graph.bin')); s = Street(m, a, kerbs()); got = middle(s)
    if got is None and painted(): print('Valencia Street: done already, nothing to do'); return
    if got is None: print('Valencia Street: only the paint is missing'); a, old, tiles = s.a, {k: s.line(k).copy() for k in s.E}, {}
    else: a, old = got; tiles = park(s, old)
    rec, R, var, posts = paint(s, old, a)          # everything is worked out before the first file is written
    if '--dry' in sys.argv: return
    if got: pack(os.path.join(OUT, 'graph.bin'), m, a)
    [pack(tile(j), *t) for j, t in tiles.items()]; mb = G.save(rec, R, var); pack(os.path.join(ROOT, 'public', 'ground', 'posts.bin'), {}, dict(pos=np.round(posts * 50).astype(np.int32).ravel())); print('marks MB', round(mb / 1e6, 2))
if __name__ == '__main__': main()
