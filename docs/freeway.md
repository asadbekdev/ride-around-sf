# Freeways (`src/features/freeway/`, `src/core/freeway.ts`, `pipeline/x_freeway.py`)
Traffic on the freeways, their ramps, the Bay Bridge and the Golden Gate Bridge, where nobody rides. The streets have their own (docs/cars.md); the two never meet: a car here comes and goes at the ends of its lane (`FADE`).

- `pipeline/x_freeway.py` (seconds, after `x_bridges.py`) strings the edges of the graph together: classes motorway, motorway_link and trunk with the flag "no scooters". 135 runs, 141 km, a point every 12 m with height, lanes, width, "in a tunnel"; and 2,224 lamps, every 62 m along the right edge, on roads from 15 m also along the left. -> `public/freeway/freeway.bin` (0.1 MB).
- `src/core/freeway.ts` reads the file once: `masts()` for features/bridges, which draws the posts, `masts(true)` and `decks()` for features/light. The Golden Gate Bridge keeps its own lamps; the western Bay Bridge is lit without posts.
- `tracks.ts` one lane = one line. A car is a place on it at time 0 and the lane's speed, so page and graphics card work out the same place from the clock; nothing is simulated, nobody overtakes. `GAP` metres between cars, `BUSY` how many are out by the hour.
- `draw.ts` beyond the reach of the real cars (`lo`, about 840 m at `high`) simple bodies up to `FAR`; head and tail lamps at every distance, two spots that melt into one; the light they throw on the road (not on `low`).
- `index.ts` up to there the cars are those of features/cars: `close()` is one of its `guests` and adds them to the fleet's list. Who stands in a lane has 25 m of it to himself.

**Light on decks.** The map of the street lamps (docs/light.md) holds one height for each place. Under a freeway that is now the deck, so that cars, rails and road up there are lit as in a street, and what lies more than 4 m below gets a third.
**Switches:** `?skip=freeway`. **Missing:** jams, lane changes, lorries with trailers; posts are not checked against trees.
