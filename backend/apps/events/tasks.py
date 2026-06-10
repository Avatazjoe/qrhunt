"""apps/events/tasks.py — async event emission + consumer fan-out"""
import logging
from celery import shared_task
logger = logging.getLogger(__name__)

@shared_task(name="apps.events.tasks.emit_game_event")
def emit_game_event(event_type: str, user_id: str = None, payload: dict = None,
                    campaign_id: str = None, organization_id: str = None,
                    lat: float = None, lng: float = None,
                    session_id: str = "", platform: str = ""):
    """
    Persist a GameEvent row then fan out to all registered consumers.
    Called with .delay() from API views to keep request latency low.
    """
    from .models import GameEvent
    from django.contrib.gis.geos import Point

    kwargs = dict(
        event_type=event_type,
        payload=payload or {},
        session_id=session_id,
        platform=platform,
    )
    if user_id:         kwargs["user_id"]         = user_id
    if campaign_id:     kwargs["campaign_id"]      = campaign_id
    if organization_id: kwargs["organization_id"]  = organization_id
    if lat and lng:     kwargs["location"]         = Point(lng, lat, srid=4326)

    event = GameEvent.objects.create(**kwargs)

    # ── Consumer fan-out ──────────────────────────────────────────────────
    _dispatch_to_consumers(event)
    return str(event.id)


def _dispatch_to_consumers(event):
    """
    Route events to registered consumers.
    Add new consumers here; they run in the same Celery task.
    """
    from apps.analytics.tasks  import consume_game_event as analytics_consumer
    from apps.loyalty.tasks    import consume_game_event as loyalty_consumer

    for consumer in [analytics_consumer, loyalty_consumer]:
        try:
            consumer(event)
        except Exception as exc:
            logger.exception("Event consumer %s failed for event %s: %s",
                             consumer.__name__, event.id, exc)


@shared_task(name="apps.events.tasks.replay_events_for_campaign")
def replay_events_for_campaign(campaign_id: str):
    """
    Replay all events for a campaign — useful after deploying a new consumer.
    WARNING: can trigger duplicate notifications; use with care.
    """
    from .models import GameEvent
    events = GameEvent.objects.filter(campaign_id=campaign_id).order_by("occurred_at")
    logger.info("Replaying %d events for campaign %s", events.count(), campaign_id)
    for event in events:
        _dispatch_to_consumers(event)
    return {"replayed": events.count()}
