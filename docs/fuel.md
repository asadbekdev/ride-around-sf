# Gas stations (`src/features/fuel/`)

All 80 stations of the city, on their real lots: real canopies, shops, ways in. Names, colours and prices are invented (eight chains, `COATS` in `places.ts`, names in `tools/fuel/atlas.py`); no real brand, name or combination of colours may come in.

- **Where:** `pipeline/x_fuel.py` reads raw/ and public/world and writes `public/fuel/fuel.json` (centimetres from the middle of each station; what the letters mean: `Station` in `places.ts`) and `taken.json` (stock houses that go). No heights in it. `CLOSED` and `MEND` at its top put single stations right, found by place. `--map DIR` draws plans of all of them: look at these after every change of the city.
- **Look:** `models.ts` has every thing as boxes, pipes and plates (`kit.ts`); `build.ts` puts a station together three times in the worker: near, far, shadow. `material.ts`: one material for all that stands, one for the floor. Pictures: `tools/fuel/atlas.py` draws `sheet.webp`, `grit.webp`, `sheet.json` (fonts in `raw/fuel/fonts/`).
- **On the ground:** a station may stand on two tiles, so the page lifts its parts (`lift()` in `index.ts`) onto the ground, again when a neighbouring tile comes. A canopy hangs over the highest ground under it; its posts reach 3 m down.
- **Floor:** `floor.ts` cuts it out of the drawn ground's own triangles; the shader moves it 1.6 per mille towards the eye, so nothing flickers. Where the kerb has no ramp for a way in, a wedge of asphalt leads up (also for wheels: `world.floors`). It goes by itself once the ground has ramps there.
- **Light:** each corner knows how much canopy it sees: shade by day, cool white light by night (`UNDER`, `PANE` in `material.ts`).
- **Cars** (`cars.ts`): one to three at the pumps, drawn by features/cars as one more list in `fleet.lots`; parked cars in front of ways in are taken away. **People** (`folk.ts`): at most 6, 4, 2 by quality; one fills up, others walk to the shop and back.
- **Near and far:** `REACH` in `index.ts`: 150, 105, 60 m.
- **Look at it:** `tools/fuel/views.py` (from the street) and `tools/fuel/near.py` (pump, sign, shop, from above) write views for `tools/shot.mjs`.
- **Missing:** cars and people are not lit by the canopy at night; cars do not drive in and out; no chargers, because the map has none at these stations (`ev` in `models.ts` is ready).
