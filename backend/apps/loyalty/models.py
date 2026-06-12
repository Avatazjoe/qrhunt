"""
apps/loyalty/models.py
The full loyalty engine: stamp cards, one-time coupons,
cashback wallets, multi-visit memberships, and birthday rewards.
"""
import secrets
import string
from django.db import models
from django.conf import settings
from django.utils import timezone

from apps.core.models import BaseModel


class StampCard(BaseModel):
    """
    A stamp-based loyalty card for a specific business.
    e.g. "5 beers → 1 free" or "10 visits → cocktail"
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stamp_cards")
    business = models.ForeignKey("businesses.Business", on_delete=models.CASCADE, related_name="stamp_cards")
    stamps_required = models.PositiveSmallIntegerField(default=5)
    current_stamps = models.PositiveSmallIntegerField(default=0)
    completion_reward_description = models.CharField(max_length=200, blank=True)
    times_completed = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    # Double-stamp configuration (set by business)
    double_stamp_days = models.JSONField(
        default=list,
        help_text='Days with double stamps. e.g. ["tue", "wed"]'
    )
    double_stamp_start_hour = models.PositiveSmallIntegerField(null=True, blank=True)
    double_stamp_end_hour = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        db_table = "stamp_cards"
        unique_together = ("user", "business")

    def __str__(self):
        return f"{self.user.email} @ {self.business.name} ({self.current_stamps}/{self.stamps_required})"

    @property
    def progress_pct(self) -> float:
        return (self.current_stamps / self.stamps_required) * 100 if self.stamps_required else 0

    @property
    def is_double_stamp_active(self) -> bool:
        """Check if double stamps apply right now."""
        if not self.double_stamp_days:
            return False
        now = timezone.localtime()
        day = now.strftime("%a").lower()[:3]  # "mon", "tue", etc.
        if day not in self.double_stamp_days:
            return False
        if self.double_stamp_start_hour is not None and self.double_stamp_end_hour is not None:
            return self.double_stamp_start_hour <= now.hour < self.double_stamp_end_hour
        return True

    def add_stamp(self, count: int = 1) -> dict:
        """
        Add stamps, respecting double-stamp rules.
        Returns {'stamps_added': int, 'completed': bool, 'current': int}.
        """
        if self.is_double_stamp_active:
            count *= 2
        self.current_stamps += count
        completed = False
        if self.current_stamps >= self.stamps_required:
            self.current_stamps -= self.stamps_required
            self.times_completed += 1
            completed = True
        self.save(update_fields=["current_stamps", "times_completed"])
        return {"stamps_added": count, "completed": completed, "current": self.current_stamps}


class StampEvent(BaseModel):
    """Audit log for each stamp issued."""

    class Source(models.TextChoices):
        ANCHOR = "anchor", "Anchor"
        MANUAL = "manual", "Manual"
        PURCHASE = "purchase", "Purchase"

    stamp_card = models.ForeignKey(StampCard, on_delete=models.CASCADE, related_name="events")
    stamps_added = models.PositiveSmallIntegerField(default=1)
    was_double = models.BooleanField(default=False)
    source = models.CharField(
        max_length=30,
        choices=Source.choices,
        default=Source.ANCHOR,
    )
    anchor = models.ForeignKey(
        "anchors.Anchor", null=True, blank=True, on_delete=models.SET_NULL
    )
    completed_card = models.BooleanField(default=False)

    class Meta:
        db_table = "stamp_events"


class Coupon(BaseModel):
    """
    Single-use coupon issued to a user.
    Token is HMAC-safe random, validated server-side on redemption.
    """

    class DiscountType(models.TextChoices):
        FREE_ITEM = "free_item", "Free Item"
        PERCENTAGE = "percentage", "Percentage Discount"
        FIXED = "fixed", "Fixed Amount Off"
        BOGO = "bogo", "2-for-1"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coupons")
    business = models.ForeignKey("businesses.Business", on_delete=models.CASCADE, related_name="coupons")
    anchor = models.ForeignKey(
        "anchors.Anchor", null=True, blank=True, on_delete=models.SET_NULL, related_name="coupons"
    )

    code = models.CharField(max_length=32, unique=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    discount_type = models.CharField(
        max_length=15,
        choices=DiscountType.choices,
        default=DiscountType.FREE_ITEM,
    )
    discount_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    expires_at = models.DateTimeField()
    is_redeemed = models.BooleanField(default=False, db_index=True)
    redeemed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "coupons"
        indexes = [
            models.Index(fields=["user", "is_redeemed"]),
            models.Index(fields=["code"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return f"{self.code} — {self.title} ({self.user.email})"

    def save(self, *args, **kwargs):
        if not self.code:
            alphabet = string.ascii_uppercase + string.digits
            self.code = "".join(secrets.choice(alphabet) for _ in range(8))
        super().save(*args, **kwargs)

    @property
    def is_valid(self) -> bool:
        return not self.is_redeemed and timezone.now() < self.expires_at


class CashbackWallet(BaseModel):
    """Per-user, per-business cashback balance."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cashback_wallets")
    business = models.ForeignKey("businesses.Business", on_delete=models.CASCADE, related_name="cashback_wallets")
    pending_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_earned = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_redeemed = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        db_table = "cashback_wallets"
        unique_together = ("user", "business")

    def __str__(self):
        return f"{self.user.email} @ {self.business.name} — €{self.pending_balance}"


class CashbackTransaction(BaseModel):
    """Audit log for cashback credits and debits."""

    class TransactionType(models.TextChoices):
        CREDIT = "credit", "Credit"
        DEBIT = "debit", "Debit (Redemption)"

    wallet = models.ForeignKey(CashbackWallet, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    transaction_type = models.CharField(
        max_length=15,
        choices=TransactionType.choices,
    )
    description = models.CharField(max_length=200)
    reference = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "cashback_transactions"


class Membership(BaseModel):
    """Monthly subscription to a business or multi-venue pass."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    business = models.ForeignKey("businesses.Business", on_delete=models.CASCADE, related_name="memberships")
    tier_name = models.CharField(max_length=100)
    price_monthly = models.DecimalField(max_digits=8, decimal_places=2)
    benefits = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True, db_index=True)
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    auto_renew = models.BooleanField(default=True)

    class Meta:
        db_table = "memberships"
        indexes = [models.Index(fields=["user", "is_active"])]

    def __str__(self):
        return f"{self.user.email} — {self.tier_name} @ {self.business.name}"

    @property
    def is_currently_valid(self) -> bool:
        return self.is_active and timezone.now() < self.expires_at
