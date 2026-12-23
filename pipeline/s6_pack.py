"""Stage 6: writes public/world: one file a tile, the street graph, and the light version of the whole city for the distance."""
import collections, shutil, glob
import numpy as np, shapely
from PIL import Image, ImageDraw
from common import *
from s1_read import dem, fardem, H_at
import s2_streets as S
from s3_ground import ground, CLASSES
from s4_buildings import buildings, KINDS, TRADES
from s5_things import things, TREES, PROPS
key = lambda x, z: (int(np.floor(x / T)), int(np.floor(z / T)))
deg = lambda a: np.round((np.asarray(a) % (2 * np.pi)) / (2 * np.pi) * 65536).astype(np.int64) % 65536
def main():
    # written next to the old world and swapped in at the end: whoever is testing meanwhile keeps a whole city
    global OUT; real = OUT; OUT = real + '.new'; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    G, B, X = ground(), buildings(), things(); H = dem(); at = collections.defaultdict(list); total = 0
    for k, b in enumerate(B):
        if not b['gone']: c = b['g'].centroid; b['c'] = (c.x, c.y); at[key(c.x, c.y)].append(k)
    def split(xz): d = collections.defaultdict(list); [d[key(*p)].append(i) for i, p in enumerate(xz)]; return d
    TP, TK, TS = X['trees']; tt, pt, ct = split(TP), split(X['props'][:, 1:3]), split(X['cars'][:, :2]); names = {}
    for ij, (arr, meta) in sorted(G.items()):
        o = np.array(ij) * T; A = dict(arr); cm = lambda v: np.clip(np.round((np.asarray(v).reshape(-1, 2) - o) * 50), -32767, 32767).astype(np.int16).ravel()   # 2 cm steps from the tile's corner
        bs = [B[k] for k in at.get(ij, [])]; ids = at.get(ij, [])
        if bs:
            rings = [r for b in bs for r in b['rings']]; u8 = lambda v: np.array(v, np.uint8); u16 = lambda v: np.clip(np.round(v), 0, 65535).astype(np.uint16)
            A |= dict(b_pts=cm(np.concatenate(rings)), b_ring=np.array([len(r) for r in rings], np.uint16), b_rings=u8([len(b['rings']) for b in bs]), b_lo=np.array([b['lo'] * 50 for b in bs]).round().astype(np.int16), b_hi=np.array([b['hi'] * 50 for b in bs]).round().astype(np.int16),
                b_h=u16([b['h'] * 50 for b in bs]), b_min=u16([b['mn'] * 50 for b in bs]), b_kind=u8([b['kind'] for b in bs]), b_year=u16([b['y'] for b in bs]), b_trade=u8([b['trade'] for b in bs]), b_levels=u8([b['lv'] for b in bs]), b_part=u8([b['part'] for b in bs]), b_id=np.array(ids, np.uint32),
                b_face=np.concatenate([b['face'] for b in bs]), b_cover=u16(np.concatenate([b['cover'] for b in bs]) * 50))
            nm = {i: b['name'] for i, b in enumerate(bs) if b['name']}; meta = {**meta, 'b_names': nm, 'b_colours': {i: b['colour'] for i, b in enumerate(bs) if b['colour']}, 'b_roofs': {i: [b['shape'], b['rh']] for i, b in enumerate(bs) if b['shape'] not in ('', 'flat')}}
        if tt.get(ij): i = tt[ij]; A |= dict(t_pos=cm(TP[i]), t_kind=TK[i].astype(np.uint8), t_size=np.round(TS[i]).astype(np.uint8))
        if pt.get(ij): p = X['props'][pt[ij]]; p = p[np.argsort(p[:, 0], kind='stable')]; A |= dict(p_kind=p[:, 0].astype(np.uint8), p_pos=cm(p[:, 1:3]), p_yaw=deg(p[:, 3]).astype(np.uint16), p_var=p[:, 4].astype(np.uint8))
        if ct.get(ij): c = X['cars'][ct[ij]]; A |= dict(c_pos=cm(c[:, :2]), c_yaw=deg(c[:, 2]).astype(np.uint16), c_seed=c[:, 3].astype(np.uint8))
        total += pack(os.path.join(OUT, 'tiles', f'{ij[0]}_{ij[1]}.bin'), meta, A)
    # street graph
    away = lambda e: any(key(*p) not in G for p in (e['p'][0], e['p'][len(e['p']) // 2], e['p'][-1])) and not e['bridge']      # beyond the edge of this world nobody rides
    P, E, _ = S.graph(); dk = {(a, b): (ya, yb) for a, b, ya, yb in S.decks()}; nm = ['']; ni = {'': 0}
    for e in E:
        if e['name'] not in ni: ni[e['name']] = len(nm); nm.append(e['name'])
    y = np.array([dk.get((e['a'], e['b']), (0, 0)) for e in E]); dm = lambda k: np.array([min(e[k] * 10, 255) for e in E]).round().astype(np.uint8)
    hoods = json.load(gzip.open(os.path.join(RAW, 'hoods.json.gz'))); hs = 32.; W, D = int((I1-I0)*T/hs), int((J1-J0)*T/hs); im = Image.new('L', (W, D)); d = ImageDraw.Draw(im); hn = ['']
    for h in hoods:
        hn.append(h['name'])
        for poly in h['the_geom']['coordinates']: x, z = project(*np.array(poly[0]).T[:2]); d.polygon(list(zip((x - I0*T) / hs, (z - J0*T) / hs)), fill=len(hn) - 1)
    n = pack(os.path.join(OUT, 'graph.bin'), dict(names=nm, classes=S.CLS, hoods=hn, hood=[W, D, hs, I0*T, J0*T], counts=[len(P), len(E)]), dict(n_pos=np.round(P * 10).astype(np.int32).ravel(), n_ctl=X['ctl'], e_ab=np.array([(e['a'], e['b']) for e in E], np.uint16).ravel(), e_name=np.array([ni[e['name']] for e in E], np.uint16),
        e_cls=np.array([e['c'] for e in E], np.uint8), e_flag=np.array([e['ow'] | e['bridge'] << 1 | e['tunnel'] << 2 | e['bike'] << 3 | e['rail'] << 5 | (not e['foot'] or away(e)) << 7 for e in E], np.uint8), e_lanes=np.array([min(e['lanes'], 9) for e in E], np.uint8), e_wl=dm('wl'), e_wr=dm('wr'), e_sw=dm('sw'), e_sa=np.array([a * 10 for a, _ in X['setb']]).round().astype(np.uint8), e_sb=np.array([b * 10 for _, b in X['setb']]).round().astype(np.uint8),
        e_y=np.round(y * 100).astype(np.int16).ravel(), e_n=np.array([len(e['p']) for e in E], np.uint16), e_pts=np.round(np.concatenate([e['p'] for e in E]) * 10).astype(np.int32).ravel(), hood=np.asarray(im).ravel())); print('graph', n / 1e6)
    # the far city: a box for every building, sorted by tile; hills; a small picture of the ground
    F = []; run = []; mapT = sorted(at)
    for t in mapT:
        s = len(F)
        for k in at[t]:
            b = B[k]
            if b['kind'] in (9, 10) or b['g'].area < 30: continue
            r = shapely.minimum_rotated_rectangle(b['g']); c = np.asarray(r.exterior.coords)[:4]; e1, e2 = c[1] - c[0], c[2] - c[1]; w, dd = np.hypot(*e1), np.hypot(*e2); f = np.sqrt(min(1, b['g'].area / max(r.area, 1))); m = c.mean(0); F.append((m[0], m[1], w * f, dd * f, b['lo'] + b['mn'], b['hi'] + b['h'] - b['lo'] - b['mn'] if not b['part'] else b['h'] - b['mn'], np.arctan2(e1[1], e1[0]), b['kind']))
        run += [t[0], t[1], s, len(F) - s]
    F = np.array(F); st = 8; n16 = lambda v, q: np.clip(np.round(v * q), -32767, 32767).astype(np.int16); h = H[::st, ::st]; cell = np.full(((J1-J0)*64, (I1-I0)*64), 255, np.uint8)
    for (i, j), (a, _) in G.items():
        g = a['cell'].reshape(64, 64); cell[(j-J0)*64:(j-J0+1)*64, (i-I0)*64:(i-I0+1)*64] = g
    road = S.road(); c2 = Image.fromarray(cell); s, fn, FH = fardem()
    # cells of mixed ground take the class of their middle
    mix = np.argwhere(cell == 255); mid = np.stack([I0*T + (mix[:, 1] + .5) * CELL, J0*T + (mix[:, 0] + .5) * CELL], 1); from_ = np.full(len(mix), 255, np.uint8); from s4_buildings import road_cells; pts = shapely.points(mid); q = shapely.STRtree(road_cells()).query(pts, 'intersects')[0]; land = shapely.STRtree([g for g in getattr(S.land(), 'geoms', [S.land()])]).query(pts, 'intersects')[0]; from_[land] = 1; from_[q] = 0; cell[mix[:, 0], mix[:, 1]] = from_
    Image.fromarray(cell[::2, ::2]).save(os.path.join(OUT, 'ground.png'), optimize=True)
    n = pack(os.path.join(OUT, 'far.bin'), dict(hills=[h.shape[1], h.shape[0], CELL * st, I0*T, J0*T], around=[fn, s]), dict(run=np.array(run, np.int32), x=n16(F[:, 0], 4), z=n16(F[:, 1], 4), w=n16(F[:, 2], 10), d=n16(F[:, 3], 10), y=n16(F[:, 4], 10), h=n16(F[:, 5], 10), yaw=np.round((F[:, 6] % np.pi) / np.pi * 255).astype(np.uint8), kind=F[:, 7].astype(np.uint8), hills=n16(h, 10).ravel(), around=n16(FH, 10).ravel())); print('far', n / 1e6, len(F), 'ground.png', os.path.getsize(os.path.join(OUT, 'ground.png')) / 1e6)
    json.dump(dict(tile=T, cell=CELL, sea=SEA, origin=[LON0, LAT0], k=[KX, KZ], classes=CLASSES, kinds=KINDS, trades=TRADES, trees=TREES, props=PROPS, tiles=[list(t) for t in sorted(G)]), open(os.path.join(OUT, 'index.json'), 'w'), separators=(',', ':')); print('tiles', len(G), total / 1e6, 'MB')
    shutil.rmtree(real + '.old', ignore_errors=True); os.rename(real, real + '.old'); os.rename(OUT, real); shutil.rmtree(real + '.old')
if __name__ == '__main__': main()
