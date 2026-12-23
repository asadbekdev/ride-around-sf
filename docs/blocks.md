# blocks: offices, towers, flats, lofts, shops, workshops, churches, schools, canopies (kinds 4, 5, 6, 7, 8, 10)

One mesh per tile, one shared material. The shape is built in the worker; the facades are worked out per pixel from wall coordinates in metres.
- `build.ts`: `build(tile, lod)`. `tower` (families `F`, drawn in sections by `shaft`), `flats`, `loft`, `foyer` (lobbies), `old`, `shop`, `works`, `civic`, `church`, `canopy`; roofs `flat`, `furnish`, `gable`. `KNOWN`, `LOW`, `HIGH`: names and mended heights of the old map. `mute` quiets the reds of a look.
- `real.ts` + `real.json`: 329 buildings downtown with a look of their own and the kind of look of 868 more, found by place (a point or the outline), never by number, kind or height, so they outlive a rebuild of the city. `Look` explains every key. Only the highest part of a building gets its cap, slope and mast.
- `pipeline/x_downtown.py` writes `real.json` (`.venv/bin/python pipeline/x_downtown.py`, seconds; needs raw/stage). A new building: one line `B('name', [OSM ids], f=.., c=.., t=.., g=.., ...)`; it says which ids are not in the map. The rules by year, use and place are at its end (`REST`, `QUARTER`, `PIERS`).
- `styles.ts`: ~80 styles (glass depth, frames, blinds, lit rooms, joints, texture) and `GLASS`, the tints a look picks with `g`.
- `material.ts`: wall, opening, glass with a room behind it and a made-up street mirrored in it. `light.lamp`, `light.eve` (set in `index.ts`): strength of the rooms' light, more at night, all over the city.
- `pen.ts`: writes the mesh: `grid` cells carry bay x floor (`pk`, `trim`, `cell`); `normal.w` = light that reaches the spot; `fold`, `piece`, `slab`, `raked` for bays, balconies, slopes.
- `public/blocks/*.webp`: 5 grey sheets, CC0 from ambientCG, packed by `skins.worker.ts` (order = `TEX`).

Rules
- Window reveals, fins and shelves are parallax, not triangles, so lod 0 and 1 look alike. Lod 1 keeps cornices, folds, broad piers, and balconies as one slab each.
- Every edge is filtered over the pixel's footprint: use `box`, `pulse` or `line`, never a bare `step`.
- `trade > 0`: walls with `face 1` stay blank up to `min(4.2, h * .5)` m above the pavement, for `shops`.
- Blinds: the panes of one window hang mostly at one height (`rd` in `material.ts`, one in five its own), lit ones are brightest round a lamp.
- Blank side and back walls: `bare()` in `build.ts` writes one quad with the `oddly` flag (`pen.ts`, bit 24 of `pk.z`), and `oddities()` in `material.ts` puts a few small windows, walled-up ones, vents, patches, a downpipe and, at the foot, a painted lower part on it; at most one more quad a wall, the same on `low`. Rows count downwards from the roof (`id.y < 0`), the strip under it is `>= 0`. Fewer than half as many lit rooms as on fronts. Corrugated walls, towers and churches stay as they were. No lettering on the painted parts. Walls that stand free are never blank. Mesh shadows at lod 0, further off only from buildings over 24 m.
- After a change of colours run `pipeline/x_far_tones.mjs`, or the far boxes keep the old ones. No names or logos on fronts.

Missing
- Low condominiums that the map gives to `houses` (kinds 0-3) never come here: their looks wait in `real.json`. Slopes and folds are simple, no real plan of the balconies.
- The mirrored street is made up. Outside downtown only ~30 names have a look of their own; hospitals look like offices of their age.
- Lobbies (`room: 1`; every office, flat and older shopfront without a trade): in material.ts under `If(lobby…)`, worked out per pixel in three layers behind the glass (2.2-3.1 m plants and chairs, 5.3 m the desk, 8.5 m the wall: wood, stone or plaster, with lifts or a picture), floor with the lamps in it. By night 40 % of the light and warm, or else the ground floors outshine the street. The mirrored houses are paler there, their windows looked like blotches in the room.
- By day glass must not be black: a dark tint is lifted (`t2`), rooms get a tenth of the sky (`seenIn`), some windows have curtains at the sides (`side2`), and front windows on the ground floor always have a lobby behind them (`store`, `room: 1`). At night every room has lamps of its own: strength, colour, and a brighter ceiling above them.
- At night from afar (`mean` in material.ts): lit rooms shine unevenly and up to seven times brighter, warm and cool; rooms smaller than a pixel share a light in groups, as on the far boxes. Without it towers went grey when one came nearer than `radius.mid`.
