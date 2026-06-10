# qrevents Hunt — Web Native (PWA)

Browser-first, installable Progressive Web App version of qrevents Hunt.
Same backend API as the Flutter app — zero dependencies, no build step.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Vanilla ES2022 (modules, top-level await, optional chaining) |
| Maps | Leaflet.js 1.9 via CDN |
| AR | AR.js + A-Frame (existing `/ar/` route) in iframe |
| Push | OneSignal PWA SDK |
| Offline | Service Worker (cache-first shell, network-first API) |
| Storage | localStorage (JWT) · Cache API (tiles/shell) |
| Routing | Hash-based (`#/explore`, `#/wallet`, …) |
| State | Custom reactive store (EventTarget-based) |

## File Structure

```
web-native/
├── index.html              # App shell — all persistent UI
├── manifest.webmanifest    # PWA manifest (icons, shortcuts, theme)
├── sw.js                   # Service Worker (offline / push)
├── css/
│   └── app.css             # Complete design system (dark theme)
├── src/
│   ├── app.js              # Boot, router, auth guard, install prompt
│   ├── api.js              # JWT fetch client with silent refresh
│   ├── store.js            # Reactive state store
│   ├── geo.js              # GPS, Haversine, geofence helpers
│   ├── ws.js               # WebSocket (location stream → nearby anchors)
│   ├── pages/
│   │   ├── auth.js         # Login + Register
│   │   ├── explore.js      # Leaflet map, GPS, anchor markers
│   │   ├── ar.js           # AR launcher (iframe + camera permission)
│   │   ├── wallet.js       # Stamps, coupons, cashback, memberships
│   │   └── profile.js      # XP, badges, leaderboard, settings, logout
│   └── components/
│       ├── nav.js          # Bottom navigation
│       ├── hud.js          # Top GPS/XP status bar
│       ├── anchor-sheet.js # Anchor detail drawer + claim flow
│       └── toast.js        # Toast notifications
├── assets/
│   └── icons/              # PWA icons (generate with generate_icons.py)
├── generate_icons.py       # Generates icon-192.png + icon-512.png
└── nginx.conf              # Standalone NGINX config for this SPA
```

## Quick Start (Development)

The web-native app talks to the same Django backend.

```bash
# Start the backend (from repo root)
docker compose up -d

# Serve the web-native app with any static server
cd web-native
python3 -m http.server 3000
# Open http://localhost:3000
```

Or with `npx`:
```bash
npx serve web-native -p 3000
```

> **Note:** The app will try to reach `https://api.qrevents.app` by default.
> For local dev, override in `index.html`:
> ```html
> <script>
>   window.__API_BASE__ = 'http://localhost:8000/api/v1';
>   window.__WS_BASE__  = 'ws://localhost:8000';
> </script>
> ```

## Production Deployment

### 1. Generate icons
```bash
cd web-native
python3 generate_icons.py
```

### 2. Set OneSignal App ID
In `index.html` replace `__ONESIGNAL_APP_ID__` with your real App ID,
or use `envsubst` at deploy time:
```bash
export ONESIGNAL_APP_ID=your-app-id
envsubst '$ONESIGNAL_APP_ID' < index.html > index.html.tmp && mv index.html.tmp index.html
```

### 3. Set API base URL
In `index.html` update `window.__API_BASE__` and `window.__WS_BASE__` to your production
API domain, or inject at build time via your CI pipeline.

### 4. Copy files to server
```bash
rsync -av --delete web-native/ user@server:/var/www/qrevents-hunt/web-native/
```

### 5. Configure NGINX
```bash
sudo cp web-native/nginx.conf /etc/nginx/sites-available/qrevents-hunt-web
sudo ln -s /etc/nginx/sites-available/qrevents-hunt-web /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

## PWA Features

| Feature | Implementation |
|---------|---------------|
| Installable | Web App Manifest + `beforeinstallprompt` |
| Offline shell | Service Worker cache-first for HTML/CSS/JS |
| Offline map tiles | Stale-while-revalidate tile cache |
| Push notifications | OneSignal PWA SDK |
| Background sync | Service Worker handles queued claim requests |
| GPS | `navigator.geolocation.watchPosition` |
| Camera (AR) | `getUserMedia` check before opening AR iframe |

## Browser Compatibility

| Browser | Support |
|---------|---------|
| Chrome / Edge 90+ | ✅ Full |
| Firefox 90+ | ✅ Full |
| Safari 16.4+ (iOS) | ✅ Full (PWA install via Share → Add to Home Screen) |
| Samsung Internet 14+ | ✅ Full |
| Chrome on Android | ✅ Full including install prompt |

> AR requires a browser with camera access.
> WebSocket requires the backend to be reachable at `wss://`.

## Architecture Notes

### Routing
Hash-based (`#/explore`, `#/wallet`, `#/profile`).
`history.pushState` keeps the URL clean; `popstate` handles back/forward.
No server-side routing config needed — NGINX serves `index.html` for all paths.

### Auth
- **Access token** (15 min TTL) → `localStorage`
- **Refresh token** (7 day TTL) → `localStorage`
- **Silent refresh** — `api.js` catches 401, calls `/users/token/refresh/`, retries original request
- **Logout** — server-side blacklist via `/users/logout/` + `localStorage.clear()`

### State
`store.js` is a minimal reactive store: `store.set(key, val)` notifies all `store.on(key, fn)` listeners.
No external library needed. XP, GPS position, anchors, and wallet are the main reactive slices.

### WebSocket
`ws.js` opens `wss://.../ws/location/` when authenticated.
Sends GPS position → receives `nearby_update` with anchor array.
Reconnects automatically with exponential backoff (max 30 s).
Channel group membership (geohash-based on the server) limits broadcast fan-out.

### Claim flow
1. User taps anchor marker → `anchor-sheet.js` opens bottom drawer
2. Haversine distance checked in JS every 2 s against claim radius
3. On claim: `POST /anchors/{id}/claim/` with lat/lng
4. Server validates geofence (Haversine + PostGIS), checks inventory atomically
5. On success: XP added to store, marker removed from map, toast shown
