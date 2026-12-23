/** What the worker hands to the page, and numbers both of them need. No three.js in here. */
/** Squares of 32 m: 8 x 8 to a tile. The page draws those around the eye. */ export const SIDE = 8, SQUARE = 32;
/** What a corner of the stained layer belongs to. SKIN: gum and grime all over the pavement; the others lie in a box whose u and v run from -1 to 1. WALL v = -1 at the house; RUN u = -1 where the water came from; SHADE the dark under a piece of litter; GUM a place where people wait. */
export const SKIN = 0, WALL = 1, SPILL = 2, RUN = 3, RUST = 4, SHADE = 5, GUM = 6;
/** On the road (SPLAT: on the pavement, what pigeons leave). For all of these the third number is kind + half length / 40 and the fourth floor(half width * 40) + seed, so that the shader can count in metres. GUTTER v = -1 at the kerb; BAY where buses stop. */
export const OIL = 7, TAR = 8, PATCH = 9, SKID = 10, SPRAY = 11, GUTTER = 12, GRATE = 13, BAY = 14, SPLAT = 15;
/** Kinds of litter = rows in the table of shapes. */ export const CUP = 0, CRUSHED = 1, BOX = 2, BAG = 3, NAPKIN = 4, CAN = 5, LEAVES = 6, SHEET = 7, CLAM = 8, WEED = 9, BARK = 10, CARD = 11, KINDS = 12; /** Corners of each shape. */ export const CORNERS = 144;
/** What stands at the kerb = rows in the table of models. BILLS: posters round a pole. */ export const CART = 0, HEAPED = 1, SOFA = 2, CHAIR = 3, BOOKS = 4, STACK = 5, CRATES = 6, BAGS = 7, BILLS = 8, MODELS = 9; /** Corners of each. */ export const POINTS = 840;
/** Per street in a job: number, length, wl, wr, lanes, flags (1 one way, 2 and 4 cars parked right and left, 8 homes, 16 bicycle lane, 32 rails), sa, sb, what stands at the start and end (Graph.ctl), width of the pavement, points; then the points, metres from the tile's corner. */ export const STREET = 12;
/** Numbers per corner of the stains: x y z much | u v kind seed. */ export const STAIN = 8;
/** Per piece of litter: x y z kind+seed | normal x, normal z, way of the kerb, lamp light. */ export const LITTER = 8;
/** Per corner of the glass layer: x y z much | u v (metres) seed fresh | way to the lamp x z, lamp light, 0. */ export const GLASS = 12;
/** Per crumb: x y z seed | way to the lamp x z, lamp light, size. */ export const CRUMB = 8;
/** Per place with glass: x z, way of the kerb x z, half length, half width, first crumb, crumbs. */ export const PLACE = 8;
/** Per broken window: x y z of the car, turn x y z w, kind of car, side (1 left, -1 right), 1 front 0 rear, seed. */ export const WINDOW = 11;
export interface Job { key: string; i: number; j: number; meta: any; a: Record<string, any>; /** The ground's own mesh of that tile. */ pos: Float32Array; nor: Int8Array; cls: Uint8Array; idx: Uint32Array; ramps: Float32Array | null; streets: Float32Array; /** What stands here already: x z radius, and 1 for a pole of steel, 2 for one of wood, 3 for a street bin. */ round: Float32Array }
/** runs: first number and how many, for each of the 64 squares. */ export interface Heap { data: Float32Array; runs: Uint32Array }
export interface Done { key: string; ms: number; stain: Heap; litter: Heap; things: Heap; /** Discs to bump into: x z radius kind. */ solids: Float32Array; glass: Heap; crumbs: Float32Array; places: Float32Array; windows: Float32Array }
export interface Grid { w: number; d: number; step: number; x0: number; z0: number; stain: Uint8Array; litter: Uint8Array; road: Uint8Array; kerb: Uint8Array }
/** 0..1 at a place, softly from square to square. */
export function much(g: Grid, of: Uint8Array, x: number, z: number) { const u = Math.min(Math.max((x - g.x0) / g.step - .5, 0), g.w - 1.001), v = Math.min(Math.max((z - g.z0) / g.step - .5, 0), g.d - 1.001), c = u | 0, r = v | 0, a = u - c, b = v - r, k = r * g.w + c; return ((of[k] * (1 - a) + of[k + 1] * a) * (1 - b) + (of[k + g.w] * (1 - a) + of[k + g.w + 1] * a) * b) / 255; }
