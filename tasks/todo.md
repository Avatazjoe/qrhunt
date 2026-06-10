# qrevents Hunt — Production Repo Build Plan

## Status Legend
- [x] Done
- [x] In Progress
- [x] Pending

---

## Phase 1: Project Scaffold & Config
- [x] Directory structure
- [x] tasks/todo.md + tasks/lessons.md
- [x] .gitignore
- [x] .env.example
- [x] Makefile

## Phase 2: Backend — Django
- [x] requirements/base.txt + dev.txt + prod.txt
- [x] config/settings/base.py
- [x] config/settings/development.py
- [x] config/settings/production.py
- [x] config/urls.py
- [x] config/asgi.py (Channels)
- [x] config/wsgi.py
- [x] config/celery.py
- [x] apps/core/ (base models, permissions, utils, geospatial)
- [x] apps/users/ (User model, JWT auth, profile)
- [x] apps/businesses/ (Business model, locations)
- [x] apps/anchors/ (Anchor + PostGIS, nearby query)
- [x] apps/rewards/ (Reward claiming with atomic transactions)
- [x] apps/loyalty/ (Stamps, coupons, cashback, memberships)
- [x] apps/routes/ (Sequential quest chains)
- [x] apps/stories/ (Narrative fragments)
- [x] apps/quests/ (Quest system)
- [x] apps/notifications/ (OneSignal integration + Celery tasks)
- [x] apps/analytics/ (Event tracking, heatmaps)
- [x] consumers/location.py (WebSocket — user location)
- [x] consumers/events.py (WebSocket — nearby anchors broadcast)
- [x] manage.py
- [x] Dockerfile
- [x] entrypoint.sh

## Phase 3: Web Assets
- [x] web/map/index.html (Production map — from prototype)
- [x] web/ar/index.html (AR.js + A-Frame WebAR scene)
- [x] web/ar/js/ar-engine.js
- [x] web/ar/css/ar-styles.css

## Phase 4: Flutter Mobile App
- [x] pubspec.yaml
- [x] lib/main.dart
- [x] lib/core/ (config, network, theme, utils, storage)
- [x] lib/features/auth/ (login, register, JWT)
- [x] lib/features/explore/ (map screen, anchor markers, nearby)
- [x] lib/features/ar/ (WebView with AR.js scene)
- [x] lib/features/wallet/ (stamps, coupons, cashback, memberships)
- [x] lib/features/profile/ (XP, badges, settings)
- [x] lib/shared/ (models, widgets, providers)
- [x] android/app/src/main/AndroidManifest.xml

## Phase 5: Infrastructure
- [x] docker-compose.yml (dev)
- [x] docker-compose.prod.yml (production)
- [x] nginx/nginx.conf
- [x] nginx/Dockerfile
- [x] README.md

---

## Review Notes
- PostGIS spatial queries use ST_DWithin for radius filtering
- Reward claiming uses select_for_update() to prevent race conditions
- WebSocket consumers use Redis channel layers
- JWT tokens: access=15min, refresh=7days
- OneSignal triggers are Celery async tasks
- AR.js scene is served from Django and loaded in Flutter WebView
- NGINX handles SSL termination + static files + WebSocket upgrade

## Architecture Decisions
1. Flutter WebView for AR (AR.js requires browser APIs)
2. flutter_map (not Google Maps) per spec — OpenStreetMap + Leaflet
3. Riverpod for state management (predictable, testable)
4. DRF ViewSets with custom actions for complex endpoints
5. GeoHash-based spatial partitioning for query optimization
6. Redis channel groups by geohash for scalable WebSocket broadcast

## Phase 6: Web-Native PWA
- [x] web-native/index.html (app shell)
- [x] web-native/manifest.webmanifest (PWA manifest)
- [x] web-native/sw.js (Service Worker — cache-first shell, network-first API, push)
- [x] web-native/offline.html (offline fallback)
- [x] web-native/css/app.css (full design system — 500+ lines)
- [x] web-native/src/app.js (boot, router, qr:navigate events, PWA install)
- [x] web-native/src/api.js (JWT fetch client with silent refresh)
- [x] web-native/src/store.js (reactive state — EventTarget-based)
- [x] web-native/src/geo.js (GPS, Haversine, geofence helpers)
- [x] web-native/src/ws.js (WebSocket manager with reconnect backoff)
- [x] web-native/src/pages/auth.js (login + register)
- [x] web-native/src/pages/explore.js (Leaflet map, GPS, anchor markers)
- [x] web-native/src/pages/ar.js (AR iframe wrapper, camera permission, bridge)
- [x] web-native/src/pages/wallet.js (stamps, coupons, cashback, memberships)
- [x] web-native/src/pages/profile.js (XP, badges, leaderboard, faction picker)
- [x] web-native/src/pages/routes.js (route chains with live checkpoint check-in)
- [x] web-native/src/pages/quests.js (daily/weekly/event/faction quests)
- [x] web-native/src/components/nav.js (5-tab bottom nav, qr:navigate events)
- [x] web-native/src/components/hud.js (GPS dot + XP bar)
- [x] web-native/src/components/anchor-sheet.js (claim drawer, distance gate)
- [x] web-native/src/components/toast.js
- [x] web-native/assets/icons/ (generated 192px + 512px PNG)
- [x] web-native/nginx.conf (standalone NGINX config for PWA)
- [x] web-native/generate_icons.py
- [x] web-native/README.md
- [x] nginx/nginx.conf updated — serves web-native from /
- [x] docker-compose.prod.yml updated — mounts web-native into NGINX
- [x] DEPLOYMENT.md §21 — web-native deployment guide
- [x] Makefile — web-native targets added
- [x] Circular import audit passed (qr:navigate event pattern)
- [x] All 113 files verified present

## Phase 7: Architectural Review Fixes
- [x] apps/organizations/ — Organization + OrganizationMember (SaaS tenant layer)
- [x] apps/campaigns/    — Campaign (aggregate root) + CampaignAnchor + expire task
- [x] apps/assets/       — Asset catalog (centralises scattered asset_url fields)
- [x] apps/events/       — GameEvent (immutable domain log) + emit task + fan-out
- [x] apps/rewards/      — Reward catalog + RewardIssuance (was empty placeholder)
- [x] anchors/models.py  — +campaign FK, +asset FK, +city, +country, +capabilities
- [x] businesses/models.py — +organization FK
- [x] analytics/tasks.py — +consume_game_event consumer
- [x] loyalty/tasks.py   — +consume_game_event consumer (quest progress fan-out)
- [x] anchors/views.py   — emit_game_event instead of track_event
- [x] anchors/serializers.py — expose campaign, city, country, capabilities
- [x] anchors/admin.py   — show campaign, city, country in list
- [x] businesses/admin.py — show organization in list
- [x] config/settings/base.py — register 4 new apps
- [x] config/urls.py     — 5 new API routes
- [x] seed_lavapies.py   — full Org→Campaign→Anchor hierarchy
- [x] conftest.py        — org, campaign, asset fixtures
- [x] organizations/tests/test_models.py — 20 tests covering all new models
- [x] tasks/lessons.md   — L-016 through L-022
