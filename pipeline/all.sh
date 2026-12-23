#!/bin/zsh
# Everything from the downloads to public/. Delete raw/stage/<name>.pkl to redo a stage and all that follow it.
# heights: dem_raw dem | streets: land parcels graph road decks | covers ground | buildings | things
setopt no_bg_nice; set -e; cd "$(dirname "$0")"; P=(../.venv/bin/python -W ignore); mkdir -p ../shots/tags      # x_tags.py puts its sheets there
$P s6_pack.py                                  # runs the missing stages s1..s5, then writes public/world
$P x_seen.py                                   # how real buildings look, from the notes in pipeline/seen
(cd .. && node pipeline/x_drives.mjs)          # garages' drives -> raw/drives.bin: the next `things` parks no car in front of them
(cd .. && node pipeline/x_far_tones.mjs)       # colours of the far boxes, from the real house builders
$P x_fuel.py                                   # the gas stations: their ways in lower the kerbs that x_ground makes
$P x_bridges.py                                # the decks; takes away land that stands above one, so before all that reads the tiles
$P x_ground.py & (cd .. && node tools/journey/scooters.mjs) & wait
$P x_docks.py                                  # marinas: docks, berths and the boats in them
$P x_freeway.py                                # lanes and lamps of the freeways
$P x_parks.py                                  # the city's parks: the trees as the laser survey saw them, lawns instead of woods
$P x_spots.py                                  # single places: squares that are paved, floats that are no land, a flat pier, banks along the parks
$P x_yards.py                                  # back gardens: fences, trees, what each garden is; needs raw/heights.npz
$P x_furniture.py                              # poles, wires, meters, and the lamps of the parks (x_lamps.py): beside the trees
/bin/rm -f ../raw/far/tiles.npz ../raw/far/sdf.npz; $P x_far.py heights map shore things
$P x_valencia.py                               # Valencia Street, 15th to 23rd: bicycle lane at the kerb, parked cars outside it (paint, cars, the street's middle line)
$P x_guide.py                                  # where the painted bicycle lanes are, for the way along a drawn route
# What stands and lies in the streets, each on top of the one before: the real shops, the building sites; then the tags (they say which shops are shut); camps and market look at the fronts; life looks at all of them.
# Not here, because they run once and by hand: x_heights.py (laser surveys, raw/heights.npz, before s4) and x_downtown.py (looks of single buildings, finds them by place). x_today.py is part of s1.
$P x_shops.py; $P x_sites.py --kept
$P x_firms.py                                  # companies, buildings and other places by name for the search, which shops.bin and search.bin do not have
(cd .. && node tools/night/lamps.mjs)         # the light of lamps and shop fronts at night
$P x_wear.py & $P x_tags.py & wait; $P x_camps.py; $P x_market.py; $P x_life.py
$P x_lots.py                                   # car parks: painted bays and cars, clear of everything above
