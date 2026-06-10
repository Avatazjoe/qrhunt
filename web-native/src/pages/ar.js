// src/pages/ar.js — AR overlay: loads /ar/ in a full-screen iframe
import { tokens } from '../api.js';
import { store } from '../store.js';
import { showToast } from '../components/toast.js';

const AR_PATH = window.__AR_URL__ || '/ar/';

function navigate(route) {
  window.dispatchEvent(new CustomEvent('qr:navigate', { detail: route }));
}

export function renderAR(container) {
  container.innerHTML = `
    <div style="height:100%;display:flex;flex-direction:column;align-items:center;
                justify-content:center;gap:20px;padding:32px;text-align:center">
      <div style="font-size:64px">🔮</div>
      <div style="font-size:18px;font-weight:800">AR Mode</div>
      <div style="font-size:14px;color:var(--text-2);line-height:1.6">
        Point your camera at the world to discover anchors<br>in augmented reality.
      </div>
      <div id="ar-cam-warning" class="hidden"
           style="background:rgba(239,68,68,.12);border:1px solid rgba(239,68,68,.3);
                  border-radius:14px;padding:12px 16px;font-size:13px;color:var(--danger)">
        Camera permission required. Grant it when prompted.
      </div>
      <button class="btn btn-primary" id="ar-launch-btn" style="max-width:260px">
        🔮 Launch AR View
      </button>
    </div>`;

  container.querySelector('#ar-launch-btn').addEventListener('click', _launch);
}

async function _launch() {
  try {
    await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
  } catch {
    document.getElementById('ar-cam-warning')?.classList.remove('hidden');
    return;
  }
  const overlay = document.getElementById('ar-overlay');
  const iframe  = document.getElementById('ar-iframe');
  if (!overlay || !iframe) return;
  const url = new URL(AR_PATH, window.location.origin);
  url.searchParams.set('token',    tokens.access);
  url.searchParams.set('api_base', window.__API_BASE__ || '');
  iframe.src = url.toString();
  overlay.classList.add('open');
  window.addEventListener('message', _onMsg);
}

function _onMsg(event) {
  let data;
  try { data = JSON.parse(event.data); } catch { return; }
  switch (data.type) {
    case 'close_ar':    _close(); break;
    case 'anchor_claimed': {
      const xp = data.xp ?? 0;
      store.set('xp', (store.get('xp') ?? 0) + xp);
      store.set('anchors', store.get('anchors').filter(a => a.id !== data.anchor_id));
      showToast(`+${xp} XP via AR!`);
      break;
    }
    case 'location_update':
      if (data.lat && data.lng) store.patch({ userLat: data.lat, userLng: data.lng, gpsStatus: 'ok' });
      break;
  }
}

function _close() {
  const overlay = document.getElementById('ar-overlay');
  const iframe  = document.getElementById('ar-iframe');
  overlay?.classList.remove('open');
  if (iframe) iframe.src = '';
  window.removeEventListener('message', _onMsg);
}

// Wire back button (it lives in the persistent shell, not in this page)
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('ar-back-btn')?.addEventListener('click', _close);
});
