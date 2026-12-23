"""Lettering and little pictures on the driverless taxi: WAYMO as outlines (waymo.py also cuts them out of plates), the rest drawn into two free corners of the atlas by atlas.py. All drawn by us, nothing pasted from a photo.
CELLS: name -> x, y, w, h in the atlas of 4096 x 2048. On `paint` the ground is the car's own lacquer (alpha 255), all else is a plain colour."""
import math
A, B = (3840, 896), (3584, 1280)      # corners that nothing else uses: 256 x 640 and 256 x 256
CELLS = {'w_grille': (A[0], A[1], 256, 176), 'w_sf': (A[0], A[1] + 176, 134, 72), 'w_sticker': (A[0] + 134, A[1] + 176, 122, 54), 'w_ride': (A[0], A[1] + 248, 256, 64), 'w_light': (A[0], A[1] + 312, 256, 36), 'w_grey': (A[0], A[1] + 348, 256, 36), 'w_jaguar': (A[0], A[1] + 384, 256, 40),
    'w_rear': (A[0], A[1] + 424, 256, 160), 'w_eye': (A[0], A[1] + 584, 56, 56), 'w_cap': (A[0] + 56, A[1] + 584, 56, 56), 'w_radar': (A[0] + 112, A[1] + 584, 56, 56), 'w_vent': (A[0] + 168, A[1] + 584, 88, 56), 'w_map': (B[0], B[1], 256, 150), 'w_dash': (B[0], B[1] + 150, 256, 106)}
def _o(cx, cy, rx, ry, e=2.25, n=36): return [(cx + rx * math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)), cy + ry * math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a))) for a in (2 * math.pi * k / n for k in range(n))]
# letters as (outline, holes) in units of the word: 1064 wide, 153 high, y down
_L = [([(108, 756), (144, 756), (174, 851), (203, 756), (229, 756), (259, 851), (288, 756), (323, 756), (273, 901), (245, 901), (216, 810), (187, 901), (159, 901)], []), ([(432, 756), (463, 756), (515, 901), (478, 901), (473, 883), (421, 883), (416, 901), (380, 901)], [[(447, 798), (465, 857), (429, 857)]]),
    ([(569, 756), (608, 756), (639, 812), (670, 756), (709, 756), (656, 850), (656, 901), (622, 901), (622, 850)], []), ([(783, 756), (822, 756), (861, 857), (899, 756), (938, 756), (938, 901), (905, 901), (905, 811), (874, 901), (848, 901), (816, 811), (816, 901), (783, 901)], []), (_o(1095, 828.5, 77, 76.5), [_o(1095, 828.5, 43, 46.5)])]
WAYMO = [([((x - 108) / 1064, (y - 752) / 1064) for x, y in o], [[((x - 108) / 1064, (y - 752) / 1064) for x, y in h] for h in hs]) for o, hs in _L]; TALL = 153 / 1064      # now 0..1 wide, 0..TALL high
def draw(rgb, paint):
    """Paints all cells into the atlas (float arrays: rgb 0..255, paint 0..1)."""
    import numpy as np; from PIL import Image, ImageDraw, ImageFont; Z = 4; S = '/System/Library/Fonts/'
    def cell(name, ground, on_paint=False): _, _, w, h = CELLS[name]; im = Image.new('RGB', (w * Z, h * Z), ground); m = Image.new('L', im.size, 255 if on_paint else 0); return im, ImageDraw.Draw(im), m, ImageDraw.Draw(m), w * Z, h * Z
    def done(name, im, m): x, y, w, h = CELLS[name]; rgb[y:y+h, x:x+w] = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32); paint[y:y+h, x:x+w] = np.clip(np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255, 0, 1)
    def word(ds, x, y, w, inks):
        for o, hs in WAYMO:
            for (d, ink, ground) in ds: d.polygon([(x + a * w, y + b * w) for a, b in o], fill=ink); [d.polygon([(x + a * w, y + b * w) for a, b in h], fill=ground) for h in hs]
    P = (215, 215, 215); font = lambda f, s, i=0: ImageFont.truetype(S + f, s, index=i)
    # the word, light on black lacquer and grey on white
    im, d, m, e, w, h = cell('w_light', (10, 10, 11)); word([(d, (214, 216, 218), (10, 10, 11))], 12 * Z, 2 * Z, w - 24 * Z, 0); done('w_light', im, m)
    im, d, m, e, w, h = cell('w_grey', P, True); word([(d, (112, 116, 122), P), (e, 0, 255)], 12 * Z, 2 * Z, w - 24 * Z, 0); done('w_grey', im, m)
    # Ride today, with a star of four points
    im, d, m, e, w, h = cell('w_ride', P, True); f = font('Avenir Next.ttc', 46 * Z, 5)
    for q, ink in ((d, (38, 42, 58)), (e, 0)):
        q.text((10 * Z, h * .5), 'Ride today', fill=ink, font=f, anchor='lm'); r = d.textlength('Ride today', font=f) + 18 * Z; c = (r, 14 * Z); s = 9 * Z; q.polygon([(c[0] + math.cos(a * math.pi / 4) * s * (1 if a % 2 == 0 else .3), c[1] + math.sin(a * math.pi / 4) * s * (1 if a % 2 == 0 else .3)) for a in range(8)], fill=ink)
    done('w_ride', im, m)
    # JAGUAR: wide capitals of dark metal
    im, d, m, e, w, h = cell('w_jaguar', P, True); f = font('Avenir Next.ttc', 40 * Z, 2); t = Image.new('L', (900 * Z // 4, 60 * Z), 0); q = ImageDraw.Draw(t); x = 4 * Z
    for ch in 'JAGUAR': q.text((x, 30 * Z), ch, fill=255, font=f, anchor='lm'); x += int(q.textlength(ch, font=f)) + 3 * Z
    t = t.crop(t.getbbox()).resize((w - 20 * Z, 28 * Z), Image.LANCZOS); im.paste((64, 67, 72), (10 * Z, 6 * Z), t); m.paste(0, (10 * Z, 6 * Z), t); done('w_jaguar', im, m)
    # letters the dome shows to its rider
    im, d, m, e, w, h = cell('w_sf', (96, 226, 255)); d.rounded_rectangle((13 * Z, 5 * Z, w - 13 * Z, h - 5 * Z), 26 * Z, fill=(0, 26, 74)); f = font('Avenir Next.ttc', 62 * Z, 0); d.text((w / 2, h * .5), 'SF', fill=(255, 255, 255), font=f, anchor='mm', stroke_width=2 * Z, stroke_fill=(255, 255, 255)); done('w_sf', im, m)
    # blue sticker; the squares are a pattern and no code: the corners of a real one are missing
    im, d, m, e, w, h = cell('w_sticker', (28, 134, 214)); rng = np.random.default_rng(11); n = 15; u = (h - 10 * Z) / n; x0 = w - h + 3 * Z; d.rectangle((x0 - 3 * Z, 0, w, h), fill=(236, 240, 244))
    for a in range(n):
        for b in range(n):
            if rng.random() < .5: d.rectangle((x0 + a * u, 5 * Z + b * u, x0 + (a + 1) * u, 5 * Z + (b + 1) * u), fill=(30, 74, 120))
    for a, l in enumerate((30, 48, 42, 50, 0, 38)): d.rectangle((6 * Z, (7 + a * 7) * Z, (6 + l) * Z, (9.6 + a * 7) * Z), fill=(226, 240, 252)) if l else None
    done('w_sticker', im, m)
    # honeycomb of the grille: half of it, the other half is its mirror image; flat cells, wider than high
    im, d, m, e, w, h = cell('w_grille', (7, 7, 8)); cw, ch = w / 9.5, h / 11
    for j in range(-1, 14):
        for i in range(-1, 12):
            cx, cy = (i + (j % 2) * .5) * cw, j * ch * .98; hexa = lambda k, dy=0: [(cx + a * cw * .5 * k, cy + dy + b * ch * .66 * k) for a, b in ((-1, -.42), (-.62, -1), (.62, -1), (1, -.42), (1, .42), (.62, 1), (-.62, 1), (-1, .42))]
            d.polygon(hexa(1.0), fill=(66, 68, 72)); d.polygon(hexa(.93, Z * .8), fill=(30, 31, 33)); d.polygon(hexa(.8, Z * 1.0), fill=(5, 5, 6))
    done('w_grille', im, m)
    # screens: dark map, blue way; no minutes on them, for the picture is always the same one
    def streets(d, w, h, x0, seed, turn=.32):
        r = np.random.default_rng(seed); c, s = math.cos(turn), math.sin(turn); q = lambda u, v: (x0 + (w - x0) * .5 + (u * c - v * s), h * .5 + (u * s + v * c)); g = 15 * Z
        for k in range(-14, 15): a = 3 if k % 4 else 6; d.line([q(-w, k * g), q(w, k * g)], fill=(52, 60, 74), width=int(a * Z * .5)); d.line([q(k * g * 1.5, -w), q(k * g * 1.5, w)], fill=(52, 60, 74), width=int(a * Z * .5))
        return q, g
    im, d, m, e, w, h = cell('w_map', (20, 24, 32)); q, g = streets(d, w, h, 96 * Z, 1); d.line([q(-.4 * g, 9 * g), q(-.4 * g, 1 * g), q(3 * g, 1 * g), q(3 * g, -9 * g)], fill=(38, 120, 255), width=5 * Z, joint='curve'); c = q(-.4 * g, 3 * g); d.ellipse((c[0] - 5 * Z, c[1] - 5 * Z, c[0] + 5 * Z, c[1] + 5 * Z), fill=(255, 255, 255)); d.rectangle((0, 0, 72 * Z, h), fill=(13, 16, 22))
    y = h / 2 - 8 * Z; d.line([(16 * Z, y), (26 * Z, y + 17 * Z), (36 * Z, y), (46 * Z, y + 17 * Z), (56 * Z, y)], fill=(0, 224, 160), width=6 * Z, joint='curve'); done('w_map', im, m)
    im, d, m, e, w, h = cell('w_rear', (18, 22, 30)); q, g = streets(d, w, h, 0, 2, -.2); d.line([q(-2.4 * g, 9 * g), q(-2.4 * g, .8 * g), q(1.5 * g, .8 * g), q(1.5 * g, -2 * g), q(6 * g, -2 * g), q(6 * g, -9 * g)], fill=(38, 120, 255), width=6 * Z, joint='curve'); c = q(-2.4 * g, 2.2 * g); d.ellipse((c[0] - 6 * Z, c[1] - 6 * Z, c[0] + 6 * Z, c[1] + 6 * Z), fill=(255, 255, 255)); d.rectangle((0, h - 34 * Z, w, h), fill=(12, 14, 20))
    for x in (38, 98, 158, 218): d.ellipse(((x - 7) * Z, h - 24 * Z, (x + 7) * Z, h - 10 * Z), outline=(120, 128, 142), width=2 * Z)
    done('w_rear', im, m)
    im, d, m, e, w, h = cell('w_dash', (8, 9, 12)); c = (w / 2, h * .52)
    for r, k, a in ((40, (54, 62, 76), 2), (33, (30, 36, 46), 1)): d.ellipse((c[0] - r * Z, c[1] - r * Z, c[0] + r * Z, c[1] + r * Z), outline=k, width=a * Z)
    d.arc((c[0] - 40 * Z, c[1] - 40 * Z, c[0] + 40 * Z, c[1] + 40 * Z), 150, 235, fill=(60, 200, 130), width=3 * Z); d.text((c[0], c[1] - 14 * Z), 'D', fill=(230, 234, 240), font=font('Avenir Next.ttc', 13 * Z, 2), anchor='mm'); d.text((c[0], c[1] + 8 * Z), 'AUTO', fill=(120, 226, 170), font=font('Avenir Next.ttc', 14 * Z, 0), anchor='mm')
    for x in (12, 176): d.rectangle((x * Z, 26 * Z, (x + 68) * Z, 86 * Z), fill=(18, 23, 32)); [d.line([((x + 34 - u) * Z, 86 * Z), ((x + 34 - u * .25) * Z, 40 * Z)], fill=(70, 82, 102), width=Z) for u in (-26, -9, 9, 26)]
    done('w_dash', im, m)
    # an eye of a camera, the cap of a wheel, a dull radar window, slits of a vent
    im, d, m, e, w, h = cell('w_eye', (7, 7, 8)); c = w / 2; [d.ellipse((c - r * Z, c - r * Z, c + r * Z, c + r * Z), fill=k) for r, k in ((23, (64, 66, 70)), (20, (10, 10, 12)), (13, (30, 31, 36)), (10, (6, 7, 12)), (6, (22, 26, 48)))]; d.ellipse((c - 6 * Z, c - 8 * Z, c - 1 * Z, c - 3 * Z), fill=(150, 164, 200)); done('w_eye', im, m)
    im, d, m, e, w, h = cell('w_cap', (28, 28, 30)); [d.ellipse((c - r * Z, c - r * Z, c + r * Z, c + r * Z), fill=k) for r, k in ((26, (176, 178, 182)), (22, (30, 31, 34)), (13, (150, 152, 156)), (10, (52, 54, 58)))]; done('w_cap', im, m)
    im, d, m, e, w, h = cell('w_radar', (12, 12, 13)); d.rounded_rectangle((3 * Z, 3 * Z, w - 3 * Z, h - 3 * Z), 13 * Z, fill=(3, 3, 4)); d.rounded_rectangle((5 * Z, 5 * Z, w - 5 * Z, h - 5 * Z), 11 * Z, fill=(58, 59, 62)); done('w_radar', im, m)
    im, d, m, e, w, h = cell('w_vent', (16, 16, 17)); [d.rectangle((4 * Z, (6 + k * 8) * Z, w - 4 * Z, (8.4 + k * 8) * Z), fill=(58, 59, 62)) for k in range(6)]; done('w_vent', im, m)
