""".venv/bin/python tools/streetcar/signs.py   The rolls that say where a streetcar goes: names of streets, one under the other, white on black -> public/streetcar/signs.webp.
The rows are counted in src/features/streetcar/paint.ts (ROLL). Font: League Gothic (SIL Open Font License) in raw/cablecar/fonts."""
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); ROWS = ['BEACH ST', 'JEFFERSON ST', 'EMBARCADERO', 'CASTRO ST', '17TH ST', 'MARKET ST']; W, H, S = 448, 72, 4
p = Image.new('L', (W * S, H * S * len(ROWS)), 0); d = ImageDraw.Draw(p); f = ImageFont.truetype(os.path.join(ROOT, 'raw', 'cablecar', 'fonts', 'LeagueGothic_wdth.ttf'), 62 * S); f.set_variation_by_axes([100])
for i, t in enumerate(ROWS):
    x = sum(d.textlength(c, font=f) + 5 * S for c in t) - 5 * S; at = (W * S - x) / 2
    for c in t: d.text((at, (i + .53) * H * S), c, 255, font=f, anchor='lm'); at += d.textlength(c, font=f) + 5 * S
o = os.path.join(ROOT, 'public', 'streetcar', 'signs.webp'); p.resize((W, H * len(ROWS)), Image.LANCZOS).convert('RGB').save(o, quality=82, method=6); print(os.path.getsize(o), 'bytes')
