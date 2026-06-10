"""
apps/rewards/models.py

Reviewer concern:
  "Rewards is empty. It tends to become the economic engine.
   Give it serious attention."

Reward is a catalog item owned by an Organization, attached to a Campaign.
One Reward can be dispensed by many Anchors (or by campaign completion).

Relationship:
    Organization → Campaign → Reward
                                 └── Anchor (via anchor.reward_template)
                                 └── CampaignCompletion reward

Reward vs loyalty models:
    - Coupon     (apps/loyalty) = single-use instance issued TO a user
    - StampCard  (apps/loyalty) = per-user progress tracker
    - Reward     (apps/rewards) = catalog template owned by org/campaign
    A Coupon is generated FROM a Reward template when a user claims an anchor.
"""
from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel


class Reward(BaseModel):

    class RewardType(models.TextChoices):
        GIFT_CARD       = "gift_card",        "Digital Gift Card"
        DISCOUNT_PCT    = "discount_pct",     "Percentage Discount"
        DISCOUNT_FIXED  = "discount_fixed",   "Fixed Amount Off"
        FREE_ITEM       = "free_item",        "Free Item / Drink / Food"
        BOGO            = "bogo",             "Buy-One-Get-One"
        XP_BOOST        = "xp_boost",         "XP Multiplier"
        COLLECTIBLE     = "collectible",      "Digital Collectible"
        EVENT_TICKET    = "event_ticket",     "Event Access Ticket"
        MEMBERSHIP_TRIAL = "membership_trial","Membership Trial"
        CASHBACK        = "cashback",         "Cashback Credit"
        CUSTOM          = "custom",           "Custom (see description)"

    class RedemptionMethod(models.TextChoices):
        AUTOMATIC  = "automatic",  "Automatic (no staff needed)"
        STAFF_QR   = "staff_qr",   "Staff scans QR at point of sale"
        ONLINE     = "online",     "Online redemption URL"
        MANUAL     = "manual",     "Manual (show screen to staff)"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="rewards",
    )
    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="rewards",
        help_text="Optional — rewards can exist outside a campaign (loyalty rewards)."
    )

    # Identity
    title       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    reward_type = models.CharField(max_length=20, choices=RewardType.choices)
    terms       = models.TextField(blank=True, help_text="Terms and conditions shown to user.")

    # Value
    value = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Monetary value (EUR) or XP amount depending on type."
    )
    currency = models.CharField(max_length=3, default="EUR")

    # Inventory
    total_quantity     = models.PositiveIntegerField(
        null=True, blank=True, help_text="Null = unlimited."
    )
    remaining_quantity = models.PositiveIntegerField(null=True, blank=True)
    total_redeemed     = models.PositiveIntegerField(default=0)

    # Time window
    valid_from  = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField(null=True, blank=True)

    # Redemption
    redemption_method = models.CharField(
        max_length=15, choices=RedemptionMethod.choices, default=RedemptionMethod.STAFF_QR
    )
    redemption_url  = models.URLField(blank=True)
    coupon_ttl_days = models.PositiveSmallIntegerField(
        default=30, help_text="How many days the generated coupon is valid after issue."
    )

    # Media
    image = models.ForeignKey(
        "assets.Asset",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="reward_images",
    )

    # Status
    is_active  = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        db_table = "rewards"
        indexes  = [
            models.Index(fields=["organization", "reward_type", "is_active"]),
            models.Index(fields=["campaign", "is_active"]),
        ]

    def __str__(self):
        return f"[{self.reward_type}] {self.title}"

    def save(self, *args, **kwargs):
        # Sync remaining_quantity with total_quantity on first save
        if self.total_quantity is not None and self.remaining_quantity is None:
            self.remaining_quantity = self.total_quantity
        super().save(*args, **kwargs)

    @property
    def is_available(self) -> bool:
        if not self.is_active:
            return False
        now = timezone.now()
        if now < self.valid_from:
            return False
        if self.valid_until and now > self.valid_until:
            return False
        if self.total_quantity is not None and (self.remaining_quantity or 0) <= 0:
            return False
        return True


class RewardIssuance(BaseModel):
    """
    Records each time a Reward was issued to a user (generated a Coupon or credit).
    Links the catalog Reward to the loyalty Coupon instance.
    """
    reward  = models.ForeignKey(Reward, on_delete=models.CASCADE, related_name="issuances")
    user    = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="reward_issuances"
    )
    coupon  = models.OneToOneField(
        "loyalty.Coupon",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="reward_issuance",
    )
    anchor  = models.ForeignKey(
        "anchors.Anchor", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="reward_issuances",
    )
    campaign = models.ForeignKey(
        "campaigns.Campaign", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="reward_issuances",
    )

    class Meta:
        db_table = "reward_issuances"
        indexes  = [models.Index(fields=["reward", "user"])]

    def __str__(self):
        return f"{self.user.email} ← {self.reward.title}"
