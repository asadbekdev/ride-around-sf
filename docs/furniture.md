# Street furniture
Files: `src/features/furniture/` (`index.ts` puts things in place and picks detail, `models.ts` the shapes, `kit.ts` the modelling tools, `material.ts` the 5 materials, `signals.ts` the lights), `public/furniture/` (1.8 MB), `pipeline/x_furniture.py`.
**Run again after s5/s6 and `x_parks.py`** (it follows the order of the props in the tiles and keeps clear of the trees): `.venv/bin/python pipeline/x_furniture.py`. `glyphs <Overpass.ttf>` and `decals <Overpass.ttf>` redraw the letters and the pictures.

**Signals.** `import { phase, light, walk, turn, across, GREEN } from '../furniture/signals'`
- `light(node, edge, ctx.time, ctx.graph)` what a driver coming to `node` along `edge` sees: RED 0, YELLOW 1, GREEN 2 (GREEN where there are no signals).
- `phase(node, time, graph)` all streets of the crossing with the seconds left. The object is reused: read it at once. `walk(...)` 2 walk, 1 flashing hand, 0 wait.
- Worked out from graph and clock only, 60 to 90 s; nodes joined by less than 34 m are one crossing. The shader uses the same formula: change both together.

**What comes from where.** Signals, stops, lamps, hydrants, benches, boxes, bins, bus stops, racks, cabinets, fountains: from the tiles. Added by x_furniture: 18,519 meters, 99 news racks, 9,072 wooden poles, 3,810 steel poles, 22,309 name blades, all wires. 2,224 posts away from the streets (`pipeline/x_lamps.py`, thing 5, model `parkLamp`): 879 where the street map knows a real lamp, the rest every 27 m along paths it calls lit; then run `node tools/night/lamps.mjs`. Bus lines on the flags are OpenStreetMap's `route_ref`; stops without it show their stop number or nothing.

**The golden hydrant** at Church and 20th, the one that had water in 1906: `GOLDEN` in `index.ts` picks the hydrant of the tiles that stands there, model `goldHydrant`.

**Tuning.** Distances for detail and shadows: `MODELS` in `index.ts`. Streets with trolley wires: `TROLLEY`; share of streets with wooden poles by district: `OVERHEAD`; blocks known to have them all the same: `WIRED`; which lamp where: "which lamp", all in x_furniture. Thickness of wires: `wires()` in `index.ts`. Brightness of lights: `material.ts`.
Debugging: `scoot.features.find(f => f.name === 'furniture').stats` gives copies shown and ms of the last choice.

**Missing or wrong**
- 5,821 signals, stops and lamps stand in the roadway at skewed crossings (s5 puts them there, core collides with them there, so they are drawn there). x_furniture already knows the corrected places if s5 moves them to the kerb.
- The light under the lamps is painted by `ground` from the lamp places that `pipeline/x_ground.py` reads from the tiles: run it again when lamps move. Trolley streets are a list made by hand. Curved streets get straight wires between spans.
- Meters, posts and poles of our own only stop the rider (`ctx.world.moving`), not cars or people.
