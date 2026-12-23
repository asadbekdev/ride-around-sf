# Bicycles and scooters with people on them (`src/features/wheels/`)
- `ways.ts` where they ride: `BUSY` (1 = Valencia, Market; other streets by class; the Wiggle by name and place), less by night (`hourly`), `side()` = middle of the painted lane, else clear of car doors; `kerbside()` (core/graph.ts) = Valencia Street from 15th to 23rd, where the lane runs along the kerb behind the parked cars.
- `riders.ts` `Riders`: a pool of 14 (`mid` 9, `low` 5). Everybody lays a line of points 1 m apart 48 m ahead (`extend`: next street by popularity, round corners), aims the bars at a point on it, and has legs with so many watts: slower uphill, gears, freewheels downhill, at most 10.5 m/s. `think()` every 8 steps: signals (red = stop; at stop signs 30 % stop, the rest roll through at 2 m/s if free), `free()` = nobody about to be on my line, `meet()` = who is on it (cars, trams, other wheels, the player, people on foot): keep behind, pass on the left if there is room (not where posts stand: `slim`), along the kerb past cars that wait, ring if it is the player.
- Bumping into one (`hit`): both wobble and slow down, "hey"; nobody falls.
- `index.ts` glue: `ctx.guests.take()` lends the person (role cyclist, courier, scooterist; clips `cycle`, `cyclewait`, `scoot`, `scootwait`), without one nothing is put on the street. `g.ph` = crank / 2 pi, `g.rx`, `g.rz` = tilt of the machine. Each rider is a `Wheel` in `ctx.traffic.wheels` (cars and cable cars see it) and two circles in `ctx.world.moving` near the player.
- Appear 34 m away or more out of sight, 66 m or more in sight, go at 106 m, and after 14 s of standing unseen (90 s at a red light).
- `draw.ts`, `paint.ts`: one material, the corners fetched from a texture; near, middle and far machines are one draw each, shadows one more (at most 4). Wheels, cranks, pedals and bars turn in the vertex shader; fast spokes become a haze; lamps by night.
- `posts.ts`: the white flexible posts beside Valencia's lane, 391 of them from `public/ground/posts.bin`; those within 150 m (`mid` 100, `low` 60) are one draw and one for the shadow. Nothing collides with them.
- Locked bicycles: half of the racks in the furniture data get one or two, only where 1.35 m of pavement stays free; solid.
- Machines: `tools/wheels/make.py` (own work, no brands): `/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 --python tools/wheels/make.py` writes `public/wheels/wheels.bin` (0.33 MB). Contact points (saddle, pedals, grips, deck) as in docs/additions.md; change them there and in `tools/people/poses.py` together.

**Shared scooters** (`src/features/rider/parked.ts`): `how()` decides per scooter: about 1 in 9 on its side, 1 in 20 leaning on a pole, tree or wall, the rest upright, often in rows; 1.35 m stays free. Taking, leaving and bumping work as before.

**Looking at it** `?wheels=lab` machines in a row before you (`&turn=30`: bars turned), `?wheels=alone` rides without people (tests only), `?wheels=none`. `scoot.features.find(f => f.name === 'wheels').riders.all`.

**Cost** (M3 Max, Valencia, 13 riders): 0.04 ms CPU, under 0.1 ms GPU, 4 draws.

**Not there:** the graph has no bicycle paths (Panhandle, bridge walkway, park paths), so nobody rides on them; no clip for standing on the pedals.
