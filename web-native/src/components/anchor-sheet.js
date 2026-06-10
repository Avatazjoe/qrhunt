// src/components/anchor-sheet.js — bottom drawer for anchor detail + claim
import { api } from '../api.js';
import { store } from '../store.js';
import { distanceM, formatDistance, isWithinRadius } from '../geo.js';
import { showToast } from './toast.js';

const RARITY_COLORS = {
  common:    '#6b7280', uncommon: '#10b981',
  rare:      '#3b82f6', epic:     '#8b5cf6', legendary: '#f59e0b',
};
const TYPE_EMOJI = {
  reward:'💎', lore:'📜', route_checkpoint:'🗺', faction_node:'⚡',
  collectible:'✨', loyalty_stamp:'🏅', coupon_dispenser:'🎟',
  event_trigger:'🎉', membership_gate:'🔑', referral_point:'🤝',
};

let _anchor  = null;
let _claimTid = null;

export function initAnchorSheet() {
  const sheet   = document.getElementById('anchor-sheet');
  const claimBtn = document.getElementById('sheet-claim-btn');
  const handle   = sheet?.querySelector('.sheet-handle');

  // Swipe-down to close
  let startY = 0;
  handle?.addEventListener('touchstart', e => { startY = e.touches[0].clientY; }, { passive: true });
  handle?.addEventListener('touchend',   e => {
    if (e.changedTouches[0].clientY - startY > 50) closeSheet();
  });

  sheet?.addEventListener('click', e => { if (e.target === sheet) closeSheet(); });

  claimBtn?.addEventListener('click', claimAnchor);

  // Update claim button every 2 s when sheet is open
  setInterval(() => { if (_anchor) _refreshClaimBtn(); }, 2000);
}

export function openSheet(anchor) {
  _anchor = anchor;
  const sheet = document.getElementById('anchor-sheet');
  if (!sheet) return;

  const rarity = anchor.rarity ?? 'common';
  const color  = RARITY_COLORS[rarity] ?? RARITY_COLORS.common;

  sheet.querySelector('#sheet-rarity').textContent  = rarity.toUpperCase();
  sheet.querySelector('#sheet-rarity').className    = `rarity rarity-${rarity}`;
  sheet.querySelector('#sheet-title').textContent   = anchor.title;
  sheet.querySelector('#sheet-desc').textContent    = anchor.description || `Discover this ${(anchor.anchor_type||'').replace(/_/g,' ')} in Lavapiés.`;
  sheet.querySelector('#sheet-xp').textContent      = `🏆 ${anchor.xp_reward} XP`;
  sheet.querySelector('#sheet-radius').textContent  = `📍 ${anchor.radius}m range`;
  sheet.querySelector('#sheet-type').textContent    = (TYPE_EMOJI[anchor.anchor_type] ?? '📍') + ' ' +
    (anchor.anchor_type ?? '').replace(/_/g,' ').replace(/\b\w/g, l => l.toUpperCase());

  _refreshClaimBtn();
  sheet.classList.add('open');
}

export function closeSheet() {
  _anchor = null;
  document.getElementById('anchor-sheet')?.classList.remove('open');
}

function _refreshClaimBtn() {
  const btn  = document.getElementById('sheet-claim-btn');
  const hint = document.getElementById('sheet-claim-hint');
  if (!btn || !_anchor) return;

  const lat = store.get('userLat'), lng = store.get('userLng');
  if (!lat) {
    btn.disabled = true; btn.textContent = 'GPS required';
    hint.textContent = 'Enable location to claim'; return;
  }

  const dist   = distanceM(lat, lng, _anchor.latitude, _anchor.longitude);
  const inRange = dist <= (_anchor.radius ?? 20) + 10;

  btn.disabled    = !inRange;
  btn.textContent = inRange
    ? `✓  Claim — ${formatDistance(dist)}`
    : `Move closer — ${formatDistance(dist)} away`;
  hint.textContent = inRange
    ? 'You are within range!'
    : 'Walk within range to unlock';
}

async function claimAnchor() {
  if (!_anchor) return;
  const btn = document.getElementById('sheet-claim-btn');
  const lat = store.get('userLat'), lng = store.get('userLng');
  if (!lat || !lng) return;

  btn.disabled = true;
  btn.innerHTML = '<span class="spin-sm"></span> Claiming…';

  const { data, ok } = await api.post(`/anchors/${_anchor.id}/claim/`, { latitude: lat, longitude: lng });

  if (ok) {
    const xpNow = (store.get('xp') || 0) + (data.xp_awarded || 0);
    store.set('xp', xpNow);
    store.set('anchors', store.get('anchors').filter(a => a.id !== _anchor.id));
    showToast(`+${data.xp_awarded} XP — ${_anchor.title}!`);
    closeSheet();
  } else {
    const msg = data?.error?.message ?? 'Could not claim. Try again.';
    showToast(msg, 'error');
    btn.disabled    = false;
    btn.textContent = msg;
  }
}
