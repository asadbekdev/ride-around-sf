# Sound
All in `src/features/sound/`, files in `public/sound/` (6.4 MB). `bytes.ts`: what the flight in has fetched the street takes over, so no file comes twice. Nothing is fetched before `ready`, nothing plays before the first key or tap; beds, instruments, `works.m4a`, `lines.m4a` come only when near, `steps.m4a` 12 s after the start.
- `index.ts` starts, sleeps on `ctx.paused` and in a hidden tab, fills `Now` (`now.ts`) from the game each frame. `need(name)` = is this sound there, and if not, get it. B = bell, emits `bell {x, z, yaw}`.
- `mix.ts` the desk: buses, four rooms (canyon, row, open, under), limiter, `Strip` = one placed voice, handed out for good: 24, on `low` 17 (`LOTS` in `city.ts`: cars, talkers, standing things, single shots, tunes; and two fog horns). `share(city, rider)` = the two sliders of the settings: gains `town` and `own` + `gust` (wind), at 1 all is as before.
- `scooter.ts` motor, tyres, joints, brake, kicks, wind. `FLOOR` = one line for each class of ground.
- `city.ts` chooses what is heard: beds by place (`slow()`), standing sources, chance events, fog horns, chimes, hits (`KNOCK`). `vehicles.ts` everything one vehicle does (`BY` = by kind). `horns.ts` eleven horns: the same car always has the same one.
- `stalls.ts` shop doors, food carts, groups of people; doors come from `market/places.ts`, else from its own list. `songs.ts` five loops as notes, `shop.ts` plays them through a small loudspeaker. Doors 7 to 25 h, heard to 46 m, never more than two at once.
- `works.ts` building sites, 7 to 16.75 h: those of `features/sites/places.ts` (`load()`; tools by `stage`, pauses by `busy`), the three loudest at a time, loud at the fence, dull when houses stand between (`City.behind`). Without that list: 14 unseen yards (`YARDS`), always muffled.
- `feet.ts` on foot (`ctx.foot`, docs/walk.md): scooter and riding wind fade with `foot.mix`; seven grounds, 6 to 10 real steps each, never one of the last three, left and right a little different; jacket; breath after about 9 s of running; stand, two notes of our own, deck, first push, and a scrape if the scooter lay on the ground. B does nothing on foot.
- `callers.ts` people who call to the rider: one in about 2 to 3 minutes among people, never within 40 s, only somebody who stands or walks within 9 m (`FREE` = which clips); grumpy only on the pavement, too fast or too close. `ONFOOT` = what is said to a walker.
- `beds.ts` random stretches of a recording, 4 s crossfades. `murmur.ts` a crowd out of the recorded voices. `places.ts` reads the 64 m grid. `bake.ts` (with `street.ts`, `raw.ts`, `music.ts`, `shop.ts`) makes every synthetic sound in a worker.
- `scenes.ts` scripted takes for offline rendering; its own chunk, players never load it.

- `phone.ts` the phone (event `phone`: up, down, tick, tap, sent, no, buzz), made here. `mix.cabin(k)` how much the inside of a car shuts out the street (event `seated`, doors shut).

**Events it listens to** (positions in metres; more fields are welcome)
- `voice {x, z, kind, on, id, y?, woman?, who?}`: somebody begins (`on: true`) or ends (`false`) to make a noise. `kind`: `talk` `broom` `cart` (shopping cart) `crowd` `grill` `bells` (ice cream). The same `id` again moves it; with `who` (any object with `x`, `z`) it follows by itself. At most 48 at a time; the nearest are heard.
- `doors {x, z, open}` bus or streetcar, `streetcar-bell {x, y, z, vx, vz}`, `cablecar-bell {x, z}`, `ring {x, z}` bicycle bell, `crunch {x, z, speed?}` glass under a wheel, `flutter {x, z, n?, kind?: 'gull'}`.
- `honk {x, z, kind?, id?, long?}` (without `kind` the nearest car is taken; the same car again within a minute leans on it), `shout {x, z, woman?}`, `hit {with, speed, into}`, `volume 0..1`, `set 'city' | 'rider'`, `aloud true | false` (the sound page of the settings is open: the street sounds on in the pause).
- `foot {on, x?, lying?}` (without `x`: put somewhere by the map, silent), `stand {x, z, down}`, `step {cls, run, left}`, `jump`, `landed {hard}`.
- Reads `ctx.traffic.cars` and `.trams`, `ctx.crowd.people` (`talking`, `woman`, `old`, `name`) and `.zoo`, `ctx.guests.list`, `ctx.foot`, `ctx.hour`, `ctx.night`, `ctx.fog`.

**Tools** (WAVs go to `shots/sound/`)
- `node tools/sound/render.mjs doorway:30 horns:38 calls:102 fence:54 onpavement:17 offandon:24 homes:12:own` → `r/*.wav`, a sheet of spectrograms, levels, clicks. Same as `scoot.sound.render(scene, seconds, solo)`. `node tools/sound/bake.mjs horn4 gong` single sounds. `node tools/sound/score.mjs` checks the songs' bars and chords.
- `.venv/bin/python -I tools/sound/look.py out.png a.wav` for any file. `places.py` after the world is rebuilt. `recordings.py`, `road.py` (`road.m4a`, `works.m4a`), `instruments.py` (`band-*.m4a`), `steps.py` (`steps.m4a`), `lines.py` (`lines.m4a`; open speech model in an environment of its own) make the files again; `--credit` writes the credits.

**Tuning:** a bed = its number in `bed('name', trim)`; motor = `run`, `pull`, `grind` in `scooter.ts`; doors, sites, carts = `loud` in `city.ts`; horns = `HORN`; callers = `speak()`; steps = the table in `feet.ts`. Aim at -17 (downtown) to -25 LUFS (park). `scoot.sound.cost()` = ms a frame.

**Missing:** nobody has listened yet: judged by spectrogram, level, an audio classifier and a speech recogniser. The fog horns' pitches are a guess, their rhythm is not. The `shout` of a woman is a man's voice moved up.
