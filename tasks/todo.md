# qrevents Hunt — Production Repo Build Plan

## Status Legend
- [x] Done
- [-] In Progress
- [ ] Pending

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
