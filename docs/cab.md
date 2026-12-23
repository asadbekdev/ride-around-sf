# Calling a car without a driver
One takes out the phone, calls a driverless taxi, gets in and rides along, as in the big open-world games. Three firms, one app each: Waymo, Zoox, and Tesla's Cybercab ("Robotaxi").

**What the player gets.** T takes out the phone, then the app of a firm, where to (type it, one of three suggestions, or pick on the map), a look at the way, Request. The nearest empty car comes by the streets and stops at the kerb, hazards on; the Waymo shows "SF" on its dome. E beside it: he walks to the door, clear of its swing, it opens (he pulls the Waymo's rear one by its handle, the two leaves of the Zoox slide apart, the Cybercab's goes up like a wing), and he climbs in as people do: hand on the frame, one foot in, hips down, the other foot after. He is seen in his seat from outside and in films; who looks down sees the own lap. Space skips the way (fog, then the last few seconds of it), C looks from outside, E lets one out at the next good place. At the door he gets out and a line says where the place is. It works from the scooter too; that stays where it was.

**Code**
- `src/features/cab/index.ts` the player's side: `FIRMS`, the states (`comes waits boards asks drives alights goes`), walking to the door, the seat, getting out. `ctx.cab` for others: `state`, `inside`, `offer` (what E does), `line` (the way ahead, for the maps), `car`.
- `src/features/cab/app.ts` the app on the phone (docs/phone.md).
- `src/features/cars/fares.ts` the car's side, without three.js: where it may stop (`aim`), its way (`plan`: streets, lights, signs and left turns in seconds), its place at the kerb between parked cars (`serve`), `call`, `to`, `leap`, `over`, `here`, `dismiss`. It stays one of the cars of `traffic.ts` and keeps to all their rules; with nobody calling, traffic runs exactly as before (same numbers in `drive.mjs`).
- `src/features/people/getin.ts` `Getin`: getting in and out, for any car: key poses of a `berth` (below), knees and elbows bent so that feet and palms stay where they belong. It is stepped by the cab, drawn by `people/player.ts` and seen through by `core/eyes.ts`.
- `src/core/eyes.ts` `seat`: the camera in the car, bound to the head of that body; from behind while somebody plays in the third person; `src/core/foot.ts` `follow`, `body`, `sit`, `rise`: the player is led, climbs, sits, stands up again.

**In and out.** `cars/cabs/*.json` `berth`: `in` and `out`, each `secs` long and lists of key moments [second, x, y, z, ..] in the car's axes turned to look ahead (x to the right, z backwards) for `hips`, `chest`, `head`, both feet and both hands. `open`: when he pulls the door himself; `hold` [second, openness]: he waits there until the door is that far open. The rest of the file: `solid` round things along the open door [x, y, z, radius], which turn with it (`doorAt` in `kinds.ts`) and are in `ctx.world.moving` while it is open, so player, walkers and scooter stop at it; `rim` points along its edge: it does not shut while somebody getting out stands within .32 m of the way they sweep (after 20 s it does); `back`, `round` which way he may step out and round a wing. On a hill the places on the street move so that hips and head meet the door as in the flat (`Getin.lean`). If something stands before the door he squeezes past; if there is no room to get out for 4 s he simply stands beside the car. Whoever takes him away meanwhile (map trip, rescue, car lost) ends it all in the next step.

**One more firm:** its body in `features/cars` (a kind, and a file in `cars/cabs/` with door, eyes and berth, read through `cabin(kind)`), a line in `FIRMS` with name, tile, words and kind. The app, the calling and the ride are the same.

**Worth knowing**
- A goal has to be a street one can reach *and* leave again (`reach()`), or the car stands in a dead end for good.
- Whoever sits in a car that stands for 12 s after he wanted out gets out right there.
- What is wrong is said in the app, not over the picture: "No street there that a car can take", "The car knows no way there".
- Some ways are long because the streets are: from Twin Peaks more than ten minutes. That is what skipping is for.

**Test.** `node tools/cars/cab.mjs [calls]`: calls at ten places without a browser, how long one waits, how near the door is, whether it arrives, what it touches (`FIRM=zoox` or `cyber`, `LEAP=1` skips every second ride, `ONLY=chinatown`, `SEED`, `ALL=1`). On 2026-12-23: 40 calls, always a car, 1 never came, half of the waits under 28 s, no car touched, 19 of 19 skips at the door.

The random numbers of that test also depend on how many files are loaded: to compare two versions, seed once more after `createServer`, or the same code seems to drive differently.
- `node tools/people/getin.mjs` how deep he gets into car and door while he climbs in and out, without a browser, in seconds (`STREET`, `PITCH`, `ROLL`); `getin_fit.mjs` nudges the key poses until he misses them.
- `node tools/people/seat.mjs out --car waymo --views side,front,eyes` strips of pictures; `node tools/people/seat_cases.mjs` everything that can go wrong meanwhile, how fast the camera moves and turns, what it costs.

**The marks.** The cars carry the real lettering and logos of Waymo, Zoox and Tesla's Cybercab, and the apps their tiles, because the city is meant to be a true copy and these cars belong to its streets. Waymo and its logo are trademarks of Waymo LLC, Zoox of Zoox, Inc., Tesla, Cybercab and Robotaxi of Tesla, Inc. The game has nothing to do with these firms. This is the exception to the rule in docs/HOW.md; it covers driverless taxis only. The Waymo is a free model (credits), measured and rebuilt after photos; the other two are built from nothing (`tools/cars/zoox.py`, `cybercab.py`), measured from openly licensed photos that are not in the repository. Number plates and fleet numbers are invented.

**How common they are** (`robot()` in `kinds.ts`). Of the driverless cars about 14 in 100 are Zoox in the part of the city it serves (roughly east of Masonic Avenue and north of Cesar Chavez Street), 5 in 100 are Cybercabs, the rest are Waymos. In 2026 Tesla only tests the Cybercab in San Francisco and takes no riders there; in the game one can call it all the same.

**Missing.** One car at a time; nobody else is seen getting in or out; the leaves of the Zoox are not solid (they lie against its side); the seat belt; the car does not speak.
