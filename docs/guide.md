# The way along a drawn route
Somebody draws a route at https://ridearoundsf.com/routes/ (that page is not part of this repository) and presses "Ride it in 3D". The game opens with the route in its address, flies to where it begins, and shows the way until the end. Without a route in the address this feature does nothing. (The other way round, riding first and taking the line along: docs/trail.md.)

**The address**: `#ride=<code>[,<metres from the start>]`. `way.ts` writes it (for the page) and reads it (for the game): line, turns with street names, name, climb. What stands behind `#` is never sent to a server and never counted. A broken code is an ordinary game.
**Code** `src/features/guide/`: `given.ts` the route in the address and where a ride begins (from a place on a bridge back to where the bridge begins); `index.ts` where on the route one is, the sign at the upper edge, the arrow on the scooter's display (`ctx.goal`), the line on dial and big map (`ctx.guide.draw`), the end; `line.ts` the band of light on the ground and the pillar of light at the end; `style.css`.
**File** `public/guide/lanes.bin` (6 kB): how far to the right of a street's middle the painted bicycle lane is, for both ways along it. From `pipeline/x_guide.py`, which reads the painted bicycles in `ground/marks.bin`. Without paint the band runs where the game's right-hand lane is.

## Rules
- Words on the picture, no boxes. One thing to read at a time: the next turn. The name of the street gives way to it where there is little room.
- Where one is: the nearest place within 30 m back and 90 m ahead that goes the way one moves (out and back on one path are two places). Everywhere, once one is 38 m beside the line or has been flown somewhere.
- The band's height goes from row to row, starting at the wheels: under a bridge there is ground as well. Decks have steps and holes; `row()` looks past them.
- Hidden in a taxi and with the phone up.

## Check
`node tools/guide/try.mjs` (`begin follow off end map none phone narrow`; `--code wiggle|bridge|park|peaks|around|town|market --from m --to m`, `--stands m` where a start on a bridge should land, `--url` for the live page). `follow` rides the band to the end, much faster than real time, and lists where it left the route, got stuck, missed a turn, or the band was not on the ground. Several at once: start them a second apart.
**Latest** (23 Dec): all seven routes, 72 km, every turn told, never off, never stuck. 0.009 ms a frame, at worst 1 ms; two draws.

## Missing
- No voice.
