// src/pages/explore.js — Leaflet.js map with live GPS and anchor markers
import { store } from '../store.js';
import { api } from '../api.js';
import { startGPS, distanceM, formatDistance } from '../geo.js';
import { wsSendPosition, wsConnect } from '../ws.js';
import { openSheet } from '../components/anchor-sheet.js';

const TILE_URL  = 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png';
const TILE_ATTR = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> © <a href="https://carto.com/">CARTO</a>';

const RARITY_CLASS = { common:'common', uncommon:'uncommon', rare:'rare', epic:'epic', legendary:'legendary' };
const TYPE_EMOJI   = {
  reward:'💎', lore:'📜', route_checkpoint:'🗺', faction_node:'⚡',
  collectible:'✨', loyalty_stamp:'🏅', coupon_dispenser:'🎟',
  event_trigger:'🎉', membership_gate:'🔑', referral_point:'🤝',
};

let _map        = null;
let _userMarker = null;
let _markers    = {};     // anchorId → L.Marker
let _fetchTimer = null;
let _lastFetchLat = null, _lastFetchLng = null;
let _hasInitialFix = false;

export function renderExplore(container) {
  // Inject map container and HUD
  container.innerHTML = `<div id="map-container"></div>`;

  _initMap(container.querySelector('#map-container'));
  _startLocationAndFetch();

  // When WebSocket delivers anchor updates, sync markers
  store.on('anchors', _syncMarkers);
}

export function destroyExplore() {
  clearInterval(_fetchTimer);
  _fetchTimer = null;
  store.off('anchors', _syncMarkers);
  if (_map) { _map.remove(); _map = null; }
  _markers = {};
  _userMarker = null;
  _hasInitialFix = false;
}

// ── Map ────────────────────────────────────────────────────────────────────
function _initMap(el) {
  // Leaflet must be on window (loaded via CDN in index.html)
  const L = window.L;
  _map = L.map(el, { zoomControl: false, attributionControl: false })
            .setView([40.4080, -3.7005], 17);

  L.tileLayer(TILE_URL, { attribution: TILE_ATTR, maxZoom: 19, subdomains: 'abcd' }).addTo(_map);
  L.control.zoom({ position: 'bottomright' }).addTo(_map);

  // Dismiss anchor sheet on map tap
  _map.on('click', () => {
    import('../components/anchor-sheet.js').then(m => m.closeSheet());
  });
}

// ── GPS + fetch ────────────────────────────────────────────────────────────
function _startLocationAndFetch() {
  startGPS(
    (lat, lng, accuracy) => {
      store.set('_accuracy', Math.round(accuracy));
      _updateUserDot(lat, lng);
      wsSendPosition(lat, lng);

      if (!_hasInitialFix) {
        _hasInitialFix = true;
        _map?.setView([lat, lng], 17);
        _fetchNearby(lat, lng);
        _fetchTimer = setInterval(() => {
          const clat = store.get('userLat'), clng = store.get('userLng');
          if (clat && clng) _maybeFetch(clat, clng);
        }, 15_000);
      } else {
        _maybeFetch(lat, lng);
      }
    },
    () => { /* GPS error shown in HUD */ }
  );
}

function _maybeFetch(lat, lng) {
  if (_lastFetchLat === null ||
      distanceM(lat, lng, _lastFetchLat, _lastFetchLng) > 30) {
    _fetchNearby(lat, lng);
  }
}

async function _fetchNearby(lat, lng) {
  _lastFetchLat = lat; _lastFetchLng = lng;
  const { data, ok } = await api.get('/anchors/nearby/', { lat, lng, radius: 300 });
  if (ok) store.set('anchors', data.results ?? []);
}

// ── User dot ───────────────────────────────────────────────────────────────
function _updateUserDot(lat, lng) {
  const L = window.L;
  if (!_map || !L) return;
  const icon = L.divIcon({
    html: '<div class="user-dot"></div>',
    className: '', iconSize: [18, 18], iconAnchor: [9, 9],
  });
  if (_userMarker) {
    _userMarker.setLatLng([lat, lng]);
  } else {
    _userMarker = L.marker([lat, lng], { icon, zIndexOffset: 1000 }).addTo(_map);
  }
}

// ── Anchor markers ─────────────────────────────────────────────────────────
function _syncMarkers(anchors) {
  const L = window.L;
  if (!_map || !L) return;

  const liveIds = new Set(anchors.map(a => a.id));

  // Remove stale
  Object.keys(_markers).filter(id => !liveIds.has(id)).forEach(id => {
    _map.removeLayer(_markers[id]);
    delete _markers[id];
  });

  // Add new
  anchors.forEach(anchor => {
    if (_markers[anchor.id]) return;
    const rarity = anchor.rarity ?? 'common';
    const emoji  = TYPE_EMOJI[anchor.anchor_type] ?? '📍';
    const icon   = L.divIcon({
      html: `<div class="anchor-dot ${RARITY_CLASS[rarity] ?? 'common'}">${emoji}</div>`,
      className: '', iconSize: [44, 44], iconAnchor: [22, 22],
    });
    const marker = L.marker([anchor.latitude, anchor.longitude], { icon });
    marker.on('click', () => openSheet(anchor));
    marker.addTo(_map);
    _markers[anchor.id] = marker;
  });
}
