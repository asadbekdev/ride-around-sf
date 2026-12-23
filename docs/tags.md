# Tags: graffiti, murals, board fences
Everything is drawn by our own scripts: 72 tags (invented words from kitchen, garden and shore), 26 throw-ups, 9 rolled-over patches, 16 stickers, 12 murals (birds, flowers, hands, sun, waves, patterns). No real writer, no copied mural, no politics, no names.

**Pipeline** `.venv/bin/python pipeline/x_tags.py [zones] [place] [art]`; no word = zones and place (1 min); `again` = place without asking for the walls anew. Same input, same output.
- `art` (`src/features/tags/bake/art.py`): strokes with a cap, a pressure, drips and overspray -> `public/tags/paint.webp` (how much paint), `tone.webp` (shine, fill, outline), `murals.webp`, `atlas.json`. Colours come per piece.
- `place`: `bake/walls.mjs` runs the builders of houses, blocks and shops themselves and turns about 4,900 walls near the chosen streets into pictures of 10 cm cells: which surface is in front, how far out. A piece goes only where a whole rectangle with a margin of 9 cm is one flat paintable surface. `check()` tests every piece again: 3,430 on walls, 0 on windows, doors, corners or in the air.
- Where: `WALLS` (streets). How much: `WANT` per 10 m. Shutters in the centre are seldom clean. Homes only in the alleys of the Mission and SoMa; never on churches, schools, civic buildings or houses known by a name (there only the shutters of the shops; Clarion Alley excepted). Quiet neighbourhoods are not in the list.
- `fences()`: where a yard lies open to Clarion Alley, Balmy, Osage, Lilac, Cypress or Lucky, a board fence closes the gap from house to house (165 panels, 814 m), most of them painted. What stands behind gets no paint.
- Output `public/tags/tags.bin` (89 KB): 4,563 pieces (74 murals, 393 throw-ups, 2,477 tags, 575 patches, 1,044 stickers) and the fences.

**In the game** `index.ts` puts all pieces into one instanced draw and the fences into one mesh, solid through `world.solid`. Nothing happens per frame but a look every 20 frames whether any are near. `REACH`: how far paint is seen (190, 115, 60 m by quality; small pieces fade earlier).
`material.ts`: a quad takes the wall's light; on slats and boards it is shaded with their grooves (`slat` 1 roller door, 2 shutter, 3 fence boards). Paint on a night shutter appears when that shutter is down. A mural met again in the same street is cut, mirrored and turned in colour.

**Run again** after changes to `public/world`, houses, blocks or shops, otherwise paint may lie over a new window. All walls share one row of random numbers: a change to a few walls moves most pieces in the city.

**Missing.** Walls are flat to the paint: it does not run into brick joints. Roller doors that `blocks` only paints with parallax carry nothing. No paint on street furniture other than grey cabinets and poles, none on vans. Far shops (simple model) show their shutters without paint beyond `REACH`.
