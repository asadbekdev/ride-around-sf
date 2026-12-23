# The scooter, the rider, the parked scooters
**Code** `src/features/rider/`: `index.ts` events, eyes, vibration, when it shows; `scooter.ts` the model and its moving parts; `screen.ts` the live display (half as fine on phones: it goes to the card about five times a second); `body.ts` the rider (two-bone arms and legs, finger poses, kick, torso under the eyes); `parked.ts` the 1,775 parked ones and those the player left behind; `afoot.ts` the scooter while the player walks (stand, in reach, getting on, solids); `mark.ts` blink and ring of light of the one in reach; `lamp.ts` night beam, front and tail light; `stuff.ts` loading, materials, bones, `onlyShadow`.
**Files** `public/rider/` (4.2 MB): `scooter.bin` (meshes ride, near, mid, shade), `rider.bin` (arms, jacket, jeans, shoes, head, shade; joints and hand poses in its meta), three WebPs each for scooter and clothes.
**Make them again** (Blender 5.2, no window, CPU only for the meshes)
- `Blender -b --python tools/rider/scooter.py -- bake 2048 mesh` meshes only (under a minute); without `mesh` it also bakes the textures with Cycles (minutes, needs a free GPU), then `.venv/bin/python tools/rider/finish.py scoot`.
- `Blender -b --python tools/rider/rider.py` fits gloves, clothes and head and writes `rider.bin` (1 to 2 min). It also unpacks the pictures of the models into `shots/rider/tmp/`, from which `finish.py clothes` makes the recoloured WebPs.
- `.venv/bin/python tools/rider/view.py go,face,side [brake=1] [gas=1]` draws the packed files without a browser.
- `node tools/rider/afoot.mjs list.json --sheet out.jpg` takes series of pictures of getting off and on, with a clock that stands still between pictures; `beside('fell'|'lean'|'row'|'alone', n)` puts the walker next to a parked scooter. The head of the file explains the list.
## On foot (docs/walk.md)
- `Afoot.mode`: `RIDES`, `OFF` (getting off, standing), `ON` (getting on). `frame()` decides who has the scooter, `shape()` turns the riding pose into the one to be seen; all of it hangs on `foot.mix`, `foot.scooter` and the event `foot` {on: false, x, z}. A `foot` event without x is a trip by map.
- Rest: lean, bar and stand are those of the parked ones (`ASKEW`, `OUT`, `LEG` in `scooter.ts`), so the own one can become a parked one unseen. The stand's length and the lean follow the ground across the slope (`rest()`).
- Hands let go until `mix` .3 (from the eyes .5); then features/people draws the player.
- Display and lamps go dark after `DARK` = 20 s; from then on, and `FAR` = 20 m away, it is drawn with the parked ones.
- `foot.near`: the nearest within `REACH` = 1.8 m, of two about as near the one looked at. x, z: where it stands; yaw: of 16 ways the one with most room, with a bonus for the street, for the way it stands and the way one looks (`seek`, `look`); one way is measured again every frame.
- Solid: 24 round things in `world.moving` for wheels, middle and bars of those within 6 m. What overlaps the player shrinks, so nobody is trapped. Kind `thing`: cars stop for one left in the lane and drive round it.
- Taken ones are remembered by place (`Parked.taken`), left ones in `Parked.left` (at most 24), until the page closes.
- Ring: `glow` in `mark.ts`, by day and by night. Not shown for the own one until one has been away from it.
## Tuning
- Framing: `eyes()` in `index.ts` (height, how far behind the bar, on hills, on tall screens, looking down).
- Hands on the grips: `pose_hand` in `rider.py`; colours of cloth and leather: `finish.py` (`CLOTH` and the `tint` calls); sleeve seam: `SEAM`.
- Kick: `phase` in `body.ts`; `body.steps` counts the pushes (for a sound). Buzz and jolt: `frame()` in `index.ts`.
- Parked: `FINE`, `SHADE`, `FAR`, `NF`, `NM`, `NS` in `parked.ts`: distances and most instances of each kind.
- Shadows: only the coarse `shade` meshes cast, and only in the two nearest shadow squares.
- A camera nearer than .85 m to the head sees it dissolve, and the body slides under the eyes: the way down from the air ends in the hands without a cut.
## Events
Hears `scooter` {x,z} (picked on the map: gone there, the old one stays where it was), `park` {x,z,yaw} (stands there until the camera has landed, for good if another one was picked), `journey`, `foot`. Sends `stand` {x,z,down}: the kickstand touches the ground, or folds away. If `ctx.goal` {x,z} is set, the arrow on the display points there, else north.
## Missing
- No bell ring, no hand signal. The push when getting on is only seen: it does not move the scooter.
- The stand of a parked one is always the same length: on steep cross slopes it ends a finger above or in the ground.
- The helmet's side straps and the back of the neck are simple: fine from two metres, not from half a metre.
