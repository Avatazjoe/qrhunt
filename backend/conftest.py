"""
backend/conftest.py
Shared pytest fixtures for the entire test suite.
"""
import pytest
from django.contrib.gis.geos import Point
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    """A regular authenticated user."""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    u = User.objects.create_user(
        email="hunter@qrevents.app",
        username="hunter",
        password="testpassword123",
        is_verified=True,
    )
    return u


@pytest.fixture
def admin_user(db):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    return User.objects.create_superuser(
        email="admin@qrevents.app",
        username="admin",
        password="adminpassword123",
    )


@pytest.fixture
def auth_client(api_client, user):
    """API client pre-authenticated as `user`."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {str(refresh.access_token)}")
    return api_client


@pytest.fixture
def business(db, user):
    """A sample business in Lavapiés."""
    from apps.businesses.models import Business
    return Business.objects.create(
        owner=user,
        name="Bar Alegría",
        slug="bar-alegria",
        category=Business.CategoryChoices.BAR,
        location=Point(-3.7038, 40.4123, srid=4326),
        address="Calle Embajadores 42, Madrid",
        neighborhood="Lavapiés",
        city="Madrid",
        subscription_tier=Business.SubscriptionTierChoices.SMART,
        is_active=True,
    )


@pytest.fixture
def anchor(db, business):
    """A standard reward anchor near Lavapiés centre."""
    from apps.anchors.models import Anchor
    from django.utils import timezone

    return Anchor.objects.create(
        anchor_type=Anchor.AnchorType.REWARD,
        title="Hidden Tapas Reward",
        location=Point(-3.7038, 40.4123, srid=4326),
        radius=20,
        rarity=Anchor.RarityChoices.RARE,
        xp_reward=50,
        active_from=timezone.now() - timezone.timedelta(hours=1),
        active_until=timezone.now() + timezone.timedelta(hours=24),
        max_claims=100,
        remaining_claims=100,
        business=business,
        is_active=True,
    )


@pytest.fixture
def exhausted_anchor(db, business):
    """An anchor with no remaining claims."""
    from apps.anchors.models import Anchor
    from django.utils import timezone

    return Anchor.objects.create(
        anchor_type=Anchor.AnchorType.REWARD,
        title="Sold Out Reward",
        location=Point(-3.7038, 40.4123, srid=4326),
        radius=20,
        rarity=Anchor.RarityChoices.COMMON,
        xp_reward=10,
        active_from=timezone.now() - timezone.timedelta(hours=1),
        max_claims=5,
        remaining_claims=0,
        business=business,
        is_active=True,
    )


# ── New architectural fixtures ─────────────────────────────────────────────────

@pytest.fixture
def org(db, user):
    """A sample Organization owned by the test user."""
    from apps.organizations.models import Organization, OrganizationMember
    o = Organization.objects.create(
        owner=user,
        name="Test Organisation",
        primary_city="Madrid",
        primary_country="ESP",
        plan=Organization.PlanChoices.PRO,
        is_active=True,
        is_verified=True,
    )
    OrganizationMember.objects.create(
        organization=o, user=user, role=OrganizationMember.RoleChoices.OWNER
    )
    return o


@pytest.fixture
def campaign(db, org):
    """A sample active Campaign under the test org."""
    from apps.campaigns.models import Campaign
    from django.utils import timezone
    from datetime import timedelta
    return Campaign.objects.create(
        organization=org,
        title="Test Campaign",
        campaign_type=Campaign.CampaignType.EXPLORATION,
        status=Campaign.StatusChoices.ACTIVE,
        starts_at=timezone.now() - timedelta(hours=1),
        ends_at=timezone.now() + timedelta(days=30),
        city="Madrid",
        country="ESP",
    )


@pytest.fixture
def asset(db, org):
    """A sample GLB asset."""
    from apps.assets.models import Asset
    return Asset.objects.create(
        organization=org,
        name="Test Chest",
        asset_type=Asset.AssetType.GLB,
        file_url="https://assets.qrevents.app/test_chest.glb",
        is_public=False,
    )
