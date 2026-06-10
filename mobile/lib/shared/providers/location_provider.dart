// lib/shared/providers/location_provider.dart
import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';

// ── State ──────────────────────────────────────────────────────────────────

class LocationState {
  final Position? position;
  final bool isTracking;
  final String? error;

  const LocationState({
    this.position,
    this.isTracking = false,
    this.error,
  });

  bool get hasPosition => position != null;

  double? get latitude  => position?.latitude;
  double? get longitude => position?.longitude;
  double? get accuracy  => position?.accuracy;

  LocationState copyWith({
    Position? position,
    bool? isTracking,
    String? error,
  }) => LocationState(
    position:   position  ?? this.position,
    isTracking: isTracking ?? this.isTracking,
    error:      error,
  );
}

// ── Notifier ────────────────────────────────────────────────────────────────

class LocationNotifier extends Notifier<LocationState> {
  StreamSubscription<Position>? _sub;

  @override
  LocationState build() {
    ref.onDispose(() => _sub?.cancel());
    startTracking();
    return const LocationState();
  }

  Future<void> startTracking() async {
    final perm = await _ensurePermission();
    if (!perm) {
      state = state.copyWith(error: 'Location permission denied.');
      return;
    }

    state = state.copyWith(isTracking: true);
    _sub = Geolocator.getPositionStream(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 5,       // update every 5m moved
        timeLimit: Duration(seconds: 10),
      ),
    ).listen(
      (pos) => state = state.copyWith(position: pos, isTracking: true),
      onError: (e) => state = state.copyWith(
        error: 'GPS error: $e', isTracking: false,
      ),
    );
  }

  void stopTracking() {
    _sub?.cancel();
    state = state.copyWith(isTracking: false);
  }

  Future<bool> _ensurePermission() async {
    var perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) {
      perm = await Geolocator.requestPermission();
    }
    return perm == LocationPermission.whileInUse ||
           perm == LocationPermission.always;
  }

  /// Get a one-shot position (useful for claim validation).
  Future<Position?> getOnce() async {
    try {
      return await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
        timeLimit: const Duration(seconds: 10),
      );
    } catch (_) {
      return state.position;
    }
  }
}

final locationProvider = NotifierProvider<LocationNotifier, LocationState>(
  LocationNotifier.new,
);
