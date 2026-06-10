"""
backend/apps/organizations/tests/test_models.py
Tests for the four new architectural layers introduced by the review:
  Organization, Campaign, Asset, GameEvent, Reward
"""
import pytest
from django.utils import timezone
from datetime import timedelta


# ── Organization ─────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestOrganization:
    def test_slug_auto_generated(self, user):
        from apps.organizations.models import Organization
        org = Organization.objects.create(
            owner=user, name="Bares Lavapiés", primary_city="Madrid"
        )
        assert org.slug == "bares-lavapies"

    def test_slug_deduplicated(self, user):
        from apps.organizations.models import Organization
        org1 = Organization.objects.create(owner=user, name="Test Org")
        org2 = Organization.objects.create(owner=user, name="Test Org")
        assert org1.slug != org2.slug
        assert org2.slug == "test-org-1"

    def test_member_created_on_org_create(self, user):
        from apps.organizations.models import Organization, OrganizationMember
        from apps.organizations.serializers import OrganizationCreateSerializer
        from rest_framework.test import APIRequestFactory
        factory = APIRequestFactory()
        request = factory.post("/")
        request.user = user
        s = OrganizationCreateSerializer(
            data={"name": "My Org", "primary_city": "Madrid"},
            context={"request": request},
        )
        assert s.is_valid(), s.errors
        org = s.save()
        assert OrganizationMember.objects.filter(
            organization=org, user=user,
            role=OrganizationMember.RoleChoices.OWNER,
        ).exists()

    def test_plan_default_is_free(self, user):
        from apps.organizations.models import Organization
        org = Organization.objects.create(owner=user, name="Free Org")
        assert org.plan == Organization.PlanChoices.FREE

    def test_member_roles(self, user):
        from apps.organizations.models import Organization, OrganizationMember
        from django.contrib.auth import get_user_model
        User = get_user_model()
        editor = User.objects.create_user(
            email="editor@test.com", username="editor", password="pass"
        )
        org = Organization.objects.create(owner=user, name="Team Org")
        OrganizationMember.objects.create(
            organization=org, user=editor, role=OrganizationMember.RoleChoices.EDITOR
        )
        assert org.members.count() == 1
        assert org.members.filter(role="editor").exists()


# ── Campaign ──────────────────────────────────────────────────────────────────

@pytest.fixture
def org(db, user):
    from apps.organizations.models import Organization
    return Organization.objects.create(
        owner=user, name="Test Org", primary_city="Madrid", is_active=True
    )


@pytest.mark.django_db
class TestCampaign:
    def test_active_campaign(self, org):
        from apps.campaigns.models import Campaign
        now = timezone.now()
        c = Campaign.objects.create(
            organization=org, title="Active",
            campaign_type=Campaign.CampaignType.EXPLORATION,
            status=Campaign.StatusChoices.ACTIVE,
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(days=7),
        )
        assert c.is_active is True

    def test_draft_campaign_not_active(self, org):
        from apps.campaigns.models import Campaign
        c = Campaign.objects.create(
            organization=org, title="Draft",
            campaign_type=Campaign.CampaignType.LOYALTY,
            status=Campaign.StatusChoices.DRAFT,
        )
        assert c.is_active is False

    def test_ended_by_date(self, org):
        from apps.campaigns.models import Campaign
        c = Campaign.objects.create(
            organization=org, title="Ended",
            campaign_type=Campaign.CampaignType.EVENT,
            status=Campaign.StatusChoices.ACTIVE,
            starts_at=timezone.now() - timedelta(days=10),
            ends_at=timezone.now() - timedelta(hours=1),
        )
        assert c.is_active is False

    def test_ended_by_claim_cap(self, org):
        from apps.campaigns.models import Campaign
        c = Campaign.objects.create(
            organization=org, title="Capped",
            campaign_type=Campaign.CampaignType.PROMOTION,
            status=Campaign.StatusChoices.ACTIVE,
            max_total_claims=100, total_claims=100,
        )
        assert c.is_active is False

    def test_campaign_anchor_link(self, org, anchor):
        from apps.campaigns.models import Campaign, CampaignAnchor
        c = Campaign.objects.create(
            organization=org, title="With Anchors",
            campaign_type=Campaign.CampaignType.EXPLORATION,
            status=Campaign.StatusChoices.ACTIVE,
        )
        link = CampaignAnchor.objects.create(campaign=c, anchor=anchor)
        assert c.campaign_anchors.count() == 1
        assert link.anchor == anchor

    def test_expire_task(self, org):
        from apps.campaigns.models import Campaign
        from apps.campaigns.tasks import expire_ended_campaigns
        Campaign.objects.create(
            organization=org, title="ToExpire",
            campaign_type=Campaign.CampaignType.EVENT,
            status=Campaign.StatusChoices.ACTIVE,
            starts_at=timezone.now() - timedelta(days=5),
            ends_at=timezone.now() - timedelta(hours=1),
        )
        result = expire_ended_campaigns()
        assert result["expired"] >= 1


# ── Asset ─────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestAsset:
    def test_create_glb_asset(self, org):
        from apps.assets.models import Asset
        a = Asset.objects.create(
            organization=org,
            name="Reward Chest",
            asset_type=Asset.AssetType.GLB,
            file_url="https://assets.qrevents.app/chest.glb",
            polygon_count=1200,
        )
        assert a.asset_type == "glb"
        assert a.polygon_count == 1200

    def test_public_asset_has_no_org(self, db):
        from apps.assets.models import Asset
        a = Asset.objects.create(
            organization=None,
            name="Default Orb",
            asset_type=Asset.AssetType.GLB,
            file_url="https://assets.qrevents.app/orb.glb",
            is_public=True,
        )
        assert a.is_public is True
        assert a.organization is None

    def test_anchor_links_to_asset(self, org, anchor):
        from apps.assets.models import Asset
        a = Asset.objects.create(
            organization=org, name="Anchor Model",
            asset_type=Asset.AssetType.GLB,
            file_url="https://assets.qrevents.app/model.glb",
        )
        anchor.asset = a
        anchor.save(update_fields=["asset"])
        anchor.refresh_from_db()
        assert anchor.asset == a


# ── GameEvent ─────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestGameEvent:
    def test_create_event(self, user):
        from apps.events.models import GameEvent
        e = GameEvent.objects.create(
            event_type=GameEvent.EventType.ANCHOR_CLAIMED,
            user=user,
            payload={"anchor_id": "abc", "xp": 50},
        )
        assert e.event_type == "anchor_claimed"
        assert e.payload["xp"] == 50

    def test_event_is_immutable(self, user):
        from apps.events.models import GameEvent
        e = GameEvent.objects.create(
            event_type=GameEvent.EventType.SESSION_STARTED, user=user
        )
        with pytest.raises(ValueError, match="immutable"):
            e.save()

    def test_event_campaign_context(self, user, org):
        from apps.events.models import GameEvent
        from apps.campaigns.models import Campaign
        c = Campaign.objects.create(
            organization=org, title="C",
            campaign_type=Campaign.CampaignType.EXPLORATION,
            status=Campaign.StatusChoices.ACTIVE,
        )
        e = GameEvent.objects.create(
            event_type=GameEvent.EventType.ROUTE_COMPLETED,
            user=user, campaign=c, organization=org,
            payload={"route_id": "r1", "xp": 300},
        )
        assert e.campaign == c
        assert e.organization == org

    def test_emit_task(self, user):
        from apps.events.tasks import emit_game_event
        from apps.events.models import GameEvent
        eid = emit_game_event(
            event_type="anchor_claimed",
            user_id=str(user.id),
            payload={"xp": 20},
        )
        assert GameEvent.objects.filter(pk=eid).exists()

    def test_analytics_consumer_increments_metric(self, user):
        from apps.events.models import GameEvent
        from apps.analytics.models import DailyMetrics
        from apps.analytics.tasks import consume_game_event
        e = GameEvent.objects.create(
            event_type="anchor_claimed", user=user,
            payload={"xp": 50},
        )
        before = DailyMetrics.objects.filter(date=e.occurred_at.date()).first()
        before_count = before.anchor_claims if before else 0
        consume_game_event(e)
        after = DailyMetrics.objects.get(date=e.occurred_at.date())
        assert after.anchor_claims == before_count + 1


# ── Reward ─────────────────────────────────────────────────────────────────────

@pytest.mark.django_db
class TestReward:
    def test_create_reward(self, org):
        from apps.rewards.models import Reward
        r = Reward.objects.create(
            organization=org, title="Free Beer",
            reward_type=Reward.RewardType.FREE_ITEM,
            value=5.0, total_quantity=100,
        )
        assert r.remaining_quantity == 100
        assert r.is_available is True

    def test_depleted_reward_unavailable(self, org):
        from apps.rewards.models import Reward
        r = Reward.objects.create(
            organization=org, title="Sold Out",
            reward_type=Reward.RewardType.DISCOUNT_PCT,
            value=10, total_quantity=0, remaining_quantity=0,
        )
        assert r.is_available is False

    def test_expired_reward_unavailable(self, org):
        from apps.rewards.models import Reward
        r = Reward.objects.create(
            organization=org, title="Expired",
            reward_type=Reward.RewardType.GIFT_CARD,
            value=20,
            valid_until=timezone.now() - timedelta(days=1),
        )
        assert r.is_available is False

    def test_unlimited_reward(self, org):
        from apps.rewards.models import Reward
        r = Reward.objects.create(
            organization=org, title="Unlimited XP",
            reward_type=Reward.RewardType.XP_BOOST,
            value=50, total_quantity=None,
        )
        assert r.remaining_quantity is None
        assert r.is_available is True


# ── Anchor updated fields ─────────────────────────────────────────────────────

@pytest.mark.django_db
class TestAnchorArchitecturalFields:
    def test_anchor_has_city_country(self, anchor):
        assert anchor.city == "Madrid"
        assert anchor.country == "ESP"

    def test_anchor_capabilities_defaults_empty(self, anchor):
        assert anchor.capabilities == []

    def test_anchor_capabilities_set(self, anchor):
        anchor.capabilities = ["double_xp", "members_only"]
        anchor.save(update_fields=["capabilities"])
        anchor.refresh_from_db()
        assert "double_xp" in anchor.capabilities

    def test_anchor_campaign_link(self, anchor, org):
        from apps.campaigns.models import Campaign
        c = Campaign.objects.create(
            organization=org, title="Test",
            campaign_type="exploration", status="active",
        )
        anchor.campaign = c
        anchor.save(update_fields=["campaign"])
        anchor.refresh_from_db()
        assert anchor.campaign == c

    def test_business_has_organization_field(self, business):
        assert hasattr(business, "organization")

    def test_conftest_anchor_has_new_fields(self, anchor):
        """Smoke test that conftest fixture still works after model changes."""
        assert anchor.id is not None
        assert anchor.is_currently_active is True
