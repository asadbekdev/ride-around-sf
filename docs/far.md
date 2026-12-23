# Distance and water (`src/features/far/`, `public/far/`, `pipeline/x_far.py`, `pipeline/x_far_tones.mjs`)
Everything beyond the tiles that stand, and all water. Sea level is y = .6.
- `water.ts`: the sea, one round sheet that travels with the eye. `TUNE` = colours, wave slope, foam; `LAYERS` = the four wave sizes and the distances at which they fade. Ocean Beach has swell, breakers and a wet slope (`slope()`) that climbs the sand, also over the strip where the tiles have no ground.
- `build.ts` (worker) + `lakes.ts`: lakes and ponds of the tiles, from WATER groups higher than 3 m, with an earth bank. Water of which any part lies lower is the bay: all pieces that touch are looked at together, else the bay gets banks under piers.
- `land.ts`: hills and ground, three nested height squares (±8, ±16, ±65 km) drawn as a quadtree. `shared.ts`: `pull()` squeezes all beyond 24 km in front of the far plane; `heaven()` asks the feature `light` for sky, sun and fog, with fallbacks when it is missing.
- `boxes.ts`: 164,552 city boxes and 48,353 houses round the bay, windows and night lights in the shader; `looks.ts`: window grids by kind, colours of the far towns.
- `crowns.ts`: trees as domes; every one / half / quarter / eighth is drawn up to 2.6 / 5.2 / 10 / 18 km.
- `index.ts`: puts it together. Far things leave out standing tiles (`world.mask`; the land keeps a 7 m rim) and what `core/taken.ts` lists.

One exception: woods that the tiles do not know (Golden Gate Park, Presidio; `ck` + 16) stay visible over standing tiles from 380-560 m outward, or the parks would look bare.

Data, all rebuilt with `.venv/bin/python -W ignore pipeline/x_far.py [heights map bay shore waves things]` (caches in `raw/far/`):
- World tiles changed: delete `raw/far/tiles.npz` and `raw/far/sdf.npz`, run `heights map shore things`.
- Ground colours (`STUFF` in ground/shader.ts) or `marks.bin` changed: run `map`.
- Colours of `houses` or `blocks` changed: `node pipeline/x_far_tones.mjs`, then `things`. The bake runs both builders over all tiles, so each box has the mean wall, roof and glass of its real building. Boxes that get no colour that way (`lent`): a part that sticks out of a building takes that building's looks; one hidden in it (the map knows some towers twice) gets wall 254 and is not drawn.
- Far glass (`boxes.ts`) mirrors a made-up row of houses across the street (`REACH`, `LOT`) and the open sky above it: dark foot, bright top.
- Red lights for the aeroplanes (`beacons.ts`): on towers from 105 m on, on Sutro Tower and the tall landmarks (their places are written there); drawn by `src/core/glow.ts`, which the bridges use too.

Numbers: 5.56 MB; `far` alone .3-.7 ms a frame from the street and Twin Peaks, 2-3 ms from 900-1000 m (1440x810, busy machine, ±.3 or worse); lakes under .5 ms a tile in the worker; script under .05 ms a frame.
Tests: `?hour=21` night, `?fog=0` clear; compare boxes with real houses by changing `scoot.ctx.world.radius`.

Missing: sunken piers (Pier 7: its ground lies at -4.9 m in the tiles) stay under water; no reflections of buildings in the water; breakers do not wrap round rocks; far boxes have flat roofs only.

## Boats (`boats.ts`)
About 95 yachts, 9 ferries and two container ships sail on closed ways over deep water (`hills.height < -2.5`), three drawings and one for all wakes; matrices are not used, a boat is `at` (x, y, z, yaw) and `how` (heel, side of the sails, size, pitch), written each frame. Half the yachts on phones, one in six at night. A boat's bow is +z, y = 0 its waterline; the kind of a corner (`mark.w`) says hull, sail, window, lamp or cargo. New ferry lines go into `LINES`, the deep lane is `SHIP`.

## Marinas (`moored.ts`, `fleet.ts`, `pipeline/x_docks.py`, `public/boats/docks.bin`)
Six harbours: Yacht Harbor, East Harbor, South Beach Harbor, both sides of Pier 39, the fishing harbour beside Hyde Street Pier and the wharf's lagoon. The map has every dock line by line; `x_docks.py` (4 s, `--look raw/docks` draws the plan) tells spines from fingers, puts a boat between the fingers where one fits (91 %), larger ones along docks without fingers, and gangways where a spine comes near the quay. About 1,700 boats.
- `fleet.ts` holds the six models (sloop, sloop with a sunroof, flybridge, open cruiser, pilothouse boat, fishing boat), each in three finenesses; `Slip` is the builder: `sheet` (soft bent surface), `shell` / `house` (deckhouse, windows share their edges with the wall), `rod`. The fourth number of `mark` says what a corner is; `ROD` carries its radius, and the shader never lets it get thinner than half a pixel (measured from `u.eye`, so that the sun's cameras do not swell it).
- `moored.ts`: `REACH` = metres for full, middling and any model and for the pictures in the water, by tier. Lists are filled again only when the camera has moved 2 m or turned 2 degrees. The docks are one mesh a harbour.
- Pictures in the water (`glass`): the same meshes, each corner mirrored at the surface and moved along the line of sight onto it, torn by noise; none on `low`.
- `LEE` in `water.ts`: boxes in which the sea lies still.
- Night: a lamp at the foot of each finger; the boards know their distance to the next lamp (`along.y`). One boat in eight has light inside.
Cost: .16 ms of the card on `high` with South Beach Harbor filling the picture (464 k triangles), .01 ms on `low`. Nobody can walk on the docks: the gates are shut.
