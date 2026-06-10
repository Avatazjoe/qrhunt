# qrevents Hunt — Deployment Guide

> **Audience:** This document is written for AI agents and senior engineers executing
> an unattended or semi-attended production deployment. Every step includes the exact
> command to run, the expected output or exit code, and an explicit failure condition
> with a remediation action. Follow steps in order. Do not skip verification steps.

---

## Table of Contents

1. [Prerequisites Checklist](#1-prerequisites-checklist)
2. [Repository Layout](#2-repository-layout)
3. [Server Provisioning (Oracle Cloud)](#3-server-provisioning-oracle-cloud)
4. [DNS Configuration](#4-dns-configuration)
5. [Environment File](#5-environment-file)
6. [SSL Certificate](#6-ssl-certificate)
7. [NGINX Domain Configuration](#7-nginx-domain-configuration)
8. [Docker Production Deploy](#8-docker-production-deploy)
9. [Database Bootstrap](#9-database-bootstrap)
10. [MinIO Storage Bootstrap](#10-minio-storage-bootstrap)
11. [Seed Initial Data](#11-seed-initial-data)
12. [Smoke Tests](#12-smoke-tests)
13. [Flutter Mobile Build](#13-flutter-mobile-build)
14. [OneSignal Push Setup](#14-onesignal-push-setup)
15. [Monitoring & Alerts](#15-monitoring--alerts)
16. [Scheduled Maintenance](#16-scheduled-maintenance)
17. [Rollback Procedure](#17-rollback-procedure)
18. [Environment Variable Reference](#18-environment-variable-reference)
19. [Common Failure Modes](#19-common-failure-modes)
20. [Agent Decision Tree](#20-agent-decision-tree)

---

## 1. Prerequisites Checklist

Verify every item before proceeding. A missing prerequisite will cause failures in
later steps that are hard to diagnose.

| # | Requirement | Verify command | Expected result |
|---|-------------|----------------|-----------------|
| 1 | Ubuntu 22.04 or 24.04 server | `lsb_release -rs` | `22.04` or `24.04` |
| 2 | Docker ≥ 25.0 | `docker --version` | `Docker version 25.x.x` |
| 3 | Docker Compose v2 ≥ 2.24 | `docker compose version` | `Docker Compose version v2.24.x` |
| 4 | Git | `git --version` | `git version 2.x` |
| 5 | curl | `curl --version` | any output |
| 6 | 4 GB RAM minimum | `free -h \| grep Mem` | `Mem: 4.0Gi` or higher |
| 7 | 40 GB disk minimum | `df -h /` | `Avail` ≥ 25G |
| 8 | Port 80 open inbound | `ss -tlnp \| grep :80` | empty (nothing else bound) |
| 9 | Port 443 open inbound | `ss -tlnp \| grep :443` | empty |
| 10 | Domain A record resolves to server IP | `dig +short api.qrevents.app` | server's public IP |

**Install Docker if missing:**
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
docker run --rm hello-world          # must print "Hello from Docker!"
```

---

## 2. Repository Layout

After cloning, the repo has this structure. Understand it before proceeding.

```
qrevents-hunt/
├── backend/                  # Django API (Python)
│   ├── apps/                 # All Django apps
│   ├── config/               # Settings, URLs, ASGI, Celery
│   ├── consumers/            # WebSocket consumers
│   ├── Dockerfile            # Multi-stage: development | production
│   └── entrypoint.sh         # Waits for DB/Redis, migrates, starts Daphne
│
├── mobile/                   # Flutter app
│   ├── lib/                  # Dart source
│   ├── android/              # Android build files
│   └── ios/                  # iOS build files + Podfile
│
├── web/
│   ├── ar/                   # AR.js + A-Frame WebAR scene
│   └── map/                  # Leaflet.js production map UI
│
├── nginx/
│   ├── nginx.conf            # Production NGINX config
│   └── Dockerfile
│
├── docker-compose.yml        # Development stack
├── docker-compose.prod.yml   # Production stack (use this)
├── .env.example              # Template — copy to .env
└── Makefile                  # Developer shortcuts
```

---

## 3. Server Provisioning (Oracle Cloud)

> Skip this section if the server already exists. Jump to §4.

### 3.1 Create Compute Instance

- **Shape:** VM.Standard.E4.Flex — 2 OCPU, 8 GB RAM (minimum)
- **Image:** Canonical Ubuntu 22.04 (or 24.04)
- **Boot volume:** 50 GB
- **Network:** Public subnet with public IP assigned
- **SSH key:** Upload your public key

### 3.2 Open Security List Ports

In Oracle Cloud Console → VCN → Security Lists → Add Ingress Rules:

| Source CIDR | Protocol | Port | Description |
|-------------|----------|------|-------------|
| `0.0.0.0/0` | TCP | 22 | SSH |
| `0.0.0.0/0` | TCP | 80 | HTTP (redirect to HTTPS) |
| `0.0.0.0/0` | TCP | 443 | HTTPS + WSS |

### 3.3 Allow ports in Ubuntu firewall

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

Expected output includes `Status: active` and all three ports listed as `ALLOW`.

### 3.4 System update

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo reboot
```

Wait 60 seconds for reboot, reconnect via SSH.

---

## 4. DNS Configuration

The production NGINX config hard-codes `api.qrevents.app`. If your domain differs,
see §7 before proceeding.

**Required DNS records:**

| Type | Name | Value | TTL |
|------|------|-------|-----|
| A | `api.qrevents.app` | `<SERVER_PUBLIC_IP>` | 300 |
| CNAME | `www.qrevents.app` | `api.qrevents.app` | 300 |

**Verify propagation (run from a different machine, not the server):**
```bash
dig +short api.qrevents.app
# Must return the server IP before proceeding to §6 (SSL)
```

> **AGENT NOTE:** Do not proceed to SSL issuance until DNS resolves correctly.
> Let's Encrypt HTTP-01 challenge will fail if the domain doesn't point to the server.

---

## 5. Environment File

### 5.1 Clone and configure

```bash
cd /opt
sudo git clone https://github.com/qrevents/hunt.git qrevents-hunt
sudo chown -R $USER:$USER /opt/qrevents-hunt
cd /opt/qrevents-hunt
cp .env.example .env
```

### 5.2 Generate a secret key

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Copy the output — this is `DJANGO_SECRET_KEY`.

### 5.3 Edit .env

Open `/opt/qrevents-hunt/.env` and fill in every value. The complete reference
is in §18. Minimum required values for a working deployment:

```bash
# Use a proper editor, e.g.:
nano /opt/qrevents-hunt/.env
```

Required values that have **no safe default** and **must** be set:

```dotenv
DJANGO_SECRET_KEY=<64-char random string from step 5.2>
POSTGRES_DB=qrevents_hunt
POSTGRES_USER=qrevents
POSTGRES_PASSWORD=<strong password, no special shell chars>
REDIS_PASSWORD=<strong password, no special shell chars>
MINIO_ACCESS_KEY=<alphanumeric, 8+ chars>
MINIO_SECRET_KEY=<alphanumeric, 16+ chars>
ALLOWED_HOSTS=api.qrevents.app
CORS_ALLOWED_ORIGINS=https://api.qrevents.app
CSRF_TRUSTED_ORIGINS=https://api.qrevents.app
DJANGO_SUPERUSER_EMAIL=admin@qrevents.app
DJANGO_SUPERUSER_PASSWORD=<strong password — change immediately after first login>
```

### 5.4 Verify .env is not tracked by git

```bash
git -C /opt/qrevents-hunt status
# .env must NOT appear in the output. If it does:
echo ".env" >> /opt/qrevents-hunt/.gitignore
```

---

## 6. SSL Certificate

> **Prerequisite:** DNS must resolve (§4) and ports 80/443 must be open (§3.3).

```bash
# Install certbot
sudo snap install --classic certbot
sudo ln -s /snap/bin/certbot /usr/bin/certbot

# Issue certificate (standalone — NGINX must NOT be running yet)
sudo certbot certonly --standalone \
  -d api.qrevents.app \
  --email admin@qrevents.app \
  --agree-tos \
  --non-interactive
```

**Expected output (last 3 lines):**
```
Successfully received certificate.
Certificate is saved at: /etc/letsencrypt/live/api.qrevents.app/fullchain.pem
Key is saved at:         /etc/letsencrypt/live/api.qrevents.app/privkey.pem
```

**Verify files exist:**
```bash
ls -la /etc/letsencrypt/live/api.qrevents.app/
# Must show fullchain.pem and privkey.pem
```

**If this step fails:**
- Code `Connection refused`: Port 80 is blocked — recheck §3.2 and §3.3
- Code `DNS problem`: DNS not propagated — wait and retry
- Code `Too many certificates`: Use `--force-renewal` flag

**Set up auto-renewal:**
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
# Verify
sudo certbot renew --dry-run
# Expected: "Congratulations, all simulated renewals succeeded"
```

---

## 7. NGINX Domain Configuration

> Skip if your domain is exactly `api.qrevents.app`. Otherwise follow this section.

Replace every occurrence of `api.qrevents.app` in the NGINX config:

```bash
sed -i 's/api\.qrevents\.app/YOUR_DOMAIN/g' /opt/qrevents-hunt/nginx/nginx.conf
```

Also update the SSL certificate paths accordingly:
```bash
# Lines ~77–78 in nginx/nginx.conf
ssl_certificate     /etc/letsencrypt/live/YOUR_DOMAIN/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/YOUR_DOMAIN/privkey.pem;
```

---

## 8. Docker Production Deploy

### 8.1 Build images

```bash
cd /opt/qrevents-hunt
docker compose -f docker-compose.prod.yml build --no-cache
```

Expected: Each service shows `=> exporting to image` and exits `0`.
Build time: 3–8 minutes depending on network speed.

**If build fails:**
- `failed to solve: ...GDAL...`: The PostGIS/GDAL system packages didn't install.
  Check internet connectivity from inside the container:
  ```bash
  docker run --rm ubuntu:22.04 apt-get update
  ```
- `pip install failed`: Dependency conflict — ensure `requirements/base.txt` is intact.

### 8.2 Start all services

```bash
docker compose -f docker-compose.prod.yml up -d
```

**Verify all containers are running:**
```bash
docker compose -f docker-compose.prod.yml ps
```

Expected output (all `Status` should be `running` or `healthy`):

```
NAME                     STATUS          PORTS
qrevents-db              running (healthy)
qrevents-redis           running (healthy)
qrevents-minio           running (healthy)
qrevents-backend         running (healthy)
qrevents-celery-worker   running
qrevents-celery-beat     running
qrevents-nginx           running
```

**If a container is in `Exit` or `Restarting` state:**
```bash
# Inspect the failing container's logs
docker logs qrevents-backend --tail 50
docker logs qrevents-db      --tail 50
```

Common causes and fixes listed in §19.

### 8.3 Check backend health

```bash
curl -sf http://localhost/health/
# Expected output: OK
```

```bash
curl -sf https://api.qrevents.app/health/
# Expected output: OK
# If this fails with SSL error, verify cert paths in nginx.conf
```

---

## 9. Database Bootstrap

The `entrypoint.sh` script runs `migrate` automatically when the backend
container starts. Verify it succeeded:

```bash
docker logs qrevents-backend 2>&1 | grep -E "migrate|Apply|OK|Error"
```

Expected lines include:
```
▶  Running database migrations...
  Applying contenttypes.0001_initial... OK
  ...
  Applying loyalty.0001_initial... OK
  Applying analytics.0001_initial... OK
```

**If migrations failed:**
```bash
# Run manually inside the container
docker exec qrevents-backend python manage.py migrate --verbosity=2
```

**Enable PostGIS extension (only needed once, should be automatic):**
```bash
docker exec qrevents-db psql -U $POSTGRES_USER -d $POSTGRES_DB \
  -c "CREATE EXTENSION IF NOT EXISTS postgis;"
# Expected: CREATE EXTENSION
```

**Verify PostGIS is active:**
```bash
docker exec qrevents-db psql -U $POSTGRES_USER -d $POSTGRES_DB \
  -c "SELECT PostGIS_Version();"
# Expected: something like "3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1"
```

---

## 10. MinIO Storage Bootstrap

### 10.1 Wait for MinIO to be healthy

```bash
docker compose -f docker-compose.prod.yml ps minio
# Status must be: running (healthy)
```

### 10.2 Create the storage bucket

```bash
# Configure the mc client alias
docker exec qrevents-minio mc alias set local \
  http://localhost:9000 \
  "${MINIO_ACCESS_KEY}" \
  "${MINIO_SECRET_KEY}"

# Create bucket
docker exec qrevents-minio mc mb local/${MINIO_BUCKET} --ignore-existing

# Set public read policy for assets
docker exec qrevents-minio mc anonymous set download local/${MINIO_BUCKET}
```

**Verify bucket exists:**
```bash
docker exec qrevents-minio mc ls local/
# Expected: [date] bucket  qrevents-hunt/
```

> **NOTE for agent:** The `MINIO_BUCKET` value must match what's in `.env`.
> Default is `qrevents-hunt`. Source `.env` before running these commands:
> ```bash
> source /opt/qrevents-hunt/.env
> ```

### 10.3 Upload default 3D model assets

```bash
# If you have GLB assets locally, upload them:
# docker exec -i qrevents-minio mc cp /path/to/reward.glb local/qrevents-hunt/models/

# For now, create a placeholder to confirm upload works:
echo "placeholder" | docker exec -i qrevents-minio mc pipe local/qrevents-hunt/test.txt
docker exec qrevents-minio mc ls local/qrevents-hunt/
# Expected: test.txt appears in listing
docker exec qrevents-minio mc rm local/qrevents-hunt/test.txt
```

---

## 11. Seed Initial Data

Populates Lavapiés with 5 businesses, 13 anchors (all types), 4 story fragments,
and 1 sample route for demonstration and testing.

```bash
docker exec qrevents-backend python manage.py seed_lavapies
```

**Expected output:**
```
  ✓ Seed owner user ready
  ✓ Business created: Bar Alegría
  ✓ Business created: Café del Sol
  ✓ Business created: La Taberna Roja
  ✓ Business created: El Espacio Libre
  ✓ Business created: La Movida Bar
  ✓ Anchor: Hidden Tapas Reward (rare)
  ...
  ✓ Route: Lavapiés Graffiti Trail (3 checkpoints)

✅  Seed complete — 5 businesses, 13 anchors, 4 stories, 1 route
```

**Re-seed from scratch:**
```bash
docker exec qrevents-backend python manage.py seed_lavapies --clear
```

---

## 12. Smoke Tests

Run every check in sequence. A failure here means the deployment is not complete.

### 12.1 Health endpoint

```bash
curl -sf https://api.qrevents.app/health/ | grep OK
# Exit 0 = pass
```

### 12.2 User registration

```bash
curl -sf -X POST https://api.qrevents.app/api/v1/users/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"smoketest@qrevents.app","username":"smoketest",
       "password":"Sm0keTest!","password_confirm":"Sm0keTest!"}' \
  | python3 -m json.tool | grep user_id
# Expected: "user_id": "<uuid>"
```

### 12.3 Login and obtain JWT

```bash
TOKEN=$(curl -sf -X POST https://api.qrevents.app/api/v1/users/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"smoketest@qrevents.app","password":"Sm0keTest!"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")
echo "Token acquired: ${TOKEN:0:20}..."
# If empty, login failed — check backend logs
```

### 12.4 Nearby anchors (Lavapiés centre)

```bash
curl -sf "https://api.qrevents.app/api/v1/anchors/nearby/?lat=40.4080&lng=-3.7005&radius=500" \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'count={d[\"count\"]}')"
# Expected: count=13 (or however many were seeded)
```

### 12.5 Wallet endpoint

```bash
curl -sf https://api.qrevents.app/api/v1/loyalty/wallet/ \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(list(d.keys()))"
# Expected: ['stamps', 'coupons', 'cashback', 'memberships']
```

### 12.6 Map and AR pages

```bash
curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/map/
# Expected: 200

curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/ar/
# Expected: 200
```

### 12.7 WebSocket handshake

```bash
# Install wscat if not present:
# npm install -g wscat
wscat -c "wss://api.qrevents.app/ws/location/" \
  --header "Authorization: Bearer $TOKEN" \
  --wait 3 2>&1 | grep -E "Connected|error"
# Expected: "Connected (press CTRL+C to quit)"
```

### 12.8 Django admin

```bash
curl -sf -o /dev/null -w "%{http_code}" \
  https://api.qrevents.app/admin/login/
# Expected: 302 or 200
# NOTE: Admin is IP-restricted in nginx.conf (private networks only).
# Test from the server itself or a VPN IP.
```

### 12.9 Celery worker alive

```bash
docker exec qrevents-celery-worker \
  celery -A config.celery inspect ping --timeout 5
# Expected JSON with "pong" response from at least one worker
```

### 12.10 Clean up smoke test user

```bash
docker exec qrevents-backend python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
User.objects.filter(email='smoketest@qrevents.app').delete()
print('Smoke test user removed.')
"
```

---

## 13. Flutter Mobile Build

### 13.1 Prerequisites on build machine

```bash
flutter --version   # Requires ≥ 3.22.0
java -version       # Requires Java 17
```

### 13.2 Configure API base URL

The app reads `AppConfig.apiBase` from `lib/core/config/app_config.dart`.
For production the `_prodApiBase` constant must match your deployed domain:

```dart
// lib/core/config/app_config.dart  line ~6
static const String _prodApiBase = 'https://api.qrevents.app/api/v1';
static const String _prodArUrl   = 'https://api.qrevents.app/ar/';
```

If the domain differs, edit this file before building.

### 13.3 Install Flutter dependencies

```bash
cd /path/to/qrevents-hunt/mobile
flutter pub get
```

Expected: `Resolving dependencies... (n packages)` with no errors.

### 13.4 Build Android APK (debug — for testing)

```bash
flutter build apk --debug \
  --dart-define=ONESIGNAL_APP_ID=${ONESIGNAL_APP_ID}
```

Output APK: `mobile/build/app/outputs/flutter-apk/app-debug.apk`

### 13.5 Build Android APK (release — for distribution)

> Requires a signing keystore. Create one if it doesn't exist:

```bash
keytool -genkey -v \
  -keystore mobile/android/qrevents-release.keystore \
  -alias qrevents \
  -keyalg RSA -keysize 2048 \
  -validity 10000
```

Create `mobile/android/key.properties`:
```properties
storePassword=<keystore password>
keyPassword=<key password>
keyAlias=qrevents
storeFile=../qrevents-release.keystore
```

Add to `mobile/android/app/build.gradle` (inside `android {}` block):
```gradle
signingConfigs {
    release {
        def keystorePropertiesFile = rootProject.file("key.properties")
        def keystoreProperties = new Properties()
        keystoreProperties.load(new FileInputStream(keystorePropertiesFile))
        keyAlias        keystoreProperties['keyAlias']
        keyPassword     keystoreProperties['keyPassword']
        storeFile       file(keystoreProperties['storeFile'])
        storePassword   keystoreProperties['storePassword']
    }
}
buildTypes {
    release { signingConfig signingConfigs.release }
}
```

Then build:
```bash
flutter build apk --release \
  --dart-define=ONESIGNAL_APP_ID=${ONESIGNAL_APP_ID}
```

Output APK: `mobile/build/app/outputs/flutter-apk/app-release.apk`

### 13.6 Build Android App Bundle (for Google Play)

```bash
flutter build appbundle --release \
  --dart-define=ONESIGNAL_APP_ID=${ONESIGNAL_APP_ID}
```

Output: `mobile/build/app/outputs/bundle/release/app-release.aab`

### 13.7 Verify the build installs

```bash
# With a physical device or emulator connected:
flutter install
# App opens, navigates to /login screen = success
```

---

## 14. OneSignal Push Setup

### 14.1 Create a OneSignal application

1. Go to `https://app.onesignal.com` → Create app
2. Platform: **Android** (add iOS separately)
3. For Android: upload your Google `google-services.json` credentials
4. Note the **App ID** and **REST API Key** from Settings → Keys & IDs

### 14.2 Update .env on server

```bash
# On the production server:
nano /opt/qrevents-hunt/.env

ONESIGNAL_APP_ID=<your-app-id>
ONESIGNAL_REST_API_KEY=<your-rest-api-key>
```

Restart the backend and Celery worker to pick up the new values:
```bash
docker compose -f docker-compose.prod.yml restart backend celery-worker
```

### 14.3 Test push delivery

```bash
# Register a test device by opening the app and posting its player ID:
curl -X POST https://api.qrevents.app/api/v1/users/onesignal/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"player_id":"test-player-id-from-device"}'

# Trigger a test push directly:
docker exec qrevents-backend python manage.py shell -c "
from apps.notifications.onesignal import send_to_player
r = send_to_player('test-player-id-from-device', 'Test 🗺', 'Deployment smoke test')
print(r)
"
# Expected: dict with 'id' key (OneSignal notification ID)
```

---

## 15. Monitoring & Alerts

### 15.1 Sentry error tracking

1. Create a project at `https://sentry.io` (Django platform)
2. Copy the DSN
3. Set in `.env`: `SENTRY_DSN=https://xxx@oyyy.ingest.sentry.io/zzz`
4. Restart backend: `docker compose -f docker-compose.prod.yml restart backend`

Verify Sentry is receiving:
```bash
docker exec qrevents-backend python manage.py shell -c "
import sentry_sdk
sentry_sdk.capture_message('Deployment verification ping')
print('Sentry event sent')
"
```
Check Sentry dashboard for the event within 30 seconds.

### 15.2 Container log streaming

```bash
# All services
docker compose -f docker-compose.prod.yml logs -f

# Specific service
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml logs -f celery-worker
```

### 15.3 Resource monitoring

```bash
# Live CPU/memory per container
docker stats

# Disk usage
df -h /
du -sh /var/lib/docker/volumes/
```

### 15.4 Health check cron

Add to root crontab (`sudo crontab -e`):
```cron
*/5 * * * * curl -sf https://api.qrevents.app/health/ || \
  docker compose -f /opt/qrevents-hunt/docker-compose.prod.yml restart backend nginx
```

---

## 16. Scheduled Maintenance

### 16.1 SSL certificate renewal

Certbot renews automatically via systemd timer. Verify:
```bash
sudo systemctl status certbot.timer
# Active: active (waiting)
```

After renewal, restart NGINX to load new certs:
```bash
# Add to /etc/cron.monthly/renew-certs:
#!/bin/bash
certbot renew --quiet
docker compose -f /opt/qrevents-hunt/docker-compose.prod.yml restart nginx
```

### 16.2 Database backup

```bash
# Create backup
docker exec qrevents-db pg_dump \
  -U ${POSTGRES_USER} ${POSTGRES_DB} \
  | gzip > /backups/qrevents-hunt-$(date +%Y%m%d_%H%M%S).sql.gz

# Schedule daily backups (add to crontab):
0 3 * * * docker exec qrevents-db pg_dump \
  -U qrevents qrevents_hunt | gzip > /backups/qrevents-$(date +\%Y\%m\%d).sql.gz

# Retain last 30 days:
0 4 * * * find /backups/ -name "*.sql.gz" -mtime +30 -delete
```

**Verify backup is readable:**
```bash
gunzip -c /backups/qrevents-hunt-latest.sql.gz | head -20
# Must start with: -- PostgreSQL database dump
```

### 16.3 Docker image cleanup

```bash
# Run weekly to prevent disk fill:
docker image prune -f
docker volume prune -f   # WARNING: only run when all containers are healthy
```

### 16.4 Celery beat tasks

These run automatically. Verify they are scheduled:
```bash
docker exec qrevents-backend python manage.py shell -c "
from django_celery_beat.models import PeriodicTask
for t in PeriodicTask.objects.filter(enabled=True):
    print(f'{t.name}: last_run={t.last_run_at}')
"
```

---

## 17. Rollback Procedure

### 17.1 Application rollback (code)

```bash
cd /opt/qrevents-hunt

# Identify the previous working commit
git log --oneline -10

# Roll back to a specific commit
git checkout <commit-hash>

# Rebuild and restart
docker compose -f docker-compose.prod.yml build backend
docker compose -f docker-compose.prod.yml up -d backend celery-worker celery-beat
```

### 17.2 Database rollback (Django migrations)

> Only needed if a migration introduced a breaking schema change.

```bash
# List all migrations
docker exec qrevents-backend python manage.py showmigrations

# Roll back a specific app to a previous migration
docker exec qrevents-backend python manage.py migrate anchors 0002_previous_migration

# WARNING: Data added since that migration will be lost.
# Always restore from backup instead if data loss is unacceptable.
```

### 17.3 Full environment restore from backup

```bash
# 1. Stop backend to prevent writes
docker compose -f docker-compose.prod.yml stop backend celery-worker celery-beat

# 2. Restore database
gunzip -c /backups/qrevents-hunt-YYYYMMDD.sql.gz | \
  docker exec -i qrevents-db psql -U ${POSTGRES_USER} ${POSTGRES_DB}

# 3. Roll back code
git checkout <last-known-good-tag>

# 4. Rebuild and restart
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

---

## 18. Environment Variable Reference

All variables for `/opt/qrevents-hunt/.env` in production.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | ✅ | — | 64-char random string. Never reuse across environments. |
| `DEBUG` | ✅ | `False` | Must be `False` in production. |
| `ALLOWED_HOSTS` | ✅ | — | Comma-separated. e.g. `api.qrevents.app` |
| `CSRF_TRUSTED_ORIGINS` | ✅ | — | e.g. `https://api.qrevents.app` |
| `CORS_ALLOWED_ORIGINS` | ✅ | — | e.g. `https://api.qrevents.app` |
| `POSTGRES_DB` | ✅ | — | Database name. e.g. `qrevents_hunt` |
| `POSTGRES_USER` | ✅ | — | Database username. e.g. `qrevents` |
| `POSTGRES_PASSWORD` | ✅ | — | Strong password, no `$` or `\` characters |
| `POSTGRES_HOST` | — | `db` | Docker service name — leave as `db` |
| `POSTGRES_PORT` | — | `5432` | Leave as `5432` |
| `REDIS_PASSWORD` | ✅ | — | Redis auth password |
| `REDIS_URL` | — | auto | Set from `REDIS_PASSWORD` in compose |
| `CELERY_BROKER_URL` | — | auto | Set from `REDIS_PASSWORD` in compose |
| `CELERY_RESULT_BACKEND` | — | auto | Set from `REDIS_PASSWORD` in compose |
| `MINIO_ENDPOINT` | — | `minio:9000` | Docker service — leave as default |
| `MINIO_ACCESS_KEY` | ✅ | — | MinIO root user |
| `MINIO_SECRET_KEY` | ✅ | — | MinIO root password (16+ chars) |
| `MINIO_BUCKET` | — | `qrevents-hunt` | Bucket name for assets |
| `MINIO_USE_HTTPS` | — | `False` | Internal traffic — leave False |
| `ONESIGNAL_APP_ID` | ✅ | — | OneSignal application UUID |
| `ONESIGNAL_REST_API_KEY` | ✅ | — | OneSignal REST API key |
| `SENTRY_DSN` | — | — | Sentry DSN for error tracking |
| `EMAIL_HOST` | — | `smtp.mailgun.org` | SMTP server hostname |
| `EMAIL_HOST_USER` | — | — | SMTP username |
| `EMAIL_HOST_PASSWORD` | — | — | SMTP password |
| `DEFAULT_FROM_EMAIL` | — | `noreply@qrevents.app` | Sender address |
| `DJANGO_SUPERUSER_EMAIL` | — | `admin@qrevents.app` | Created on first boot |
| `DJANGO_SUPERUSER_PASSWORD` | ✅ | — | Change immediately after first login |

---

## 19. Common Failure Modes

An agent encountering an error should check this section first before escalating.

### Backend container exits immediately

```bash
docker logs qrevents-backend --tail 50
```

| Error message | Cause | Fix |
|---------------|-------|-----|
| `could not connect to server: Connection refused` | Postgres not ready | Wait 30s and restart: `docker compose restart backend` |
| `FATAL: password authentication failed` | Wrong `POSTGRES_PASSWORD` | Verify `.env` matches what Postgres was initialised with. If changed, wipe volume: `docker volume rm qrevents-hunt-prod_postgres_data` ⚠️ data loss |
| `django.core.exceptions.ImproperlyConfigured: Set the DJANGO_SECRET_KEY` | Missing env var | Verify `.env` has `DJANGO_SECRET_KEY` and it's loaded |
| `GDAL_LIBRARY_PATH ... could not find library` | GDAL not found in container | Rebuild image: `docker compose build --no-cache backend` |
| `ModuleNotFoundError: No module named 'apps.X'` | Missing `AppConfig` | Ensure all `apps.py` files exist in each app directory |

### NGINX returns 502

```bash
docker logs qrevents-nginx --tail 20
```

| Symptom | Cause | Fix |
|---------|-------|-----|
| `connect() failed (111: Connection refused) while connecting to upstream` | Backend not running on port 8000 | `docker compose restart backend` |
| `SSL_CTX_use_certificate_file ... No such file` | Certificate missing | Re-run §6 |
| `host not found in upstream "django"` | Docker network issue | `docker compose down && docker compose up -d` |

### Celery tasks not executing

```bash
docker logs qrevents-celery-worker --tail 30
```

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Error connecting to Redis` | Wrong `REDIS_PASSWORD` or Redis down | Check `.env` REDIS_PASSWORD; check `docker compose ps redis` |
| `Received unregistered task` | App not in `CELERY_IMPORTS` | Verify `config/celery.py` has `app.autodiscover_tasks()` |
| Beat tasks not running | `django_celery_beat` not migrated | `docker exec qrevents-backend python manage.py migrate django_celery_beat` |

### MinIO 403 on file access

```bash
docker exec qrevents-minio mc anonymous get local/${MINIO_BUCKET}
```

If policy is not `download`, re-apply:
```bash
docker exec qrevents-minio mc anonymous set download local/${MINIO_BUCKET}
```

### PostGIS extension missing

```bash
docker exec qrevents-db psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} \
  -c "CREATE EXTENSION IF NOT EXISTS postgis;"
docker exec qrevents-backend python manage.py migrate
```

### JWT tokens rejected (401 on all requests)

```bash
# Verify the secret key hasn't changed since tokens were issued
docker exec qrevents-backend python manage.py shell -c "
from django.conf import settings
print(settings.SECRET_KEY[:10])
"
# If changed, all existing tokens are invalid — users must log in again
```

---

## 20. Agent Decision Tree

Use this flowchart when executing an automated deployment. At each decision
node, check the condition, follow the matching branch.

```
START
  │
  ▼
[1] Are all prerequisites met? (§1)
      YES ──► continue
      NO  ──► install missing prerequisites, re-check

  │
  ▼
[2] Does DNS resolve to this server? (§4)
      YES ──► continue
      NO  ──► wait up to 5 minutes, retry; if still no: STOP — fix DNS first

  │
  ▼
[3] Does /opt/qrevents-hunt/.env exist and contain DJANGO_SECRET_KEY?
      YES ──► continue
      NO  ──► execute §5

  │
  ▼
[4] Do SSL certs exist at /etc/letsencrypt/live/DOMAIN/?
      YES ──► continue
      NO  ──► execute §6

  │
  ▼
[5] Run: docker compose -f docker-compose.prod.yml ps
      All healthy ──► skip to [7]
      Some missing ──► execute §8.1, §8.2

  │
  ▼
[6] Any container in Exit/Restarting state?
      NO  ──► continue
      YES ──► inspect logs (§19), fix root cause, restart affected service

  │
  ▼
[7] Run: curl -sf https://DOMAIN/health/ | grep OK
      Exit 0 ──► continue
      Exit 1 ──► NGINX or backend issue; check §19

  │
  ▼
[8] Run migrations check: docker logs qrevents-backend | grep "Apply.*OK"
      Lines present ──► continue
      No migration lines ──► execute §9

  │
  ▼
[9] Does MinIO bucket exist?
      YES ──► continue
      NO  ──► execute §10

  │
  ▼
[10] Are anchors seeded? (nearby endpoint returns count > 0)
       YES ──► continue
       NO  ──► execute §11

  │
  ▼
[11] Run all smoke tests (§12)
       All pass ──► DEPLOYMENT COMPLETE ✅
       Any fail ──► identify failing test, consult §19, fix, re-run that test

  │
  ▼
DEPLOYMENT COMPLETE
  │
  Optional: execute §13 (mobile build), §14 (OneSignal), §15 (monitoring)
```

---

## Quick-Reference Commands

```bash
# Start production stack
docker compose -f docker-compose.prod.yml up -d

# Stop production stack
docker compose -f docker-compose.prod.yml down

# Rebuild and restart backend only (after code change)
docker compose -f docker-compose.prod.yml build backend
docker compose -f docker-compose.prod.yml up -d backend celery-worker celery-beat

# Follow all logs
docker compose -f docker-compose.prod.yml logs -f

# Run migrations
docker exec qrevents-backend python manage.py migrate

# Open Django shell
docker exec -it qrevents-backend python manage.py shell

# Seed data
docker exec qrevents-backend python manage.py seed_lavapies

# Reseed (wipe + recreate)
docker exec qrevents-backend python manage.py seed_lavapies --clear

# Database backup
docker exec qrevents-db pg_dump -U qrevents qrevents_hunt \
  | gzip > backup_$(date +%Y%m%d).sql.gz

# Check Celery tasks
docker exec qrevents-celery-worker celery -A config.celery inspect ping

# Renew SSL cert
sudo certbot renew --quiet && \
  docker compose -f docker-compose.prod.yml restart nginx

# Full redeploy (pull + rebuild + migrate + restart)
cd /opt/qrevents-hunt && \
  git pull && \
  docker compose -f docker-compose.prod.yml build && \
  docker compose -f docker-compose.prod.yml up -d && \
  docker exec qrevents-backend python manage.py migrate
```

---

*Last updated: 2026-05-30 | qrevents Hunt v1.0.0*

---

## 21. Web-Native PWA Deployment

The web-native version is a zero-dependency Progressive Web App served directly by NGINX.
It shares the same Django backend and AR pages as the Flutter app.

### 21.1 Generate PWA icons

```bash
cd /opt/qrevents-hunt/web-native
python3 generate_icons.py
# Expected:
#   ✓ assets/icons/icon-192.png
#   ✓ assets/icons/icon-512.png
```

### 21.2 Inject runtime config

Replace the placeholder strings in `web-native/index.html`:

```bash
cd /opt/qrevents-hunt/web-native
sed -i \
  "s|https://api.qrevents.app/api/v1|${API_BASE:-https://api.qrevents.app/api/v1}|g; \
   s|wss://api.qrevents.app|${WS_BASE:-wss://api.qrevents.app}|g; \
   s|__ONESIGNAL_APP_ID__|${ONESIGNAL_APP_ID}|g" index.html
echo "Config injected."
```

Or use the Makefile shortcut:
```bash
make web-inject-config API_BASE=https://api.qrevents.app/api/v1 \
                       WS_BASE=wss://api.qrevents.app \
                       ONESIGNAL_APP_ID=your-app-id
```

### 21.3 Verify web-native is served by NGINX

The production `nginx.conf` already routes:
- `/` → `web-native/index.html` (SPA fallback)
- `/sw.js` → service worker (no-cache, root scope)
- `/manifest.webmanifest` → PWA manifest
- `/assets/` → icons and static assets (long cache)
- `/src/`, `/css/` → app modules (1-day cache)
- `/offline.html` → offline fallback page

After `make prod-deploy`, verify:
```bash
# SPA shell
curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/
# Expected: 200

# Service worker
curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/sw.js
# Expected: 200

# Manifest
curl -sf https://api.qrevents.app/manifest.webmanifest | python3 -m json.tool | grep name
# Expected: "name": "qrevents Hunt"

# Offline page
curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/offline.html
# Expected: 200

# Deep-link (should return 200 + index.html, not 404)
curl -sf -o /dev/null -w "%{http_code}" https://api.qrevents.app/#/wallet
# Expected: 200
```

### 21.4 PWA install (mobile)

**Android (Chrome):**
- Open `https://api.qrevents.app` in Chrome
- Tap the address bar → "Add to Home Screen" (or banner appears automatically)
- App installs with splash screen and standalone display

**iOS (Safari):**
- Open `https://api.qrevents.app` in Safari
- Tap Share → "Add to Home Screen"
- iOS does not show an install banner — users must do it manually

### 21.5 Development serve (no build step)

```bash
# Serve web-native locally against production API
make web-serve         # python3 -m http.server 3000
# or
make web-serve-npx     # npx serve web-native -p 3000 --cors

# Then open http://localhost:3000
# The app will call https://api.qrevents.app for data.
# For local backend, edit window.__API_BASE__ in web-native/index.html.
```

### 21.6 Web-Native quick-reference

```bash
# Generate icons
make web-icons

# Serve locally
make web-serve

# Inject production config
make web-inject-config API_BASE=... WS_BASE=... ONESIGNAL_APP_ID=...

# Deploy to server (rsync)
make web-deploy DEPLOY_USER=ubuntu DEPLOY_HOST=your.server.ip
```

### 21.7 Browser compatibility

| Browser | Install | AR | Push |
|---------|---------|-----|------|
| Chrome Android 90+ | ✅ Banner | ✅ | ✅ |
| Samsung Internet 14+ | ✅ Banner | ✅ | ✅ |
| Firefox Android 90+ | ⚠ Manual | ✅ | ✅ |
| Safari iOS 16.4+ | ⚠ Manual (Share menu) | ✅ | ✅ |
| Chrome Desktop | ✅ Address bar | ✅ | ✅ |

> **Note:** AR requires `https://` (secure context) and camera permission.
> Test AR on a physical device — desktop webcam works but orientation is fixed.

### 21.8 Web-Native vs Flutter — feature parity

| Feature | Flutter | Web Native |
|---------|---------|------------|
| Map + GPS | ✅ flutter_map | ✅ Leaflet.js |
| AR (WebAR) | ✅ WebView | ✅ iframe |
| JWT auth + refresh | ✅ | ✅ |
| Wallet (stamps/coupons) | ✅ | ✅ |
| Profile + XP | ✅ | ✅ |
| Routes + checkpoints | ✅ | ✅ |
| Quests | ✅ | ✅ |
| WebSocket (live anchors) | ✅ | ✅ |
| Push notifications | ✅ OneSignal | ✅ OneSignal PWA |
| Offline support | ✅ | ✅ SW cache |
| Installable | ✅ APK/AAB | ✅ PWA |
| App Store distribution | ✅ | ❌ (browser only) |
| Native camera API | ✅ | ⚠ getUserMedia |
| Background GPS | ✅ | ❌ (foreground only) |
