# qrevents Hunt — Lessons Learned

## Session: Initial Build

### L-001: PostGIS Spatial Queries
**Pattern**: Always use `ST_DWithin` with geography type for accurate distance in meters.
**Wrong**: `distance__lte=radius` (Euclidean, unreliable for lat/lng)
**Right**: `location__dwithin=(point, D(m=radius))` with `geography=True`
```python
Anchor.objects.filter(
    location__dwithin=(user_point, D(m=radius)),
    is_active=True
)
```

### L-002: Race Condition on Reward Claims
**Pattern**: Always use `select_for_update()` + atomic transaction when decrementing counters.
**Wrong**: read remaining_claims → check → decrement (race condition)
**Right**:
```python
with transaction.atomic():
    anchor = Anchor.objects.select_for_update().get(pk=pk)
    if anchor.remaining_claims > 0:
        anchor.remaining_claims -= 1
        anchor.save(update_fields=['remaining_claims'])
```

### L-003: Django Channels + Redis
**Pattern**: Channel layer MUST be configured with Redis for production.
**Wrong**: InMemoryChannelLayer (single process, no scaling)
**Right**: RedisChannelLayer with Redis sentinel for HA

### L-004: Flutter WebView + AR.js
**Pattern**: AR.js requires camera permissions granted BEFORE loading the WebView.
**Right**: Request camera permission via `permission_handler` before navigating to AR screen.
Grant `android.permission.CAMERA` in AndroidManifest.xml with `usesCleartextTraffic=false`.

### L-005: JWT Token Refresh
**Pattern**: Implement silent refresh with a retry interceptor.
**Wrong**: Letting 401 surface to the user
**Right**: Dio interceptor catches 401, refreshes token, retries original request automatically.

### L-006: OneSignal Push + Background Location
**Pattern**: Never combine background location with OneSignal geo-triggers in the same Celery task.
**Right**: Use a dedicated `proximity_check` Celery beat task that reads last known user positions from Redis.

### L-007: GeoHash Channel Groups
**Pattern**: Broadcast anchor updates only to users in the same geohash cell.
**Right**: Users join channel group `anchors_{geohash}` (precision 6 ≈ 1.2km × 0.6km).
Reduces fanout dramatically vs broadcasting to all connected users.

### L-008: Coupon Token Security
**Pattern**: Single-use coupon tokens must be HMAC-signed and server-validated.
**Wrong**: Sequential or predictable coupon codes
**Right**: `secrets.token_urlsafe(16)` + DB lookup + `select_for_update()` on redemption

### L-009: Flutter Map Invalidation
**Pattern**: flutter_map controller must be initialized inside `initState`, not build().
**Wrong**: Creating MapController in build() → crashes on hot reload
**Right**: `late final MapController _mapController = MapController();` in State class.

### L-010: Docker Compose Health Checks
**Pattern**: Always add healthchecks and `depends_on: condition: service_healthy` in prod Compose.
**Wrong**: Backend starts before Postgres/Redis are ready → crash loop
**Right**: Postgres healthcheck via `pg_isready`, backend depends on it.

### L-011: Circular Imports in ES Module PWAs
**Pattern**: Never import from `app.js` (the entry point) in child modules — any module that app.js imports will create a circular dependency.
**Wrong**: `import { router } from '../app.js'` inside `nav.js` (which app.js imports)
**Right**: Use a custom DOM event to decouple navigation from the entry point:
```js
// In any page/component:
window.dispatchEvent(new CustomEvent('qr:navigate', { detail: 'explore' }));
// In app.js:
window.addEventListener('qr:navigate', e => router.go(e.detail));
```

### L-012: PWA Service Worker Scope
**Pattern**: The service worker file must be at the root (`/sw.js`), not in a subdirectory.
**Wrong**: Serving sw.js from `/src/sw.js` — scope defaults to `/src/`, missing most pages
**Right**: `location = /sw.js { add_header Service-Worker-Allowed "/"; }` in NGINX

### L-013: SPA Hash Routing vs NGINX try_files
**Pattern**: Hash-based routing (`#/explore`) requires no server config — the browser never sends the hash to the server. Use it for PWAs with NGINX `try_files $uri /index.html`.
**Alternative**: HTML5 History API (`/explore`) requires NGINX to return `index.html` for ALL non-file paths.
**Decision**: Hash routing chosen — simpler NGINX config, works on any static host.

### L-014: ES Module Dynamic Import for Code Splitting
**Pattern**: Use `await import('./pages/wallet.js')` (dynamic) not `import` (static) for page modules. This splits the bundle and only loads each page when the user navigates to it.
**Benefit**: Initial load of app shell is fast (~5KB); wallet/profile/routes only load on demand.

### L-015: PWA Offline Strategy per Resource Type
**Pattern**: Different cache strategies per resource type.
- App shell (HTML/CSS/JS): **Cache-First** — must work offline
- API responses: **Network-First** — fresh data preferred, cached fallback
- Map tiles: **Stale-While-Revalidate** — cached for speed, refreshed in background
- Mutations (POST): **Network-only** — never cache write operations

## Session: Architectural Review — Domain Model Fixes

### L-016: Campaign as Aggregate Root
**Pattern**: When multiple domain objects (Anchor, Route, Reward, Story) all answer
to the same business concern, that concern should be an explicit aggregate root.
**Wrong**: Anchor is the entry point — business logic bleeds everywhere without context.
**Right**: `Organization → Campaign → Anchor/Route/Reward/Story`
Every claim, analytics event, and billing charge can now be tagged with a `campaign_id`.

### L-017: Organization vs Business
**Pattern**: "Business" models both gameplay (venue location, loyalty) and tenancy
(billing, ownership, team access). These are different concerns.
**Split**:
- `Organization` = SaaS tenant (billing, plan, max_campaigns, members)
- `Business` = venue/location within an org (physical place, GPS, hours)
- `Organization` has `businesses` (1:many); add `organization FK` to `Business`.

### L-018: Asset as First-Class Entity
**Pattern**: Scattered `asset_url` fields across Anchor, Campaign, Reward become
impossible to manage when the same 3D model is used by multiple products.
**Right**: `Asset(organization, name, type, file_url, polygon_count)` as a catalog.
Anchor.asset → Asset (FK), keep asset_url for backward compat during migration.

### L-019: GameEvent Replaces Scattered Event Tracking
**Pattern**: `AnchorClaim`, `DailyMetrics`, and analytics tasks all independently
record the same user action. Consumers (analytics, loyalty, notifications) duplicate
logic.
**Right**: `GameEvent` is append-only, self-contained, immutable.
`emit_game_event.delay(event_type, user_id, payload, campaign_id)` from every API view.
Consumers (`analytics.consume_game_event`, `loyalty.consume_game_event`) receive the
same event and independently update their projections.
Rule: **never UPDATE a GameEvent**. The model's `.save()` raises `ValueError` if `pk` exists.

### L-020: Rewards Is the Economic Engine
**Pattern**: An empty `rewards/` app signals unclear ownership of the economic layer.
**Right**: `Reward` = catalog template (org-owned, campaign-scoped, typed, inventoried).
`Coupon` (loyalty) = instance issued TO a user FROM a Reward template.
`RewardIssuance` = the join record linking the two.
This separates "what rewards exist" (Reward) from "what a user holds" (Coupon).

### L-021: AnchorType Enum Growth — Use Capabilities JSONField as Bridge
**Pattern**: AnchorType started at 10 values; will reach 30+ as products expand.
`if anchor.anchor_type == X` proliferates across views, serializers, AR engine.
**Bridge (non-breaking)**: add `capabilities = JSONField(default=list)` to Anchor.
Extra behaviours ("double_xp", "members_only", "time_limited", "weather_triggered")
live here without adding new TextChoices.
**Final destination**: `AnchorCapability` plugin model with strategy pattern —
migrate when capabilities exceed 5 unique values in production data.

### L-022: city/country Over Hardcoded neighborhood
**Pattern**: `neighborhood = CharField(default="Lavapiés")` breaks for any city
other than Madrid, and any neighbourhood other than Lavapiés.
**Right**: `city = CharField(default="Madrid")` + `country = CharField(default="ESP")`
as authoritative geographic context. `neighborhood` kept for backward compat but
deprecated in favour of `city + PostGIS geohash`.
