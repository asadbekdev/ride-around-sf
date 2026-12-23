# Camps: where people live on the pavement

People's homes and belongings, shown plainly (Tone in docs/additions.md): no needles, filth, weapons, jokes, lettering or brands; nothing falls over, breaks or gives points.

**Files.** `src/features/camps/`: `index.ts` (tiles, reach, bumping), `draw.ts` (one buffer of models, materials, wind, lanterns), `places.ts` (reader without three.js). `public/camps/`: `camps.bin` (placement, 8 KB), `models.bin` (617 KB), `cloth.webp` (105 KB).

**Placement**: `.venv/bin/python pipeline/x_camps.py [map.png]`, after x_furniture and x_ground. Always the same result; about 20 s on a free machine. Run it again after every change to world, houses, shops or blocks: `tools/camps/walls.mjs` asks their builders where doors, garages, windows, stairs and ramps are. If that fails, the old file stays.
- `STREETS` says how many shelters, seats and doorways a street gets and in which box; `CORNERS` the corners; `KINDS` the size of each thing. A strip of 1.3 m stays free on every pavement. Doors, garages, shop windows and glass lobbies are kept clear; closed roller doors and shut shops count as wall (`what` 1, 2, 3 against 4, 6).
- Then `.venv/bin/python tools/camps/check.py`: every thing and place against walls, openings, strip, road, posts, trees, ramps, hydrants, stops, slope and each other. It must end with "nothing wrong".

**For other features** (`places.ts`): `load()` gives the places as flat arrays `x, z, yaw, kind` sorted by tile (yaw looks away from the wall; forward = sin yaw, cos yaw) and `near(x, z, r, out)`, which fills `out` with indices and allocates nothing. Kinds: `BESIDE` 0, `SEAT` 1, `DOORWAY` 2, `CORNER` 3. `standing(x, z, r)` says whether something of a camp stands there (false until loaded).

**Models**, all our own work: `Blender -b --python-exit-code 1 --python tools/camps/make.py -- shots/camps/raw [names]` (cloth simulation, shading by ray casts), then `node tools/camps/pack.mjs shots/camps/raw`. Texture of folds and stains: `.venv/bin/python tools/camps/cloth.py`.

**Drawing.** Every thing is cut into pieces of 64 triangles that the vertex shader reads from textures, so all kinds go in one draw; things with holes (wire, spokes, crates), shadows and the soft dark on the ground have their own. `REACH` in index.ts sets the distances for each quality. The wind is that of the trees; how far cloth moves stands in `draw.ts` ("cloth moves"), `sway` in make.py says where. Some tents have a lantern at night.

**Bumping.** Tents and carts within 5.5 m go into `ctx.world.moving` as kinds `tent` and `cart`.

**Missing.** Olive Street stays almost empty: its pavements are 1.8 m wide. Walkers (features/people) do not ask `standing()` yet and walk through tents. No sound of its own for `tent` and `cart`.
