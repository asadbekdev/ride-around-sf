"""Builds the scooter. Blender -b --python tools/rider/scooter.py -- look|bake [size]
look: pictures in shots/rider/. bake: shots/rider/tmp/scoot_{col,orm,nor}.npy and the meshes in public/rider/scooter.bin (finish.py makes the WebPs).
Our own design. x right, y forward, z up, ground at 0, origin halfway between the wheels."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *; import paints
R, HALF, RAKE = .14, .56, math.radians(9); FRAME, STEER, WF, WR, LL, LR, THUMB, STAND, STANDOUT = range(9)
A0 = Vector((0, HALF - .03, R)); S = Matrix.Translation(A0) @ Matrix.Rotation(RAKE, 4, 'X')      # the steering axis is this frame's z
AX = S.inverted() @ Vector((0, HALF, R))      # front axle in it
BAR = smooth([(0, 0, .968), (.05, 0, .968), (.10, -.001, .972), (.145, -.007, .978), (.19, -.017, .983), (.245, -.0305, .987), (.302, -.0445, .991)], 200)
def on_bar(x, side=1):
    """Point, outward direction of the bar at |x|, in the steering frame."""
    k = int(np.argmin(np.abs(BAR[:, 0] - x))); k = min(max(k, 1), 198); d = Vector(BAR[k + 1] - BAR[k - 1]).normalized(); p = Vector(BAR[k]); return Vector((p.x * side, p.y, p.z)), Vector((d.x * side, d.y, d.z))
def frame_on(x, side, tilt=0.):
    """Frame on the bar: x outward, y forward (tilted down by tilt), z up."""
    p, d = on_bar(x, side); X = Vector((abs(d.x), d.y * side, d.z * side)); X.normalize(); Y = Vector((0, 1, 0)); Z = X.cross(Y).normalized(); Y = Z.cross(X); M = Matrix((X, Y, Z)).transposed().to_4x4(); return Matrix.Translation(p) @ M @ Matrix.Rotation(-tilt, 4, 'X')
def build(P):
    k = Kit(); X90 = Matrix.Rotation(math.pi / 2, 4, 'Y'); at = Matrix.Translation; rx = lambda a: Matrix.Rotation(math.radians(a), 4, 'X'); ry = lambda a: Matrix.Rotation(math.radians(a), 4, 'Y'); rz = lambda a: Matrix.Rotation(math.radians(a), 4, 'Z')
    ey, ez = Vector((0, 1, 0)), Vector((0, 0, 1)); ex = Vector((1, 0, 0)); Sx, Sy, Sz = (S.to_3x3() @ v for v in (ex, ey, ez)); up = lambda h, y=0., x=0.: S @ Vector((x, y, h))
    # ---- bar and what is on it (seen from 0.7 m: twice the texture)
    N = 2.1; full = [(-x, y, z) for x, y, z in BAR[::-1]] + [tuple(p) for p in BAR[1:]]; pts = [S @ Vector(p) for p in full[::12]]
    k.tube('bar', pts, [(0, .0112), (.24, .0112), (.36, .0142), (.64, .0142), (.76, .0112), (1, .0112)], P['black'], STEER, N * .8, 28, 72, up=(0, 1, 0))
    for s in (-1, 1):
        g0, d0 = on_bar(.176, s); path = [on_bar(x, s)[0] for x in np.linspace(.178, .2962, 16)]; q = [S @ p for p in path]
        k.tube('grip', q, [(0, .0168), (.02, .0195), (.045, .0195), (.07, .0160), (.2, .0160), (.5, .0172), (.8, .0161), (.95, .0166), (1, .0166)], P['grip'], STEER, N * 1.25, 36, 44, cap=(.001, .0012), up=(0, 1, 0))
        e, d = on_bar(.299, s); M = S @ at(e) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); k.lathe('barend', [(0, .0085), (.006, .0082), (.0105, .0068), (.0150, .0040), (.0172, .0012), (.0172, -.0022), (.012, -.0024)], P['lime'], STEER, M, N, 28)
        # brake: clamp, body, barrel adjuster, blade
        F = S @ frame_on(.137, s, math.radians(28)); L = lambda x, y, z: F @ Vector((x * s, y, z))
        k.lathe('perch', [(.0118, -.0085), (.0178, -.0085), (.0188, -.0075), (.0188, .0075), (.0178, .0085), (.0118, .0085)], P['black'], STEER, F @ X90, N, 28)
        k.loft('perchbody', [(L(x, y, z), F.to_3x3() @ ey, F.to_3x3() @ ez, rrect(w, h, .0045, 5)) for x, y, z, w, h in ((-.016, .024, 0, .013, .013), (-.004, .0225, 0, .022, .0155), (.010, .024, 0, .021, .0155), (.024, .0285, 0, .017, .0165), (.031, .0315, 0, .013, .015))], P['black'], STEER, N, cap=(.003, .003))
        k.box('perchneck', (.015, .014, .013), .002, P['black'], STEER, F @ at((.001 * s, .0155, 0)), N)
        k.lathe('barrel', [(.0032, 0), (.0062, 0), (.0066, .001), (.0066, .006), (.0052, .007), (.0052, .0125), (.0044, .0135), (.0036, .0135)], P['steel'], STEER, F @ at(Vector((-.015 * s, .024, 0))) @ ry(-90 * s), N, 14, 30)
        k.screw(L(-.004, .012, .0068), F.to_3x3() @ ez, .0034, P['steel'], STEER, N); lev = LL if s < 0 else LR
        blade = [(.022, .0285, 0, .0085, .0105), (.034, .033, 0, .0105, .0095), (.052, .0395, -.0005, .0085, .0125), (.078, .0435, -.001, .0062, .0155), (.106, .0445, -.0012, .0058, .0160), (.128, .0425, -.001, .0060, .0150), (.143, .0385, -.0005, .0072, .0125), (.150, .0360, 0, .0095, .0110)]; b = smooth(blade, 26)
        k.loft('blade', [(L(x, y, z), F.to_3x3() @ ey, F.to_3x3() @ ez, rrect(w, h, min(w, h) * .42, 5)) for x, y, z, w, h in b], P['black'], lev, N, cap=(.002, .004)); k.lathe('pivot', [(0, .0098), (.0042, .0098), (.0052, .0088), (.0052, -.0088), (.0042, -.0098), (0, -.0098)], P['steel'], STEER, F @ at((.0265 * s, .0297, 0)), N, 14)
    # thumb throttle, right: ring and paddle
    T = S @ frame_on(.164, 1, 0); k.lathe('ring', [(.0114, -.0085), (.0200, -.0085), (.0214, -.0070), (.0214, .0070), (.0200, .0085), (.0114, .0085)], P['plast'], STEER, T @ X90, N, 32); k.box('ringfoot', (.0165, .022, .014), .003, P['plast'], STEER, T @ at((0, -.012, -.0125)) @ rx(35), N); k.screw(T @ Vector((0, .0135, -.0175)), T.to_3x3() @ Vector((0, .5, -.8)), .003, P['steel'], STEER, N)
    pad = [(0, -.0165, -.0135, .0130, .0070), (.002, -.026, -.0165, .0150, .0060), (.006, -.0365, -.0160, .0195, .0052), (.010, -.0450, -.0125, .0205, .0048), (.012, -.0500, -.0085, .0160, .0045)]; b = smooth(pad, 14); st = []
    for i in range(len(b)): d = Vector(b[min(i + 1, 13)][:3] - b[max(i - 1, 0)][:3]).normalized(); n = d.cross(ex).normalized(); st.append((T @ Vector(b[i][:3]), T.to_3x3() @ ex, T.to_3x3() @ n, rrect(b[i][3], b[i][4], b[i][4] * .42, 5)))
    k.loft('paddle', st, P['lime'], THUMB, N, cap=(.001, .0022)); k.box('sensor', (.030, .017, .013), .003, P['plast'], STEER, S @ frame_on(.1035, 1, 0) @ at((0, 0, .0165)), N); k.lathe('switch', [(.0118, -.013), (.0162, -.013), (.0172, -.012), (.0172, .012), (.0162, .013), (.0118, .013)], P['plast'], STEER, S @ frame_on(.1035, 1, 0) @ X90, N, 26)
    for x, m in ((-.0072, 'lime'), (.0072, 'white')): k.lathe('button', [(0, .0032), (.0035, .003), (.0046, .0018), (.0048, 0), (.0048, -.001)], P[m], STEER, S @ frame_on(.1035, 1, 0) @ at((x, 0, .0228)), N, 16)
    # bell, left: brass dome over a small clamp, with its striker
    B = S @ frame_on(.106, -1, 0); k.lathe('bellclamp', [(.0118, -.006), (.0156, -.006), (.0164, -.005), (.0164, .005), (.0156, .006), (.0118, .006)], P['black'], STEER, B @ X90, N, 24); k.lathe('bellfoot', [(.0065, 0), (.0065, .009), (.004, .0095), (.004, .014)], P['black'], STEER, B @ at((0, 0, .0145)), N, 16); bell = [(0, .0148), (.004, .0146), (.0095, .0133), (.0148, .0106), (.0188, .0066), (.0208, .0018), (.0212, -.0022), (.0219, -.0030), (.0219, -.0042), (.0208, -.0044), (.0200, -.0030), (.0196, .0016), (.0176, .0060), (.0138, .0096)]
    k.lathe('bell', bell, P['brass'], STEER, B @ at((0, 0, .0285)) @ rx(8), N * 1.2, 44, 50); k.lathe('bellnut', [(0, .0032), (.0026, .003), (.0034, .0018), (.0036, 0)], P['steel'], STEER, B @ at((0, 0, .0285)) @ rx(8) @ at((0, 0, .0147)), N, 14)
    k.tube('striker', [B @ Vector(p) for p in ((-.002, -.006, .020), (-.008, -.016, .022), (-.012, -.0245, .0265), (-.013, -.0285, .0305))], [(0, .0022), (.75, .0018), (1, .0036)], P['black'], STEER, N, 10, 12)
    # ---- cockpit: lime shell, dark rim, glass comes on its own, bar collars
    C = S @ at((0, -.004, .968)) @ rx(30); shell = lambda v: (v.x * (.80 if v.z < 0 else 1), v.y * (.82 if v.z < 0 else 1), v.z); k.box('cockpit', (.108, .088, .040), .0115, P['lime'], STEER, C @ at((0, 0, -.0065)), N * .9, 5, taper=shell); k.plate('rim', rrect(.112, .092, .019, 9), .0135, .0045, P['shell'], STEER, C @ at((0, 0, .0215)), N, 4)
    for x, y in ((-.0485, -.0385), (.0485, -.0385), (-.0485, .0385), (.0485, .0385)): k.screw(C @ Vector((x, y, .0282)), C.to_3x3() @ ez, .0021, P['steel'], STEER, N)
    for s in (-1, 1): k.lathe('collar', [(.0142, .0), (.0188, .0), (.0198, -.001), (.0198, -.012), (.018, -.013)], P['shell'], STEER, S @ frame_on(.060, s, 0) @ ry(90 * s), N, 30)
    k.loft('led bar', [(C @ Vector((x, -.0405, .0286)), C.to_3x3() @ ey, C.to_3x3() @ ez, rrect(.0022, .0012, .0005, 3)) for x in (-.014, .014)], P['led'], STEER, N)
    # stem, its collar, code plate, head lamp, cable port
    st = [(.418, .068, .080, .027), (.44, .067, .079, .027), (.60, .063, .076, .026), (.80, .060, .072, .025), (.90, .059, .068, .024), (.925, .062, .066, .024), (.948, .070, .066, .022)]; k.loft('stem', [(up(h), Sx, Sy, rrect(w, d, r, 9)) for h, w, d, r in [tuple(v) for v in smooth(st, 16)]], P['lime'], STEER, 1.1, cap=(None, None))
    k.loft('stemband', [(up(h), Sx, Sy, rrect(.0705, .0825, .028, 9)) for h in (.448, .512)], P['band'], STEER, 1.1, cap=(.0012, .0012)); k.loft('stemband2', [(up(h), Sx, Sy, rrect(.0725, .0845, .029, 9)) for h in (.402, .4465)], P['shell'], STEER, 1.1, cap=(.003, .003))
    k.loft('ring lamp', [(up(h), Sx, Sy, rrect(.0628, .0745, .026, 9)) for h in (.742, .748)], P['silver'], STEER, 1.1, cap=(.0005, .0005))
    e = .018; y = -.0375; q = [up(.835 + a * e, y, b * e) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; bk = [v + Sy * .003 for v in q]; k.add('code', q + bk, [[3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], [[(0, .036), (.036, .036), (.036, 0), (0, 0)]] + [[(.001, .001)] * 4] * 4, P['qr'], STEER, 1.5, 20)
    H = S @ at((0, .044, .845)); k.loft('lamp', [(H @ Vector((0, y, z)), S.to_3x3() @ ex, S.to_3x3() @ ez, rrect(w, h, r, 8)) for y, z, w, h, r in ((-.014, 0, .052, .058, .02), (.004, 0, .050, .056, .02), (.016, .001, .047, .050, .02), (.019, .001, .043, .046, .019))], P['shell'], STEER, 1.4, cap=(None, .001)); k.loft('lampglass', [(H @ Vector((0, y, .001)), S.to_3x3() @ ex, S.to_3x3() @ ez, rrect(w, h, .016, 8)) for y, w, h in ((.019, .038, .041), (.0215, .037, .040))], P['clear'], STEER, 1.4, cap=(None, .002))
    k.lathe('port', [(.0105, -.004), (.0125, .001), (.0115, .0045), (.0085, .0055), (.0078, .002)], P['rub'], STEER, S @ at((0, .034, .905)) @ rx(-90), 1.6, 20)
    # cables: two brakes, throttle, bundle down to the port
    c = lambda *p: [S @ Vector(q) for q in p]
    def lever_end(s): F = S @ frame_on(.137, s, math.radians(28)); return S.inverted() @ (F @ Vector((-.028 * s, .024, 0)))
    for s, o in ((-1, -.0035), (1, .0035)): a = lever_end(s); d = Vector((-s, .12, .02)); k.tube('brake cable', c(a, a + d * .018, (s * .068, .068, .985), (s * .030, .078, .955), (o * 1.3, .064, .921), (o, .044, .907), (o, .030, .902)), .0025, P['cable'], STEER, 1.4, 10, 40)
    k.tube('throttle wire', c((.156, .012, .966), (.140, .030, .957), (.10, .050, .957), (.055, .066, .955), (.018, .066, .927), (.0005, .047, .9035), (0, .030, .899)), .0017, P['cable'], STEER, 1.4, 8, 34); k.tube('bell wire', c((.103, .012, .966), (.085, .034, .958), (.045, .060, .950), (.008, .060, .922), (-.001, .045, .909), (0, .030, .905)), .0014, P['cable'], STEER, 1.4, 8, 28); k.tube('tie', c((-.0085, .0735, .9455), (.0085, .0735, .9455)), .0002, P['cable'], STEER, 1, 6, 4)
    # phone holder: arm, back plate, two sprung jaws with rubber, lip
    H = S @ at((0, .066, 1.037)) @ rx(62); k.box('holderarm', (.024, .020, .060), .005, P['plast'], STEER, S @ at((0, .054, 1.000)) @ rx(-14), 1.6); k.lathe('ball', [(0, .012), (.006, .0108), (.0108, .006), (.0125, 0), (.0108, -.006), (.006, -.0108)], P['plast'], STEER, H @ at((0, 0, -.010)), 1.6, 22); k.plate('holder', rrect(.050, .084, .012, 6), .0065, .002, P['plast'], STEER, H, 1.7, 2)
    k.plate('holderpad', rrect(.040, .070, .009, 6), .003, .001, P['rub'], STEER, H @ at((0, 0, .0040)), 1.7, 2)
    for s in (-1, 1): k.box('jawarm', (.030, .020, .005), .0015, P['plast'], STEER, H @ at((.030 * s, .004, 0)), 1.6); k.box('jaw', (.0055, .040, .020), .002, P['plast'], STEER, H @ at((.0445 * s, .004, .0075)), 1.6); k.box('jawrub', (.003, .036, .016), .0012, P['rub'], STEER, H @ at((.0408 * s, .004, .0085)), 1.6); k.box('lip', (.010, .006, .017), .0018, P['plast'], STEER, H @ at((.015 * s, -.043, .006)), 1.6)
    # ---- fork: crown, two legs, axle, front guard
    k.box('crown', (.150, .066, .042), .014, P['dark'], STEER, S @ at((0, .004, .232)), 1, 4); k.lathe('steerer', [(.030, .248), (.030, .262), (.036, .262)], P['steel'], STEER, S, 1, 32)
    for s in (-1, 1):
        leg = [(.236, .006, .062, .033, .054), (.20, .008, .063, .033, .054), (.15, .013, .063, .031, .050), (.09, .020, .063, .029, .046), (.03, AX.y, .063, .026, .042), (AX.z, AX.y, .063, .024, .042), (AX.z - .020, AX.y, .063, .021, .036)]; k.loft('leg', [(up(h, y, x * s), Sx, Sy, rrect(w, d, .0105, 6)) for h, y, x, w, d in [tuple(v) for v in smooth(leg, 16)]], P['dark'], STEER, 1, cap=(.004, .010)); ax = S @ at((s * .0755, AX.y, AX.z)) @ ry(90 * s); k.lathe('nut', [(0, .0085), (.006, .0085), (.0085, .0065), (.0085, .001), (.0125, .0005), (.0125, -.002)], P['steel'], STEER, ax, 1, 6, 20)
        k.lathe('forkreflector', [(0, .0025), (.0105, .0025), (.012, .0012), (.012, -.002)], P['amber'], STEER, S @ at((s * .0790, .010, .175)) @ ry(90 * s), 1.2, 24); k.box('legcap', (.004, .030, .070), .0015, P['lime'], STEER, S @ at((s * .0785, .020, .090)) @ rx(6), 1)
    guard = lambda r, w, t: [(r - .012, -w), (r - .002, -w * .93), (r + .004, -w * .6), (r + .006, 0), (r + .004, w * .6), (r - .002, w * .93), (r - .012, w), (r - .012 - t, w - .0016), (r - .002 - t, w * .93 - .0016), (r + .004 - t, w * .6), (r + .006 - t, 0), (r + .004 - t, -w * .6), (r - .002 - t, -w * .93 + .0016), (r - .012 - t, -w + .0016)]
    AF, AR = S @ at(AX), at((0, -HALF, R)); k.lathe('frontguard', guard(R + .013, .043, .003), P['lime'], STEER, AF @ X90 @ rz(0), .95, 40, 30, (92, 218), True); k.box('guardfoot', (.056, .042, .048), .009, P['dark'], STEER, S @ at((0, .012, .186)), .9)
    k.lathe('rearguard', guard(R + .013, .043, .003), P['lime'], FRAME, AR @ X90, .95, 40, 30, (118, 262), True)
    # ---- wheels: tyre, rim with ten spokes, hub; the motor sits in the back one
    for part, M, motor in ((WF, AF, False), (WR, AR, True)):
        W = M @ X90; a = [math.radians(t) for t in np.linspace(-128, 128, 23)]; tr, tw = .029, .0325; tyre = [(R - tr + tr * math.cos(t) * (1 if abs(t) < 1.6 else .92), tw * math.sin(t) * (1.02 if abs(t) < 1.2 else 1)) for t in a]; k.lathe('tyre', tyre, P['tyre'], part, W, .95, 64, 60)
        rim = [(.0955, -.0225), (.0995, -.0225), (.1005, -.0205), (.0985, -.0185), (.0925, -.0165), (.0885, -.0135), (.0870, 0), (.0885, .0135), (.0925, .0165), (.0985, .0185), (.1005, .0205), (.0995, .0225), (.0955, .0225), (.0880, .0195), (.0840, .0165), (.0825, 0), (.0840, -.0165), (.0880, -.0195)]; k.lathe('rim', rim, P['dark'], part, W, .8, 52, 30, closed=True); hr = .058 if motor else .030; hw = .025 if motor else .034
        k.lathe('hub', [(0, -hw - .004), (hr * .30, -hw - .004), (hr * .34, -hw), (hr * .86, -hw + .001), (hr * .97, -hw + .004), (hr, -hw + .008), (hr, hw - .008), (hr * .97, hw - .004), (hr * .86, hw - .001), (hr * .34, hw), (hr * .30, hw + .004), (0, hw + .004)], P['black' if motor else 'dark'], part, W, .8, 40, 28)
        for q in range(5):
            for s in (-1, 1):
                a = math.radians(q * 72 + s * 11); b = math.radians(q * 72 + s * 17); p0, p1 = hr * .92, .0865; mid = [(p0 * math.cos(a), p0 * math.sin(a)), ((p0 * .5 + p1 * .5) * math.cos((a + b) / 2 + s * .02), (p0 * .5 + p1 * .5) * math.sin((a + b) / 2 + s * .02)), (p1 * math.cos(b), p1 * math.sin(b))]; r3 = W.to_3x3(); d = Vector((math.cos((a + b) / 2), math.sin((a + b) / 2), 0)); side = Vector((-d.y, d.x, 0)); k.loft('spoke', [(W @ Vector((x, y, 0)), r3 @ side, r3 @ ez, rrect(w, h, .004, 4)) for (x, y), w, h in zip(mid, (.0125, .0095, .0125), (.030 if not motor else .034, .024, .030))], P['dark'], part, .75, cap=(None, None))
        if motor:
            for q in range(6): t = math.radians(q * 60 + 30); [k.screw(W @ Vector((.043 * math.cos(t), .043 * math.sin(t), s * .0245)), W.to_3x3() @ Vector((0, 0, s)), .0032, P['steel'], part, .8) for s in (-1, 1)]
        k.tube('valve', [W @ Vector((x, 0, .006)) for x in (.086, .079, .071)], [(0, .0032), (.7, .0032), (1, .0026)], P['rub'], part, .8, 8, 4)
    # ---- deck: tray, lime frame, rubber, nose and neck, head tube
    def deck(name, zs, w0, m, part=FRAME, front=.350, back=-.372, r=.016):
        z0, z1 = zs; st = [(Vector((0, y, (z0 + z1) / 2 + dz)), ex, ez, rrect(w, z1 - z0, r, 6)) for y, w, dz in ((back, w0 * .80, .004), (back + .03, w0 * .93, .002), (back + .085, w0, 0), (0, w0, 0), (front - .10, w0, 0), (front - .04, w0 * .90, 0), (front, w0 * .66, .002))]; q = smooth([(*s[0], s[3][0][0]) for s in st], 24); full = [(Vector(v[:3]), ex, ez, rrect(v[3] * 2, z1 - z0, r, 6)) for v in q]; return k.loft(name, full, m, part, .95, cap=(.010, .010))
    deck('tray', (.086, .1235), .158, P['dark']); deck('deck', (.1245, .1600), .172, P['lime']); k.loft('decktrim', [(Vector((0, y, .124)), ex, ez, rrect(.166, .004, .001, 3)) for y in (-.27, .24)], P['plast'], FRAME, .8)
    pts = rrect(.1495, .600, .034, 10); n = len(pts); z0, z1 = .1590, .1638; bev = [(1.0, z0), (1.0, z1 - .0016), (.992, z1 - .0004), (.980, z1)]; vs = []; w, d = .1495, .600
    for g, z in bev: vs += [Vector((x - math.copysign((1 - g) * w * .5, x) * min(1, abs(x) / (w * .3)), y - math.copysign((1 - g) * w * .5, y) * min(1, abs(y) / (d * .4)) - .012, z)) for x, y in pts]
    fs = [[a * n + q, a * n + (q + 1) % n, (a + 1) * n + (q + 1) % n, (a + 1) * n + q] for a in range(3) for q in range(n)] + [[3 * n + q for q in range(n)]]; k.add('mat', vs, fs, [[(vs[i].x, vs[i].y + (vs[i].z - z1)) for i in f] for f in fs], P['mat'], FRAME, 1.55, 30)
    for x, y in ((-.045, -.338), (.045, -.338), (-.052, .306), (.052, .306)): k.screw((x, y, .1598), (0, 0, 1), .0036, P['steel'], FRAME, 1)
    neck = [(.300, .1300, .118, .058, .020), (.345, .1420, .110, .062, .022), (.381, .190, .098, .064, .024), (.411, .265, .084, .062, .024), (.442, .350, .074, .058, .023), (.466, .425, .066, .052, .021), (.4765, .468, .058, .044, .018)]; q = smooth([(0, y, z, w, d, r) for y, z, w, d, r in neck], 26); st = []
    for i in range(26): t = Vector(q[min(i + 1, 25)][:3] - q[max(i - 1, 0)][:3]).normalized(); st.append((Vector(q[i][:3]), ex, ex.cross(-t).normalized(), rrect(q[i][3], q[i][4], q[i][5], 8)))
    k.loft('neck', st, P['white'], FRAME, .95, cap=(.004, .004)); k.lathe('headtube', [(.030, .264), (.0385, .264), (.0395, .266), (.0395, .284), (.0380, .286), (.0375, .300), (.0375, .366), (.0380, .378), (.0395, .380), (.0395, .398), (.0385, .400), (.030, .400)], P['white'], FRAME, S, 1, 44); k.lathe('headring', [(.0398, .2705), (.0401, .271), (.0401, .279), (.0398, .2795)], P['dark'], FRAME, S, 1, 44)
    for s in (-1, 1):
        arm = [(-.330, .128, .066, .026, .050), (-.40, .130, .067, .022, .050), (-.47, .134, .0665, .019, .046), (-.53, .139, .0655, .017, .042), (-.578, .140, .0650, .015, .036)]; k.loft('arm', [(Vector((x * s, y, z)), ex, ez, rrect(w, h, .007, 5)) for y, z, x, w, h in [tuple(v) for v in smooth(arm, 14)]], P['dark'], FRAME, .9, cap=(None, .008)); k.lathe('nut', [(0, .0105), (.007, .0105), (.0095, .008), (.0095, .001), (.0150, .0005), (.0150, -.002)], P['steel'], FRAME, at((s * .0735, -HALF, R)) @ ry(90 * s), 1, 6, 20)
        k.box('sidereflector', (.003, .060, .012), .001, P['amber'], FRAME, at((s * .0865, -.205, .1425)), 1.1); k.tube('stay', [Vector(p) for p in ((s * .064, -.556, .152), (s * .050, -.612, .205), (s * .030, -.655, .243))], .0032, P['black'], FRAME, .8, 8, 10)
    T = AR @ rx(0); a = math.radians(38); L = at((0, -HALF - (R + .021) * math.sin(a), R + (R + .021) * math.cos(a))) @ rx(38); k.box('taillamp', (.062, .030, .017), .005, P['shell'], FRAME, L @ at((0, 0, .004)), 1.1); k.box('taillens', (.052, .021, .006), .0025, P['red'], FRAME, L @ at((0, -.001, .0115)), 1.2)
    # kickstand twice: folded back along the deck, and out for the parked ones
    for part, foot in ((STAND, Vector((-.090, -.232, .083))), (STANDOUT, Vector((-.150, -.028, -.006)))):
        a = Vector((-.066, -.060, .093)); d = (foot - a).normalized(); k.tube('stand', [a, a + (foot - a) * .3, a + (foot - a) * .7, foot], [(0, .0085), (.2, .0072), (1, .0062)], P['black'], part, .8, 12, 10, cap=(.003, .003)); k.tube('standfoot', [foot - d * .020, foot + d * .004], .0095, P['rub'], part, .8, 12, 3, cap=(.002, .003))
    k.box('standmount', (.040, .050, .018), .004, P['dark'], FRAME, at((-.060, -.060, .087)), .8)
    return k
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); P = paints.everything(); k = build(P); print('tris', sum(len(p.vertices) - 2 for o in k.obs for p in o.data.polygons), 'objects', len(k.obs))
    if argv[0] == 'look':
        for o in k.obs:
            if o['part'] == STANDOUT: o.hide_render = True
        O = os.path.join(ROOT, 'shots', 'rider'); C = S @ Matrix.Translation((0, -.004, .968)) @ Matrix.Rotation(math.radians(30), 4, 'X'); g = bpy.data.materials.new('glass'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .012, .014, 1); g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .06; k.plate('screen', rrect(.090, .064, .008, 6), .001, .0003, g, STEER, C @ Matrix.Translation((0, .002, .0288)))
        shots = {'eye': (f'{O}/m_eye.png', (0, -.36, 1.63), (0, .36, 1.14), 26), 'front': (f'{O}/m_front.png', (.9, 1.75, 1.0), (0, .05, .5), 30), 'back': (f'{O}/m_back.png', (-1.2, -1.5, 1.15), (0, .05, .5), 30), 'bar': (f'{O}/m_bar.png', (.33, -.05, 1.45), (.06, .37, 1.08), 40), 'deck': (f'{O}/m_deck.png', (.45, -1.0, .75), (0, -.2, .14), 34), 'low': (f'{O}/m_low.png', (.75, 1.1, .38), (0, .45, .25), 34)}; want = argv[1].split(',') if len(argv) > 1 else list(shots); studio([shots[w] for w in want], samples=int(argv[2]) if len(argv) > 2 else 40)
    else:
        size = int(argv[1]) if len(argv) > 1 else 2048; unwrap(k.obs)
        for o in k.obs:
            n = len(o.data.vertices); at_ = o.data.attributes.new('part', 'INT', 'POINT'); at_.data.foreach_set('value', np.full(n, o['part'], np.int32))
        o = join(k.obs, 'scooter'); pack(o); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, 'scooter.blend')) if False else None
        out = os.path.join(TMP, 'scoot')
        if 'mesh' not in argv: bake(o, size, out, samples=int(argv[2]) if len(argv) > 2 and argv[2].isdigit() else 24)
        # riding: everything but the stand that is out; parked: the other stand, bar turned a little, thinned
        part = np.empty(len(o.data.vertices), np.int32); o.data.attributes['part'].data.foreach_get('value', part); a = arrays(o); a['part'] = part[a['vert']]; tri = a['idx'].reshape(-1, 3); ride = tri[a['part'][tri[:, 0]] != STANDOUT]; meta = {}; A = dict(pos=a['pos'], nor=a['nor'], uv=a['uv'], part=a['part'], idx=ride.reshape(-1)); A = tidy(A); out_ = quant(A, meta, 'ride'); out_['ride_part'] = A['part'].astype(np.uint8)
        def y3(v): return [round(float(c), 5) for c in (v[0], v[2], -v[1])]
        lev = {}
        for s, n in ((-1, 'L'), (1, 'R')): F = S @ frame_on(.137, s, math.radians(28)); lev[n] = {'at': y3(F @ Vector((.0265 * s, .0297, 0))), 'axis': y3(F.to_3x3() @ Vector((0, 0, 1)))}
        T = S @ frame_on(.164, 1, 0); grips = {}
        for s, n in ((-1, 'L'), (1, 'R')): p, d = on_bar(.238, s); grips[n] = {'at': y3(S @ p), 'out': y3(S.to_3x3() @ d)}
        C = S @ Matrix.Translation((0, -.004, .968)) @ Matrix.Rotation(math.radians(30), 4, 'X') @ Matrix.Translation((0, .002, .0286)); lamp = S @ Vector((0, .068, .846))
        meta.update(rake=RAKE, steer={'at': y3(A0), 'axis': y3(S.to_3x3() @ Vector((0, 0, 1)))}, axleF=y3(S @ AX), axleR=y3((0, -HALF, R)), wheel=R, levers=lev, thumb={'at': y3(T.translation), 'axis': y3(T.to_3x3() @ Vector((1, 0, 0)))}, grips=grips, screen={'at': y3(C.translation), 'right': y3(C.to_3x3() @ Vector((1, 0, 0))), 'up': y3(C.to_3x3() @ Vector((0, 1, 0))), 'size': [.090, .064]}, lamp=y3(lamp))
        # parked
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); turn = S @ Matrix.Rotation(math.radians(13), 4, 'Z') @ S.inverted(); T3 = np.array(turn); m = np.isin(part, (STEER, WF, LL, LR, THUMB)); co[m] = co[m] @ T3[:3, :3].T + T3[:3, 3]; me.vertices.foreach_set('co', co.ravel()); bm = bmesh.new(); bm.from_mesh(me); pl = bm.verts.layers.int['part']; bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[pl] == STAND], context='VERTS')
        # small parts nobody sees at five metres
        seen = set(); drop = []
        for v in bm.verts:
            if v in seen: continue
            q = [v]; seen.add(v); isl = [v]
            while q:
                for e in q.pop().link_edges:
                    for w in e.verts:
                        if w not in seen: seen.add(w); q.append(w); isl.append(w)
            lo = [min(c.co[i] for c in isl) for i in range(3)]; hi = [max(c.co[i] for c in isl) for i in range(3)]
            if max(h - l for h, l in zip(hi, lo)) < .017: drop += isl
        bmesh.ops.delete(bm, geom=drop, context='VERTS'); bm.to_mesh(me); bm.free(); full = sum(len(p.vertices) - 2 for p in me.polygons)
        from mathutils.kdtree import KDTree; kd = KDTree(len(me.vertices)); [kd.insert(v.co, v.index) for v in me.vertices]; kd.balance(); pt = np.empty(len(me.vertices), np.int32); me.attributes['part'].data.foreach_get('value', pt); T4 = np.linalg.inv(T3)
        for name, want in (('near', 9000), ('mid', 2200), ('shade', 4200)):
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); d = c.modifiers.new('d', 'DECIMATE'); d.ratio = want / full; d.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); ev = c.evaluated_get(dg); n = bpy.data.objects.new(name, bpy.data.meshes.new_from_object(ev)); bpy.context.scene.collection.objects.link(n); A = arrays(n); of = np.array([pt[kd.find(v.co)[1]] for v in n.data.vertices])[A.pop('vert')]
            if name == 'shade': yz = np.stack([A['pos'][:, 0], -A['pos'][:, 2], A['pos'][:, 1]], 1); m = np.isin(of, (STEER, WF, LL, LR, THUMB)); yz[m] = yz[m] @ T4[:3, :3].T + T4[:3, 3]; A['pos'] = np.stack([yz[:, 0], yz[:, 2], -yz[:, 1]], 1); A['part'] = of; t = A['idx'].reshape(-1, 3); A['idx'] = t[of[t[:, 0]] != STANDOUT].reshape(-1)
            A = tidy(A); out_.update(quant(A, meta, name))
            if name == 'shade': del out_['shade_uv']; out_['shade_part'] = A['part'].astype(np.uint8)
        write(os.path.join(ROOT, 'public', 'rider', 'scooter.bin'), meta, out_)
