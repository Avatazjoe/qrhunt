#!/bin/bash
# ──────────────────────────────────────────────────────────
# qrevents Hunt — Backend Entrypoint
# Waits for Postgres + Redis, runs migrations, then starts.
# ──────────────────────────────────────────────────────────
set -euo pipefail

DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-config.settings.development}
export DJANGO_SETTINGS_MODULE

echo "▶  Waiting for PostgreSQL at ${POSTGRES_HOST}:${POSTGRES_PORT}..."
until nc -z "${POSTGRES_HOST:-db}" "${POSTGRES_PORT:-5432}"; do
  sleep 1
done
echo "✓  PostgreSQL is ready."

echo "▶  Waiting for Redis at ${REDIS_URL}..."
until nc -z "${REDIS_HOST:-redis}" 6379; do
  sleep 1
done
echo "✓  Redis is ready."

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

echo "▶  Starting application: $*"
exec "$@"
