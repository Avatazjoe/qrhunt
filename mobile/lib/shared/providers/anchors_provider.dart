// lib/shared/providers/anchors_provider.dart
import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';

import '../../core/config/app_config.dart';
import '../../features/explore/data/anchor_repository.dart';
import '../models/anchor_model.dart';
import 'location_provider.dart';

// ── State ──────────────────────────────────────────────────────────────────

class AnchorsState {
  final List<AnchorModel> anchors;
  final bool isLoading;
  final String? error;
  final DateTime? lastFetched;

  const AnchorsState({
    this.anchors = const [],
    this.isLoading = false,
    this.error,
    this.lastFetched,
  });

  AnchorsState copyWith({
    List<AnchorModel>? anchors,
    bool? isLoading,
    String? error,
    DateTime? lastFetched,
  }) => AnchorsState(
    anchors:     anchors     ?? this.anchors,
    isLoading:   isLoading   ?? this.isLoading,
    error:       error,
    lastFetched: lastFetched ?? this.lastFetched,
  );
}

// ── Notifier ────────────────────────────────────────────────────────────────

class AnchorsNotifier extends Notifier<AnchorsState> {
  Timer? _timer;

  @override
  AnchorsState build() {
    ref.onDispose(() => _timer?.cancel());

    // Listen to GPS position changes — refetch anchors when user moves
    ref.listen<LocationState>(locationProvider, (prev, next) {
      if (!next.hasPosition) return;
      final prevPos = prev?.position;
      final currPos = next.position!;

      // Refetch if this is the first fix, or user moved >30m
      final shouldFetch = prevPos == null ||
          Geolocator.distanceBetween(
            prevPos.latitude, prevPos.longitude,
            currPos.latitude, currPos.longitude,
          ) > 30;

      if (shouldFetch) fetchNearby();
    });

    // Also refresh on a 15-second interval (catches time-limited drops)
    _timer = Timer.periodic(const Duration(seconds: 15), (_) => fetchNearby());

    return const AnchorsState();
  }

  Future<void> fetchNearby() async {
    final loc = ref.read(locationProvider);
    if (!loc.hasPosition) return;

    // Skip if fetched < 5s ago (debounce burst GPS updates)
    final last = state.lastFetched;
    if (last != null && DateTime.now().difference(last).inSeconds < 5) return;

    state = state.copyWith(isLoading: true);
    try {
      final repo = ref.read(anchorRepositoryProvider);
      final anchors = await repo.fetchNearby(
        lat: loc.latitude!,
        lng: loc.longitude!,
        radiusM: AppConfig.nearbyRadiusM,
      );

      // Annotate with distance
      final annotated = anchors.map((raw) {
        final dist = Geolocator.distanceBetween(
          loc.latitude!, loc.longitude!,
          raw.latitude, raw.longitude,
        );
        return raw.copyWith(distanceM: dist);
      }).toList()
        ..sort((a, b) => (a.distanceM ?? 0).compareTo(b.distanceM ?? 0));

      state = state.copyWith(
        anchors: annotated,
        isLoading: false,
        lastFetched: DateTime.now(),
      );
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
    }
  }

  /// Remove an anchor from the local list after it's been claimed.
  void removeAnchor(String anchorId) {
    state = state.copyWith(
      anchors: state.anchors.where((a) => a.id != anchorId).toList(),
    );
  }

  /// Mark an anchor as already claimed in the local state.
  void markClaimed(String anchorId) {
    state = state.copyWith(
      anchors: state.anchors
          .map((a) => a.id == anchorId ? a.copyWith(alreadyClaimed: true) : a)
          .toList(),
    );
  }
}

final anchorsProvider = NotifierProvider<AnchorsNotifier, AnchorsState>(
  AnchorsNotifier.new,
);
