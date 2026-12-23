# Settings: a page of the pause, as the big games have it
Organized like the big games, only what really does something, beautiful, few parts. Four pages (Graphics, Sound, Controls, Game), one column of rows, the marked one on paper, one line below that says what it does as it is set now, and the city beside it, changing at once.
**Code** `src/core/settings.ts` the values: `settings.x` to read, `put(x, value)` to change, `USUAL` what they are when nobody touched them, `metric()`. `src/features/journey/settings.ts` the page (`Board`), `settings.css`, `caps.ts` the keys.
**A new one:** a line in `USUAL`, a row in `Board`'s list (`of` = values with names, `span` = a slider, `tell` = the line below, `off` = why it cannot be set now, `desk` = only with a keyboard), and whoever it concerns reads `settings.x` or hears `set` (its name). No row for what does nothing.
**Kept** in localStorage `ridearoundsf-settings`, only what differs from `USUAL`, so that a better usual value reaches everybody who never chose. `units` lies in `routes-units`, which /routes reads too; volume and quality also in the old `ridearoundsf`, for `early.js`.
**What does what**
- Quality: the governor, see quality.md. A page that began on low cannot grow: the line then has a button that opens it again. Resolution counts only with a quality picked by hand (`governor.again()`). Shadows, people, traffic lie over the tiers: `suit()` in `core/tiers.ts` works them out of `BARE`, the untouched numbers. Many people and heavy traffic cost what they cost; Auto then takes fewer pixels.
- Field of view: 68 is what the arms on the handlebar are made for, 50 to 96 were looked at. The long lens of the flight is `zoom` and stays.
- City, You: two gains in `sound/mix.ts` (`share()`). While the sound page is open the street sounds on (`aloud`), and You rings the bell once.
- Keys: `settings.keys` = pressed code -> the code the game knows. **Always ask `ctx.input.code(e)` or `ctx.input.press()`, never `e.code`**, and write a key's name with `cap('W')`. A key that already had work changes places. Esc, Enter, Tab and the arrows cannot be given away; P pauses unless it was given other work, Esc always.
- Day and night "Go by" goes on from the hour it is. The time of day itself stays in the pause: pulled there, the hour stands still.
- Map and speed "Hidden" (`.j.bare`) leaves notes and, on phones, the buttons.
**On the page** Q E pages, arrows rows and values, Enter turns or asks for a key, R puts the page back and then offers Undo, Esc back. Mouse and finger do the same. These keys are the board's own, whatever they do outside.
**Counted** when one leaves the page, once for each change: `setting:<name>_<value>` (docs/count.md).
**Test** `node tools/settings/try.mjs [graphics sound controls game kept phone upright lean small]`, each about a minute, several at a time in separate shells; every row is checked by what it does, not by what it says. Pictures in `shots/settings/`.
**Missing** a gamepad, bigger text, colours for the colour-blind (nothing in the game is told by colour alone).
