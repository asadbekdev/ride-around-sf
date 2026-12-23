/** A picture as a texture, unpacked beside the page's thread. THREE.TextureLoader leaves that for the moment it is drawn first: 60 ms for a big one, in the middle of the ride. */
import * as THREE from 'three/webgpu'; import { bitmap } from './image';
export async function picture<X extends THREE.Texture>(url: string, into = new THREE.Texture() as X): Promise<X> { into.image = await bitmap(url) as any; into.needsUpdate = true; return into; }
