# Your building in ten minutes

![Left: the stock building. Right: the same place after the command, ready to be made right.](your-building.jpg)

You need [Node.js](https://nodejs.org) 22 or newer.

    git clone --depth 1 https://github.com/asadbekdev/ride-around-sf
    cd ride-around-sf
    npm install

**1. Find the place.** On [openstreetmap.org](https://www.openstreetmap.org) right-click the middle of the roof and pick "Show address": the numbers are latitude and longitude.

**2. Make the file.**

    npm run building -- 37.75985,-122.42115 "Corner House"

This writes `src/features/landmarks/cornerhouse.ts` with the real outline and height from the city data, takes the stock building away, and prints an address that puts you in front of it.

**3. Look at it.** `npm run dev`, then open the printed address.

**4. Make it right.** The file is about 30 lines. At the top are the colours, the number of floors, and which walls have windows. Then:

| you want | use |
|---|---|
| windows | `s.facade(...)`: how many across and up, how large, how deep they sit |
| bays, steps, chimneys, garage doors | `s.box(x, y, z, width, height, depth)`: x and z are the middle, y is the underside |
| a pole, a rail, a cornice | `s.rod(from, to, radius)`, `s.bar(from, to, width, depth)` |
| something round | `s.lathe([[radius, height], ...], sides)` |
| an arch | `s.arch(...)` with `s.pane(...)` behind it |
| another colour or surface | `s.paint({ c: 0xd8cfc0, s: BRICK, rough: .9 })` before you draw. Surfaces: `PLAIN ASHLAR BRICK GRID LEAF TILE LAMP` and more in `kit.ts` |
| light at night | `glow` in a paint, 0 to 1 |

Metres everywhere. x is to the right, y is up, z comes towards you when you stand in front. `kit.ts` explains every function. Good ones to copy from: `sentinel.ts` (copper bays), `ladies.ts` (painted houses), `mission.ts` (plaster), `phelan.ts` (offices).

Leave small things out when `s.lod` is 1 or 2: that is how it is drawn from far away.

**5. Send it.** `npm run check`, a picture from before and one from after, and a pull request. What fits in is in [CONTRIBUTING.md](../CONTRIBUTING.md).

Changed your mind? `git checkout src/features/landmarks` and delete the new file.
