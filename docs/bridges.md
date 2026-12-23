# Bridges
- `pipeline/x_bridges.py` (run after every new `graph.bin`; `audit` lists the graph's own steep decks) solves every deck's height each 12 m, places columns, makes foot bridges -> `public/bridges/bridges.bin`. `CLEAR` 6.6 m headroom, `CAP` steepest grade, `gg_profile`/`bay_profile` the two big ones. Paths on a street deck's pavement are left out: the deck draws them.
- `src/features/bridges/core.patch` (NOT applied): `patch -p0 -i src/features/bridges/core.patch` from the project root. It makes `graph.deck()` use those heights, opens `world.floors` (pavements, tower walkways) and lets walls on the ground end below a deck. Without it the feature draws the graph's straight ya..yb lines and keeps the Golden Gate pavements closed at both ends.
- `work.ts` builds everything once in a worker (about 0.25 s) out of
  - `gg.ts` Golden Gate (`GG`: spans, tower heights; `TIERS`, `STRUTS`: the towers), `extra.ts` its railings, lamps, median, walkways, toll plaza
  - `bay.ts` west span with two decks, anchorage, tunnel mouth (`BAY`); `sas()` the white east tower
  - `roads.ts` all other decks: girders, barriers, ramps, columns, closing walls, foot bridges; the posts along the freeways, on decks and on the ground, come from `core/freeway.ts`
  - `chain.ts` edges strung together; `shape.ts` the mesh builder, `PAINT` colours, `join()` (pieces near by, one draw from afar, same buffers)
- `mat.ts` materials: road markings from `lane` (code: lanes + 16 yellow left + 32 yellow right + 64 asphalt + 128 two-way + 256 lamp pools), steel, concrete, ropes at least a pixel wide, tower floodlight. `glow.ts`: every night light in one draw.
- Phones draw fences and ropes once, not back and front (`forceSinglePass`): same picture, half the draws.
- `PIERS` in `roads.ts`: Pier 14 is ground, not a deck; its railing is drawn and closed here. Where a freeway deck ends in the open over a street that passes below (Lincoln Boulevard), wing walls run back into the bank on both sides, closed as well.
- `guard.ts`: nobody rides off a deck. Rails (x0 z0 x1 z1 y0 y1 depth) and posts sit in a grid; the 5 nearest become `world.moving` solids each step (1 us).
- `index.ts`: lods. Golden Gate: truss 420 m, tower 2600 m, thin parts 2200 m (+ their radius); real pickets follow the eye.
- `taken.json`: buildings and landmarks drawn here.
## Checks
`shots/bridges/run.sh views.json light,ground,bridges` (patched core; `PLAIN=1` as it is), `ride.js`, `wild.js` (700 random rides).
## Missing
- 17 short edges stay over 9 % (run the pipeline to list them); 68 columns stand partly in a road.
- Plain core: the Bay's lower deck starts at the water, the Golden Gate deck lies about 14 m low, its lanes end at the south tower.
- 4 of 700 wild rides hop about 1 m down onto a neighbouring deck. The Bay's lower deck is closed at the island; the tunnel is only a mouth. 3rd St and 4th St bridges are plain decks, not bascules.
