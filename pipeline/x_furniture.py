"""Street furniture that the tiles do not carry: which lamp stands where, what each signal pole belongs to, street-name blades with block numbers,
parking meters, trolley and utility poles and every wire between them. Reads the stages and public/world/tiles; writes public/furniture/city.bin and glyphs.png.
Run again after s5/s6 and x_parks.py:  .venv/bin/python pipeline/x_furniture.py [city] | glyphs <Overpass.ttf> | decals <Overpass.ttf>"""
import collections, re, sys, zlib
import numpy as np, shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import LineString, Point
from PIL import Image, ImageDraw, ImageFont
from common import *; import x_lamps
FO = os.path.join(ROOT, 'public', 'furniture'); os.makedirs(FO, exist_ok=True)
SIGNAL, STOP, LAMP = 0, 1, 2
# wires: contact wire, span wire, hanger, bracket arm, bundle between wooden poles, drop to a house
CONTACT, SPAN, HANG, ARM, BUNDLE, DROP = range(6)
# poles and small things added here
STEEL, WOOD, POST, METER, NEWS, PARKLAMP = range(6)
COBRA, GOLD, TWIN, PAGODA, WOODLAMP, STEELLAMP = range(6)
GAP = 34.                                    # the lamps of s5 stand this far apart, on alternate sides
hsh = lambda s: zlib.crc32(s.encode()) / 2**32
# Muni's trolleybus wires: street and the stretch (west, east, south, north) that carries them
TROLLEY = [('Mission Street',), ('Market Street', -122.4200, -122.39, 37.7755, 37.80), ('Haight Street', -122.4532, -122.4245), ('Fulton Street', -122.52, -122.4440), ('McAllister Street', -122.4447, -122.4117), ('Central Avenue', -122.45, -122.44, 37.7765, 37.7785), ('Hayes Street', -122.4540, -122.4165),
    ('Stockton Street', -122.42, -122.40, 37.78, 37.8001), ('Columbus Avenue', -122.4195, -122.4085), ('North Point Street', -122.4260, -122.4120), ('Chestnut Street', -122.4430, -122.4240), ('Union Street', -122.4470, -122.4090), ('Sutter Street',), ('Clay Street', -122.4290, -122.3960), ('Sacramento Street', -122.4345, -122.3960), ('California Street', -122.4910, -122.4345),
    ('Jackson Street', -122.4470, -122.4240), ('Fillmore Street', -122.44, -122.42, 37.7695, 37.8035), ('Church Street', -122.43, -122.42, 37.7640, 37.7705), ('16th Street', -122.4290, -122.3890), ('18th Street', -122.4420, -122.4070), ('Divisadero Street', -122.45, -122.43, 37.7690, 37.7935), ('Castro Street', -122.44, -122.43, 37.7480, 37.7703),
    ('24th Street', -122.4385, -122.4050), ('Cortland Avenue',), ('Balboa Street',), ('Turk Street',), ('Eddy Street', -122.4320, -122.4085), ('Van Ness Bus Rapid Transit',), ('Van Ness Avenue', -122.43, -122.41, 37.8005, 37.8055), ('3rd Street', -122.4034, -122.3935, 37.7770, 37.79), ('4th Street', -122.4060, -122.3950, 37.7765, 37.79), ('Kearny Street', -122.41, -122.40, 37.7875, 37.7965),
    ('Potrero Avenue', -122.41, -122.40, 37.7515, 37.7660), ('Arguello Boulevard', -122.462, -122.457, 37.7745, 37.7870), ('Stanyan Street', -122.457, -122.451, 37.7640, 37.7750), ('Ashbury Street', -122.45, -122.44, 37.7629, 37.7702), ('Parnassus Avenue',), ('Masonic Avenue', -122.45, -122.44, 37.7660, 37.7705), ('Frederick Street', -122.4478, -122.4439), ('Clayton Street', -122.45, -122.443, 37.7600, 37.7630), ('Geneva Avenue', -122.4470, -122.4290)]
# parts of town whose wires were never put under the ground
OVERHEAD = {'Outer Sunset': .9, 'Inner Sunset': .75, 'Parkside': .85, 'Golden Gate Heights': .6, 'Outer Richmond': .9, 'Inner Richmond': .8, 'Sutro Heights': .6, 'Excelsior': 1, 'Outer Mission': 1, 'Crocker Amazon': 1, 'Mission Terrace': 1, 'Cayuga': 1, 'Oceanview': 1, 'Ingleside': .9, 'Merced Heights': .8, 'Sunnyside': 1, 'Glen Park': .9, 'Fairmount': .9,
    'Bernal Heights': 1, 'Peralta Heights': 1, 'Holly Park': 1, 'Noe Valley': .8, 'Eureka Valley': .6, 'Dolores Heights': .5, 'Castro': .4, 'Mission': .55, 'Mission Dolores': .4, 'Potrero Hill': .85, 'Dogpatch': .8, 'Central Waterfront': .8, 'Bayview': 1, 'Silver Terrace': 1, 'Bret Harte': .9, 'Portola': 1, 'University Mound': 1, 'Visitacion Valley': 1, 'Sunnydale': .8, 'Little Hollywood': 1,
    'St. Marys Park': .9, 'Apparel City': .8, 'Produce Market': .8, 'Hunters Point': .5, 'Haight Ashbury': .35, 'Cole Valley': .5, 'Parnassus Heights': .4, 'Lone Mountain': .4, 'Balboa Terrace': .2, 'West Portal': .5, 'Upper Market': .4, 'Corona Heights': .5, 'Hayes Valley': .25, 'Lower Haight': .3, 'Showplace Square': .6, 'South of Market': .25}
# blocks known to have them although the rule above says no: street, x from, x to, the side they stand on (east, south)
WIRED = []
SUFFIX = {'Street': 'ST', 'Avenue': 'AVE', 'Boulevard': 'BLVD', 'Drive': 'DR', 'Way': 'WAY', 'Lane': 'LN', 'Place': 'PL', 'Court': 'CT', 'Terrace': 'TER', 'Road': 'RD', 'Alley': 'ALY', 'Circle': 'CIR', 'Highway': 'HWY', 'Plaza': 'PLZ', 'Parkway': 'PKWY'}
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'.-()&/"

def glyphs(font):
    """Signed distances to the letters of an open road-sign face (Overpass, OFL), one channel. Cells of 100 x 128, capitals 88 high, 6 px of reach."""
    big, cap, cw, ch, cols = 8, 88, 100, 128, 10; f = ImageFont.truetype(font, 100 * big // 8 * 8); f.set_variation_by_axes([760]); x0, y0, x1, y1 = f.getbbox('H'); f = ImageFont.truetype(font, round(100 * big * cap * big / ((y1 - y0) * big))); f.set_variation_by_axes([760]); b = f.getbbox('H'); top, capn = b[1], b[3] - b[1]; k = cap / capn
    out = np.zeros((ch * -(-len(CHARS) // cols), cw * cols), np.uint8); m = {}; sq = .86                    # the city's letters are narrower than Overpass
    for n, c in enumerate(CHARS):
        l, t, r, bt = f.getbbox(c); im = Image.new('L', (r - l + 400, capn + 400)); ImageDraw.Draw(im).text((200 - l, 200 - top), c, font=f, fill=255); a = np.asarray(im) > 127
        d = ndimage.distance_transform_edt(a) - ndimage.distance_transform_edt(~a); w = (r - l) * k * sq; s = 1 / k
        X, Y = np.meshgrid(200 + (np.arange(cw) + .5 - 6) * s / sq, 200 + (np.arange(ch) + .5 - 20) * s); v = ndimage.map_coordinates(ndimage.gaussian_filter(d, 1.2), [Y, X], order=1, mode='nearest') * k; y, x = divmod(n, cols)
        out[y*ch:(y+1)*ch, x*cw:(x+1)*cw] = np.clip(v / 12 + .5, 0, 1) * 255; m[c] = [x * cw, y * ch, round(w, 1), round(f.getlength(c) * k * sq, 1), round(l * k * sq, 1)]
    Image.fromarray(out).save(os.path.join(FO, 'glyphs.png'), optimize=True); json.dump(dict(w=out.shape[1], h=out.shape[0], cap=cap, left=6, top=20, reach=6, glyphs=m), open(os.path.join(FO, 'glyphs.json'), 'w'), separators=(',', ':')); print('glyphs', out.shape, os.path.getsize(os.path.join(FO, 'glyphs.png')))

def decals(font):
    """One sheet of 8 x 8 pictures: paintings for the cabinets, invented posters, parking and bus signs, newspapers. All drawn here."""
    C, K = 256, 3; sheet = Image.new('RGBA', (C * 8, C * 8), (120, 120, 116, 255)); rng = np.random.default_rng(3)
    def F(px, w=800): f = ImageFont.truetype(font, int(px * K)); f.set_variation_by_axes([w]); return f
    class Pic:
        def __init__(s, w, h, bg): s.w, s.h, s.i = w, h, Image.new('RGB', (w * K, h * K), bg); s.d = ImageDraw.Draw(s.i)
        def poly(s, p, c): s.d.polygon([(x * K, y * K) for x, y in p], c)
        def oval(s, x, y, a, b, c): s.d.ellipse([(x - a) * K, (y - b) * K, (x + a) * K, (y + b) * K], c)
        def rect(s, x, y, w, h, c, r=0): s.d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], r * K, c)
        def line(s, p, c, w): s.d.line([(x * K, y * K) for x, y in p], c, int(w * K), 'curve')
        def text(s, x, y, t, px, c, w=800, anchor='mm', fit=None, tall=1.):
            f = F(px, w); l = f.getlength(t); q = min(1, fit * K / l) if fit else 1; b = f.getbbox(t); im = Image.new('L', (int(l) + 8 * K, int(px * K * 1.5))); ImageDraw.Draw(im).text((4 * K, 0), t, 255, f); top, bot = b[1], b[3]; im = im.crop((0, top, im.width, bot)).resize((max(1, int(im.width * q)), max(1, int((bot - top) * tall)))); X = x * K - (im.width / 2 if anchor[0] == 'm' else 4 * K * q if anchor[0] == 'l' else im.width - 4 * K * q); s.i.paste(c, (int(X), int(y * K - im.height / 2)), im)
        def put(s, col, row, w=1, h=1): im = s.i.resize((C * w, C * h), Image.LANCZOS).convert('RGBA'); sheet.paste(im, (col * C, row * C))
    wavy = lambda y, a, f, p, w=256: [(x, y + a * np.sin(x / w * 2 * np.pi * f + p) + a * .4 * np.sin(x / w * 2 * np.pi * f * 2.3 + p * 2)) for x in range(0, w + 1, 4)]
    fill = lambda q, l, c, h=512: q.poly([(0, h), *l, (q.w, h)], c)
    # 0 poppies
    q = Pic(256, 512, (92, 142, 160)); fill(q, wavy(250, 14, 1, 0), (70, 112, 84)); fill(q, wavy(330, 12, 1.5, 2), (52, 92, 66))
    for k in range(26):
        x, y, r = rng.uniform(6, 250), 120 + k * 14, 13 + k * .62; q.line([(x, y), (x + rng.uniform(-14, 14), y + 120), (x + rng.uniform(-20, 20), 520)], (44, 84, 52), 3); c = [(214, 110, 32), (226, 138, 40), (198, 84, 28)][k % 3]
        for a in range(4): t = a * np.pi / 2 + k; q.oval(x + np.cos(t) * r * .55, y + np.sin(t) * r * .45, r * .72, r * .66, tuple(int(v * (.88 + a * .05)) for v in c))
        q.oval(x, y, r * .26, r * .24, (92, 48, 20))
    q.put(0, 0, 1, 2)
    # 1 the bridge in the fog
    q = Pic(256, 512, (232, 186, 128)); q.oval(180, 150, 46, 46, (242, 222, 170)); fill(q, wavy(300, 26, .8, 1), (124, 128, 140)); fill(q, wavy(352, 10, 1, 3), (74, 104, 122)); R = (176, 64, 40)
    for x, w, t in ((62, 20, 60), (204, 11, 190)): [q.rect(x - w, y0, w * .55, 520, R) or q.rect(x + w * .45, y0, w * .55, 520, R) for y0 in (t,)]; [q.rect(x - w, t + 12 + i * w * 3.2, w * 2, w * .8, R) for i in range(5)]
    q.line([(0, 250), (30, 170), (62, 66)], R, 5); q.line([(62, 66), (100, 230), (140, 292), (170, 280), (204, 194)], R, 4); q.line([(204, 194), (230, 260), (256, 300)], R, 3); q.poly([(0, 372), (256, 322), (256, 332), (0, 392)], R); fill(q, wavy(420, 20, 1.2, 4), (206, 208, 204)); fill(q, wavy(462, 16, 1.7, 1), (228, 227, 220)); q.put(1, 0, 1, 2)
    # 2 patchwork
    P = [(196, 84, 56), (222, 168, 70), (54, 98, 116), (226, 210, 178), (92, 132, 108), (126, 66, 92), (38, 58, 78)]; q = Pic(256, 512, (226, 210, 178))
    for y in range(8):
        for x in range(4): a, b, o = P[rng.integers(7)], P[rng.integers(7)], rng.integers(4); X, Y = x * 64, y * 64; q.rect(X, Y, 64, 64, a); q.poly([[(X, Y), (X + 64, Y), (X, Y + 64)], [(X, Y), (X + 64, Y), (X + 64, Y + 64)], [(X + 32, Y), (X + 64, Y + 32), (X + 32, Y + 64), (X, Y + 32)], [(X, Y + 64), (X + 64, Y + 64), (X + 32, Y)]][o], b)
    q.put(2, 0, 1, 2)
    # 3 two carp
    q = Pic(256, 512, (36, 92, 104)); [q.line(wavy(y, 7, 1.5, y), (62, 126, 134), 3) for y in range(20, 512, 30)]
    for cx, cy, s, c in ((96, 170, 1, (222, 100, 48)), (166, 356, -1, (232, 224, 208))):
        b = [(cx + s * 34 * np.sin(t * 3.2), cy - 120 + t * 240, 36 * np.sin(min(1, t * 1.15) * np.pi) ** .8 + 3) for t in np.linspace(0, 1, 40)]; q.poly([(b[-6][0], b[-6][1]), (b[-1][0] - 38, b[-1][1] + 34), (b[-1][0], b[-1][1] + 12), (b[-1][0] + 40, b[-1][1] + 38)], c); q.poly([(b[12][0] - 20, b[12][1]), (b[12][0] - 74, b[12][1] + 34), (b[18][0] - 20, b[18][1])], c); q.poly([(b[12][0] + 20, b[12][1]), (b[12][0] + 74, b[12][1] + 34), (b[18][0] + 20, b[18][1])], c); [q.oval(x, y, r, 9, c) for x, y, r in b]; d = (232, 224, 208) if s > 0 else (206, 76, 40); [q.oval(b[i][0] + o, b[i][1], r, r * .8, d) for i, o, r in ((10, 8, 15), (18, -8, 18), (27, 6, 12))]; q.oval(b[4][0] - 13, b[4][1] + 6, 3.4, 3.4, (20, 24, 26)); q.oval(b[4][0] + 13, b[4][1] + 6, 3.4, 3.4, (20, 24, 26))
    [q.oval(x, y, r, r * .8, (74, 128, 84)) or q.poly([(x, y), (x + r, y - r * .4), (x + r, y + r * .3)], (36, 92, 104)) for x, y, r in ((218, 90, 32), (34, 300, 38), (226, 470, 34), (40, 474, 24))]; q.put(3, 0, 1, 2)
    # 4 the row of painted houses
    q = Pic(256, 512, (150, 188, 204)); fill(q, wavy(190, 26, 1, 0), (122, 146, 164)); [q.rect(18 + i * 34, 210 - h, 26, 200, (104, 124, 144)) for i, h in enumerate((70, 116, 92, 150, 84, 126, 60))]
    for i, (a, b) in enumerate((((198, 126, 112), (238, 226, 206)), ((112, 146, 128), (232, 222, 190)), ((222, 182, 104), (244, 234, 212)), ((108, 128, 164), (232, 230, 224)))):
        x = i * 64; q.rect(x, 236, 62, 280, a); q.poly([(x - 2, 240), (x + 31, 176), (x + 64, 240)], b); q.poly([(x + 6, 236), (x + 31, 188), (x + 56, 236)], a); q.rect(x + 22, 208, 18, 22, (52, 58, 70)); q.rect(x, 236, 62, 7, b); q.rect(x, 330, 62, 7, b)
        for y in (256, 350): q.rect(x + 5, y, 34, 62, b); q.rect(x + 9, y + 5, 11, 50, (56, 66, 82)); q.rect(x + 24, y + 5, 11, 50, (56, 66, 82))
        q.rect(x + 43, 256, 14, 44, (56, 66, 82)); q.rect(x + 42, 352, 16, 76, b); q.rect(x + 45, 358, 10, 70, (110, 58, 44)); [q.rect(x + 40 - k * 2, 430 + k * 14, 22 + k * 2, 12, (188, 182, 170)) for k in range(6)]
    q.put(4, 0, 1, 2)
    # 5 leaves
    q = Pic(256, 512, (218, 146, 130))
    for k in range(17):
        x, y, t, s = rng.uniform(0, 256), rng.uniform(0, 512), rng.uniform(0, 6.3), rng.uniform(46, 84); c = [(36, 84, 66), (58, 112, 82), (96, 142, 100), (30, 66, 62)][k % 4]; f = lambda u, v: (x + (u * np.cos(t) - v * np.sin(t)) * s, y + (u * np.sin(t) + v * np.cos(t)) * s)
        for side in (1, -1):
            for j in range(6): u = -.8 + j * .3; w = .75 * np.sin((j + 1) / 7.2 * np.pi) + .12; q.poly([f(u, 0), f(u + .1, side * w * .7), f(u + .34, side * w), f(u + .36, side * w * .5), f(u + .3, 0)], c)
        q.line([f(-1, 0), f(1.1, 0)], tuple(min(255, v + 46) for v in c), 2.4)
    q.put(5, 0, 1, 2)
    # 6 the great wave of Ocean Beach
    q = Pic(256, 512, (236, 214, 178)); q.oval(74, 116, 44, 44, (208, 86, 56))
    for i, c in enumerate(((196, 206, 196), (128, 172, 176), (74, 130, 146), (42, 92, 116), (28, 64, 90))):
        l = wavy(196 + i * 62, 24, 1.25, i * 1.3); fill(q, l, c); [q.oval(x, y - 1, 7 + 5 * np.sin(x * .3), 6, (240, 238, 228)) for x, y in l[::3]]
    q.put(6, 0, 1, 2)
    # 7 the green parrots of Telegraph Hill
    q = Pic(256, 512, (226, 196, 110)); q.line([(-10, 210), (120, 226), (270, 190)], (92, 66, 48), 11); q.line([(-10, 420), (140, 404), (270, 430)], (92, 66, 48), 11); [q.oval(rng.uniform(0, 256), rng.uniform(0, 512), 10, 4, (104, 134, 76)) for _ in range(46)]
    for x, y, s in ((80, 206, 1), (178, 194, -1), (118, 392, -1)): f = lambda u, v: (x + u * s, y + v); q.poly([f(-10, -10), f(12, -6), f(6, 96), f(-8, 98)], (46, 100, 62)); q.oval(x, y - 40, 23, 42, (72, 138, 70)); q.poly([f(-20, -60), f(2, -34), f(-6, 14), f(-22, -16)], (48, 108, 66)); q.oval(x + 4 * s, y - 84, 19, 19, (190, 52, 40)); q.poly([f(18, -92), f(34, -82), f(20, -74)], (232, 214, 176)); q.oval(x + 9 * s, y - 88, 5, 5, (244, 240, 226)); q.oval(x + 10 * s, y - 88, 2.4, 2.4, (18, 18, 18))
    q.put(7, 0, 1, 2)
    # --- posters: nothing real is advertised
    def poster(n, bg, f): q = Pic(256, 512, bg); f(q); q.put(n, 2, 1, 2)
    def a(q): fill(q, wavy(200, 18, 1, 0), (150, 164, 172)); fill(q, wavy(260, 22, 1.3, 1), (186, 194, 196)); fill(q, wavy(330, 20, .9, 2), (222, 224, 220)); q.poly([(120, 60), (136, 60), (164, 330), (92, 330)], (60, 72, 84)); q.text(128, 392, 'FOG', 96, (38, 52, 66), 900, fit=220); q.text(128, 446, 'FESTIVAL', 42, (38, 52, 66), 700, fit=220); q.text(128, 484, 'BRING A SWEATER', 18, (84, 96, 108), 600)
    def b(q): q.oval(128, 214, 96, 74, (176, 112, 58)); [q.line([(70 + i * 38, 168), (92 + i * 38, 252)], (232, 200, 150), 7) for i in range(4)]; q.text(128, 74, 'STILL WARM', 40, (250, 240, 220), 900, fit=216); q.text(128, 362, 'SOURDOUGH', 44, (250, 240, 220), 900, fit=220); q.text(128, 404, 'FROM A 90 YEAR OLD JAR', 17, (240, 214, 180), 600); q.rect(56, 440, 144, 34, (236, 186, 90), 17); q.text(128, 457, 'BAKED HILLSIDE', 15, (70, 38, 22), 800)
    def c(q): q.poly([(128, 90), (212, 300), (128, 300)], (238, 232, 216)); q.poly([(118, 120), (118, 300), (56, 300)], (214, 92, 60)); q.poly([(44, 316), (212, 316), (180, 352), (70, 352)], (238, 232, 216)); [q.line(wavy(y, 5, 2, y), (150, 196, 206), 4) for y in (368, 384)]; q.text(128, 50, 'SMALL BOATS', 34, (238, 232, 216), 900, fit=222); q.text(128, 430, 'BIG BAY', 46, (238, 232, 216), 900, fit=200); q.text(128, 476, 'SAILING LESSONS AT THE COVE', 13, (190, 214, 220), 600)
    def d(q): [q.line([(-10, 330 - i * 46), (128, 250 - i * 46), (266, 330 - i * 46)], c2, 24) for i, c2 in enumerate(((206, 84, 52), (222, 140, 60), (232, 192, 96), (120, 158, 130), (64, 110, 126)))]; q.text(128, 400, 'TAKE THE HILL', 34, (244, 236, 216), 900, fit=220); q.text(128, 440, 'EVERYTHING IS DOWNHILL', 16, (222, 206, 176), 600); q.text(128, 462, 'AFTER THAT', 16, (222, 206, 176), 600)
    def e(q): [q.oval(128, 190, 110 - i * 19, 110 - i * 19, c2) for i, c2 in enumerate(((236, 224, 196), (190, 62, 66), (236, 224, 196), (190, 62, 66), (28, 34, 52)))]; q.text(128, 352, 'NIGHT', 66, (236, 224, 196), 900, fit=210); q.text(128, 406, 'NOODLES', 50, (236, 224, 196), 900, fit=210); q.text(128, 460, 'OPEN UNTIL THE FOG LIFTS', 14, (214, 170, 150), 600)
    def f(q): [q.rect(28 + (i % 5) * 42, 60 + (i // 5) * 56, 32, 44, P[(i * 3) % 7]) for i in range(25)]; q.text(128, 388, 'READ', 74, (30, 40, 46), 900, fit=200); q.text(128, 442, 'ON THE BUS', 32, (30, 40, 46), 700, fit=200); q.text(128, 480, 'YOUR LIBRARY CARD IS FREE', 13, (92, 96, 92), 600)
    def g(q): q.oval(128, 200, 80, 92, (68, 120, 78)); q.poly([(60, 180), (128, 80), (196, 180)], (52, 98, 64)); q.oval(100, 196, 12, 14, (240, 236, 220)); q.oval(156, 196, 12, 14, (240, 236, 220)); q.oval(102, 198, 5, 6, (22, 22, 22)); q.oval(154, 198, 5, 6, (22, 22, 22)); q.line([(98, 240), (128, 254), (158, 240)], (24, 52, 34), 6); q.text(128, 360, 'DO NOT FEED', 34, (34, 58, 42), 900, fit=214); q.text(128, 400, 'THE PARROTS', 34, (34, 58, 42), 900, fit=214); q.text(128, 446, 'THEY HAVE OPINIONS', 17, (74, 96, 78), 600)
    def h(q): [q.poly([(0, 300 - i * 34), (256, 190 - i * 34), (256, 212 - i * 34), (0, 322 - i * 34)], c2) for i, c2 in enumerate(((236, 220, 188), (226, 158, 72), (204, 92, 58)))]; q.oval(70, 330, 34, 34, (30, 32, 36)); q.oval(70, 330, 20, 20, (150, 156, 158)); q.oval(188, 330, 34, 34, (30, 32, 36)); q.oval(188, 330, 20, 20, (150, 156, 158)); q.line([(70, 330), (168, 318), (196, 214), (222, 206)], (124, 190, 62), 11); q.text(128, 420, 'LOOK BOTH WAYS', 28, (236, 230, 214), 900, fit=218); q.text(128, 460, 'THEN LOOK UPHILL', 18, (170, 186, 190), 600)
    for n, (bg, fn) in enumerate((((206, 212, 214), a), ((120, 58, 40), b), ((40, 92, 112), c), ((44, 58, 72), d), ((28, 34, 52), e), ((226, 216, 192), f), ((222, 206, 148), g), ((46, 62, 76), h))): poster(n, bg, fn)
    # --- plates, stretched to the square cell
    W = (226, 225, 218)
    def plate(col, row, bg, f): q = Pic(256, 256, bg); f(q); q.put(col, row)
    def clean(day, hrs):
        def f(q): c = (172, 34, 34); q.rect(5, 5, 246, 246, c, 10); q.rect(10, 10, 236, 236, W, 7); q.text(128, 30, 'NO PARKING', 26, c, 900, fit=214, tall=.8); q.text(128, 62, hrs[0], 40, c, 900, fit=150, tall=.75); q.text(128, 88, 'TO', 18, c, 800, tall=.75); q.text(128, 114, hrs[1], 40, c, 900, fit=150, tall=.75); q.text(128, 154, day, 46, c, 900, fit=206, tall=.75); q.rect(10, 182, 236, 64, c, 7); q.text(128, 201, 'STREET', 26, W, 900, fit=150, tall=.75); q.text(128, 227, 'CLEANING', 26, W, 900, fit=190, tall=.75)
        return f
    for n, (dy, hr) in enumerate((('TUESDAY', ('8 AM', '10 AM')), ('1ST & 3RD FRI', ('9 AM', '11 AM')), ('MONDAY', ('12 PM', '2 PM')), ('THURSDAY', ('6 AM', '8 AM')))): plate(n, 4, W, clean(dy, hr))
    def park(hours, sub):
        def f(q): c = (22, 104, 66); q.rect(5, 5, 246, 246, c, 10); q.rect(10, 10, 236, 236, W, 7); q.text(70, 84, hours, 130, c, 900, fit=92, tall=.8); q.text(172, 60, 'HOUR', 38, c, 900, fit=112, tall=.8); q.text(172, 104, 'PARKING', 30, c, 900, fit=122, tall=.8); q.text(128, 154, '9AM TO 6PM', 32, c, 900, fit=212, tall=.8); q.text(128, 188, 'MON THRU FRI', 26, c, 800, fit=204, tall=.8); q.text(128, 224, sub, 20, c, 800, fit=212, tall=.8)
        return f
    plate(4, 4, W, park('2', 'EXCEPT VEHICLES WITH AREA S PERMITS')); plate(5, 4, W, park('1', 'EXCEPT SUNDAYS'))
    def tow(q): c = (172, 34, 34); q.rect(5, 5, 246, 246, c, 10); q.rect(10, 10, 236, 236, W, 7); q.rect(10, 10, 236, 62, c, 7); q.text(128, 41, 'TOW AWAY', 40, W, 900, fit=200, tall=.8); q.text(128, 104, 'NO', 50, c, 900, tall=.8); q.text(128, 146, 'STOPPING', 46, c, 900, fit=208, tall=.8); q.text(128, 188, '4PM TO 6PM', 32, c, 900, fit=206, tall=.8); q.text(128, 224, 'MON THRU FRI', 24, c, 800, fit=200, tall=.8)
    def load(q): c = (150, 110, 20); q.rect(5, 5, 246, 246, (172, 34, 34), 10); q.rect(10, 10, 236, 236, W, 7); q.text(128, 50, 'NO PARKING', 32, (172, 34, 34), 900, fit=210, tall=.8); q.text(128, 104, 'LOADING', 48, (172, 34, 34), 900, fit=200, tall=.8); q.text(128, 146, 'ZONE', 48, (172, 34, 34), 900, fit=140, tall=.8); q.text(128, 206, '7AM TO 6PM', 32, (172, 34, 34), 900, fit=206, tall=.8)
    plate(6, 4, W, tow); plate(7, 4, W, load)
    def bus(q): R2 = (150, 40, 46); q.rect(0, 0, 256, 92, R2); q.rect(38, 14, 74, 58, W, 9); q.rect(44, 22, 62, 24, R2, 3); q.oval(56, 74, 8, 8, W); q.oval(94, 74, 8, 8, W); q.oval(58, 58, 4, 4, R2); q.oval(92, 58, 4, 4, R2); q.text(182, 46, 'BUS', 46, W, 900, fit=104)
    plate(0, 5, W, bus)
    def news(ti, bg, ink):
        def f(q):
            for i in range(6):
                x, y = (i % 3) * 85.3, (i // 3) * 128; b2 = (222, 218, 204) if i % 2 else bg; q.rect(x + 3, y + 5, 79, 118, b2); fg = ink if b2 == bg else (34, 34, 38); q.text(x + 42, y + 24, ti[i], 19, fg, 900, fit=70); q.rect(x + 10, y + 38, 64, 40, P[(i * 2 + len(ti[0])) % 7]); q.oval(x + 30 + i * 3, y + 58, 12, 12, P[(i + 3) % 7]); [q.rect(x + 10, y + 86 + j * 8, 64 - (j % 3) * 9, 3.4, tuple(int(v * .5 + w2 * .5) for v, w2 in zip(b2, fg))) for j in range(4)]
        return f
    plate(4, 5, (40, 46, 42), news(['THE HILL', 'FOG HORN', 'WEEKLY', 'BAY NOTES', 'RENTALS', 'EL SOL'], (178, 60, 44), W)); plate(5, 5, (40, 46, 42), news(['THE LEDGER', 'JOBS', 'TIDES', 'SUNSET', 'STAGE', 'HOMES'], (52, 86, 122), W)); plate(6, 5, (40, 46, 42), news(['NORTH SIDE', 'ARTS', 'THE CABLE', 'MERCADO', 'LISTEN', 'CARS'], (212, 160, 60), (30, 30, 34))); plate(7, 5, (40, 46, 42), news(['MORNING', 'THE PIER', 'BUY SELL', 'GARDEN', 'NIGHTS', 'NEWS'], (70, 110, 82), W))
    def one(s):
        def f(q): k = (24, 24, 26); q.rect(0, 0, 256, 256, W); q.rect(5, 14, 246, 228, k, 10); m = (lambda x: x) if s > 0 else (lambda x: 256 - x); q.poly([(m(14), 62), (m(182), 62), (m(182), 24), (m(246), 128), (m(182), 232), (m(182), 194), (m(14), 194)], W); q.text(m(104), 128, 'ONE WAY', 52, k, 900, fit=150, tall=2.1)
        return f
    plate(0, 6, W, one(1)); plate(1, 6, W, one(-1))
    # years of sun, tape and rain on everything
    a4 = np.asarray(sheet).astype(np.float32); n = ndimage.zoom(rng.random((40, 40)), 51.2, order=1)[:C*8, :C*8]; g2 = rng.random((C*8, C*8)); a4[..., :3] = a4[..., :3] * (.88 + .12 * n[..., None]) + (g2[..., None] - .5) * 7; Image.fromarray(np.clip(a4, 0, 255).astype(np.uint8)).save(os.path.join(FO, 'decals.webp'), quality=82, method=6); print('decals', os.path.getsize(os.path.join(FO, 'decals.webp')))

class Spots:
    """Things that stand on the pavement: ask for the nearest one, add more."""
    def __init__(s): s.g = collections.defaultdict(list)
    def add(s, x, z, v): s.g[int(x // 6), int(z // 6)].append((x, z, v))
    def near(s, x, z, r, ok=lambda v: True):
        b, n = None, r; i, j, m = int(x // 6), int(z // 6), int(r // 6) + 1
        for a in range(i - m, i + m + 1):
            for c in range(j - m, j + m + 1):
                for q in s.g.get((a, c), ()):
                    d = ((q[0] - x) ** 2 + (q[1] - z) ** 2) ** .5
                    if d < n and ok(q[2]): b, n = q, d
        return b
class Line:
    def __init__(s, p): s.p = p; s.l = np.cumsum(np.r_[0, np.hypot(*np.diff(p, axis=0).T)]); s.L = s.l[-1]
    def at(s, t): t = min(max(t, 0), s.L); j = min(max(np.searchsorted(s.l, t, 'right') - 1, 0), len(s.p) - 2); d = s.p[j+1] - s.p[j]; n = np.hypot(*d) or 1; return s.p[j] + d * ((t - s.l[j]) / n), d / n
right = lambda d: np.array([-d[1], d[0]])

def city():
    from s1_read import osm, dem, H_at
    from s4_buildings import buildings, road_cells
    from s5_things import things, Kerbs
    import s2_streets as S
    rng = np.random.default_rng(5); X = things(); P, E, _ = S.graph(); ctl = X['ctl']; H = dem(); B = [b for b in buildings() if not b['gone']]; _, ways, areas = osm(); G = lambda x, z: float(H_at(H, [x], [z])[0])
    for k, (e, (a, b)) in enumerate(zip(E, X['setb'])): e['sa'], e['sb'], e['k'], e['line'] = float(a), float(b), k, Line(e['p'])
    out = collections.defaultdict(list); [out[n].append((e, end)) for e in E if not e['tunnel'] for end, n in ((0, e['a']), (1, e['b']))]
    bt = STRtree([b['g'] for b in B]); rt = STRtree(road_cells()); trees = cKDTree(X['trees'][0]); hit = lambda t, p, d=0: np.isin(np.arange(len(p)), t.query(shapely.points(p), 'dwithin', d)[0] if d else t.query(shapely.points(p), 'intersects')[0])
    hoods = [(h['name'], shapely.union_all([shapely.make_valid(shapely.Polygon(np.stack(project(*np.array(r[0]).T[:2]), 1))) for r in h['the_geom']['coordinates']])) for h in json.load(gzip.open(os.path.join(RAW, 'hoods.json.gz')))]; ht = STRtree([g for _, g in hoods])
    mids = shapely.points([e['line'].at(e['len'] / 2)[0] for e in E]); [e.update(hood='') for e in E]
    for a, b in zip(*ht.query(mids, 'intersects')): E[a]['hood'] = hoods[b][0]
    # --- the props as the tiles have them, in the tiles' order
    idx = json.load(open(os.path.join(OUT, 'index.json'))); tiles = [tuple(t) for t in idx['tiles']]; pk, pp, pyaw, pv, start = [], [], [], [], {}; n = 0
    for t in tiles:
        a = unpack(os.path.join(OUT, 'tiles', f'{t[0]}_{t[1]}.bin'))[1]; m = len(a['p_kind']) if 'p_kind' in a else 0; start[t] = (n, m); n += m
        if m: pk.append(a['p_kind']); pp.append(a['p_pos'].reshape(-1, 2) / 50 + np.array(t) * T); pyaw.append(a['p_yaw'] / 65536 * 2 * np.pi); pv.append(a['p_var'])
    pk, pp, pyaw, pv = map(np.concatenate, (pk, pp, pyaw, pv)); print('props', len(pk)); spot = Spots(); [spot.add(x, z, (int(k), i)) for i, (k, (x, z)) in enumerate(zip(pk, pp)) if k != 9]
    style, vnode, vedge, varm = np.zeros(len(pk), np.uint8), np.zeros(len(pk), np.uint16), np.zeros(len(pk), np.uint16), np.zeros(len(pk), np.uint8)
    # --- whose signals: the same places as in s5
    exp = []
    for e in E:
        if e['bridge'] or e['tunnel'] or e['c'] in (0, 13): continue
        for end in (1, 0):
            if end == 0 and e['ow'] or not (c := ctl[e['b'] if end else e['a']]): continue
            sb = (e['sb'] if end else e['sa']) + 2.6
            if sb > e['line'].L - 2: continue
            q, d = e['line'].at(e['line'].L - sb if end else sb); d = d if end else -d; w = e['wr'] if end else e['wl']; r = right(d); s = q + r * (w + .65); n = e['b'] if end else e['a']; exp.append((*s, 0 if c == 2 else 1, 0, n, e['k'], 0))
            if c == 2: wide = e['wl'] + e['wr']; f = P[n] + d * (sb - .6) + r * (w + .65); own = w if e['ow'] and wide < 16 else w; exp.append((*f, 0, 1, n, e['k'], round(min(max(own - 2.6, 3.4), 8.5) * 10) if w > 7.2 and e['lanes'] >= 3 else 0))
    exp = np.array(exp); s = np.flatnonzero(pk < 2)
    # s5 may one day pull poles out of the roadway onto the nearest kerb: know them there too
    f = np.flatnonzero(hit(rt, exp[:, :2])); i, q, n, _, _ = Kerbs(S.road()).near(exp[f, :2], 16); alt = exp[f[i]].copy(); alt[:, :2] = q + n * .65; exp = np.concatenate([exp, alt]); d, j = cKDTree(exp[:, :2]).query(pp[s]); good = d < .15; print('signals and stops found', good.sum(), 'of', len(s)); vnode[s], vedge[s], varm[s] = exp[j, 4], exp[j, 5], exp[j, 6]; style[s] = np.where(good, 1, 0)
    # --- bus stops: which lines, whether there is a roof (1 no, 2 yes)
    nodes = osm()[0]; bs = [(project(x, z), t) for x, z, t in nodes if t.get('highway') == 'bus_stop']; s = np.flatnonzero(pk == 7); d, j = cKDTree(np.array([p for p, _ in bs])).query(pp[s]); lines, li = [''], {'': 0}
    for i, dd, k in zip(s, d, j):
        if dd > 11: continue
        t = bs[k][1]; style[i] = {'yes': 2, 'no': 1}.get(t.get('shelter'), 0); ref = t.get('ref', ''); vnode[i] = int(ref) if ref.isdigit() and int(ref) < 65536 else 0; r = ' '.join(re.sub(r'[^A-Z0-9 ]', '', q.strip().upper()) for q in t.get('route_ref', '').split(';') if len(q.strip()) < 5)
        if r not in li: li[r] = len(lines); lines.append(r)
        vedge[i] = li[r]
    print('lines at stops', len(lines), 'roofs', int((style[s] == 2).sum()), 'of', len(s))
    # --- which lamp
    et = STRtree([LineString(e['p']) for e in E]); L = np.flatnonzero(pk == LAMP); i, k = et.query_nearest(shapely.points(pp[L]), all_matches=False); lon, lat = unproject(pp[L][:, 0], pp[L][:, 1])
    for a, b in zip(i, k):
        nme, x, y = E[b]['name'], lon[a], lat[a]; style[L[a]] = GOLD if nme == 'Market Street' and x > -122.4362 else TWIN if nme == 'The Embarcadero' or 37.7866 < y < 37.7893 and -122.4087 < x < -122.4058 else PAGODA if nme == 'Grant Avenue' and 37.7903 < y < 37.7986 else COBRA
    W, Q, N = [], [], []           # wires, poles, name blades
    wire = lambda t, a, b: W.append((t, a[0], a[1], a[2], b[0], b[1], b[2]))          # a and b are (x, z, y)
    def free(p, r=.55): return not spot.near(p[0], p[1], r) and trees.query(p)[0] > .8
    def pole(kind, p, yaw, var=0, along=None):
        """Puts a pole near p, moved along the street if something stands there. None if there is no room."""
        c = np.array([p + (along if along is not None else 0) * s for s in ((0, .9, -.9, 1.8, -1.8, 2.8, -2.8) if along is not None else (0,))]); bad = hit(bt, c, .12) | hit(rt, c, .1)
        for q, b in zip(c, bad):
            if not b and free(q): Q.append((kind, q[0], q[1], yaw, var)); spot.add(q[0], q[1], (100 + kind, len(Q) - 1)); return q
        return None
    # --- trolley and streetcar: contact wires, spans, poles
    def inside(e, r):
        if len(r) == 1: return True
        x, y = unproject(*e['line'].at(e['len'] / 2)[0]); b = r[1:] + (-9e9, 9e9, 0, 90)[len(r) - 1:]; return b[0] < x < b[1] and b[2] < y < b[3]
    rules = collections.defaultdict(list); [rules[r[0]].append(r) for r in TROLLEY]
    for e in E: e['tro'] = not e['tunnel'] and not e['bridge'] and e['c'] != 13 and e['c'] != 9 and any(inside(e, r) for r in rules.get(e['name'], ()))
    rail = [Line(shapely.get_coordinates(LineString(p).simplify(.12))) for _, _, p, t in ways if t.get('railway') in ('tram', 'light_rail') and t.get('tunnel', 'no') == 'no' and t.get('gauge') == '1435' and t.get('service') not in ('yard', 'spur') and t.get('bridge', 'no') == 'no']; rail = [r for r in rail if r.L > 6]
    street = [e for e in E if (e['tro'] or e['rail'] == 1) and not e['tunnel'] and not e['bridge'] and e['c'] not in (0, 13)]; print('km of wire: trolley', sum(e['len'] for e in E if e['tro']) / 1e3, 'rail', sum(r.L for r in rail) / 1e3)
    def lanes(e):
        """Middle of each pair of wires, metres right of the line, with the way it is driven."""
        if e['c'] == 8: return [(0., 1)] if e['ow'] else [(1.7, 1), (-1.7, -1)]
        return [(max(1.7, e['wr'] - 4.), 1)] + ([] if e['ow'] else [(-max(1.7, e['wl'] - 4.), -1)])
    st = []
    for e in street:
        a, b = e['sa'] + 5.5, e['line'].L - e['sb'] - 5.5; s = list(np.arange(a + 6, b, GAP)) if b - a > 8 else []
        if not s and b - a > 4: s = [(a + b) / 2]
        e['st'] = s; st += [(e, t) for t in s]
    C = np.array([np.r_[e['line'].at(t)] for e, t in st]); far = np.arange(1, 53) * .5; R = np.stack([-C[:, 3], C[:, 2]], 1); reach = {}
    for sg in (1, -1): p = (C[:, None, :2] + R[:, None] * sg * far[None, :, None]).reshape(-1, 2); reach[sg] = hit(rt, p).reshape(len(C), -1)
    seen = Spots(); nspan = 0
    for k, (e, t) in enumerate(st):
        c, d, r = C[k, :2], C[k, 2:], R[k]; ends = []; w = []
        for sg in (1, -1):
            o = reach[sg][k]; own = e['wr'] if sg > 0 else e['wl']; off = np.flatnonzero(~o); g = off[0] if len(off) else 52; h = own if g * .5 > own + 2.5 or g * .5 < own - 2.5 else own
            nxt = np.flatnonzero(o[g:]);
            if e['ow'] and len(nxt) and nxt[0] <= 15 and g * .5 <= own + 2.5: q = g + nxt[0]; run = np.flatnonzero(~o[q:]); m = run[0] if len(run) else 0; h = (q + m) * .5 if 6 <= m <= 30 else h
            w.append(h)
        m = c + r * (w[0] - w[1]) / 2
        if seen.near(m[0], m[1], 19, lambda v: abs(v @ r) > .8): continue
        for sg, h in zip((1, -1), w):
            p = c + r * sg * (h + .6); old = spot.near(p[0], p[1], 4.2, lambda v: v[0] in (LAMP, 100 + STEEL))
            if old:
                ends.append(np.array(old[:2]));
                if old[2][0] == LAMP and style[old[2][1]] == COBRA: style[old[2][1]] = STEELLAMP
            else:
                q = pole(STEEL, p, np.arctan2(-r[0] * sg, -r[1] * sg), 0, d); ends.append(q)
        if ends[0] is None or ends[1] is None: continue
        seen.add(m[0], m[1], r); nspan += 1; e.setdefault('held', []).append(t); A, Z = ends; ya, yz = G(*A) + 7.1, G(*Z) + 7.1; gm = G(*c) + 5.95; f = np.hypot(*(c - A)) / max(np.hypot(*(Z - A)), 1); low = gm - (ya + (yz - ya) * f)
        # the span hangs in three straight pieces, held down by what it carries
        l = np.hypot(*(Z - A)); at = [A + (Z - A) * q for q in (.3, .7)]; y3 = [max(G(*q) + 5.95, 0) for q in at]; wire(SPAN, (*A, ya), (*at[0], y3[0])); wire(SPAN, (*at[0], y3[0]), (*at[1], y3[1])); wire(SPAN, (*at[1], y3[1]), (*Z, yz))
        if e['tro']:
            for o, _ in lanes(e): p = c + r * o; f = np.clip(((p - A) @ (Z - A)) / l ** 2, 0, 1); y = np.interp(f, [0, .3, .7, 1], [ya, *y3, yz]); g = G(*p) + 5.5; wire(HANG, (*(p - r * .3), g + .1), (*(p + r * .3), g + .1)); wire(HANG, (*p, y), (*p, g + .1))
    print('spans', nspan)
    runs = {}                      # where the wires of an edge begin and end: (edge, way) -> in and out
    for e in E:
        if not e['tro']: continue
        l = e['line']; a, b = min(e['sa'] + .5, l.L / 2), max(l.L - e['sb'] - .5, l.L / 2); s = sorted({a, b, *[t for t in e.get('held', []) if a < t < b], *[t for t in l.l[1:-1] if a < t < b]}); s = [t for i, t in enumerate(s) if i == 0 or t - s[i-1] > .4 or t == b]
        while (g := [i for i in range(1, len(s)) if s[i] - s[i-1] > 40]): s.insert(g[0], (s[g[0]] + s[g[0]-1]) / 2)
        for o, way in lanes(e):
            q = [(l.at(t)[0] + right(l.at(t)[1]) * o, l.at(t)[1]) for t in s]
            for (u, du), (v, dv) in zip(q, q[1:]):
                for h in (-.3, .3): x, y = u + right(du) * h, v + right(dv) * h; wire(CONTACT, (*x, G(*x) + 5.5), (*y, G(*y) + 5.5))
            first, last = (q[0], q[-1]) if way > 0 else (q[-1], q[0]); runs[e['k'], way] = (first[0], first[1] * way, last[0], last[1] * way)
    turns = 0
    for n, es in out.items():
        es = [x for x in es if x[0]['tro']]
        if len(es) < 2: continue
        inn = [(e, runs[e['k'], w]) for e, end in es for w in (1, -1) if (e['k'], w) in runs and (w > 0) == (end == 1)]; ou = [(e, runs[e['k'], w]) for e, end in es for w in (1, -1) if (e['k'], w) in runs and (w > 0) == (end == 0)]
        for e, r1 in inn:
            for f, r2 in ou:
                if e is f: continue
                u, du, v, dv = r1[2], r1[3], r2[0], r2[1]; c = du @ dv; l = np.hypot(*(v - u))
                if l < .3 or l > 45 or c < -.35 or c < .75 and (e['name'] == f['name'] or hsh(f'{n}{e["k"]}{f["k"]}') < .35): continue
                m = 1 if c > .97 else 5; q = [u * (1-t)**3 + (u + du * l * .4) * 3*t*(1-t)**2 + (v - dv * l * .4) * 3*t*t*(1-t) + v * t**3 for t in np.linspace(0, 1, m + 1)]; turns += c < .75; dd = [du, *[(q[i+1] - q[i-1]) / (np.hypot(*(q[i+1] - q[i-1])) or 1) for i in range(1, m)], dv]
                for i in range(m):
                    for h in (-.3, .3): x, y = q[i] + right(dd[i]) * h, q[i+1] + right(dd[i+1]) * h; wire(CONTACT, (*x, G(*x) + 5.5), (*y, G(*y) + 5.5))
        # where two of these streets cross, a net of spans between the corners holds the curves up
        if len({e['name'] for e, _ in es}) > 1 and ctl[n] == 2:
            c = []
            for x, z in corners(out[n], P[n], 2.1):
                old = spot.near(x, z, 9., lambda v: v[0] in (LAMP, 100 + STEEL)); q = np.array(old[:2]) if old else pole(STEEL, np.array([x, z]), 0.)
                if q is not None: c.append(q)
            for i in range(len(c)):
                for j in range(i):
                    a, b = c[i], c[j]; m = (a + b) / 2
                    if np.hypot(*(a - b)) < 60: y = max(G(*m) + 6.0, 0); wire(SPAN, (*a, G(*a) + 7.2), (*m, y)); wire(SPAN, (*m, y), (*b, G(*b) + 7.2))
    print('turns', turns)
    mid = [m for g in seen.g.values() for m in g]; sk = cKDTree(np.array([m[:2] for m in mid])); allr = STRtree([LineString(r.p) for r in rail]); own = Spots(); np_ = 0
    for ri, r in enumerate(rail):
        s = sorted({0., r.L, *r.l[1:-1], *np.arange(17, r.L - 5, 17)}); s = [t for i, t in enumerate(s) if i == 0 or t - s[i-1] > 1 or t == r.L]; q = [r.at(t)[0] for t in s]
        for u, v in zip(q, q[1:]): wire(CONTACT, (*u, G(*u) + 5.5), (*v, G(*v) + 5.5))
        for t in np.arange(min(8, r.L / 2), r.L, 17):
            c, d = r.at(t)
            if sk.query(c)[0] < 24 or own.near(c[0], c[1], 27): continue
            n = right(d); side = None
            for k in allr.query(Point(*c), 'dwithin', 7.5):
                if k == ri: continue
                q = shapely.shortest_line(Point(*c), LineString(rail[k].p)); v = np.asarray(q.coords[1]) - c; h = np.hypot(*v)
                if h > 2.6 and abs(v @ d) < 1: side = v; break
            p = c + side / 2 if side is not None and np.hypot(*side) > 2.9 else c + n * 2.4
            if hit(rt, p[None], .05)[0] or hit(bt, p[None], .2)[0] or not free(p, .5): continue
            Q.append((STEEL, p[0], p[1], np.arctan2(d[0], d[1]), 1)); spot.add(p[0], p[1], (100 + STEEL, 0)); own.add(p[0], p[1], 0); g = G(*p); np_ += 1
            for w in ([c, c + side] if side is not None else [c]): wire(ARM, (*p, g + 6.3), (*w, G(*w) + 6.0)); wire(HANG, (*w, G(*w) + 6.0), (*w, G(*w) + 5.52))
    print('poles between tracks', np_)
    # --- wooden poles down one side of the street, and what hangs from them
    ends = {}; drops = []; nw = 0
    for e in E:
        o = OVERHEAD.get(e['hood'], 0); known = next((w for w in WIRED if w[0] == e['name'] and w[1] < e['line'].at(e['len'] / 2)[0][0] < w[2]), None)
        if known is None and (not o or not e['name'] or e['tro'] or e['rail'] == 1 or e['bridge'] or e['tunnel'] or e['c'] not in (3, 4, 5, 6) or hsh(e['name'] + e['hood']) > o or e['wl'] + e['wr'] > 21 and e['ow']): continue
        l = e['line']; v = e['p'][-1] - e['p'][0]; flip = -1 if (v[0] < -abs(v[1]) * .02 or abs(v[0]) <= abs(v[1]) * .02 and v[1] < 0) else 1; sg = flip * (1 if hsh(e['name']) < .5 else -1) if known is None else int(np.sign(right(l.at(l.L / 2)[1]) @ known[3])); a, b = e['sa'] + 5.5, l.L - e['sb'] - 5.5; prev = None
        if b - a < 8: continue
        for t in np.arange(a + 6, b, GAP):
            c, d = l.at(t); r = right(d); p = c + r * sg * ((e['wr'] if sg > 0 else e['wl']) + .6); old = spot.near(p[0], p[1], .5, lambda v: v[0] == LAMP); yaw = np.arctan2(-r[0] * sg, -r[1] * sg)
            if old: style[old[2][1]] = WOODLAMP; q = np.array(old[:2])
            else: q = pole(WOOD, p, yaw, int(rng.random() < .3) + 2 * int(rng.random() < .35), d)
            if q is None: continue
            nw += 1; y = G(*q)
            if prev is not None: wire(BUNDLE, (*prev[0], prev[1]), (*q, y))
            else: ends.setdefault((e['a'], e['name'], flip * sg), []).append((q, y))
            prev = (q, y); wide = e['wl'] + e['wr']
            for s, m in ((1, 2), (-1, 2)):
                for z in rng.choice([-13, -8, -4, 4, 8, 13], m, replace=False): drops.append((*q, y + (8.4 if s > 0 else 8.7), *(q + d * z + r * sg * (4 if s > 0 else -(wide + 5)))))
        if prev is not None: ends.setdefault((e['b'], e['name'], flip * sg), []).append(prev)
    for v in ends.values():
        for (p, a), (q, b) in zip(v, v[1:]):
            if 1 < np.hypot(*(p - q)) < 78: wire(BUNDLE, (*p, a), (*q, b))
    D = np.array(drops); pts = shapely.points(D[:, 3:5]); i, k, d = (lambda r: (r[0][0], r[0][1], r[1]))(bt.query_nearest(pts, max_distance=11, return_distance=True, all_matches=False)); got = set(); nd = 0
    for a, b in zip(i, k):
        if B[b]['kind'] in (9, 10) or B[b]['h'] < 4 or (b, D[a, 0]) in got: continue
        got.add((b, D[a, 0])); x, z = shapely.shortest_line(pts[a], B[b]['g'].exterior).coords[1]; h = np.hypot(x - D[a, 0], z - D[a, 1])
        if h < 2.5 or h > 34 or rng.random() < .22: continue
        wire(DROP, D[a, :3], (x, z, min(B[b]['lo'] + min(B[b]['h'] - .4, 5.6 + rng.random() * 1.6), D[a, 2] + .5))); nd += 1
    print('wooden poles', nw, 'drops', nd)
    # --- street names: real numbers of the houses give the hundred of each block
    num = collections.defaultdict(list)
    for _, g, t in areas:
        if 'addr:housenumber' in t and 'addr:street' in t and (m := re.match(r'\d+', t['addr:housenumber'])): c = g.centroid; num[t['addr:street']].append((c.x, c.y, int(m.group())))
    num = {k: (np.array(v), cKDTree(np.array(v)[:, :2])) for k, v in num.items()}
    def hundred(e):
        if 'hun' in e: return e['hun']
        v = num.get(e['name']); h = 0
        if v:
            c = [int(v[0][q, 2]) // 100 * 100 for t in np.arange(min(10, e['len'] / 2), e['len'], 20) for q in v[1].query_ball_point(e['line'].at(t)[0], 32)]
            if c: h = collections.Counter(c).most_common(1)[0][0]
            else: d, q = v[1].query(e['line'].at(e['len'] / 2)[0]); h = int(v[0][q, 2]) // 100 * 100 if d < 130 else 0
        e['hun'] = h; return h
    names, ni = [], {}
    def name(s):
        if s not in ni:
            w = s.replace('é', 'e').split(' '); suf = SUFFIX.get(w[-1], '') if len(w) > 1 and w[0] != 'Avenue' else ''; main = ' '.join(w[:-1] if suf else w).upper(); main = main.replace('JUNIOR', 'JR').replace('DOCTOR ', 'DR '); ni[s] = len(names); names.append([re.sub(r'[^A-Z0-9 \'.\-()&/]', '', main), suf])
        return ni[s]
    done = Spots(); nc = 0
    for n, es in out.items():
        es = [(e, end) for e, end in es if e['c'] not in (0, 1, 8, 13) and e['name'] and not e['bridge'] and not e['name'].endswith(('Freeway', 'Tunnel', 'Transit', 'Offramp'))]
        if len({e['name'] for e, _ in es}) < 2 or len(es) < 3: continue
        c = corners(es, P[n], 1.35, True); m = len(c)
        if not m: continue
        first = int(hsh(str(n)) * m); pick = [first] if len(es) < 4 else sorted({first, (first + 2) % m}) if m > 2 else list(range(m)); put = 0
        for x, z, e1, e2, d1, d2 in [c[i] for i in pick]:
            if e1['name'] == e2['name'] or done.near(x, z, 9): continue
            old = spot.near(x, z, 4.6, lambda v: v[0] in (SIGNAL, STOP)); h = 3.97; kind = 1
            if old: q = np.array(old[:2]); kind = 1 if old[2][0] == SIGNAL else 2; h = 3.97 if kind == 1 else 3.12
            else: q = pole(POST, np.array([x, z]), 0.); h = 2.95; kind = 0
            if q is None: continue
            done.add(x, z, 0); put = 1
            for lv, (e, d) in enumerate(((e1, d1), (e2, d2))): N.append((q[0], q[1], h + lv * .245, np.arctan2(d[0], d[1]), name(e['name']), hundred(e), kind))
        nc += put
    # the large ones on the arms over wide streets show the street that is crossed
    for i in np.flatnonzero(varm > 0):
        e = E[vedge[i]]; n = vnode[i]; o = [f for f, _ in out[n] if f['name'] and f['name'] != e['name'] and f['c'] not in (0, 13)]
        if o: N.append((pp[i][0], pp[i][1], 5.25, pyaw[i], name(max(o, key=lambda f: f['wl'] + f['wr'])['name']), 0, 3))
    print('crossings with names', nc, 'blades', len(N), 'names', len(names))
    # --- parking meters where most of the fronts are shops, news racks near busy corners
    shop = STRtree([b['g'] for b in B if b['trade'] > 0]); nm = 0; busy = {'Financial District', 'Downtown / Union Square', 'Chinatown', 'North Beach', 'South of Market', 'Civic Center', 'Lower Nob Hill', 'Nob Hill', 'Castro', 'Mission', 'Fishermans Wharf', 'Marina', 'Japantown', 'Haight Ashbury', 'Hayes Valley', 'Polk Gulch', 'Tenderloin', 'Northern Waterfront', 'South Beach'}
    core = {'Financial District', 'Downtown / Union Square', 'Civic Center', 'Chinatown', 'Lower Nob Hill', 'Fishermans Wharf', 'Hayes Valley', 'Northern Waterfront'}
    for e in E:
        if e['bridge'] or e['tunnel'] or e['c'] not in (2, 3, 4, 5, 6) or not e['name'] or e['name'] in ('Market Street', 'The Embarcadero'): continue
        l = e['line']; a, b = e['sa'] + 6.5, l.L - e['sb'] - 5; spare = e['wl'] + e['wr'] - e['lanes'] * 3. - (1.7 if e['bike'] else 0) - (3 if e['rail'] == 1 and e['lanes'] < 3 else 0); sides = [1, -1] if spare >= 3.8 else [1] if spare >= 1.9 else []
        if b - a < 14: continue
        for sg in sides:
            w = e['wr'] if sg > 0 else e['wl']; t = np.arange(a, b, 6.4); q = np.array([np.r_[l.at(s)] for s in t]); r = np.stack([-q[:, 3], q[:, 2]], 1) * sg; f = hit(shop, q[:, :2] + r * (w + e['sw'] + 3), 2.5).mean()
            if f < (.08 if e['hood'] in core else .3): continue
            for c, n, d in zip(q[:, :2], r, q[:, 2:]):
                if rng.random() < .9 and not spot.near(c[0] + n[0] * w, c[1] + n[1] * w, 15, lambda v: v[0] == 7) and not spot.near(c[0] + n[0] * w, c[1] + n[1] * w, 4.5, lambda v: v[0] == 3) and pole(METER, c + n * (w + .42), np.arctan2(-d[0], -d[1]) if sg > 0 else np.arctan2(d[0], d[1]), int(rng.random() < .25)) is not None: nm += 1
    nn = 0
    for n, es in out.items():
        if ctl[n] != 2 or not es or es[0][0]['hood'] not in busy or hsh(f'n{n}') > .3: continue
        e, end = es[int(hsh(f'e{n}') * len(es))]
        if e['c'] in (0, 1, 8, 9, 13) or e['line'].L < 50 or e['sw'] < 3.4: continue
        t = (e['sa'] if end == 0 else e['sb']) + 9; c, d = e['line'].at(t if end == 0 else e['line'].L - t); r = right(d); nn += pole(NEWS, c + r * (e['wr'] + .75), np.arctan2(r[0], r[1]), int(rng.integers(8)), d) is not None
    print('meters', nm, 'news racks', nn, 'poles', collections.Counter(q[0] for q in Q), 'wires', collections.Counter(w[0] for w in W))
    # --- pack, tile by tile
    Q += [(PARKLAMP, *p, 0) for p in x_lamps.posts(np.array([q[1:3] for q in Q]))]
    W, Q, N = np.array(W), np.array(Q), np.array(N); have = set(tiles); W = W[np.hypot(W[:, 1] - W[:, 4], W[:, 2] - W[:, 5]) + abs(W[:, 3] - W[:, 6]) > .05]
    def cut(x, z): t = np.stack([np.floor(x / T), np.floor(z / T)], 1).astype(int); o = np.lexsort((t[:, 1], t[:, 0])); d = collections.defaultdict(list); [d[tuple(t[i].tolist())].append(i) for i in o]; return d
    cw, cq, cn = cut((W[:, 1] + W[:, 4]) / 2, (W[:, 2] + W[:, 5]) / 2), cut(Q[:, 1], Q[:, 2]), cut(N[:, 0], N[:, 1]); run, ow, oq, on = [], [], [], []
    for t in tiles: run.append([*t, *start[t], len(ow), len(cw.get(t, ())), len(oq), len(cq.get(t, ())), len(on), len(cn.get(t, ()))]); ow += cw.get(t, []); oq += cq.get(t, []); on += cn.get(t, [])
    run = np.array(run); lw, lq, ln = np.repeat(run[:, :2], run[:, 5], 0) * T, np.repeat(run[:, :2], run[:, 7], 0) * T, np.repeat(run[:, :2], run[:, 9], 0) * T; W, Q, N = W[ow], Q[oq], N[on]; s16 = lambda v: np.clip(np.round(v * 50), -32767, 32767).astype(np.int16); u16 = lambda v: np.clip(np.round(v), 0, 65535).astype(np.uint16); turn = lambda a: (np.round((a % (2 * np.pi)) / (2 * np.pi) * 65536).astype(np.int64) % 65536).astype(np.uint16)
    # columns apart and differences packed well
    arr = dict(run=run.astype(np.int32).ravel(), v_style=style, v_node=vnode, v_edge=vedge, v_arm=varm, w_t=W[:, 0].astype(np.uint8), w_ax=s16(W[:, 1] - lw[:, 0]), w_az=s16(W[:, 2] - lw[:, 1]), w_ay=u16(W[:, 3] * 50), w_bx=s16(W[:, 4] - W[:, 1]), w_bz=s16(W[:, 5] - W[:, 2]), w_by=s16(W[:, 6] - W[:, 3]),
        q_k=Q[:, 0].astype(np.uint8), q_x=s16(Q[:, 1] - lq[:, 0]), q_z=s16(Q[:, 2] - lq[:, 1]), q_yaw=turn(Q[:, 3]), q_v=Q[:, 4].astype(np.uint8), n_x=s16(N[:, 0] - ln[:, 0]), n_z=s16(N[:, 1] - ln[:, 1]), n_h=np.round(N[:, 2] * 40).astype(np.uint8), n_yaw=turn(N[:, 3]), n_name=N[:, 4].astype(np.uint16), n_num=N[:, 5].astype(np.uint16), n_k=N[:, 6].astype(np.uint8))
    size = pack(os.path.join(FO, 'city.bin'), dict(names=names, lines=lines, glyphs=json.load(open(os.path.join(FO, 'glyphs.json')))), arr); print('city.bin', size / 1e6, 'MB')

def corners(es, at, off, full=False):
    """Spots on the pavement between neighbouring streets of a crossing: off metres behind both kerbs."""
    v = []
    for e, end in es:
        l = e['line']; q, _ = l.at(min(9, l.L) if end == 0 else l.L - min(9, l.L)); d = q - (l.p[0] if end == 0 else l.p[-1]); d = d / (np.hypot(*d) or 1); wl, wr = (e['wl'], e['wr']) if end == 0 else (e['wr'], e['wl']); v.append((np.arctan2(d[1], d[0]), d, wl, wr, e))
    v.sort(key=lambda t: t[0]); r = []
    for i in range(len(v)):
        a, b = v[i], v[(i + 1) % len(v)]; g = (b[0] - a[0]) % (2 * np.pi)
        if len(v) < 2 or not .6 < g < 2.55: continue
        s = np.sin(g); p = at + a[1] * ((b[2] + off) / s) + b[1] * ((a[3] + off) / s)          # going round with x to y (clockwise seen from above): right side of a, left side of b
        r.append((p[0], p[1], a[4], b[4], a[1], b[1]) if full else (p[0], p[1]))
    return r
if __name__ == '__main__':
    todo = sys.argv[1:] or ['city']
    if todo[0] == 'glyphs': glyphs(todo[1])
    if todo[0] == 'decals': decals(todo[1])
    if 'city' in todo: city()
