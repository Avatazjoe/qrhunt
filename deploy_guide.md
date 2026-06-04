# qrevents Hunt Server Deployment Guide

This guide is for an agent deploying the production server from this repository.

## Deployment Target

- App: `qrevents Hunt`
- Runtime: Docker Compose on VPS, or Railway/Railpack for managed hosting
- Public domain: `api.qrevents.app`
- TLS: Let's Encrypt via host `certbot`
- Production Compose file: `docker-compose.prod.yml`
- Expected server path: `/opt/qrevents-hunt`

## Preconditions

Before deployment, verify:

1. DNS `api.qrevents.app` points to the server public IP.
2. Server firewall/security group allows inbound TCP `80` and `443`.
3. Docker Engine and Docker Compose v2 are installed.
4. `certbot` is installed on the host.
5. The repository is available on the server.
6. A real production `.env` exists and contains no `CHANGE_ME` values.

## Known Build Fixes Already Applied

The current repo has production build fixes applied:

- `backend/Dockerfile` copies the full `requirements/` directory.
- `backend/Dockerfile` installs `g++` for GDAL wheel compilation.
- `backend/requirements/base.txt` uses `GDAL==3.6.2`.
- Invalid `django-postgis==0.1.1` dependency was removed.
- Production images were successfully built locally:
  - `qrevents-hunt-prod-backend:latest`
  - `qrevents-hunt-prod-nginx:latest`

## Railway / Railpack Deployment

Railway builds from the repository root. This repo is a monorepo, so root-level Railpack files are required:

- `railpack.json` forces the Python provider, installs GDAL/PostgreSQL system packages, and starts `./start.sh`.
- `requirements.txt` points Railpack to `backend/requirements/production.txt`.
- `.python-version` pins Python `3.11.9`.
- `start.sh` runs `collectstatic`, migrations, then starts Django ASGI with Daphne on `$PORT`.

Set these Railway variables on the backend service:

```env
DJANGO_SETTINGS_MODULE=config.settings.production
DJANGO_SECRET_KEY=...
DEBUG=False
ALLOWED_HOSTS=<your-railway-domain>,api.qrevents.app
CSRF_TRUSTED_ORIGINS=https://<your-railway-domain>,https://api.qrevents.app
CORS_ALLOWED_ORIGINS=https://<frontend-domain>
USE_S3_STORAGE=False
RUN_COLLECTSTATIC=true
RUN_MIGRATIONS=true
```

Attach a Railway PostgreSQL service and ensure the backend receives `DATABASE_URL`. The app converts `DATABASE_URL` to the PostGIS Django engine automatically.

In Railway, database variables are not automatically injected into every service. On the backend service, add a reference variable:

```env
DATABASE_URL=${{Postgres.DATABASE_URL}}
```

If your database service is named something other than `Postgres`, use that service name in the reference. The app also supports Railway's individual PostgreSQL variables: `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and `PGDATABASE`.

If Redis is attached, set:

```env
REDIS_URL=${{Redis.REDIS_URL}}
CELERY_BROKER_URL=${{Redis.REDIS_URL}}
CELERY_RESULT_BACKEND=${{Redis.REDIS_URL}}
```

If the Railway PostgreSQL service does not have PostGIS enabled, run once against the production database before migrations:

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
```

For the specific build error `Script start.sh not found` / `Railpack could not determine how to build the app`, deploy a commit that includes root `start.sh`, `requirements.txt`, `.python-version`, and `railpack.json`.

## Server Setup

SSH into the server, then:

```bash
sudo mkdir -p /opt
cd /opt
git clone https://github.com/qrevents/hunt.git qrevents-hunt
cd /opt/qrevents-hunt
```

If the repo already exists:

```bash
cd /opt/qrevents-hunt
git pull
```

## Environment Configuration

Create the production env file:

```bash
cp .env.production.example .env
nano .env
```

Replace every `CHANGE_ME` value.

Generate strong secrets when needed:

```bash
openssl rand -base64 48
```

Minimum required values:

```env
DJANGO_SECRET_KEY=...
DEBUG=False
ALLOWED_HOSTS=api.qrevents.app
CSRF_TRUSTED_ORIGINS=https://api.qrevents.app
CORS_ALLOWED_ORIGINS=https://api.qrevents.app
DJANGO_SUPERUSER_EMAIL=admin@qrevents.app
DJANGO_SUPERUSER_PASSWORD=...
POSTGRES_DB=qrevents_hunt
POSTGRES_USER=qrevents
POSTGRES_PASSWORD=...
REDIS_PASSWORD=...
MINIO_ACCESS_KEY=...
MINIO_SECRET_KEY=...
MINIO_BUCKET=qrevents-hunt
USE_S3_STORAGE=False
```

Important: keep `USE_S3_STORAGE=False` unless MinIO/S3 has a public endpoint configured. The default deployment serves static/media through NGINX-backed Docker volumes.

## Validate Compose Config

Run:

```bash
make prod-check
```

If this fails:

- Check that `.env` exists.
- Check no required variable is blank.
- Check no `CHANGE_ME` placeholder remains.

## TLS Certificate

Issue the certificate before starting the production NGINX container:

```bash
sudo apt-get update
sudo apt-get install -y certbot
make ssl-init DOMAIN=api.qrevents.app CERTBOT_EMAIL=admin@qrevents.app
```

Verify certificate files exist:

```bash
sudo ls -la /etc/letsencrypt/live/api.qrevents.app/
```

Expected files include:

- `fullchain.pem`
- `privkey.pem`

## Build Production Images

Run:

```bash
docker compose -f docker-compose.prod.yml build backend nginx
```

Expected result:

- Backend image builds successfully after compiling/installing GDAL.
- NGINX image builds successfully.

## Deploy

Run:

```bash
make prod-deploy
```

This starts the stack with:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

The backend container runs:

- database migrations
- static collection
- initial superuser creation if none exists

Celery worker and beat skip migrations to avoid concurrent schema changes.

## Verify Services

Check container status:

```bash
docker compose -f docker-compose.prod.yml ps
```

Expected services:

- `qrevents-db`
- `qrevents-redis`
- `qrevents-minio`
- `qrevents-backend`
- `qrevents-celery-worker`
- `qrevents-celery-beat`
- `qrevents-nginx`

Check logs:

```bash
docker compose -f docker-compose.prod.yml logs --tail=100 backend
docker compose -f docker-compose.prod.yml logs --tail=100 nginx
docker compose -f docker-compose.prod.yml logs --tail=100 celery-worker
```

Check public health:

```bash
curl -i https://api.qrevents.app/health/
```

Expected:

```text
HTTP/2 200
OK
```

Check API availability:

```bash
curl -i https://api.qrevents.app/api/v1/anchors/nearby/
```

A `400`, `401`, or JSON error response is acceptable here depending on auth/query params. A proxy error, TLS error, or container crash is not acceptable.

## Optional Seed Data

If the deployment needs Lavapiés seed data:

```bash
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_lavapies
```

Only run destructive seed commands such as `--clear` if explicitly requested.

## Certificate Renewal

Renew certificates:

```bash
make ssl-renew
```

This runs host `certbot renew` and restarts NGINX.

## Manual Migration

If migrations need to be rerun:

```bash
make prod-migrate
```

Or directly:

```bash
docker compose -f docker-compose.prod.yml exec backend python manage.py migrate
```

## Rollback

If deployment fails immediately:

```bash
docker compose -f docker-compose.prod.yml logs --tail=200 backend nginx
docker compose -f docker-compose.prod.yml down
```

If using Git and a previous commit is known:

```bash
git checkout <previous-good-commit>
docker compose -f docker-compose.prod.yml up -d --build
```

Do not remove Docker volumes unless explicitly asked. Volumes contain production data:

- `postgres_data`
- `redis_data`
- `minio_data`
- `backend_media`
- `backend_static`

## Data Backup Before Risky Changes

Before any risky migration or destructive action:

```bash
docker compose -f docker-compose.prod.yml exec db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > backup_$(date +%Y%m%d_%H%M%S).sql
```

Confirm the backup file is non-empty before continuing.

## Common Failures

### Docker daemon unavailable

```bash
docker info
```

If unavailable, start Docker or fix the Docker service.

### TLS files missing

Symptom: NGINX fails on startup with missing `/etc/letsencrypt/live/api.qrevents.app/...`.

Fix:

```bash
make ssl-init DOMAIN=api.qrevents.app CERTBOT_EMAIL=admin@qrevents.app
```

### Compose variables blank

Symptom: warnings about unset variables or services fail to start.

Fix `.env`, then rerun:

```bash
make prod-check
make prod-deploy
```

### Backend cannot connect to database

Check DB health:

```bash
docker compose -f docker-compose.prod.yml logs --tail=100 db
docker compose -f docker-compose.prod.yml ps
```

Confirm `.env` values match Compose service names:

```env
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

### Redis auth failure

Confirm `REDIS_PASSWORD`, `REDIS_URL`, `CELERY_BROKER_URL`, and `CELERY_RESULT_BACKEND` all use the same Redis password.

## Final Acceptance Checklist

Deployment is complete only when:

- `make prod-check` passes.
- Production images build.
- All Compose services are `running` or `healthy`.
- `https://api.qrevents.app/health/` returns `200 OK`.
- Backend logs show migrations completed.
- NGINX logs show no TLS or upstream failures.
- No `.env` secrets were committed or printed unnecessarily.
