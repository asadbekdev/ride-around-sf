# Ride Around SF

[![Ride Around SF](public/card.jpg)](https://ridearoundsf.com)

**Ride an e-scooter around the real San Francisco, in your browser: [ridearoundsf.com](https://ridearoundsf.com)**

Every street is in it, all 1,190 miles, with 164,552 buildings and 349,177 trees, in the places where they really are. It is built from OpenStreetMap, the city's open data and laser surveys from the air. Most shops carry their real names, and the map finds any address, corner, shop or place.

Inspired by [bikearoundnyc.com](https://bikearoundnyc.com) by [@anmoltukrel](https://x.com/anmoltukrel); no code or models were taken from it. Made in 23.7 hours with Claude Opus 5.6 and 69 agents, most of which had one small job.

## Run it

    npm install
    npm run dev

That is all: the finished city is in `public/`. It needs a browser with WebGPU or WebGL 2.

    npx vite build         # finished game in dist/, any static host can serve it
    npm run check          # types
    npm run robot          # a robot rider that looks for places to get stuck, 2 to 4 minutes (needs Google Chrome)

Keys: W go, A D steer, S or Space brake and then back up, Shift kick, drag to look, M map, T phone (call a Waymo), Esc pause, G hold on to a cable car.

## Make your neighborhood right

You know your block better than any laser scan does.

- **No code:** [say what is wrong or missing](https://github.com/asadbekdev/ride-around-sf/issues/new?template=my-street.yml) on a street you know.
- **A little code:** one command turns any building in the city into a small file you can edit: `npm run building -- 37.75985,-122.42115 "Corner House"`. [How it works](docs/your-building.md).

[![Before and after](docs/your-building.jpg)](docs/your-building.md)

More in [CONTRIBUTING.md](CONTRIBUTING.md).

## How it is built

three.js (WebGPU, with WebGL 2 as fallback), TypeScript, Vite. No game engine.

| | |
|---|---|
| `src/core/` | the world, the ride, loading, keeping it smooth |
| `src/features/` | one folder for each thing in the city: houses, trees, cable cars, sounds, gas stations ... |
| `public/world/` | the city in 256 m tiles |
| `pipeline/` | Python: from open data to those tiles |
| `tools/` | pictures, measurements, the robot rider |
| `server/` | the small server that keeps the record of rides on ridearoundsf.com; the game runs without it |

Start with [docs/HOW.md](docs/HOW.md): the data format and the rules the agents worked by. Then there is one short page for each part in [docs/](docs).

## Use the city

`public/world/` holds streets with their real widths, building outlines with heights, kinds and years, ground, trees and street furniture. Reading a tile takes a few lines: see `unpack()` in [pipeline/common.py](pipeline/common.py) and [src/core/tile.ts](src/core/tile.ts). 0.0 is at 37.7700, -122.4376; x is east, z is south, in metres.

## Another city

Nobody has done it yet, so expect work. It should be possible wherever there is OpenStreetMap and a laser survey.

1. `pipeline/common.py`: the origin and how many tiles there are. `pipeline/fetch.py`: the box and where the data comes from. Streets and terrain come from sources for the whole world; building outlines, trees, parcels and building years come from San Francisco's own open data and need a counterpart in your city.
2. `python3 -m venv .venv && .venv/bin/pip install -r pipeline/requirements.txt`, `.venv/bin/python pipeline/fetch.py`, then `pipeline/x_heights.py` (see its head) and `pipeline/all.sh`.
3. What makes it San Francisco is separate: landmarks, bridges, cable cars, streetcars, the way the houses look, fog, names and stories, each in its own folder in `src/features/`. Leave them out and put your own in.

If you try it, open an issue. I would love to see it.

## Licences

Code: [MIT](LICENSE). City data: [ODbL](DATA-LICENSE.md), because it is made from OpenStreetMap (© OpenStreetMap contributors). Textures, models, sounds and fonts keep their own open licences, all listed in [public/credits.json](public/credits.json).

Not connected with any scooter company or with the City of San Francisco.
