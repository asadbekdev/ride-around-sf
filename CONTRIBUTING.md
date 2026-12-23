# Make your neighborhood right

You know your block better than any laser scan does. There is something to do for everybody, with or without code.

## Without code

- **Something is wrong or missing?** [Tell us here](https://github.com/asadbekdev/ride-around-sf/issues/new?template=my-street.yml). A corner and one sentence are enough, for example "Valencia and 20th: this house is blue". Please don't say where you live.
- **A shop closed, a house is new, a street changed?** Fix it on [OpenStreetMap](https://www.openstreetmap.org). It takes minutes, helps every map in the world, and comes into the game when the city is built again.

## With a little code

- **Your building:** one command turns any building into a small file with its real outline and height. Then you make it look right. [How it works](docs/your-building.md).
- **Something to start with:** the issues marked [good first issue](https://github.com/asadbekdev/ride-around-sf/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
- **Working with an AI agent?** Good, this game was built that way. Let it read [docs/HOW.md](docs/HOW.md) and the page of the part you change, and look at the result yourself before you send it.

## Another city

See [Another city](README.md#another-city) in the README, and [tell us](https://github.com/asadbekdev/ride-around-sf/issues/new?template=city.yml), so that people from there can find each other.

## Before you send a pull request

1. `npm run check` finds nothing.
2. You rode past it yourself with `npm run dev`.
3. One thing in one pull request, with a picture from before and one from after.

## What fits in

- **Your own work, or openly licensed** (CC0, CC BY, public domain, OFL, MIT). Not from Google Maps, Street View, Google Earth or Apple Maps: their terms don't allow it. Your own photos are the best source. Add what you used to `public/credits.json`.
- **No logos.** Real shop names are fine, in our own plain lettering: no logos, brand colours or brand lettering, and no names of single people. They come from OpenStreetMap and Overture Maps. The scooter has no name. One exception: the driverless taxis look as they do in the real city, name and logo included ([why](docs/cab.md)). Please add no others without asking in an issue first.
- **No real people**, no names of residents, nothing about who lives where.
- **With respect.** These are people's neighborhoods. Show what is there, plainly, as part of the city and never as a joke.

By sending something you agree that code is under the [MIT licence](LICENSE), city data under the [ODbL](DATA-LICENSE.md), and your own pictures, models and sounds under CC0, unless you say otherwise in the pull request.
