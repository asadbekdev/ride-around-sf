/** One moment, as the sound hears it. The game fills it every frame; an offline scene fills it from a script. */
import { Ear } from './mix';
export class Now {
  ear = new Ear(); t = 0; dt = 0; /** The rider is on the scooter and it is he who listens. */ on = false; x = 0; y = 0; z = 0; yaw = 0; vx = 0; vz = 0; speed = 0; gas = 0; brake = 0; grade = 0; cls = 0; bump = 0; kicking = 0; deck = false; /** 0 on the scooter .. 1 on foot; a scooter within reach: 1 it stands, 2 it lies. */ afoot = 0; near = 0;
  /** 1 planks, 2 brick. */ floor = 0; /** Roadway overhead, 0..1. */ over = 0; /** Metres of the ear above the street. */ high = 1.7; /** Wind of the day, m/s, the way it blows. */ wx = 2; wz = .5; hour = 16.5; night = 0;
  cars: any[] | null = null; /** What runs on rails, whether or not it is among the cars. */ trams: any[] | null = null; people: any[] | null = null; /** People lent to other features. */ guests: any[] | null = null; zoo: any = null;
}
