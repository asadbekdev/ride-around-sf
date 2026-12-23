"""The Tesla Cybercab, all that spec.py, atlas.py and make.py need to know of it; the body itself is built by cybercab.py. No Blender in here.
MAT: its own colours (names begin with c), (part, sRGB or 'paint', rough, metal). At most 32. 'paint' is the gold of the car (COLOURS in kinds.ts).
CELLS: name -> x, y, w, h in the atlas of 4096 x 2048, all within AREA. draw() paints them (float arrays: rgb 0..255, paint 0..1; 1 = the car's own lacquer, ground 215). All drawn by us, nothing pasted from a photo.
CAR: size = length, width, height in metres; plate = height of the middle of the number plates (rear, front); cage = far skins by hand (see ROBO in spec.py), fine and coarse."""
import json, math, os
AREA = (776, 776, 372, 744)
MAT = {
    'c_wind': ('glass', (.035, .035, .04), .06, .30), 'c_side': ('glass', (.035, .035, .04), .06, .46), 'c_dark': ('glass', (.03, .03, .034), .06, .90),      # windscreen, door, behind the door
    'c_black': ('plain', (.032, .032, .036), .10, 0), 'c_trim': ('plain', (.050, .050, .054), .60, 0), 'c_edge': ('plain', (.105, .105, .110), .48, 0), 'c_tyre': ('plain', (.075, .075, .078), .86, 0), 'c_groove': ('plain', (.27, .235, .15), .5, 0),
    'c_head': ('head', (.96, .98, 1), .16, 0), 'c_led': ('head', (.60, .68, .78), .14, .2), 'c_amber': ('blink', (.84, .40, .05), .18, 0), 'c_tail': ('tail', (.74, .06, .05), .14, 0), 'c_hot': ('tail', (.98, .36, .12), .16, 0), 'c_red': ('tail', (.46, .03, .035), .12, 0), 'c_clear': ('plain', (.42, .43, .45), .10, .2),
    'c_word': ('paint', 'paint', .3, 0), 'c_ink': ('plain', (.030, .029, .028), .85, 0), 'c_pic': ('plain', (.02, .02, .021), .16, 0),
    'c_screen': ('glow', (.02, .02, .021), .10, 0), 'c_strip': ('room', (.68, .69, .70), 1, 0),
    'c_seat': ('room', (.235, .232, .235), 1, 0), 'c_signal': ('blink', (.40, .19, .03), .16, 0), 'c_dash': ('room', (.45, .45, .455), 1, 0), 'c_low': ('room', (.135, .135, .14), 1, 0), 'c_card': ('room', (.31, .285, .26), 1, 0), 'c_soft': ('room', (.115, .115, .12), 1, 0), 'c_roof': ('room', (.53, .527, .52), 1, 0), 'c_floor': ('room', (.33, .33, .335), 1, 0), 'c_buckle': ('room', (.62, .07, .06), 1, 0), 'c_glim': ('room', (.93, .90, .84), 1, 0), 'c_turn': ('blink', (.47, .035, .035), .12, 0)}
CELLS = {'c_script': (776, 776, 372, 148), 'c_map': (776, 926, 372, 226), 'c_eye': (776, 1156, 56, 56), 'c_leds': (836, 1156, 128, 56)}
WORD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'letters.json')))['cybercab']      # the script: 0..1 wide, y down
def draw(rgb, paint):
    """Paints all cells into the atlas."""
    import numpy as np; from PIL import Image, ImageDraw; Z = 4
    def cell(name, ground, on_paint=False): _, _, w, h = CELLS[name]; im = Image.new('RGB', (w * Z, h * Z), ground); m = Image.new('L', im.size, 255 if on_paint else 0); return im, ImageDraw.Draw(im), m, ImageDraw.Draw(m), w * Z, h * Z
    def done(name, im, m): x, y, w, h = CELLS[name]; rgb[y:y+h, x:x+w] = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32); paint[y:y+h, x:x+w] = np.clip(np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255, 0, 1)
    # the script, black on lacquer, for the car seen from some way off (near by the letters are cut out)
    im, d, m, e, w, h = cell('c_script', (215, 215, 215), True); s = w - 16 * Z
    for o, *hs in WORD['letters']:
        for q, ink, ground in ((d, (10, 10, 9), (215, 215, 215)), (e, 0, 255)): q.polygon([(8 * Z + a * s, 5 * Z + b * s) for a, b in o], fill=ink); [q.polygon([(8 * Z + a * s, 5 * Z + b * s) for a, b in k], fill=ground) for k in hs]
        for k in (o, *hs): p = [(8 * Z + a * s, 5 * Z + b * s) for a, b in k]; d.line([*p, *p[:2]], fill=(10, 10, 9), width=int(2.4 * Z), joint='curve')      # the ink reaches a little further than the hole in the lacquer: no pale rim round the letters
    done('c_script', im, m)
    # the screen: a dark map of streets that are nowhere, the way ahead in blue, a white arrow, a quiet column at its left. No minutes and no names: the picture is always the same one
    im, d, m, e, w, h = cell('c_map', (17, 20, 26)); r = np.random.default_rng(5); c, s_ = math.cos(.21), math.sin(.21); X0 = 104 * Z; q = lambda u, v: (X0 + (w - X0) * .52 + u * c - v * s_, h * .60 + u * s_ + v * c); g = 19 * Z
    for k in range(-18, 19): a = 6 if k % 4 == 0 else 3; d.line([q(-w, k * g), q(w, k * g)], fill=(44, 51, 63), width=int(a * Z * .55)); d.line([q(k * g * 1.45, -w), q(k * g * 1.45, w)], fill=(44, 51, 63), width=int(a * Z * .55))
    for a, b in ((-3, -3), (1, -5), (2, 1)): d.polygon([q(a * g * 1.45 + 3 * Z, b * g + 3 * Z), q((a + 1) * g * 1.45 - 3 * Z, b * g + 3 * Z), q((a + 1) * g * 1.45 - 3 * Z, (b + 1) * g - 3 * Z), q(a * g * 1.45 + 3 * Z, (b + 1) * g - 3 * Z)], fill=(25, 44, 38))
    d.line([q(0, 12 * g), q(0, -1 * g), q(2.9 * g, -1 * g), q(2.9 * g, -4 * g), q(5.8 * g, -4 * g), q(5.8 * g, -14 * g)], fill=(52, 122, 240), width=6 * Z, joint='curve'); p = q(0, 1.2 * g); d.ellipse((p[0] - 11 * Z, p[1] - 11 * Z, p[0] + 11 * Z, p[1] + 11 * Z), fill=(33, 58, 104)); d.polygon([(p[0] + x * Z, p[1] + y * Z) for x, y in ((1.5, -8), (7, 6), (0, 3), (-6.5, 6))], fill=(240, 244, 250))
    d.rectangle((0, 0, X0, h), fill=(11, 12, 15)); [d.rounded_rectangle((12 * Z, y * Z, (12 + l) * Z, (y + t) * Z), t * Z / 2, fill=k) for y, l, t, k in ((22, 58, 7, (214, 218, 224)), (36, 74, 4, (92, 98, 108)), (45, 50, 4, (92, 98, 108)))]
    d.line([(16 * Z, 74 * Z), (16 * Z, 116 * Z)], fill=(52, 122, 240), width=2 * Z); [d.ellipse(((16 - 4) * Z, (y - 4) * Z, (16 + 4) * Z, (y + 4) * Z), fill=k) for y, k in ((74, (240, 244, 250)), (116, (52, 122, 240)))]; [d.rounded_rectangle((28 * Z, (y - 2) * Z, (28 + l) * Z, (y + 2) * Z), 2 * Z, fill=(126, 132, 142)) for y, l in ((74, 46), (116, 60))]
    d.rounded_rectangle((12 * Z, 184 * Z, 92 * Z, 208 * Z), 12 * Z, fill=(30, 33, 40)); d.rounded_rectangle((34 * Z, 194 * Z, 70 * Z, 198 * Z), 2 * Z, fill=(150, 156, 166)); [d.ellipse(((x - 5) * Z, 206 * Z, (x + 5) * Z, 216 * Z), outline=(120, 126, 136), width=Z) for x in (300, 326, 352)]; done('c_map', im, m)
    # an eye of a camera
    im, d, m, e, w, h = cell('c_eye', (8, 8, 9)); a = w / 2; [d.ellipse((a - r_ * Z, a - r_ * Z, a + r_ * Z, a + r_ * Z), fill=k) for r_, k in ((24, (46, 47, 50)), (21, (9, 9, 11)), (13, (28, 29, 34)), (10, (5, 6, 11)), (6, (20, 24, 46)))]; d.ellipse((a - 6 * Z, a - 8 * Z, a - Z, a - 3 * Z), fill=(140, 154, 190)); done('c_eye', im, m)
    # what stands in the head lamp behind its glass: four square lights in a row
    im, d, m, e, w, h = cell('c_leds', (9, 10, 12))
    for k in range(4): x = (6 + k * 30) * Z; d.rounded_rectangle((x, 12 * Z, x + 25 * Z, 44 * Z), 5 * Z, fill=(26, 30, 37)); d.rounded_rectangle((x + 4 * Z, 17 * Z, x + 21 * Z, 39 * Z), 4 * Z, fill=(60, 70, 86)); d.rounded_rectangle((x + 8 * Z, 22 * Z, x + 17 * Z, 34 * Z), 3 * Z, fill=(128, 142, 164))
    done('c_leds', im, m)
# Far skins by hand, taken from the measured lines (shots/two/cyber/cage.py): rings from the tail to the nose, points from the lower end of the gold over the shoulder and the window to the middle of the roof
_FINE = [[(0.372, 0.505, -2.13), (0.36, 0.908, -2.137), (0.36, 0.908, -2.137), (0.36, 0.908, -2.137), (0.3, 0.908, -2.146), (0, 0.906, -2.164)], [(0.67, 0.505, -2.012), (0.635, 0.914, -2.055), (0.635, 0.914, -2.055), (0.635, 0.914, -2.055), (0.495, 0.9105, -2.1), (0, 0.91, -2.15)], [(0.79, 0.472, -1.6), (0.71, 0.948, -1.6), (0.621, 0.998, -1.6), (0.538, 1.062, -1.6), (0.443, 1.085, -1.6), (0, 1.102, -1.6)], [(0.801, 0.398, -1.07), (0.756, 0.947, -1.07), (0.65, 1.062, -1.076), (0.569, 1.187, -1.076), (0.483, 1.237, -1.076), (0, 1.268, -1.076)], [(0.809, 0.352, -0.45), (0.817, 0.917, -0.45), (0.726, 1.039, -0.45), (0.604, 1.315, -0.45), (0.522, 1.345, -0.45), (0, 1.381, -0.45)],
    [(0.825, 0.328, 0.05), (0.836, 0.875, 0.05), (0.75, 0.992, 0.05), (0.612, 1.343, 0.05), (0.538, 1.364, 0.05), (0, 1.393, 0.05)], [(0.836, 0.316, 0.36), (0.842, 0.832, 0.36), (0.763, 0.964, 0.36), (0.63, 1.295, 0.36), (0.579, 1.338, 0.343), (0, 1.341, 0.365)], [(0.844, 0.294, 0.94), (0.849, 0.792, 0.94), (0.788, 0.907, 0.95), (0.771, 0.941, 0.95), (0.754, 0.885, 1.118), (0, 0.898, 1.217)], [(0.857, 0.288, 1.46), (0.853, 0.79, 1.46), (0.81, 0.833, 1.46), (0.765, 0.853, 1.46), (0.702, 0.847, 1.55), (0, 0.84, 1.61)], [(0.838, 0.286, 1.87), (0.822, 0.595, 1.87), (0.795, 0.676, 1.84), (0.697, 0.654, 1.955), (0.545, 0.621, 2.09), (0, 0.616, 2.18)],
    [(0.41, 0.34, 2.15), (0.405, 0.56, 2.176), (0.405, 0.575, 2.176), (0.4, 0.59, 2.172), (0.36, 0.604, 2.178), (0, 0.604, 2.208)]]
_COARSE = [[(0.6, 0.505, -2.06), (0.6, 0.912, -2.075), (0.45, 0.91, -2.11), (0, 0.906, -2.16)], [(0.801, 0.398, -1.07), (0.65, 1.062, -1.076), (0.483, 1.237, -1.076), (0, 1.268, -1.076)], [(0.812, 0.345, -0.3), (0.734, 1.025, -0.3), (0.525, 1.356, -0.3), (0, 1.391, -0.3)], [(0.836, 0.316, 0.36), (0.763, 0.964, 0.36), (0.579, 1.338, 0.343), (0, 1.341, 0.365)], [(0.844, 0.293, 0.95), (0.788, 0.907, 0.95), (0.754, 0.885, 1.118), (0, 0.898, 1.217)],
    [(0.62, 0.3, 2.09), (0.6, 0.6, 2.09), (0.5, 0.606, 2.12), (0, 0.604, 2.2)]]
_LAMPS = [('tail', [(0, .785, -2.178), (.37, .787, -2.149), (.37, .853, -2.149), (0, .852, -2.178)]), ('tail', [(.37, .787, -2.149), (.655, .797, -2.057), (.650, .857, -2.060), (.37, .853, -2.149)]), ('plain', [(0, .857, -2.177), (.37, .857, -2.149), (.36, .903, -2.148), (0, .901, -2.177)]), ('plain', [(.37, .857, -2.149), (.652, .861, -2.060), (.645, .908, -2.064), (.36, .903, -2.148)]),
    ('plain', [(0, .21, -2.20), (.38, .21, -2.17), (.38, .507, -2.17), (0, .509, -2.20)]), ('plain', [(.38, .21, -2.17), (.70, .22, -2.02), (.70, .507, -2.02), (.38, .507, -2.17)]), ('plain', [(.70, .22, -2.02), (.812, .23, -1.72), (.812, .490, -1.72), (.70, .507, -2.02)]),
    ('plain', [(0, .17, 2.222), (.42, .17, 2.186), (.42, .347, 2.165), (0, .355, 2.19)]), ('plain', [(.42, .17, 2.186), (.66, .17, 2.112), (.66, .29, 2.09), (.42, .347, 2.165)]), ('plain', [(.66, .17, 2.112), (.862, .17, 1.90), (.862, .287, 1.90), (.66, .29, 2.09)]),
    ('head', [(0, .586, 2.217), (.41, .575, 2.186), (.41, .604, 2.186), (0, .606, 2.219)]), ('head', [(.41, .565, 2.186), (.76, .586, 1.932), (.76, .645, 1.930), (.41, .602, 2.186)]), ('blink', [(.76, .586, 1.932), (.838, .592, 1.872), (.822, .662, 1.858), (.76, .645, 1.930)])]
_FEW = [('tail', [(0, .785, -2.178), (.62, .79, -2.085), (.62, .86, -2.085), (0, .855, -2.178)]), ('plain', [(0, .21, -2.19), (.70, .21, -2.08), (.70, .507, -2.08), (0, .507, -2.19)]), ('plain', [(0, .17, 2.21), (.70, .17, 2.10), (.70, .30, 2.10), (0, .34, 2.21)]), ('head', [(.28, .565, 2.185), (.70, .565, 2.105), (.70, .628, 2.100), (.28, .608, 2.180)])]
def _side(x, pts, c, rough):
    """A flat piece on both sides of the car, seen from outside: pts (z, y)."""
    a = sum(p[1] * q[0] - q[1] * p[0] for p, q in zip(pts, pts[1:] + pts[:1])); return [([[(sg * x, y, z) for z, y in (pts if a * sg < 0 else pts[::-1])]], [], (c, 0, rough)) for sg in (1, -1)]
_disc = lambda z, y, r, n, x=.879: _side(x, [(z + r * math.sin(2 * math.pi * (k + .5) / n), y + r * math.cos(2 * math.pi * (k + .5) / n)) for k in range(n)], (128, 109, 72), .3)      # the golden disc of a wheel
_SILL = [(1.03, .165), (1.03, .30), (.09, .335), (-.81, .375), (-.81, .165)]
CAR = dict(id='cyber', own='cyber', trade=1, size=(4.445, 1.755, 1.407), plate=(.375, .470), rim=(128, 109, 72), arch=(15, 15, 16),
    cage=((_FINE, {(j, 2) for j in range(3, 7)} | {(6, 4), (2, 2)}, _LAMPS), (_COARSE, {(1, 1), (2, 1), (3, 1), (3, 2)}, _FEW)),
    stand=([*_side(.856, _SILL, (20, 20, 21), .6), *_disc(1.456, .3575, .306, 8), *_disc(-1.262, .4015, .342, 8)], [*_side(.856, _SILL[:2] + _SILL[3:], (20, 20, 21), .6), *_disc(1.456, .3575, .306, 6), *_disc(-1.262, .4015, .342, 6)]))
