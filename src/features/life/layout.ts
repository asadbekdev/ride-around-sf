/** What a scene consists of: who stands where and does what, and which things belong to them. No three.js, no state: tools/life/check.ts counts here who gets which role.
 *  Space of a scene: X along the wall (to the left of whoever looks away from it), Z out from the wall, yaw 0 = looking away from it. Of somebody who walks: X to the left, Z ahead. */
import type { Role } from '../../core/guests'; import { rnd } from '../../core/shapes'; import type { Scene } from './places';
export interface Post { role: Role; seed: number; /** What they do, one after the other in no order; the first is what they begin with. */ acts: string[]; X: number; Z: number; yaw: number; y: number; /** Looks at somebody sitting or standing on this side (radians). */ look: number; /** Holds a cup. */ cup: boolean }
export interface Item { m: string; X: number; Z: number; yaw: number; y: number; /** Number of the post whose size it has and with whom it goes. */ of: number; tint: number }
export interface Plan { posts: Post[]; items: Item[]; /** To bump into: X, Z, radius. */ solid: number[][]; voice: 'talk' | 'broom' | 'cart' | 'crowd' | null }
const PI = Math.PI, H = PI / 2; export const pick = <A>(l: readonly A[], r: number): A => l[Math.min(l.length - 1, Math.floor(r * l.length))];
/** Hours at which a scene is there, [from, to], past midnight over 24. */
const HOURS: Record<string, number[][]> = { tent: [[8, 21.5]], alone: [[9, 24.5]], push: [[7, 23]], chairs: [[9, 20]], cards: [[10, 20.8]], keeper: [[7.4, 10.5], [15.5, 18.8]], plant: [[8.5, 18.5]], play: [[10.5, 18.8]], family: [[7.2, 9.2], [13.8, 19]], frame: [[8, 19]], trolley: [[8, 20.5]], wheels: [[8, 21.5]], sweeper: [[6, 17.5], [21, 26]], picker: [[7, 17.5]], outreach: [[9, 20.5]], wagon: [[9.5, 12.5], [16, 21]], office: [[11.2, 14.1]], badges: [[8, 18.5]], lean: [[9, 25]], talk: [[8.5, 25]] };
/** Is this scene out at this hour? Everybody comes and goes a little earlier or later. */
export function out(s: Scene, hour: number): boolean {
  const j = (rnd(s.seed, 90) - .5) * 1.2, late = hour < 5 ? hour + 24 : hour, r = rnd(s.seed, 91); if (s.kind === 'kitchen' || s.kind === 'shuttle') return true; if (s.kind === 'seat') return hour > 6.5 && hour < 23 || r < .55; if (s.kind === 'door') return hour < 7.5 + j || hour > 20.5 + j || r < .5;
  if (s.kind === 'office') return late > 11.2 + j * .4 && late < 14.1 + j * .4 || r < .3 && late > 8.4 && late < 18.2; if (s.kind === 'badges') return late > 7.6 && late < 19 && (r < .55 || late > 11.2 && late < 14.2 || late < 9.6 || late > 16.6);
  if (s.kind === 'talk' && late > 21 + j) return r < .4; if (s.kind === 'play' && late < 14.5) return r < .4; for (const [a, b] of HOURS[s.kind] ?? []) if (late > a + j && late < b + j) return true; return false;
}
/** How many wait for a meal at this hour, 0..1 of the longest line: it grows before the door opens and is gone half an hour after. */
export function hungry(hour: number) { let v = .16; for (const [a, b] of [[7, 9], [11, 13.5], [17, 18.5]]) v = Math.max(v, Math.min(1, Math.max(0, (hour - a + .7) / .6), Math.max(0, (b + .5 - hour) / .5))); return hour < 6 || hour > 20.5 ? 0 : v; }
export const eating = (hour: number) => hour > 6.9 && hour < 9.3 || hour > 10.9 && hour < 13.8 || hour > 16.9 && hour < 18.9;
/** Who stands in the line: people of the neighbourhood. */ export const guestOf = (seed: number): Role => pick(['resident', 'any', 'resident', 'old', 'any'] as Role[], rnd(seed, 3));
export function plan(s: Scene, most = 99): Plan {
  const posts: Post[] = [], items: Item[] = [], solid: number[][] = [], r = (k: number) => rnd(s.seed * 7 + s.k, k), p = (role: Role, acts: string, X: number, Z: number, yaw = 0, o: Partial<Post> = {}) => posts.push({ role, acts: acts.split(' '), X, Z, yaw, seed: s.seed * 131 + s.k * 17 + posts.length * 7919, y: 0, look: 0, cup: false, ...o }) - 1, i = (m: string, X: number, Z: number, yaw = 0, of = -1, o: Partial<Item> = {}) => { items.push({ m, X, Z, yaw, of, y: 0, tint: items.length, ...o }); };
  let voice: Plan['voice'] = null; const half = r(20) < .5 ? 1 : -1;
  switch (s.kind) {
    case 'seat': { // somebody sits against the wall; what is beside them lies where no neighbour sits
      const up = r(1) < .45, by = s.flag & 3, side = by === 1 ? -1 : by === 2 ? 1 : half, alone = s.flag < 3; p('resident', up ? 'sitwall2' : 'sitwall', 0, .28, 0, { look: by === 1 ? .7 : by === 2 ? -.7 : 0 }); if (r(2) < .5) i(up ? 'knees' : 'lap', 0, .28, 0, 0); if (r(3) < .55) i('seatmat', 0, .36, r(4) * .1);
      if (alone && r(5) < .45) i('cup', side * .36, .62, r(6) * 6); if (alone && r(7) < .45) i('pack', side * .47, .27, side * -.2); if (by && by < 3) voice = 'talk'; break;
    }
    case 'door': p('resident', 'sleep', 0, .36); i('mat', 0, .37); i(r(1) < .5 ? 'bagged' : 'cover', 0, .36, 0, 0); if (r(2) < .5) i('pack', .76, .28, .3); break;
    case 'tent': if (r(1) < .5) { p('resident', 'crouch', 0, .92, PI); i('pack', -.16, .3, .3); i('seatmat', 0, .36, .1); if (r(2) < .5) i('cup', .3, .4); } else { p('resident', r(2) < .5 ? 'sittext sit' : 'sit sit2', 0, .4); i('seat', 0, .37); if (r(3) < .6) i('cup', .33, .5); } break;
    case 'alone': p('resident', s.flag === 0 ? 'mutter' : s.flag === 1 ? 'bent' : 'bent2', 0, 0); break;
    case 'push': p('resident', 'push', 0, 0); i('cartload', 0, 0, 0, 0); voice = 'cart'; break;
    case 'chairs': { const n = s.n, two = r(1) < .5; for (let k = 0; k < n; k++) { const X = (k - (n - 1) / 2) * .84, yaw = n > 1 ? (k / (n - 1) - .5) * -.7 : (r(2) - .5) * .4; p(r(3 + k) < .72 ? 'old' : 'any', k % 2 ? 'sit2 sit' : two && !k ? 'sit sittext' : 'sit sit2', X, .46, yaw, { look: n > 1 ? (k ? -.55 : .55) : 0 }); i('fchair', X, .46, yaw, k); } if (r(9) < .5) i('cup', (n / 2) * .84 - .02, .5); if (n > 1) voice = 'talk'; break; }
    case 'cards': { const Z = .96, game = r(1) < .5 ? 'chess' : 'cards'; i(game, 0, Z, H); solid.push([0, Z, .34]); for (const q of [-1, 1]) { p(r(3 + q) < .45 ? 'old' : 'any', q < 0 ? 'sit sit2' : 'sit2 sit', q * .82, Z, -q * H); i('seat', q * .85, Z, 0); } p(pick(['any', 'resident', 'old'] as Role[], r(6)), 'listen laugh idle', half * .28, .28); if (s.n > 3) p(pick(['any', 'any', 'resident'] as Role[], r(7)), 'lean listen', half * -.45, .24); voice = 'talk'; break; }
    case 'talk': { const n = s.n, a = r(1) * 6.28; for (let k = 0; k < n; k++) { const b = a + k / n * PI * 2, R = n > 2 ? .56 : .48; p(pick(['any', 'resident', 'any', 'old', 'any'] as Role[], r(3 + k)), k ? 'listen laugh' : 'talk laugh', Math.sin(b) * R, .9 + Math.cos(b) * R, b + PI, { cup: r(11 + k) < .14 }); } voice = 'talk'; break; }
    case 'office': { const n = s.n, a = r(1) * 6.28; for (let k = 0; k < n; k++) { const b = a + k / n * PI * 2, R = n > 3 ? .62 : n > 2 ? .56 : .48; p('office', k ? 'listen laugh text' : 'talk listen', Math.sin(b) * R, .9 + Math.cos(b) * R, b + PI, { cup: r(11 + k) < .6 }); } voice = 'talk'; break; }
    case 'keeper': p('vendor', 'sweep', 0, .5, half * H); voice = 'broom'; break;
    case 'sweeper': p('cleaner', 'sweep', 0, .5, half * H); i('bin', -half * 1.45, .45, half * H + .3); solid.push([-half * 1.45, .45, .33]); voice = 'broom'; break;
    case 'plant': i('planter', 0, .25); solid.push([-.25, .25, .2], [.25, .25, .2]); p(pick(['any', 'old', 'any'] as Role[], r(1)), 'crouch', half * -.1, .86, PI); i('can', half * .36, .62, r(2) * 6); break;
    case 'play': { i('chalk', .15, .82); p('child', 'hop', -1.75, .82, H); p('child', 'cheer idle laugh', -2.1, 1.2, H - .2); p(pick(['any', 'old', 'any'] as Role[], r(1)), pick(['idle look listen', 'text look idle', 'lean look'], r(2)), .4, .24); if (s.n > 3) p('child', 'idle2 look', 1.95, .5, -H); break; }
    case 'family': { const old = r(1) < .2; p(old ? 'old' : 'any', 'leadchild', .24, 0); p('child', 'holdhand', -.24, 0); if (s.n > 2) p('child', 'skip', r(2) < .5 ? .3 : -.3, 2.4); if (s.n > 3) p('any', r(3) < .4 ? 'wbag' : 'walk', -.2, -1.05); break; }
    case 'frame': p('old', 'push', 0, 0); i('rollator', 0, 0, 0, 0); break;
    case 'trolley': p(r(1) < .5 ? 'old' : 'any', 'push', 0, 0); i('trolley', 0, 0, 0, 0); break;
    case 'wheels': p(r(1) < .5 ? 'old' : 'any', 'sit', 0, 0, 0, { y: .08 }); i('wchair', 0, 0, 0, 0); break;
    case 'picker': p('cleaner', 'picker', 0, 0); break;
    case 'badges': { const n = s.n; for (let k = 0; k < n; k++) p('office', n > 1 ? 'walk' : pick(['wtext', 'brisk', 'wcall', 'walk'], r(1)), n > 1 ? (k % 2 ? -.33 : .33) : 0, k > 1 ? -1.05 : k * -.08); if (n > 1) voice = 'talk'; break; }
    case 'outreach': p('resident', r(1) < .5 ? 'sitwall' : 'sitwall2', 0, .28); if (r(2) < .5) i(r(1) < .5 ? 'lap' : 'knees', 0, .28, 0, 0); p('outreach', 'kneeltalk', .12, 1.3, PI + .1); p('outreach', 'listen look', .92, .82, -H - .35); i('wagon', 1.95, .42, PI, -1); solid.push([1.65, .42, .32], [2.1, .42, .32]); voice = 'talk'; break;
    case 'wagon': i('wagon', half * -1.2, .46, half > 0 ? 0 : PI); solid.push([half * -1.4, .46, .32], [half * -.95, .46, .32]); p('outreach', 'take listen', half * -.3, .5, half * H); p(pick(['resident', 'any', 'old'] as Role[], r(1)), 'take listen', half * .6, .5, half * -H); p('outreach', 'talk listen', half * -.12, 1.28, half * H); p('resident', 'listen talk', half * .72, 1.3, half * -H); p(guestOf(s.seed + 5), 'idle look', half * 1.5, .42, half * -H); voice = 'talk'; break;
    case 'kitchen': { // whoever serves; the line itself: line.ts. The table lies at -X seen from the line, or the other way round
      const g = s.flag ? -1 : 1; i('server', g * -1.12, .95, g > 0 ? 0 : 0); i('urn', g * -2.66, .95); for (const [X, R] of [[-1.75, .3], [-1.12, .32], [-.5, .3], [-2.95, .3], [-2.4, .3]]) solid.push([g * X, .95, R]);
      p('cook', 'ladle', g * -1.12 - .55, .42); p('cook', 'ladle idle', g * -1.12 + .08, .42); p('any', 'take listen', g * -1.12 + .72, .42); p('outreach', 'talk look idle', g * -2.66, .42); voice = 'crowd'; break;
    }
    case 'lean': p(pick(['any', 'resident', 'any', 'old'] as Role[], r(1)), pick(['lean', 'lean text', 'lean look'], r(2)), 0, .23); break;
  }
  if (posts.length > most) posts.length = most; return { posts, items: items.filter(o => o.of < posts.length), solid, voice };
}
