// lib/core/utils/location_utils.dart
import 'package:geolocator/geolocator.dart';

abstract class LocationUtils {
  /// Haversine distance between two points in metres.
  static double distanceMetres(
    double lat1, double lng1,
    double lat2, double lng2,
  ) => Geolocator.distanceBetween(lat1, lng1, lat2, lng2);

  /// True if the user is within [radiusM] metres of the target.
  static bool isWithinRadius({
    required double userLat,
    required double userLng,
    required double targetLat,
    required double targetLng,
    required int radiusM,
  }) =>
      distanceMetres(userLat, userLng, targetLat, targetLng) <= radiusM;

  /// Human-readable distance string: "12m", "340m", "1.2km"
  static String formatDistance(double metres) {
    if (metres < 1000) return '${metres.round()}m';
    return '${(metres / 1000).toStringAsFixed(1)}km';
  }

  /// Returns a label for claim button based on distance.
  static String claimButtonLabel(double? distanceM, int radiusM) {
    if (distanceM == null) return 'GPS Required';
    if (distanceM <= radiusM + 10) return '✓  Claim Reward';
    return 'Move Closer — ${formatDistance(distanceM)} away';
  }

  /// Check and request location permission.
  /// Returns true if permission granted.
  static Future<bool> ensurePermission() async {
    var perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) {
      perm = await Geolocator.requestPermission();
    }
    return perm == LocationPermission.whileInUse ||
           perm == LocationPermission.always;
  }
}
