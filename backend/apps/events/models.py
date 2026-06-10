"""
apps/events/models.py

GameEvent is an append-only domain event log.

Reviewer concern:
  "AnchorClaim is already registering an event. You will replicate this
   logic across five apps. Create a proper Event model and let
   Analytics, Loyalty, Notifications, and Achievements CONSUME events."

Event flow:
    User action → API view → saves domain model (AnchorClaim etc.)
                           → fires GameEvent (async via Celery)
                           → consumers:
                               - analytics: aggregate into DailyMetrics
                               - loyalty: check quest/stamp progress
                               - notifications: trigger proximity alerts
                               - achievements: award badges

This is not a replacement for the domain models (Anchor, Route, etc.)
It is an audit log + event bus that decouples producers from consumers.

RULES:
  1. Never UPDATE a GameEvent row. Append-only.
  2. Never DELETE GameEvent rows (use soft flags on consumers instead).
  3. Payload should be self-contained (no FK joins needed to read it).
"""
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel


class GameEvent(BaseModel):
    """
    Immutable domain event.
    One row per player action. Written once, never changed.
    """

    # ── Event type catalogue ───────────────────────────────────────────────
    class EventType(models.TextChoices):
        # Anchor lifecycle
        ANCHOR_VIEWED   = "anchor_viewed",   "Anchor Viewed (entered geofence)"
        ANCHOR_CLAIMED  = "anchor_claimed",  "Anchor Claimed"
        ANCHOR_MISSED   = "anchor_missed",   "Anchor Missed (expired before claim)"

        # Route
        ROUTE_STARTED   = "route_started",   "Route Started"
        ROUTE_CHECKPOINT = "route_checkpoint", "Route Checkpoint Reached"
        ROUTE_COMPLETED = "route_completed", "Route Completed"
        ROUTE_ABANDONED = "route_abandoned", "Route Abandoned"

        # Quest
        QUEST_STARTED   = "quest_started",   "Quest Started"
        QUEST_COMPLETED = "quest_completed",  "Quest Completed"

        # Loyalty
        STAMP_ISSUED    = "stamp_issued",    "Stamp Issued"
        STAMP_CARD_COMPLETED = "stamp_card_completed", "Stamp Card Completed"
        COUPON_ISSUED   = "coupon_issued",   "Coupon Issued"
        COUPON_REDEEMED = "coupon_redeemed", "Coupon Redeemed"
        CASHBACK_EARNED = "cashback_earned", "Cashback Earned"
        MEMBERSHIP_STARTED = "membership_started", "Membership Started"

        # Reward
        REWARD_UNLOCKED = "reward_unlocked", "Reward Unlocked"
        REWARD_REDEEMED = "reward_redeemed", "Reward Redeemed"

        # Social
        REFERRAL_SENT   = "referral_sent",   "Referral Link Sent"
        REFERRAL_CONVERTED = "referral_converted", "Referral Converted"

        # Session
        SESSION_STARTED = "session_started", "Exploration Session Started"
        SESSION_ENDED   = "session_ended",   "Exploration Session Ended"

        # XP / levelling
        XP_AWARDED      = "xp_awarded",      "XP Awarded"
        LEVEL_UP        = "level_up",         "Level Up"
        BADGE_AWARDED   = "badge_awarded",    "Badge Awarded"

    # ── Core fields ────────────────────────────────────────────────────────
    event_type = models.CharField(
        max_length=30, choices=EventType.choices, db_index=True
    )

    # Who did it (null = anonymous / system event)
    user = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="game_events",
        db_index=True,
    )

    # Organisational context
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="game_events",
    )
    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="game_events",
    )

    # Session grouping (UUID shared across events in one app session)
    session_id = models.CharField(max_length=64, blank=True, db_index=True)

    # Self-contained payload — no joins needed to process this event
    payload = models.JSONField(
        default=dict,
        help_text=(
            "Self-contained event data. Example for anchor_claimed: "
            '{"anchor_id":"…","anchor_type":"reward","rarity":"rare",'
            '"xp":50,"business_id":"…","campaign_id":"…"}'
        ),
    )

    # Where it happened
    location = gis_models.PointField(srid=4326, null=True, blank=True, spatial_index=True)

    # When it actually happened (may differ from created_at if offline-synced)
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)

    # Device / client metadata
    device_id   = models.CharField(max_length=200, blank=True)
    app_version = models.CharField(max_length=20,  blank=True)
    platform    = models.CharField(
        max_length=10, blank=True,
        help_text="flutter | web-native | web"
    )

    class Meta:
        db_table = "game_events"
        indexes  = [
            models.Index(fields=["event_type", "occurred_at"]),
            models.Index(fields=["user",        "event_type"]),
            models.Index(fields=["campaign",    "event_type"]),
            models.Index(fields=["session_id"]),
            models.Index(fields=["occurred_at"]),
        ]
        ordering = ["-occurred_at"]
        # Prevent accidental updates at the DB constraint level
        # (enforced in the API layer too)

    def __str__(self):
        user = self.user.email if self.user else "anon"
        return f"[{self.event_type}] {user} @ {self.occurred_at:%Y-%m-%d %H:%M}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError(
                "GameEvent is immutable. Create a new event instead of updating."
            )
        super().save(*args, **kwargs)
