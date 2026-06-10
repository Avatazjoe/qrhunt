// src/ws.js — WebSocket connection manager (location stream + event bus)
// Connects to /ws/location/ and receives nearby anchor updates in real-time.
// Reconnects automatically with exponential backoff.

import { store } from './store.js';
import { tokens } from './api.js';

const WS_BASE = window.__WS_BASE__ || 'wss://api.qrevents.app';

let _socket   = null;
let _retries  = 0;
let _retryTid = null;
let _pingTid  = null;
let _active   = false;

const MAX_RETRIES = 8;
const PING_INTERVAL_MS = 20_000;

// ── Connect ───────────────────────────────────────────────────────────────
export function wsConnect() {
  if (_socket?.readyState === WebSocket.OPEN) return;
  if (!tokens.hasAccess()) return;

  _active = true;
  const url = `${WS_BASE}/ws/location/?token=${tokens.access}`;
  _socket  = new WebSocket(url);

  _socket.onopen = () => {
    _retries = 0;
    clearTimeout(_retryTid);
    _pingTid = setInterval(() => _send({ type: 'ping' }), PING_INTERVAL_MS);
    // Immediately send current position if available
    const lat = store.get('userLat'), lng = store.get('userLng');
    if (lat && lng) _send({ lat, lng });
  };

  _socket.onmessage = ({ data }) => {
    try {
      const msg = JSON.parse(data);
      if (msg.type === 'nearby_update') {
        store.set('anchors', msg.anchors || []);
      }
    } catch { /* ignore malformed frames */ }
  };

  _socket.onclose  = () => { _cleanup(); _scheduleReconnect(); };
  _socket.onerror  = ()  => { /* onclose follows */ };
}

// ── Disconnect ────────────────────────────────────────────────────────────
export function wsDisconnect() {
  _active = false;
  clearTimeout(_retryTid);
  _cleanup();
}

// ── Send current position ─────────────────────────────────────────────────
export function wsSendPosition(lat, lng) {
  _send({ lat, lng });
}

// ── Internals ─────────────────────────────────────────────────────────────
function _send(obj) {
  if (_socket?.readyState === WebSocket.OPEN) {
    _socket.send(JSON.stringify(obj));
  }
}

function _cleanup() {
  clearInterval(_pingTid);
  _pingTid = null;
  _socket  = null;
}

function _scheduleReconnect() {
  if (!_active) return;
  if (_retries >= MAX_RETRIES) return;
  const delay = Math.min(1000 * 2 ** _retries, 30_000);
  _retries++;
  _retryTid = setTimeout(wsConnect, delay);
}

// Re-send position whenever store updates GPS
store.on('userLat', () => {
  const lat = store.get('userLat'), lng = store.get('userLng');
  if (lat && lng) wsSendPosition(lat, lng);
});
