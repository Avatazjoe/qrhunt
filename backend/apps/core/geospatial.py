"""
apps/core/geospatial.py
Shared geospatial helpers: distance calculation, geohash, point creation.
"""
import geohash2
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D


def make_point(latitude: float, longitude: float) -> Point:
    """Create a PostGIS Point from lat/lng. SRID=4326 (WGS84)."""
    return Point(longitude, latitude, srid=4326)


def get_nearby_queryset(queryset, latitude: float, longitude: float, radius_m: int):
    """
    Filter a queryset to objects whose `location` field is within `radius_m` metres
    of the given coordinates.
    Uses ST_DWithin with geography=True for accurate metre-based distance.
    """
    user_point = make_point(latitude, longitude)
    return queryset.filter(location__dwithin=(user_point, D(m=radius_m)))


def encode_geohash(latitude: float, longitude: float, precision: int = 6) -> str:
    """
    Encode lat/lng to a geohash string.
    Precision 6 ≈ 1.2km × 0.6km cells — used for channel group routing.
    """
    return geohash2.encode(latitude, longitude, precision=precision)


def decode_geohash(geohash: str) -> tuple[float, float]:
    """Return (latitude, longitude) centre from a geohash string."""
    lat, lng = geohash2.decode(geohash)
    return float(lat), float(lng)


def geohash_neighbors(geohash: str) -> list[str]:
    """Return the 8 neighbouring geohash cells + the cell itself (for edge cases)."""
    neighbours = list(geohash2.neighbors(geohash).values())
    return [geohash] + neighbours


def calculate_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Haversine distance between two points in metres.
    Used for quick server-side geofence validation without a DB query.
    """
    from math import radians, sin, cos, sqrt, atan2

    R = 6_371_000  # Earth radius in metres
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlambda = radians(lng2 - lng1)

    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
    return 2 * R * atan2(sqrt(a), sqrt(1 - a))


def is_within_radius(
    user_lat: float, user_lng: float,
    target_lat: float, target_lng: float,
    radius_m: int,
) -> bool:
    """Return True if the user is within `radius_m` metres of the target."""
    distance = calculate_distance_m(user_lat, user_lng, target_lat, target_lng)
    return distance <= radius_m
