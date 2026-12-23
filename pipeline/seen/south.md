# How the southern half really looks: where it comes from

`south.json`: 985 buildings, format as in SEEN.md, made by `shots/seen/write.py`, checked by `shots/seen/check.py`.

## Sources
| Source | Entries | Licence |
|---|---|---|
| Survey forms (DPR 523A) of the San Francisco Planning Department, one PDF a lot with a photo and a description: `https://sfplanninggis.org/docs/DPRForms/<lot>.pdf` | 850 | public record of the City; the forms name no licence, so: for looking only, no picture is copied |
| KartaView street pictures, 2016 to 2021 | 88 | CC BY-SA 4.0 |
| Wikimedia Commons, 37 pictures (list at the end) | 51 | as written in each entry |

Footprints, heights and house years: the project's own city data (DataSF, OpenStreetMap). Nothing from Google, Apple or Bing. The forms also name owners; none of that was taken over.

## Where the entries are (by the longest front)
Mission Street 161, Valencia Street 128, 24th Street 107, 16th Street 56, Folsom Street 55, 18th Street 47, 20th Street 44, 3rd Street 44, Church Street 43, Haight Street 38, Howard Street 37, Harrison Street 37, Market Street 33, Castro Street 21, Geary Boulevard 21, South Park 20, Balboa Street 18, Dolores Street 16, Clement Street 16, Irving Street 8, 2nd Street 7, Cortland Avenue 6, 17th Street 5, 22nd Street 4, 9th Avenue 4, Guerrero Street 3, Bryant Street 2, Masonic Avenue 2, 14th Street 1, Judah Street 1

## How far to trust it
- `sure` .8 and more: seen clearly. .7 to .75: seen, but small, partly covered or an older picture. Under .65: behind trees or far away, use only for wall colour and floors.
- Most forms are from 2006 to 2009, some from 2001 to 2004. Shape, floors, bays and cornice last; **paint, awnings and shopfronts may have changed**. Entries from 2016 or later: 100.
- Wall material, bays, cornice and roof partly come from the words of the form and were looked at on its photo. Colours were judged by eye.
- `use` is missing where the picture does not tell; `year` is left out when the city only has the filler 1900. The words of a form beat the city's year.
- A raised garage or basement floor with its own door counts as a floor.

## Measured height is wrong here
These have clearly two or more floors on the picture, but the city's height is far too low. The floors in `south.json` are right; the building should be raised to about 3.4 m a floor (plus parapet).

| Place | Floors seen | Height in our data | |
|---|---|---|---|
| 37.752907, -122.410333 | 2 | 3.9 m | two-storey corner flats, clapboard |
| 37.758072, -122.418668 | 2 | 4.5 m | two-storey building over shops, stucco |
| 37.78164, -122.394534 | 2 | 4.6 m | two-storey building over shops, clapboard |
| 37.779007, -122.402506 | 2 | 4.6 m | two-storey building over garages, stucco |
| 37.762988, -122.419733 | 2 | 4.8 m | two-storey flats over shops, clapboard, two slanted bays |
| 37.777819, -122.403824 | 2 | 4.8 m | two-storey workshop building over garages, concrete |
| 37.775807, -122.412585 | 2 | 4.9 m | two-storey workshop building over shops, stucco |
| 37.777768, -122.40399 | 2 | 4.9 m | two-storey workshop building over garages, stucco |
| 37.764651, -122.423096 | 2 | 5.0 m | two-storey building over shops, clapboard |
| 37.777618, -122.407216 | 2 | 5.0 m | two-storey workshop building over shops, brick |
| 37.750169, -122.420781 | 2 | 5.0 m | two-storey building, stucco |
| 37.774286, -122.411406 | 2 | 5.0 m | two-storey building over shops, brick |
| 37.778738, -122.408868 | 2 | 5.0 m | two-storey workshop building, stucco |
| 37.780782, -122.403163 | 2 | 5.0 m | two-storey workshop building over garages, stucco |
| 37.777373, -122.410596 | 2 | 5.0 m | two-storey workshop building over garages, stucco |
| 37.781883, -122.398662 | 2 | 5.2 m | two-storey workshop building, stucco |
| 37.761993, -122.435013 (Castro Theatre) | a tall hall | 4.0 m | cinema front, about 4 floors high |

One-storey shops of 6 to 8 m are right: high shop floor and a false front above it. Churches, banks and halls with `levels` 1 are one high room.

## Thin or empty
There are no survey forms for Castro Street, upper Haight, Clement, Geary, Balboa, Irving, 9th Avenue, Cortland, Noe Valley's 24th Street and Potrero's 18th Street. There I only have what street pictures and Commons show, mostly corners.
- Potrero (18th Street east of the freeway): only three usable pictures, against the sun: 2 weak entries.
- Cortland: 6. 9th Avenue: 4. Judah: 1. Inner Sunset, Noe Valley west of Church and Balboa: corners only.
- 2nd Street: 7, the rest was built or changed after the survey.
- KartaView's stored heading is often wrong (about 0 on streets that run east to west). `going.py` works out the direction from the next pictures of the same drive; only with that do houses and pictures match.

## Commons pictures used
- https://commons.wikimedia.org/wiki/File:4-star_cinema_San_Francisco.jpg (CC BY-SA 4.0)
- https://commons.wikimedia.org/wiki/File:Alexandria_Theatre.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Balboa_Hollow,_San_Francisco,_CA_94118,_USA_-_panoramio_(1).jpg (CC BY 3.0)
- https://commons.wikimedia.org/wiki/File:Bridge_Theatre_(1).jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Castro_-_panoramio_-_Roman_SUZUKI.jpg (CC BY 3.0)
- https://commons.wikimedia.org/wiki/File:Castro_Street_-_panoramio.jpg (CC BY 3.0)
- https://commons.wikimedia.org/wiki/File:Citibank,_Castro_San_Francisco.JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Clement_Street,_San_Francisco.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Cliffs_Variety_(former_location_of_A_Different_Light)_(6016522797).jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:Coliseum_Theater.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Corner_of_Masonic_and_Haight_(15415374457).jpg (CC BY 2.0)
- https://commons.wikimedia.org/wiki/File:Corner_of_Masonic_and_Haight_3_(14981223653).jpg (CC BY 2.0)
- https://commons.wikimedia.org/wiki/File:Doelger_Building.JPG (CC BY-SA 4.0)
- https://commons.wikimedia.org/wiki/File:Haight-Ashbury,_San_Francisco_(TK2).JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Holy_Virgin_Cathedral_in_San_Francisco.jpg (CC BY-SA 4.0)
- https://commons.wikimedia.org/wiki/File:Internet_Archive_02.JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Irving_and_5th_Avenue_platform_construction,_January_2019.JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Low_Cost_Meat_and_Fish_Lower_Haight.jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:Our_Lady_of_Fatima_Russian_Byzantine_Catholic_Church_located_on_Geary_Street_in_San_Francisco,_California_LCCN2013630093.tif (Public domain)
- https://commons.wikimedia.org/wiki/File:Painted_house_in_The_Castro,_San_Francisco.JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:Reliable_Rexall_-_A_Compounding_Pharmacy_-_San_Francisco,_California_April_2011.jpg (CC BY 2.0)
- https://commons.wikimedia.org/wiki/File:Richard_P._Doolan_Residence_and_Storefronts,_557_Ashbury_St._&_1500_Haight_St.,_San_Francisco,_CA_3-4-2012_4-05-24_PM.JPG (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_(26523673879).jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_(27164177248).jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_(38243757616).jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_(38243768496).jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_-_Ebisu_01.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_-_shops_on_9th_Avenue_01.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:San_Francisco_Eureka_Valley_9_Twin_Peaks_Tavern.jpg (CC BY-SA 2.0)
- https://commons.wikimedia.org/wiki/File:Sunset_Branch_Library_(4504043356).jpg (CC BY 2.0)
- https://commons.wikimedia.org/wiki/File:The_Castro,_San_Francisco_(52771431774).jpg (CC BY 2.0)
- https://commons.wikimedia.org/wiki/File:The_Haight-Ashbury_neighborhood,_San_Francisco,_California_LCCN2013630065.tif (Public domain)
- https://commons.wikimedia.org/wiki/File:The_Haight-Ashbury_neighborhood,_San_Francisco,_California_LCCN2013630175.tif (Public domain)
- https://commons.wikimedia.org/wiki/File:The_Haight-Ashbury_neighborhood,_San_Francisco,_California_LCCN2013630185.tif (Public domain)
- https://commons.wikimedia.org/wiki/File:The_Red_Victorian_Hotel.jpg (CC BY-SA 3.0)
- https://commons.wikimedia.org/wiki/File:United_States_Post_Office_building_in_San_Francisco.jpg (CC BY-SA 4.0)
- https://commons.wikimedia.org/wiki/File:Walgreens_Drug_Store_-_San_Francisco,_California_April_2011.jpg (CC BY 2.0)
