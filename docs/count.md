# Counting visits
Open Analytics (self-hosted, v0.8.0) shows how the game is used: https://analytics.asadbek.cloud/dashboard, project "Ride Around SF".
- `index.html` puts a waiting line at `window.oa` and loads `public/oa-0.8.0.js` after 0.7 s, so that the game never waits for it. Only on `ridearoundsf.com` and the old address `ridearoundsf.asadbek.cloud`, not for robots (`?count` lets a test through). The collector itself drops visits that send Global Privacy Control; our own record has them.
- The tracker keeps a random visitor number in the browser's local storage, so that people who come back are known. The key in the page is the site's public write-only key.
- `tools/count/build.sh` builds the tracker from the pinned release plus `site.patch`: of a visitor's origin only the site is kept, of our own address only `utm_` names, no clicks.
- The game's own events are in `src/core/count.ts`. **The dashboard counts events by name** (how often, how many visitors) and of their facts shows only the last ones sent, so what is to be compared stands in the name, after a colon. At most once a visit, unless "each time" is said.

| event | when | facts |
|---|---|---|
| `flight_loaded` | the flight can begin | `wait_s`, `engine` webgpu or webgl2 |
| `flight_started` | the start button has been pressed and the flight begins | `wait_s`, `at_the_button_s` how long all was ready and nobody pressed |
| `ride_started` | one rides | `wait_s` (the flight is part of it, looking at the title is not), `flight` watched or none (reduced motion), `quality`, `engine`, `touch` |
| `left:loading_within_10s`, `left:title_10_to_30s`, `left:flight_after_30s` | gone before riding, at which stage, after how long | `after_s` |
| `rode:1_min` 5 15 30 60 | minutes with the wheels turning | `quality` |
| `rode:1_mi` 3 5 10 26 | miles | `minutes` |
| `ride_ended` | the page closes after a ride | `minutes`, `miles`, `minutes_on_foot`, `top_mph`, `neighborhoods`, `stories`, `photos`, `hits`, `fps`, `quality`, `touch` |
| `area:north_beach` .. | 20 s of riding in a neighborhood of the game's city | `nth` |
| `fps:computer_55_up`, `fps:phone_30_to_45` .. | mean pictures a second after a minute of riding | `fps`, `worst`, `quality`, `engine`, `pixels` (percent) |
| `picture:computer_high` .. | the picture one has by then | |
| `quality:auto_down`, `quality:auto_up`, `quality:picked_high` .. | the game or the player changes the picture | `to`, `after_s` |
| `setting:people_many`, `setting:units_kilometers`, `setting:fov` .. | one left the settings with something changed, once for each | `to`; for `setting:keys` `moved`, how many keys (quality is counted above) |
| `use:map` `pause` `park` `bell` `camera` `sound_off` `time_of_day` | used at all | |
| `story_found` each time, `story:<title>` | | `story`, `found` how many so far |
| `place_picked` each time, `pick:<place or kind>` | picked on the map | `kind`, `place` |
| `map_search`, `search:<kind>` or `search:nothing` | an answer of the search was taken, or the map was left with nothing found | `found`, `kind` (address, corner, street, shop, firm, spot, hood, place); never what was typed or which address |
| `photo_taken` each time, `cable_car_held` | | |
| `cab:called`, `cab:came`, `cab:got_in`, `cab:skipped`, `cab:arrived` | a driverless car, step by step (docs/cab.md); never where to | |
| `cab:called_off`, `cab:got_out_early`, `cab:left_without` | the player changed his mind, or walked off | |
| `cab:none`, `cab:never_came`, `cab:let_out` | no car could come, it did not find the way, or it could not get on: should stay rare | |
| `route:started`, `route:half`, `route:finished` | a route drawn at /routes is ridden (docs/guide.md); never which one | `miles`, `minutes` |
| `route:left_the_line`, `route:ended`, `route:another`, `route:from_the_map` | left it for the first time; ended on the big map; "Draw another" at the end; "draw one" on the big map | |
| `trail:started`, `trail:saved`, `trail:too_short`, `trail:taken`, `trail:to_strava`, `trail:deleted`, each time | a ride is recorded (docs/trail.md): begun, kept, too short to keep, its file taken, "Open Strava" clicked, thrown away; never where it went | `miles`, `feet_up`, `minutes` |
| `hit:wall`, `hit:car` .. | ran into something | |
| `walk:got_off`, `walk:took_another_scooter`, `walked:1_min` .. | on foot (event `foot`, `ctx.foot`) | |
| `problem:stuck_loading_<part>`, `problem:slow_loading_<part>` | nothing new came for 20 s, or loading took 90 s in all, and "Try again" is offered; sent at once. The part: `code`, `card` (graphics), `index`, `graph`, `distance`, `<feature>_code`, `<feature>_start`, `<feature>_files`, `landing`; `many` for more than three | `parts` all it waited for, `after_s`, `engine` ("webgpu offered": not decided yet), `window`, `release`, `pressed`; `mb` of `of_mb` that had come, `kbit_s` how fast. Bytes that still trickle in count as something new (since release 49), so a slow line alone is no longer "stuck" |
| `problem:failed_loading_<part>` | that part broke, each part once, sent at once. A file is asked for six times within about ten seconds before this (`core/net.ts`). Where the start cannot go on, "Try again" is offered | the same and `what` |
| `slow_line` | 12 s after the press the city is still coming down the line: "Slow connection" with the share that is here. No fault | the same as stuck |
| `try_again` | "Try again" pressed | the same |
| `problem:error` up to 3 | our own code failed | `what` words of the message, `where` file, `stage` |
| `problem:broken_part` | a feature fails while drawing | `stage` |
| `problem:graphics_lost` | the graphics card gave up, also while all still loads | `stage`, `quality`, `engine`, `after_s`, `window`, `hidden` (nobody was looking: phones do that, no fault), `spare` (it was on the lightest picture already, see quality.md). The page goes on by itself afterwards |
| `problem:stuck` | put back onto the street | `neighborhood` |
| `cannot_run`, `problem:cannot_run_no_graphics` | nothing can be drawn here, or the browser is too old: no second try helps; the page says how to turn 3D graphics on in that browser | `why`, `after_s`, `webgpu`, `window`, `touch` |

What a phone's browser kills in the background sends no `ride_ended`; for sums rely on `rode:`.

Never add names of people or anything typed. Coordinates go to our own record only (docs/log.md): the dashboard cannot show them.
