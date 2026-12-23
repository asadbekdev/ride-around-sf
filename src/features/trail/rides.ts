/** The rides one has recorded. They stay in the browser's own storage, each under a name of its own, until they are deleted or the browser's data is cleared; nothing is sent anywhere. */
import { gpx, filed } from '../../core/line'; import { metric } from '../../core/settings';
import { Way, clean } from './way';
export interface Ride { /** When it began (ms): it is known by that. */ t: number; name: string; /** Metres ridden and climbed. */ len: number; climb: number; /** The line, as `Way` writes it. */ w: string }
/** Metres: shorter is no route. */ export const LEAST = 100;
const DRAWER = 'ridearoundsf-ride-';
export class Rides {
  /** The newest first. */ list: Ride[] = []; /** The last one did not fit into the storage: it is here for this visit only. */ full = false; changed = () => {}; private lines = new WeakMap<Ride, Way>();
  constructor(private called: (w: Way) => string) {
    try { localStorage.removeItem('ridearoundsf-way'); /* release 52 wrote every ride down without being asked */ } catch { /* private windows */ }
    this.read(); addEventListener('storage', e => { if (e.key?.startsWith(DRAWER)) { this.read(); this.changed(); } });
  }
  private read() {
    const l: Ride[] = []; try { for (const k of Object.keys(localStorage)) if (k.startsWith(DRAWER)) { let r: Partial<Ride> | null = null; try { r = JSON.parse(localStorage.getItem(k)!); } catch { /* not ours */ } if (!r?.t || !r.w) continue; if (r.name) l.push(r as Ride); else { /* the page was closed, or broke, while it was being recorded */ const w = Way.from(r.w), f = w && w.len >= LEAST ? this.made(r.t, w) : null; if (f) { l.push(f); this.put(f); } else localStorage.removeItem(k); } } } catch { return; }
    this.list = l.sort((a, b) => b.t - a.t);
  }
  private put(r: { t: number; w: string }) { try { localStorage.setItem(DRAWER + r.t, JSON.stringify(r)); return true; } catch { return false; } }
  private made(t: number, raw: Way): Ride { const c = clean(raw), w = new Way(); for (let k = 0; k < c.n; k++) w.put(c.x[k], c.z[k], c.y[k]); const r = { t, name: this.called(w), len: c.len, climb: c.climb, w: String(w) }; this.lines.set(r, w); return r; }
  /** While it is being recorded: so that a page that goes away loses little. */
  hold(t: number, w: Way) { this.put({ t, w: String(w) }); }
  /** The recording has ended. */
  add(t: number, w: Way): Ride { const r = this.made(t, w); this.back(r); return r; }
  /** Puts one back that has been deleted. */
  back(r: Ride) { this.full = !this.put(r); this.list = [r, ...this.list.filter(q => q.t !== r.t)].sort((a, b) => b.t - a.t); }
  drop(t: number) { this.list = this.list.filter(q => q.t !== t); this.full = false; try { localStorage.removeItem(DRAWER + t); } catch { /* private windows */ } }
  line(r: Ride): Way { let w = this.lines.get(r); if (!w) this.lines.set(r, w = Way.from(r.w) ?? new Way()); return w; }
  file(r: Ride) { return new File([gpx(this.line(r), r.name, location.origin + location.pathname, 'Ride Around SF')], filed(r.name), { type: 'application/gpx+xml' }); }
}
const one = (v: number) => v < 9.95 ? v.toFixed(1) : String(Math.round(v));
/** Miles or kilometres, as set in the pause or at /routes. */
export const long = (m: number) => metric() ? `${one(m / 1000)} km` : `${one(m / 1609.344)} mi`, fine = (m: number) => metric() ? `${(m / 1000).toFixed(2)} km` : `${(m / 1609.344).toFixed(2)} mi`, high = (m: number) => metric() ? `${Math.round(m)} m` : `${Math.round(m * 3.28084)} ft`, miles = (m: number) => Math.round(m / 160.9344) / 10;
export const when = (t: number) => { const d = new Date(t), day = (v: number) => new Date(v).setHours(0, 0, 0, 0), n = Math.round((day(Date.now()) - day(t)) / 864e5); return n < 1 ? `today at ${d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}` : n < 2 ? 'yesterday' : d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); };
