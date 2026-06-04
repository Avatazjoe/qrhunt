#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/backend"

export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-config.settings.production}"
export PORT="${PORT:-8000}"

if [[ "${RUN_COLLECTSTATIC:-true}" == "true" ]]; then
  python manage.py collectstatic --noinput
fi

if [[ "${RUN_MIGRATIONS:-true}" == "true" ]]; then
  python manage.py migrate --noinput
fi

exec daphne -b 0.0.0.0 -p "$PORT" config.asgi:application
