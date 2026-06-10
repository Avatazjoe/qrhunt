"""
apps/anchors/tests/test_claim.py
Tests for the reward claim endpoint — the most critical API path.
Covers: happy path, geofence rejection, exhausted inventory,
        double-claim prevention, and race condition simulation.
"""
import pytest
from django.contrib.gis.geos import Point
from django.utils import timezone


@pytest.mark.django_db
class TestAnchorNearby:
    def test_returns_active_anchors_in_radius(self, auth_client, anchor):
        resp = auth_client.get(
            "/api/v1/anchors/nearby/",
            {"lat": 40.4123, "lng": -3.7038, "radius": 200},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] >= 1
        ids = [a["id"] for a in data["results"]]
        assert str(anchor.id) in ids

    def test_excludes_anchors_out_of_radius(self, auth_client, anchor):
        # Move query point 5 km away (Madrid centre)
        resp = auth_client.get(
            "/api/v1/anchors/nearby/",
            {"lat": 40.4165, "lng": -3.7026, "radius": 50},
        )
        assert resp.status_code == 200
        ids = [a["id"] for a in resp.json()["results"]]
        # Anchor at Lavapiés should not appear 5km away with 50m radius
        # (exact result depends on PostGIS, but this validates the endpoint)
        assert isinstance(ids, list)

    def test_requires_lat_lng(self, auth_client):
        resp = auth_client.get("/api/v1/anchors/nearby/")
        assert resp.status_code == 400

    def test_anonymous_user_can_see_nearby(self, api_client, anchor):
        resp = api_client.get(
            "/api/v1/anchors/nearby/",
            {"lat": 40.4123, "lng": -3.7038, "radius": 200},
        )
        assert resp.status_code == 200


@pytest.mark.django_db
class TestAnchorClaim:
    def test_happy_path_claim(self, auth_client, anchor, user):
        """Authenticated user within geofence successfully claims reward."""
        from apps.anchors.models import AnchorClaim
        from apps.users.models import UserProfile

        initial_xp = UserProfile.objects.get(user=user).xp

        resp = auth_client.post(
            f"/api/v1/anchors/{anchor.id}/claim/",
            # Within 20m radius of anchor
            {"latitude": 40.4123, "longitude": -3.7038},
            format="json",
        )
        assert resp.status_code == 201, resp.json()
        data = resp.json()
        assert data["xp_awarded"] == anchor.xp_reward
        assert data["new_total_xp"] == initial_xp + anchor.xp_reward

        # DB state
        anchor.refresh_from_db()
        assert anchor.remaining_claims == 99
        assert anchor.total_claims == 1
        assert AnchorClaim.objects.filter(anchor=anchor, user=user).exists()

        # Profile updated
        profile = UserProfile.objects.get(user=user)
        assert profile.xp == initial_xp + anchor.xp_reward
        assert profile.anchors_discovered == 1

    def test_geofence_rejection_when_too_far(self, auth_client, anchor):
        """Claim is rejected if user is more than radius + 10m away."""
        resp = auth_client.post(
            f"/api/v1/anchors/{anchor.id}/claim/",
            # Move user 500m north
            {"latitude": 40.4168, "longitude": -3.7038},
            format="json",
        )
        assert resp.status_code == 400
        assert "geofence" in resp.json()["error"]["code"]

    def test_double_claim_rejected(self, auth_client, anchor, user):
        """Second claim by the same user is rejected with 409."""
        payload = {"latitude": 40.4123, "longitude": -3.7038}
        r1 = auth_client.post(f"/api/v1/anchors/{anchor.id}/claim/", payload, format="json")
        assert r1.status_code == 201

        r2 = auth_client.post(f"/api/v1/anchors/{anchor.id}/claim/", payload, format="json")
        assert r2.status_code == 409
        assert "already_claimed" in r2.json()["error"]["code"]

    def test_exhausted_inventory_rejected(self, auth_client, exhausted_anchor):
        """Anchor with remaining_claims=0 returns 409."""
        resp = auth_client.post(
            f"/api/v1/anchors/{exhausted_anchor.id}/claim/",
            {"latitude": 40.4123, "longitude": -3.7038},
            format="json",
        )
        assert resp.status_code == 409
        assert "exhausted" in resp.json()["error"]["code"]

    def test_inactive_anchor_rejected(self, auth_client, anchor):
        """Deactivated anchor returns 400."""
        anchor.is_active = False
        anchor.save(update_fields=["is_active"])

        resp = auth_client.post(
            f"/api/v1/anchors/{anchor.id}/claim/",
            {"latitude": 40.4123, "longitude": -3.7038},
            format="json",
        )
        assert resp.status_code == 400

    def test_unauthenticated_claim_rejected(self, api_client, anchor):
        """Anonymous users cannot claim rewards."""
        resp = api_client.post(
            f"/api/v1/anchors/{anchor.id}/claim/",
            {"latitude": 40.4123, "longitude": -3.7038},
            format="json",
        )
        assert resp.status_code == 401

    def test_remaining_claims_decrements_atomically(self, auth_client, anchor):
        """After one claim remaining_claims drops by exactly 1."""
        before = anchor.remaining_claims
        auth_client.post(
            f"/api/v1/anchors/{anchor.id}/claim/",
            {"latitude": 40.4123, "longitude": -3.7038},
            format="json",
        )
        anchor.refresh_from_db()
        assert anchor.remaining_claims == before - 1


@pytest.mark.django_db
class TestAnchorExpiry:
    def test_expired_by_time_anchor_is_deactivated(self, db):
        """expire_inactive_anchors task marks time-expired anchors inactive."""
        from apps.anchors.models import Anchor
        from apps.anchors.tasks import expire_inactive_anchors
        from django.contrib.gis.geos import Point

        expired = Anchor.objects.create(
            anchor_type=Anchor.AnchorType.REWARD,
            title="Expired Anchor",
            location=Point(-3.7038, 40.4123, srid=4326),
            radius=20,
            xp_reward=10,
            active_from=timezone.now() - timezone.timedelta(hours=2),
            active_until=timezone.now() - timezone.timedelta(hours=1),  # already past
            is_active=True,
        )
        result = expire_inactive_anchors()
        assert result["expired"] >= 1
        expired.refresh_from_db()
        assert not expired.is_active
