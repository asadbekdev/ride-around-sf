/** The graphics card can go away under a running page: too little memory, a sleeping phone, a new driver. three.js then stands still without a word. The game goes on from the same spot on a new page, by itself: at once when somebody is looking, else when they come back. Only when that has not helped several times in a row does it say so and wait for a tap. */
import type { Ctx } from './types'; import { picked } from './tiers';
/** So many times within so many ms by itself. */ const MOST = 3, WHILE = 3 * 60e3, NOTE = 'ridearoundsf-lost';
/** May it start again by itself? Notes it down. */
function may() { try { const now = Date.now(), l = (JSON.parse(sessionStorage.getItem(NOTE) ?? '[]') as number[]).filter(t => now - t < WHILE); if (l.length >= MOST) return false; sessionStorage.setItem(NOTE, JSON.stringify([...l, now])); return true; } catch { return false; } }
/** Runs f once somebody looks: a page in the background gets no graphics card. A moment later, because a phone may take the card first and say only then that the page is hidden. */
const seen = (f: () => void) => { const look = () => { if (document.hidden) return; document.removeEventListener('visibilitychange', look); setTimeout(() => { if (document.hidden) document.addEventListener('visibilitychange', look); else f(); }, 350); }; document.addEventListener('visibilitychange', look); look(); };
/** The card went before there was anything to go on from: the start begins again. False: it has done so too often. */
export function restart() { if (!may()) return false; seen(() => location.reload()); return true; }
export function lost(ctx: Ctx, lighter: () => void) {
  const r = ctx.renderer as any, tell = r.onDeviceLost; let told = false, rode = false; ctx.on('journey', (s: string) => { rode ||= s === 'ride'; }); r.onDeviceLost = (info: any) => {
    tell?.call(r, info); if (told) return; told = true; if (!document.hidden) lighter(); ctx.paused = true;
    const go = () => { if (!rode && (ctx as any).staged) { location.reload(); return; } /* still the title or the flight: from the start */ const { x, z, yaw } = ctx.ride, u = new URLSearchParams(location.search), h = (ctx as any).hour; for (const k of ['ll', 'eye', 'tilt']) u.delete(k); u.set('at', [x.toFixed(1), z.toFixed(1), (yaw * 180 / Math.PI).toFixed(0)].join()); if (typeof h === 'number') u.set('hour', h.toFixed(2)); if (picked.q) u.set('q', picked.q); location.replace(`${location.pathname}?${u}`); };
    if (may()) { seen(go); return; }
    const box = document.createElement('div'); box.setAttribute('role', 'alertdialog'); box.setAttribute('aria-label', 'The picture stopped'); box.style.cssText = 'position:fixed;inset:0;z-index:99;display:grid;place-content:center;justify-items:center;gap:14px;padding:24px;text-align:center;pointer-events:auto;background:rgba(18,32,36,.72)';
    box.innerHTML = '<p style="margin:0;font-size:22px;font-weight:700">The picture stopped</p><p style="margin:0;max-width:34ch;line-height:1.45">The graphics card ran out of breath. You can go on from this very spot, with a lighter picture.</p><button style="margin-top:6px;border:0;border-radius:8px;padding:13px 24px 12px;font:inherit;font-size:17px;font-weight:700;color:#fffaf0;background:#a83420;cursor:pointer">Ride on</button>';
    const b = box.querySelector('button')!; b.onclick = go; document.body.append(box); b.focus();
  };
}
