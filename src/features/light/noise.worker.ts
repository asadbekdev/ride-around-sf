/** Works out the noise of clouds and fog beside the page: first the flat one, which everything waits for, then the cube for the heaps. */
import { cube, grain } from './grain';
onmessage = ({ data: { N, deep } }) => { const say = (what: string, d: Uint8Array<ArrayBuffer>) => (postMessage as any)({ what, d }, [d.buffer]); say('flat', grain(N)); if (deep) say('deep', cube()); close(); };
