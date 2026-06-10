// src/components/hud.js — top GPS / XP status bar
import { store, levelProgress } from '../store.js';

export function initHUD() {
  const hudGps  = document.getElementById('hud-gps-label');
  const hudXp   = document.getElementById('hud-xp-label');
  const hudDot  = document.getElementById('hud-dot');
  const xpBar   = document.getElementById('xp-bar');

  store.on('gpsStatus', status => {
    const labels = { off: 'GPS off', searching: 'Locating…', ok: '', error: '⚠ GPS' };
    if (hudGps) hudGps.textContent = labels[status] ?? status;
    if (hudDot) hudDot.classList.toggle('active', status === 'ok');
  });

  store.on('userLat', lat => {
    const lng = store.get('userLng');
    if (hudGps && lat && lng) {
      hudGps.textContent = `±${store.get('_accuracy') ?? '?'}m`;
    }
  });

  store.on('xp', xp => {
    if (hudXp)  hudXp.textContent  = `⚡ ${xp.toLocaleString()} XP`;
    if (xpBar) {
      const { pct } = levelProgress(xp);
      xpBar.style.width = `${pct.toFixed(1)}%`;
    }
  });
}
