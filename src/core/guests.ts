/** People lent to other features (docs/additions.md). `features/people` fills `ctx.guests`; everybody else only uses it. */
export type Role = 'any' | 'old' | 'child' | 'resident' | 'cleaner' | 'builder' | 'outreach' | 'vendor' | 'cook' | 'office' | 'courier' | 'cyclist' | 'scooterist' | 'driver';
export interface Guest {
  x: number; y: number; z: number; /** Forward = (sin yaw, cos yaw), like cars. */ yaw: number;
  /** Change it with play(). */ clip: string; /** Place in the clip, 0..1. */ ph: number; /** Clips a second; 0 holds it still. */ rate: number;
  /** Rigid tilt of the whole figure about (x, y, z), radians, before the yaw; for riders. Nose up on a climb: (y, z) -> (y cos + z sin, z cos - y sin). Leave out: stands upright on the slope as walkers do. */ pitch?: number;
  /** Leaning to the figure's right (its right is -x): (x, y) -> (x cos - y sin, y cos + x sin). */ roll?: number;
  /** Turn of the head, radians. */ look: number; /** 0 unseen .. 1 there. */ fade: number; scale: number; talking: boolean; woman: boolean; figure: string;
}
export interface Guests {
  /** False until the figures have loaded. */ ready: boolean;
  /** Somebody new, or null when no row is free: try again later. Same seed and role = same person. */
  take(o: { seed: number; role?: Role; clip: string; x: number; y: number; z: number; yaw: number }): Guest | null;
  /** Go over to another clip in `fade` seconds. */ play(g: Guest, clip: string, fade?: number): void;
  drop(g: Guest): void; has(clip: string): boolean;
}
/** A stop being served near the rider; the doors are on the kerb side. */
export interface Halt { x: number; z: number; yaw: number; kind: 'bus' | 'coach' | 'streetcar'; /** People to put there. */ waiting: number; /** How far the doors are open, 0..1. */ open?: number; /** The vehicle's id. */ id?: number }
