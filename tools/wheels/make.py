"""The machines: town bicycle, road bicycle, electric bicycle with a rack, stand-up scooter. Own design after ordinary sizes, no badges. Every contact point is the one people hold on to (docs/additions.md):
saddle (0, .97, 0), hands (+-.24, 1.06, .56), pedal axle (0, .29, .17), crank .17, pedals x = +-.12; scooter: deck y = .17, hands (+-.24, 1.11, .40). Forward is +z, the right side is -x.
/Applications/Blender.app/Contents/MacOS/Blender -b --python tools/wheels/make.py     -> public/wheels/wheels.bin"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Kit, V, bez, bend, unit, pack
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/wheels/wheels.bin')
FRAME, STEER, FRONT, REAR, CRANK, PEDR, PEDL = range(7)
PAINT, RUBBER, BLACK, ALU, STEEL, SADDLE, TAIL, HEAD, WALL, RIM, AMBER, SPOKE, BRASS, GLOSS, CABLE = range(15)      # the same list as in src/features/wheels/paint.ts
S1 = lambda s, r: [(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, 2 * math.pi, s + 1)]
def mirror(f):
    for x in (1, -1): f(x)

def wheel(k, part, c, R, r, deep, spokes, hub, disc=0, cog=0, wide=.011):
    """R outside of the tyre, r half its thickness, deep: height of the rim."""
    k.part = part; n = k.n(44, 22, 12); m = k.n(10, 6, 4); rt = R - r
    a = np.linspace(-2.3, 2.3, m + 1); prof = [(math.cos(q) * r, math.sin(q) * r) for q in a]
    if k.d == 0: j = len(prof) // 2 + 1; k.ring(c, rt, prof[1:-1], RUBBER, n); k.ring(c, rt, prof[:2], WALL, n); k.ring(c, rt, prof[-2:], WALL, n)
    else: k.ring(c, rt, prof if k.d < 2 else S1(4, r)[::1], RUBBER, n)
    ri = rt - r * .55; w = wide
    if k.d < 2: k.ring(c, ri, [(0, w), (-deep * .55, w * .95), (-deep, w * .35), (-deep, -w * .35), (-deep * .55, -w * .95), (0, -w)] if k.d == 0 else [(0, w), (-deep, 0), (0, -w)], RIM, n)
    h, hw = hub; X = V(1, 0, 0); c = V(*c)
    if k.d == 0: k.turned(c - X * (hw + .012), c + X * (hw + .012), [(0, 0), (0, .009), (.1, .010), (.12, h * 1.45), (.17, h * 1.45), (.2, h), (.8, h), (.83, h * 1.45), (.88, h * 1.45), (.9, .010), (1, .009), (1, 0)], BLACK if h > .03 else ALU, 14)
    elif k.d == 1: k.turned(c - X * hw, c + X * hw, [(0, 0), (0, h), (1, h), (1, 0)], BLACK if h > .03 else ALU, 10)
    if spokes and k.d < 2:
        for i in range(k.n(spokes, spokes // 2)):
            q = i / k.n(spokes, spokes // 2) * 2 * math.pi; sd = 1 if i % 2 else -1; q0 = q + (1 if i % 4 < 2 else -1) * .55 * min(1, .02 / h + .35); a = c + V(sd * hw * .82, math.cos(q0) * h * 1.35, math.sin(q0) * h * 1.35); b = c + V(sd * .002, math.cos(q) * (ri - deep + .002), math.sin(q) * (ri - deep + .002))
            if k.d == 0: k.tube([a, b], .0011, SPOKE, 3, cap=False)
            else: t = unit(b - a); u = unit(np.cross(t, X)) * .0016; k.grid([[a - u, a + u], [b - u, b + u]], [[X, X], [X, X]], SPOKE, back=True)
    if disc and k.d < 2:
        x = c[0] + disc[0]; k.ring((x, c[1], c[2]), disc[1], [(0, .0012), (-.016, .0012)][::-1], STEEL, k.n(28, 12)); k.ring((x, c[1], c[2]), disc[1], [(0, -.0012), (-.016, -.0012)], STEEL, k.n(28, 12))
        for i in range(k.n(6, 0)): q = i * math.pi / 3; k.tube([(x, c[1] + math.cos(q) * h, c[2] + math.sin(q) * h), (x, c[1] + math.cos(q + .5) * (disc[1] - .014), c[2] + math.sin(q + .5) * (disc[1] - .014))], .0035, STEEL, 4, cap=False)
    if cog and k.d < 2:
        for i in range(k.n(cog[0], 1)): x = -hw + .002 + i * .0042 if cog[0] > 1 else -hw + .004; k.turned((x, c[1], c[2]), (x - .0022, c[1], c[2]), [(0, 0), (0, cog[1] - i * cog[2]), (1, cog[1] - i * cog[2]), (1, 0)], STEEL, 18)

def drive(k, bb, ax, ring, cog, xc, guard=False, cage=True, box=0):
    """Crank, pedals and chain. bb, ax: (y, z) of the two axles, ring and cog: radii, xc: where the chain runs."""
    k.part = FRAME; B = V(0, *bb); k.turned(B - V(.036, 0, 0), B + V(.036, 0, 0), [(0, 0), (0, .021), (1, .021), (1, 0)], BLACK, 14)
    if box: k.turned(B - V(.062, 0, 0), B + V(.058, 0, 0), [(0, 0), (0, box * .9), (.12, box), (.88, box), (1, box * .9), (1, 0)], BLACK, 20)
    d = V(0, ax[0] - bb[0], ax[1] - bb[1]); L = np.linalg.norm(d); d = d / L; up = V(0, -d[2], d[1]); up = up if up[1] > 0 else -up
    if k.d < 2:
        for sg, m in ((1, 0), (-1, .035 if cage else 0)):
            a = V(xc, bb[0], bb[1]) + up * ring * sg; b = V(xc, ax[0], ax[1]) + up * cog * sg; pts = [a, b] if not m else [a, (a * .25 + b * .75) - up * .03, b - up * .055 + d * .01]; k.tube(pts, .0045 if k.d == 0 else .004, STEEL, 4, cap=False, flat=((1, 0, 0), .55))
        if cage: k.tube([V(xc, *ax) - up * .012, V(xc - .008, ax[0], ax[1]) - up * .06 - d * .015, V(xc - .006, ax[0], ax[1]) - up * .1 - d * .045], .008, BLACK, 6)
        if guard:
            pts = [V(xc - .012, bb[0], bb[1]) + V(0, math.cos(q), math.sin(q)) * (ring + .014) for q in np.linspace(2.4, -.4, k.n(12, 5))] + [V(xc - .012, ax[0], ax[1]) + up * (cog + .02)]; G = [[p + V(.02, 0, 0), p, p - (p - V(p[0], *bb)) * (.16 if i < len(pts) - 1 else .05)] for i, p in enumerate(pts)]; N = [[unit((p - V(p[0], *bb)))] * 1 + [unit((p - V(p[0], *bb))) * .7 + V(-.7, 0, 0), V(-1, 0, 0)] for p in pts]; k.grid(G, N, PAINT, back=True)
    k.part = CRANK
    if k.d < 2:
        k.ring((xc, *bb), ring, [(0, .0015), (0, -.0015)][::-1], STEEL, k.n(40, 14)); k.ring((xc, *bb), ring, [(-.018, .0016), (0, .0016)], BLACK, k.n(40, 14)); k.ring((xc, *bb), ring, [(0, -.0016), (-.018, -.0016)], BLACK, k.n(40, 14))
        for i in range(k.n(5, 0)): q = i * 2 * math.pi / 5; k.tube([B + V(xc, 0, 0), B + V(xc, math.cos(q) * (ring - .012), math.sin(q) * (ring - .012))], [.010, .006], BLACK, 5, cap=False, flat=((1, 0, 0), .4))
    for x, g in ((-1, 1), (1, -1)):      # right foot up at 0
        a, b = B + V(x * .066, 0, 0), B + V(x * .082, .17 * g, 0); k.part = CRANK; k.tube([a - V(0, .012 * g, 0), a + (b - a) * .12, a + (b - a) * .9, b + V(0, .012 * g, 0)] if k.d == 0 else [a, b], [.017, .016, .0115, .012] if k.d == 0 else .013, ALU, 8, flat=((1, 0, 0), .62))
        if k.d < 2: k.tube([B + V(x * .03, 0, 0), B + V(x * .078, 0, 0)], .011, STEEL, 8)
        k.part = PEDR if x < 0 else PEDL; p = b + V(x * .040, 0, 0)       # middle of the pedal at x = .122
        if k.d == 0:
            k.tube([b, p + V(x * .046, 0, 0)], .0065, STEEL, 6)
            for z in (-1, 1): k.box(p + V(0, 0, z * .036), (.086, .020, .012), BLACK, .003); k.box(p + V(0, 0, z * .043), (.05, .012, .003), AMBER)
            for u in (-1, 1): k.box(p + V(u * .038, 0, 0), (.010, .018, .074), BLACK, .003)
        else: k.box(p, (.086, .018, .078), BLACK)

def saddle(k, at, L=.265, w=.075, mat=SADDLE):
    """Its top at `at`; the rider sits a hand's width before the back edge."""
    k.part = FRAME; n, m = k.n(14, 6, 3), k.n(10, 5, 3); G = []
    for i in range(n + 1):
        t = i / n; z = -.100 + L * t; sm = lambda a, b: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (t - a) / (b - a)))); W = (w - (w - .019) * sm(.18, .72)) * math.sqrt(max(.10, 1 - max(0, (.16 - t) / .16) ** 2)) * math.sqrt(max(.12, 1 - max(0, (t - .90) / .10) ** 2)); h = .010 * (1 - sm(0, .3)) - .004 * sm(.6, .9) - .012 * max(0, (t - .86) / .14) ** 2 - .010 * max(0, (.10 - t) / .10) ** 2; d = .030 + .010 * (1 - sm(.1, .6)); r = []
        for j in range(m + 1): q = (j / m * 2 - 1) * 1.5; r.append(V(at[0] + math.sin(q) * W, at[1] + h - (1 - math.cos(q)) * d, at[2] + z))
        G.append(r)
    G = np.array(G); a, b = np.gradient(G, axis=0), np.gradient(G, axis=1); N = np.cross(a, b); N /= np.linalg.norm(N, axis=2, keepdims=True); N = -N if N[:, m // 2, 1].mean() < 0 else N; k.grid(G, N, mat)
    if k.d < 2:       # shut below and at both ends
        c = V(at[0], at[1] - .030, at[2] + .02); rim = [G[0][j] for j in range(m + 1)] + [G[i][m] for i in range(1, n + 1)] + [G[n][j] for j in range(m - 1, -1, -1)] + [G[i][0] for i in range(n - 1, 0, -1)]
        for e, g in zip(rim, rim[1:] + rim[:1]): o = unit((e + g) / 2 - c - V(0, .02, 0)); k.add([[c, e, g]] if np.dot(np.cross(e - c, g - c), V(0, -1, 0) + o * .2) > 0 else [[c, g, e]], [[(0, -1, 0)] * 3], BLACK)
        if k.d == 0: mirror(lambda x: k.tube(bend([at + V(x * .012, -.030, .135), at + V(x * .022, -.047, .06), at + V(x * .022, -.047, -.02), at + V(x * .034, -.024, -.075)], .03, 3), .0036, STEEL, 6)); k.box(at + V(0, -.050, .015), (.052, .016, .034), ALU, .004)

def fender(k, part, c, R, w, a0, a1, mat):
    k.part = part; n = k.n(22, 9, 4); m = k.n(4, 2, 1); q = np.linspace(-1, 1, m + 1); k.ring(c, R, [(-abs(u) ** 2.2 * .012, u * w) for u in q], mat, n, a0, a1, back=k.d < 2)
def light(k, part, at, r, mat, way):
    k.part = part; a = V(*at)
    if k.d == 0: k.turned(a - V(0, 0, way * .05), a, [(0, 0), (0, r * .5), (.35, r * .95), (1, r), (1, r * .86)], BLACK, 12); k.turned(a - V(0, 0, way * .002), a + V(0, 0, way * .003), [(.0, r * .86), (.6, r * .8), (1, r * .4), (1, 0)], mat, 12)
    else: k.box(a - V(0, 0, way * .015), (r * 2, r * 2, .03), mat)
def grips(k, y, z, back=0., x0=.175, x1=.305, r=.0165):
    mirror(lambda x: k.tube([(x * x0, y, z + back), (x * (x0 + .008), y, z + back), (x * (x1 - .008), y, z - back), (x * x1, y, z - back)], [r * .92, r, r, r * .9], RUBBER, 10))
def lever(k, x, y, z, L=.095):
    """Brake lever in front of a grip."""
    k.tube([(x * .150, y, z + .004), (x * .166, y - .004, z + .012)], .013, BLACK, 7); k.tube(bez([(x * .160, y - .006, z + .020), (x * .175, y - .016, z + .052), (x * (.165 + L), y - .026, z + .050), (x * (.19 + L), y - .024, z + .040)], 5), [.006, .0055, .005, .005, .005, .0055], ALU, 5)
def stays(k, seat, ax, bb, wide, r0, r1):
    mirror(lambda x: (k.tube(bend([(x * .020, bb[0] + .003, bb[1] - .018), (x * .034, bb[0] + (ax[0] - bb[0]) * .25, bb[1] + (ax[1] - bb[1]) * .25), (x * wide, ax[0], ax[1])], .06, k.n(3, 1)), [r0, r0, r0 * .9, r1 * 1.1, r1], PAINT, 8), k.tube([(x * .018, seat[0], seat[1] - .012), (x * wide, ax[0] + .012, ax[1])], [r1 * 1.15, r1], PAINT, 7)))
    if k.d == 0: mirror(lambda x: (k.box((x * wide, ax[0], ax[1]), (.006, .046, .040), PAINT, .002, rx=25), k.turned((x * wide, *ax), (x * (wide + .014), *ax), [(0, 0), (0, .011), (.5, .011), (.6, .008), (1, .007), (1, 0)], STEEL, 8)))

def town(d):
    k = Kit(d); R, A, F, bb = .345, (.345, -.265), (.345, .80), (.29, .17); ax = lambda y: .747 - (y - .345) * .3735
    k.part = FRAME; k.tube([(0, *bb), (0, .755, .043)], .0165, PAINT, 12); k.tube([(0, .74, .048), (0, .926, -.003)], .0135, ALU, 10); k.tube([(0, .705, .056), (0, .855, ax(.855))], .0155, PAINT, 12); k.tube([(0, .775, ax(.775)), (0, bb[0] + .01, bb[1] + .012)], .0175, PAINT, 12); k.tube([(0, .742, ax(.742)), (0, .752, ax(.752)), (0, .892, ax(.892)), (0, .902, ax(.902))] if d == 0 else [(0, .742, ax(.742)), (0, .902, ax(.902))], [.021, .0195, .0195, .021] if d == 0 else .02, PAINT, 12); stays(k, (.715, .053), A, bb, .064, .0105, .0075)
    if d == 0: k.turned((0, .748, .0455), (0, .762, .0415), [(0, .0165), (0, .020), (1, .020), (1, .0135)], BLACK, 12)
    saddle(k, V(0, .972, 0)); drive(k, bb, A, .082, .034, -.047, guard=True); fender(k, FRAME, (0, *A), R + .014, .027, -118, 62, BLACK)
    if d == 0: mirror(lambda x: k.tube([(x * .026, A[0] + math.cos(-1.9) * (R + .012), A[1] + math.sin(-1.9) * (R + .012)), (x * .062, *A)], .0025, STEEL, 4, cap=False))
    if d < 2:      # a light rack over the back wheel
        mirror(lambda x: k.tube(bend([(x * .055, .735, -.02), (x * .062, .742, -.12), (x * .062, .742, -.46), (0, .742, -.49)], .04, k.n(3, 1)), .005, BLACK, 6)); mirror(lambda x: k.tube([(x * .066, A[0] + .02, A[1]), (x * .062, .742, -.30)], .0045, BLACK, 5))
        for z in k.n((-.14, -.24, -.34, -.44), (-.3,)): k.tube([(-.062, .742, z), (.062, .742, z)], .004, BLACK, 5)
    light(k, FRAME, (0, .690, -.497), .021, TAIL, -1)
    k.part = STEER; k.turned((0, .705, ax(.705)), (0, .742, ax(.742)), [(0, .015), (0, .022), (.6, .024), (1, .021)], PAINT, 12); mirror(lambda x: k.tube(bend([(x * .008, .722, ax(.722)), (x * .044, .715, ax(.715) + .004), (x * .050, .55, ax(.55) + .002), (x * .054, .345 + .004, .80)], .035, k.n(4, 1)), [.0135, .0130, .0120, .0105, .0085], PAINT, 9))
    k.tube([(0, .90, ax(.90)), (0, 1.005, ax(1.005))], .0135, ALU, 10); k.tube([(0, .995, ax(1.0)), (0, 1.040, .588)], [.017, .0165], ALU, 10); k.tube(bend([(-.31, 1.058, .532), (-.18, 1.060, .572), (-.09, 1.043, .590), (.09, 1.043, .590), (.18, 1.060, .572), (.31, 1.058, .532)], .05, k.n(4, 1)), .0115, ALU, 10)
    if d < 2: mirror(lambda x: k.tube([(x * .172, 1.060, .576), (x * .180, 1.060, .574), (x * .298, 1.058, .538), (x * .306, 1.058, .535)], [.0145, .0165, .0165, .0145], RUBBER, 10))
    if d == 0: mirror(lambda x: lever(k, x, 1.060, .582)); k.turned((-.105, 1.050, .592), (-.105, 1.085, .594), [(0, .004), (.25, .006), (.3, .024), (.6, .022), (.9, .012), (1, 0)], BRASS, 14); mirror(lambda x: k.tube(bez([(x * .158, 1.054, .606), (x * .10, 1.03, .70), (x * .03, .95, .66), (x * .006, .84, ax(.84) + .02)], 8), .0026, CABLE, 4, cap=False)); mirror(lambda x: k.box((x * .030, .692, ax(.69) - .004), (.012, .050, .022), BLACK, .003))
    fender(k, STEER, (0, *F), R + .014, .027, -78, 28, BLACK); light(k, STEER, (0, .935, .640), .026, HEAD, 1)
    if d == 0: k.tube([(0, .935, .60), (0, .93, ax(.93) + .02)], .007, BLACK, 6); mirror(lambda x: k.tube([(x * .026, F[0] + math.cos(-1.1) * (R + .012), F[1] + math.sin(-1.1) * (R + .012)), (x * .053, *F)], .0025, STEEL, 4, cap=False))
    wheel(k, FRONT, (0, *F), R, .0195, .016, 28, (.017, .046)); wheel(k, REAR, (0, *A), R, .0195, .016, 28, (.022, .054), cog=(6, .044, .005)); return k, dict(front=F, rear=A, bb=bb, steer=[.345, .747, .3735])

def road(d):
    k = Kit(d); R, A, F, bb = .337, (.337, -.245), (.337, .752), (.29, .17); ax = lambda y: .705 - (y - .337) * .3115
    k.part = FRAME; k.tube([(0, *bb), (0, .815, .027)], .0155, PAINT, 12); k.tube([(0, .80, .031), (0, .926, -.003)], .0135, BLACK, 10); k.tube([(0, .795, .032), (0, .918, ax(.918))], .0145, PAINT, 12); k.tube([(0, .795, ax(.795)), (0, bb[0] + .01, bb[1] + .012)], .019, PAINT, 12); k.tube([(0, .760, ax(.760)), (0, .960, ax(.960))], [.0215, .0185], PAINT, 12); stays(k, (.785, .035), A, bb, .062, .0095, .0065)
    if d == 0: k.turned((0, .808, .029), (0, .822, .025), [(0, .0155), (0, .019), (1, .019), (1, .0135)], BLACK, 12)
    saddle(k, V(0, .972, .008), L=.275, w=.068); drive(k, bb, A, .098, .030, -.045)
    if d == 0: k.tube([(0, .485, .251), (0, .665, .390)], .0365, GLOSS, 14); k.tube([(0, .665, .390), (0, .680, .401), (0, .705, .420)], [.033, .022, .016], BLACK, 10); k.tube([(0, .50, .300), (0, .60, .376)], .012, BLACK, 6); k.box((0, .845, -.012), (.04, .03, .028), TAIL, .006, rx=15); k.tube([(0, .845, .004), (0, .845, .02)], .008, BLACK, 5)
    else: light(k, FRAME, (0, .845, -.025), .018, TAIL, -1)
    k.part = STEER; k.turned((0, .716, ax(.716)), (0, .760, ax(.760)), [(0, .013), (0, .024), (.6, .025), (1, .0215)], PAINT, 12); mirror(lambda x: k.tube(bend([(x * .010, .735, ax(.735)), (x * .036, .715, ax(.715) + .003), (x * .046, .52, ax(.52) + .008), (x * .050, .337 + .003, .752)], .04, k.n(4, 1)), [.0140, .0135, .0120, .0100, .0080], PAINT, 9))
    k.tube([(0, .958, ax(.958)), (0, .996, ax(.996))], .0175, BLACK, 10); k.tube([(0, 1.012, ax(1.0)), (0, 1.048, .562)], [.0175, .0165], BLACK, 10); k.tube([(0, .992, ax(.99)), (0, 1.03, ax(1.02))], .017, BLACK, 10)
    for x in (1, -1):
        p = bend([(0, 1.050, .563), (x * .205, 1.052, .560), (x * .246, 1.052, .600), (x * .250, 1.044, .668), (x * .252, .985, .706), (x * .254, .918, .668), (x * .256, .912, .560)], .045, k.n(5, 2)); i = np.argmax(np.abs(p[:, 0]) > .06); k.tube(p[:i + 1], .0125, BLACK, 9); k.tube(p[i:], .0150, RUBBER, 9)
        if d < 2: k.tube([(x * .250, 1.050, .622), (x * .252, 1.058, .655), (x * .253, 1.066, .690), (x * .253, 1.084, .712), (x * .253, 1.082, .722)], [.015, .0175, .0165, .0150, .008], RUBBER, 8, flat=((1, 0, 0), .85)); k.tube(bez([(x * .253, 1.062, .716), (x * .256, 1.02, .748), (x * .258, .985, .742), (x * .260, .948, .726)], k.n(5, 2)), .0055, BLACK, 5, flat=((1, 0, 0), 1.4))
    if d == 0: mirror(lambda x: k.box((x * .020, .703, ax(.70) + .012), (.014, .044, .024), BLACK, .003)); mirror(lambda x: k.tube(bez([(x * .10, 1.040, .572), (x * .06, 1.0, .64), (x * .01, .94, .60), (x * .008, .85, ax(.85) + .02)], 7), .0024, CABLE, 4, cap=False)); k.box((0, 1.072, .578), (.046, .012, .066), BLACK, .004, rx=-8)
    light(k, STEER, (-.055, 1.078, .600), .015, HEAD, 1)
    wheel(k, FRONT, (0, *F), R, .0140, .030, 20, (.015, .044)); wheel(k, REAR, (0, *A), R, .0140, .030, 24, (.021, .053), cog=(7, .046, .0045)); return k, dict(front=F, rear=A, bb=bb, steer=[.337, .705, .3115])

def electric(d):
    k = Kit(d); R, A, F, bb = .350, (.350, -.285), (.350, .830), (.29, .17); ax = lambda y: .776 - (y - .350) * .404
    k.part = FRAME; k.tube([(0, *bb), (0, .660, .070)], .0185, PAINT, 12); k.tube([(0, .645, .074), (0, .930, -.003)], .0155, BLACK, 10); k.tube(bez([(0, .575, .092), (0, .60, .20), (0, .66, .38), (0, .800, ax(.800))], k.n(6, 2, 1)), [.0165, .017, .019], PAINT, 12, flat=((1, 0, 0), .85)); k.tube([(0, .765, ax(.765)), (0, bb[0] + .035, bb[1] + .045)], .034, PAINT, 14, flat=((1, 0, 0), .78)); k.tube([(0, .722, ax(.722)), (0, .905, ax(.905))], .0235, PAINT, 12); stays(k, (.630, .078), A, bb, .072, .0125, .0095)
    if d < 2: q = lambda t: V(0, .765 + (bb[0] + .035 - .765) * t, ax(.765) + (bb[1] + .045 - ax(.765)) * t); k.tube([q(.16) + V(0, .013, .010), q(.80) + V(0, .013, .010)], .0325, BLACK, 12, flat=((1, 0, 0), .72))
    saddle(k, V(0, .975, 0), L=.275, w=.092); drive(k, bb, A, .080, .036, -.050, box=.062); fender(k, FRAME, (0, *A), R + .016, .034, -112, 58, BLACK)
    if d < 2:      # the rack
        mirror(lambda x: (k.tube(bend([(x * .040, .770, .035), (x * .072, .778, -.03), (x * .072, .778, -.52), (x * .030, .778, -.545)], .03, k.n(3, 1)), .0075, BLACK, 7), k.tube([(x * .078, A[0] + .03, A[1] - .005), (x * .074, .776, -.27)], .0065, BLACK, 6), k.tube([(x * .078, A[0] + .03, A[1] - .012), (x * .074, .776, -.45)], .0055, BLACK, 6)))
        for z in k.n((-.06, -.16, -.26, -.36, -.46, -.545), (-.06, -.3, -.54)): k.tube([(-.072, .778, z), (.072, .778, z)], .006, BLACK, 6)
        k.box((0, .784, -.30), (.055, .008, .40), BLACK, .002)
    light(k, FRAME, (0, .742, -.566), .022, TAIL, -1)
    if d == 0: k.tube([(.050, .275, .02), (.105, .170, -.075), (.112, .165, -.095)], [.009, .008, .010], BLACK, 6); mirror(lambda x: k.tube([(x * .034, A[0] + math.cos(-1.75) * (R + .014), A[1] + math.sin(-1.75) * (R + .014)), (x * .074, *A)], .003, BLACK, 4, cap=False)); k.box((.052, A[0] + .078, A[1] + .040), (.022, .05, .035), BLACK, .005)
    k.part = STEER; k.box((0, .708, ax(.708) + .002), (.150, .034, .046), BLACK, .010, rx=-22); k.tube([(0, .700, ax(.7)), (0, .735, ax(.735))], .021, BLACK, 10)
    mirror(lambda x: (k.tube([(x * .058, .705, ax(.705) + .006), (x * .058, .560, ax(.560) + .012)], .0145, ALU, 9, cap=False), k.tube([(x * .058, .585, ax(.585) + .011), (x * .058, .575, ax(.575) + .011), (x * .058, .360, .826), (x * .058, .340, .834)] if d == 0 else [(x * .058, .58, ax(.58) + .011), (x * .058, .345, .830)], [.022, .0225, .019, .012] if d == 0 else .02, BLACK, 10)))
    k.tube([(0, .905, ax(.905)), (0, .985, ax(.985))], .0165, BLACK, 10); k.tube([(0, .975, ax(.98)), (0, 1.030, .576)], .0185, BLACK, 10); k.tube(bend([(-.325, 1.060, .538), (-.17, 1.060, .570), (-.07, 1.032, .582), (.07, 1.032, .582), (.17, 1.060, .570), (.325, 1.060, .538)], .05, k.n(4, 1)), .0130, BLACK, 10)
    if d < 2: mirror(lambda x: k.tube([(x * .178, 1.060, .570), (x * .186, 1.060, .568), (x * .315, 1.060, .540), (x * .322, 1.060, .5385)], [.0155, .0175, .0175, .0155], RUBBER, 10)); k.box((.0, 1.058, .580), (.060, .012, .042), GLOSS, .004, rx=-28)
    if d == 0: mirror(lambda x: lever(k, x, 1.060, .580)); mirror(lambda x: k.tube(bez([(x * .158, 1.054, .604), (x * .10, 1.02, .70), (x * .03, .93, .66), (x * .010, .80, ax(.80) + .03)], 8), .0028, CABLE, 4, cap=False)); k.turned((.12, 1.055, .580), (.12, 1.082, .580), [(0, .004), (.25, .006), (.3, .018), (.7, .017), (1, 0)], BLACK, 12); k.box((.050, F[0] + .082, F[1] - .040), (.020, .05, .034), BLACK, .005)
    fender(k, STEER, (0, *F), R + .016, .034, -72, 34, BLACK); light(k, STEER, (0, .868, .650), .030, HEAD, 1)
    if d == 0: k.tube([(0, .868, .605), (0, .86, ax(.86) + .02)], .008, BLACK, 6); mirror(lambda x: k.tube([(x * .034, F[0] + math.cos(-1.05) * (R + .014), F[1] + math.sin(-1.05) * (R + .014)), (x * .062, *F)], .003, BLACK, 4, cap=False))
    wheel(k, FRONT, (0, *F), R, .0265, .014, 28, (.020, .046), disc=(.047, .080), wide=.016); wheel(k, REAR, (0, *A), R, .0265, .014, 28, (.026, .056), disc=(.060, .080), cog=(5, .046, .005), wide=.016); return k, dict(front=F, rear=A, bb=bb, steer=[.350, .776, .404])

def scooter(d):
    k = Kit(d); R, A, F = .112, (.112, -.455), (.112, .545); ax = lambda y: .545 - (y - .112) * .1452
    k.part = FRAME; k.box((0, .1425, -.015), (.168, .043, .600), PAINT, .012); k.box((0, .166, -.015), (.140, .008, .540), RUBBER, .003)
    if d == 0:
        for z in np.linspace(-.25, .22, 14): k.box((0, .1702, z), (.120, .0016, .010), BLACK)
    k.tube(bend([(0, .143, .245), (0, .150, .335), (0, .262, ax(.262) - .012)], .07, k.n(5, 2, 1)), [.034, .038, .036, .031], PAINT, 12, flat=((1, 0, 0), 1.25) if d < 2 else None); k.tube([(0, .232, ax(.232)), (0, .330, ax(.330))], [.031, .029], PAINT, 14)
    mirror(lambda x: k.box((x * .058, .128, -.385), (.014, .036, .180), PAINT, .004, rx=-7)); fender(k, FRAME, (0, *A), R + .016, .034, -105, 45, BLACK); light(k, FRAME, (0, .205, -.557), .019, TAIL, -1)
    if d == 0: k.tube([(.072, .118, .05), (.120, .034, .010), (.126, .022, .004)], [.008, .007, .010], BLACK, 6); mirror(lambda x: k.box((x * .0845, .1425, .16), (.003, .018, .040), AMBER, .001)); mirror(lambda x: k.turned((x * .060, *A), (x * .074, *A), [(0, 0), (0, .014), (.6, .013), (1, .009), (1, 0)], STEEL, 10))
    k.part = STEER; k.tube([(0, .325, ax(.325)), (0, .335, ax(.335)), (0, .420, ax(.420)), (0, .430, ax(.430))] if d == 0 else [(0, .325, ax(.325)), (0, .430, ax(.430))], [.030, .033, .033, .028] if d == 0 else .031, BLACK, 14); k.tube([(0, .42, ax(.42)), (0, 1.075, ax(1.075))], [.0265, .0235], PAINT, 14); k.tube([(0, 1.070, ax(1.07)), (0, 1.125, ax(1.125))], [.026, .024], BLACK, 12); k.box((0, 1.128, ax(1.12) + .006), (.062, .024, .080), BLACK, .008, rx=-26); 
    if d < 2: k.box((0, 1.1415, ax(1.12) + .002), (.048, .003, .056), GLOSS, .001, rx=-26); k.box((.020 if d else .030, .378, ax(.378)), (.014, .06, .028), ALU, .004)
    k.tube(bend([(-.31, 1.110, .392), (-.15, 1.110, .402), (.15, 1.110, .402), (.31, 1.110, .392)], .05, k.n(3, 1)), .0135, BLACK, 10)
    if d < 2: mirror(lambda x: k.tube([(x * .172, 1.110, .401), (x * .180, 1.110, .401), (x * .300, 1.110, .394), (x * .308, 1.110, .393)], [.0155, .0175, .0175, .0155], RUBBER, 10))
    if d == 0: lever(k, 1, 1.110, .408); k.tube(bez([(-.150, 1.104, .398), (-.158, 1.090, .385), (-.170, 1.082, .372)], 3), .007, BLACK, 6); k.turned((.112, 1.112, .402), (.112, 1.142, .402), [(0, .004), (.25, .006), (.3, .019), (.7, .018), (1, 0)], BRASS, 12); mirror(lambda x: k.tube(bez([(x * .152, 1.104, .422), (x * .10, 1.06, .50), (x * .03, .96, .48), (x * .012, .82, ax(.82) + .022)], 8), .0028, CABLE, 4, cap=False))
    light(k, STEER, (0, 1.015, .472), .024, HEAD, 1)
    if d == 0: k.box((0, 1.012, ax(1.012) + .022), (.03, .034, .03), BLACK, .006)
    k.tube([(0, .225, ax(.225)), (0, .262, ax(.262))], .030, BLACK, 12); k.box((0, .238, ax(.238) + .004), (.112, .024, .046), BLACK, .008, rx=-8); mirror(lambda x: k.tube([(x * .049, .240, ax(.24) + .006), (x * .049, .112, .545)], [.0135, .0105], BLACK, 9)); fender(k, STEER, (0, *F), R + .014, .032, -62, 40, BLACK)
    for part, c, disc in ((FRONT, F, 0), (REAR, A, (.040, .055))):
        k.part = part; n = k.n(32, 14, 8); r = .026; a = np.linspace(-2.2, 2.2, k.n(9, 5, 4)); k.ring((0, *c), R - r, [(math.cos(q) * r, math.sin(q) * r) for q in a], RUBBER, n)
        if d < 2:
            m = R - r * 1.55; k.ring((0, *c), m, [(0, .021), (-.010, .020), (-.010, -.020), (0, -.021)], RIM, n); k.turned((-.032, *c), (.032, *c), [(0, 0), (0, .034), (.1, .038), (.9, .038), (1, .034), (1, 0)], BLACK, 14)
            for i in range(k.n(5, 4)): q = i * 2 * math.pi / k.n(5, 4); k.tube([(0, c[0] + math.cos(q) * .03, c[1] + math.sin(q) * .03), (0, c[0] + math.cos(q) * (m - .006), c[1] + math.sin(q) * (m - .006))], [.015, .011], RIM, 6, cap=False)
    return k, dict(front=F, rear=A, bb=(.29, .17), steer=[.112, .545, .1452])

def main():
    which = [('town', town), ('road', road), ('electric', electric), ('scooter', scooter)]; meta = dict(kinds=[], lods=[]); A = dict(pos=[], nor=[], info=[], idx=[]); v0 = i0 = 0; Q = 16000
    for name, f in which:
        row = []
        for d in (0, 1, 2):
            k, m = f(d); g = k.finish(rays=(40, 24, 16)[d]); P, N, idx = g['P'], g['N'], g['idx']; assert np.abs(P).max() * Q < 32767, name; ab = np.abs(N).sum(1, keepdims=True); o = N / ab; w = o[:, 2] < 0; e = o[:, :2].copy(); e[w] = (1 - np.abs(o[w][:, [1, 0]])) * np.where(o[w][:, :2] >= 0, 1, -1)
            A['pos'].append(np.round(P * Q).astype(np.int16).ravel()); A['nor'].append(np.round(e * 127).astype(np.int8).ravel()); A['info'].append(np.stack([g['mat'] + g['part'] * 16, np.round(g['ao'] * 255)], 1).astype(np.uint8).ravel()); A['idx'].append(idx.astype(np.uint16)); row.append([v0, i0, len(idx)]); v0 += len(P); i0 += len(idx); print(f'{name} {d}: {len(P)} corners, {len(idx) // 3} triangles, high {P[:, 1].max():.3f} low {P[:, 1].min():.3f}')
        meta['kinds'].append(dict(id=name, lods=row, **{q: [float(x) for x in w] for q, w in m.items()}))
    print('KB', pack(OUT, {**meta, 'scale': 1 / Q}, {k: np.concatenate(v) for k, v in A.items()}) / 1024)
if __name__ == '__main__': main()
