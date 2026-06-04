"""apps/anchors/tasks.py"""
import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="apps.anchors.tasks.expire_inactive_anchors")
def expire_inactive_anchors():
    """
    Deactivate anchors whose active_until has passed or whose inventory is exhausted.
    Runs every 60 seconds via Celery Beat.
    """
    from .models import Anchor
    now = timezone.now()

    expired_by_time = Anchor.objects.filter(
        is_active=True,
        active_until__lt=now,
    )
    count_time = expired_by_time.update(is_active=False)

    expired_by_stock = Anchor.objects.filter(
        is_active=True,
        max_claims__isnull=False,
        remaining_claims=0,
    )
    count_stock = expired_by_stock.update(is_active=False)

    total = count_time + count_stock
    if total:
        logger.info("Expired %d anchors (%d by time, %d by stock)", total, count_time, count_stock)
    return {"expired": total}
