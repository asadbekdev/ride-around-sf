# Cable cars
Powell-Hyde (13 cars, loop 46 min), Powell-Mason (10, 35 min), California Street (11, 30 min). `?cablecars=0` leaves them out.
- `line.ts` tracks metre by metre (height, tilt, speed in bends), stops, crossings, single-track zones, turntables, timetable. Heights come again with every tile; `Leg.cover` is the bridge over Broadway.
- `sim.ts` where the timetable has every car (`reset`), and the gripman's eyes for those within `reach` 345 m (`think`): stops, signals, cars, rider, people, the car in front. `why` says what one waits for, `bump` is the last word, `TURN` the seconds on a turntable. A motor car that stands in the way for 16 s is taken away.
- `draw.ts` levels at 17 / 64 / 1500 m, one draw per type and level, a coarse one for shadows. `paint.ts` paint, wood, glass, lamps, signs; `COATS` the eight liveries. `table.ts` brick round the turntables, rails on the bridge.
- `crew.ts` gripman, conductor, passengers (`SPOTS`: where, which clip, how full the car must be), two pushers at the turntable. They are rows at the end of the people feature's table (`herd.end` wrapped at run time). `hail`: they look round when the rider rings, and the gripman rings back.
- `tow.ts` G beside a car: hang on and be pulled along; G, brake or steering lets go.
- `clear.ts` + `tracks.json`: which parked cars stand in the tracks. `cars/build.ts` leaves them out, `index.ts` takes them out of the obstacles.
## For others
`ctx.traffic.cars` holds the cable cars within reach too (`kind: 'cablecar'`), `ctx.traffic.trams` is what motor cars wait for (`px`, `pz`: the way ahead). Solids `kind: 'cablecar'` within 80 m. Events `cablecar-bell` {x, y, z, vx, vz, times}, `hold` (car or null).
## Make the files again (`public/cablecar/`, 1.5 MB)
- `.venv/bin/python tools/cablecar/track.py` routes out of `graph.bin` -> `lines.json`, `tracks.json` (after every new graph)
- `.venv/bin/python tools/cablecar/signs.py` lettering and wood -> `signs.webp`, `wood.webp`
- `Blender -b --python-exit-code 1 --python tools/cablecar/car.py` (`-- quick` without the light baked in) -> `cars.bin`; `kit.py` holds the shapes
## Check
- `node tools/cablecar/drive.mjs 450` one simulated hour at eight places, counts whatever touches; `lines` prints stops and slopes; `ALL=1`, `STAND=1`, `CARS=n`.
- `node tools/cablecar/look.mjs out name:line:leg:metre:cam(left,up,ahead):target:hour[:spin]` puts a car somewhere and takes its picture.
- The other simulators need `node --import ./tools/cablecar/shim.mjs …` since the graph reads the bridges.
## Missing
Hands stay on the bar while hanging on. Nobody walks up to the car at a stop: passengers fade in and out. The cable itself is not seen in the slot.
