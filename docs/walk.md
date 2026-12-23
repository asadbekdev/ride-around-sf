# On foot: get off the scooter and walk about, as in the big open-world games
Read docs/HOW.md, docs/additions.md (Tone, budgets), docs/rider.md, docs/journey.md, docs/people.md, docs/speed.md first. The owner's words: "character should be able to get off lime scooters and walk around, look up and down like GTA".

## What the player gets
- **E** steps off (below 6 mph; faster: brakes first, then steps off by itself). The scooter stays on its stand where it is; if that is in the street, it is put onto the pavement beside the kerb as soon as the player sits in a taxi, or is 12 m away and does not look (`aside`, `clean` in rider/afoot.ts), because cars and the taxi itself would wait behind it for ever. **E** beside any shared scooter, the own one or one of the 1,775 parked ones, standing or lying: steps on and rides that one. A small hint "E  ride" shows when one is in reach (1.8 m).
- On foot the camera is behind and a little above the right shoulder (third person); **C** changes to the eyes and back. The mouse looks around all the way: up to the sky and down to the feet (pitch -80 to +80 degrees), without a button held once one has clicked into the picture (pointer lock); dragging still works when the browser refuses. Esc gives the mouse back; Esc again pauses. The same free look on the scooter, which comes back to straight ahead after a while when riding, as now.
- **W A S D** walk where the camera looks (1.5 m/s), **Shift** runs (5 m/s), **Space** jumps, kerbs and steps are climbed. Slides along walls, cannot walk into deep water, never falls through the world, never gets trapped (**R** puts one back on the pavement).
- The camera never goes into walls, ground or cars; near the body it dissolves or comes closer.
- Phone: the left thumb is a stick (tilt it far to run), the right side looks around, buttons: jump, scooter (get off / on), camera.
- Map, photo mode, pause, stories, day and night work on foot. The dial shows the own scooter; after a trip by map one is on a scooter again.
- The old E (camera rises, map opens, pick another scooter) is part of the map now: M.

## The parts (types: `src/core/foot.ts`; `ctx.foot`)
| job | owns |
|---|---|
| feet | `src/core/{foot,ride,input,eyes}.ts`, the lines of `src/main.ts` that call them, `src/features/walk/` if needed |
| controls | `src/features/journey/`, `public/journey/`, `tools/journey/`, docs/journey.md |
| scooter | `src/features/rider/`, `public/rider/`, `tools/rider/`, docs/rider.md |
| player | `src/features/people/`, `public/people/`, `tools/people/`, docs/people.md |
| sound | `src/features/sound/`, `public/sound/`, docs/sound.md |
| robot | `tools/robot.mjs`, `tools/robot/`, docs/robot.md |
- **feet** moves the player and the camera and fills `ctx.foot`. While `foot.on`: `ride.locked`-like rest for the scooter's physics, but `ctx.ride.x, y, z, yaw, speed` follow the walker every step. `ctx.cameraman` stays null (it means "flying" to others). Input: `ctx.input.walk(): { x, z, run, jump }` (x to the right, z ahead, -1..1), `ctx.input.stick` written by touch; `ctx.input.free` = mouse is captured. Events: `foot { on }` when stepping off or on begins, `step { x, z, cls, run, left }` for every footfall, `jump`, `landed { hard }`.
- **player** draws the figure: watches `ctx.foot` by itself, on foot and while stepping off and on (`mix`); nothing to call. In the eyes view only its shadow. It looks like the rider in features/rider/body.ts (same jacket, trousers, shoes, gloves, helmet).
- **scooter** puts the scooter on its stand at `foot.scooter`, hides hands and body on foot, writes `foot.near`, turns a parked one into the own one on `mount`. The rider's body is seen until `mix` passes .3, then the walking figure.
- **controls**: keys, hints, dial, touch, help in the pause; calls `foot.leave()`, `foot.mount()`; nobody else listens to E.
- Everybody else goes on reading `ctx.ride`; who needs to know asks `ctx.foot?.on` (sound: no motor, no tyres; cable cars: no towing on foot; people: call out other lines).
Being led: `foot.follow(f)` hands the walker to somebody (features/cab: to the door of a car), `foot.body` while a body of its own says where he is (people/getin.ts), `foot.sit()`, `foot.rise(places, y, yaw)`; `foot.act` is `cab` meanwhile, `foot.seated` in the car.
Hitting and hurting: nobody can be pushed over, punched or robbed. People step aside as they do for the scooter, cars stop.

## State of core (feet, working since 02:45; additions to the interface)
- `foot.leave()`, `foot.mount()` work now, and the camera behind; `mount` falls back to the own scooter within 1.8 m while nobody writes `near`. `foot.act` says what goes by itself: `brake`, `off`, `to` (walks up to the scooter), `up` (steps on), `out` (finds a way out).
- Where the scooter stands: at `foot.scooter` when that is not null (it glides a little while one steps off, and while one steps on it is the one being taken), else under the rider at `ctx.ride`. On stepping on, `foot { on: false, own, x, z, yaw }` comes at the start of `up`; `foot.on` turns false when `mix` reaches .3.
- `foot.phase` 0..1: the stride; at 0 the left foot comes down, at .5 the right one (that is also when `step` is sent). `foot.vy`: through the air.
- `ctx.input.stick = { x, z, run, jump }` is written by touch, `ctx.input.legs` by robots. `ctx.input.free` and the event `mouse` (true/false): captured or not. `ctx.input.enabled = false` gives the mouse back by itself, `true` takes it again; also `ctx.input.grab()`, `.release()`.
- `ctx.ride.put(..)` by anybody ends the walk (after a trip by map one is on a scooter); `ctx.ride.rescue()` on foot is `foot.rescue()`: R works in both. It sends `rescue { x, z, foot: true }`.
- `noroom` is sent when one braked to step off but walls or cars stand on both sides. `foot.stand(x, y, z, yaw, cls, deck)` puts the walker somewhere else. While one steps on, the look eases to straight ahead by itself (the short way round, .8 to 1.3 s); after a `ride.put` by somebody else it stays as that one sets it in `eyes.yaw` and `eyes.tilt`, without a blend.

## How it moves, how to tune it
Everything is in constants at the top of `src/core/foot.ts` and `src/core/eyes.ts`; metres, seconds, radians.
- **Speed**: `WALKS`, `RUNS`; `PUSH` start, `STOP` stop and turn, `AIR` steering in the air. Walking is there in .2 s, running in .65 s; from a run he stands in .5 s, turns about in .9 s. Uphill divides by 1 + 2 x slope; sand .74, grass and wood .93, wading .55.
- **Jump**: `UP` from the height (.55 m), `G` 12 (more than nature: less floating). It may be asked for .14 s early and .08 s after an edge. Jumping gets him onto things up to .9 m.
- **What stops him**: a circle of `R` .25 against `world.collide`; besides that steps over `STEP` .45, drops over `DROP` .9 below where he last stood, water, land steeper than `STEEP` up and `SHEER` down (twice that on paths and stairs) are walls he slides along (`no()`). Drops are never deeper than a jump back up, so no pit can catch him. `crack()` bridges gaps between the pieces of a deck.
- **Pushing straight against a car or a wall**: after `LEAN` (.3 s, .7 s) `round()` takes him along it to its end if that is within `ROUND` (3.4 m, 7 m), else slowly to the side he leans to; exactly straight on he stays.
- **Wedged**: no .35 m in `WEDGED` 1.2 s, or no 1.1 m in 5 s: `help()` looks in 16 directions; with four or more open he only leans on something: against a wall he stays, round a table, a pole, a car he takes a step; else he goes the open way, or squeezes through to the nearest firm spot, or, the second time within 1.1 m (`asks`), `rescue()`.
- **Camera**: `FOOT` and `RIDE` (far, side, neck, rise). A ray with the thickness `LENS` against walls, cars, tents (`sweep()`); people and trunks only shorten it. It looks `AHEAD` along the way and to both sides, so it begins to come closer before a corner; in at 11 a second, out at 2.6. `TURN`, `TILT`: the mouse, unsmoothed. Walking by keys alone, the camera comes round slowly behind him.
- **Check**: `node tools/walk.mjs [--seed 3] [--with all] [--places stairs] [--at=x,z,yaw,y]`: 5 h on foot in a minute; lists wedged, trapped, fell through, inside, deep water, flung, camera in a wall, each with its place. One place again: `--at`.
