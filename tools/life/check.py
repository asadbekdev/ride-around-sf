"""Everybody and everything of features/life against walls, road, posts, tents, stands and each other, and 1.3 m free in front: node tools/life/check.mjs shots/life/posts.json; .venv/bin/python tools/life/check.py shots/life/posts.json"""
import sys, os, json, collections; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'pipeline'))
import numpy as np, x_camps as C, x_life as L
from common import project
from scipy import ndimage
q = json.load(open(sys.argv[1])); bad = collections.Counter(); show = []; seen = set(); far = 0
for what, boxes in L.PARTS:
    box = [(float(project(a, d)[0]), float(project(a, d)[1]), float(project(b, c)[0]), float(project(b, c)[1])) for c, d, a, b in boxes]; t = C.Town(box); t.used[:] = False; L.drawn(t); L.taken(t); S = C.S; solid = t.no; inside = lambda x, z: (int(x // 256), int(z // 256)) in set(t.tiles); own = np.zeros(t.cls.shape, np.int32); walk = np.isin(t.cls, (C.WALK, C.YARD, C.PLAZA))
    for kind, m, x, z, w, d, yaw, k in q['posts']:
        if not inside(x, z) or not any(b[0] - 5 < x < b[2] + 5 and b[1] - 5 < z < b[3] + 5 for b in box): continue
        seen.add(k); g, h = np.meshgrid(np.arange(-w / 2 + .06, w / 2 - .05, .08) if w > .2 else np.array([-.1, 0, .1]), np.arange(-d / 2 + .06, d / 2 - .05, .08) if d > .2 else np.array([-.1, 0, .1])); r = t.at(x + np.cos(yaw) * g + np.sin(yaw) * h, z - np.sin(yaw) * g + np.cos(yaw) * h); wall, road, thing, post = t.drawn[r].mean(), (t.cls[r] == C.ROAD).mean(), t.used[r].mean(), (solid[r] & ~t.drawn[r] & walk[r]).mean(); other = own[r]; other = ((other > 0) & (other != k + 1)).mean()
        for n, v, lim in (('wall', wall, .12), ('road', road, .0), ('tent or stand', thing, .1 if m != 'p' else .25), ('post', post, .2), ('other scene', other, .1)):
            if v > lim: bad[(kind, m, n)] += 1; show.append((n, kind, m, round(x, 1), round(z, 1), round(float(v), 2)))
        own[r] = k + 1
    # what is left of the pavement in front: from every scene outwards there is a way of 1.3 m
    free = ndimage.distance_transform_edt(walk & ~t.no & ~t.used & (own == 0)) / S; lab, _ = ndimage.label(free > .62); tight = 0
    for kind, m, x, z, w, d, yaw, k in q['posts']:
        if m != 'p' or not inside(x, z): continue
        r, c = t.at(np.array([x]), np.array([z])); a, b = slice(max(0, r[0] - 28), r[0] + 28), slice(max(0, c[0] - 28), c[0] + 28)
        if not (lab[a, b] > 0).any(): tight += 1; show.append(('less than 1.3 m', kind, m, round(x, 1), round(z, 1), round(float(free[a, b].max() * 2), 2)))
    off = sum(1 for X, Z in q['ways'] for x, z in zip(X, Z) if inside(x, z) and any(b[0] < x < b[2] and b[1] < z < b[3] for b in box) and (t.no[t.at(np.array([x]), np.array([z]))].any() or t.cls[t.at(np.array([x]), np.array([z]))][0] == C.ROAD)); print(what, 'too tight', tight, 'points of ways in the way of something', off); del t
print(len(q['posts']), 'people and things of', len(seen), 'scenes'); print('\n'.join(f'{n:4d}  {k}' for k, n in bad.most_common())); print(*show[:12], sep='\n'); print('nothing wrong' if not show else f'{len(show)} wrong')
