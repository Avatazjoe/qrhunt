"""
apps/organizations/models.py

Organization is the SaaS tenant unit.
A single user (owner) can have multiple Organizations.
Each Organization owns Campaigns, Assets, and Businesses.

Relationship map:
    User → Organization (1:many, via OrganizationMember)
    Organization → Business (1:many)  ← venues within the org
    Organization → Campaign (1:many)
    Organization → Asset (1:many)
"""
from django.db import models
from django.conf import settings
from django.utils.text import slugify
from apps.core.models import BaseModel


class Organization(BaseModel):
    """
    The top-level tenant.  Maps to a real-world entity: a bar group,
    a festival organiser, a city council, a brand.

    An Organization replaces the ambiguous "owner" FK scattered across
    Business, Anchor, etc. Everything billable lives here.
    """

    class PlanChoices(models.TextChoices):
        FREE       = "free",       "Free"
        STARTER    = "starter",    "Starter (€39/mo)"
        PRO        = "pro",        "Pro (€99/mo)"
        ENTERPRISE = "enterprise", "Enterprise (custom)"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_organizations",
    )
    name    = models.CharField(max_length=200)
    slug    = models.SlugField(max_length=200, unique=True)
    logo    = models.ImageField(upload_to="org_logos/", null=True, blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)

    # Plan & billing
    plan = models.CharField(
        max_length=20, choices=PlanChoices.choices, default=PlanChoices.FREE
    )
    stripe_customer_id = models.CharField(max_length=100, blank=True)
    is_active   = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)

    # Quota limits (enforced at the API layer)
    max_campaigns       = models.PositiveSmallIntegerField(default=3)
    max_anchors         = models.PositiveIntegerField(default=50)
    max_active_campaigns = models.PositiveSmallIntegerField(default=1)

    # Geographic footprint (which cities this org operates in)
    primary_city    = models.CharField(max_length=100, default="Madrid")
    primary_country = models.CharField(max_length=3, default="ESP")

    class Meta:
        db_table = "organizations"
        indexes = [models.Index(fields=["plan", "is_active"])]

    def __str__(self):
        return f"{self.name} [{self.plan}]"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug, n = base, 1
            while Organization.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"; n += 1
            self.slug = slug
        super().save(*args, **kwargs)


class OrganizationMember(BaseModel):
    """
    Maps Users to Organizations with a role.
    Allows agencies/teams to manage multiple orgs.
    """

    class RoleChoices(models.TextChoices):
        OWNER   = "owner",   "Owner"
        ADMIN   = "admin",   "Admin"
        EDITOR  = "editor",  "Editor"
        ANALYST = "analyst", "Analyst (read-only)"

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="members"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="org_memberships"
    )
    role      = models.CharField(max_length=15, choices=RoleChoices.choices, default=RoleChoices.EDITOR)
    is_active = models.BooleanField(default=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="sent_invitations",
    )

    class Meta:
        db_table = "organization_members"
        unique_together = ("organization", "user")

    def __str__(self):
        return f"{self.user.email} @ {self.organization.name} ({self.role})"
