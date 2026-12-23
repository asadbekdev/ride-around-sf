""".venv/bin/python tools/cars/atlas.py   one picture for all cars -> raw/cars/atlas.png + per-cell roughness/metal/paint for make.py. RGB = colour, or shade where there is paint; alpha 128..255 = how much paint."""
import os, sys, io, json, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(__file__)); from spec import *
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); OUT = os.path.join(R, 'raw', 'cars'); os.makedirs(OUT, exist_ok=True); cache = {}
def image(uid, n):
    if uid not in cache:
        f = [p for p in os.listdir(f'{R}/raw/models') if p.startswith(uid) and p.endswith('.glb')][0]; d = open(f'{R}/raw/models/{f}', 'rb').read(); k = struct.unpack('<I', d[12:16])[0]; cache[uid] = json.loads(d[20:20+k]), d[28+k:]
    j, b = cache[uid]; v = j['bufferViews'][j['images'][n]['bufferView']]; o = v.get('byteOffset', 0); return Image.open(io.BytesIO(b[o:o + v['byteLength']]))
W, H = 4096, 2048; rgb = np.zeros((H, W, 3), np.float32); paint = np.zeros((H, W), np.float32); info = {}
def flat(shade, mask, k=20):
    """Takes the painter's soft shadows out of a shade and leaves the gaps between panels."""
    m = mask.astype(np.float32); s = nd.gaussian_filter(np.where(mask, shade, 0), k) / np.maximum(nd.gaussian_filter(m, k), 1e-3); s = np.maximum(s, nd.median_filter(np.where(mask, shade, 0), 9)); return np.clip(shade / np.maximum(s, .05), .12, 1.06)
for name, (uid, n, x, y, w, h, how, o) in CELLS.items():
    im = np.asarray(image(uid, n).convert('RGB'), np.float32); S = im.shape[0]; mr = np.asarray(image(uid, o['mr']).convert('RGB').resize((S, S)), np.float32) if o.get('mr') is not None else None
    lum = im @ np.array([.3, .59, .11], np.float32); mask = np.zeros((S, S), bool); out = im.copy()
    if o.get('wipe'): a, b, c, d = [int(v / w * S) for v in o['wipe']]; im[b:d, a:c] = np.median(im[b:d, a - (c - a):a], (0, 1)); out = im.copy()      # an emblem painted on
    if how == 'mr': mask = (mr[..., 1] < 75) & (mr[..., 2] < 40); med = np.median(lum[mask]); shade = flat(lum / med, mask)
    if how == 'hue':
        shade = np.zeros((S, S), np.float32)
        for c in o['keep']:
            c = np.array(c, np.float32); s = im @ c / (c @ c); r = np.linalg.norm(im - s[..., None] * c, axis=-1) / np.linalg.norm(c); m = (r < .3) & (s > .16) & ((im.max(-1) - im.min(-1)) > .33 * im.max(-1)); med = np.median(s[m & (s > .4)]) if (m & (s > .4)).any() else 1; shade = np.where(m & ~mask, s / med, shade); mask |= m
        mask = nd.binary_closing(mask, iterations=2); shade = np.where(mask, nd.grey_closing(shade, 5), 0); shade = np.where(mask, np.minimum(shade, nd.median_filter(shade, 5)) , 0); g = nd.binary_dilation(mask, iterations=1); shade = flat(shade, mask)
    if how == 'light': mask = (im.min(-1) > 95) & (mr[..., 1] < 110) & ((im.max(-1) - im.min(-1)) < 40); yy, xx = np.mgrid[:S, :S] / S; mask &= ~((xx > .76) & (yy < .23)) & ~((xx > .7) & (yy > .33) & (yy < .6) & (lum < 110)); med = np.median(lum[mask]); nm = np.asarray(image(uid, o['n']).convert('RGB'), np.float32) / 127.5 - 1; e = np.hypot(nm[..., 0], nm[..., 1]); e = np.abs(e - nd.gaussian_filter(e, 9)); shade = flat(lum / med, mask) * np.clip(1.08 - e * 2.6, .3, 1)
    if how == 'bus':       # (no longer used) the blue band becomes red-orange, the rest stays white and grey
        b = np.clip((im[..., 2] - im[..., 0]) / 90, 0, 1)[..., None]; v = (lum / 80)[..., None]; out = im * (1 - b) + b * np.array([206, 66, 30], np.float32) * np.clip(v, .3, 1.25)
        out = np.clip(out, 0, 226)
    if name in ('ucb', 'zbottom', 'tbottom', 'inside', 'hinside'): out = np.clip(out * 1.35 + 8, 0, 235)
    if name in ('krim', 'ztyre', 'atyre', 'ttyre') or name.startswith('w'): out = np.clip(out, 26, 205)     # rubber is grey, not black
    if how in ('mr', 'hue', 'light'): out = np.where(mask[..., None], np.clip(shade, 0, 1)[..., None] * 215, out)
    sm = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.LANCZOS)); rgb[y:y+h, x:x+w] = np.stack([sm(out[..., k]) for k in range(3)], -1); paint[y:y+h, x:x+w] = np.clip(sm(mask * 1.), 0, 1)
    np.savez(f'{OUT}/cell_{name}.npz', paint=mask, mr=mr[::4, ::4].astype(np.uint8) if mr is not None else np.zeros(0), lum=lum[::2, ::2].astype(np.uint8), rgb=im[::4, ::4].astype(np.uint8)); info[name] = [x / W, y / H, w / W, h / H]
# --- flat colours: number 0 is paint
sw = [('paint', None)]
def swatch(c):
    for i, (k, _) in enumerate(sw):
        if k == str(c): return
    sw.append((str(c), c))
for c in CARS:
    for _, r in c.get('rules', []):
        if r.get('sw') and r['sw'] != 'paint': swatch(tuple(r['sw']))
swatch((.17, .165, .16)); [swatch(tuple(m[1])) for k, m in MAT.items() if m[1] != 'paint' and not any(k in t.MAT for t, _ in TWO)]
for t, start in TWO:
    if len(sw) > start: raise SystemExit(f'{t.__name__}: its colours would begin at {start}, but {len(sw)} are taken')
    while len(sw) < start: sw.append((f'-{len(sw)}', None))
    [swatch(tuple(m[1])) for m in t.MAT.values() if m[1] != 'paint']
px, py, _, _ = PALETTE
for i, (k, c) in enumerate(sw): x, y = px + i % 16 * 16, py + i // 16 * 16; rgb[y:y+16, x:x+16] = 215 if c is None else np.array(c) * 255; paint[y:y+16, x:x+16] = 1 if c is None else 0
info['_sw'] = {k: [(px + i % 16 * 16 + 8) / W, (py + i // 16 * 16 + 8) / H] for i, (k, _) in enumerate(sw)}
# --- number plates: 24 signs in cells of 64 x 128 (4 a row) for the shader to pick from, and one empty plate of 256 x 128 with a red stroke that is no writing
gx, gy, _, _ = GLYPHS; A = '0123456789BCDFGHJKLMNPRS'; f = next(p for p in ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf') if os.path.exists(p)); font = ImageFont.truetype(f, 132)
for i, ch in enumerate(A):
    g = Image.new('L', (256, 512), 0); d = ImageDraw.Draw(g); d.text((128, 256), ch, fill=255, font=ImageFont.truetype(f, 400), anchor='mm'); bb = g.getbbox(); g = g.crop(bb).resize((46, 108), Image.LANCZOS); c = Image.new('L', (64, 128), 0); c.paste(g, (9, 10)); a = np.asarray(c, np.float32)[..., None] / 255; x, y = gx + i % 4 * 64, gy + i // 4 * 128; rgb[y:y+128, x:x+64] = 228 * (1 - a) + a * np.array([26, 42, 96])
p = Image.new('RGB', (1024, 512), (228, 228, 224)); d = ImageDraw.Draw(p); d.rounded_rectangle((14, 14, 1010, 498), 40, outline=(120, 124, 140), width=7); t = np.linspace(0, 1, 160)
pts = [(330 + 380 * u, 78 + 26 * np.sin(u * 21) * np.exp(-((u - .45) * 1.6) ** 2)) for u in t]; d.line(pts, fill=(196, 34, 40), width=15, joint='curve'); d.line([(316, 120), (724, 108)], fill=(196, 34, 40), width=7)
for q in ((90, 70), (934, 70), (90, 442), (934, 442)): d.ellipse((q[0]-14, q[1]-14, q[0]+14, q[1]+14), fill=(110, 110, 112))
rgb[gy + 768:gy + 896, gx:gx + 256] = np.asarray(p.resize((256, 128), Image.LANCZOS), np.float32); info['_plate'] = [gx / W, (gy + 768) / H, 256 / W, 128 / H]; info['_glyph'] = [gx / W, gy / H, 64 / W, 128 / H]
import marks; marks.draw(rgb, paint); info.update({k: [x / W, y / H, w / W, h / H] for k, (x, y, w, h) in marks.CELLS.items()})      # lettering of the driverless taxi
for t, _ in TWO: t.draw(rgb, paint); info.update({k: [x / W, y / H, w / W, h / H] for k, (x, y, w, h) in t.CELLS.items()})      # and of the other two
Image.fromarray(np.dstack([np.clip(rgb, 0, 255), 128 + 127 * paint]).round().astype(np.uint8), 'RGBA').save(f'{OUT}/atlas.png'); json.dump(info, open(f'{OUT}/cells.json', 'w')); print(info['_sw'])
open(f'{OUT}/small.rgba', 'wb').write(np.dstack([np.asarray(Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8)).resize((1024, 512), Image.BOX)), np.asarray(Image.fromarray((255 * paint).round().astype(np.uint8)).resize((1024, 512), Image.BOX))]).tobytes())
os.makedirs(f'{R}/public/cars', exist_ok=True); os.system(f'cwebp -quiet -exact -q 82 -alpha_q 90 -m 6 {OUT}/atlas.png -o {R}/public/cars/atlas.webp'); print(os.path.getsize(f'{R}/public/cars/atlas.webp') / 1e6, 'MB')
v = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)); m = Image.fromarray((paint * 255).astype(np.uint8)); s = Image.new('RGB', (2048, 2048)); s.paste(v.resize((2048, 1024)), (0, 0)); s.paste(m.resize((2048, 1024)), (0, 1024)); s.save(f'{R}/shots/cars/atlas.jpg')
