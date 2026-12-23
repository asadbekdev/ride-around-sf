"""/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 --python tools/cablecar/car.py [-- quick]
Builds the Powell car (single-ended, 8.4 m) and the California car (double-ended, 9.2 m) board by board, each in three levels of detail, and the turntable -> public/cablecar/cars.bin.
Metres; z forward, y up from the rail, x to the car's left. Read by src/features/cablecar/model.ts. Lettering: raw/cablecar/signs.json from signs.py."""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.join(HERE, '..', '..')
from kit import Kit, pack
QUICK = 'quick' in sys.argv; SIGNS = json.load(open(os.path.join(ROOT, 'raw', 'cablecar', 'signs.json')))
# materials; the same numbers stand in paint.ts
BODY, BAND, SASH, DASH, ROOF, TRIM, OAK, PLANK, BRASS, IRON, ENAMEL, GLASS, LENS, LAMP, UNDER, SIGN, AMBER, RED, CEIL, STEEL, TOP, FIGURE, SHOE, VENT = range(24)
pi = math.pi
arc = lambda cx, cy, r, a, b, n: [(cx + r * math.cos(math.radians(a + (b - a) * i / n)), cy + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
bow = lambda p, q, r, n: [tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * q[i] + t * t * r[i] for i in (0, 1)) for t in (j / n for j in range(n + 1))]
rect = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
def arched(a, b, c, d, rise, n=8): # an opening with a flat arch on top
    w = (b - a) / 2; r = (w * w + rise * rise) / (2 * rise); h = math.degrees(math.asin(w / r)); return [(a, c), (b, c)] + arc((a + b) / 2, d - r, r, 90 - h, 90 + h, n)
def both(k, f):
    for s in (1, -1):
        with k.push(sx=s): f(s)
def window(k, a, b, c, d, rise, wood, z=-.02, bar=.045, base=0):
    """A sash in an opening: frame, pane, and at close range the bead round the glass."""
    o = arched(a, b, c, d, rise, 8 if not k.d else 3); i = arched(a + bar, b - bar, c + bar * 1.25, d - bar, rise * .8, 8 if not k.d else 3)
    if k.d < 2:
        with k.push(z=z): k.plate(o, [i], .032, wood, rim=True)
        if not k.d:
            j = arched(a + bar + .008, b - bar - .008, c + bar * 1.25 + .008, d - bar - .008, rise * .78, 8)
            with k.push(z=z - .008): k.plate(i, [j], .016, OAK if wood != OAK else TRIM, rim=True)
    with k.push(z=z - .016): k.plate(i if k.d < 2 else o, [], 0, GLASS, back=False, rim=False)
def ring(W, L, r, d, m):
    """Rounded oblong seen from above, d inside the edge: points from the middle of the left side round the front."""
    w, l, q = W - d, L - d, max(r - d, .03); c = [(w - q, l - q, 0), (-(w - q), l - q, 90), (-(w - q), -(l - q), 180), (w - q, -(l - q), 270)]; out = []
    for cx, cz, a in c: out += [(cx + q * math.cos(math.radians(a + 90 * i / m)), cz + q * math.sin(math.radians(a + 90 * i / m))) for i in range(m + 1)]
    return out + out[:1]
def roof(k, W, L, zc, hood, eave=2.50, base=2.71, top=3.16):
    m = (7, 4, 2)[k.d]; ds = [(0, .03, .08, .16, .28, .42, .60), (0, .06, .2, .60), (0, .15, .60)][k.d]; h = lambda d: eave + (base - eave) * math.sqrt(max(0, 1 - (1 - min(1, d / .6)) ** 2)); R = [[(x, h(d), z) for x, z in ring(W, L, .5, d, m)] for d in ds]
    k.sheet(np.array(R), TOP, .5); under = [[(x, y - .045, z) for x, y, z in r] for r in (R[0], R[len(R) // 2], R[-1])]; k.sheet(np.array(under), CEIL, .5, flip=True)
    e = ring(W, L, .5, -.012, m); e2 = ring(W, L, .5, .02, m); k.sheet(np.array([[(x, eave - .085, z) for x, z in e2], [(x, eave - .075, z) for x, z in e], [(x, eave - .004, z) for x, z in e], [(x, eave + .006, z) for x, z in e2]]), ROOF, .5)
    k.sheet(np.array([[(x, eave - .085, z) for x, z in e2], [(x * .965, eave - .085, z * .99) for x, z in e2], [(x * .965, eave - .03, z * .99) for x, z in e2]]), OAK, .5, flip=True)
    if not k.d: k.sheet(np.array([[(x, eave - .05, z) for x, z in ring(W, L, .5, -.018, m)], [(x, eave - .035, z) for x, z in ring(W, L, .5, -.026, m)], [(x, eave - .02, z) for x, z in ring(W, L, .5, -.018, m)]]), TRIM, .5)
    # deck between the lower roof and the raised one
    r = ring(W, L, .5, .6, m)[:-1]; k.push(y=base, rx=-pi / 2); k.plate([(x, -z) for x, z in r], [rect(-.5, .5, -zc + .02, zc - .02)], .045, TOP, rim=False, tone=.5); k.m.pop()
    # the raised roof: walls with little windows for air, a curved top, a hood at each end
    n = (5, 5, 1)[k.d]; w = 2 * zc / (n * 2); holes = [rect(-zc + w * i + .055, -zc + w * (i + 1) - .055, .085, .235) for i in range(n * 2)]
    def side(s):
        with k.push(x=.55, y=base, ry=pi / 2):
            if k.d < 2: k.plate(rect(-zc, zc, -.03, .31), holes, .035, ROOF, tone=.5); [k.box((q[0][0], .085, -.028), (q[1][0], .235, -.02), VENT, tone=.3 + .4 * (i % 3) / 2) for i, q in enumerate(holes)]
            else: k.plate(rect(-zc, zc, -.03, .31), [], 0, ROOF, back=False, tone=.5); k.sign((0, .16, .01), 2 * zc - .3, .13, (0, 0, 0, 0), VENT)
        nz = (9, 5, 2)[k.d]; E = [(zc + hood * i / nz) for i in range(nz + 1)]
        for f in (1, -1): k.sheet(np.array([[(hw(z), edge(z), f * z), (.52, base - .02, f * min(z, zc + hood * .93))] for z in E]), ROOF, .5, flip=f > 0)
    fall = lambda z: math.sqrt(max(0, 1 - max(0, (abs(z) - zc) / hood) ** 2)); hw = lambda z: .65 - .13 * max(0, (abs(z) - zc) / hood) ** 2; edge = lambda z: base + .005 + (.315 - .005) * fall(z); crown = lambda z: base + .03 + (top - base - .03) * fall(z); both(k, side)
    nz = (9, 5, 2)[k.d]; Z = [-(zc + hood * i / nz) for i in range(nz, 0, -1)] + list(np.linspace(-zc, zc, (9, 4, 2)[k.d])) + [zc + hood * i / nz for i in range(1, nz + 1)]; X = np.linspace(-1, 1, (11, 7, 3)[k.d]); G = np.array([[(hw(z) * u, edge(z) + (crown(z) - edge(z)) * math.sqrt(max(0, 1 - u * u * .98)) if k.d < 2 else edge(z) + (crown(z) - edge(z)) * (1 - u * u), z) for u in X] for z in Z]); k.sheet(G, TOP, .5)
    k.sheet(G - [0, .03, 0], CEIL, .35, flip=True)
    for s in (1, -1): # the edge of the curved top
        i = -1 if s > 0 else 0; k.sheet(np.array([[p + [s * .004, .004, 0], p + [s * .006, -.034, 0]] for p in G[:, i]]), TRIM, .5, flip=s < 0)
    if not k.d: # slats under the lower roof, ribs across the raised one
        for z in np.arange(-zc + .16, zc, .5): k.tube([(.55 * u, base + .25 + (top - base - .3) * math.sqrt(1 - u * u * .98), z) for u in np.linspace(-1, 1, 9)], .018, 6, OAK, cap=False)
        both(k, lambda s: [k.box((.56 + i * .072, h(W - .56 - i * .072 - .03) - .062, -L + .25), (.56 + i * .072 + .066, h(W - .56 - i * .072 - .03) - .049, L - .25), OAK, tone=.2 + .5 * ((i * 7) % 5) / 5, seg=6, skip='+y') for i in range(8)])
def bell(k, z, y=3.17):
    with k.push(y=y - .02, z=z):
        if k.d > 1: k.lathe([(.12, .03), (.1, .12), (0, .18)], 6, STEEL, .5); return
        k.lathe([(.03, 0), (.022, .05), (.02, .07)], 8, IRON, .5); k.lathe([(.142, .06), (.148, .066), (.146, .078), (.128, .098), (.105, .126), (.09, .16), (.066, .182), (.03, .192), (.022, .196), (.026, .21), (.014, .222), (0, .225)], 24, STEEL, .5); k.lathe([(.135, .062), (.1, .1), (.06, .16)][::-1], 16, IRON, .3); k.box((-.02, -.02, -.17), (.02, .005, .17), IRON)
        k.tube([(0, .03, -.16), (0, .06, -.17), (.0, .1, -.155)], .008, 6, IRON)
def curl(k, r=.19, w=.016):
    """Iron bracket under the eaves: a quarter bow and a curl, in the x-y plane, from a post at 0,0 downwards and out along +x."""
    if k.d > 1: return
    if k.d: k.tube([(0, -r * 1.5, 0), (r * .35, -r * .5, 0), (r * 1.3, 0, 0)], w * .5, 4, IRON); return
    k.tube([(.012, -r * 1.55, 0)] + [(r * 1.35 - r * 1.32 * math.cos(a), -r * 1.35 + r * 1.32 * math.sin(a), 0) for a in np.linspace(.1, 1.5, 9)], .0095, 6, IRON, tone=.5); k.tube([(r * .5 + (r * .30 - a * .0085) * math.cos(a * 1.0 + .6), -r * .47 + (r * .30 - a * .0085) * math.sin(a + .6), 0) for a in np.linspace(0, 5.6, 17)], .0075, 5, IRON, tone=.5); k.box((-.004, -r * 1.7, -.014), (.007, .0, .014), IRON); k.box((0, -.007, -.014), (r * 1.45, .004, .014), IRON)
def pole(k, x, y0, y1, z, post):
    """White pole to hold on to, on two black arms from the post."""
    k.tube([(x, y0, z), (x, y1, z)], .0165, (10, 6, 3)[k.d], ENAMEL, tone=.5)
    if k.d > 1: return
    for y in (y0 + .05, y1 - .05):
        k.tube([(post, y, z), (x, y, z)], .014, 6, IRON, tone=.5)
        if not k.d: k.lathe([(.022, y - .03), (.026, y - .02), (.026, y + .02), (.022, y + .03)], 10, IRON, .5) if False else k.tube([(x, y - .032, z), (x, y + .032, z)], .0235, 10, IRON, tone=.5); k.box((post - .004, y - .035, z - .02), (post + .008, y + .035, z + .02), IRON, .003)
    if not k.d: k.tube([(x, y1, z), (x, y1 + .012, z)], .0205, 10, IRON, tone=.5)
def seat(k, z0, z1, x=.45, face=1):
    """Bench that looks outwards: slats, a panelled front, a leaning back."""
    with k.push(sx=face):
        L = z1 - z0; cut = max(1, round(L / .7)) if not k.d else 1
        if k.d > 1: k.box((x, 1.08, z0), (.9, 1.12, z1), OAK, tone=.5); k.box((x, .71, z0), (.85, 1.08, z1), OAK, tone=.4, skip='-y'); k.box((x - .03, 1.1, z0), (x + .02, 1.7, z1), OAK, tone=.6); return
        n = 5
        for i in range(n): a = x + .025 + i * .086; k.box((a, 1.088 + (.006 if i == 4 else 0), z0), (a + .078, 1.115 + (.004 if i == 4 else 0), z1), OAK, .006, grain='z', seg=cut)
        for i in range(6): y = 1.165 + i * .092; q = x + .012 - (y - 1.12) * .1; k.bar((q, y + .04, z0), (q, y + .04, z1), .02, .083, OAK, up=(-.1, 1, 0), bevel=.006, seg=cut)
        k.box((x - .075, 1.70, z0 - .01), (x - .02, 1.745, z1 + .01), OAK, .012, grain='z', seg=cut); k.box((x - .075, .70, z0), (x - .045, 1.70, z1), OAK, grain='z', tone=.35, seg=cut) # the side towards the aisle
        k.box((.845, .715, z0), (.86, 1.085, z1), OAK, grain='z', tone=.3, seg=cut, skip='-x'); m = max(2, round(L / .52)); w = L / m
        for i in range(m + 1): z = z0 + w * i; k.box((.858, .715, max(z0, z - .03)), (.876, 1.085, min(z1, z + .03)), OAK, .004, grain='y')
        for y in (.735, 1.045): k.box((.858, y - .022, z0), (.875, y + .03, z1), OAK, .004, grain='z', seg=cut)
        if not k.d:
            for i in range(m): k.box((.858, .80, z0 + w * i + .065), (.868, .99, z0 + w * (i + 1) - .065), OAK, .006, grain='z')
        for z in (z0, z1): # carved ends
            sh = [(x - .075, .70), (.88, .70), (.88, 1.05), (.92, 1.10)] + arc(.895, 1.13, .03, -40, 160, 6 if not k.d else 2) + bow((.872, 1.165), (x + .07, 1.17), (x - .005, 1.765), 9 if not k.d else 3) + [(x - .075, 1.765)]
            with k.push(z=z + (.02 if z == z1 else -.0)): k.plate(sh, [], .02, OAK, tone=.45)
def truck(k, z, grip=False):
    r = .28
    with k.push(z=z):
        if k.d > 1: both(k, lambda s: k.box((.5, .03, -.85), (.72, .4, .85), UNDER, tone=.4)); return
        def side(s):
            for q in (-.62, .62):
                with k.push(x=.535, y=r, z=q, rz=-pi / 2): k.lathe([(0, -.05), (r + .025, -.05), (r + .025, -.02), (r, -.012), (r - .006, .055), (r - .05, .055), (r - .06, .02), (.12, .01), (.1, .05), (.055, .055), (.05, .09), (0, .09)], 26 if not k.d else 16, SHOE if False else STEEL, .15)
                k.box((.62, .19, q - .09), (.74, .37, q + .09), IRON, .012); k.box((.74, .22, q - .06), (.76, .33, q + .06), IRON)
                if not k.d: [k.tube([(.68, .37 + i * .03, q + a) for i in range(2)], .045, 10, IRON) for a in (0,)]
            k.box((.655, .235, -.98), (.71, .32, .98), IRON, .006); k.box((.66, .42, -.75), (.70, .47, .75), IRON); k.box((.47, .045, -.27), (.60, .15, .27), SHOE, .008); k.box((.48, .15, -.24), (.59, .19, .24), IRON); k.box((.52, .19, -.03), (.56, .45, .03), IRON)
            for q in (-.3, .3): k.bar((.68, .30, q), (.68, .45, q * 1.6), .03, .03, IRON)
        both(k, side); k.box((-.72, .30, -.07), (.72, .42, .07), IRON)
        for q in (-.62, .62): k.tube([(-.5, r, q), (.5, r, q)], .045, 8, IRON)
        if grip: k.box((-.05, .06, -.35), (.05, .5, .35), IRON); k.box((-.02, -.02, -.28), (.02, .08, .28), STEEL)
def post(k, x, z, y0, y1, mat, w=.068, d=.068):
    if k.d > 1: k.box((x - w / 2, y0, z - d / 2), (x + w / 2, y1, z + d / 2), mat, tone=.5, skip='+y-y'); return
    k.box((x - w / 2, y0 + .45, z - d / 2), (x + w / 2, y1 - .3, z + d / 2), mat, .014, grain='y', seg=2); k.box((x - w / 2 - .006, y0, z - d / 2 - .006), (x + w / 2 + .006, y0 + .45, z + d / 2 + .006), mat, .008, grain='y'); k.box((x - w / 2 - .006, y1 - .3, z - d / 2 - .006), (x + w / 2 + .006, y1, z + d / 2 + .006), mat, .008, grain='y')
def step(k, z0, z1):
    """Running board with its hangers, and the board above it that carries the lettering."""
    L = z1 - z0; k.box((.90, .345, z0), (1.205, .382, z1), PLANK, .006 if not k.d else 0, grain='z', tone=.4, seg=4 if not k.d else 1); k.box((1.200, .335, z0 - .005), (1.222, .39, z1 + .005), TRIM, .006, tone=.5); k.box((1.03, .50, z0), (1.055, .69, z1), BAND, 0, tone=.5, seg=4 if not k.d else 1); k.box((.55, .66, z0), (1.075, .703, z1), PLANK, .004 if not k.d else 0, grain='z', tone=.25, seg=4 if not k.d else 1)
    if k.d > 1: return
    k.box((1.055, .672, z0), (1.082, .705, z1), STEEL, .006, tone=.6)
    if not k.d: [k.box((.915 + i * .058, .381, z0 + .02), (.95 + i * .058, .389, z1 - .02), PLANK, .003, grain='z') for i in range(5)]
def hanger(k, z): 
    if k.d < 2: k.box((1.056, .36, z - .022), (1.068, .70, z + .022), TRIM, tone=.5); k.box((.92, .325, z - .022), (1.20, .345, z + .022), IRON); k.bar((.95, .34, z), (1.05, .55, z), .02, .012, IRON)
def lining(k, a, b, c, d, z, t=.007, cut=.05, mat=BRASS): # fine gold line with hollow corners, on a panel facing +z
    if k.d: return
    def path(i): a1, b1, c1, d1, q = a + i, b - i, c + i, d - i, cut; return [(a1 + q, c1), (b1 - q, c1)] + arc(b1, c1, q, 180, 90, 5)[1:-1] + [(b1, c1 + q), (b1, d1 - q)] + arc(b1, d1, q, 270, 180, 5)[1:-1] + [(b1 - q, d1), (a1 + q, d1)] + arc(a1, d1, q, 360, 270, 5)[1:-1] + [(a1, d1 - q), (a1, c1 + q)] + arc(a1, c1, q, 90, 0, 5)[1:-1]
    with k.push(z=z): k.plate(path(0), [path(t)], 0, mat, back=False, rim=False, tone=1)
def dash(k, z, name, glazed, cal=False):
    """End wall: three flat faces, windows above, head lamp, number, round boards or ribbon."""
    f = .40; s = 1.02; dz = .13; ang = math.atan2(dz, s - f); w = math.hypot(dz, s - f); mat = DASH; wood = SASH if not cal else OAK
    def face(lo, hi, middle):
        c = (lo + hi) / 2; h = hi - lo
        if k.d > 1: k.plate(rect(lo, hi, .66, 1.55), [], .03, mat, tone=.5, rim=False); k.plate(rect(lo, hi, 2.28, 2.46), [], .03, wood, rim=False, tone=.5); k.sign((c, 1.93, -.01), h - .05, .66, (0, 0, 0, 0), GLASS) if not middle or glazed else 0; return
        nx, ny = ((8, 9), (3, 4))[k.d]; k.sheet(np.array([[(x, y, 0) for y in np.linspace(.66, 1.55, ny)] for x in np.linspace(lo, hi, nx)]), mat, .5); k.sheet(np.array([[(x, y, -.03) for y in np.linspace(.66, 1.55, 3)] for x in np.linspace(lo, hi, 3)]), mat, .5, flip=True); k.box((lo, 1.545, -.05), (hi, 1.60, .022), TRIM if not cal else OAK, .008, tone=.5); k.box((lo, 2.36, -.045), (hi, 2.47, .008), wood if cal else TRIM, .005, tone=.5)
        if not middle: window(k, lo + .03, hi - .03, 1.605, 2.355, .05, wood, z=0); lining(k, lo + .04, hi - .04, .71, 1.50, .002)
        elif glazed: window(k, lo + .03, hi - .03, 1.605, 2.355, .04, wood, z=0)
        if middle: lining(k, lo + .03, hi - .03, .71, 1.50, .002, .006)
    with k.push(z=z): face(-f, f, True)
    def side(sg):
        with k.push(x=f, z=z, ry=ang): face(0, w, False)
        if not cal and k.d < 2:
            with k.push(x=f, z=z, ry=ang): k.sign((w / 2, 1.105, .004), .56, .56, SIGNS['disc0'], SIGN, base=DASH + 32, flip=sg < 0)
        post(k, f + .005, z - .025, 1.55, 2.44, OAK if cal else wood, .05, .05); post(k, s, z - dz - .03, .66, 2.44, OAK if cal else TRIM, .075, .075)
        if not k.d: k.box((f - .03, .66, z - .03), (f + .03, 1.55, z + .008), mat, .006, tone=.5) if cal else None
    both(k, side)
    if cal and k.d < 2: k.sheet(np.array([[(x, y, z + .005 - max(0, abs(x) - f) * dz / (s - f)) for y in (1.0 - .29, 1.0 + .29)] for x in (-.98, -f, f, .98)]), SIGN, .5, base=DASH, uv=[[(SIGNS['ribbon'][0] + SIGNS['ribbon'][2] * (x + .98) / 1.96, SIGNS['ribbon'][1] + SIGNS['ribbon'][3] * (1 - j)) for j in (0, 1)] for x in (-.98, -f, f, .98)])
    # lamp and number
    with k.push(y=1.30 if cal else 1.02, z=z, rx=pi / 2):
        if k.d > 1: k.lathe([(.1, 0), (.09, .04)], 6, IRON, .5); k.lathe([(.09, .04), (0, .05)], 6, LENS, .5)
        else: k.lathe([(.128, 0), (.13, .02), (.118, .035), (.104, .042), (.098, .036)], 28, BRASS if not cal else IRON, .8); k.lathe([(.099, .034), (.07, .046), (.035, .052), (0, .054)], 24, LENS, .5)
    if k.d < 2: k.sign((-.045 if not cal else -.05, 1.33 if not cal else 1.485, z + .004), .09, .145 if not cal else .1, (0, 0, 1, 1), FIGURE, base=DASH, tone=0.); k.sign((.045 if not cal else .05, 1.33 if not cal else 1.485, z + .004), .09, .145 if not cal else .1, (0, 0, 1, 1), FIGURE, base=DASH, tone=1.)
    # bumper, coupler, life guard
    o = [(-1.05, z - .30), (-1.1, z - .16), (-.45, z + .085), (.45, z + .085), (1.1, z - .16), (1.05, z - .30)]
    with k.push(y=.66, rx=-pi / 2): k.plate([(x, -y) for x, y in o], [], .16, SASH if not cal else IRON, tone=.5)
    if k.d < 2: k.box((-.13, .53, z + .06), (.13, .63, z + .1), IRON, .01); k.box((-.09, .555, z + .095), (.09, .605, z + .104), UNDER, tone=0)
    with k.push(z=z - .06): k.plate([(-.68, .10)] + arc(-.74, .19, .09, 230, 180, 4) + [(-.84, .40), (.84, .40)] + arc(.74, .19, .09, 0, -50, 4) + [(.68, .10)], [arc(-.42, .25, .035, 0, 330, 10)] if not k.d else [], .035, TRIM if not cal else STEEL, tone=.35)
    both(k, lambda s: k.bar((.55, .4, z - .08), (.55, .6, z - .3), .04, .02, IRON) if k.d < 2 else None)
    # board over the windows, side lamps
    r = SIGNS['brow2' if cal else 'brow0']; k.sign((0, 2.545, z + .13), 1.7, .13, r, SIGN, base=BODY + (0 if cal else 32), bend=lambda x: -.05 * x * x)
    if k.d < 2:
        both(k, lambda s: (k.push(x=.93, y=2.60, z=z - .02), k.lathe([(.035, 0), (.038, .02), (.02, .03)], 10, IRON, .5), k.lathe([(.032, .03), (.036, .05), (.028, .075), (0, .088)], 10, AMBER if not s else AMBER, .5), k.m.pop()))
def cabin(k, za, zb, n, cal=False):
    """The closed part: panelled sides with arched windows, end walls with doorways, benches along the sides."""
    c, h, L = (za + zb) / 2, (zb - za) / 2, zb - za; w = (L - .16) / n
    def side(s):
        prof = [(.955, .69), (.985, .75), (1.022, .86), (1.045, .98), (1.055, 1.12), (1.055, 1.52)] if not cal else [(1.05, .69), (1.055, .80), (1.055, 1.10), (1.055, 1.52)]; prof = prof[::2] + prof[-1:] if k.d > 1 else prof
        k.sheet(np.array([[(x, y, z) for z in np.linspace(za, zb, 9 if not k.d else 2)] for x, y in prof]), BODY, .5); k.box((.985, .70, za), (1.0, 1.52, zb), OAK, tone=.35, skip='+x') if k.d < 2 else None
        k.box((1.0, .505, za), (1.035, .70, zb), BAND, .004, tone=.5, seg=4 if not k.d else 1); k.box((1.0, .40, za + .05), (1.012, .52, zb - .05), UNDER, tone=.7)
        with k.push(x=1.052, z=c, ry=pi / 2):
            holes = [arched(-h + .08 + w * i + .03, -h + .08 + w * (i + 1) - .03, 1.60, 2.32, .055 if not cal else .03, 8 if not k.d else 3) for i in range(n)]
            if k.d < 2: k.plate(rect(-h, h, 1.57, 2.45), holes, .045, TRIM if not cal else OAK, tone=.5); [window(k, -h + .08 + w * i + .03, -h + .08 + w * (i + 1) - .03, 1.60, 2.32, .055 if not cal else .03, SASH) for i in range(n)]
            else: k.plate(rect(-h, h, 1.57, 2.45), [rect(-h + .1, h - .1, 1.62, 2.3)], .03, TRIM if not cal else OAK, tone=.5); k.sign((0, 1.96, -.02), 2 * h - .2, .68, (0, 0, 0, 0), GLASS); [k.box((-h + .08 + w * i - .035, 1.6, -.02), (-h + .08 + w * i + .035, 2.32, .0), SASH, tone=.5) for i in range(n + 1)]
            k.box((-h - .004, 1.515, -.03), (h + .004, 1.575, .024), TRIM if not cal else OAK, .01, tone=.5)
            if k.d < 2:
                lining(k, -h + .05, h - .05, 1.05, 1.47, .0055); k.sign((0, .605, -.015), 2.3, .122, SIGNS['belly'], SIGN, base=BAND, flip=s < 0)
                for i in (0, 1): k.sign(((-.05 if i == 0 else .05) * (1 if s > 0 else -1), 1.26, .0045), .1, .16, (0, 0, 1, 1), FIGURE, base=BODY, tone=float(i), flip=s < 0)
            if not k.d: [k.box((-h + .08 + w * i - .012, 1.6, .0), (-h + .08 + w * i + .012, 2.3, .012), TRIM if not cal else OAK, .005, tone=.5) for i in range(n + 1)]
        # inside: a long bench with its back to the wall
        if k.d > 1: k.box((.6, .7, za + .1), (1.0, 1.12, zb - .1), OAK, tone=.4); return
        for i in range(5): a = .575 + i * .08; k.box((a, 1.09, za + .06), (a + .072, 1.115, zb - .06), OAK, .005 if not k.d else 0, grain='z')
        k.box((.60, .70, za + .06), (.62, 1.09, zb - .06), OAK, tone=.3); [k.box((.965, 1.15 + i * .1, za + .06), (.985, 1.24 + i * .1, zb - .06), OAK, .005 if not k.d else 0, grain='z') for i in range(3)]
        k.tube([(.62, 2.12, za + .1), (.62, 2.12, zb - .1)], .014, 8, BRASS)
        if not k.d: # straps to hold on to, lamps on the wall
            for z in np.linspace(za + .45, zb - .45, 6): k.box((.612, 1.88, z - .008), (.628, 2.12, z + .008), IRON); k.tube([(.62, 1.88 - .035 + .035 * math.cos(a), z + .035 * math.sin(a)) for a in np.linspace(0, 6.283, 9)], .006, 5, IRON, cap=False)
    both(k, side)
    for z, f in ((zb, 1), (za, -1)): # end walls
        with k.push(z=z, ry=0 if f > 0 else pi):
            if k.d > 1: k.plate(rect(-1.05, 1.05, .69, 2.46), [rect(-.33, .33, .7, 2.2), rect(.42, .95, 1.6, 2.3), rect(-.95, -.42, 1.6, 2.3)], .04, OAK if cal else BODY, tone=.5); continue
            both(k, lambda s: (k.plate([(.36, .70), (1.0, .70), (1.05, 1.0), (1.05, 2.46), (0, 2.46), (0, 2.22), (.36, 2.22)], [arched(.45, .96, 1.60, 2.30, .05)], .045, OAK if cal else BODY, tone=.4), window(k, .45, .96, 1.60, 2.30, .05, OAK if not cal else SASH, z=-.01), lining(k, .42, .98, .78, 1.50, .002, mat=BRASS), k.box((.345, .70, -.05), (.375, 2.22, .012), OAK, .006, grain='y'), k.box((.40, 1.535, -.004), (1.03, 1.565, .022), OAK, .006)))
            k.box((-.37, 2.19, -.05), (.37, 2.24, .014), OAK, .006)
    k.box((-1.0, .64, za), (1.0, .70, zb), PLANK, tone=.3, grain='z', seg=3 if not k.d else 1)
def lamps(k, zs, x=0, y=2.97):
    for z in zs:
        with k.push(x=x, y=y, z=z): k.lathe([(0, -.115), (.035, -.108), (.058, -.08), (.062, -.05), (.05, -.015), (.034, 0)], (14, 8, 5)[k.d], LAMP, .5); k.lathe([(.05, -.02), (.055, .0), (.03, .02), (.03, .1)], 10, BRASS, .5) if k.d < 2 else None
def levers(k, z):
    """What the gripman works with: the grip lever with its quadrant, the brakes."""
    if k.d > 1: return
    k.box((-.10, .70, z - .34), (.10, .74, z + .34), IRON, .01); k.box((-.06, .74, z - .22), (-.035, 1.12, z + .26), IRON, .006); k.box((.035, .74, z - .22), (.06, 1.12, z + .26), IRON, .006)
    for x, a, h, m in ((.19, -.27, 1.80, STEEL), (-.19, -.27, 1.80, STEEL), (0, .16, 1.62, STEEL)): q = z + .05; k.bar((x, .74, q), (x, h, q + a), .02, .045, m, up=(0, 0, 1), tone=.6); k.tube([(x, h - .17, q + a * (h - .91) / (h - .74)), (x, h + .03, q + a * 1.03)], .021, 10, BRASS if x > 0 else IRON, tone=.7); k.bar((x + .025, 1.0, q + a * .25 + .03), (x + .025, h - .2, q + a * .8 + .05), .006, .012, STEEL)
def gate(k, x, za, zb, y0=.74, y1=1.72):
    """Folding lattice gate of black iron, open part of the way."""
    if k.d > 1: k.plate(rect(za, zb, y0, y1), [], 0, IRON) if False else None; return
    n = 3; w = (zb - za) / n
    for i in range(n + 1): k.box((x - .006, y0, za + w * i - .007), (x + .006, y1, za + w * i + .007), IRON)
    for i in range(n):
        for j in range(5): y = y0 + (y1 - y0) * j / 5; h = (y1 - y0) / 5; k.bar((x + .005, y, za + w * i), (x + .005, y + h, za + w * (i + 1)), .004, .014, IRON); k.bar((x - .005, y + h, za + w * i), (x - .005, y, za + w * (i + 1)), .004, .014, IRON)
def rod(k, z0, z1): # cord for the bell along the ceiling
    if not k.d: k.tube([(.1, 2.80 - .02 * math.sin(i / 8 * pi * 4) ** 2, z0 + (z1 - z0) * i / 16) for i in range(17)], .005, 5, PLANK)
def powell(d):
    k = Kit(d); zb, za = .35, -3.10; roof(k, 1.20, 4.17, 3.02, .72); bell(k, 2.75, 3.17); k.box((-.95, .44, -3.95), (.95, .60, 3.92), UNDER, tone=.3); truck(k, 2.02, True); truck(k, -2.02); k.box((-1.0, .60, .35), (1.0, .70, 3.93), PLANK, tone=.25, grain='z', seg=3 if not d else 1); k.box((-1.0, .60, -4.0), (1.0, .70, -3.1), PLANK, tone=.25)
    dash(k, 4.06, 'front', False)
    with k.push(ry=pi): dash(k, 4.02, 'rear', False)
    cabin(k, za, zb, 4); posts = (3.02, 2.13, 1.24)
    def side(s):
        step(k, zb + .02, 3.80)
        for z in posts: post(k, 1.03, z, .70, 2.44, OAK); pole(k, 1.15, 1.08, 2.02, z, 1.06); hanger(k, z); [k.push(x=1.03, y=2.43, z=z + f * .034, ry=pi / 2 * -f) and (curl(k), k.m.pop()) for f in (1, -1)]
        hanger(k, .5); hanger(k, 3.72); pole(k, 1.145, .84, 2.05, 3.86, 1.05); pole(k, 1.14, .95, 2.05, .40, 1.05); post(k, 1.04, .35, .70, 2.44, TRIM, .06, .07); k.push(x=1.03, y=2.43, z=3.86, ry=pi / 2) and (curl(k), k.m.pop()); k.push(x=1.03, y=2.43, z=.39, ry=-pi / 2) and (curl(k), k.m.pop())
        for z in posts: k.push(x=.99, y=2.43, z=z, ry=pi) and (curl(k, .16), k.m.pop())
        k.box((.995, 2.40, .35), (1.055, 2.47, 3.92), OAK, .006, grain='z', seg=3 if not d else 1); seat(k, .42, 3.12, .47)
        if d < 2:
            for a, b in ((.52, 1.24), (1.24, 2.13), (2.13, 3.02), (3.02, 3.72)): 
                with k.push(x=1.0565, z=(a + b) / 2, ry=pi / 2): k.sign((0, .592, 0), .84 if b - a > .8 else .66, .078, SIGNS['step'], SIGN, base=BAND, flip=s < 0)
        # rear platform
        gate(k, 1.02, -3.86, -3.36); post(k, 1.03, -3.16, .70, 2.44, TRIM, .06, .06); pole(k, 1.145, .84, 2.05, -3.86, 1.05); pole(k, 1.145, .84, 2.05, -3.18, 1.05); k.box((.995, 2.40, -3.95), (1.055, 2.47, -3.1), OAK, .006); k.box((1.0, .505, -3.92), (1.03, .70, -3.1), BAND, tone=.5); k.box((.78, .36, -3.78), (1.12, .395, -3.24), PLANK, .005); k.box((1.10, .35, -3.79), (1.125, .40, -3.23), TRIM, tone=.5)
        # the long board on the roof
        with k.push(x=.70, y=2.835, z=-.35, ry=pi / 2, rx=0):
            if d < 2: k.box((-1.79, -.115, -.028), (1.79, .115, -.004), OAK, .006, tone=.3); [k.box((q - .012, -.12, -.15), (q + .012, .10, -.02), IRON) for q in (-1.5, 0, 1.5)]
            k.sign((0, 0, 0), 3.56, .21, SIGNS['board0'], SIGN, base=BODY + 32, flip=s < 0)
    both(k, side); levers(k, 2.55); lamps(k, (2.4, 1.3, .1, -1.1, -2.3)); rod(k, -3.4, 3.4)
    if d < 2: # hand brake of the conductor, tail lamps
        k.tube([(0, .7, -3.78), (0, 1.5, -3.78)], .018, 8, IRON); k.tube([(.17 * math.cos(a), 1.5, -3.78 + .17 * math.sin(a)) for a in np.linspace(0, 6.283, 17)], .013, 6, BRASS, cap=False); [k.bar((0, 1.5, -3.78), (.17 * math.cos(a), 1.5, -3.78 + .17 * math.sin(a)), .014, .01, IRON) for a in (.3, 2.4, 4.5)]
    for x in (-.86, .86):
        with k.push(x=x, y=.80, z=-3.96, rx=-pi / 2): k.lathe([(.042, 0), (.042, .03)], 10, IRON, .5); k.lathe([(.036, .03), (.024, .042), (0, .046)], 10, RED, .5)
    return k
def california(d):
    k = Kit(d); a, L = 1.75, 4.61; roof(k, 1.20, 4.58, 3.55, .72); bell(k, 3.35, 3.17); k.push(ry=pi); bell(k, 3.35, 3.17); k.m.pop(); k.box((-.95, .44, -4.35), (.95, .60, 4.35), UNDER, tone=.3); truck(k, 2.55, True); truck(k, -2.55, True); cabin(k, -a, a, 5, True)
    for e in range(2):
        with k.push(ry=pi * e):
            dash(k, 4.47, '', True, True); posts = (3.55, 2.65); k.box((-1.0, .60, a), (1.0, .70, 4.34), PLANK, tone=.25, grain='z', seg=3 if not d else 1); levers(k, 3.55)
            def side(s):
                step(k, a + .02, 4.20)
                for z in posts: post(k, 1.03, z, .70, 2.44, OAK); pole(k, 1.15, 1.08, 2.02, z, 1.06); hanger(k, z); [k.push(x=1.03, y=2.43, z=z + f * .034, ry=pi / 2 * -f) and (curl(k), k.m.pop()) for f in (1, -1)]; k.push(x=.99, y=2.43, z=z, ry=pi) and (curl(k, .16), k.m.pop())
                hanger(k, a + .1); hanger(k, 4.1); pole(k, 1.145, .84, 2.05, 4.27, 1.05); pole(k, 1.14, .95, 2.05, a + .05, 1.05); post(k, 1.04, a, .70, 2.44, OAK, .06, .07); k.push(x=1.03, y=2.43, z=4.27, ry=pi / 2) and (curl(k), k.m.pop()); k.push(x=1.03, y=2.43, z=a + .04, ry=-pi / 2) and (curl(k), k.m.pop()); k.box((.995, 2.40, a), (1.055, 2.47, 4.33), OAK, .006, grain='z', seg=3 if not d else 1); seat(k, a + .07, 3.62, .47)
                if d < 2:
                    for q, w in ((a + .1, 2.65), (2.65, 3.55), (3.55, 4.1)):
                        with k.push(x=1.0565, z=(q + w) / 2, ry=pi / 2): k.sign((0, .592, 0), .74 if w - q > .7 else .5, .072 if w - q > .7 else .05, SIGNS['step'], SIGN, base=BAND, flip=s < 0)
            both(k, side)
    def long(s):
        for h in range(2):
            with k.push(x=.70, y=2.835, z=(1.62 if h == 0 else -1.62) * s, ry=pi / 2):
                if d < 2: k.box((-1.62, -.105, -.028), (1.62, .105, -.004), OAK, 0, tone=.3); [k.box((q - .012, -.12, -.15), (q + .012, .10, -.02), IRON) for q in (-1.3, 1.3)]
                k.sign((0, 0, 0), 3.24, .195, SIGNS[f'long{h}'], SIGN, base=BODY + 0, flip=s < 0)
    both(k, long); lamps(k, (3.1, 2.1, .9, -.9, -2.1, -3.1)); rod(k, -4, 4)
    return k
def turntable(d, R=2.62):
    """Wooden disc in an iron ring; the rails and the slot cross it. y = 0 is its deck."""
    k = Kit(d); n = 21; w = 2 * R / n
    for i in range(n):
        x0, x1 = -R + w * i, -R + w * (i + 1); m = max(abs(x0), abs(x1)); 
        cuts = [(x0, x1)]
        for r in ((-.60, -.47), (-.045, .045), (.47, .60)): cuts = [c for a, b in cuts for c in ((a, min(b, r[0])), (max(a, r[1]), b)) if c[1] - c[0] > .01]
        for a, b in cuts:
            h = lambda x: math.sqrt(max(0, (R - .04) ** 2 - x * x)); o = [(a + .004, -h(a + .004)), (b - .004, -h(b - .004)), (b - .004, h(b - .004)), (a + .004, h(a + .004))]
            with k.push(y=.0, rx=-pi / 2): k.plate([(x, -y) for x, y in o], [], .05, PLANK, tone=(i * .381) % 1, back=False, uv=lambda p, q=i: (p[1] + q * .7, p[0] + q * .31))
    for x in (-.535, .535): k.box((x - .035, -.05, -R + .03), (x + .035, .004, R - .03), STEEL, .004, tone=.9)
    k.box((-.045, -.09, -R + .03), (.045, -.06, R - .03), UNDER, tone=0); both(k, lambda s: k.box((.012, -.05, -R + .03), (.05, .002, R - .03), IRON, tone=.4)); rr = lambda r, y: [(r * math.cos(q), y, r * math.sin(q)) for q in np.linspace(0, 2 * pi, 65)]
    k.sheet(np.array([rr(R - .05, .004), rr(R + .05, .006)]), ENAMEL, .3); k.sheet(np.array([rr(R + .05, .006), rr(R + .055, -.06)]), IRON, .3); k.sheet(np.array([rr(R - .09, -.055), rr(R - .05, -.055), rr(R - .05, .004)]), IRON, .2)
    return k
t0 = time.time(); arr = {q: [] for q in ('pos', 'nrm', 'uv', 'mat', 'idx')}; cars = []; nv = ni = 0
for name, f, n in (('powell', powell, 3), ('california', california, 3), ('table', turntable, 1)):
    lods = []
    for d in range(n):
        m = f(d).finish([GLASS], rays=16 if QUICK else 72, plain=(VENT,)); v = len(m['P']); assert v < 65536, v
        arr['pos'].append(np.round(m['P'] * 5000).astype(np.int16)); arr['nrm'].append(np.concatenate([np.round(m['N'] * 127), np.zeros((v, 1))], 1).astype(np.int8)); signs = np.isin(m['mat'], (SIGN, FIGURE)); u = np.where(signs[:, None], m['U'] * 32767, (m['U'] % 8 if False else m['U']) * 2500); arr['uv'].append(np.clip(np.round(u), -32767, 32767).astype(np.int16)); arr['mat'].append(np.stack([m['mat'], np.clip(m['ao'], 0, 1) * 255, np.clip(m['tone'], 0, 1) * 255, m['base']], 1).round().astype(np.uint8)); arr['idx'].append(m['idx'].astype(np.uint16))
        lods.append([nv, v, ni, m['hard'], len(m['idx']) - m['hard']]); nv += v; ni += len(m['idx']); print(f'{name} lod {d}: {len(m["idx"]) // 3} triangles, {v} corners, {time.time() - t0:.0f} s', flush=True)
    cars.append(dict(id=name, lods=lods))
size = pack(os.path.join(ROOT, 'public', 'cablecar', 'cars.bin'), dict(cars=cars, signs=SIGNS), {q: np.concatenate(a).ravel() for q, a in arr.items()}); print('cars.bin', size // 1024, 'KB')
