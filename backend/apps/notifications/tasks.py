"""apps/notifications/tasks.py"""
import logging
from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(name="apps.notifications.tasks.send_push_to_user", bind=True, max_retries=3)
def send_push_to_user(self, user_id: str, title: str, body: str, data: dict = None):
    """Send a push notification to a specific user via OneSignal."""
    from django.contrib.auth import get_user_model
    from .onesignal import send_to_player
    from .models import NotificationLog

    User = get_user_model()
    try:
        user = User.objects.get(pk=user_id)
        if not user.onesignal_player_id:
            logger.debug("User %s has no OneSignal player ID, skipping push.", user_id)
            return

        result = send_to_player(user.onesignal_player_id, title, body, data)

        NotificationLog.objects.create(
            user=user,
            title=title,
            body=body,
            notification_type=data.get("type", "generic") if data else "generic",
            data=data or {},
            onesignal_id=result.get("id", ""),
            was_sent=bool(result.get("id")),
        )
    except Exception as exc:
        logger.error("send_push_to_user failed for user %s: %s", user_id, exc)
        raise self.retry(exc=exc, countdown=60)


@shared_task(name="apps.notifications.tasks.send_proximity_notifications")
def send_proximity_notifications():
    """
    Runs every 2 minutes.
    Find users with a recent location update, check for nearby active anchors,
    and push notifications if new anchors are in range.
    Reads user positions from the UserProfile (not real-time GPS stream).
    """
    from django.utils import timezone
    from django.contrib.auth import get_user_model
    from apps.users.models import UserProfile
    from apps.anchors.models import Anchor
    from apps.core.geospatial import get_nearby_queryset, make_point
    from .onesignal import send_to_players

    User = get_user_model()
    stale_after = timezone.now() - timezone.timedelta(minutes=10)

    active_profiles = UserProfile.objects.filter(
        last_location_at__gte=stale_after,
        last_lat__isnull=False,
        last_lng__isnull=False,
        user__onesignal_player_id__gt="",
    ).select_related("user")

    if not active_profiles.exists():
        return {"notified": 0}

    notified = 0
    for profile in active_profiles:
        nearby = get_nearby_queryset(
            Anchor.objects.filter(is_active=True),
            profile.last_lat, profile.last_lng,
            radius_m=100,  # tight radius for push triggers
        )
        active_nearby = [a for a in nearby if a.is_currently_active]
        if active_nearby:
            anchor = active_nearby[0]
            send_push_to_user.delay(
                user_id=str(profile.user.id),
                title=f"📍 {anchor.title} nearby!",
                body=f"{anchor.xp_reward} XP • {anchor.rarity.title()} • within range",
                data={"type": "nearby_anchor", "anchor_id": str(anchor.id)},
            )
            notified += 1

    return {"notified": notified}


@shared_task(name="apps.notifications.tasks.send_event_notification")
def send_event_notification(event_id: str):
    """Notify users near a newly activated event anchor."""
    # Simplified: broadcast to 'All' segment; production uses geo-segments
    from .onesignal import send_to_segment
    send_to_segment("All", "🎉 New event near you!", "Open qrevents Hunt to discover it.", {"type": "new_event", "event_id": event_id})
