# ────────────────────────────────────────────────────────────
# qrevents Hunt — Backend Dockerfile
# Django + Channels (Daphne) + Celery
# ────────────────────────────────────────────────────────────
FROM python:3.12-slim-bookworm AS base

# System dependencies (GDAL for PostGIS, curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    binutils \
    libproj-dev \
    gdal-bin \
    libgdal-dev \
    libgeos-dev \
    netcat-openbsd \
    curl \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    GDAL_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu/libgdal.so \
    GEOS_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu/libgeos_c.so

WORKDIR /app

# ── Development stage ─────────────────────────────────────────
FROM base AS development

COPY requirements/development.txt requirements/
RUN pip install --no-cache-dir -r requirements/development.txt

COPY . .

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]

# ── Production stage ──────────────────────────────────────────
FROM base AS production

RUN addgroup --system app && adduser --system --group app

COPY requirements/production.txt requirements/
RUN pip install --no-cache-dir -r requirements/production.txt

COPY . .

# Collect static assets
RUN python manage.py collectstatic --noinput --settings=config.settings.production 2>/dev/null || true

RUN chown -R app:app /app
USER app

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/admin/login/ || exit 1

ENTRYPOINT ["/entrypoint.sh"]
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
