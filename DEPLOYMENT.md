# qrevents Hunt Deployment

Production deployment uses Docker Compose on a VPS with NGINX terminating TLS for `api.qrevents.app`.

## Preconditions

- DNS `api.qrevents.app` points to the server public IP.
- Ports `80` and `443` are open in the server firewall/security list.
- Docker Engine and Docker Compose v2 are installed.
- `certbot` is installed on the host.

## Server Setup

```bash
git clone https://github.com/qrevents/hunt.git /opt/qrevents-hunt
cd /opt/qrevents-hunt
cp .env.production.example .env
nano .env
```

Replace every `CHANGE_ME` value before starting services.

Generate strong local secrets if needed:

```bash
openssl rand -base64 48
```

## TLS Certificate

Run this before starting NGINX for the first time:

```bash
make ssl-init DOMAIN=api.qrevents.app CERTBOT_EMAIL=admin@qrevents.app
```

## Deploy

```bash
make prod-check
make prod-deploy
```

The backend container runs migrations and `collectstatic` during startup. Celery containers skip migrations to avoid concurrent schema changes.

## Verify

```bash
docker compose -f docker-compose.prod.yml ps
curl -i https://api.qrevents.app/health/
docker compose -f docker-compose.prod.yml logs --tail=100 backend
```

Expected health response:

```text
HTTP/2 200
OK
```

## Maintenance

Renew certificates:

```bash
make ssl-renew
```

Run migrations manually if needed:

```bash
make prod-migrate
```
