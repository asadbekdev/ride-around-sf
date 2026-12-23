# Wear: broken window glass, stained pavements, litter
**Data** `pipeline/x_wear.py` (4 s, same input gives same output; run it after `s6`) reads `public/world`, writes `public/wear/wear.bin`: two grids of 16 m (stains, litter: neighbourhood, street, shops) and the 358 places with glass (`GLASS`: tourist spot, radius, how many). Also draws `papers.webp`, the skins of the litter: own work, no words, no makers.
**In the game** `src/features/wear/`
- `work.worker.ts` makes up every stain, piece and crumb of a tile, always the same ones. It has a worker of its own because it needs the finished ground mesh (kerbs, ramps), which only the page has. `skin.ts` cuts each stain out of the real ground triangles, so nothing floats or sinks.
- `make.ts` draws the pictures (gum and grime, clouds and streaks, crumbs seen from above) and the shapes of the litter in the worker; no download.
- `index.ts` copies what lies around the eye into five meshes, one draw each, whenever the eye has moved 5 m. `TIERS` = metres per layer and share of the litter, `ROOM` = how much fits.
- `paint.ts` materials. Stains only multiply what is there (light, shadow, wet stay right). Everything flat is pushed 1.6 per mille towards the eye: no flicker at a flat angle, near or far.
- `window.ts` breaks one side window of cars that stand right at the glass: takes the pane's own triangles from `cars` (`feature.fleet.bodies[kind].pane`), only reads. Half are holes with a jagged rim, half are taped over. If cars change, the windows simply stay away.

**Glass.** Close by, crumbs of 5 to 9 mm from a picture, plus 240 to 700 real little blocks a heap within 11 m. Further off crumbs are drawn 2, 4, 8 times as big and fewer, so they never blur into a film. Sparks: dots of one pixel, each with a face of its own; the sun, the nearest lamp or the head lamp must hit it just right.
**For others.** Event `crunch { x, z }` (same object each time) at most twice a second while the rider rolls over glass faster than 0.6 m/s.

**Tuning.** How much: `HOOD`, `STREETS`, `SPOTS`, `GLASS` in the pipeline. How often a piece lies there: `often` in the worker. How dark: last lines of `stains()`.
**Test.** `scoot.features.find(f => f.name === 'wear').stats`: tiles, worker ms, crunches. `scoot.ctx.scene.getObjectByName('wear').visible = false` to compare.

**Missing.** No steam, no damp marks. Stains lie on pavements, paths and yards, not on the road. Beyond 82 m the pavement is clean (fades from 57 m). Litter casts no shadow, only a dark patch under it. Cars cleared from bus stops leave their glass behind.
