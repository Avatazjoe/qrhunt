"""apps/analytics/tasks.py"""
import logging
from celery import shared_task
logger = logging.getLogger(__name__)

@shared_task(name="apps.analytics.tasks.track_event")
def track_event(user_id: str, event_type: str, data: dict = None, lat: float = None, lng: float = None):
    from .models import AnalyticsEvent
    from django.contrib.gis.geos import Point
    kwargs = {"event_type": event_type, "data": data or {}}
    if user_id:
        kwargs["user_id"] = user_id
    if lat and lng:
        kwargs["location"] = Point(lng, lat, srid=4326)
    AnalyticsEvent.objects.create(**kwargs)

@shared_task(name="apps.analytics.tasks.compute_daily_metrics")
def compute_daily_metrics():
    from django.utils import timezone
    from django.contrib.auth import get_user_model
    from .models import AnalyticsEvent, DailyMetrics
    User = get_user_model()
    today = timezone.localtime().date()
    start = timezone.datetime.combine(today, timezone.datetime.min.time(), tzinfo=timezone.get_current_timezone())
    end = start + timezone.timedelta(days=1)
    
    events = AnalyticsEvent.objects.filter(created_at__gte=start, created_at__lt=end)
    claims = events.filter(event_type="anchor_claimed").count()
    DailyMetrics.objects.update_or_create(date=today, defaults={
        "dau": User.objects.filter(last_login__gte=start).count(),
        "new_users": User.objects.filter(date_joined__gte=start).count(),
        "anchor_claims": claims,
    })
    return {"date": str(today), "claims": claims}


def consume_game_event(event):
    """
    Analytics consumer for GameEvent.
    Called synchronously from events.tasks._dispatch_to_consumers.
    Increments the relevant DailyMetrics counter for this event type.
    """
    from .models import DailyMetrics
    from django.utils import timezone

    today = timezone.localtime(event.occurred_at).date()
    metrics, _ = DailyMetrics.objects.get_or_create(date=today)

    field_map = {
        "anchor_claimed":       "anchor_claims",
        "coupon_redeemed":      "coupon_redemptions",
        "stamp_card_completed": "stamp_completions",
        "route_completed":      "routes_completed",
    }
    field = field_map.get(event.event_type)
    if field:
        DailyMetrics.objects.filter(pk=metrics.pk).update(**{field: getattr(metrics, field) + 1})

    if event.event_type == "xp_awarded":
        xp = event.payload.get("xp", 0)
        DailyMetrics.objects.filter(pk=metrics.pk).update(
            total_xp_awarded=metrics.total_xp_awarded + xp
        )
