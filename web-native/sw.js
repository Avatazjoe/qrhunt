// sw.js — qrevents Hunt Service Worker v2
const CACHE   = 'qrevents-hunt-v2';
const TILES   = 'qrevents-tiles-v1';
const API_C   = 'qrevents-api-v1';

const SHELL = [
  '/',
  '/index.html',
  '/offline.html',
  '/css/app.css',
  '/src/app.js',
  '/src/api.js',
  '/src/store.js',
  '/src/geo.js',
  '/src/ws.js',
  '/src/pages/auth.js',
  '/src/pages/explore.js',
  '/src/pages/ar.js',
  '/src/pages/wallet.js',
  '/src/pages/profile.js',
  '/src/pages/routes.js',
  '/src/pages/quests.js',
  '/src/components/nav.js',
  '/src/components/hud.js',
  '/src/components/anchor-sheet.js',
  '/src/components/toast.js',
  '/manifest.webmanifest',
  '/assets/icons/icon-192.png',
  '/assets/icons/icon-512.png',
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  const keep = [CACHE, TILES, API_C];
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => !keep.includes(k)).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const { url, method } = e.request;
  if (method !== 'GET') return;
  const u = new URL(url);

  // Map tiles → stale-while-revalidate
  if (u.hostname.includes('cartocdn.com') || u.hostname.includes('tile.openstreetmap')) {
    e.respondWith(swr(e.request, TILES)); return;
  }
  // API → network-first, offline JSON fallback
  if (u.pathname.startsWith('/api/') || u.pathname.startsWith('/ws/')) {
    e.respondWith(netFirst(e.request, API_C)); return;
  }
  // Shell → cache-first, offline.html fallback for navigation
  e.respondWith(cacheFirst(e.request));
});

// Push notifications
self.addEventListener('push', e => {
  if (!e.data) return;
  let d; try { d = e.data.json(); } catch { d = { title: 'qrevents Hunt', body: e.data.text() }; }
  e.waitUntil(self.registration.showNotification(d.title || 'qrevents Hunt', {
    body: d.body || '', icon: '/assets/icons/icon-192.png',
    badge: '/assets/icons/icon-192.png', data: d.data || {},
    tag: d.tag || 'qrevents', vibrate: [200, 100, 200],
  }));
});

self.addEventListener('notificationclick', e => {
  e.notification.close();
  const route = e.notification.data?.route || '/#/explore';
  e.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
      for (const c of list) { if ('focus' in c) { c.focus(); c.navigate(route); return; } }
      return clients.openWindow(route);
    })
  );
});

// ── Strategies ─────────────────────────────────────────────────────────────
async function cacheFirst(req) {
  const cached = await caches.match(req);
  if (cached) return cached;
  try {
    const res = await fetch(req);
    if (res.ok) (await caches.open(CACHE)).put(req, res.clone());
    return res;
  } catch {
    // Navigation request → serve offline page
    if (req.mode === 'navigate') return caches.match('/offline.html');
    return new Response('', { status: 503 });
  }
}

async function netFirst(req, cacheName) {
  try {
    const res = await fetch(req);
    if (res.ok) (await caches.open(cacheName)).put(req, res.clone());
    return res;
  } catch {
    const cached = await caches.match(req);
    return cached ?? new Response(
      JSON.stringify({ error: 'offline', message: 'No network connection' }),
      { status: 503, headers: { 'Content-Type': 'application/json' } }
    );
  }
}

async function swr(req, cacheName) {
  const cache  = await caches.open(cacheName);
  const cached = await cache.match(req);
  const net    = fetch(req).then(r => { if (r.ok) cache.put(req, r.clone()); return r; }).catch(() => null);
  return cached ?? await net;
}
