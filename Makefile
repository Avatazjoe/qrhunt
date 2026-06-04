# ============================================================
# qrevents Hunt — Makefile
# ============================================================

.PHONY: help up down build shell migrate superuser logs \
        worker beat test lint format mobile-run mobile-build \
        prod-check prod-up prod-down prod-logs prod-migrate prod-shell prod-deploy ssl-init ssl-renew

COMPOSE      = docker compose
COMPOSE_PROD = docker compose -f docker-compose.prod.yml
BACKEND      = $(COMPOSE) exec backend
DOMAIN       ?= api.qrevents.app
CERTBOT_EMAIL ?= admin@qrevents.app

# ─── Help ────────────────────────────────────────────────────
help:
	@echo ""
	@echo "  qrevents Hunt — Developer Commands"
	@echo "  ──────────────────────────────────────────────────"
	@echo "  make up              Start all dev services"
	@echo "  make down            Stop all services"
	@echo "  make build           Rebuild all images"
	@echo "  make shell           Django shell"
	@echo "  make bash            Backend bash shell"
	@echo "  make migrate         Run DB migrations"
	@echo "  make makemigrations  Create new migrations"
	@echo "  make superuser       Create Django superuser"
	@echo "  make logs            Follow all service logs"
	@echo "  make logs-backend    Follow backend logs only"
	@echo "  make worker          Show Celery worker logs"
	@echo "  make test            Run backend tests"
	@echo "  make lint            Flake8 + mypy"
	@echo "  make format          Black + isort"
	@echo "  make mobile-run      Run Flutter app (dev)"
	@echo "  make mobile-build    Build Flutter APK"
	@echo "  make prod-check      Validate production Compose config"
	@echo "  make prod-up         Start production stack"
	@echo "  make prod-down       Stop production stack"
	@echo "  make prod-deploy     Validate and start production stack"
	@echo ""

# ─── Dev Services ────────────────────────────────────────────
up:
	@cp -n .env.example .env 2>/dev/null || true
	$(COMPOSE) up

up-d:
	@cp -n .env.example .env 2>/dev/null || true
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

build:
	$(COMPOSE) build --no-cache

restart:
	$(COMPOSE) restart backend celery-worker celery-beat

# ─── Django Management ───────────────────────────────────────
shell:
	$(BACKEND) python manage.py shell

bash:
	$(BACKEND) bash

migrate:
	$(BACKEND) python manage.py migrate

makemigrations:
	$(BACKEND) python manage.py makemigrations

makemigrations-app:
	$(BACKEND) python manage.py makemigrations $(app)

superuser:
	$(BACKEND) python manage.py createsuperuser

collectstatic:
	$(BACKEND) python manage.py collectstatic --noinput

seed:
	$(BACKEND) python manage.py seed_lavapies

seed-fresh:
	$(BACKEND) python manage.py seed_lavapies --clear

# ─── Logs ─────────────────────────────────────────────────────
logs:
	$(COMPOSE) logs -f

logs-backend:
	$(COMPOSE) logs -f backend

logs-celery:
	$(COMPOSE) logs -f celery-worker celery-beat

# ─── Testing ─────────────────────────────────────────────────
test:
	$(BACKEND) python -m pytest apps/ -v --tb=short

test-cov:
	$(BACKEND) python -m pytest apps/ --cov=apps --cov-report=html -v

# ─── Code Quality ────────────────────────────────────────────
lint:
	$(BACKEND) flake8 apps/ config/ --max-line-length=120
	$(BACKEND) mypy apps/ --ignore-missing-imports

format:
	$(BACKEND) black apps/ config/ --line-length=120
	$(BACKEND) isort apps/ config/ --profile=black

# ─── Database ────────────────────────────────────────────────
db-shell:
	$(COMPOSE) exec db psql -U $${POSTGRES_USER:-qrevents} -d $${POSTGRES_DB:-qrevents_hunt}

db-dump:
	$(COMPOSE) exec db pg_dump -U $${POSTGRES_USER:-qrevents} $${POSTGRES_DB:-qrevents_hunt} > backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup saved."

db-restore:
	@echo "Usage: cat backup.sql | docker compose exec -T db psql -U qrevents qrevents_hunt"

# ─── MinIO ───────────────────────────────────────────────────
minio-init:
	@docker compose exec minio mc alias set local http://localhost:9000 $${MINIO_ACCESS_KEY:-minioadmin} $${MINIO_SECRET_KEY:-minioadmin}
	@docker compose exec minio mc mb local/$${MINIO_BUCKET:-qrevents-hunt} --ignore-existing
	@echo "MinIO bucket ready."

# ─── Flutter ─────────────────────────────────────────────────
mobile-deps:
	cd mobile && flutter pub get

mobile-run:
	cd mobile && flutter run --dart-define=ONESIGNAL_APP_ID=$${ONESIGNAL_APP_ID:-}

mobile-run-web:
	cd mobile && flutter run -d chrome

mobile-build-apk:
	cd mobile && flutter build apk --release \
		--dart-define=ONESIGNAL_APP_ID=$${ONESIGNAL_APP_ID:-}

mobile-build-aab:
	cd mobile && flutter build appbundle --release \
		--dart-define=ONESIGNAL_APP_ID=$${ONESIGNAL_APP_ID:-}

mobile-clean:
	cd mobile && flutter clean && flutter pub get

mobile-test:
	cd mobile && flutter test

# ─── Production ──────────────────────────────────────────────
prod-check:
	@test -f .env || (echo "Missing .env. Copy .env.production.example to .env and fill secrets first." && exit 1)
	$(COMPOSE_PROD) config --quiet

prod-up:
	$(COMPOSE_PROD) up -d --build

prod-down:
	$(COMPOSE_PROD) down

prod-logs:
	$(COMPOSE_PROD) logs -f

prod-migrate:
	$(COMPOSE_PROD) exec backend python manage.py migrate

prod-shell:
	$(COMPOSE_PROD) exec backend python manage.py shell

prod-deploy: prod-check prod-up
	@echo "✓ Production deployment complete."

# ─── SSL (Let's Encrypt) ─────────────────────────────────────
ssl-init:
	certbot certonly --standalone -d $(DOMAIN) --email $(CERTBOT_EMAIL) --agree-tos --non-interactive
	@echo "SSL certificate issued. Restart NGINX."

ssl-renew:
	certbot renew --quiet
	$(COMPOSE_PROD) restart nginx
