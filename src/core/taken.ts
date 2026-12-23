/** Places where a feature draws its own building instead of the stock one. A feature lists them in src/features/<name>/taken.json: [{"x":..,"z":..,"r":..,"note":".."}] (metres). Buildings whose middle lies in such a circle are left out everywhere, near and far. Those that a landmark replaces go on blocking the way, because its model stands on the same outline, unless the circle says `open`. */
interface Circle { x: number; z: number; r: number; open?: boolean }
const all = import.meta.glob('../features/*/taken.json', { eager: true, import: 'default' }) as Record<string, Circle[]>;
export const places = Object.values(all).flat();
export const taken = (x: number, z: number) => places.some(p => (x - p.x) ** 2 + (z - p.z) ** 2 < p.r * p.r);
const firm = Object.entries(all).filter(([k]) => k.includes('/landmarks/')).flatMap(([, l]) => l).filter(p => !p.open);
/** Is it left out only to the eye? */
export const blocks = (x: number, z: number) => firm.some(p => (x - p.x) ** 2 + (z - p.z) ** 2 < p.r * p.r);
