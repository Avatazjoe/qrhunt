"""apps/campaigns/tasks.py"""
import logging
from celery import shared_task
logger = logging.getLogger(__name__)

@shared_task(name="apps.campaigns.tasks.expire_ended_campaigns")
def expire_ended_campaigns():
    """Mark campaigns whose end date has passed as ENDED."""
    from .models import Campaign
    from django.utils import timezone
    expired = Campaign.objects.filter(
        status=Campaign.StatusChoices.ACTIVE,
        ends_at__lt=timezone.now(),
    )
    count = expired.update(status=Campaign.StatusChoices.ENDED)
    if count:
        logger.info("Expired %d campaigns", count)
    return {"expired": count}
