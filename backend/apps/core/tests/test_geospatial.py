"""apps/core/tests/test_geospatial.py — Unit tests for geospatial helpers."""
import pytest
from apps.core.geospatial import (
    make_point, calculate_distance_m, is_within_radius,
    encode_geohash, decode_geohash, geohash_neighbors,
)


class TestMakePoint:
    def test_creates_point_with_correct_coordinates(self):
        p = make_point(40.4123, -3.7038)
        assert p.y == pytest.approx(40.4123)  # latitude = y
        assert p.x == pytest.approx(-3.7038)  # longitude = x
        assert p.srid == 4326

    def test_point_order_is_lng_lat(self):
        # PostGIS Points are (lng, lat) — verify no accidental swap
        p = make_point(40.0, -3.0)
        assert p.y == 40.0  # lat
        assert p.x == -3.0  # lng


class TestHaversineDistance:
    def test_same_point_is_zero(self):
        dist = calculate_distance_m(40.4123, -3.7038, 40.4123, -3.7038)
        assert dist == pytest.approx(0.0, abs=0.1)

    def test_known_distance_lavapiés_to_sol(self):
        # Lavapiés → Puerta del Sol is roughly 1.4 km
        dist = calculate_distance_m(40.4080, -3.7005, 40.4168, -3.7038)
        assert 800 < dist < 1800

    def test_symmetric(self):
        d1 = calculate_distance_m(40.4123, -3.7038, 40.4200, -3.7100)
        d2 = calculate_distance_m(40.4200, -3.7100, 40.4123, -3.7038)
        assert d1 == pytest.approx(d2, rel=0.001)


class TestIsWithinRadius:
    def test_returns_true_when_inside(self):
        # 5m apart, 20m radius
        assert is_within_radius(40.4123, -3.7038, 40.41232, -3.70381, 20) is True

    def test_returns_false_when_outside(self):
        # ~1km apart, 20m radius
        assert is_within_radius(40.4123, -3.7038, 40.4200, -3.7100, 20) is False

    def test_exact_boundary(self):
        # Point exactly at radius distance
        dist = calculate_distance_m(40.4123, -3.7038, 40.41248, -3.7038)
        assert is_within_radius(40.4123, -3.7038, 40.41248, -3.7038, int(dist) + 1) is True


class TestGeohash:
    def test_encode_returns_string(self):
        gh = encode_geohash(40.4123, -3.7038)
        assert isinstance(gh, str)
        assert len(gh) == 6  # precision 6

    def test_decode_round_trips(self):
        lat, lng = 40.4123, -3.7038
        gh = encode_geohash(lat, lng, precision=6)
        dlat, dlng = decode_geohash(gh)
        # precision-6 geohash has ~600m error tolerance
        assert abs(dlat - lat) < 0.01
        assert abs(dlng - lng) < 0.01

    def test_neighbors_returns_nine_cells(self):
        gh = encode_geohash(40.4123, -3.7038)
        neighbors = geohash_neighbors(gh)
        assert len(neighbors) == 9  # centre + 8 surrounding

    def test_nearby_points_share_geohash_or_neighbor(self):
        gh1 = encode_geohash(40.4123, -3.7038)
        gh2 = encode_geohash(40.4124, -3.7039)  # ~10m away
        neighbors = geohash_neighbors(gh1)
        assert gh2 in neighbors or gh1 == gh2
