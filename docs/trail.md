# Recording a ride, for Strava
People asked to make a route inside the 3D city and take it to Strava or Ride with GPS. One records it, as on a bike computer: **nothing is written down before one asks for it**.

**L** begins and **L** ends it; on phones the button at the top (a dot begins, a square ends); also in the pause and on the big map. While it runs a red dot, the miles and the key to stop stand under the name of the street, and the way is a red line on both maps. When it ends the big map opens on it: **"Your rides"**, with one button, "Take it to Strava". All rides stay there, the newest first, each can be looked at, taken, deleted (and brought back at once). The file is a GPX track with heights and **without times**: with times Strava would take it for a ride somebody has done. On phones the browser's share sheet gets it. Units are those chosen at /routes.
**Code** `src/features/trail/`: `index.ts` recording, the mark, the words on the map; `rides.ts` what is kept; `view.ts` "Your rides" (`map.other`: a view of the big map without scooters and places, `map.look` brings a line into view); `way.ts` the line and how it is cleaned; `style.css`. `src/core/line.ts` heights, climb, GPX, handing over a file: shared with the route page. Others see `ctx.trail`.

## Rules
- A point every 4 m, on the scooter and on foot, not in a taxi. More than 45 m at once is a trip over the map or out of a taxi: what has been ridden is saved and the recording is off, with a word about it; with less than 100 m ridden it begins anew in the new place, so one may press L first and choose the place then.
- Kept in the browser's local storage, a ride a key (`ridearoundsf-ride-<when it began>`), until it is deleted or the browser's data is cleared; reloading, hard or not, keeps it. An hour of riding is about 30 kB, the browser has room for 5 MB; when it is full the view says so. While it runs it is put away every 400 m and when the page is left: a page that was closed finds that ride in the list, and the recording off. Never sent anywhere; the counters learn miles, climb and minutes.
- Under 100 m nothing is kept. `clean`: backing out of a corner goes, a U-turn stays; the shake of the bars is smoothed; a point about every 8 m; heights smoothed over 50 m, a climb counts from 2 m on, as at /routes.
- The name: "Nob Hill to Mission", "Around Presidio", "Marina to Sunset and back", within one neighborhood "Along Valencia St" or "18th St to Dolores St".

## Check
`node tools/trail/try.mjs` (`line ride file keep jump hints room pause phone upright`; `--code park --to 4000`, `--url` for the live page), several at once a second apart.
**Latest** (23 Dec): files within 3% of the length of the routes ridden and at most 7 m beside them; 0.005 ms a frame, 1.4 when it is put away.
**Missing** Renaming, joining two rides, pausing a recording. Not tried with an account at Strava.
