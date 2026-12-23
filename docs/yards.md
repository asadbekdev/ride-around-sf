# Back gardens
What one sees from every hill and in the opening flight: behind the rows of houses lie small gardens, each its own, with a fence round it.
- `pipeline/x_yards.py` (3 to 10 min for the city, seconds for `--try i,j`) reads the city's lot lines, the tiles and the laser survey, and writes `public/yards/yards.bin`; it changes no tile. Fences stand along lot lines behind the front of the house, and along a side street where the house is more than 3.2 m away; towards parks and hillsides too. A garden is the open ground behind the house, with the place of the house's back wall. Trees are the crowns of the survey on yard ground (a share of the laser's pulses came back more than once: leaves, not roofs), none where the tile has a tree already. Lots of 55 to 2,600 m² with a dwelling on them; not those of our own models (`taken.json`).
- `src/core/yards.ts` reads it (in the finished build every tile carries its own gardens, `tools/squeeze.mjs`) and says what each garden is: lawn, dry grass, earth, gravel, concrete, patio or deck, beds. Everything follows from the seed `look`, so ground and fences agree.
- `src/features/yards/`: `build.ts` draws fences (boards, slats, lattice, painted, stucco walls), hedges, decks with stairs and rails, tables, parasols, sheds, raised beds, trampolines, hot tubs, bushes; `material.ts` is the one material for all. Hedges (`hedge`: a rounded cross-section drawn along the ground, uneven, ends closed) and bushes (`bush`: a few heads grown into one) wear leaves painted once at the start (`foliage`: some 3,200 on a tile that repeats, 30 ms on a Mac, half as large on phones), taken twice at two sizes so that nobody finds the repeat. Along streets and in front gardens a second skin (`TUFT`, `TWIG`) a few centimetres out shows only the topmost leaves and so breaks the outline; where single leaves cannot be told apart it is empty. Near tiles have posts, rails, steps down the hill; far tiles long pieces. Phones draw them within 330 m (`REACH` in `index.ts`).
- The ground of the gardens: one record `PLOT` for each garden with its beds, one for its paving, in 4 m cells; a tile has room for 11,264 records of all kinds, the fullest one uses nearly all. They are made in `features/ground/build.ts` and drawn in `shader.ts`. The trees: `features/trees/build.ts` puts them behind those of the tile.
Run it again after a rebuild of the city, `x_parks.py` or `x_heights.py`.

## To tune
What gardens are made of, how many have decks: `plots()` in `core/yards.ts`. Colours of wood, walls, leaves: the tables at the top of `build.ts`. How many bushes: `row()`.

## Missing
- One can walk and ride through a fence. Front gardens have none.
- Kinds of trees are guessed from height and width.
- Fences are the lot lines, not surveyed: some gardens are joined in truth.
