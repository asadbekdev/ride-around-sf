/** The graphics card can go away under a running page: too little memory, a sleeping phone, a new driver. three.js then stands still without a word. This says so and goes on from the same spot on a new page. */
import type { Ctx } from './types';
export function lost(ctx: Ctx, lighter: () => void) {
  const r = ctx.renderer as any, tell = r.onDeviceLost; let told = false; r.onDeviceLost = (info: any) => {
    tell?.call(r, info); if (told) return; told = true; const hidden = document.hidden; if (!hidden) lighter(); ctx.paused = true;
    const go = () => { const { x, z, yaw } = ctx.ride, u = new URLSearchParams(location.search), h = (ctx as any).hour; for (const k of ['ll', 'eye', 'tilt']) u.delete(k); u.set('at', [x.toFixed(1), z.toFixed(1), (yaw * 180 / Math.PI).toFixed(0)].join()); if (typeof h === 'number') u.set('hour', h.toFixed(2)); location.replace(`${location.pathname}?${u}`); };
    if (hidden) { document.addEventListener('visibilitychange', go, { once: true }); return; } // nobody was looking: on the way back the page simply starts again
    const box = document.createElement('div'); box.setAttribute('role', 'alertdialog'); box.setAttribute('aria-label', 'The picture stopped'); box.style.cssText = 'position:fixed;inset:0;z-index:99;display:grid;place-content:center;justify-items:center;gap:14px;padding:24px;text-align:center;pointer-events:auto;background:rgba(18,32,36,.72)';
    box.innerHTML = '<p style="margin:0;font-size:22px;font-weight:700">The picture stopped</p><p style="margin:0;max-width:34ch;line-height:1.45">The graphics card ran out of breath. You can go on from this very spot, with a lighter picture.</p><button style="margin-top:6px;border:0;border-radius:8px;padding:13px 24px 12px;font:inherit;font-size:17px;font-weight:700;color:#fffaf0;background:#a83420;cursor:pointer">Ride on</button>';
    const b = box.querySelector('button')!; b.onclick = go; document.body.append(box); b.focus();
  };
}
