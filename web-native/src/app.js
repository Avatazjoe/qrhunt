// src/app.js — boot, router, auth guard, PWA install
import { auth, api } from './api.js';
import { store, levelProgress } from './store.js';
import { initHUD } from './components/hud.js';
import { initAnchorSheet } from './components/anchor-sheet.js';
import { renderNav } from './components/nav.js';
import { wsConnect, wsDisconnect } from './ws.js';

const AUTH_ROUTES = new Set(['login', 'register']);

// ── Router ─────────────────────────────────────────────────────────────────
export const router = {
  _destroy: null,

  go(route) {
    history.pushState({}, '', `#/${route}`);
    this._render(route);
  },

  _render(route) {
    const view = document.getElementById('view');
    if (!view) return;

    const isAuth = auth.isAuthenticated();
    if (!isAuth && !AUTH_ROUTES.has(route)) { this._render('login'); return; }
    if (isAuth  &&  AUTH_ROUTES.has(route)) { this._render('explore'); return; }

    this._destroy?.();
    this._destroy = null;

    const inApp = !AUTH_ROUTES.has(route);
    document.getElementById('bottom-nav')?.classList.toggle('hidden', !inApp);
    document.getElementById('top-hud')?.classList.toggle('hidden', !inApp);

    store.set('activeTab', route);
    view.innerHTML = '';
    const page = document.createElement('div');
    page.className = 'page';
    view.appendChild(page);
    _loadPage(route, page);
  },
};

async function _loadPage(route, container) {
  switch (route) {
    case 'login':    { const m = await import('./pages/auth.js');    m.renderLogin(container);    break; }
    case 'register': { const m = await import('./pages/auth.js');    m.renderRegister(container); break; }
    case 'explore':  { const m = await import('./pages/explore.js'); router._destroy = m.destroyExplore; m.renderExplore(container); break; }
    case 'quests':   { const m = await import('./pages/quests.js');  m.renderQuests(container);   break; }
    case 'routes':   { const m = await import('./pages/routes.js');  m.renderRoutes(container);   break; }
    case 'ar':       { const m = await import('./pages/ar.js');      m.renderAR(container);       break; }
    case 'wallet':   { const m = await import('./pages/wallet.js');  m.renderWallet(container);   break; }
    case 'profile':  { const m = await import('./pages/profile.js'); m.renderProfile(container);  break; }
    default:
      container.innerHTML = `<div style="display:flex;height:100%;align-items:center;justify-content:center;color:var(--text-2)">404 — page not found</div>`;
  }
}

// ── Boot ───────────────────────────────────────────────────────────────────
async function boot() {
  // Service Worker
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' })
      .catch(err => console.warn('[SW]', err));
  }

  // Persistent chrome
  renderNav(document.getElementById('bottom-nav'));
  initHUD();
  initAnchorSheet();

  // Navigation events (replaces direct router imports in page modules)
  window.addEventListener('qr:navigate', e => router.go(e.detail));

  // Browser back/forward
  window.addEventListener('popstate', () => router._render(_routeFromHash()));

  // Forced logout from API client (unrecoverable 401)
  window.addEventListener('auth:logout', () => { wsDisconnect(); router.go('login'); });

  // Load profile if authenticated
  if (auth.isAuthenticated()) {
    wsConnect();
    api.get('/users/me/').then(({ data, ok }) => {
      if (ok) { store.set('user', data); store.set('xp', data.profile?.xp ?? 0); }
    });
  }

  // PWA install banner
  _initInstallBanner();

  // Initial route
  router._render(_routeFromHash());

  // Hide splash
  const splash = document.getElementById('splash');
  splash?.classList.add('hidden');
  setTimeout(() => splash?.remove(), 450);
}

function _routeFromHash() {
  return (window.location.hash.replace(/^#\/?/, '') || 'explore').split('?')[0];
}

function _initInstallBanner() {
  let _deferred = null;
  const banner  = document.getElementById('install-prompt');
  if (!banner || sessionStorage.getItem('installDismissed')) return;

  window.addEventListener('beforeinstallprompt', e => {
    e.preventDefault();
    _deferred = e;
    banner.classList.add('show');
  });

  banner.querySelector('#install-btn')?.addEventListener('click', async () => {
    if (!_deferred) return;
    _deferred.prompt();
    await _deferred.userChoice;
    _deferred = null;
    banner.classList.remove('show');
  });

  banner.querySelector('#install-dismiss')?.addEventListener('click', () => {
    banner.classList.remove('show');
    sessionStorage.setItem('installDismissed', '1');
  });

  window.addEventListener('appinstalled', () => { banner.classList.remove('show'); });
}

boot();
