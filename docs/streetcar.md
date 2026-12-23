# Streetcars
The old cars of the F line on their real tracks: one ring of 16.3 km, Castro, Market, Ferry Building, Embarcadero, Jefferson, back by Beach. 36 cars, one every 118 s each way, once round in 71 min. `?streetcars=0` leaves them out.
- `line.ts` the ring metre by metre (place, height, tilt, speed in bends), 57 stops, 108 crossings (103 with signals), timetable. Made in slices while loading.
- `sim.ts` where the timetable has every car (`reset`), and the driver's eyes for those within `reach` 345 m: stops 10-20 s with open doors, signals, cars, rider, the car in front, the crossing at Noe that only one may use (`zones`). `why` says what one waits for. A motor car that waits for it and blocks it goes after 16 s, any other after 85 s; `pin` is one touching its side, `slips` whether it may graze past; somebody who stays on the track is passed at a creep after 20 s.
- `draw.ts` levels at 15 / 56 / 1500 m (low 7 / 34 / 900), one draw per body and level, a coarse one for shadows. Bogies, wheels, pole and door leaves turn in the vertex shader (16 numbers per car).
- `paint.ts` `COATS`: 0-7 streamlined, 8-11 arched roof, all own mixtures. Rolls show street names only.
- `crew.ts` driver and passengers (`SPOTS`) through `ctx.guests`, within 80 m. `clear.ts` + `tracks.json`: `inTheWay(x, z)`, which parked cars stand in the tracks; `index.ts` takes them out of the obstacles.
## For others
In `ctx.traffic.trams` and `ctx.traffic.cars` (`kind: 'streetcar'`, ids from 9201). A stop being served is in `ctx.traffic.halts`. Events `doors` {x, z, kind, open}, `streetcar-bell` {x, y, z, vx, vz, times}. Solids push the rider out sideways.
## Make the files again (`public/streetcar/`, 0.77 MB)
- `.venv/bin/python tools/streetcar/track.py` -> `line.json`, `tracks.json` (after every new graph)
- `.venv/bin/python tools/streetcar/signs.py` -> `signs.webp`
- `Blender -b --python-exit-code 1 --python tools/streetcar/car.py` (`-- quick` rough light, `-- all` pictures) -> `cars.bin`; `shell.py` bends the body
## Check
- `node tools/streetcar/drive.mjs 450 [place]` runs them with the motor traffic without a browser, counts whatever touches; `line` prints stops and crossings; `ALL=1`, `STAND=1`, `CARS=n`.
- `node tools/streetcar/look.mjs shots/streetcar/x name:metre:body:coat:cam(left,up,ahead):target:hour:doors:lens` puts a car somewhere and takes its picture.
## Missing
Nobody walks up to the car at a stop: passengers fade in and out. Parked cars are still drawn in the tracks until `cars/build.ts` asks `clear.ts`.
