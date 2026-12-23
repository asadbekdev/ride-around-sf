# Ride Around SF: how it is built, and the rules for working on it

A browser game: fly in over the bay, step onto a lime-green shared e-scooter, ride anywhere in the real San Francisco. First person, realistic light and materials, warm small details. three.js 0.188 `WebGPURenderer` + TSL node materials, TypeScript, Vite. The bar is a game people send to their friends: from the rider's eyes (1.7 m up, looking down the street) it must look like San Francisco, not like a tech demo.

**Everything is our own work or openly licensed.** Do not copy code, models, textures or text from bikenyc.netlify.app or any other game. Shops carry their real names where the open maps know them, in our own lettering and colours: no logos, no brand lettering or brand colours, no slogans, nothing said about a real shop beyond its name and trade. Names of single people (doctors, lawyers, teachers) stay out, and so does every name from the city's registers. Fronts without a known name, gas stations and tower doors get invented ones; the scooter is lime green, without a logo. No real person's likeness. **One exception, the owner's wish:** the driverless taxis look as they do in the real city, lettering and logo included (docs/cab.md). No other firm.

## Who owns what
Many agents work in this folder at the same time, each on ONE small job. **Only touch the files your job lists as yours** (normally `src/features/<yours>/`, `public/<yours>/`, `pipeline/x_<yours>.py`, `docs/<yours>.md`). Never edit `src/core/`, `src/main.ts`, `pipeline/s*.py`, `public/world/`, `index.html`, `package.json` or another feature: if you need a change there, make your side work without it and put the request in your final report. Never run `npm install`, `git`, or kill processes you did not start. `public/credits.json` is shared: append with `node tools/credit.mjs '<json>'` (it locks), never by hand.
Put throw-away files in `shots/<yours>/` (ignored). Use `/bin/rm`, `/bin/cp`, `/bin/mv` with `-f`: the plain ones ask questions and hang.

## The world
Metres. x = east, z = **south**, y = up. Origin 37.7700, -122.4376. Yaw 0 looks north (-z), grows clockwise: forward = (sin yaw, -cos yaw). Props' and cars' `yaw` in tile data is `atan2(dx, dz)` of the way they face: forward = (sin yaw, +cos yaw), i.e. rotate a model that faces +z by `rotation.y = yaw`. Height of the water: 0.6.
The city is cut into 256 m tiles (`public/world/tiles/<i>_<j>.bin`, made by `pipeline/`, read by `src/core/tile.ts`). Around the rider (330 m) tiles are `lod 0`, out to 1150 m `lod 1`; beyond, `features/far` draws a box for every building.
Arrays in a tile (`tile.data.a`; positions `*_pos`, `*_pts` are int16 in 2 cm steps from the tile's corner `data.x0, data.z0`; read them as `v / 50`):
- ground: `cell` (64x64, 4 m cells: class, or 255 = mixed), `gp/gi` + `meta.groups` pieces of mixed cells, `kp/ks` kerb lines (road on the side of (-dz, dx)), `sp/ss` shore lines. Classes: ROAD WALK YARD GRASS PATH SAND WOOD PITCH PLAZA SERVICE WATER. Everything but ROAD stands 14 cm higher (`lift(cls)`).
- buildings: use `buildings(tile)` from `src/core/shapes.ts`: rings, for each wall `face` (1 looks onto a street, 0 open side or back, 2 against a neighbour, blank up to `cover`), base/top, `kind`, `year`, `trade` (shop on the ground floor), `levels`, `part`, name. `kinds`, `trades`, `trees`, `props` name lists are in `public/world/index.json` (`ctx.index`).
- `t_pos t_kind t_size` trees (size = trunk diameter in inches); `p_kind p_pos p_yaw(/65536 of a turn) p_var` street furniture; `c_pos c_yaw c_seed` parked cars.
- `data.height(x, z)` bare land in world metres, `data.surface(x, z)` class, `data.normal(x, z)`.
Streets: `ctx.graph` (`src/core/graph.ts`): edges with name, class, width left/right of the centre line (`wl`, `wr`, to the kerb), `walk` width of the pavement, lanes, oneway, bike lane, rail (1 streetcar, 2 cable car), `sa/sb` how far the crossing reaches in from each end, bridges with deck heights `ya/yb`; `ctl` per node: 0 none, 1 stop signs, 2 signals.

## A feature
`src/features/<name>/index.ts` exports `feature: Feature` (see `src/core/types.ts`): `init(ctx)`, `tile(t, ctx)` returns `{ object, dispose }`, `frame(dt, ctx)`, `step(dt, ctx)` (physics rate; no drawing).
Heavy geometry goes in `src/features/<name>/build.ts`, `export function build(tile: TileData, lod)`, which runs in a worker (no three.js, no DOM there; return plain objects with typed arrays) and arrives as `t.built.<name>`. Turn a `Mesh` into geometry with `geometry()` from `src/core/mesh.ts`; put the object at `(data.x0, 0, data.z0)`.
Shared: `ctx.world.height/surface/ground/collide`, `ctx.world.moving` (things to bump into), `ctx.ride` (scooter state), `ctx.u.time / sunDir / eye / wind` TSL uniforms, `ctx.on/emit` events (`ready`, `tile`, `tile-gone`, `hit`, `resize`, plus your own), `ctx.wait(promise)` holds back "ready", `ctx.input.press(code, f)`, `ctx.cameraman`, `ctx.render`, `ctx.sun.dir`, `ctx.quality`.
If your feature needs something from another feature, look it up softly (events, `ctx.scene.getObjectByName`), and work without it.

Buildings are shared out by kind: `houses` draws victorian, stucco, box, modern_res, shed; `blocks` draws old_office, tower, shop, industrial, civic, roof; `buildings` is a stand-in that draws whatever kinds have no owner yet. Where `trade > 0`, the ground floor of the walls with `face === 1` belongs to `shops`: houses and blocks leave a plain flat wall there up to `min(4.2, h * .5)` m above the pavement in front, and shops sets its front on it. A feature that draws its own version of a real building lists the place in its `taken.json` (see `src/core/taken.ts`) and the stock one disappears, near and far.

## Speed is a feature
Target 60 fps at 1440x810 on a laptop GPU with everything on, and riding within 10 s of opening the page. For each feature: under ~1.5 ms of frame time; under ~150 draw calls in view; instancing or merged geometry for anything that repeats; nothing allocated per frame; tile builds under ~15 ms avg in the worker and under ~2 ms on the page; shadows only from what matters (`castShadow` costs three more draws); under 6 MB of downloads, as WebP (cwebp is installed) or packed meshes. Always free what a tile made in `dispose`. Shared materials: make them once, not for each tile.

## Looks
Real sizes, real wear. Physically based: albedo between 0.04 and 0.85, almost nothing pure white or black or saturated. San Francisco's light is clear and slightly cool with a low warm sun; colours are pastel stucco, painted wood, pale concrete, dark wet-looking cypress green, International Orange. Break up every flat surface; vary every repeated thing by its id (`rnd(id, k)` in `src/core/shapes.ts`).
Open textures: ambientCG (`https://ambientcg.com/get?file=<Id>_1K-JPG.zip`, search `https://ambientcg.com/api/v2/full_json?q=stucco&limit=20&type=Material`) and Poly Haven (`https://api.polyhaven.com`), both CC0. Open 3D models: `.venv/bin/python tools/models.py find "<words>"`, then `get <uid>`. Blender for cleaning, thinning and baking: `/Applications/Blender.app/Contents/MacOS/Blender -b --python x.py -- args`. Take off badges, lettering and logos. Use a generic User-Agent; never send personal details to any site.

## Check your own work with your own eyes
`node tools/shot.mjs` starts its own server, opens the game in a real browser with a GPU, prints errors, draw calls and worker times, and saves pictures. Then LOOK at the picture (Read tool) and be hard on it: what would a San Franciscan laugh at? Fix, repeat. At least five rounds; pictures from the rider's height as well as from above; never report something you have not seen working.
```
node tools/shot.mjs --out shots/me/a.png --ll 37.7614,-122.4350,90 --only light,ground,buildings,mine     # lat,lon,yaw
node tools/shot.mjs --views shots/me/views.json        # [{out, ll|at, eye, tilt, eval, wait}]: many pictures in one go, much faster
```
`--eye 40` floats 40 m up, `--tilt -20` looks down, `--keys KeyW:4` rides, `--eval "js"` asks the page (`window.scoot.ctx`, `.step(n)`, `.features`). `npx tsc --noEmit` must stay clean for your files.
Good places: Alamo Square 37.7762,-122.4328 (Steiner St, yaw 90 looks at the houses); Lombard crooked block 37.8021,-122.4187; Hyde St down to the bay 37.8030,-122.4192,355; Castro 37.7614,-122.4350; Mission 37.7599,-122.4190; Chinatown Grant Ave 37.7946,-122.4066; Financial District 37.7936,-122.4000; Market St 37.7855,-122.4058,45; Embarcadero 37.7955,-122.3937; Sunset 37.7550,-122.4900; Golden Gate Bridge 37.8080,-122.4750,340; Golden Gate Park 37.7700,-122.4700; Ocean Beach 37.7600,-122.5095; Dolores Park 37.7596,-122.4269.

## When you are done
Write `docs/<yours>.md`: at most 25 lines, what is where, how to tune it, what is missing. Final report to the lead: what works (seen), what does not, the numbers (draws, ms, MB), requests for core. Under 250 words.

## Second round (everything is built; now it is made good)
- All 15 features run together. `ll=` now puts you in the lane of the nearest street; `at=x,z,yaw` stays exact. The bridge patch is in core; the renderer has a reversed depth buffer.
- `node tools/cost.mjs [--ll ..] [--size 2592x1675] [--each]` says what a frame really costs (CPU ms, and ms until the graphics card is done), and per feature. The `fps` of `shot.mjs` is too low by a lot: the hidden browser is slow at showing frames and the machine is busy. Judge by `cost.mjs`, best of several runs.
- `.venv/bin/python tools/sheet.py out.jpg 3 640 a.png b.png ..` puts pictures side by side: look at one sheet instead of ten pictures.
- `pipeline/all.sh` rebuilds the city data in the right order (about 6 min). Only the owner of the pipeline runs it. `raw/public_old` is the state after the first round.
- Several agents work at the same time in the same folder. Edit only files you own; elsewhere make small `Edit`s, re-read the file right before, and never write a whole file you do not own. Never undo what you did not do. Leave no stray servers or browsers running.
- Write wishes for the city data (wrong heights, wrong ground, things in wrong places) as one line each into `docs/todo.md`: `x,z | what is wrong | what it should be`.
- After the second round: read docs/speed.md before adding a feature (load order in main.ts, `static` things in tiles, shared uniforms in core/uniform.ts) and docs/quality.md for the tiers. After any change to the city data run `npm run robot`.
