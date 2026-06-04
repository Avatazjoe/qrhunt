# qrevents Hunt 🗺

**Geospatial Urban Exploration Platform with WebAR**

Transform real neighbourhoods into interactive digital environments. Users explore by walking through real locations and discovering geolocated rewards, gift cards, cultural quests, lore fragments, collectibles, and business promotions.

Initial deployment target: **Lavapiés, Madrid**.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                          │
│  Flutter Mobile App        Web Map + WebAR (AR.js/A-Frame)  │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTPS / WSS
┌──────────────────────────▼──────────────────────────────────┐
│                    NGINX (SSL + Proxy)                        │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│            Django + Daphne (ASGI / WebSocket)                │
│  REST API (DRF)    WebSocket Consumers    Celery Tasks        │
└────────┬─────────────────┬────────────────────┬─────────────┘
         │                 │                    │
   ┌─────▼─────┐    ┌──────▼─────┐    ┌────────▼────────┐
   │ PostgreSQL│    │   Redis     │    │   MinIO (S3)    │
   │ + PostGIS │    │(Cache/Queue)│    │ (Assets/Media)  │
   └───────────┘    └────────────┘    └─────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Mobile Frontend | Flutter 3.22+ |
| WebAR | AR.js + A-Frame + Three.js |
| Maps | OpenStreetMap + flutter_map / Leaflet.js |
| Backend | Django 4.2 + Django REST Framework |
| Realtime | Django Channels 4 (WebSocket) |
| Database | PostgreSQL 16 + PostGIS 3.4 |
| Authentication | JWT (SimpleJWT) |
| Task Queue | Celery + Redis |
| Push Notifications | OneSignal |
| File Storage | MinIO (S3-compatible) |
| Reverse Proxy | NGINX 1.27 |
| Containerisation | Docker + Docker Compose |

---

## Quick Start (Development)

### Prerequisites

- Docker + Docker Compose v2
- Flutter SDK 3.22+
- Python 3.12+

### 1. Clone and configure

```bash
git clone https://github.com/qrevents/hunt.git
cd qrevents-hunt
cp .env.example .env
# Edit .env with your secrets
```

### 2. Start the backend stack

```bash
make up
# or
docker compose up --build
```

Services started:
- **Backend API** → http://localhost:8000
- **Django Admin** → http://localhost:8000/admin (admin@qrevents.app / changeme)
- **API Docs** → http://localhost:8000/api/v1/schema/swagger-ui/
- **Map UI** → http://localhost:8000/map/
- **WebAR** → http://localhost:8000/ar/
- **MinIO Console** → http://localhost:9001 (minioadmin / minioadmin)

### 3. Initialise storage

```bash
make minio-init
```

### 4. Run the Flutter app

```bash
make mobile-deps
make mobile-run
```

---

## API Reference

Base URL: `https://api.qrevents.app/api/v1/`

### Authentication

```http
POST /users/login/
{ "email": "user@example.com", "password": "..." }

→ { "access": "<JWT>", "refresh": "<JWT>", "user": {...} }
```

All protected endpoints require:
```http
Authorization: Bearer <access_token>
```

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/anchors/nearby/?lat=40.41&lng=-3.70&radius=200` | Nearby anchors for AR/map |
| `POST` | `/anchors/{id}/claim/` | Claim a reward (geofenced) |
| `GET` | `/loyalty/wallet/` | Stamps, coupons, cashback, memberships |
| `POST` | `/loyalty/coupons/redeem/` | Redeem a coupon at a venue |
| `GET` | `/routes/` | All active routes |
| `POST` | `/routes/{id}/complete_checkpoint/` | Mark a route checkpoint done |
| `GET` | `/stories/` | Cultural lore fragments |
| `GET` | `/quests/` | Active quests |
| `GET` | `/users/me/` | Current user profile + XP |
| `GET` | `/users/leaderboard/` | Top 20 users by XP |

### WebSocket

```
wss://api.qrevents.app/ws/location/   # Stream GPS, receive nearby anchors
wss://api.qrevents.app/ws/events/     # Receive real-time anchor activations
```

**Location message:**
```json
{ "lat": 40.4123, "lng": -3.7038 }
```

**Server response:**
```json
{ "type": "nearby_update", "nearby_count": 3, "anchors": [...] }
```

---

## Gameplay System

### Anchor Types

| Type | Description |
|------|-------------|
| `reward` | Gift cards, discounts — claim within radius |
| `lore` | Cultural story fragments |
| `route_checkpoint` | Waypoint in a sequential route |
| `faction_node` | Faction-specific interaction point |
| `collectible` | Digital artefact to collect |
| `loyalty_stamp` | Issues a stamp on a business card |
| `coupon_dispenser` | Issues a one-time coupon |
| `membership_gate` | Requires active membership |
| `referral_point` | Activates a referral reward |

### XP Sources

| Action | XP |
|--------|----|
| Walk 100m | +5 |
| Anchor discovered | +10 |
| Anchor claimed | +20 |
| Route completed | +100–500 |
| Quest completed | +50 |
| Referral | +100 |

### Rarity System

`common → uncommon → rare → epic → legendary`

Higher rarity = more XP, scarcer inventory, pulsing AR glow.

---

## Reward / Loyalty Engine

### Stamp Cards
- Configurable per business (e.g. "5 beers → 1 free")
- Double-stamp windows (e.g. Tue 17:00–19:00)
- Auto-completes and resets

### Coupons
- HMAC-safe random codes
- Single-use, server-validated
- Geofenced redemption (must be inside venue)

### Cashback
- Percentage or fixed credit per visit/purchase
- Pending balance drives return visits

### Memberships
- Monthly passes (€19–€49/mo)
- Multi-venue "Cultural Pass Lavapiés"
- Auto-renew logic via Celery

---

## Project Structure

```
qrevents-hunt/
├── backend/                # Django API
│   ├── apps/
│   │   ├── users/          # Auth, profiles, XP progression
│   │   ├── businesses/     # Business entities + geospatial
│   │   ├── anchors/        # Core gameplay entity (PostGIS)
│   │   ├── rewards/        # Reward types
│   │   ├── loyalty/        # Stamps, coupons, cashback, memberships
│   │   ├── routes/         # Sequential quest chains
│   │   ├── stories/        # Cultural narrative fragments
│   │   ├── quests/         # Gamification quests
│   │   ├── notifications/  # OneSignal push + Celery tasks
│   │   └── analytics/      # Event tracking, daily metrics
│   ├── consumers/          # WebSocket (GPS stream, anchor broadcast)
│   └── config/             # Settings, URLs, ASGI, Celery
│
├── mobile/                 # Flutter app
│   └── lib/
│       ├── core/           # Config, networking, theme
│       ├── features/       # Auth, Explore, AR, Wallet, Profile
│       └── shared/         # Providers, widgets, models
│
├── web/
│   ├── ar/                 # AR.js + A-Frame WebAR scene
│   └── map/                # Leaflet.js production map UI
│
├── nginx/                  # NGINX reverse proxy
├── docker-compose.yml      # Dev stack
├── docker-compose.prod.yml # Production stack
├── Makefile                # Developer shortcuts
└── tasks/                  # Planning docs
    ├── todo.md
    └── lessons.md
```

---

## Production Deployment (Oracle Cloud / Any VPS)

### 1. Server setup

```bash
# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# Clone repo
git clone https://github.com/qrevents/hunt.git /opt/qrevents-hunt
cd /opt/qrevents-hunt
cp .env.production.example .env
nano .env  # replace every CHANGE_ME value
```

### 2. SSL Certificate

```bash
# DNS for api.qrevents.app must already point to this server.
sudo apt-get update && sudo apt-get install -y certbot
make ssl-init DOMAIN=api.qrevents.app CERTBOT_EMAIL=admin@qrevents.app
```

### 3. Deploy

```bash
make prod-check
make prod-deploy
```

### 4. Verify

```bash
curl https://api.qrevents.app/health/
# → OK
```

---

## Development Commands

```bash
make up              # Start all dev services
make shell           # Django shell
make migrate         # Run migrations
make test            # Run backend tests (pytest)
make lint            # Flake8 + mypy
make format          # Black + isort
make logs            # Follow all logs
make mobile-run      # Run Flutter app
make mobile-build-apk  # Build release APK
```

---

## Security

- JWT access tokens: 15-minute lifetime with silent refresh
- Reward claims: `select_for_update()` atomic transactions prevent race conditions
- Coupon codes: `secrets.token_urlsafe(16)` — server-validated on redemption
- Geofence validation: server-side Haversine distance check (not client-trust)
- Rate limiting: NGINX (60 req/min API, 10/min auth, 20/hour claim)
- Admin: IP-restricted in NGINX (private/VPN only)
- CSRF + HSTS + security headers in production

---

## Contributing

1. Branch from `main`
2. Run `make lint` before committing
3. Write tests for any new endpoint
4. Update `tasks/todo.md` and `tasks/lessons.md` as needed

---

## License

Proprietary — © 2026 qrevents. All rights reserved.
