// src/api.js — JWT-authenticated fetch client with silent token refresh
// All API calls in the app go through `api.get()`, `api.post()`, etc.

const BASE = window.__API_BASE__ || 'https://api.qrevents.app/api/v1';

// ── Token storage (localStorage — survives page reload in PWA) ────────────
const TOKEN_KEY   = 'qr_access';
const REFRESH_KEY = 'qr_refresh';

export const tokens = {
  get access()  { return localStorage.getItem(TOKEN_KEY)   || ''; },
  get refresh() { return localStorage.getItem(REFRESH_KEY) || ''; },
  set(access, refresh) {
    localStorage.setItem(TOKEN_KEY,   access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
  hasAccess()  { return !!localStorage.getItem(TOKEN_KEY); },
  hasRefresh() { return !!localStorage.getItem(REFRESH_KEY); },
};

// ── Internal fetch with auth header ──────────────────────────────────────
let _refreshing = null;   // promise guard — prevents concurrent refresh calls

async function _fetch(path, options = {}, retry = true) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };
  if (tokens.access) headers['Authorization'] = `Bearer ${tokens.access}`;

  const response = await fetch(BASE + path, { ...options, headers });

  // Silent token refresh on 401
  if (response.status === 401 && retry && tokens.hasRefresh()) {
    if (!_refreshing) {
      _refreshing = _doRefresh().finally(() => { _refreshing = null; });
    }
    const ok = await _refreshing;
    if (ok) return _fetch(path, options, false);   // retry once with new token
    // refresh failed → force logout
    tokens.clear();
    window.dispatchEvent(new Event('auth:logout'));
    throw new Error('Session expired. Please log in again.');
  }

  return response;
}

async function _doRefresh() {
  try {
    const r = await fetch(BASE + '/users/token/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: tokens.refresh }),
    });
    if (!r.ok) return false;
    const data = await r.json();
    tokens.set(data.access, data.refresh ?? undefined);
    return true;
  } catch {
    return false;
  }
}

// ── Parse response — always returns { data, ok, status } ─────────────────
async function _parse(response) {
  let data;
  const ct = response.headers.get('content-type') || '';
  try {
    data = ct.includes('application/json') ? await response.json() : await response.text();
  } catch {
    data = null;
  }
  return { data, ok: response.ok, status: response.status };
}

// ── Public API ────────────────────────────────────────────────────────────
export const api = {
  async get(path, params) {
    const url = params
      ? path + '?' + new URLSearchParams(params).toString()
      : path;
    return _parse(await _fetch(url));
  },

  async post(path, body) {
    return _parse(await _fetch(path, {
      method: 'POST',
      body: JSON.stringify(body),
    }));
  },

  async patch(path, body) {
    return _parse(await _fetch(path, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }));
  },

  async delete(path) {
    return _parse(await _fetch(path, { method: 'DELETE' }));
  },
};

// ── Auth helpers ──────────────────────────────────────────────────────────
export const auth = {
  async login(email, password) {
    const { data, ok } = await api.post('/users/login/', { email, password });
    if (ok) tokens.set(data.access, data.refresh);
    return { data, ok };
  },

  async register(email, username, password, password_confirm) {
    return api.post('/users/register/', { email, username, password, password_confirm });
  },

  async logout() {
    try {
      if (tokens.hasRefresh()) {
        await api.post('/users/logout/', { refresh: tokens.refresh });
      }
    } catch { /* best-effort */ }
    tokens.clear();
    window.dispatchEvent(new Event('auth:logout'));
  },

  isAuthenticated() { return tokens.hasAccess(); },
};
