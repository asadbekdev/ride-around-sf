# The city as it is today (checked 22 December 2026)
Streets come from OpenStreetMap of 2026-12-19. `pipeline/x_today.py` says what else is a street here; it is the place to add the next change. New edges always go to the END of the graph, old numbers stay.
## Right now in the game
- **Great Highway, Lincoln to Sloat = Sunset Dunes.** Closed to cars since March 2025, park since April 2025; the vote to bring the cars back failed on 3 Nov 2026 (sfstandard.com 2026/11/03, axios.com 2026/11/06). Asphalt with its old lane lines, no cars, one may ride and walk.
- **JFK Promenade**, MLK Drive, Middle Drive West, Conservatory Drives, Blue Heron Lake Drive, Music Concourse, Twin Peaks (Christmas Tree Point), Shelley Drive, Bernal Heights Blvd and West Pacific Avenue where the map says no motor vehicles: closed the same way, no parked cars, no signals for cars.
- **Slow streets** (Page, Lake, Sanchez, Shotwell, Cabrillo, Minnesota ...): local traffic only, so cars pass seldom.
- **Named alleys** that the map keeps as footways: Clarion Alley, Belden Place, Claude Lane, Leidesdorff, Commercial, Hotaling, Natoma beside the Transit Center and more (`ALLEYS`).
- **Market Street**, 10th to Steuart: no private cars; since 26 Aug 2025 robotaxis and black cars may (sf.gov, kqed.org/news/12065918). No parked cars there any more.
- **Transit Center** (2018) with its roof park, 427 m long, stands as a model of its own (`landmarks/transit.ts`); First and Fremont run under it. The bus ramp enters it on the bus deck, over Natoma Street (rule in `x_bridges.py`, nodes 12108 and 14212); a boom stops scooters there.
- Parked cars keep out of bus stops, off streetcar and cable car tracks.
- Already right: Chase Center and Bayfront Park, China Basin Park and Mission Rock (April 2024), Tunnel Tops, Battery Bluff, Crane Cove, Van Ness bus lanes, Central Subway, red lanes on Fremont and 4th, the wheel at Fisherman's Wharf (since Nov 2023), three cable car lines.
- Embarcadero Plaza has no fountain: Vaillancourt's was taken down from spring 2026; ground for the new park was broken on 14 Dec 2026, it opens late in 2027 (sfist.com 2026/12/14, sf.gov).
## Knowingly not
- Private cars still DRIVE on Market Street: `features/cars/traffic.ts` has no rule for it yet.
- Valencia, 15th to 23rd: since spring 2025 the bicycle lanes run at the kerb, parked cars outside them (sfmta.com/Valencia, sf.streetsblog.org 2025/06/12). Here the lane is still between cars and traffic; it needs x_ground, wheels, kerbs and s5 together.
- Cycle ways in parks (Panhandle, Golden Gate Bridge west side): as edges they would become roadway with kerbs, crossings and bridge decks. Not added.
- Bridgeview Way's last 100 m, Transbay Block 3 park (on hold, tjpa.org says 2029), park under the East Cut ramps, Piers 30-32 and 38-40: not built, not drawn.
- Peace Plaza was being rebuilt until 2026 (sfrecpark.org); no source says it is open again. Cliff House: closed since 2020, no source for a reopening.
- Broadway Tunnel: one bore shut since Aug 2026, for a time only (abc7news.com, axios.com 2026/08/17): both open here. Oak Street's bicycle lane and Twin Peaks Promenade are being built (sfmta.com/OakStreet, sfrecpark.org).
- Cesar Chavez Street: a new name is only planned (Oct 2026, ktvu.com, sfstandard.com 2026/10/22).
- The 140 story cards: read again, none is out of date.
