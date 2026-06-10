// src/geo.js — GPS tracking, Haversine distance, geofence helpers

import { store } from './store.js';

let _watchId = null;

const GEO_OPTS = {
  enableHighAccuracy: true,
  maximumAge:  5000,
  timeout:     10000,
};

// ── Start continuous GPS watch ────────────────────────────────────────────
export function startGPS(onPosition, onError) {
  if (!('geolocation' in navigator)) {
    store.set('gpsStatus', 'error');
    onError?.('Geolocation not supported by this browser.');
    return;
  }
  store.set('gpsStatus', 'searching');
  _watchId = navigator.geolocation.watchPosition(
    (pos) => {
      store.patch({ userLat: pos.coords.latitude, userLng: pos.coords.longitude, gpsStatus: 'ok' });
      onPosition?.(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy);
    },
    (err) => {
      store.set('gpsStatus', 'error');
      onError?.(err.message);
    },
    GEO_OPTS,
  );
}

export function stopGPS() {
  if (_watchId !== null) { navigator.geolocation.clearWatch(_watchId); _watchId = null; }
}

// ── One-shot position ─────────────────────────────────────────────────────
export function getPosition() {
  return new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(
      p  => resolve({ lat: p.coords.latitude, lng: p.coords.longitude, accuracy: p.coords.accuracy }),
      err => reject(err),
      GEO_OPTS,
    );
  });
}

// ── Haversine distance in metres ──────────────────────────────────────────
export function distanceM(lat1, lng1, lat2, lng2) {
  const R   = 6_371_000;
  const φ1  = (lat1 * Math.PI) / 180;
  const φ2  = (lat2 * Math.PI) / 180;
  const Δφ  = ((lat2 - lat1) * Math.PI) / 180;
  const Δλ  = ((lng2 - lng1) * Math.PI) / 180;
  const a   = Math.sin(Δφ / 2) ** 2 + Math.cos(φ1) * Math.cos(φ2) * Math.sin(Δλ / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export function isWithinRadius(userLat, userLng, targetLat, targetLng, radiusM) {
  return distanceM(userLat, userLng, targetLat, targetLng) <= radiusM;
}

export function formatDistance(metres) {
  return metres < 1000 ? `${Math.round(metres)}m` : `${(metres / 1000).toFixed(1)}km`;
}
