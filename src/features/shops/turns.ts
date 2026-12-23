/** What stands on the pavement in front of grocers is taken in one after the other in the evening, before their shutters come down: TURNS moments (0..1 as in clock.ts), and one more turn that never comes out, because a market stand is there instead. No three.js in here: the worker reads it too. */
export const TURNS = 31, NEVER = TURNS, turn = (k: number) => .02 + k * .029, /** The last turn that is over before a shutter comes down at `night`. */ before = (night: number) => Math.max(0, Math.min(TURNS - 1, Math.floor((night - .09) / .029)));
/** Numbers for each run of crates in what the worker gives back: turn, first and end of its corners in the joinery, in the letters, of its solids; middle x z (world), way out x z, half its length. */
export const RUN = 12;
