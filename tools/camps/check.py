"""Checks public/camps/camps.bin with exact shapes (x_camps.py works on a picture of 12.5 cm): nothing in walls, on the road, in the free strip, before doors, on ramps, by hydrants and stops, over each other.
   .venv/bin/python tools/camps/check.py"""
import os, sys, subprocess, collections; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'pipeline'))
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import Polygon, Point, LineString
from common import *
m, a = unpack(os.path.join(ROOT, 'public/camps/camps.bin')); K = m['kinds']; run = a['run'].reshape(-1, 6); have = {(int(r[0]), int(r[1])): r for r in run}
things, places = [], []
for i, j, o, n, p, c in run:
    for k in range(o, o + n): things.append((int(a['o_kind'][k]), i * T + a['o_x'][k] / 250, j * T + a['o_z'][k] / 250, a['o_yaw'][k] / 65536 * 2 * np.pi))
    for k in range(p, p + c): places.append((int(a['p_kind'][k]), i * T + a['p_x'][k] / 250, j * T + a['p_z'][k] / 250, a['p_yaw'][k] / 65536 * 2 * np.pi))
tiles = sorted({(int(x // T) + di, int(z // T) + dj) for _, x, z, _ in things + places for di in (-1, 0, 1) for dj in (-1, 0, 1)} & {tuple(map(int, f[:-4].split('_'))) for f in os.listdir(f'{OUT}/tiles') if f.endswith('.bin')})
wall, road, prop, stop, hyd, H = [], [], [], [], [], {}
R = [.12, .06, .12, .17, .5, .3, .3, .5, .06, .2, .3, .35, .06, .2, .3]
for i, j in tiles:
    q, b = unpack(f'{OUT}/tiles/{i}_{j}.bin'); h = b['h'].reshape(67, 67).astype(np.int64).copy(); h[1:, 0] = h[0, 0] + np.cumsum(h[1:, 0]); H[i, j] = np.cumsum(h, 1) / 100
    if 'b_h' in b:
        P = b['b_pts'].reshape(-1, 2) / 50 + [i * T, j * T]; o = r = 0
        for k in range(len(b['b_h'])):
            for g in range(int(b['b_rings'][k])):
                n = int(b['b_ring'][r]); r += 1; ring = P[o:o+n]; o += n
                if g == 0 and b['b_min'][k] <= 125 and b['b_kind'][k] != 10: wall.append(shapely.make_valid(Polygon(ring)))
    gp = b['gp'].reshape(-1, 2) * (256 / 65535) + [i * T, j * T]; C = b['cell'].reshape(64, 64); road += [shapely.box(i * T + 4 * c, j * T + 4 * r, i * T + 4 * c + 4, j * T + 4 * r + 4) for r, c in zip(*np.nonzero(np.isin(C, (0, 9, 10))))]
    for cls, o, n in q['groups']:
        if cls in (0, 9, 10): road += [Polygon(gp[b['gi'][k:k+3]]) for k in range(o, o + n, 3)]
    prop += [(i * T + x / 50, j * T + z / 50, .12 + s * .011) for x, z, s in zip(b['t_pos'][::2], b['t_pos'][1::2], b['t_size'])]
    for x, z, k in zip(b['p_pos'][::2], b['p_pos'][1::2], b['p_kind']): v = (i * T + x / 50, j * T + z / 50); prop.append((*v, R[k])); k == 7 and stop.append(v); k == 3 and hyd.append(v)
c = unpack(os.path.join(ROOT, 'public/furniture/city.bin'))[1]
for q in c['run'].reshape(-1, 10): prop += [(q[0] * T + c['q_x'][k] / 50, q[1] * T + c['q_z'][k] / 50, .1) for k in range(q[6], q[6] + q[7])] if (int(q[0]), int(q[1])) in H else []
w = json.loads(subprocess.run(['node', os.path.join(ROOT, 'tools/camps/walls.mjs'), *(f'{i}_{j}' for i, j in tiles)], capture_output=True, text=True, cwd=ROOT).stdout)
door = [(LineString([o[:2], o[2:4]]), o[4]) for t in w.values() for o in t['open'] if o[4] in (1, 2, 3)]; ramp = [Point(r[0], r[1]).buffer(r[4]) for t in w.values() for r in t['ramps']]; prop += [tuple(r) for t in w.values() for r in t['round']]
W, D, G, Q, A = STRtree(wall), STRtree([d[0] for d in door]), STRtree(road), STRtree([Point(p[:2]).buffer(p[2]) for p in prop]), STRtree(ramp); S, Y = np.array(stop), np.array(hyd)
def height(x, z): i, j = int(x // T), int(z // T); h = H[i, j]; u, v = (x - i * T) / CELL + 1, (z - j * T) / CELL + 1; c, r = int(u), int(v); f, g = u - c, v - r; return (h[r, c] * (1 - f) + h[r, c+1] * f) * (1 - g) + (h[r+1, c] * (1 - f) + h[r+1, c+1] * f) * g
def box(x, z, y, w, back, front): u, n = np.array([np.cos(y), -np.sin(y)]), np.array([np.sin(y), np.cos(y)]); p = np.array([x, z]); return Polygon([p + u * s * w + n * t for s, t in ((-1, back), (1, back), (1, front), (-1, front))])
bad = collections.defaultdict(list); foot, tilt, bend, back = [], [], [], []
def look(what, x, z, y, w, d, strip=1.3):
    f = box(x, z, y, w / 2 - .03, -d / 2 + .03, d / 2 - .03); far = box(x, z, y, w / 2 - .03, d / 2, d / 2 + strip); say = lambda k: bad[k].append((what, round(x, 1), round(z, 1)))
    if (v := sum(wall[k].intersection(f).area for k in W.query(f))) > .02: say('in a wall')
    if any(road[k].intersection(f).area > .01 for k in G.query(f)): say('on the road or a drive')
    if sum(road[k].intersection(far).area for k in G.query(far)) > .02: say('strip not free: road')
    if len(Q.query(f, 'intersects')): say('on a post, tree or table')
    if strip and len(Q.query(far, 'intersects')): say('strip not free: post, tree or table')
    if strip and sum(wall[k].intersection(far).area for k in W.query(far)) > .02: say('strip not free: wall')
    if len(A.query(f, 'intersects')): say('on a ramp')
    for k in D.query(f, 'dwithin', .3):
        l = door[k][0]; e = np.array(l.coords); t = (e[1] - e[0]) / (l.length or 1)
        if abs(t @ [np.cos(y), -np.sin(y)]) > .8: say('before an opening')
    if len(S) and np.min(np.hypot(*(S - [x, z]).T)) < 4: say('at a stop')
    if len(Y) and np.min(np.hypot(*(Y - [x, z]).T)) < 1.2: say('at a hydrant')
    return f
for k, x, z, y in things:
    w, d = m['size'][k]; foot.append(look(K[k], x, z, y, w, d)); u, n = np.array([np.cos(y), -np.sin(y)]), np.array([np.sin(y), np.cos(y)]); p = np.array([x, z])
    h = {(s, t): height(*(p + u * s * w / 2 + n * t * d / 2)) for s in (-1, 0, 1) for t in (-1, 0, 1)}; sx, sz = (h[1, 0] - h[-1, 0]) / w, (h[0, 1] - h[0, -1]) / d; tilt.append(max(abs(sx), abs(sz))); bend.append(max(abs(h[s, t] - h[0, 0] - s * sx * w / 2 - t * sz * d / 2) for s, t in h))
    if K[k] in ('lean', 'leanlow', 'card'): e = Point(p - n * d / 2); back.append(min([wall[q].distance(e) for q in W.query(e, 'dwithin', 3)] or [9]))
for k, x, z, y in places: look(f'place {k}', x + (.24 if k in (0, 1) else 0) * np.sin(y), z + (.24 if k in (0, 1) else 0) * np.cos(y), y, (.8, .8, 1.9, .5)[k], (1., 1., .6, .5)[k], 0 if k == 3 else 1.3)
F = STRtree(foot); over = [(K[things[i][0]], K[things[j][0]], round(foot[i].intersection(foot[j]).area, 2)) for i in range(len(foot)) for j in F.query(foot[i], 'intersects') if i < j and foot[i].intersection(foot[j]).area > .01]
tents = [n for n, t in enumerate(things) if m['size'][t[0]][0] >= 2 and K[t[0]] not in ('bed', 'mat')]; seen, groups = set(), []
for n in tents:
    if n in seen: continue
    g, todo = 0, [n]; seen.add(n)
    while todo: q = todo.pop(); g += 1; new = [o for o in tents if o not in seen and np.hypot(things[o][1] - things[q][1], things[o][2] - things[q][2]) < 8]; seen.update(new); todo += new
    groups.append(g)
print(len(things), 'things,', len(tents), 'shelters in groups of', dict(sorted(collections.Counter(groups).items()))); print('places', dict(sorted(collections.Counter(p[0] for p in places).items())), len(places))
print('over each other', len(over), over[:6]); print(f'slope under them: most {max(tilt):.3f}, ground off the plane under a footprint: most {max(bend)*100:.1f} cm; leaning ones off the wall: {min(back)*100:.0f} to {max(back)*100:.0f} cm, {sum(b > .3 for b in back)} beyond 30 cm of {len(back)}')
for k, v in sorted(bad.items()): print(f'{k}: {len(v)}', v[:7])
print('nothing wrong' if not bad and not over else 'see above')
