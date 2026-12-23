# Market: fruit stands, food carts, tables, racks (`src/features/market/`)
Mission Street (14th to Cesar Chavez), 24th Street, Stockton Street, station plazas, Fisherman's Wharf, UN Plaza (tents), Dolores Park (ice cream).

- **Where**: `.venv/bin/python pipeline/x_market.py` (after a world rebuild, or when shops, furniture or camps change; 15 s, same result every time) writes `public/market/market.json` and `music.json`. It asks the shops' own code for fronts, doors and rooms (`tools/market/fronts.mjs`) and the tiles for the kind of ground (`ground.mjs`), and keeps 1.3 m free, clear of doors, corners, stops, hydrants, trees and tents.
- An item is `[kind, x, z, yaw, width, seed, opens, closes, flags]`; front = (sin yaw, cos yaw). Stand flags: 1 needs its own awning, 2 Chinatown, 4 narrow (.85 m deep instead of 1.24). The deep stand hides the crates the shops feature draws there; the narrow one is only put where there are none.
- **Music**: `places.ts` (no three.js) exports `music: {x, z, style}[]`, 16 doors at least 105 m apart; the sound agent reads it.
- **What**: `layout.ts` turns an item into modules (at most 1.5 m, tents 3 m) of `Op`s, all by seed: crates, heaps, cards, people, solids, steam, lamp. New goods: a line in the lists `ES`/`CN`, a colour in `TONE`.
- **Drawing**: one coarse mesh for each tile (heaps are cloths with a picture of the heap). Within 15 m (`mid` 10, `low` 6.5) up to 8 (5, 3) modules get every single fruit: `index.ts` fills a stretch of one big buffer over a few frames, then `taken` hides the coarse one in the vertex shader. Hours are in the corners as well: nothing is rebuilt when a stand closes. A module over 15000 corners keeps some coarse crates (`stats.full`).
- Steam and the light of the lamps on the pavement share one instanced mesh. The lamp's light on the things is baked into the corners and turned up by `night`.
- **People**: `folk.ts` borrows from `ctx.guests`, 24, 14 or 6 at once, near ones and those who serve first; two customers for each stand, near its ends, so that the fruit is seen. `sort()` in `index.ts` keeps them out of the stand next door. Without guests the stands stand alone.
- **Bumping**: `hold()` adds discs to the round bodies of the tile (`near.round`, as `rider/parked.ts` does), so walkers go round the stands as well; while a stand is closed their radius is negative.

Models, only when they change (`W=shots/market/work`, not kept with the game):
`python3 tools/models.py get <uids in fruit.py>`, Poly Haven models into `shots/market/ph`; `tools/market/fruit.sh $W` (Blender: thin meshes, heaps that really fell into a crate, their shade and picture); `Blender -b --python tools/market/gear.py -- $W` (carts, crates, flowers, clothes: own work); `.venv/bin/python tools/market/pack.py $W shots/market/fonts` paints cards and signs and writes `sheet.webp`, `kit.bin`.

Look: `node tools/shot.mjs --at 1619,1196,-70 --param hour=12` (Mission), `2563,-3009,60` (Stockton), `1665,1994,150` (24th Street plaza), `--param hour=20.8` for lamps. In the console `scoot.features.find(f => f.name === 'market').stats`.

Missing: people are not lit by the lamps.
