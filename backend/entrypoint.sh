#!/bin/bash
# ──────────────────────────────────────────────────────────
# qrevents Hunt — Backend Entrypoint
# Waits for Postgres + Redis, runs migrations, then starts.
# ──────────────────────────────────────────────────────────
set -euo pipefail

if [[ -z "${DJANGO_SETTINGS_MODULE:-}" ]]; then
  if [[ -n "${DATABASE_URL:-}" ]]; then
    DJANGO_SETTINGS_MODULE=config.settings.production
  else
    DJANGO_SETTINGS_MODULE=config.settings.development
  fi
fi
export DJANGO_SETTINGS_MODULE

POSTGRES_PORT="${POSTGRES_PORT:-5432}"
if [[ -n "${POSTGRES_HOST:-}" ]]; then
  echo "▶  Waiting for PostgreSQL at ${POSTGRES_HOST}:${POSTGRES_PORT}..."
  until nc -z "${POSTGRES_HOST}" "${POSTGRES_PORT}"; do
    sleep 1
  done
  echo "✓  PostgreSQL is ready."
elif [[ -n "${DATABASE_URL:-}" ]]; then
  echo "•  DATABASE_URL detected; skipping PostgreSQL host wait."
else
  echo "▶  Waiting for PostgreSQL at db:${POSTGRES_PORT}..."
  until nc -z db "${POSTGRES_PORT}"; do
    sleep 1
  done
  echo "✓  PostgreSQL is ready."
fi

if [[ -n "${REDIS_HOST:-}" ]]; then
  echo "▶  Waiting for Redis at ${REDIS_HOST}:6379..."
  until nc -z "${REDIS_HOST}" 6379; do
    sleep 1
  done
  echo "✓  Redis is ready."
else
  echo "•  REDIS_HOST not set; skipping Redis host wait."
fi

if [[ "${RUN_MIGRATIONS:-true}" == "true" ]]; then
  echo "▶  Running database migrations..."
  python manage.py migrate --noinput
else
  echo "•  Skipping database migrations."
fi

if [[ "${RUN_COLLECTSTATIC:-false}" == "true" ]]; then
  echo "▶  Collecting static files..."
  python manage.py collectstatic --noinput
fi

if [[ "${CREATE_SUPERUSER:-true}" == "true" ]]; then
  echo "▶  Ensuring superuser..."
  python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser(
        email='${DJANGO_SUPERUSER_EMAIL:-admin@qrevents.app}',
        username='admin',
        password='${DJANGO_SUPERUSER_PASSWORD:-changeme}'
    )
    print('Superuser created.')
else:
    print('Superuser already exists.')
" 2>/dev/null || true
else
  echo "•  Skipping superuser creation."
fi

if [[ "${1:-}" == "daphne" ]]; then
  set -- daphne -b 0.0.0.0 -p "${PORT:-8000}" config.asgi:application
fi

echo "▶  Starting application: $*"
exec "$@"
