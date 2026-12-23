"""/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 --python tools/streetcar/car.py [-- quick]
Builds the two streetcars, each in three levels of detail -> public/streetcar/cars.bin: `stream` (single-ended, 14.2 m, rounded, late 1940s) and `arch` (arched roof, wooden sashes, 13.9 m, 1920s).
Metres; z forward, y up from the rail, x to the car's left; doors on the right (x < 0). Our own shapes, after the common types of those years, not after a drawing of one car. Read by src/features/streetcar/draw.ts.
`part` (attribute mat.w) says what turns: 1..4 wheels (front truck front axle, rear axle, rear truck the same), 5 6 truck frames, 7 trolley pole, 8..15 leaves of the doors."""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.join(HERE, '..', '..')
from mathutils import Vector
from shell import Shell, curve, nose, pack, rounded, unit
QUICK = 'quick' in sys.argv; pi = math.pi
# materials; the same numbers stand in src/features/streetcar/paint.ts. From WALL on: lit by the lamps inside
BODY, ROOF, TRIM, CHROME, RUBBER, IRON, STEEL, GLASS, LENS, AMBER, RED, SIGN, UNDER, VENT, BUMPER, DARKPANE, WALL, CEIL, FLOOR, SEAT, BAR, LAMP, DASH, WOOD, SASH = range(25)
WIRE = 5.5; ROPE = 20; rect = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
def both(k, f):
    for s in (1, -1):
        with k.push(sx=s): f(s)
def window(k, a, b, c, d, r, frame=.026, mat=RUBBER, deep=.022, glass=GLASS, flat=False, cols=(), inner=True, sash=None):
    """Frame round an opening, the glass in it, the reveal towards the inside."""
    if k.d > 1: k.skin(k.pane(a, b, c, d, r, 1), [], [q for q in k.B if a < q < b], [], DARKPANE, .004 if k.S(np.array([(a + b) / 2]), np.array([1.9]))[0][2] ** 2 < 25 else .035); return
    o = k.pane(a, b, c, d, r); i = k.pane(a, b, c, d, r, inset=frame); lip = k.pane(a, b, c, d, r, inset=-.007)
    if not k.d: k.strip(lip, k.pane(a, b, c, d, r, inset=.004), .001, .005, mat); k.strip(k.pane(a, b, c, d, r, inset=.004), i, .005, -deep * .55, mat)
    else: k.strip(lip, i, .002, -deep * .5, mat)
    if sash and not k.d: j = k.pane(a, b, c, d, r, inset=frame + sash[1]); k.strip(i, j, -deep * .5, -deep * .7, sash[0]); i = j
    k.skin(i, [], cols, [], glass, -deep, flat=flat)
    if inner and not k.d: k.strip(o, o, -.004, -.055, WALL, .4)
def bogie(k, zc, wb, r, first, old=False):
    """A truck: four wheels, frame, springs, brakes, motors. first: 0 front, 1 rear."""
    n = (22, 12, 7)[k.d]
    for i, q in enumerate((wb / 2, -wb / 2)):
        k.part = 1 + first * 2 + i
        def wheel(s):
            with k.push(x=.7175, y=r, z=zc + q, rz=-pi / 2):
                if k.d > 1: k.lathe([(r, -.06), (r, .06), (0, .06)], 7, STEEL, .3); return
                k.lathe([(.05, -.09), (r - .05, -.085), (r + .026, -.082), (r + .026, -.056), (r, -.046), (r - .006, .052), (r - .045, .056)], n, STEEL, .75); k.lathe([(r - .045, .056), (r - .06, .02), (.135, .012), (.115, .05)], n, IRON, .5); k.lathe([(.115, .05), (.075, .064), (.07, .12), (0, .13)], 10, IRON, .7)
        both(k, wheel)
        if not k.d: # holes in the disc: without them nobody sees the wheel turn
            for s in (1, -1):
                for h in range(6): a = h * pi / 3; k.box((s * .73 - .006, r + .185 * math.sin(a) - .034, zc + q + .185 * math.cos(a) - .034), (s * .73 + .012, r + .185 * math.sin(a) + .034, zc + q + .185 * math.cos(a) + .034), UNDER, tone=.1)
        if k.d < 2: k.tube([(-.66, r, zc + q), (.66, r, zc + q)], .06, 10, IRON)
    k.part = 5 + first
    if k.d > 1: both(k, lambda s: k.box((.78, .2, zc - wb * .72), (.9, .44, zc + wb * .72), IRON, tone=.5)); k.part = 0; return
    def side(s):
        x = .90
        if old: # arch bars, leaf spring
            for y0, y1 in ((r - .13, r - .19), (r + .12, r + .24)): p = [(x, y0, zc - wb * .66), (x, y0, zc - wb * .42), (x, y1, zc - .2), (x, y1, zc + .2), (x, y0, zc + wb * .42), (x, y0, zc + wb * .66)]; [k.bar(a, b, .07, .024, IRON, tone=.5) for a, b in zip(p, p[1:])]
            for q in (wb / 2, -wb / 2): k.box((x - .07, r - .13, zc + q - .1), (x + .05, r + .12, zc + q + .1), IRON, .015); k.box((x + .05, r - .07, zc + q - .07), (x + .07, r + .07, zc + q + .07), IRON, .012, tone=.7)
            for h in range(5 if not k.d else 1): k.box((x - .04, r - .02 + h * .026, zc - .34 + h * .055), (x + .035, r + .002 + h * .026, zc + .34 - h * .055), IRON, tone=.6)
            k.box((x - .05, r - .19, zc - .16), (x + .05, r + .24, zc - .12), IRON); k.box((x - .05, r - .19, zc + .12), (x + .05, r + .24, zc + .16), IRON)
        else:
            k.box((x - .05, r - .02, zc - wb * .5), (x + .04, r + .16, zc + wb * .5), IRON, .02, tone=.5)
            for q in (wb / 2, -wb / 2): k.box((x - .08, r - .11, zc + q - .12), (x + .05, r + .12, zc + q + .12), IRON, .02, tone=.6); k.tube([(x + .05, r, zc + q), (x + .075, r, zc + q)], .07, 12, IRON, tone=.8)
            k.box((x - .06, r + .08, zc - .28), (x + .06, r + .2, zc + .28), IRON, .02, tone=.4)
            if not k.d: [k.tube([(x, r + .17 + .02 * j, zc + q + .0) for j in range(6)], .075, 10, IRON, tone=.7) for q in (-.17, .17)]
        k.box((.66, .035, zc - .36), (.77, .12, zc + .36), IRON, .01, tone=.3); k.bar((.715, .12, zc - .2), (.78, .32, zc - .2), .03, .03, IRON); k.bar((.715, .12, zc + .2), (.78, .32, zc + .2), .03, .03, IRON)       # the magnet that grips the rail
        if not k.d: [k.box((.66, r - .1, zc + q), (.77, r + .13, zc + q + (.07 if q > 0 else -.07)), IRON, .01) for q in (wb / 2 - r - .09, -wb / 2 + r + .09)]
    both(k, side); k.box((-.86, r - .02, zc - .17), (.86, r + .16, zc + .17), IRON, .02); k.box((-.45, r - .14, zc + .24), (.45, r + .15, zc + wb / 2 - .1), UNDER, .03, tone=.6); k.box((-.45, r - .14, zc - wb / 2 + .1), (.45, r + .15, zc - .24), UNDER, .03, tone=.6); k.part = 0
def trolley(k, y0, z0, end, tail):
    """Base with springs, pole, shoe, and the rope down to the catcher at the tail. y0, z0: the pivot; end: z of the tip when it touches a wire at 5.5 m."""
    if k.d < 2: k.box((-.34, y0 - .2, z0 - .55), (.34, y0 - .17, z0 + .75), ROOF, tone=.4); [k.box((x - .03, y0 - .17, z0 - .35), (x + .03, y0 - .08, z0 + .6), IRON) for x in (-.13, .13)]
    k.part = 7; tip = np.array([0, WIRE - .07, end]); a = np.array([0, y0, z0]); v = tip - a; at = lambda t: tuple(a + v * t)
    if k.d > 1: k.tube([at(0), at(1)], [.04, .03], 6, IRON, tone=.5); k.part = 0; return
    k.tube([at(t) for t in (-.06, .0, .02, .3, .65, .985)], [.045, .045, .034, .031, .026, .02], 8, IRON, tone=.8)
    for x in (-.11, .11): k.tube([(x, y0 - .02, z0 + .55), (x, y0 + .06, z0 + .1), (x * .6, *(np.array(at(.05)) + [0, -.03, 0])[1:])], .028, 8, IRON, tone=.3)
    k.box((-.17, y0 - .06, z0 - .1), (.17, y0 + .05, z0 + .12), IRON, .015, tone=.5); u = unit(v)
    k.bar(at(.975), at(.995), .055, .05, IRON, tone=.6); k.bar(tuple(tip + [0, .02, -.11]), tuple(tip + [0, .035, .13]), .035, .05, STEEL, tone=.9)
    k.part = ROPE; p = np.array(at(.955)); q = np.array(tail); w = .0065 if not k.d else .008 # its upper end goes with the pole, its lower end stays (see the end of this file)
    for o, n in (((w, 0, 0), (0, 0, 1.)), ((0, 0, w), (1., 0, 0))):
        o = np.array(o); f = np.array([[p - o, p + o, q + o], [p - o, q + o, q - o]]); [k.add(g, np.broadcast_to(m, (2, 3, 3)), np.zeros((2, 3, 2)), RUBBER, .6) for g, m in ((f, n), (f[:, ::-1], tuple(-np.array(n))))]
    k.part = 0
def rope(k, tail):
    with k.push(x=tail[0], y=tail[1], z=tail[2] + .02, rx=-pi / 2): k.lathe([(.1, -.02), (.105, .03), (.1, .1), (.04, .125), (0, .127)], 14 if not k.d else 10, IRON, .55)
def seat(k, x0, x1, z, y, tall=.92, base=None, bars=True):
    """A bench for one or two that looks forward: cushion, bent back, frame of steel tube. z: where its back stands."""
    if k.d: k.box((x0, y + .26, z), (x1, y + .44, z + .45), SEAT, tone=.5, skip='-y'); k.box((x0, y + .4, z - .05), (x1, y + tall, z + .03), SEAT, tone=.6, skip='-y'); return
    m = 6; q = [(z + .02, .40), (z + .1, .44), (z + .3, .455), (z + .43, .44), (z + .465, .40), (z + .44, .345)]; k.sheet([[(x, y + h, zz) for zz, h in q] for x in np.linspace(x0, x1, 3)], SEAT, .5, flip=True)
    b = [(z + .055, .43), (z + .035, .58), (z - .005, .75), (z - .045, tall - .06), (z - .075, tall), (z - .1, tall - .03), (z - .085, .7), (z - .05, .5)]; k.sheet([[(x, y + h, zz) for zz, h in b] for x in np.linspace(x0, x1, 3)], SEAT, .62, flip=True)
    for x, s in ((x0, 1), (x1, -1)):
        for pts in (q, b): c = np.mean([(x, y + h, zz) for zz, h in pts], 0); f = [[c, (x, y + p[1], p[0]), (x, y + r[1], r[0])] for p, r in zip(pts, pts[1:] + pts[:1])]; f = [t if s * (np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))[0]) < 0 else t[::-1] for t in f]; k.add(f, np.broadcast_to((-s, 0., 0.), (len(f), 3, 3)), np.zeros((len(f), 3, 2)), SEAT, .55)
    k.box((x0 + .06, y, z + .1), (x1 - .06, y + .33, z + .36), DASH, .01, tone=.6, skip='-y')
    if bars: k.tube([(x, y + tall - .02 + .055 * math.sin(math.pi * min(1, abs(t))), z - .08) for t, x in ((0, x0 + .05), (.5, x0 + .08), (.5, x1 - .08), (0, x1 - .05))], .011, 6, BAR, cap=False)
def leaves(k, za, zb, top, first, low, sill, mat, wood=False):
    """A doorway on the right between za and zb (from front to back): four narrow leaves that turn about their posts."""
    n, g, w = 4, .004, (za - zb) / 4
    for i in range(4):
        k.part = first + i; a = za - w * i - g; b = za - w * (i + 1) + g; u0, u1 = k.at_z(a, False), k.at_z(b, False); u0, u1 = min(u0, u1), max(u0, u1); f = .045
        if k.d > 1: k.skin(rect(u0, u1, low, top), [], [], [], mat, -.03); k.skin(rect(u0 + .04, u1 - .04, sill, top - .1), [], [], [], DARKPANE, -.025); continue
        W = [(sill, top - .1)] + ([] if wood else [(low + .22, sill - .16)]); holes = [k.pane(u0 + f, u1 - f, c, d, .04 if not wood else .015, 3 if not k.d else 1) for c, d in W]; rows = [low + .3, sill - .08, 1.9]
        k.skin(rect(u0, u1, low, top), holes, [], rows, mat, -.026, tone=.5); k.skin(rect(u0, u1, low, top), holes, [], rows, mat, -.058, back=True, tone=.5)
        for (c, d), h in zip(W, holes):
            if not k.d: k.strip(h, k.pane(u0 + f, u1 - f, c, d, .04 if not wood else .015, 3, inset=.012), -.024, -.034, RUBBER)
            k.skin(h, [], [], [], GLASS, -.042)
        if not k.d:
            q = rect(u0, u1, low, top); k.strip(q[::-1], q[::-1], -.058, -.026, RUBBER, .5)
            zh = b + .035 if i % 2 == 0 else a - .035; x = -float(k.wide(1.4)); k.tube([(x + .075, 1.05, zh), (x + .10, 1.12, zh), (x + .10, 1.5, zh), (x + .075, 1.57, zh)], .011, 6, BAR, cap=False)
    k.part = 0
def steps(k, za, zb, floor, low, wide):
    """The well behind a door: two steps up to the floor."""
    x = -wide + .07; m = (floor - low) / 2; k.box((x, low - .03, zb), (x + .34, low, za), FLOOR, tone=.7); k.box((x + .28, low, zb), (x + .62, low + m, za), FLOOR, tone=.6); k.box((x + .56, low + m, zb), (x + .62, floor, za), FLOOR, tone=.6)
    for z in (za, zb): s = 1 if z == zb else -1; k.box((x, low, z - .015), (x + .62, floor, z + .015), WALL, tone=.3, skip='-z' if s > 0 else '+z'); k.box((x - .02, low - .05, z - s * .02), (x + .64, floor, z - s * .03), UNDER, tone=.3)
    if not k.d: [k.box((x + e - .03, y, zb), (x + e, y + .012, za), BAR, .003, tone=.9) for e, y in ((.31, low + m), (.62, floor))]
def interior(k, floor, wells, zf, zr, half):
    """Floor with holes for the wells, inner walls come from the skin."""
    zs = sorted({zr, zf, *[z for w in wells for z in w]});
    for a, b in zip(zs, zs[1:]): inside = any(w[1] - .001 <= a and b <= w[0] + .001 for w in wells); k.box((-(half - .07) if not inside else -(half - .69), floor - .05, a), (half - .07, floor, b), FLOOR, tone=.5, seg=1 if k.d else max(1, round((b - a) / 1.2)))
def stream(d):
    f, r = nose(1.27, 1.86, 2.9, 1.9), nose(1.27, 1.56, 2.55, 2.0)
    zf0, zr0, half = 5.2, -5.5, 1.27
    wide = curve([(.3, 1.215), (.55, 1.25), (.95, 1.27), (1.6, 1.27), (2.0, 1.258), (2.4, 1.225), (2.66, 1.17)]); front = curve([(.3, 6.86), (.55, 6.98), (.8, 7.04), (1.15, 7.06), (1.5, 7.0), (1.66, 6.94), (2.36, 6.62), (2.5, 6.555), (2.66, 6.47)]); rear = curve([(.3, -6.9), (.6, -7.0), (1.1, -7.06), (1.55, -7.02), (2.3, -6.84), (2.66, -6.68)])
    k = Shell(d, f, r, zf0, zr0, wide, front, rear, 2.66, .44, (1.35, 1.45), .38, crown=.62, top=80, seam=.55); floor = .84 # the skin closes in the post behind the last window
    B = k.B = k.bends((.13, .3, .62)[d], (1.2, 3.2, 9)[d]); rows = [(.55, .8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.1, 2.36, 2.5), (.8, 1.2, 1.6, 2.1, 2.45), (1.55, 2.35)][d]
    # ---- openings: (u0, u1, bottom, top, corner)
    L = lambda z: k.at_z(z, True); Rr = lambda z: k.at_z(z, False); low, sill, top = .38, 1.60, 2.32
    lw = [(L(4.42 - .78 * i - .705), L(4.42 - .78 * i)) for i in range(12)]; rw = [(Rr(3.96 - .76 * i), Rr(3.96 - .76 * i - .685)) for i in range(4)] + [(Rr(-.68 - .752 * i), Rr(-.68 - .752 * i - .68)) for i in range(5)] + [(Rr(-4.44), Rr(-4.94))]
    ws, up = k.at_x(.045), k.at_x(.80); uc = k.uf; ends = [(k.at_x(-.045), k.at_x(-.815)), (k.at_x(.815), k.at_x(.045))]; corner = [(L(5.42), k.at_x(.885)), (k.at_x(-.885), Rr(5.42))]; driver = [(L(4.50), L(5.35))]
    mirror = lambda q: (2 * k.ur - q[1], 2 * k.ur - q[0]); t = (Rr(-6.02), k.at_x(-.565, False)); tail = [(k.at_x(-.50, False), k.at_x(.50, False)), t, mirror(t)]; quarter = [(Rr(-5.03), Rr(-5.93)), mirror((Rr(-5.03), Rr(-5.93)))]; A, Zb = (5.36, 4.06), (.76, -.60)
    main = [(a, b, sill, top, .075) for a, b in lw + rw] + [(a, b, sill, top, .075) for a, b in driver + quarter]; stand = [(a + .012, b - .012, 2.385, 2.555, .085) for a, b in lw + rw + driver]; screen = [(min(a, b), max(a, b), 1.62, 2.40, .07) for a, b in ends]; sides = [(min(a, b), max(a, b), 1.60, 2.36, .08) for a, b in corner]; back = [(min(a, b), max(a, b), 1.56, 2.28, .09) for a, b in tail]
    doors = [rect(Rr(z[0]), Rr(z[1]), low - .1, 2.34) for z in (A, Zb)]; arch = [k.pane(a, b, low - .2, .80, .16, (5, 2, 1)[d]) for z in (3.47, -3.47) for a, b in ((L(z - 1.13), L(z + 1.13)), (Rr(z + 1.13), Rr(z - 1.13)))]
    cut = [k.pane(*q) for q in main + stand + screen + sides + back]
    k.skin(rect(0, k.U, low, 2.66), (cut if d < 2 else []) + doors + arch, B, rows, BODY)
    if d < 2: k.skin(rect(0, k.U, floor, 2.66), cut + [rect(Rr(z[0]), Rr(z[1]), 0, 2.34) for z in (A, Zb)], [b for i, b in enumerate(B) if i % (2 if d else 1) == 0], (1.2, 1.6, 2.35) if d else (1.0, 1.3, 1.58, 1.9, 2.35), WALL, -.055, back=True)
    near = lambda q: [b for b in B if q[0] < b < q[1]] if not d else []
    for q in main: window(k, *q, cols=near(q), sash=(CHROME, .012))
    if d < 2: [window(k, *q, frame=.02, cols=near(q)) for q in stand]
    for q in screen: window(k, *q, frame=.028, flat=True, cols=[b for b in B if q[0] < b < q[1]])
    for q in sides + back: window(k, *q, frame=.028, cols=[b for b in B if q[0] < b < q[1]])
    # ---- roof
    V = [2.66 + t for t in [(0, .06, .14, .24, .36, .5, .66, .83, 1), (0, .15, .36, .66, 1), (0, .45, 1)][d]]; U = np.array(B); G = np.array([[k.S(u, v) for v in V] for u in U]); k.sheet(G, ROOF, .5, flip=True)
    n = len(U); c = G[:, -1]; mid = np.array([[0, c[:, 1].max() + .015, z] for z in c[:, 2]]); tr = np.stack([mid, c], 1); k.sheet(tr, ROOF, .5)
    if d < 2: H = np.array([[k.S(u, v, -.05) for v in V[::2] + ([V[-1]] if (len(V) - 1) % 2 else [])] for u in U]); k.sheet(H, CEIL, .5); c2 = H[:, -1]; k.sheet(np.stack([np.array([[0, c2[:, 1].max(), z] for z in c2[:, 2]]), c2], 1), CEIL, .5, flip=True)
    # the hood for air along the roof
    z = np.linspace(-4.7, 4.4, (15, 7, 3)[d]); h = lambda q: .15 * math.sqrt(max(0., 1 - max(0, (abs(q + .15) - 3.75) / .82) ** 2)); g = np.linspace(-1, 1, (9, 5, 3)[d]); k.sheet([[(.44 * math.sin(a * pi / 2) * (1 if h(q) > .05 else .8), 3.075 + h(q) * max(0, math.cos(a * pi / 2)) ** .5, q) for a in g] for q in z], ROOF, .5)
    if not d:
        for s in (1, -1): [k.box((s * .62 - .09, 3.045, -4.2 + i * 1.72), (s * .62 + .09, 3.075, -4.2 + i * 1.72 + 1.6), ROOF, .006, tone=.15) for i in range(5)]
        for i in range(10): both(k, lambda s, i=i: k.box((.418, 3.105, 3.3 - i * .72), (.448, 3.155, 3.3 - i * .72 + .42), VENT, tone=.2))
    trolley(k, 3.42, -.9, -6.35, (0, 1.38, -7.16));
    if d < 2: rope(k, (0, 1.36, -7.05))
    # ---- mouldings: belt, drip rail, sill of the skirt
    dr = [Rr(z) for z in (A[0], A[1], Zb[0], Zb[1])]; runs = [(0, dr[0]), (dr[1], dr[2]), (dr[3], k.U)]
    if d < 2:
        for a, b in runs: k.sweep(a, b, 0, [(.001, 1.548), (.013, 1.542), (.013, 1.522), (.001, 1.514)], TRIM)
        k.sweep(0, k.U, 0, [(.001, 2.632), (.024, 2.636), (.026, 2.628), (.001, 2.612)], TRIM)
        if not d: [k.sweep(a, b, 0, [(.001, low + .035), (.010, low + .03), (.010, low + .004), (-.012, low - .004)], TRIM) for a, b in ((k.at_x(.99), k.at_x(-.99)), (k.at_x(-.95, False), k.at_x(.95, False)))]
    # ---- bumpers
    for a, b in ((k.at_x(1.0), k.at_x(-1.0)), (k.at_x(-1.0, False), k.at_x(1.0, False))): k.sweep(a, b, (26, 10, 5)[d], [(0, .785), (.055, .775), (.082, .75), (.084, .72), (.07, .705), (.084, .69), (.084, .66), (.07, .645), (.08, .63), (.05, .605), (0, .6)] if not d else [(0, .785), (.08, .75), (.08, .63), (0, .6)], BUMPER, ends=True)
    for z in (1, -1): k.box((-.09, .44, z * 6.93 - .1), (.09, .54, z * 6.93 + .1), IRON, .01) if d < 2 else None
    # ---- the face
    def at(u, v, out=0.): p = k.S(np.array([u]), np.array([v]), out)[0]; n = k.normal(np.array([u]), np.array([v]))[0]; return p, n
    def disc(u, v, prof, m, mat, tone=.5, out=0., upright=False):
        p, n = at(u, v, out); pitch = 0 if upright else math.asin(n[1])
        with k.push(x=p[0], y=p[1], z=p[2], ry=math.atan2(n[0], n[2]), rx=pi / 2 - pitch): k.lathe(prof, m, mat, tone)
    if d < 2:
        disc(k.uf, 1.13, [(.185, -.05), (.188, .012), (.17, .034), (.145, .044), (.128, .036), (.122, .02)], 30 if not d else 14, CHROME, .8, upright=True); disc(k.uf, 1.13, [(.124, .018), (.09, .04), (.045, .052), (0, .055)], 26 if not d else 12, LENS, .5, upright=True)
        for s in (1, -1):
            disc(k.at_x(.83 * s), 1.13, [(.058, 0), (.056, .014), (.044, .02)], 16, CHROME, .7); disc(k.at_x(.83 * s), 1.13, [(.046, .016), (.03, .03), (0, .036)], 14, AMBER, .5)
            disc(k.at_x(.80 * s, False), 1.12, [(.075, 0), (.072, .014), (.06, .02)], 16, CHROME, .7); disc(k.at_x(.80 * s, False), 1.12, [(.062, .016), (.04, .032), (0, .038)], 14, RED, .5); disc(k.at_x(.80 * s, False), .94, [(.05, 0), (.045, .012), (.034, .022), (0, .026)], 12, AMBER, .5)
            disc(k.at_x(.52 * s), 2.62, [(.03, 0), (.03, .02), (.018, .032), (0, .036)], 10, AMBER, .5)
            if not d: # chrome lines that sweep back from the lamp, wipers, mirror
                for j, (x0, x1) in enumerate(((.235, .70), (.25, .64), (.235, .58))): a, b = k.at_x(x1 * s), k.at_x(x0 * s); y = 1.185 - j * .055; k.sweep(min(a, b), max(a, b), 9, [(.001, y + .011), (.010, y + .006), (.010, y - .006), (.001, y - .011)], CHROME, .8)
                a, _ = at(k.at_x(.42 * s), 1.60, .02); b, _ = at(k.at_x(.30 * s), 2.08, .012); c1, _ = at(k.at_x(.27 * s), 1.86, .008); c2, _ = at(k.at_x(.345 * s), 2.26, .008); k.tube([a, b], .008, 5, RUBBER); k.tube([c1, c2], .008, 5, RUBBER); disc(k.at_x(.42 * s), 1.59, [(.022, 0), (.02, .025), (0, .03)], 8, RUBBER)
            p, n = at(k.at_x(1.02 * s), 2.02, 0); e = p + np.array([.23 * s, .02, .20]); k.tube([p, (p + e) / 2 + [0, .06, 0], e], .010, 6, RUBBER)
            with k.push(x=e[0], y=e[1], z=e[2], ry=.12 * s): k.box((-.075, -.15, -.02), (.075, .13, .03), RUBBER, .02); k.box((-.062, -.135, -.026), (.062, .115, -.0205), CHROME, tone=1)
    # the roll with the name of a street over the windscreen, and a small one beside the front door
    a, b = k.at_x(.50), k.at_x(-.50); hood = [(.0, 2.70), (.07, 2.665), (.078, 2.64), (.052, 2.462), (.0, 2.43)]
    k.sweep(a - .03, b + .03, (8, 4, 1)[d], hood, TRIM, ends=True); m = (8, 4, 1)[d]; us = np.linspace(a + .01, b - .01, m + 1); G = np.array([[k.S(u, v, o + .006) for v, o in ((2.482, .055), (2.63, .076))] for u in us]); k.sheet(G, SIGN, .5, flip=True, uv=[[(1 - i / m, 1.), (1 - i / m, 0.)] for i in range(m + 1)])
    if d < 2:
        q = corner[1]; a, b = min(q) + .06, max(q) - .06; us = np.linspace(a, b, 5); k.sheet([[k.S(u, v, -.05) for v in (2.14, 2.3)] for u in us], SIGN, .5, flip=True, uv=[[(1 - i / 4, 1.), (1 - i / 4, 0.)] for i in range(5)]); k.sheet([[k.S(u, v, -.052) for v in (2.12, 2.32)] for u in us], DASH, .5)
    # ---- doors, steps, floor
    for z, i in ((A, 8), (Zb, 12)): leaves(k, z[0], z[1], 2.33, i, low + .03, 1.36, BODY)
    k.box((-.95, .34, -5.6), (.95, .62, -4.75), UNDER, tone=.3); k.box((-.95, .3, -2.2), (.95, .74, 2.2), UNDER, tone=.35, skip='+y'); k.box((-1.1, .70, -5.4), (1.1, .78, 5.1), UNDER, tone=.2)
    if d < 2:
        for z in (A, Zb): steps(k, z[0], z[1], floor, low + .04, 1.25)
        interior(k, floor, [A, Zb], 5.36, -5.6, 1.27); k.box((-.98, floor - .05, 5.36), (.98, floor, 6.2), FLOOR); k.box((-.98, floor - .05, -6.3), (.98, floor, -5.6), FLOOR); both(k, lambda s: k.box((.85, .2, -1.9), (1.0, .55, -.9), UNDER, .02, tone=.5))
        for i in range(11): seat(k, .30, 1.17, 3.48 - .78 * i, floor)
        for i in range(3): seat(k, -1.17, -.62, 3.02 - .76 * i, floor)
        for i in range(5): seat(k, -1.17, -.42, -1.45 - .752 * i, floor)
        k.box((-1.0, floor, -6.1), (1.0, floor + .42, -5.62), SEAT, .04 if not d else 0, tone=.5); k.box((-1.0, floor + .42, -6.18), (1.0, floor + .9, -6.02), SEAT, .04 if not d else 0, tone=.6)
        # where the driver works
        k.box((-.72, floor, 6.05), (.98, 1.42, 6.42), DASH, .03 if not d else 0, tone=.5); k.box((-.70, 1.42, 6.12), (.94, 1.50, 6.62), DASH, .02 if not d else 0, tone=.8); k.box((.36, floor + .42, 5.02), (.84, floor + .52, 5.46), SEAT, .03 if not d else 0, tone=.3); k.box((.38, floor + .5, 4.94), (.82, floor + .98, 5.03), SEAT, .03 if not d else 0, tone=.3); k.tube([(.6, floor, 5.24), (.6, floor + .42, 5.24)], .05, 8, IRON)
        k.box((.18, floor, 4.42), (1.18, 1.95, 4.45), WALL, tone=.3); k.box((-.42, floor, 5.0), (-.18, 1.78, 5.24), DASH, .03 if not d else 0, tone=.9)
        for x, z in ((-.40, 3.9), (.24, 4.42), (.28, 2.6), (-.55, 2.2), (.28, .26), (-.55, .92), (-.55, -.74), (.28, -2.08), (-.38, -2.3), (.28, -4.4), (-.38, -4.5), (-.55, .1)): k.tube([(x, floor, z), (x, 2.93, z)], .017, 8, BAR)
        for x in (-.52, .5): k.tube([(x, 2.62, 4.3), (x, 2.62, -5.4)], .015, 7, BAR)
        for i in range(12):
            for x in (-.80, .80):
                with k.push(x=x, y=2.815, z=4.05 - .78 * i, rz=.62 if x > 0 else -.62): k.lathe([(0, -.05), (.05, -.044), (.082, -.02), (.09, .0)], 12 if not d else 8, LAMP, .5)
        if not d:
            k.tube([(.38, 1.5, 6.3), (.36, 1.62, 6.2)], .012, 6, BAR); k.box((-.25, 1.5, 6.25), (-.05, 1.58, 6.45), DASH, .01, tone=1.)
    bogie(k, 3.47, 1.905, .33, 0); bogie(k, -3.47, 1.905, .33, 1); return k, dict(name='stream', half=7.12, wide=1.27, truck=3.47, base=1.905, r=.33, pole=[3.42, -.9, -6.35], hinges=hinges(A, Zb), high=3.25)
def hinges(*ways):
    """Post and sense of the eight leaves: the first and third of a doorway hang on their front edge, the others on their rear one."""
    return [[round(z, 4), s] for za, zb in ways for w in [(za - zb) / 4] for z, s in ((za, -1), (za - 2 * w, 1), (za - 2 * w, -1), (zb, 1))]
def arch(d):
    """The older one: straight sides, an end of three flat faces, a round roof from end to end, wooden sashes."""
    half = 1.18; f = rounded([(1.18, 0), (.90, 1.32), (.50, 1.50), (0, 1.50)], (.26, .14, .12), (6, 4, 2)[d]); f = f[np.r_[True, np.hypot(*np.diff(f, axis=0).T) > 1e-5]]; zf0, zr0 = 5.42, -5.42
    wide = curve([(.45, 1.15), (.8, 1.175), (1.2, 1.18), (2.3, 1.18), (2.72, 1.17)]); front = curve([(.45, 6.82), (.62, 6.89), (.95, 6.92), (1.6, 6.92), (2.72, 6.86)]); rear = lambda y: -front(y)
    k = Shell(d, f, f, zf0, zr0, wide, front, rear, 2.72, .52, (.95, .95), .52, crown=.95, top=82); floor, low, sill, top = .90, .50, 1.64, 2.42; L = lambda z: k.at_z(z, True); Rr = lambda z: k.at_z(z, False)
    B = k.B = k.bends(0, (1.2, 3.2, 9)[d]); rows = [(.62, .8, 1.05, 1.35, 1.6, 2.0, 2.45, 2.6), (.9, 1.6, 2.45), (1.6,)][d]; A, Zb = (5.30, 4.10), (.66, -.66); body = .66
    lw = [(L(5.22 - .872 * i - .75), L(5.22 - .872 * i)) for i in range(12)]; rw = [(Rr(3.98 - .815 * i), Rr(3.98 - .815 * i - .70)) for i in range(4)] + [(Rr(-.80 - .868 * i), Rr(-.80 - .868 * i - .75)) for i in range(5)]
    ends = []
    for front_, ss in ((True, 1), (False, -1)):
        x = lambda q: k.at_x(q, front_); ends += [sorted((x(.44), x(-.44))), sorted((x(.55), x(.86))), sorted((x(-.55), x(-.86)))]
    quarter = [sorted((L(5.55), k.at_x(.955))), sorted((Rr(5.55), k.at_x(-.955)))]; mid = (k.uf + k.ur) / 2; quarter += [sorted((Rr(-5.30), k.at_x(-.955, False)))]; quarter += [sorted((2 * k.ur - quarter[2][0], 2 * k.ur - quarter[2][1]))]; quarter[3] = [quarter[3][0], min(quarter[3][1], k.U - .02)]
    main = [(a, b, sill, top, .02) for a, b in lw + rw + [q for q in quarter if q[1] - q[0] > .25]] + [(a, b, sill, top, .02) for a, b in ends]; cut = [k.pane(*q) for q in main]; doors = [rect(Rr(z[0]), Rr(z[1]), low - .2, 2.46) for z in (A, Zb)]
    k.skin(rect(0, k.U, low, 2.72), (cut if d < 2 else []) + doors, B, rows, BODY)
    if d < 2: k.skin(rect(0, k.U, floor, 2.72), cut + [rect(Rr(z[0]), Rr(z[1]), 0, 2.46) for z in (A, Zb)], B if not d else B[::2], (1.25, 1.6, 2.45), WOOD, -.05, back=True)
    for q in main: window(k, *q, frame=.016, mat=SASH, cols=[b for b in B if q[0] < b < q[1]] if d < 2 else (), sash=(SASH, .04), deep=.03)
    V = [2.72 + t for t in [(0, .08, .18, .3, .44, .6, .8, 1), (0, .2, .5, 1), (0, .5, 1)][d]]; U = np.array(k.bends(0, (1.6, 4, 9)[d])); G = np.array([[k.S(u, v) for v in V] for u in U]); k.sheet(G, ROOF, .5, flip=True); c = G[:, -1]; k.sheet(np.stack([np.array([[0, c[:, 1].max() + .008, z] for z in c[:, 2]]), c], 1), ROOF, .5)
    if d < 2: H = np.array([[k.S(u, v, -.05) for v in V] for u in U]); k.sheet(H, CEIL, .5); c2 = H[:, -1]; k.sheet(np.stack([np.array([[0, c2[:, 1].max(), z] for z in c2[:, 2]]), c2], 1), CEIL, .5, flip=True)
    # the low roof on the roof, with its slits for air, and boards to walk on
    z1 = 4.6; g = np.linspace(-1, 1, (7, 5, 3)[d]); zz = np.linspace(-z1, z1, (9, 5, 2)[d]); k.sheet([[(.40 * a, 3.385 - .05 * a * a, z) for a in g] for z in zz], ROOF, .5)
    both(k, lambda s: k.sheet([[(.36, 3.335, z), (.36, 3.19, z)] for z in (-z1 + .05, z1 - .05)], ROOF, .4)); [k.box((-.36, 3.2, z - .02 if z > 0 else z), (.36, 3.34, z if z > 0 else z + .02), ROOF, tone=.4) for z in (z1 - .05, -z1 + .05)]
    if not d: [both(k, lambda s, i=i: k.box((.355, 3.245, -4.35 + i * .8), (.366, 3.315, -4.35 + i * .8 + .6), VENT, tone=.2)) for i in range(11)]; [k.box((s * .62 - .09, 3.17, -4.2 + i * 1.72), (s * .62 + .09, 3.2, -4.2 + i * 1.72 + 1.6), ROOF, .006, tone=.15) for s in (1, -1) for i in range(5)]
    trolley(k, 3.62, -.7, -6.3, (0, 1.25, -7.05))
    if d < 2: rope(k, (0, 1.23, -6.94))
    dr = [Rr(z) for z in (A[0], A[1], Zb[0], Zb[1])]; runs = [(0, dr[0]), (dr[1], dr[2]), (dr[3], k.U)]
    if d < 2:
        for a, b in runs:
            k.sweep(a, b, 0, [(.001, 1.625), (.022, 1.618), (.024, 1.585), (.001, 1.572)], TRIM); k.sweep(a, b, 0, [(.001, .74), (.012, .735), (.012, .69), (.001, .685)], TRIM)
            if not d: k.sweep(a, b, 0, [(.001, 1.03), (.006, 1.026), (.006, 1.004), (.001, 1.0)], BODY)
        k.sweep(0, k.U, 0, [(.0, 2.75), (.035, 2.735), (.035, 2.69), (.0, 2.675)], TRIM); k.sweep(0, k.U, 0, [(.001, 2.475), (.012, 2.47), (.012, 2.45), (.001, 2.445)], TRIM)
        if not d: # posts between the windows run down as flat battens
            for a, b in lw + rw: k.sweep(a - .075, a - .035, 1, [(.001, 1.57), (.007, 1.565), (.007, .75), (.001, .745)], BODY)
    for a, b in ((k.at_x(.86), k.at_x(-.86)), (k.at_x(-.86, False), k.at_x(.86, False))): k.sweep(a, b, 0, [(-.02, .70), (.09, .69), (.1, .66), (.1, .60), (.09, .57), (-.02, .56)], BUMPER, tone=.3, ends=True)
    def at(u, v, out=0.): return k.S(np.array([u]), np.array([v]), out)[0], k.normal(np.array([u]), np.array([v]))[0]
    def disc(u, v, prof, m, mat, tone=.5, out=0.):
        p, n = at(u, v, out)
        with k.push(x=p[0], y=p[1], z=p[2], ry=math.atan2(n[0], n[2]), rx=pi / 2): k.lathe(prof, m, mat, tone)
    if d < 2:
        disc(k.uf, 1.24, [(.10, 0), (.15, .05), (.165, .13), (.17, .16), (.155, .172), (.145, .16)], 28 if not d else 14, CHROME, .8); disc(k.uf, 1.24, [(.147, .15), (.10, .172), (.05, .183), (0, .186)], 24 if not d else 12, LENS, .5)
        for s in (1, -1): disc(k.at_x(.74 * s), .98, [(.05, 0), (.05, .03), (.04, .045)], 14, CHROME, .5); disc(k.at_x(.74 * s), .98, [(.042, .035), (.025, .052), (0, .056)], 12, AMBER); disc(k.at_x(.70 * s, False), 1.02, [(.065, 0), (.065, .03), (.052, .045)], 14, IRON, .5); disc(k.at_x(.70 * s, False), 1.02, [(.054, .035), (.03, .055), (0, .06)], 12, RED)
        if not d:
            for s in (1, -1): p, _ = at(k.at_x(.78 * s), 1.95); e = p + np.array([.34 * s, .05, .14]); k.tube([p, e], .010, 6, IRON); k.push(x=e[0], y=e[1], z=e[2]); k.box((-.07, -.14, -.02), (.07, .12, .02), IRON, .02); k.box((-.058, -.125, -.026), (.058, .105, -.0205), CHROME, tone=1); k.m.pop()
            a, _ = at(k.at_x(.06), 2.40, .02); b, _ = at(k.at_x(.16), 1.86, .02); k.tube([a, b], .009, 5, RUBBER)
            for s in (1, -1): p, _ = at(k.at_x(1.0 * s), 1.35, .06); k.tube([p + [0, -.45, 0], p + [0, .35, 0]], .014, 7, BAR)
        for z in (1, -1): # guard that sweeps the track
            k.box((-.85, .13, z * 6.35 - .02), (.85, .20, z * 6.35 + .02), WOOD, .01, tone=.4); k.box((-.85, .25, z * 6.4 - .02), (.85, .32, z * 6.4 + .02), WOOD, .01, tone=.6); [k.box((x - .02, .12, z * 6.37 - .03), (x + .02, .56, z * 6.37 + .03), IRON) for x in (-.7, 0, .7)]
    a, b = k.at_x(.50), k.at_x(-.50); k.sweep(a - .03, b + .03, (4, 2, 1)[d], [(.0, 2.80), (.085, 2.78), (.10, 2.75), (.10, 2.565), (.0, 2.55)], TRIM, ends=True); m = (4, 2, 1)[d]; us = np.linspace(a + .02, b - .02, m + 1); k.sheet([[k.S(u, v, .106) for v in (2.585, 2.72)] for u in us], SIGN, .5, flip=True, uv=[[(1 - i / m, 1.), (1 - i / m, 0.)] for i in range(m + 1)])
    for z, i in ((A, 8), (Zb, 12)): leaves(k, z[0], z[1], 2.45, i, low + .03, 1.42, BODY, True)
    k.box((-1.05, .56, -5.4), (1.05, .8, 5.4), UNDER, tone=.25, skip='+y'); both(k, lambda s: (k.box((.55, .26, -1.6), (1.05, .6, -.1), UNDER, .02, tone=.5), k.box((.6, .3, .9), (1.02, .6, 1.8), UNDER, .02, tone=.6)))
    if d < 2:
        for z in (A, Zb): steps(k, z[0], z[1], floor, low + .04, 1.16)
        interior(k, floor, [A, Zb], 5.4, -5.4, 1.18); [k.box((-.84, floor - .05, min(z, z * 1.22)), (.84, floor, max(z, z * 1.22)), FLOOR) for z in (5.4, -5.4)]
        def bench(x, face, za, zb): # slats along the wall
            for i in range(5 if not d else 1): w = .085 if not d else .44; a = x + face * (.02 + i * .09); k.box((min(a, a + face * w), floor + .40, zb), (max(a, a + face * w), floor + .425, za), WOOD, .006 if not d else 0, tone=.4 + .07 * i, grain='z')
            for i in range(4 if not d else 1): k.box((min(x, x + face * .03), floor + .47 + i * .1, zb), (max(x, x + face * .03), floor + (.55 + i * .1 if not d else .88), za), WOOD, .006 if not d else 0, tone=.5 + .06 * i, grain='z')
            k.box((min(x + face * .30, x + face * .32), floor, zb), (max(x + face * .30, x + face * .32), floor + .40, za), WOOD, tone=.2)
            for z in (za, zb): k.box((min(x, x + face * .46), floor + .3, z - .02), (max(x, x + face * .46), floor + .62, z + .02), WOOD, .01 if not d else 0, tone=.3)
        bench(1.11, -1, 3.9, -5.3); bench(-1.11, 1, 3.95, .85); bench(-1.11, 1, -.85, -5.3); k.box((.14, floor, 4.5), (1.08, 1.95, 4.53), WOOD, tone=.3); k.box((-.3, floor, 6.3), (.72, 1.45, 6.62), DASH, .02 if not d else 0, tone=.5); k.tube([(.15, floor, 6.05), (.15, 1.35, 6.05)], .05, 8, IRON); k.box((.38, floor + .5, 5.4), (.72, floor + .56, 5.74), WOOD, .01 if not d else 0); k.tube([(.55, floor, 5.57), (.55, floor + .5, 5.57)], .03, 8, IRON); k.box((.05, 1.35, 5.96), (.25, 1.45, 6.14), IRON, .02 if not d else 0, tone=.8)
        for x, z in ((-.45, 3.9), (-.45, .85), (-.45, -.85), (.45, 1.2), (.45, -1.6), (-.45, -3.2), (.45, -4.2), (.1, 4.5)): k.tube([(x, floor, z), (x, 3.12, z)], .018, 8, BAR)
        for x in (-.52, .52): k.tube([(x, 2.72, 4.0), (x, 2.72, -5.6)], .015, 7, BAR); [k.box((x - .008, 2.52, z - .012), (x + .008, 2.72, z + .012), WOOD, tone=.1) for z in np.arange(-5.2, 3.8, .62)] if not d else None
        for i in range(6):
            with k.push(y=3.06, z=4.0 - 1.72 * i): k.lathe([(0, -.17), (.05, -.16), (.085, -.12), (.09, -.08), (.07, -.04), (.045, -.02)], 14 if not d else 8, LAMP, .5); k.lathe([(.06, -.03), (.065, .0), (.03, .02), (.03, .12)], 10, BAR, .4)
    bogie(k, 3.35, 1.63, .34, 0, True); bogie(k, -3.35, 1.63, .34, 1, True); return k, dict(name='arch', half=6.98, wide=1.18, truck=3.35, base=1.63, r=.34, pole=[3.62, -.7, -6.3], hinges=hinges(A, Zb), high=3.4)
def look(m, name):
    """Quick pictures out of Blender, colours by material -> shots/streetcar/m-*.png"""
    import bpy
    C = {BODY: (.75, .72, .55), ROOF: (.45, .47, .48), TRIM: (.6, .1, .08), CHROME: (.85, .85, .88), RUBBER: (.03, .03, .03), IRON: (.13, .12, .12), STEEL: (.6, .58, .55), GLASS: (.35, .5, .6), LENS: (1, 1, .9), AMBER: (1, .5, .05), RED: (.8, .02, .02), SIGN: (.9, .9, .3), UNDER: (.05, .05, .05), VENT: (.1, .1, .1), BUMPER: (.8, .8, .82), DARKPANE: (.1, .15, .2), WALL: (.55, .65, .55), CEIL: (.85, .85, .78), FLOOR: (.25, .2, .18), SEAT: (.1, .3, .15), BAR: (.8, .8, .8), LAMP: (1, .95, .7), DASH: (.2, .25, .22), WOOD: (.5, .28, .1), SASH: (.35, .15, .05)}
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; T = m['idx'].reshape(-1, 3); glass = m['mat'][T[:, 0]] == GLASS; back = lambda P: np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
    T = T[~glass]; me = bpy.data.meshes.new('m'); me.from_pydata(back(m['P']).tolist(), [], T.tolist()); me.update(); col = np.array([C[int(q)] for q in m['mat']]) * (.25 + .75 * m['ao'][:, None]); at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[col, np.ones(len(col))].ravel()); o = bpy.data.objects.new('m', me); sc.collection.objects.link(o); me.color_attributes.active_color = at
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX'; sh.show_cavity = False; sh.show_backface_culling = True; sc.render.resolution_x, sc.render.resolution_y = 1400, 760; sc.view_settings.view_transform = 'Standard'; sc.world = bpy.data.worlds.new('w'); sc.world.color = (.5, .55, .6)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
    for i, (e, t, lens) in enumerate((((-7, 2.0, 12.5), (0, 1.5, 3), 32), ((-13.5, 1.8, 0), (0, 1.7, 0), 32), ((9, 3.6, -13), (0, 1.5, -2), 34), ((13.5, 1.8, 0), (0, 1.7, 0), 32), ((-1.5, 1.7, 11.5), (0, 1.6, 6), 40), ((-3.2, 1.7, -9.6), (0, 1.6, -6), 26), ((.0, 2.3, -5.2), (0, 1.7, 3), 17), ((-4, 1.6, 4.6), (0, 1.5, 4.2), 24), ((-4, 5.4, 9), (0, 3, 4.6), 30), ((3.5, 5.2, -9.5), (0, 3, -4.8), 30))):
        e, t = (Vector((x, -z, y)) for x, y, z in (e, t)); cam.location = e; cam.data.lens = lens; cam.data.clip_start = .05; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = os.path.join(ROOT, 'shots', 'streetcar', f'm-{name}-{i}.png'); bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    t0 = time.time(); arr = {q: [] for q in ('pos', 'nrm', 'uv', 'mat', 'idx')}; cars = []; nv = ni = 0
    for f in (stream, arch):
        lods = []
        for d in range(3):
            # shade: light gets into every corner of a room, and what turns must not carry its shadow round
            k, info = f(d); m = k.finish([GLASS], rays=12 if QUICK else 64, reach=1.6, plain=(VENT, LAMP, LENS)); m['ao'] = np.where(np.isin(m['mat'], (BODY, TRIM)), .35 + .65 * m['ao'], np.where(m['mat'] >= WALL, .12 + .88 * np.sqrt(m['ao']), np.where((m['base'] > 0) & (m['base'] < 5), .4, m['ao']))); m['base'] = np.where(m['base'] == ROPE, np.where(m['P'][:, 1] > 3, 7, 0), m['base']); v = len(m['P']); assert v < 65536, v
            arr['pos'].append(np.round(m['P'] * 4000).astype(np.int16)); arr['nrm'].append(np.concatenate([np.round(m['N'] * 127), np.zeros((v, 1))], 1).astype(np.int8)); arr['uv'].append(np.round(np.clip(m['U'], 0, 1) * (m['mat'] == SIGN)[:, None] * 32767).astype(np.int16)); arr['mat'].append(np.stack([m['mat'], np.clip(m['ao'], 0, 1) * 255, np.clip(m['tone'], 0, 1) * 255, m['base']], 1).round().astype(np.uint8)); arr['idx'].append(m['idx'].astype(np.uint16))
            lods.append([nv, v, ni, m['hard'], len(m['idx']) - m['hard']]); nv += v; ni += len(m['idx']); print(f"{info['name']} lod {d}: {len(m['idx']) // 3} triangles ({(len(m['idx']) - m['hard']) // 3} of glass), {v} corners, {time.time() - t0:.0f} s", flush=True)
            if 'look' in sys.argv and (d == 0 or 'all' in sys.argv): look(m, f"{info['name']}{d}")
            if d == 0: print('   box', m['P'].min(0).round(2), m['P'].max(0).round(2)); c = np.bincount(m['mat'][m['idx'][::3]], minlength=25); print('   by material', {i: int(n) for i, n in enumerate(c) if n})
        cars.append(dict(info, lods=lods))
    size = pack(os.path.join(ROOT, 'public', 'streetcar', 'cars.bin'), dict(cars=cars), {q: np.concatenate(a).ravel() for q, a in arr.items()}); print('cars.bin', size // 1024, 'KB')
