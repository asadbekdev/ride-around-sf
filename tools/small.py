"""Small copies of all large pictures, for phones: public/a/b.webp -> public/a/b.s.webp, and the list src/core/small.json.
Run again after changing a picture: .venv/bin/python tools/small.py [part of a name]
A phone closes a page that uses too much memory; a picture of 4096 x 4480 takes 73 MB unpacked, whatever its file weighs."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent / 'public'
# how many times smaller each way; what is not named here: 2, when it has 1.3 MB or more unpacked and no side under 256
LESS = {'people/colour': 4, 'people/detail': 4, 'people/mask': 4, 'tags/paint': 4, 'tags/tone': 4, 'tags/murals': 4, 'far/city': 4, 'far/bay': 4, 'far/shore': 2,
        **{f'ground/l{k}': 4 for k in range(9)}, **{f'ground/n{k}': 4 for k in range(9)}, 'ground/marks': 2, 'ground/wear': 2, 'shops/nears': 1, 'wear/papers': 1}
def one(f):
    name = str(f.relative_to(ROOT))[:-5]; im = Image.open(f); w, h = im.size; k = LESS.get(name, 2 if min(w, h) >= 256 and w * h * 4 >= 1.3e6 else 1)
    if k == 1: return None
    assert w % k == 0 and h % k == 0, f'{name}: {w} x {h} cannot be divided by {k}'
    im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'PA') else 'RGB')
    # every channel by itself, as the graphics card does it: colour under clear parts is painted on purpose
    out = Image.merge(im.mode, [c.resize((w // k, h // k), Image.BOX) for c in im.split()]); to = f.with_name(f.stem + '.s.webp')
    out.save(to, quality=88, method=6, exact=True); return name, w, h, k, f.stat().st_size, to.stat().st_size
files = [f for f in sorted(ROOT.glob('*/*.webp')) if not f.name.endswith('.s.webp')]; want = [f for f in files if len(sys.argv) < 2 or sys.argv[1] in str(f)]
with ThreadPoolExecutor(6) as pool: done = [r for r in pool.map(one, want) if r]
for n, w, h, k, a, b in done: print(f'{n:22} {w:5} x {h:5} / {k}  {a // 1024:5} -> {b // 1024:4} KB   {w * h * 4 / 1e6:5.1f} -> {w * h * 4 / k / k / 1e6:4.1f} MB unpacked')
print(f'{len(done)} pictures: {sum(d[4] for d in done) / 1e6:.1f} -> {sum(d[5] for d in done) / 1e6:.1f} MB to fetch, {sum(d[1] * d[2] * 4 for d in done) / 1e6:.0f} -> {sum(d[1] * d[2] * 4 / d[3] ** 2 for d in done) / 1e6:.0f} MB unpacked')
(ROOT.parent / 'src/core/small.json').write_text(json.dumps(sorted(str(f.relative_to(ROOT))[:-7] for f in ROOT.glob('*/*.s.webp')), separators=(',', ':')) + '\n')
