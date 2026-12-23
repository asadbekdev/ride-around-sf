# The robot rider
Rides the city much faster than real time and lists where a player would get stuck, fall, be flung about or be trapped. `tools/robot.mjs` (browser, sharing out the work), `tools/robot/page.js` (the riders), `tools/robot/novice.js` (the beginner), `tools/robot/list.mjs` (clusters and table).

**Run**: `npm run robot` (2 to 4 min, 3 pages), or `node tools/robot.mjs --mode lanes,wild,walls --share .25 --area=x0,z0,x1,z1 --seed 2 --out shots/robot/a.json --top 60`. `--with all` adds cars, people, houses' stairs and cable cars (8 min for a third of the streets). `--show file.json` prints an old result again.
- `lanes`: every street in the right-hand lane, both ways, all decks. `wild`: 60 s each from 1,500 places like a clumsy human: weaving, pavements, parks, W held against walls. `walls`: 1,500 starts anywhere, in houses and trees too.
- `stuck` more than 2 s in one place; `trap` no way out in 26 s; `held up` is a human against a wall who gets away; `steep` means over 13 % on a deck, 38 % on land.

**Latest** (21 Dec): 3,553 km, 144 h of play; 1,915 of 1,915 km of streets, 357 of 357 decks.

| | before | now |
|---|---|---|
| places stuck in the lane | 6,592 | 24 (12 cars, 5 walls, 4 rails, tree, pole, 1 unknown) |
| flung / fell off a deck / rescue leads nowhere | 47 / 6 / 1,684 | 0 / 5 / 0 |
| trapped, of 1,500 rides | 413 | 0 (way out: 1.5 s, slowest 5 % 2.9 s) |
| bad starts, of 1,500 | 490 | 6 |

**How the rider gets out** (`src/core/ride.ts`, constants `BLUNT KNOCK PUSHES SAME TRIES`)
- Two circles slide along walls. A glancing hit costs a little speed and turns the scooter along the wall. Straight on (`into` over `BLUNT`, faster than 3.5 m/s) it rolls back a hand's breadth or two while the nose swings to the side one steers to, else to the open side.
- Pushing against something for `PUSHES` = .45 s, with "go" or with "back": `help()` turns the scooter to where there is room (rather to the side one steers to, rather onto the road; going back: the rear, to the side) and `push()` walks it there.
- Helped again in the same area he keeps to the way he was pushed last time (`ox`, `oz`), .6 m further each time: along a long wall, not to and fro.
- The third time (`AGAIN`) within `AREA` 12 m and `WHILE` 14 s of the last he wants to get past: `past()` looks for a way on foot, between two parked cars or by a pole, and pushes it through.
- After `TRIES` within `SAME` = 3 m he lifts it over what holds it (`beside`, `over`: never through a wall); only if that fails is he set in the nearest lane (event `rescue` {x, z}). 3 m away everything counts from nought again.
- Gaps under `GAP` = 1.2 m between two parked cars are closed for the scooter (`tie` in `world.ts`, `collide(.., wheels = true)`), open for walkers, and open again when one of the two cars is taken out (`fat` below 0).
- A thumb on glass (`Want.thumb`): at speed the bars turn less far than with keys and follow sooner.

**The beginner** `node tools/novice.mjs` (half a minute; `tools/robot/novice.js`): holds "go", sees late, steers too much, pushes on for seconds, then tries left, right, back; with keys, thumb and on foot, most of it round the start, Chinatown, Nob Hill and downtown. For an hour of play: rescues, `still` (no 12 cm in half a second), `stand` (the same without rolling to and fro), `frozen` (nor turning), helps, lifts, bumps. `--core folder` plays with other copies of `ride.ts`, `foot.ts` ..: before and after with the same players. `--plain`: rides without a touch, to compare: must stay the same to the last digit.

**Left**
- Land and deck still do not meet where two roads lie side by side at different heights: 2875,2308 (Cesar Chavez ramps, 1.3 m), 1130,4251 and 1150,4248 (Alemany, .8 m), 1026,4241 (Congdon, .7 m), -2937,7207 (Junipero Serra, .9 m). `node tools/hills.mjs` lists them all.
- Walls at the kerb of five narrow streets (Eastman, San Antonio, Beacon, Raccoon, Lake Merced Hill); the tunnel mouth on Yerba Buena is closed on purpose; shopfronts that stand out of the wall are not solid.
