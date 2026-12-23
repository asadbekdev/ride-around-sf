# Speed: no stutters, short wait
Production build, 1440x810, full quality, 21 Dec 2026, on a busy machine (16 cores, load 12 to 50). Rides: mean of six routes, 45 s each. Loading: empty cache, 25 Mbit/s, 40 ms, middle of 3. "Before" is the state before this round, so fewer draws and less work for the graphics card are partly core/unseen.ts, core/parts.ts and the lighter shaders.

| | before | after | | before | after |
|---|---|---|---|---|---|
| frames > 25 ms a minute, ridden in turns | 51 (22 on a quieter day) | 7.1 | title | 1.2 s | 0.24 s |
| > 50 ms a minute, in turns | 7.2 (6.3) | 2.5 | flight starts | 37 s, 39.8 MB | 4.0 s, 9.7 MB |
| the same, three later passes | | 1.6 to 4.0, 0.7 to 1.6 | riding (key pressed) | 53 s | 10.1 s, 26 MB |
| worst frame / of our own work | 773 / 47 ms | 205 / 22 ms | riding, shaders unknown to the system | | 10.7 to 11.2 s (once 13.1) |
| our own work > 25 ms, a minute | 4.5 | 0 | in the flight: > 25 ms a minute | 175 | 51 to 71 |
| CPU a frame / draw calls | 7.0 to 8.9 ms / 469 | 5.3 to 5.5 ms / 320 | of our own work | 42 | 3 to 8 |

Memory: ten minutes of riding used to add 2,400 render objects and 1.2 GB. Now thirty minutes stay between 900 and 1,180 geometries, 97 textures, 1,180 and 1,500 render objects, 73 and 83 MB heap, 710 and 1,020 MB of buffers. Pictures of 10 places, before and after each step: SSIM 0.998 to 1.
**Measure** `node tools/smooth.mjs` rides six routes in real time and names the cause of each long frame (`--routes flight`, `--soak 10 --fast 4`, `--cold`); `node tools/load.mjs` times title, flight and riding (`--natural`, `--shots dir`, `--list`). Build first: `npx vite build --outDir shots/speed/dist`. "graphics card" with nothing else on the line is another program using it.
**Riding**
- `core/warm.ts` makes shaders in the background and sends data a few MB a frame. Nothing shows before it is on the card; `core/world.ts` (`hang`, `held`) leaves the old tile standing until then, and only then sends `tile`.
- `core/uniform.ts`: use its `uniform()` for what is the same for all things (time, sun, night): written once a picture, not once a thing. `core/still.ts`: only matrices of things that moved are worked out. `core/picture.ts`: pictures unpacked off the page's thread.
- Lists that change (`setUsage`): always `StreamDrawUsage`, never `DynamicDrawUsage`. three.js sends a dynamic list again with every picture, whole, changed or not; for stains, far houses and far trees that was 3.3 MB a picture on a phone. A stream list goes up only after `needsUpdate = true`, with its `addUpdateRange` stretches; do not clear stretches that may not have been sent yet (three.js clears them itself). Phone picture on Market Street: 3.62 MB before, 0.03 MB now.
- WebGL 2 (`warm.ts`, `pour`): a list of more than 400 KB only gets its room on the card and is filled a piece a frame; the thing shows when all of it is there. The page has to send it itself there, and the houses of one tile are up to 16 MB. Asking three.js about a list that may not be on the card yet: `backend.has` first. `backend.get` leaves an empty note, three.js then takes the list for sent, and the thing is never drawn ("no buffer is bound to enabled attribute").
- Phones (`core/order.ts`): solid things are drawn kind by kind, not from near to far, what has holes last; short rows of numbers go over only when they have changed. 28 to 46 % fewer WebGL calls a frame at six places, day and night (downtown 3672 to 2303), but only up to 17 % less processor time a picture (nothing at the Panhandle and in the Sunset at night). So a new material costs more there than a new mesh: share materials.
- Phones: `ctx.warm.early(material, lists)` has the shader made behind the title for a thing that turns up only later in the ride. `lists` must have the names, kinds and order of the real mesh, else it is another shader and nothing is won. The same goes for what the material is set to: the near trees switch `depthWrite`, so `trees/index.ts` does that first.
- Longest frame of a minute's ride on a phone's settings, processor slowed four times: Dolores Park 145 to 63 ms. What is left elsewhere (100 to 190 ms) is the shader of the landmarks and of shop glass, and clearing up memory. `tools/phone.mjs` says for each long frame what it was.
- Whatever `tile()` returns is `static`: it never moves, and changes to its material show up to 19 frames late. After adding to it later, call `updateMatrixWorld(true)`. A big texture array filled layer by layer: `userData.sparse = true`.
**From the press of the button to riding** (22 Dec 2026, press 2 to 2.5 s after opening, seconds; the ranges are runs at load 16 to 55; before: flight of 19 s, streets only after it had begun)

| | picture moves | riding | before |
|---|---|---|---|
| fast line, empty cache | 0 (fog opens after 1) | 5.6 to 9.1 | 21 to 39 |
| fast line, second visit | 0 (fog opens after 1) | 5.6 to 5.8 | 25 |
| 25 Mbit/s, empty cache | 0 (fog opens after 3) | 12 to 15 | 23 to 37 |
| fast line, shaders unknown to the system | 0 (fog opens after 1 to 2) | 7.4 to 7.8 | not measured |
| phone settings on this machine, 40 Mbit/s | 0 | 9 | not measured |

What it was: the flight itself; the streets began to load only once it flew; `ready()` waited for everything to be idle, cars at the far end too; a second of noise for the clouds on the page itself (now `light/noise.worker.ts`); 80 ground tiles for landmarks nobody sees from here (`early` in `landmarks/list.ts`); a street handed to the card as sparingly as during a ride (`ctx.hurry`: not while one comes down to it). What is left is the line: 26 MB until the street stands, and the pictures are as small as they can be without showing it. Two things that came with it: walls can now stand before their pictures are here, so a picture that takes another's place must not be thrown away at once and must raise `renderer.era` (`blocks/index.ts`); and everything the game fetches (files, pictures, code, workers) is asked for six times within about ten seconds (`core/net.ts`: `json`, `bytes`, `code`, `hire`; use these, not `fetch`, `import()` or `new Worker` alone). On a slow line the start says how much is here from 12 s after the press on (`public/journey/early.js`); a phone needs 19 MB until it rides, so 4 Mbit/s take 43 s. Measure: `node tools/load.mjs --press 2000 [--mbit 25] [--cold]`.
**Loading** (`main.ts`, `vite.config.ts`, `core/pack.ts`)
- The build squeezes `.bin` files without loss (152.6 to 89 MB, `tools/squeeze.mjs`), puts the title into `index.html`, and fetches files in the order they are needed: `FLIGHT`, `STREET`, `LAST` (cars, cable cars, people, sound). A new feature goes into one of these lists, else it counts as `STREET`.
- Features that come after the first tiles are told of them (`world.join`). `ctx.flyable`, `ctx.here` (streets are here), `ctx.curtain` (nobody sees the picture form, so everything may be made at once: robots, `?at`, cuts), `ctx.titled` (the title stands before it: all in small pieces, for its button has to answer), `ctx.staged` (there is a flight).
- A file that comes broken or cannot be read or unpacked is asked for again like one that did not come (`get` in `core/net.ts` round the whole of `unpack.ts` and `image.ts`); a tile three times more, later, before it stays a hole.
**Taps** (`node tools/taps.mjs`: INP as browsers count it, on a slowed processor; `--prof` with a build of `--minify false` says what is in each long frame)
- One feature's `init` a picture, behind the title too. In long work: `await ctx.rest()` between two pieces of it; it gives the page free once 12 ms are used up (4 while riding) and costs nothing behind the curtain. What is half done must not be in the scene yet.
- `core/warm.ts` writes a shader in pieces (`pieces`, a copy of three.js's `NodeBuilder.build` with stops) and reads what WebGL has made of it later, bit by bit (`reap`): each used to be one block of 100 to 400 ms on a slow phone.
- A tap needs three or four turns of the page until it is answered. Where a picture takes more than 20 ms, the one after a tap is left out (`tapped` in `main.ts`).
- Never start work in a tap's handler: answer, then `requestAnimationFrame` and `setTimeout`.
**Left** Cars and people can come a second or two after an early landing on a slow line. The ground's shader alone takes 18 ms to write, once, in the flight. A draw call still costs about 0.012 ms of CPU.
