# The robot rider
Rides the city much faster than real time and lists where a player would get stuck, fall, be flung about or be trapped. `tools/robot.mjs` (browser, sharing out the work), `tools/robot/page.js` (the riders), `tools/robot/list.mjs` (clusters and table).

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

**How the rider gets out** (`src/core/ride.ts`): two circles slide along walls; after 1.5 s he turns the scooter to where there is room and pushes it; if there is none he is set in the nearest lane (event `rescue` {x, z}).

**Left**
- **Next build**: `s1_read.py` is newer than the city. It also lifts deck ends behind a short stub of street (Hyde Street over Broadway still dips 2 m). Delete `dem decks ground buildings things` in `raw/stage`, run `pipeline/all.sh`.
- Land and deck do not meet at 1688,-2907 (Hyde), 3925,800 (18th), -984,5723 (San Jose), -486,2104 (Market), 2894,2335 and 2923,2361 (Cesar Chavez ramps, decks cross at one height).
- Walls at the kerb of five narrow streets (Eastman, San Antonio, Beacon, Raccoon, Lake Merced Hill); the tunnel mouth on Yerba Buena is closed on purpose; shopfronts that stand out of the wall are not solid.
