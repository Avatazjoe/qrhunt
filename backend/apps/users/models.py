"""
apps/users/models.py
Custom User model and UserProfile with XP/progression tracking.
"""
from django.contrib.auth.models import AbstractUser
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.conf import settings

from apps.core.models import BaseModel


class User(AbstractUser):
    """
    Extended User model.
    username / email / password come from AbstractUser.
    """

    class FactionChoices(models.TextChoices):
        NONE = "none", "None"
        EXPLORERS = "explorers", "Explorers"
        FOODIES = "foodies", "Foodies"
        ARTISTS = "artists", "Artists"
        HISTORIANS = "historians", "Historians"

    email = models.EmailField(unique=True)
    onesignal_player_id = models.CharField(max_length=256, blank=True, default="")
    is_verified = models.BooleanField(default=False)
    faction = models.CharField(
        max_length=20,
        choices=FactionChoices.choices,
        default=FactionChoices.NONE,
    )
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    preferred_language = models.CharField(max_length=5, default="es")
    accepts_marketing = models.BooleanField(default=False)

    # Fix clash with auth.User if swap fails or during migration transitions
    groups = models.ManyToManyField(
        "auth.Group",
        verbose_name="groups",
        blank=True,
        help_text="The groups this user belongs to.",
        related_name="custom_user_set",
        related_query_name="user",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        verbose_name="user permissions",
        blank=True,
        help_text="Specific permissions for this user.",
        related_name="custom_user_set",
        related_query_name="user",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["faction"]),
        ]

    def __str__(self):
        return self.email

    @property
    def level(self):
        thresholds = settings.QREVENTS_HUNT["LEVEL_XP_THRESHOLDS"]
        xp = getattr(self, "_xp_cache", None)
        if xp is None:
            try:
                xp = self.profile.xp
            except UserProfile.DoesNotExist:
                return 1
        for i, threshold in enumerate(reversed(thresholds)):
            if xp >= threshold:
                return len(thresholds) - i
        return 1


class UserProfile(BaseModel):
    """
    Game progression and loyalty data for a user.
    1:1 with User, created via signal.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    xp = models.PositiveIntegerField(default=0)
    total_distance_walked_m = models.FloatField(default=0.0)
    anchors_discovered = models.PositiveIntegerField(default=0)
    routes_completed = models.PositiveIntegerField(default=0)
    quests_completed = models.PositiveIntegerField(default=0)
    referral_count = models.PositiveIntegerField(default=0)
    referral_code = models.CharField(max_length=12, unique=True, blank=True)

    # Streak tracking
    current_streak_days = models.PositiveIntegerField(default=0)
    longest_streak_days = models.PositiveIntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)

    # Last known location (for proximity push, never stored long-term)
    last_lat = models.FloatField(null=True, blank=True)
    last_lng = models.FloatField(null=True, blank=True)
    last_location_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"Profile({self.user.email})"

    def add_xp(self, amount: int, reason: str = "") -> int:
        """Add XP and return new total. Caller is responsible for saving."""
        self.xp += amount
        return self.xp

    def save(self, *args, **kwargs):
        if not self.referral_code:
            import secrets
            import string
            alphabet = string.ascii_uppercase + string.digits
            self.referral_code = "".join(secrets.choice(alphabet) for _ in range(8))
        super().save(*args, **kwargs)


class UserBadge(BaseModel):
    """Badges earned by a user."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="badges",
    )
    badge_key = models.CharField(max_length=64)
    badge_name = models.CharField(max_length=128)
    badge_emoji = models.CharField(max_length=8, default="🏆")
    earned_at = models.DateTimeField(auto_now_add=True)
    route = models.ForeignKey(
        "routes.Route",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="awarded_badges",
    )

    class Meta:
        db_table = "user_badges"
        unique_together = ("user", "badge_key")

    def __str__(self):
        return f"{self.user.email} — {self.badge_name}"
