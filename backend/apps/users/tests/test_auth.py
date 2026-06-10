"""apps/users/tests/test_auth.py — Auth endpoint tests."""
import pytest


@pytest.mark.django_db
class TestRegister:
    def test_register_creates_user_and_profile(self, api_client):
        resp = api_client.post("/api/v1/users/register/", {
            "email": "new@qrevents.app",
            "username": "newuser",
            "password": "securepassword123",
            "password_confirm": "securepassword123",
        }, format="json")
        assert resp.status_code == 201
        assert "user_id" in resp.json()

    def test_register_with_mismatched_passwords(self, api_client):
        resp = api_client.post("/api/v1/users/register/", {
            "email": "x@qrevents.app", "username": "xuser",
            "password": "password123", "password_confirm": "different",
        }, format="json")
        assert resp.status_code == 400

    def test_register_duplicate_email(self, api_client, user):
        resp = api_client.post("/api/v1/users/register/", {
            "email": user.email, "username": "other",
            "password": "password123", "password_confirm": "password123",
        }, format="json")
        assert resp.status_code == 400


@pytest.mark.django_db
class TestLogin:
    def test_login_returns_tokens_and_user(self, api_client, user):
        resp = api_client.post("/api/v1/users/login/", {
            "email": user.email, "password": "testpassword123",
        }, format="json")
        assert resp.status_code == 200
        data = resp.json()
        assert "access" in data
        assert "refresh" in data
        assert data["user"]["email"] == user.email

    def test_login_wrong_password(self, api_client, user):
        resp = api_client.post("/api/v1/users/login/", {
            "email": user.email, "password": "wrongpassword",
        }, format="json")
        assert resp.status_code == 401


@pytest.mark.django_db
class TestUserMe:
    def test_me_returns_profile(self, auth_client, user):
        resp = auth_client.get("/api/v1/users/me/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == user.email
        assert "profile" in data
        assert "xp" in data["profile"]

    def test_me_requires_auth(self, api_client):
        resp = api_client.get("/api/v1/users/me/")
        assert resp.status_code == 401

    def test_update_location_stores_position(self, auth_client, user):
        resp = auth_client.post("/api/v1/users/location/", {
            "latitude": 40.4123, "longitude": -3.7038,
        }, format="json")
        assert resp.status_code == 200
        user.profile.refresh_from_db()
        assert abs(user.profile.last_lat - 40.4123) < 0.0001
