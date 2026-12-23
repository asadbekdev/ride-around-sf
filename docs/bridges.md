# Bridges
- `pipeline/x_bridges.py` (run after every new `graph.bin`; `audit` lists the graph's own steep decks) solves every deck's height each 12 m, places columns, makes foot bridges -> `public/bridges/bridges.bin`. `CLEAR` 6.6 m headroom, where the smooth start of a ramp allows it; `ROOM` 4.4 m over every street that really crosses below, as far as `CAP` lets it climb; `CAP` steepest grade, `gg_profile`/`bay_profile` the two big ones. Paths on a street deck's pavement are left out: the deck draws them. A deck begins with the slope of its street (`approaches`), reaches its steepest grade over `ROUND` metres, and is level where it meets another at an angle (`flat`). Land that would stand above a deck is taken out of the tiles (`under` in x_grade.py): so run it before whatever reads the tiles, and only after s6_pack.py has written fresh ones.
- **Deck ends:** a deck reaches `SLAB` (4.2 m) out over the street it ends at, down to the height the street has there (`slab` in bridges.bin): `graph.deck()` rides on it, `roads.ts` draws it a hand below the road, so it only shows where the land, on its 4 m grid, falls away beside a wall. The higher of the two carries the wheels (`past`, world.ground).
- `src/features/bridges/core.patch` (NOT applied): `patch -p0 -i src/features/bridges/core.patch` from the project root. It makes `graph.deck()` use those heights, opens `world.floors` (pavements, tower walkways) and lets walls on the ground end below a deck. Without it the feature draws the graph's straight ya..yb lines and keeps the Golden Gate pavements closed at both ends.
- `work.ts` builds everything once in a worker (about 0.25 s) out of
  - `gg.ts` Golden Gate (`GG`: spans, tower heights; `TIERS`, `STRUTS`: the towers), `extra.ts` its railings, lamps, median, walkways, toll plaza
  - `bay.ts` west span with two decks, anchorage, tunnel mouth (`BAY`); `sas()` the white east tower
  - `roads.ts` all other decks: girders, barriers, ramps, columns, closing walls, foot bridges; the posts along the freeways, on decks and on the ground, come from `core/freeway.ts`
  - `chain.ts` edges strung together; `shape.ts` the mesh builder, `PAINT` colours, `join()` (pieces near by, one draw from afar, same buffers)
- `mat.ts` materials: road markings from `lane` (code: lanes + 16 yellow left + 32 yellow right + 64 asphalt + 128 two-way + 256 lamp pools), steel, concrete, ropes at least a pixel wide, tower floodlight. `glow.ts`: every night light in one draw.
- Phones draw fences and ropes once, not back and front (`forceSinglePass`): same picture, half the draws.
- Portals: `MOUTHS` in x_bridges.py says where tunnel ends get walls, a lid and the dark behind (the Presidio's eastern tunnel).
- `PIERS` in `roads.ts`: Pier 14 is ground, not a deck; its railing is drawn and closed here. Where a freeway deck ends in the open over a street that passes below (Lincoln Boulevard), wing walls run back into the bank on both sides, closed as well.
- `guard.ts`: nobody rides off a deck. Rails (x0 z0 x1 z1 y0 y1 depth) and posts sit in a grid; the 5 nearest become `world.moving` solids each step (1 us). The pavement beside a deck carries the rider only where no other roadway runs through it at that height (`road()`).
- `index.ts`: lods. Golden Gate: truss 420 m, tower 2600 m, thin parts 2200 m (+ their radius); real pickets follow the eye.
- `taken.json`: buildings and landmarks drawn here.
## Checks
`shots/bridges/run.sh views.json light,ground,bridges` (patched core; `PLAIN=1` as it is), `ride.js`, `wild.js` (700 random rides).
## Missing
- 21 short edges stay over 9 % (streets: 12 %), most where a road passes close below (`node tools/hills.mjs` lists them; the steepest: San Jose Avenue -954,5712, 23rd Street 3974,1651, the first 9 m of the Bay Bridge ramp at 4057,-1731); 5 of 1,454 columns stand in the way of a road (`x_bridges.py` prints the count), some more touch one.
- Plain core: the Bay's lower deck starts at the water, the Golden Gate deck lies about 14 m low, its lanes end at the south tower.
- 4 of 700 wild rides hop about 1 m down onto a neighbouring deck. The Bay's lower deck is closed at the island; the tunnel is only a mouth. 3rd St and 4th St bridges are plain decks, not bascules.
