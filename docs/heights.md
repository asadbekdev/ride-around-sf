# Heights of the buildings

**Order of trust** (`height()` in `pipeline/s4_buildings.py`, the reason is kept as `src` in each building, the old height as `h0`): landmarks and special tables; new houses the city signed off after the flight; the laser survey of 2025 (eastern half) or 2023 (rest); the map's height or storeys for outlines drawn after the flight; the survey of 2010; a guess. A height stays as it was if the survey is within 1 m of it.
**Measured** 70 cm inside the walls, over the middle of the ground around it. A part is measured where no higher part stands on it. Small houses under trees, huts, and parts a tower leans over keep their old height.
**Grids** `raw/heights.npz` (108 MB) come from `pipeline/x_heights.py`, run once by hand with its own venv (see its head; 2 GB of downloads, squares kept in `raw/heights.part`, which can go afterwards). `fetch.py roll finished` gets the tax roll of 2025 and the permits of finished new buildings. The roll of 2023 stays: the houses' looks were dealt out by it.
**Numbers** stay. Podiums cut back by their towers keep theirs; the 187 new pieces stand at the end of the list.
**Kinds**: in the downtown polygon, houses over 14 m and 300 m2 or over 8 m and 800 m2, and parts of outlines over 800 m2, are old_office (before 1942) or tower. Elsewhere the same for blocks over 20 m and 500 m2 (318 of 330), unless older than 1947 and under six storeys and 24 m.

**Result**: 16,985 buildings change by 1 m or more, 2,591 by 4 m or more; 610 are gone from the ground (77 of them over 150 m2: old batteries, Sunnydale, Powell Street Station, which lies underground). Buildings over 60 m: 244 before, 236 now; several had a neighbour's height.
**Tag against survey**: 482 tagged houses differ by more than 4 m. In a sample of 40 the storeys side with the survey 13 times, with the tag 14 times, and cannot say 13 times. Most of those 14 have a roll that still tells of one or two floors under a high flat roof. So the survey wins, except for the cases above.

**Still wrong**
- About 266 spots (173,000 m2) where one outline holds a low podium and a tower and is drawn at full height: Gateway Center West (84 m over 11,354 m2), 101 California, CPMC Van Ness, St Mary's Cathedral, Marriott Marquis, 921 Howard, Parc 55, Dropbox. They need to be cut by the survey.
- 345 California: 850 m2 of the shaft stand at 85 m instead of 184 m (special table).
- Roofs without an outline: The Shipyard (Innes Ct, Friedell St, 37.7273,-122.3697), 2100 Mission, Willie L. Brown school, California College of the Arts, podiums of Embarcadero Center 1 to 4. A first search gives 537 candidates, many of them ships, cranes and decks.
- Finished by permit, no outline and not in the survey: 1212 Maryland St. Not found on the map: 1151 Fairfax Av, 142 West Point Rd, 140 Middle Point Rd, 1351 3rd St.
- Fo Guang Shan temple, 1750 Van Ness: the survey of 2023 shows bare ground, so it is gone. Not checked otherwise.
- South of 37.7045 no survey reaches: about 50 large houses keep the 7.5 m guess.

**For sites**: outlines the map calls under construction, which stand as houses here: 230 Folsom (numbers 168328, 54 m, and 168329, 27 m), 1501 Folsom (3249), 37.77826,-122.39821 (169331, only the 7.5 m guess), 37.74565,-122.38674 (169450), 37.79369,-122.44555 (167405), Westside Pump Station (167001), Headworks (167042).
