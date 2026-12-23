# The phone
T takes it out and puts it away (a button on touch screens). A black iPhone 18 Pro, drawn to scale after Apple's published measurements, 71.9 by 150 mm: `style.css` in CSS at 3.31 pixels a millimetre, `features/people/iphone.ts` as the thing in the player's right hand. No logo of the maker on it. iPhone is a trademark of Apple Inc.; the game has nothing to do with the firm.

**Rule of the owner for everything on the screen:** very minimal and clean, never half of the picture covered. So the phone stands small at the lower right, the map is a small round one at the upper left, and there are no cards or boxes besides. During a ride only the upper edge of the phone looks out of the pocket, with a name and the minutes.

**Code** `src/features/phone/`
- `index.ts` `Phone`: home screen, apps, keys (arrows, Enter, Backspace; the mouse is free while it is up), `badge()` what the edge says, `buzz()`. Walking and riding go on meanwhile.
- An app is `{ id, name, icon, open(page) | run(), close(), frame(dt), back() }`; `phone.add(app, first)`. What can be tapped carries `data-go`. Now: Waymo, Zoox, Robotaxi (docs/cab.md), Map, Camera.
- `mini.ts` the small map inside an app: `fit(points)`, `dots`, `line`.
- `public/phone/wall.webp`, `night.webp` the wallpaper by day and by night: pictures of the game itself.
- `people/player.ts` `hold()`: the right arm brings it up before the chest, the head looks down at it (`tel` 0..1). `sound/phone.ts`: its sounds, all made here, none of Apple's.

**Low screens** (under 500 px): its lower end stays below the edge of the picture, so it keeps its proportions.
Classes on `.j`: `phone` while it is up, `phone-peek` while its edge looks out.
