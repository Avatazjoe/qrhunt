// lib/features/explore/data/anchor_repository.dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/endpoints.dart';

final anchorRepositoryProvider = Provider<AnchorRepository>(
  (ref) => AnchorRepository(ref.read(apiClientProvider)),
);

class AnchorRepository {
  final ApiClient _client;
  AnchorRepository(this._client);

  /// Fetch anchors near [lat]/[lng] within [radiusM] metres.
  Future<List<Map<String, dynamic>>> fetchNearby({
    required double lat,
    required double lng,
    int radiusM = 200,
  }) async {
    final resp = await _client.get(
      Endpoints.anchorsNearby,
      queryParameters: {'lat': lat, 'lng': lng, 'radius': radiusM},
    );
    final data = resp.data as Map<String, dynamic>;
    return List<Map<String, dynamic>>.from(data['results'] ?? []);
  }

  /// Claim an anchor.  Returns {xp_awarded, claim_id, new_total_xp}.
  Future<Map<String, dynamic>> claim({
    required String anchorId,
    required double lat,
    required double lng,
    String deviceId = '',
  }) async {
    final resp = await _client.post(
      Endpoints.anchorClaim(anchorId),
      data: {'latitude': lat, 'longitude': lng, 'device_id': deviceId},
    );
    return resp.data as Map<String, dynamic>;
  }

  /// Returns all claims the current user has made.
  Future<List<Map<String, dynamic>>> myClaims() async {
    final resp = await _client.get(Endpoints.myClaims);
    final data = resp.data as Map<String, dynamic>;
    return List<Map<String, dynamic>>.from(data['results'] ?? []);
  }
}
