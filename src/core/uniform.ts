/** Numbers the page hands to the shaders which are the same for everything in a picture (hour, wind, sun, lists of colours): written once a picture for each kind of material.
 *  Plain `uniform()` of three/tsl keeps a copy per drawn thing and writes every copy in every pass. Not for values that differ from thing to thing. */
import * as TSL from 'three/tsl';
const { renderGroup } = TSL as any;
export const uniform = (v: any, type?: string) => (TSL as any).uniform(v, type).setGroup(renderGroup);
export const uniformArray = (v: any, type?: string) => (TSL as any).uniformArray(v, type).setGroup(renderGroup);
