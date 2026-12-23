"""Builds the small things of the people on the pavements (own work, no outside models), with the bricks of tools/camps (kit.py, and a few models of its make.py):
   .venv/bin/python tools/life/bodies.py shots/life/bodies.npz
   /Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 --python tools/life/make.py -- shots/life/raw [only,these]     then: node tools/life/pack.mjs shots/life/raw
   Model space: y up, z forward of whoever uses it, 0 where that person stands or sits; things that stand by themselves: 0 in the middle."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); CAMPS = os.path.join(HERE, '..', 'camps'); sys.path.insert(0, CAMPS)
src = open(os.path.join(CAMPS, 'make.py')).read(); __file__ = os.path.join(CAMPS, 'make.py'); exec(compile(src[:src.rindex('main()')], 'camps', 'exec'))
BODY = np.load(os.path.join(HERE, '..', '..', 'shots', 'life', 'bodies.npz')); body = lambda clip: [(BODY[f'{g}_{clip}_P'] * [1, 1, 1], BODY[f'{g}_{clip}_F']) for g in 'mf']
ring = lambda r, y=0., n=17, x=0., z=0.: np.stack([x + r * np.cos(S(0, 2 * pi, n)), y + 0 * S(0, 1, n), z + r * np.sin(S(0, 2 * pi, n))], -1)
def top(clip, grow=.012, c=.02):
    """The upper side of both bodies in a pose, as one surface: cloth that falls on it cannot get between them."""
    x0, x1, z0, z1 = -1.1, 1.1, -.6, 1.2; nx, nz = int((x1 - x0) / c) + 1, int((z1 - z0) / c) + 1; H = np.zeros((nx, nz))
    for P, F in body(clip):
        for u in S(0, 1, 5):
            for v in S(0, 1 - u, 5): q = P[F[:, 0]] * (1 - u - v) + P[F[:, 1]] * u + P[F[:, 2]] * v; np.maximum.at(H, (np.clip(((q[:, 0] - x0) / c).round().astype(int), 0, nx - 1), np.clip(((q[:, 2] - z0) / c).round().astype(int), 0, nz - 1)), q[:, 1] + grow)
    e = np.pad(H, 1, 'edge'); H = np.maximum(H, sum(e[1 + a:nx + 1 + a, 1 + b:nz + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9); X, Z = np.meshgrid(x0 + c * np.arange(nx), z0 + c * np.arange(nz), indexing='ij'); return [(np.stack([X, H, Z], -1).reshape(-1, 3), quads(nx, nz)[:, ::-1])]
def spread(m, clip, w, l, y, at, slot, kind=WOOL, seed=0, res=30, over=.012, **k):
    """A blanket or an opened sleeping bag that has fallen over somebody."""
    P = blanket(m, top(clip), w, l, y, slot, at, 0., kind, seed, 0., res, **{**dict(thick=over, frames=60, stiff=8, bend=.3, ground=False, selfc=False), **k}); return P
def lap(m): spread(m, 'sitwall', 1.0, .98, .62, (.0, .58), A, seed=3)
def knees(m): Q = grid(-.46, .46, .09, .98, .585, 28, 27); Q[..., 1] -= .05 * np.abs(Q[..., 0] / .46) ** 2; drop(m, Q, top('sitwall2'), A, WOOL, 0., pins=[(i, 0) for i in range(5, 23)], frames=70, stiff=7, bend=.25, mass=.4, thick=.012, ground=False)
def cover(m): spread(m, 'sleep', 1.42, 1.02, .5, (.14, .1), A, seed=8, res=36)
def bagged(m):
    P = spread(m, 'sleep', 1.4, .94, .5, (.16, .1), B, QUILT, 11, 38, stiff=12, bend=.8); e = P[0] + [0, .012, 0]; tube(m, e, .02, WOOL, C, 'white', 5, caps=False)
def mat(m): card(m, 1.78, .74, (0, 0, 0), .015, seed=4); card(m, .74, .68, (-.5, .015, .01), -.05, 'card2', 7); pillow(m, (-.62, .03, .12), pi / 2 - .1, 'pale', .62)
def seatmat(m): card(m, .78, .62, (0, 0, 0), .04, seed=9)
def cup(m): lathe(m, [(0, .002), (.028, 0), (.036, .088)], PLAIN, FIX, 'white', 10); lathe(m, [(.0315, .026), (.0352, .066)], CARD, FIX, 'card2', 10); lathe(m, [(.038, .086), (.038, .094), (.033, .1), (0, .098)], HARD, FIX, 'dark', 10)
def pack(m):
    rbox(m, (.32, .4, .18), .07, PLAIN, B, 'white', 2, .025, lump=.018, seed=2); rbox(m, (.24, .19, .07), .03, PLAIN, B, 'white', 2, .012, (0, .04, .1), lump=.01, seed=5); tube(m, curve([(-.05, .39, -.02), (-.03, .46, -.03), (.03, .46, -.03), (.05, .39, -.02)], 8), .008, PLAIN, FIX, 'dark', 4); tube(m, [(-.13, .3, .092), (0, .345, .098), (.13, .3, .092)], .005, HARD, FIX, 'dark', 4)
    for s in (-1, 1): tube(m, curve([(s * .1, .37, -.09), (s * .13, .3, -.15), (s * .13, .12, -.13), (s * .11, .04, -.09)], 9), .014, PLAIN, FIX, 'dark', 4)
def fchair(m):
    """A folding chair: seat .46 high, back at -z."""
    seat = np.array([[[x * .2, .452 - .012 * (1 - x * x) + .008 * t, .17 - .37 * t] for x in S(-1, 1, 7)] for t in S(0, 1, 6)]); sheet(m, seat, PLAIN, A, crease=70); sheet(m, seat - [0, .022, 0], PLAIN, A, flip=True); tube(m, np.vstack([seat[0], seat[:, -1], seat[-1, ::-1], seat[::-1, 0]]) - [0, .011, 0], .012, PLAIN, A, n=5, caps=False)
    back = np.array([[[x * .19, .66 + .17 * t, -.25 - .05 * t - .028 * (1 - x * x)] for x in S(-1, 1, 7)] for t in S(0, 1, 4)]); sheet(m, back, PLAIN, A); sheet(m, back + [0, 0, -.014], PLAIN, A, flip=True)
    for s in (-1, 1): tube(m, curve([(s * .205, .015, .27), (s * .205, .45, -.09), (s * .2, .66, -.245), (s * .19, .85, -.315)], 9), .011, METAL, FIX, 'grey', 6); tube(m, [(s * .185, .015, -.33), (s * .185, .43, .12)], .011, METAL, FIX, 'grey', 6); [rbox(m, (.028, .02, .028), .004, RUBBER, FIX, 'dark', at=(s * x, 0, z)) for x, z in ((.205, .275), (.185, -.335))]
    tube(m, curve([(-.19, .85, -.315), (-.1, .875, -.33), (.1, .875, -.33), (.19, .85, -.315)], 8), .011, METAL, FIX, 'grey', 6); tube(m, [(-.205, .13, .18), (.205, .13, .18)], .008, METAL, FIX, 'grey', 5); tube(m, [(-.185, .12, -.25), (.185, .12, -.25)], .008, METAL, FIX, 'grey', 5)
def seat(m): crate(m, (0, 0, 0), .04, B, up=False) if False else rbox(m, (.34, .4, .34), .02, HARD, B, 'white', 1); [rbox(m, (.2, .07, .012), .005, PLAIN, FIX, 'dark', at=(x, .22, z), yaw=y) for x, z, y in ((0, .168, 0), (0, -.168, 0), (.168, 0, pi / 2), (-.168, 0, pi / 2))]; rbox(m, (.36, .06, .36), .026, WOOL, A, 'white', 2, .014, (0, .4, 0), lump=.01, seed=3)
def game(m):
    rbox(m, (.46, .56, .4), .012, WOOD, FIX, 'wood', at=(0, 0, 0)); [rbox(m, (.47, .075, .412), .004, WOOD, FIX, 'brown' if k % 2 else 'wood', at=(0, y, 0)) for k, y in enumerate((.02, .24, .46))]; card(m, .58, .52, (0, .56, 0), .03, seed=6)
def chess(m):
    game(m); y = .6; rbox(m, (.42, .014, .42), .003, WOOD, FIX, 'brown', at=(0, y - .012, 0)); V, F = [], []
    for i in range(8):
        for j in range(8):
            if (i + j) % 2: k = len(V); a, b = -.19 + i * .0475, -.19 + j * .0475; V += [(a, y + .003, b), (a, y + .003, b + .0475), (a + .0475, y + .003, b + .0475), (a + .0475, y + .003, b)]; F += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    m.add(V, F, WOOD, FIX, 'sand'); g = np.random.default_rng(4)
    for side, col in ((-1, 'pale'), (1, 'black')):
        for k in range(11): i, j = (k % 8, 0 if k < 6 else 1 + int(g.integers(0, 4))); h = [.052, .045, .05, .07, .064, .05][k] if k < 6 else .034; x, z = side * (.166 - j * .0475), -.166 + ((i * 3 + (k > 5)) % 8) * .0475; lathe(m, [(0, 0), (.013, 0), (.013, .006), (.006, .012), (.005, h * .7), (.009, h * .8), (.007, h), (0, h + .003)], WOOD, FIX, col, 6, (x, y + .003, z))
def cards(m):
    game(m); g = np.random.default_rng(9); y = .597
    def flat(x, z, yaw, k, col): rbox(m, (.06, .0016, .088), .0004, PLAIN, FIX, col, at=(x, y + k * .002, z), yaw=yaw)
    for k in range(9): flat(g.normal() * .05, g.normal() * .05, g.uniform(-1.5, 1.5), k, 'white' if k % 4 else 'red')
    rbox(m, (.062, .02, .09), .003, PLAIN, FIX, 'blue', at=(.14, y, .12), yaw=.2); [flat(x, z, w, 1, c) for x, z, w, c in ((-.2, .03, 1.5, 'blue'), (-.2, -.05, 1.7, 'blue'), (.21, -.04, 1.4, 'blue'))]; lathe(m, [(0, 0), (.03, 0), (.038, .09), (.034, .09), (0, .07)], PLAIN, FIX, 'skyb', 9, (-.13, y, -.16))
def wheel4(m, x, z, r, w=.03, spokes=True):
    lathe(m, [(r * .72, -w / 2), (r * .93, -w / 2), (r, -w * .3), (r, w * .3), (r * .93, w / 2), (r * .72, w / 2)], RUBBER, FIX, 'dark', 14, (x, r, z), 40, roll=pi / 2); lathe(m, [(0, -w * .3), (r * .74, -w * .3), (r * .74, w * .3), (0, w * .3)], HARD, FIX, 'grey', 10, (x, r, z), 40, roll=pi / 2)
def rollator(m):
    """A walking frame with four wheels, a seat and a bag; grips at x +-.23, y .97, z .44."""
    for s in (-1, 1):
        tube(m, curve([(s * .23, .975, .36), (s * .23, .965, .48), (s * .235, .86, .56), (s * .25, .5, .7), (s * .27, .2, .86)], 13), .0125, METAL, A, 'grey', 6); tube(m, [(s * .23, .977, .34), (s * .23, .967, .47)], .019, RUBBER, FIX, 'dark', 7); tube(m, [(s * .245, .56, .675), (s * .27, .2, .42)], .0125, METAL, A, 'grey', 6); tube(m, [(s * .245, .52, .43), (s * .245, .54, .69)], .011, METAL, A, 'grey', 5); tube(m, [(s * .245, .52, .43), (s * .265, .27, .46)], .010, METAL, A, 'grey', 5)
        wheel4(m, s * .275, .87, .1); wheel4(m, s * .275, .42, .1); tube(m, curve([(s * .23, .945, .42), (s * .24, .92, .5), (s * .24, .93, .42)], 6), .005, METAL, FIX, 'steel', 4)
    rbox(m, (.44, .03, .25), .012, PLAIN, FIX, 'dark', 1, at=(0, .53, .56)); rbox(m, (.38, .2, .2), .04, PLAIN, C, 'white', 2, .015, (0, .3, .6), lump=.012, seed=4); tube(m, curve([(-.235, .82, .58), (-.1, .8, .66), (.1, .8, .66), (.235, .82, .58)], 9), .016, RUBBER, FIX, 'dark', 6)
def trolley(m):
    """A folding shopping cart: a tall wire basket on two large wheels, held at y .98, z .46."""
    P = lambda x, y, z: (x, y, z + .14 * (y - .5) * -.55); c = [P(-.2, .14, .74), P(.2, .14, .74), P(.2, .14, .42), P(-.2, .14, .42)]; t = [P(-.215, .8, .77), P(.215, .8, .77), P(.215, .8, .4), P(-.215, .8, .4)]
    for i in range(4): j = (i + 1) % 4; wire(m, c[i], c[j], t[j], t[i]); tube(m, [c[i], t[i]], .006, n=5); tube(m, [t[i], t[j]], .0065, n=5); tube(m, [c[i], c[j]], .0055, n=5)
    wire(m, *c); [tube(m, [t[k], (s * .19, .97, .45)], .008, n=5) for s, k in ((1, 2), (-1, 3))]; tube(m, [(-.19, .98, .455), (.19, .98, .455)], .015, RUBBER, FIX, 'dark', 6); [wheel4(m, s * .235, .47, .125, .025) for s in (-1, 1)]; [wheel4(m, s * .17, .8, .045, .02) for s in (-1, 1)]; tube(m, [(-.23, .125, .47), (.23, .125, .47)], .008, METAL, FIX, 'grey', 5)
    bag(m, .15, .5, PLAIN, B, 'white', 5, False, (13, 9), (-.03, .16, .58)); bag(m, .12, .44, CARD, FIX, 'card', 9, False, (9, 7), (.08, .3, .62)); [leaf(m, np.array([.07 + .01 * k, .66, .6]), k * 1.3, .22, .02, 1.2, .25, 'leaf' if k % 2 else 'leaf2') for k in range(5)]; tube(m, [(.02, .5, .56), (-.04, .93, .52)], .022, WOOD, FIX, 'sand', 6)
def cartload(m): n = Mesh(); cartfull(n); m.put(n, yaw=-pi / 2, at=(0, 0, .93))
def wchair(m):
    """A power wheelchair: seat .53 high, somebody sits at 0."""
    rbox(m, (.42, .2, .56), .05, HARD, FIX, 'dark', 2, at=(0, .12, -.05)); rbox(m, (.43, .035, .5), .012, HARD, A, 'white', 1, at=(0, .27, -.05)); rbox(m, (.47, .08, .47), .035, PLAIN, FIX, 'black', 2, .01, (0, .445, .02)); tube(m, [(0, .3, -.05), (0, .46, -.02)], .05, METAL, FIX, 'grey', 7); rbox(m, (.45, .5, .07), .034, PLAIN, FIX, 'black', 2, .012, (0, .55, -.27), tilt=-.1)
    for s in (-1, 1): wheel4(m, s * .28, -.08, .165, .075); wheel4(m, s * .22, .3, .08, .045); wheel4(m, s * .2, -.38, .07, .04); rbox(m, (.06, .035, .32), .014, RUBBER, FIX, 'dark', 2, at=(s * .27, .74, .02)); tube(m, [(s * .27, .74, -.12), (s * .25, .5, -.18)], .013, METAL, FIX, 'grey', 5); tube(m, curve([(s * .12, .42, .22), (s * .12, .36, .38), (s * .11, .12, .44), (s * .11, .07, .46)], 8), .014, METAL, FIX, 'grey', 5)
    rbox(m, (.32, .02, .2), .008, HARD, FIX, 'dark', 1, at=(0, .055, .5), tilt=.12); rbox(m, (.06, .05, .1), .016, HARD, FIX, 'dark', 2, at=(.27, .775, .2)); tube(m, [(.27, .82, .2), (.27, .87, .2)], .008, HARD, FIX, 'black', 5); bag(m, .13, .34, PLAIN, B, 'white', 7, False, (12, 8), (0, .52, -.4)); tube(m, [(-.2, .5, -.33), (-.2, 1.45, -.36)], .005, HARD, FIX, 'yellow', 4); sheet(m, np.array([[[-.2 + .001, 1.44 - .16 * v * (1 - u), -.36 - .22 * u] for v in S(0, 1, 3)] for u in S(0, 1, 4)]), PLAIN, FIX, 'orange', sway=.5 * np.outer(S(0, 1, 4), [1, 1, 1]))
def binc(m):
    """A street cleaner's barrel on wheels, held at y .98, z -.42; a dustpan rides along; the broom is in the cleaner's hands."""
    lathe(m, [(0, .11), (.24, .11), (.25, .13), (.29, .84), (.305, .84), (.305, .87), (.285, .875), (.27, .84), (.23, .6), (0, .58)], HARD, FIX, 'grey', 20); lathe(m, [(.262, .42), (.276, .42), (.284, .5), (.27, .5)], HARD, FIX, 'yellow', 20); bag(m, .23, .36, FILM, FIX, 'black', 6, True, (14, 9), (0, .56, .0)); lathe(m, [(.31, .845), (.325, .83), (.33, .74), (.31, .8)], FILM, FIX, 'black', 14)
    for s in (-1, 1): wheel4(m, s * .27, -.2, .13, .05); tube(m, curve([(s * .2, .08, .2), (s * .22, .1, -.2), (s * .21, .5, -.32), (s * .2, .96, -.4), (s * .12, .99, -.42), (0, .99, -.42)], 13), .013, METAL, FIX, 'steel', 6)
    lathe(m, [(0, 0), (.03, 0), (.035, .03), (.03, .1), (0, .1)], RUBBER, FIX, 'dark', 8, (0, 0, .2)); rbox(m, (.26, .2, .02), .008, METAL, FIX, 'grey', 1, at=(-.17, .5, -.34), tilt=.1); tube(m, [(-.17, .68, -.34), (-.17, 1.12, -.36)], .009, WOOD, FIX, 'wood', 5)
def wagon(m):
    """A folding wagon with bottles of water and rolled socks. Handle at -x."""
    y = .24; rbox(m, (.9, .02, .5), .006, HARD, FIX, 'dark', at=(0, y - .02, 0)); Q = [(-.46, -.26), (.46, -.26), (.46, .26), (-.46, .26)]
    for k in range(4): (a, b), (c, d) = Q[k], Q[(k + 1) % 4]; g = np.array([[[a + (c - a) * u, y - .02 + (.29 - .02 * math.sin(u * pi)) * v, b + (d - b) * u] for v in S(0, 1, 4)] for u in S(0, 1, 7)]); sheet(m, g, FABRIC, A); tube(m, g[:, -1], .011, PLAIN, FIX, 'dark', 5, caps=False); tube(m, [(a, .12, b), (a, y + .3, b)], .011, METAL, FIX, 'dark', 5); wheel4(m, a * .86, b * 1.12, .09, .05)
    tube(m, [(-.46, .2, 0), (-.72, .55, 0), (-.84, .86, 0)], .011, METAL, FIX, 'dark', 5); tube(m, [(-.845, .87, -.1), (-.845, .87, .1)], .016, RUBBER, FIX, 'black', 6); g = np.random.default_rng(3)
    for i in range(7):
        for j in range(5):
            if i < 4: lathe(m, [(0, 0), (.029, .002), (.03, .13), (.012, .18), (.012, .2), (0, .2)], FILM, FIX, 'skyb' if (i * 5 + j) % 3 else 'clear', 6, (-.38 + i * .068, y + .1 + .01 * g.random(), -.15 + j * .075), 50)
            else: P = curve([(-.05, 0, -.02), (0, .015, .03), (.05, 0, -.01)], 5); tube(m, P + [-.02 + (i - 4) * .13 + g.normal() * .01, y + .14 + g.random() * .07, -.17 + j * .085], .034, WOOL, FIX, ['white', 'grey', 'navy', 'pale', 'wine', 'white'][int(g.integers(0, 6))], 6)
    rbox(m, (.44, .1, .42), .02, CARD, FIX, 'card', at=(.17, y, 0))
def table(m, w=1.8, d=.7, h=.745):
    rbox(m, (w, .035, d), .012, PLAIN, FIX, 'white', 1, at=(0, h - .035, 0)); 
    for s in (-1, 1):
        for z in (-1, 1): tube(m, [(s * (w / 2 - .16), h - .04, z * (d / 2 - .07)), (s * (w / 2 - .12), .01, z * (d / 2 - .05))], .013, METAL, FIX, 'grey', 6)
        tube(m, [(s * (w / 2 - .13), .2, -d / 2 + .06), (s * (w / 2 - .13), .2, d / 2 - .06)], .009, METAL, FIX, 'grey', 5)
def pot(m, at, r, h, soup='orange', lid=False):
    lathe(m, [(0, 0), (r, 0), (r, h - .012), (r * 1.05, h), (r * 1.05, h + .006), (r * .95, h), (r * .94, h * .72), (0, h * .7)], METAL, FIX, 'steel', 18, at); lathe(m, [(0, h * .76), (r * .95, h * .76)], PLAIN, FIX, soup, 14, at); [tube(m, curve(np.array([(s * r, h * .7, -.05), (s * (r + .05), h * .72, -.03), (s * (r + .05), h * .72, .03), (s * r, h * .7, .05)]) + at, 7), .007, METAL, FIX, 'steel', 5) for s in (-1, 1)]
def server(m):
    """Where food is given out: two pots, bowls, bread, fruit."""
    table(m); h = .745; pot(m, (-.55, h, -.04), .18, .24, 'orange'); pot(m, (.08, h, -.05), .16, .2, 'sand')
    for x, z, n in ((-.2, .2, 9), (-.24, -.2, 6)): [lathe(m, [(0, 0), (.04, 0), (.075, .05), (.071, .05), (0, .012)], PLAIN, FIX, 'white', 12, (x, h + k * .013, z)) for k in range(0, n, 3)]
    rbox(m, (.42, .1, .3), .02, CARD, FIX, 'card', at=(.55, h, .1)); g = np.random.default_rng(8); [rbox(m, (.1, .065, .08), .032, PLAIN, FIX, 'clay' if k % 2 else 'sand', 1, 0, (.41 + (k % 4) * .095, h + .06 + (k > 7) * .04, .02 + (k // 4 % 2) * .13), yaw=g.uniform(-1, 1)) for k in range(12)]
    for k in range(9): a = g.uniform(0, 6.28); r = .09 * math.sqrt(g.random()); lathe(m, [(0, 0), (.03, .012), (.038, .038), (.028, .066), (0, .07)], PLAIN, FIX, ['orange', 'red', 'yellow'][k % 3], 7, (.62 + r * math.cos(a), h + .01 + .035 * (k > 5), -.2 + r * math.sin(a)))
def urn(m):
    """A second table: coffee, cups, water."""
    table(m, 1.2); h = .745
    for x in (-.32, -.02): lathe(m, [(0, 0), (.1, 0), (.1, .03), (.115, .04), (.12, .36), (.11, .39), (.05, .42), (.03, .45), (0, .455)], METAL, FIX, 'steel', 16, (x, h, -.08)); tube(m, [(x, h + .08, .03), (x, h + .08, .08), (x, h + .055, .085)], .009, HARD, FIX, 'dark', 5)
    [lathe(m, [(0, 0), (.028, 0), (.036, .09), (.033, .09), (0, .01)], PLAIN, FIX, 'white', 9, (.2 + .08 * (k % 3), h + .02 * (k // 3), .12 + .08 * (k % 2))) for k in range(6)]; [lathe(m, [(0, 0), (.029, .002), (.03, .13), (.012, .18), (.012, .2), (0, .2)], FILM, FIX, 'clear', 6, (.26 + .07 * (k % 4), h, -.2 + .07 * (k // 4)), 50) for k in range(12)]
def planter(m):
    rbox(m, (.86, .32, .28), .01, WOOD, FIX, 'brown', at=(0, .02, 0)); [rbox(m, (.88, .02, .3), .004, WOOD, FIX, 'wood', at=(0, y, 0)) for y in (.02, .165, .325)]; g = np.random.default_rng(12); rbox(m, (.8, .02, .23), .004, PLAIN, FIX, 'soil', at=(0, .32, 0))
    for k in range(34): p = (g.uniform(-.36, .36), .33 + g.uniform(0, .1), g.uniform(-.08, .08)); leaf(m, p, g.uniform(0, 6.3), g.uniform(.13, .24), .028, g.uniform(.6, 1.5), g.uniform(.4, .9), 'leaf' if k % 3 else 'leaf2')
    for k in range(9): lathe(m, [(0, 0), (.03, .012), (.034, .02), (.012, .024), (0, .02)], LEAF, [FIX, C][k % 2], ['yellow', 'white'][k % 2], 6, (g.uniform(-.34, .34), .47 + g.uniform(0, .09), g.uniform(-.08, .1)), tilt=g.uniform(-.4, .9))
def can(m):
    """A watering can, held by its handle at 0, y .33."""
    lathe(m, [(0, 0), (.09, 0), (.092, .01), (.08, .19), (.074, .2), (.03, .2)], METAL, A, 'green', 14); tube(m, curve([(0, .05, .08), (0, .13, .19), (0, .24, .27)], 7), [.02, .018, .016, .014, .013, .012, .012], METAL, A, 'green', 7); lathe(m, [(0, 0), (.012, 0), (.036, .04), (0, .046)], METAL, A, 'green', 9, (0, .235, .265), tilt=.75); tube(m, curve([(0, .2, .06), (0, .31, .03), (0, .3, -.07), (0, .17, -.11), (0, .06, -.09)], 11), .008, METAL, A, 'green', 5)
def chalk(m):
    """Hopscotch drawn on the pavement, along x."""
    V, F = [], []; g = np.random.default_rng(2)
    def line(a, b, w=.028):
        a, b = np.array(a), np.array(b); n = max(2, int(np.hypot(*(b - a)) / .12)); t = S(0, 1, n + 1); d = (b - a) / np.hypot(*(b - a)); q = np.array([-d[1], d[0]]); k = len(V)
        for i in range(n + 1): p = a + (b - a) * t[i] + q * g.normal() * .005; e = w * g.uniform(.3, .55); V.extend([(p[0] - q[0] * e, .006, p[1] - q[1] * e), (p[0] + q[0] * e, .006, p[1] + q[1] * e)])
        for i in range(n):
            if g.random() > .07: j = k + 2 * i; F.extend([(j, j + 1, j + 3), (j, j + 3, j + 2)])
    def square(x, z, c='pink'): s = .21; [line(*e) for e in (((x - s, z - s), (x + s, z - s)), ((x + s, z - s), (x + s, z + s)), ((x + s, z + s), (x - s, z + s)), ((x - s, z + s), (x - s, z - s)))]
    x = -1.68
    for k in (1, 1, 2, 1, 2, 1, 2): [square(x, z) for z in ((0,) if k == 1 else (-.215, .215))]; x += .44
    a = S(0, pi, 9); P = np.stack([x - .22 + .42 * np.sin(a), .42 * np.cos(a)], -1); [line(P[i], P[i + 1]) for i in range(8)]; m.add(V, F, PLAIN, FIX, 'white')
MODELS = dict(lap=lap, knees=knees, cover=cover, bagged=bagged, mat=mat, seatmat=seatmat, cup=cup, pack=pack, fchair=fchair, seat=seat, chess=chess, cards=cards, rollator=rollator, trolley=trolley, cartload=cartload, wchair=wchair, bin=binc, wagon=wagon, server=server, urn=urn, planter=planter, can=can, chalk=chalk)
main()
