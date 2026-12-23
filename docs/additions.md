# The seven additions: who does what, and how the parts fit
Read docs/HOW.md first, then this page, then the pages of the features you touch. The published game (branch `release`) stays as it is until all of this is finished; nobody runs `git`.

What the owner of the game asked for:
1. Tenderloin, 6th Street, around Civic Center: tents, tarps, cardboard, loaded shopping carts, mostly on certain blocks; people sitting against walls, sleeping in doorways, bent over and barely standing; small groups on corners, somebody talking to themselves; street cleaners, outreach workers, the line outside a free kitchen; families, kids, older residents; graffiti, closed shutters, trash, stained pavements.
2. Driverless taxis with spinning sensors, hesitating at corners.
3. Broken car window glass along the kerb near tourist spots.
4. Old streetcars on Market and the Embarcadero; buses that really stop at bus stops.
5. Cyclists, delivery riders and other scooters, some tipped over on the pavement.
6. Mission Street: fruit stands, food carts, music from doorways.
7. Tech shuttle buses, and people wearing work badges.
Not wanted now: rain, double-parked vans, roadworks.

## Tone
These are people's neighbourhoods. Show what one really sees there, plainly, as part of the city: residents, not a sight and not a joke. All kinds of people in every role (every age, skin colour, men and women; nobody's look is tied to being homeless, a vendor or an engineer). They react to the rider like everybody else. No drug use, no blood, no filth on people, no police scenes, nothing to collect, hit or gain points from; tents and people cannot be knocked over. Just as many neighbours walk by, sit, play, work and shop. No real brands, logos, lettering, car makes or company names (driverless taxi: white, no name; shuttles: plain, a small line number at most). Graffiti: own drawn tags and throw-ups, no words that insult, no real tags.

## Files: only touch your own
| job | owns |
|---|---|
| people | `src/features/people/`, `public/people/`, `tools/people/`, docs/people.md |
| fleet | `src/features/cars/{kinds,paint,fleet,build}.ts`, `sizes.json`, `tools/cars/`, `public/cars/`, docs/cars.md (its part) |
| traffic | `src/features/cars/{traffic,index}.ts` and new files there, `tools/cars/drive.mjs` |
| streetcar | `src/features/streetcar/`, `public/streetcar/`, `tools/streetcar/`, docs/streetcar.md |
| wheels | `src/features/wheels/`, `public/wheels/`, `tools/wheels/`, `src/features/rider/parked.ts`, docs/wheels.md |
| camps | `src/features/camps/`, `public/camps/`, `tools/camps/`, `pipeline/x_camps.py`, docs/camps.md |
| wear | `src/features/wear/`, `public/wear/`, `pipeline/x_wear.py`, docs/wear.md |
| shutters | `src/features/shops/`, `public/shops/`, `src/features/tags/`, `public/tags/`, `pipeline/x_tags.py`, docs/shops.md, docs/tags.md |
| market | `src/features/market/`, `public/market/`, `tools/market/`, `pipeline/x_market.py`, docs/market.md |
| sound | `src/features/sound/`, `public/sound/`, `tools/sound/`, docs/sound.md |
| life (second wave) | `src/features/life/`, `public/life/`, `pipeline/x_life.py`, docs/life.md |
Shared and only changed by the lead: `src/core/`, `src/main.ts`, `vite.config.ts`, everything else. `src/main.ts` already lists the new features under `LAST` (loaded once one rides). `node_modules`, `.venv`: use them, install nothing into them.
Several agents run at once: other people's half-finished code may break the page for a few minutes. Look with `--only light,ground,buildings,houses,blocks,shops,people,<yours>` or `--skip <broken>`, wait a little, never repair other people's files.

## Borrowing people: `ctx.guests` (job "people" makes it, everybody else uses it)
The types are in `src/core/guests.ts` (`Guest`, `Guests`, `Role`, `Halt`); read that file.
Set x, y, z, yaw, ph, look, fade whenever you like; `people` culls, picks the detail and draws after all other features' `frame`. Take people only within about 90 m of the camera and drop them beyond 105 m (`fade` them in and out over .6 s). At most 60 at once per feature on `high`, 40 `mid`, 20 `low`. Until `ctx.guests?.ready`, or if `has(clip)` is false, do without (use 'idle' or nobody). `take` sets y nowhere: ask `ctx.world.ground(x, z).y`.
Roles: resident = everyday, a little worn clothes; cleaner = hi-vis vest, gloves; outreach = bright plain vest over street clothes, small backpack; vendor = apron; cook = apron and cap; office = lanyard with a badge; courier = helmet, big square bag; cyclist, scooterist = helmet for most; driver = plain dark jacket.
New clips, all figures, feet or seat at y = 0 unless said otherwise, facing +z:
- `sitwall` on the ground, back against a wall at z = -.28, legs out; `sitwall2` the same, knees up, arms on them; `sleep` lying on one side, long axis along x, head at -x, within .55 m of depth; `bent` standing, bent forward from the hips, arms hanging, slowly swaying; `bent2` the same less far, knees soft; `lean` one shoulder or the back on a wall at z = -.22; `mutter` standing, talking with the hands, looking at nobody; `crouch` busy with something on the ground at z = .45; `squat`; `kneeltalk` one knee down, talking with somebody who sits at z = .8.
- `push` walks pushing a cart: hands on a bar at x = +-.21, y = .98, z = .46. `pushstand` the same, standing.
- `sweep` standing broom work: both hands on a stick from (.18, 1.28, .30) to a head at (.0, .03, .95); `picker` walking slowly with a litter picker, bag in the left hand; `ladle` stands behind a table at z = .45, y = .92, serves; `take` reaches out and takes something at (0, 1.05, .45).
- `cycle` on a bicycle: saddle (0, .97, 0), hands at (+-.24, 1.06, .56), pedal axle (0, .29, .17), crank .17 long, pedals at x = +-.12, ph 0 = right pedal up, turning forward; `cyclewait` the same with the left foot on the ground, bicycle upright. y = 0 is the road.
- `scoot` on an e-scooter: deck at y = .17, right foot at (-.02, .17, -.12), left foot at (.03, .17, .14), hands at (+-.24, 1.11, .40); `scootwait` left foot on the ground.
- children: `walk`, `run`, `idle`, `skip`, `hop`, `holdhand` (walks with one hand up at (.24, .95)); for grown-ups `leadchild` (walks, that hand down at (-.24, .95)).
- `wave`, `cheer`, `argue`, `laugh` if the library has good ones.

## Traffic
- `kinds.ts` exports `ROBO` (driverless taxi, id 'robo') and `COACH` (tech shuttle, id 'coach') besides `BUS`, `TAXI`; -1 while the body is not there. New bodies are ADDED AT THE END of the list: order of bodies = order of kinds, seeds of parked cars depend on it.
- Everything that moves on the road is in `ctx.traffic.cars` ({ id, x, y, z, yaw, speed, kind, lamps }) or adds itself there the way `features/cablecar` does; `ctx.traffic.trams` = what cars must wait for on rails. Bicycles and scooters add themselves with kind 'bicycle', 'scooter'.
- Events: `doors { x, z, kind: 'bus' | 'coach' | 'streetcar', open: boolean }`; `streetcar-bell { x, z }`; `ring { x, z }` a bicycle bell.
- `ctx.traffic.halts`: array of `{ x, z, yaw, kind, waiting: number }`, stops being served near the rider (door side = kerb): `life` puts people there.

## Placement data
City-wide lists are made by `pipeline/x_<job>.py` from `public/world` (tiles, graph) and written to `public/<job>/<job>.bin` or `.json` in one small file, sorted by tile; nothing is typed in by hand except lists of streets and blocks. The script must run again after a world rebuild without help. Look at `pipeline/x_furniture.py` for reading tiles. Street names and districts: `graph.bin`.
Keep a strip 1.3 m wide free along every pavement (for walkers, wheelchairs and the rider), corners, kerb ramps, bus stops, doors of homes and shops that are open. Things the rider can bump into go into `ctx.world.moving` only within 90 m (see how shops and furniture do it), never on the road.
Blocks for 1: densest on Hyde, Turk, Golden Gate, Eddy, Ellis, Jones, Leavenworth between Market/McAllister and O'Farrell; 6th Street from Market to Harrison with Stevenson, Jessie, Minna, Natoma; UN Plaza, Fulton and McAllister at Civic Center, Willow, Olive, Larkin. A few single ones: Division Street, under the freeways, 13th, Folsom, 16th and Mission. Nowhere else.
`public/camps/camps.bin` also carries places for people (job "life" uses them): kind 0 beside a tent, 1 seat at a wall, 2 doorway to lie in, 3 corner to stand; x, z, yaw (facing away from the wall).

## Budget for each feature, on `high`
.4 ms of CPU a frame, .4 ms GPU, 10 draw calls near, 3 far; 1.2 MB of files (people +2.5, fleet +.8, streetcar 1.5, sound 1.5); nothing allocated per frame; `static` tile objects or instancing; less on `mid` and `low` (read `ctx.quality`, listen to 'quality'). `src/core/tiers.ts` belongs to the lead: keep your numbers in your own files.
