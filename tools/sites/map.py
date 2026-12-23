"""Maps of places as x_sites.py sees them: ground, houses (height), lots, trees, posts. .venv/bin/python tools/sites/map.py out.png half x,z[,name] ..   With public/sites/sites.json there, the sites are drawn in red."""
import sys, os
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pipeline'))
from common import *
import shapely
from PIL import Image, ImageDraw
COL = {0: (90, 90, 95), 1: (205, 205, 200), 2: (225, 215, 190), 3: (150, 190, 120), 4: (220, 200, 170), 5: (240, 230, 180), 6: (110, 160, 100), 7: (120, 180, 110), 8: (215, 205, 215), 9: (170, 165, 160), 10: (120, 160, 210)}
def draw(x, z, half, lots, tree, name, S, sites):
    W = int(half * 2 * S); im = Image.new('RGB', (W, W), (255, 0, 255)); d = ImageDraw.Draw(im); px = lambda q: [((a - x + half) * S, (b - z + half) * S) for a, b in q]
    for i in range(int((x - half) // T), int((x + half) // T) + 1):
        for j in range(int((z - half) // T), int((z + half) // T) + 1):
            p = f'{OUT}/tiles/{i}_{j}.bin'
            if not os.path.exists(p): continue
            m, a = unpack(p); c = a['cell'].reshape(64, 64); X, Z = i * T, j * T
            for r, q in zip(*np.nonzero(c != 255)):
                if abs(X + q * 4 + 2 - x) < half + 3 and abs(Z + r * 4 + 2 - z) < half + 3: d.polygon(px([(X + q * 4, Z + r * 4), (X + q * 4 + 4, Z + r * 4), (X + q * 4 + 4, Z + r * 4 + 4), (X + q * 4, Z + r * 4 + 4)]), COL[int(c[r, q])])
            gp, gi = a['gp'].reshape(-1, 2) * (256 / 65535), a['gi']
            for cls, o, n in sorted(m['groups'], key=lambda g: g[0] == 0):
                for k in range(o, o + n, 3): d.polygon(px([(X + gp[v, 0], Z + gp[v, 1]) for v in gi[k:k+3]]), COL[int(cls)])
            if 'b_h' in a:
                Q = a['b_pts'].reshape(-1, 2) / 50 + [X, Z]; o = r = 0
                for b in range(len(a['b_h'])):
                    for g in range(int(a['b_rings'][b])):
                        n = int(a['b_ring'][r]); r += 1; q = Q[o:o+n]; f = a['b_face'][o:o+n]; o += n
                        if g: continue
                        d.polygon(px(q), (180, 140, 130), (120, 80, 70))
                        for k in range(n):
                            if f[k] == 1: d.line(px([q[k], q[(k + 1) % n]]), (30, 60, 200), 2)
                        if np.abs(q.mean(0) - [x, z]).max() < half: d.text(px([q.mean(0)])[0], f"{a['b_h'][b]/50:.0f}k{a['b_kind'][b]}", (0, 0, 0))
            if 't_pos' in a:
              for u, v, k in zip(a['t_pos'][::2], a['t_pos'][1::2], a['t_size']): c0 = px([(X + u / 50, Z + v / 50)])[0]; d.ellipse([c0[0] - 3, c0[1] - 3, c0[0] + 3, c0[1] + 3], (20, 110, 30))
            if 'p_pos' in a:
              for u, v, k in zip(a['p_pos'][::2], a['p_pos'][1::2], a['p_kind']): c0 = px([(X + u / 50, Z + v / 50)])[0]; d.rectangle([c0[0] - 1, c0[1] - 1, c0[0] + 1, c0[1] + 1], (230, 90, 20))
            if 'c_pos' in a:
                for u, v, w in zip(a['c_pos'][::2], a['c_pos'][1::2], a['c_yaw']): t = w / 65536 * 2 * np.pi; u, v = X + u / 50, Z + v / 50; s, c1 = np.sin(t), np.cos(t); d.polygon(px([(u + s * e * 2.2 + c1 * g * .9, v + c1 * e * 2.2 - s * g * .9) for e, g in ((1, 1), (1, -1), (-1, -1), (-1, 1))]), None, (230, 230, 60))
    for k in tree.query(shapely.box(x - half, z - half, x + half, z + half)): d.line(px(np.asarray(lots[k].exterior.coords)), (255, 255, 255), 1)
    for s in sites:
        for key, c in (('lot', (230, 0, 0)), ('foot', (255, 0, 200))):
            q = np.array(s[key]).reshape(-1, 2) if s.get(key) else None
            if q is not None and np.abs(q.mean(0) - [x, z]).max() < half * 2: d.line(px([*q, q[0]]), c, 2)
    d.text((4, 4), f'{name} {x:.0f},{z:.0f} +-{half:.0f} m', (200, 0, 0)); return im
if __name__ == '__main__':
    import pickle; out, half = sys.argv[1], float(sys.argv[2]); P = [g for _, g, _ in pickle.load(open(STAGE + '/parcels.pkl', 'rb')) if g.geom_type == 'Polygon']; tr = shapely.STRtree(P); f = os.path.join(ROOT, 'public', 'sites', 'sites.json'); sites = json.load(open(f))['big'] if os.path.exists(f) else []; S = 640 / (2 * half); L = []
    for a in sys.argv[3:]: q = a.split(','); L.append(draw(float(q[0]), float(q[1]), half, P, tr, ','.join(q[2:]), S, sites))
    n = min(3, len(L)); sh = Image.new('RGB', (644 * n, 644 * -(-len(L) // n))); [sh.paste(im, (644 * (k % n), 644 * (k // n))) for k, im in enumerate(L)]; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); sh.save(out)
