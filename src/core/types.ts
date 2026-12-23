import type { Object3D, PerspectiveCamera, Scene, Vector3 } from 'three'; import type { WebGPURenderer } from 'three/webgpu';
import type { Guests } from './guests'; import type { Foot } from './foot'; import type { TileData } from './tile'; import type { Graph } from './graph'; import type { World } from './world'; import type { Ride } from './ride'; import type { Input } from './input';
export interface Tile { i: number; j: number; lod: 0 | 1; data: TileData; /** What the workers made; emptied once every feature has taken its part. */ built: Record<string, any>; /** Features are still taking theirs. */ open?: boolean }
export interface TileView { object?: Object3D; dispose?(): void }
export interface Ctx {
  renderer: WebGPURenderer; scene: Scene; camera: PerspectiveCamera; canvas: HTMLCanvasElement; ui: HTMLElement; world: World; graph: Graph; ride: Ride; input: Input; quality: 'low' | 'mid' | 'high'; params: URLSearchParams;
  /** Seconds of game time; stands still while paused. */ time: number; paused: boolean; index: any;
  /** Light everyone shares: direction TO the sun, plus TSL uniforms for materials. */ sun: { dir: Vector3 }; u: { time: any; sunDir: any; eye: any; wind: any; night?: any; sunColor?: any; skyColor?: any };
  /** Set by the light feature: hour of the day, how much night it is (0..1). */ hour?: number; night?: number; /** Where the arrow on the scooter's display points. */ goal?: { x: number; z: number } | null;
  /** While set, this moves the camera instead of the rider's eyes (opening flight, map trips, photo mode). */ cameraman: ((dt: number, ctx: Ctx) => void) | null;
  /** Draws the frame. The light feature may put its own chain of passes here. */ render(): void; /** Contents of world/far.bin. */ far: any;
  /** `await ctx.rest()` between two pieces of long work in init(): lets the next picture and any taps through once some time has been used up; costs nothing where nobody is looking. */ rest(): Promise<void>;
  /** Put a promise here in init() to hold back `ready` until your textures/models are in. */ wait(p: Promise<any>): void;
  /** People to borrow, once `features/people` has loaded. */ guests?: Guests;
  /** The player off the scooter (docs/walk.md). */ foot?: Foot;
  /** The taxi one can call (features/cab, docs/cab.md). */ cab?: { readonly inside: boolean; offer: string; line: number[]; turns: number; readonly car: { x: number; z: number } | null; state: string; use(): boolean; chosen(p: any, app?: string): void; view(): void };
  /** The phone in the player's hand (features/phone, docs/phone.md). */ phone?: { readonly up: boolean };
  /** The route one rides along (features/guide, docs/guide.md). */ guide?: { /** Puts it on a map. */ draw(g: CanvasRenderingContext2D, X: (x: number) => number, Y: (z: number) => number, wide: number): void };
  /** The recording of a ride, and those that are kept (features/trail, docs/trail.md). */ trail?: { readonly on: boolean; /** "0.84 mi" */ readonly far: string; readonly many: number; toggle(): void; /** Opens the map with the rides. */ show(): void; /** Puts what is being recorded on a map. */ draw(g: CanvasRenderingContext2D, X: (x: number) => number, Y: (z: number) => number, wide: number): void };
  on(event: string, f: (v?: any) => void): void; emit(event: string, v?: any): void;
}
export interface Feature { name: string; init?(ctx: Ctx): void | Promise<void>; /** Called on the page when a tile's data has come (again when its lod changes). */ tile?(t: Tile, ctx: Ctx): TileView | void; /** Every drawn frame. */ frame?(dt: number, ctx: Ctx): void; /** Every fixed physics step (1/120 s), also in fast robot runs: keep it free of drawing. */ step?(dt: number, ctx: Ctx): void }
