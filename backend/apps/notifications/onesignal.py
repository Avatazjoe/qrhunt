"""apps/notifications/onesignal.py — OneSignal REST API wrapper"""
import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

ONESIGNAL_URL = "https://onesignal.com/api/v1/notifications"


def _headers():
    return {
        "Authorization": f"Basic {settings.ONESIGNAL_REST_API_KEY}",
        "Content-Type": "application/json",
    }


def send_to_player(player_id: str, title: str, body: str, data: dict = None) -> dict:
    """Send a push notification to a single OneSignal player ID."""
    payload = {
        "app_id": settings.ONESIGNAL_APP_ID,
        "include_player_ids": [player_id],
        "headings": {"en": title},
        "contents": {"en": body},
    }
    if data:
        payload["data"] = data
    try:
        resp = requests.post(ONESIGNAL_URL, json=payload, headers=_headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error("OneSignal push failed for player %s: %s", player_id, exc)
        return {}


def send_to_segment(segment: str, title: str, body: str, data: dict = None) -> dict:
    """Broadcast to a OneSignal segment (e.g. 'All' or 'Lavapies')."""
    payload = {
        "app_id": settings.ONESIGNAL_APP_ID,
        "included_segments": [segment],
        "headings": {"en": title},
        "contents": {"en": body},
    }
    if data:
        payload["data"] = data
    try:
        resp = requests.post(ONESIGNAL_URL, json=payload, headers=_headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error("OneSignal segment push failed: %s", exc)
        return {}


def send_to_players(player_ids: list[str], title: str, body: str, data: dict = None) -> dict:
    """Send to multiple player IDs (max 2000 per call per OneSignal limits)."""
    payload = {
        "app_id": settings.ONESIGNAL_APP_ID,
        "include_player_ids": player_ids[:2000],
        "headings": {"en": title},
        "contents": {"en": body},
    }
    if data:
        payload["data"] = data
    try:
        resp = requests.post(ONESIGNAL_URL, json=payload, headers=_headers(), timeout=15)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error("OneSignal multi-push failed: %s", exc)
        return {}
