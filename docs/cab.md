# Calling a car without a driver
One takes out the phone, calls a driverless taxi, gets in and rides along, as in the big open-world games. Waymo first, other firms later.

**What the player gets.** T takes out the phone, Waymo, where to (type it, one of three suggestions, or pick on the map), a look at the way, Request. The nearest empty car comes by the streets and stops at the kerb, hazards on, "SF" on its dome. E beside it: he walks to the rear door, it opens, he sits in the back and looks about. Space skips the way (fog, then the last few seconds of it), C looks from outside, E lets one out at the next good place. At the door he gets out and a line says where the place is. It works from the scooter too; that stays where it was.

**Code**
- `src/features/cab/index.ts` the player's side: `FIRMS`, the states (`comes waits boards asks drives alights goes`), walking to the door, the seat, getting out. `ctx.cab` for others: `state`, `inside`, `offer` (what E does), `line` (the way ahead, for the maps), `car`.
- `src/features/cab/app.ts` the app on the phone (docs/phone.md).
- `src/features/cars/fares.ts` the car's side, without three.js: where it may stop (`aim`), its way (`plan`: streets, lights, signs and left turns in seconds), its place at the kerb between parked cars (`serve`), `call`, `to`, `leap`, `over`, `here`, `dismiss`. It stays one of the cars of `traffic.ts` and keeps to all their rules; with nobody calling, traffic runs exactly as before (same numbers in `drive.mjs`).
- `src/core/eyes.ts` `seat`: the camera in the back of the car; `src/core/foot.ts` `follow`, `sit`, `rise`: the player is led, sits, stands up again.

**One more firm:** its body in `features/cars` (a kind, `CAB`-like numbers for door and eyes), a line in `FIRMS` with name, tile, kind, seat and door. The app, the calling and the ride are the same.

**Worth knowing**
- A goal has to be a street one can reach *and* leave again (`reach()`), or the car stands in a dead end for good.
- Whoever sits in a car that stands for 12 s after he wanted out gets out right there.
- What is wrong is said in the app, not over the picture: "No street there that a car can take", "The car knows no way there".
- Some ways are long because the streets are: from Twin Peaks more than ten minutes. That is what skipping is for.

**Test.** `node tools/cars/cab.mjs [calls]`: calls at ten places without a browser, how long one waits, how near the door is, whether it arrives, what it touches (`LEAP=1` skips every second ride, `ONLY=chinatown`, `SEED`, `ALL=1`). On 2026-12-23: 40 calls, always a car, 1 never came, half of the waits under 28 s, no car touched, 19 of 19 skips at the door.

**The mark.** The car carries the real lettering and logo of Waymo, and the app its tile, because the city is meant to be a true copy and these cars belong to its streets. Waymo and its logo are trademarks of Waymo LLC. The game has nothing to do with the firm. This is the exception to the rule in docs/HOW.md, by the owner's wish; it covers driverless taxis only. The body is a free model (credits), measured and rebuilt after photos that are not in the repository; number plates are invented.

**Missing.** One car at a time; nobody else is seen getting in or out; the seat belt; the car does not speak.
