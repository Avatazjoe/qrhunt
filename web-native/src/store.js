// src/store.js — lightweight reactive state store using EventTarget
// Usage:
//   store.set('xp', 100)
//   store.get('xp')                         → 100
//   store.on('xp', (val) => updateUI(val))
//   store.off('xp', handler)

class Store extends EventTarget {
  #state = {
    // Auth
    user:       null,     // full user object from /users/me/
    // Explore
    anchors:    [],       // nearby AnchorModel[]
    userLat:    null,
    userLng:    null,
    gpsStatus:  'off',    // 'off' | 'searching' | 'ok' | 'error'
    // Profile / progression
    xp:         0,
    level:      1,
    // Wallet (cached)
    wallet:     null,     // { stamps, coupons, cashback, memberships }
    // UI
    activeTab:  'explore',
  };

  #listeners = new Map();   // key → Set<fn>

  get(key) {
    return this.#state[key];
  }

  set(key, value) {
    if (this.#state[key] === value) return;
    this.#state[key] = value;
    const fns = this.#listeners.get(key);
    if (fns) fns.forEach(fn => fn(value));
  }

  patch(obj) {
    Object.entries(obj).forEach(([k, v]) => this.set(k, v));
  }

  on(key, fn) {
    if (!this.#listeners.has(key)) this.#listeners.set(key, new Set());
    this.#listeners.get(key).add(fn);
    return () => this.off(key, fn);   // returns unsubscribe fn
  }

  off(key, fn) {
    this.#listeners.get(key)?.delete(fn);
  }

  // Snapshot for debugging
  snapshot() { return { ...this.#state }; }
}

export const store = new Store();

// ── XP helpers ────────────────────────────────────────────────────────────
const XP_THRESHOLDS = [0, 200, 500, 1000, 2000, 3500, 5500, 8000, 11500, 16000, 22000];

export function xpToLevel(xp) {
  for (let i = XP_THRESHOLDS.length - 1; i >= 0; i--) {
    if (xp >= XP_THRESHOLDS[i]) return i + 1;
  }
  return 1;
}

export function levelProgress(xp) {
  const lvl = xpToLevel(xp) - 1;
  const lo  = XP_THRESHOLDS[lvl] ?? 0;
  const hi  = XP_THRESHOLDS[lvl + 1] ?? lo + 1000;
  return { pct: ((xp - lo) / (hi - lo)) * 100, next: hi, level: lvl + 1 };
}
