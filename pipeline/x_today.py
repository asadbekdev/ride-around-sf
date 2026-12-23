"""The city as it is used today, where the map says it in words that the street stage does not read. No stage of its own: s1_read.osm() passes its ways through mend(). See docs/today.md.
closed   streets without cars (`pedestrian` in the map, which means a square everywhere else): Sunset Dunes, John F. Kennedy Promenade, Twin Peaks east ... One rides and walks there; no traffic, no parked cars.
alley    named lanes that the map calls `service`: Belden Place, Clarion Alley ...
Both are put at the END of the list and never split a street that was there before, so that the numbers of all other edges and nodes stay the same: seeds, tags, camps and paint hang on them."""
import collections
import numpy as np
CLOSED, ALLEY = 'closed', 'alley'
OPEN = {'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street', 'busway', 'motorway', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link', 'residential_link'}      # the keys of s2_streets.DRIVE that carry cars
# name: half its width, metres (by eye, from the lanes and the `width` the map gives)
ROADS = {'Sunset Dunes': 4.4, 'John F. Kennedy Promenade': 6.6, 'John F. Kennedy Drive': 3.2, 'Martin Luther King Junior Drive': 4.6, 'Middle Drive West': 3.9, 'Overlook Drive': 3.5, 'John F Shelley Drive': 3.9, 'Twin Peaks Boulevard': 4.2, 'Bernal Heights Boulevard': 4., 'Bernice Rodgers Way': 4., 'Blue Heron Lake Drive': 3.5,
         'Music Concourse Drive': 3.5, 'Hagiwara Tea Garden Drive': 3.5, '8th Avenue': 5., 'Dahlia Circle': 3., 'Conservatory Drive East': 3.3, 'Conservatory Drive West': 3.6, 'Nancy Pelosi Drive': 4., 'Octavia Street': 2.6}
LINKS = {1435156246: 2.2, 1382705250: 2.2, 396957153: 3., 1055791378: 2.6}      # short joins: Sunset Dunes to Lincoln Way and Sloat Boulevard, the Promenade to Kezar Drive
ALLEYS = {'Clarion Alley', 'Belden Place', 'Claude Lane', 'Leidesdorff Street', 'Commercial Street', 'Hotaling Place', 'Gold Street', 'Balance Street', 'Merchant Street', 'Spring Street', 'Halleck Street', 'Harlan Place', 'Hardie Place', 'Quincy Street', 'Ross Alley', 'Spofford Street', 'Jack Kerouac Alley', 'Clarence Place', 'Natoma Street'}
STAIRS = {48211231}      # Commercial Street under the Embarcadero Center: stairs stand in the middle of it

def kind(id, pts, t):
    """closed, alley or nothing, and half the width where it is known."""
    h, n = t.get('highway'), t.get('name'); x, z = pts[0]
    if t.get('area') == 'yes' or not h or h in OPEN or id in STAIRS: return None
    if id in LINKS: return CLOSED, LINKS[id]
    if n in ROADS and -6700 < x < 2500 and -1800 < z < 6500 and h in ('pedestrian', 'cycleway', 'service', 'construction') and not (n in ('John F. Kennedy Drive', 'Octavia Street', '8th Avenue') and h != 'pedestrian'): return CLOSED, min(ROADS[n], 3.2 if t.get('lanes') == '1' else 99)
    if n in ALLEYS and 1000 < x < 4700 and -3900 < z < 1000 and h in ('service', 'pedestrian') and t.get('access') != 'private': return ALLEY, 2.3
    return None

def mend(ways):
    """Pure: takes the ways of the map, gives a new list; tags that change are copies."""
    use = collections.Counter(); stay, late = [], []
    for w in ways:
        id, ids, pts, t = w; k = kind(id, pts, t)
        if k is None:
            # no car may enter, and no bus either: West Pacific Avenue, Cowles Street
            if t.get('highway') in OPEN and t.get('motor_vehicle') == 'no' and not (t.get('bus') or t.get('psv') or t.get('access') == 'no') and t['highway'] in ('residential', 'unclassified'): t = {**t, 'highway': CLOSED, 'lane_markings': 'no'}; w = id, ids, pts, t
            stay.append(w); drive = t.get('highway') in OPEN or t.get('highway') == CLOSED
            if drive and t.get('area') != 'yes':
                for i in ids: use[i] += 1
                use[ids[0]] += 1; use[ids[-1]] += 1
        else:
            what, half = k; t = {a: b for a, b in t.items() if not a.startswith(('cycleway', 'oneway', 'turn'))}; t.update({'highway': what, 'lane_markings': 'no', 'half': str(half)}); t.pop('construction', None)
            if t.get('bicycle') == 'no': t['bicycle'] = 'yes'; t['wheels'] = 'no'      # the half of Sunset Dunes for those on foot: open to us, but no stream of bicycles
            if t.get('name') == 'Sunset Dunes': t['lanes'] = '2'; t['oneway'] = 'yes'; t['lane_markings'] = 'yes'      # the two halves of the former Great Highway, still with their lines; wheels keep to the right half
            if id in LINKS: t['name'] = t.get('name') or 'Sunset Dunes'
            late.append((id, ids, pts, t))
    out = []
    for id, ids, pts, t in late:
        ids = list(ids)
        for k, i in enumerate(ids):
            if use[i] == 1: ids[k] = -(id * 1000 + k)      # it would cut an old street in two: it ends there without a joint
        out.append((id, ids, pts, t))
    return stay + out
