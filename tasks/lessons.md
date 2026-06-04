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
