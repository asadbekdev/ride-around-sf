# How real houses look: the northern half

`north.json`: 683 entries for 678 houses, format as in SEEN.md. Everything lies 700 m or more from 37.7925,-122.4095.

## Pictures used

| Source | Entries | Date | Licence |
|---|---|---|---|
| Panoramax, instance pano.locus.sbs, 360 degree street drives | 505 | July 2026 | CC BY-SA 4.0 |
| KartaView, forward dashcam pictures | 164 | 2016 (130), 2017 (9), 2018 (17), 2021 (8) | CC BY-SA 4.0 |
| Wikimedia Commons, 8 pictures | 14 | 2022 (9 entries), 2008 (3), 2013, 2014 | 10 x CC BY-SA 4.0, 3 x CC BY-SA 3.0, 1 x CC0 |

Each entry has its own link (`src`), month (`seen`) and licence (`lic`). Footprints, heights and years come from the project's own data (DataSF, OpenStreetMap). No Google, Apple or Bing picture was looked at. The pictures were for looking only and must not become textures.

## How to read the entries

- `levels` counts every floor seen from the street, the garage or shop floor too. The city's own floor count often leaves that one out.
- `front` is the direction of the house's longest front on the street it was seen from. `year` is the city's date, not something seen.
- Colours were judged by eye, with evening yellow and blue shade taken off. They are good to a shade, not exact.
- `sure` covers both "is it this house" and "does it look so". 384 entries have 0.9 or more, 37 are below 0.75.
- KartaView and Commons entries can be ten years old and more: shop fronts, awnings and paint may have changed since. Walls, bays and windows rarely do.
- Five houses have two entries because two fronts were seen.

## Where the entries are

Broadway 93, Franklin 87, Leavenworth 81, Union 79, Hyde 51, Pierce 49, Lombard 45, Larkin 24, Fillmore 18, Polk 17, Post (Japantown and west of Polk) 17, Stockton 16, North Point 15, Steiner with the famous row on Alamo Square 14, Columbus 14, Filbert 13, Geary 12, Hayes 11, Beach 9, Chestnut 6, Jefferson 5, Green 4, and one each on Gough, Fulton and Van Ness.

## Thin or empty

- **Union Square and lower Nob Hill**: most of it is inside the 700 m that belong to the other agent. Outside it only Geary west of Jones and the west end of Post are covered. The few Powell and Sutter pictures were useless or too unsure.
- **Chestnut Street**: 6 houses. Three usable pictures, trees in front of most fronts.
- **Hayes Street between Gough and Laguna**: street trees hide nearly every front, only corners are noted.
- **Fisherman's Wharf**: corners and big blocks only. No open picture of the piers' own sheds was usable.
- **Union Street west of Gough, Sacramento, California, Clay, Webster**: corners at most.
- **Vallejo and Green in North Beach**: mostly inside the 700 m.
- Quiet side streets have no entries at all.

## Measured height and floors do not fit

3 to 4.5 m a floor: 538 entries. 2.5 to 3 or 4.5 to 5.5 m: 107. Outside that: 35, looked at again and left as seen. Reasons:

- Halls, churches and one-storey shops with high rooms: 341, 342, 152, 28232, 15041, 3342, 272, 7611, 23130, 66672, 66626, 35101, 17843, 6295, 8575, 7041.
- **The measured height is probably wrong**: 31509 (21 m, looks like 3 low floors), 23164 (8 m, new flats of 4 floors), 28412 (9 m, 4 floors), 9600 (7 m, 3 floors), 17085 (12 m, 5 floors), 29083 (7 m, 3 floors), 32001 (13 m, 2 floors), 31495 (12 m, 2 floors).
- Steep streets, where one side shows a floor more: 8014, 19423, 23170, 30783, 31835, 27816, 27825.
- Hotels and motels with low rooms: 5789, 125768, 6989, 6974.

The numbers are the footprint's place in the city data of this copy. Match by `at`, never by these numbers.

## Checks

- Every `at` lies inside exactly one footprint. No house has two entries for the same front. Every entry has source, month, licence and `sure`. All words are from SEEN.md's lists, all colours are valid.
- About 145 entries were drawn beside their picture with the noted colours: all of Pierce and Hyde Street, 48 at random, and the misfits above. On Pierce and Hyde the drawn outline slips by up to one house along the street, so houses were matched by their order in the row and by height, not by outline alone. A mistake of one house is still possible in long rows of narrow houses.
- One older entry that disagreed with a 2026 picture was taken out.
