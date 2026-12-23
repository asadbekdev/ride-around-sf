"""The Zoox, all that spec.py, atlas.py and make.py need to know of it; the body itself is built by zoox.py. No Blender in here.
MAT: its own colours (names begin with z), (part, sRGB or 'paint', rough, metal). At most 32. 'paint' is the pale green of the car (COLOURS in kinds.ts).
CELLS: name -> x, y, w, h in the atlas of 4096 x 2048, all within AREA. draw() paints them (float arrays: rgb 0..255, paint 0..1; 1 = the car's own lacquer, ground 215).
CAR: size = length, width, height in metres; plate = height of the middle of the number plates (rear, front); cage = far skins by hand (see ROBO in spec.py), fine and coarse; stand = what stands on the roof (see ROBO_TOP).
The shell is a formula: at every height a rounded box |x / X|^a + |z / Z|^b = 1, X and Z measured in the photos in raw/ref/zoox (shots/two/zoox/work/fit.py, shape.py). zoox.py and the skins for far off both take it from here."""
import math
import numpy as np
AREA = (1156, 776, 372, 744)
# ------------------------------------------------------------------ the shell
TOP = 1.884      # roof, without sensors
_X = [(1.87, .28), (1.85, .42), (1.82, .56), (1.773, .674), (1.70, .725), (1.593, .775), (1.41, .82), (1.175, .845), (.87, .858), (.6, .862), (.42, .86), (.28, .852), (.20, .826), (.145, .780)]
_Z = [(1.88, .47), (1.866, .85), (1.845, 1.05), (1.806, 1.253), (1.785, 1.31), (1.726, 1.393), (1.66, 1.45), (1.58, 1.487), (1.35, 1.55), (1.19, 1.595), (1.06, 1.635), (.95, 1.658), (.80, 1.68), (.6, 1.70), (.3, 1.70), (.145, 1.68)]
_q = lambda y: np.sqrt(np.maximum(TOP - np.asarray(y, float), 0))
def _spline(D):
    w = np.array([0, *[float(_q(y)) for y, _ in D]]); v = np.array([0, *[a for _, a in D]]); n = len(w); h = np.diff(w); A = np.eye(n); b = np.zeros(n)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 6 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, b)
    def f(y): q = _q(y); i = np.clip(np.searchsorted(w, q) - 1, 0, n - 2); a = (w[i + 1] - q) / h[i]; c = 1 - a; return a * v[i] + c * v[i + 1] + ((a ** 3 - a) * m[i] + (c ** 3 - c) * m[i + 1]) * h[i] ** 2 / 6
    return f
X, Z = _spline(_X), _spline(_Z)
def bow(y): s = np.clip(_q(y) / .45, 0, 1); s = s * s * (3 - 2 * s); return 2 + 1.6 * s, 2 + 4.6 * s
def side(z, y): a, b = bow(y); return X(y) * np.maximum(1 - np.abs(z / Z(y)) ** b, 0) ** (1 / a)      # half width there
def end(x, y): a, b = bow(y); return Z(y) * np.maximum(1 - np.abs(x / X(y)) ** a, 0) ** (1 / b)      # half length there
# ------------------------------------------------------------------ colours and pictures
MAT = {
    'zpane': ('glass', (.035, .035, .04), .06, .60), 'zwin': ('glass', (.035, .035, .04), .06, .52), 'zblack': ('glass', (.035, .035, .04), .06, 1.), 'zcover': ('plain', (.066, .069, .077), .38, 0), 'zbump': ('plain', (.128, .132, .142), .56, 0), 'zstrip': ('plain', (.02, .02, .021), .48, 0), 'zpic': ('plain', (.02, .02, .021), .16, 0),
    'zsilver': ('plain', (.77, .775, .79), .36, .30), 'zrim': ('plain', (.040, .040, .044), .16, 0), 'zdisc': ('plain', (.30, .30, .305), .5, .35), 'zmetal': ('plain', (.46, .46, .47), .5, .4), 'zcap': ('plain', (.205, .207, .215), .40, .25), 'zlidar': ('plain', (.045, .022, .028), .06, 0), 'zband': ('plain', (.12, .05, .055), .10, 0),
    'zbar': ('glow', (.93, .96, 1.), .3, 0), 'zbarred': ('glow', (.80, .05, .06), .3, 0), 'zword': ('plain', (.90, .91, .92), .4, 0), 'zlamp': ('plain', (.055, .057, .062), .07, 0), 'zlampred': ('plain', (.26, .02, .03), .08, 0), 'zamber': ('blink', (.93, .47, .05), .16, 0), 'zside': ('blink', (.62, .10, .06), .16, 0),
    'zaloe': ('room', (.70, .735, .705), .9, 0), 'zaloe2': ('room', (.60, .635, .605), .9, 0), 'zwall': ('room', (.66, .66, .65), 1, 0), 'zfloor': ('room', (.42, .42, .415), 1, 0), 'zdark': ('room', (.13, .13, .135), 1, 0), 'zshelf': ('room', (.58, .58, .57), 1, 0), 'zstrips': ('glow', (.80, .84, .80), .4, 0), 'zscreen': ('glow', (.02, .02, .021), .12, 0), 'zline': ('plain', (.20, .23, .225), .4, 0), 'zred': ('tail', (.70, .05, .06), .12, 0), 'zturn': ('blink', (.80, .80, .81), .2, 0),
}
_a, _b = AREA[:2]
CELLS = {'z_strip': (_a, _b, 372, 28), 'z_grille': (_a, _b + 28, 256, 84), 'z_num': (_a + 256, _b + 28, 116, 48), 'z_vent': (_a + 256, _b + 76, 116, 36), 'z_screen': (_a, _b + 112, 180, 220), 'z_sky': (_a + 180, _b + 112, 192, 384), 'z_permit': (_a, _b + 332, 180, 132),
    'z_eye': (_a, _b + 464, 88, 72), 'z_lens': (_a + 88, _b + 464, 92, 92), 'z_hub': (_a + 180, _b + 496, 128, 128), 'z_pad': (_a, _b + 556, 160, 100), 'z_key': (_a, _b + 656, 64, 64)}
NUMBER, PERMIT = '918', ('TCP', '0070918')      # both invented
def draw(rgb, paint):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter; K = 4; S = '/System/Library/Fonts/'; font = lambda s, i=5: ImageFont.truetype(S + 'Avenir Next.ttc', round(s * K), index=i)
    def cell(name, ground): _, _, w, h = CELLS[name]; im = Image.new('RGB', (w * K, h * K), ground); return im, ImageDraw.Draw(im), w, h
    def done(name, im): x, y, w, h = CELLS[name]; rgb[y:y + h, x:x + w] = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32); paint[y:y + h, x:x + w] = 0
    box = lambda d, x0, y0, x1, y1, r, **k: d.rounded_rectangle([v * K for v in (x0, y0, x1, y1)], r * K, **k); disc = lambda d, x, y, r, c: d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=c)
    # the strip under the window: a row of dark ovals
    im, d, w, h = cell('z_strip', (22, 23, 25)); n = 13
    for k in range(n): a = 3 + k * (w - 6) / n; box(d, a + 2.2, 7, a + (w - 6) / n - 2.2, 22, 6, fill=(33, 34, 37)); box(d, a + 3.2, 8.2, a + (w - 6) / n - 3.2, 21, 5.4, fill=(13, 13, 15)); [disc(d, a + (w - 6) / n * u, 14.6, 3, (19, 20, 22)) for u in (.36, .64)]
    done('z_strip', im)
    im, d, w, h = cell('z_grille', (6, 6, 7))
    for k in range(14): d.rectangle((0, (k * 6 + 1) * K, w * K, (k * 6 + 3.2) * K), fill=(24, 25, 27)); d.rectangle((0, (k * 6 + 1) * K, w * K, (k * 6 + 1.7) * K), fill=(40, 41, 44))
    for x in (3, w - 9): d.rectangle((x * K, 0, (x + 6) * K, h * K), fill=(9, 9, 10))
    done('z_grille', im)
    im, d, w, h = cell('z_num', (31, 32, 35)); d.text((w * K / 2, h * K / 2), NUMBER, fill=(238, 240, 242), font=font(44, 2), anchor='mm'); done('z_num', im)
    im, d, w, h = cell('z_vent', (24, 25, 27)); [d.rectangle((6 * K, (6 + k * 6) * K, (w - 6) * K, (8.6 + k * 6) * K), fill=(4, 4, 5)) for k in range(4)]; done('z_vent', im)
    # what the rider sees: a calm ring, three keys; no minutes, for the picture is always the same one
    im, d, w, h = cell('z_screen', (13, 19, 19)); c = (90, 88); d.text((90 * K, 22 * K), 'On your way', fill=(196, 208, 202), font=font(13, 5), anchor='mm')
    for a, b, k in ((0, 360, (40, 54, 51)), (-90, 118, (120, 214, 176)),): d.arc([(c[0] - 50) * K, (c[1] - 50) * K, (c[0] + 50) * K, (c[1] + 50) * K], a, b, fill=k, width=6 * K)
    e = math.radians(118); disc(d, c[0] + 47 * math.cos(e), c[1] + 47 * math.sin(e), 6, (236, 246, 240)); box(d, 72, 76, 108, 97, 6, fill=(150, 182, 172)); box(d, 77, 79.5, 89, 88, 2.5, fill=(13, 19, 19)); box(d, 91, 79.5, 103, 88, 2.5, fill=(13, 19, 19)); [disc(d, x, 98, 5, (232, 240, 236)) for x in (79, 101)]
    for x in (42, 90, 138): disc(d, x, 184, 17, (30, 41, 39))
    d.line([(35 * K, 184 * K), (49 * K, 184 * K)], fill=(188, 202, 196), width=3 * K); d.line([(42 * K, 177 * K), (42 * K, 191 * K)], fill=(188, 202, 196), width=3 * K); disc(d, 90, 184, 6, (246, 214, 150)); [d.line([((90 + 9 * math.cos(t)) * K, (184 + 9 * math.sin(t)) * K), ((90 + 12 * math.cos(t)) * K, (184 + 12 * math.sin(t)) * K)], fill=(246, 214, 150), width=2 * K) for t in np.arange(8) * math.pi / 4]; [d.rectangle(((131 + k * 5.5) * K, (188 - k * 4) * K, (134.5 + k * 5.5) * K, 192 * K), fill=(188, 202, 196)) for k in range(3)]; done('z_screen', im)
    # little stars in the ceiling
    im, d, w, h = cell('z_sky', (9, 11, 15)); r = np.random.default_rng(5)
    for _ in range(150): x, y, s, k = r.uniform(4, w - 4), r.uniform(4, h - 4), r.choice([.55, .8, 1.2], p=[.55, .33, .12]), r.uniform(.45, 1); disc(d, x, y, s, tuple(int(v * k) for v in (226, 234, 240)))
    done('z_sky', im)
    im, d, w, h = cell('z_permit', (9, 9, 10)); r = np.random.default_rng(3); n = 11; u = 34 / n      # a pattern, no code
    for a in range(n):
        for b in range(n):
            if r.random() < .5: d.rectangle([(8 + a * u) * K, (20 + b * u) * K, (8 + (a + 1) * u) * K, (20 + (b + 1) * u) * K], fill=(214, 216, 218))
    d.text((8 * K, 9 * K), 'RESPONDERS: SEE DOOR', fill=(206, 208, 210), font=font(9, 2), anchor='lm'); [d.text((49 * K, (25 + k * 11.5) * K), t, fill=(206, 208, 210), font=font(9, 2), anchor='lm') for k, t in enumerate(('EMERGENCY', 'RESPONDER', 'ONLY'))]; [d.text((7 * K, (77 + k * 35) * K), t, fill=(236, 238, 240), font=font(35, 5), anchor='lm') for k, t in enumerate(PERMIT)]; done('z_permit', im)
    # an eye of a camera, deep in its frame; the lens of a lamp; the cap of a wheel
    im, d, w, h = cell('z_eye', (8, 8, 9)); box(d, 3, 3, w - 3, h - 3, 17, fill=(60, 62, 66)); box(d, 6, 6, w - 6, h - 5, 14, fill=(27, 28, 31)); d.polygon([(v[0] * K, v[1] * K) for v in ((12, h - 9), (w - 12, h - 9), (w - 26, h - 24), (26, h - 24))], fill=(44, 46, 50)); box(d, 24, 17, w - 24, h - 19, 6, fill=(7, 7, 8)); [disc(d, w / 2, h / 2 - 1, r_, c_) for r_, c_ in ((13, (22, 23, 26)), (10, (5, 5, 8)), (6.5, (20, 26, 40)))]; disc(d, w / 2 - 3, h / 2 - 5, 2.4, (150, 170, 200)); done('z_eye', im)
    im, d, w, h = cell('z_lens', (12, 13, 15)); box(d, 9, 9, w - 9, h - 9, 16, fill=(40, 42, 46)); box(d, 15, 15, w - 15, h - 15, 13, fill=(17, 18, 20)); box(d, 25, 25, w - 25, h - 25, 9, fill=(52, 55, 60)); [disc(d, w / 2, h / 2, r_, c_) for r_, c_ in ((17, (10, 11, 13)), (13, (70, 76, 84)), (10, (22, 25, 30)))]; disc(d, w / 2 - 4, h / 2 - 5, 3, (190, 200, 210)); done('z_lens', im)
    im, d, w, h = cell('z_hub', (10, 10, 11)); c = w / 2; [disc(d, c, c, r_, c_) for r_, c_ in ((62, (30, 31, 34)), (59, (8, 8, 9)))]; [disc(d, c + 50 * math.cos(t), c + 50 * math.sin(t), 2.1, (126, 130, 136)) for t in np.arange(20) * math.pi / 10]; done('z_hub', im)
    im, d, w, h = cell('z_pad', (44, 46, 47)); box(d, 6, 6, w - 6, h - 6, 14, fill=(60, 63, 64)); box(d, 10, 10, w - 10, h - 10, 11, fill=(38, 40, 41)); d.line([((w / 2 + a) * K, (h / 2 + b) * K) for a, b in ((5, -20), (-9, 3), (0, 3), (-5, 20), (9, -4), (0, -4), (5, -20))], fill=(150, 160, 156), width=2 * K); done('z_pad', im)
    im, d, w, h = cell('z_key', (16, 17, 19)); disc(d, 32, 32, 30, (52, 54, 58)); disc(d, 32, 32, 27.5, (24, 25, 28)); [disc(d, 32 + a * 13, 32 + b * 13, 2.2, (112, 116, 122)) for a in (-1, 0, 1) for b in (-1, 0, 1)]; done('z_key', im)
# ------------------------------------------------------------------ far off: the same shell with few corners, what stands on it as prisms
def _over(x, z):
    """Height of the shell over a place."""
    lo, hi = 1.2, TOP - 1e-6
    for _ in range(40): m = (lo + hi) / 2; a, b = bow(m); lo, hi = (m, hi) if abs(x / X(m)) ** a + abs(z / Z(m)) ** b < 1 else (lo, m)
    return lo
def _cage():
    r = lambda *p: tuple(round(float(v), 4) for v in p); e = lambda k, y: r(k * X(y), y, end(k * X(y), y)); s = lambda z, y: r(side(z, y), y, z); back = lambda l: [[(x, y, -z) for x, y, z in q] for q in l[::-1]]
    at = lambda x, y: r(x, y, end(x, y)); up = lambda x, z: r(x, _over(x, z), z)
    A = [[s(.531, .81), s(.531, 1.35), s(.531, 1.762), up(.42, .531), up(0, .531)], [s(.951, .81), s(.951, 1.35), s(.951, 1.67), up(.42, .951), up(0, .951)], [e(.895, .87), e(.895, 1.30), e(.895, 1.54), at(.47, 1.79), at(0, 1.856)], [e(.55, .87), e(.55, 1.30), e(.52, 1.70), at(.24, 1.775), at(0, 1.777)]]
    pane = {(k, j) for k in (0, 2, 3, 4, 6) for j in (0, 1)} | {(k, j) for k in (-1, 7) for j in (0, 1, 2)}
    B = [[s(z, .20), s(z, .283), s(z, .812)] for z in (.531, .93)]; q = lambda x, y, d: r(x, y, np.interp(x, [.55 * X(y), .895 * X(y)], [end(.55 * X(y), y), end(.895 * X(y), y)]) + d); lamps = []
    for k, sg in (('head', 1), ('tail', -1)):
        lamps += [(k, [(a, b, sg * c) for a, b, c in l]) for l in ([q(0, 1.578, .012), q(.40, 1.578, .012), q(.40, 1.612, .012), q(0, 1.612, .012)], [q(.40, 1.578, .012), q(.60, 1.578, .012), q(.60, 1.612, .012), q(.40, 1.612, .012)], [(.392, .658, 1.752), (.560, .658, 1.735), (.560, .842, 1.728), (.392, .842, 1.745)])]
        lamps += [('plain', [(a, b, sg * c) for a, b, c in l]) for l in ([(.442, .70, 1.756), (.522, .70, 1.748), (.522, .80, 1.744), (.442, .80, 1.752)],)]
    fine = [(back(B) + B, {(1, 1)}, []), (back(A) + A, pane, lamps)]
    C = [[s(.94, .83), s(.94, 1.35), s(.94, 1.72), up(0, .94)], [e(.80, .87), e(.80, 1.30), e(.74, 1.66), at(0, 1.80)]]; D = [[s(z, .20), s(z, .83)] for z in (.531, .93)]
    return fine, [(back(D) + D, {(1, 0)}, []), (back(C) + C, {(1, 0), (1, 1), (-1, 0), (-1, 1), (3, 0), (3, 1)}, [l for l in lamps if l[0] != 'plain' and l[1][0][1] < 1])]
def _stand():
    ink, lid, bump, cap = ((14, 14, 15), 0, .2), ((27, 28, 30), 0, .4), ((36, 37, 39), 0, .58), ((44, 45, 47), 0, .4); fine, coarse = [], []; turn = lambda R, sx, sz: [[(x * sx, y, z * sz) for x, z, y in r] for r in R]; at = lambda pts, y: [(x, z, y) for x, z in pts]
    ring = lambda n, r, x, z, y, a=0.: [(x + r * math.sin(a + 2 * math.pi * k / n), z + r * math.cos(a + 2 * math.pi * k / n), y) for k in range(n)]
    for sz in (1, -1):
        b = lambda d: [(-.56, 1.30), (-.56, 1.60 + d), (-.487, 1.665 + d), (.487, 1.665 + d), (.56, 1.60 + d), (.56, 1.30)]; fine.append((turn([at(b(.02), .155), at(b(.085), .40), at(b(.03), .88)], 1, sz), [bump, bump], bump)); c = lambda d: [(-.56, 1.30), (-.53, 1.68 + d), (.53, 1.68 + d), (.56, 1.30)]; coarse.append((turn([at(c(.05), .18), at(c(.03), .88)], 1, sz), [bump], bump))
        h = lambda x, z: [(-x, .747 - z), (-x, .747 + z), (x, .747 + z), (x, .747 - z)]; fine.append((turn([at(h(.073, .162), 1.84), at(h(.066, .150), 1.905), at(h(.040, .118), 1.951)], 1, sz), [ink, ink], ink)); coarse.append((turn([at(h(.073, .160), 1.84), at(h(.045, .125), 1.95)], 1, sz), [ink], ink))
        for sx in (1, -1):
            w = lambda y, a, b, x=.884: at([(.672, a), (.672, b), (x, b), (x, a)], y); fine.append((turn([w(.24, 1.00, 1.785), w(.52, .99, 1.785), w(.70, 1.10, 1.68), w(.80, 1.29, 1.49, .86)], sx, sz), [lid] * 3, lid)); coarse.append((turn([w(.26, 1.02, 1.77), w(.50, 1.0, 1.78), w(.79, 1.22, 1.56)], sx, sz), [lid] * 2, lid))
            fine.append((turn([ring(5, .140, .757, 1.375, 1.605, .3), ring(5, .145, .757, 1.375, 1.69, .3)], sx, sz), [ink], ink)); fine.append((turn([ring(5, .061, .772, 1.408, 1.685), ring(5, .059, .772, 1.408, 1.856)], sx, sz), [cap], cap)); coarse.append((turn([ring(4, .125, .775, 1.39, 1.60, .5), ring(4, .075, .775, 1.40, 1.856, .5)], sx, sz), [ink], ink))
    return fine, coarse
CAR = dict(id='zoox', own='zoox', trade=1, size=(3.63, 1.80, 1.936), plate=(.472, .472), cage=_cage(), stand=_stand(), rim=(88, 89, 92), arch=(15, 15, 16))
