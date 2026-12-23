# What looks wrong (the inspector's list)
How: `.venv/bin/python tools/looks.py list shots/looks/a.json shots/looks/a [seed]` picks a street in every neighbourhood and the famous places, at 9, 13, 16, 18.5 and 21 h, some looking up, sideways or back; `node tools/shot.mjs --views shots/looks/a.json`; `.venv/bin/python tools/looks.py sheet shots/looks/s_ 3 640 shots/looks/a/*.png` makes the sheets. Another seed gives other streets. World coordinates are x,z in metres.

## Fixed, most often seen first
| Place | Fault | Cause | Fix |
|---|---|---|---|
| everywhere, night | street and walls black between the lamps | lamps glowed but lit nothing | light of 47,720 lamps painted on the ground (`ground`), warm light back on the walls (`light`, `STREET`) |
| everywhere, day | asphalt and shade too dark and blue | | `KEY` 6.2 -> 6.8, `PALE` .3 -> .4, sky light 1.9 -> 2.25, lighter asphalt |
| quiet streets everywhere | a parade of 15 people on one pavement, the same figure twice | two thirds of the crowd ended up on the rider's street; Market Street above Castro counted as busy | quiet streets have 1 to 4 people (`QUIET`, share by density), no twin within 34 m |
| everywhere | the same grey hatchback, three alike in a row, too many taxis | shares of bodies and coats | flatter `SHARE`, more colours, no twins side by side |
| Twin Peaks, Bernal, Corona Heights, Mount Davidson, Marin Headlands, Yerba Buena | lawn green hills | one kind of grass | dry gold grass, coyote brush in the hollows and on north sides, near (`ground`, `trees/under.ts`) and far (`far`) |
| waterfront, SoMa, Bayview, Mission | lots and yards with hard patches of lawn | every yard was a garden | 3,160 ha of yards are asphalt, concrete or dry weeds; 56 ha of pavement far from kerbs are green verges |
| Hunters Point, Diamond Heights, Anza Vista, Forest Hill | steep banks behind the pavement as bright lawn | yards and grass of no park drawn as lawn | dry grass and bushes where it is steep (`bank` in ground/shader.ts, `banks` in x_ground.py) |
| Japantown, Fort Mason, Tenderloin, 6 more | blank side and back walls 15 to 40 m high | party walls and backs without windows | windows on party walls that stand free, rows of small ones on backs |
| Presidio, Fort Mason | wooden Victorians and blank barracks | kinds 0-3 by year only | army houses: white stucco or brick, red hipped roofs, windows all round |
| Fort Point | mint-green apartment house | stock building | own model: brick, three tiers of gun openings, light tower |
| 3270,-2508 (37.7912,-122.4015) | two giant poles on a roof | tower tops of 345 California as sheds of 212 m, tower at 84 m | sheds over 16 m are towers; right height |
| 333 Bush, One Sansome, 22 more | wooden shed 100 m up on a tower | same | same |
| Hilton, O'Farrell Street | tower without windows | name matched the rule for bridge towers | rule narrowed |
| Fisherman's Wharf 2410,-4330 | tree through a pier shed | trees of the map inside buildings | no tree inside a building of its own tile; 54 over a tile's edge are left |
| Union Square 2650,-1990 | black asphalt triangles, brick and wooden boxes | garage under the square counts as car park; pavilions as shop and shed | stone paving, pale pavilions |
| Music Concourse and other squares over garages | the same | the same | the same |
| Haight, Mint Hill, Grant Avenue | the same mural twice on one wall | one picture for the whole district | neighbours take different ones (`shops/front.ts`) |
| Twin Peaks, coyote brush | square, black, all one height | picture cut at the top of its cell | mounds, lighter |
| Bayview, new houses | black boards at the corners of plain walls | dark trim | trim of the wall's own colour |

Lettering: 14 car bodies front and back, the whole list of shop names, shelter posters and trucks: no real brand found.

## Still wrong, worst first
| Place | Fault | Cause |
|---|---|---|
| all over | edges of lawns, beds and lots are hard lines, some in steps of 4 m | class per cell in the tiles |
| Yerba Buena 6464,-4742 | a house stands over the road, parked cars drive into it | footprint in the city data (todo) |
| Lincoln Boulevard at Hoffman Street -3237,-4033 | a wall panel and a spike in the air | sliver of an underpass (todo) |
| cars at night | cars and people under a lamp stay dark, only the ground is lit | no real lamps |
| new flats in Mission Bay, Bayview, Visitacion Valley | long plain side walls, few windows | walls to the neighbour plot are party walls in the data |
| tar cracks, low sun ahead | glint as broad pale lines | gloss of tar |
| fog, low sun | parapet caps of old blocks shine brighter than the sky | pale trim |
