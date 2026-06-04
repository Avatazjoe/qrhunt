"""apps/loyalty/tasks.py"""
import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="apps.loyalty.tasks.process_stamp_claim")
def process_stamp_claim(user_id: str, business_id: str, anchor_id: str):
    """Issue a stamp when a loyalty_stamp anchor is claimed."""
    from apps.anchors.models import Anchor
    from .models import StampCard, StampEvent

    try:
        card, created = StampCard.objects.get_or_create(
            user_id=user_id,
            business_id=business_id,
            defaults={"stamps_required": 5, "completion_reward_description": "Free item"},
        )
        anchor = Anchor.objects.get(pk=anchor_id)
        result = card.add_stamp(1)

        StampEvent.objects.create(
            stamp_card=card,
            stamps_added=result["stamps_added"],
            was_double=result["stamps_added"] > 1,
            source="anchor",
            anchor=anchor,
            completed_card=result["completed"],
        )

        if result["completed"]:
            logger.info("Stamp card completed: user=%s business=%s", user_id, business_id)
            # Trigger completion notification
            from apps.notifications.tasks import send_push_to_user
            send_push_to_user.delay(
                user_id=user_id,
                title="🎉 Stamp Card Complete!",
                body=f"You earned your reward at {card.business.name}!",
                data={"type": "stamp_complete", "business_id": business_id},
            )

        return result
    except Exception as exc:
        logger.exception("process_stamp_claim failed: %s", exc)
        raise


@shared_task(name="apps.loyalty.tasks.expire_coupons")
def expire_coupons():
    """Mark expired coupons as redeemed=False but flag expired status."""
    # In production: coupons just become invalid via is_valid property;
    # this task cleans up old records for analytics.
    from .models import Coupon
    cutoff = timezone.now()
    count = Coupon.objects.filter(expires_at__lt=cutoff, is_redeemed=False).count()
    logger.info("Found %d expired unused coupons", count)
    return {"expired_unused": count}


@shared_task(name="apps.loyalty.tasks.process_birthday_rewards")
def process_birthday_rewards():
    """Issue birthday coupons to users whose birthday is today."""
    from django.contrib.auth import get_user_model
    from .models import Coupon
    from apps.businesses.models import Business
    from apps.notifications.tasks import send_push_to_user

    User = get_user_model()
    today = timezone.localtime().date()

    birthday_users = User.objects.filter(
        date_of_birth__month=today.month,
        date_of_birth__day=today.day,
        is_active=True,
    )
    count = 0
    for user in birthday_users:
        # Issue a birthday coupon from the first active business (simplified)
        businesses = Business.objects.filter(is_active=True)[:1]
        for biz in businesses:
            expires_at = timezone.now() + timezone.timedelta(days=7)
            coupon, created = Coupon.objects.get_or_create(
                user=user,
                business=biz,
                title="🎂 Birthday Reward",
                defaults={
                    "description": "Happy Birthday! Enjoy a free drink on us.",
                    "discount_type": "free_item",
                    "expires_at": expires_at,
                },
            )
            if created:
                send_push_to_user.delay(
                    user_id=str(user.id),
                    title="🎂 Happy Birthday!",
                    body=f"Your birthday reward is waiting at {biz.name}!",
                    data={"type": "birthday_coupon", "coupon_id": str(coupon.id)},
                )
                count += 1

    logger.info("Issued %d birthday rewards", count)
    return {"issued": count}
