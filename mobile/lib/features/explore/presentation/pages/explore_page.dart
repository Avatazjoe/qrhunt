// lib/features/explore/presentation/pages/explore_page.dart
import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

import '../../../../core/config/app_config.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/network/endpoints.dart';
import '../../../../core/theme/app_theme.dart';
import '../../data/anchor_repository.dart';
import '../widgets/anchor_sheet.dart';
import '../widgets/hud_overlay.dart';

class ExplorePage extends ConsumerStatefulWidget {
  const ExplorePage({super.key});

  @override
  ConsumerState<ExplorePage> createState() => _ExplorePageState();
}

class _ExplorePageState extends ConsumerState<ExplorePage> {
  // Map
  late final MapController _mapController = MapController();
  LatLng _center = const LatLng(AppConfig.defaultLat, AppConfig.defaultLng);

  // GPS
  StreamSubscription<Position>? _positionSub;
  Position? _userPosition;
  bool _hasInitialFix = false;

  // Anchors
  List<Map<String, dynamic>> _anchors = [];
  Map<String, dynamic>? _selectedAnchor;
  Timer? _fetchTimer;

  // Anchor sheet
  final _sheetController = DraggableScrollableController();

  @override
  void initState() {
    super.initState();
    _startGPS();
  }

  @override
  void dispose() {
    _positionSub?.cancel();
    _fetchTimer?.cancel();
    super.dispose();
  }

  // ── GPS ────────────────────────────────────────────────────────────────

  Future<void> _startGPS() async {
    final perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) {
      await Geolocator.requestPermission();
    }

    _positionSub = Geolocator.getPositionStream(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.high,
        distanceFilter: 5,
      ),
    ).listen((pos) {
      setState(() => _userPosition = pos);
      if (!_hasInitialFix) {
        _hasInitialFix = true;
        _mapController.move(LatLng(pos.latitude, pos.longitude), AppConfig.defaultZoom);
        _fetchNearby();
        _fetchTimer = Timer.periodic(const Duration(seconds: 15), (_) => _fetchNearby());
      }
    });
  }

  // ── Fetch Anchors ──────────────────────────────────────────────────────

  Future<void> _fetchNearby() async {
    if (_userPosition == null) return;
    try {
      final client = ref.read(apiClientProvider);
      final resp = await client.get(Endpoints.anchorsNearby, queryParameters: {
        'lat': _userPosition!.latitude,
        'lng': _userPosition!.longitude,
        'radius': AppConfig.nearbyRadiusM,
      });
      if (mounted) {
        final data = resp.data as Map<String, dynamic>;
        setState(() => _anchors = List<Map<String, dynamic>>.from(data['results'] ?? []));
      }
    } catch (_) {}
  }

  // ── Build ──────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: Stack(
        children: [
          // Map
          FlutterMap(
            mapController: _mapController,
            options: MapOptions(
              initialCenter: _center,
              initialZoom: AppConfig.defaultZoom,
              onTap: (_, __) => setState(() => _selectedAnchor = null),
            ),
            children: [
              // Dark tile layer
              TileLayer(
                urlTemplate: AppConfig.tileUrl,
                subdomains: const ['a', 'b', 'c', 'd'],
                userAgentPackageName: 'app.qrevents.hunt',
              ),
              // Anchor markers
              MarkerLayer(markers: _buildAnchorMarkers()),
              // User position dot
              if (_userPosition != null)
                MarkerLayer(markers: [_buildUserMarker()]),
            ],
          ),

          // HUD overlay (GPS status, XP badge)
          const HudOverlay(),

          // Anchor detail bottom sheet
          if (_selectedAnchor != null)
            AnchorSheet(
              anchor: _selectedAnchor!,
              userPosition: _userPosition,
              onDismiss: () => setState(() => _selectedAnchor = null),
              onClaimed: _onAnchorClaimed,
            ),
        ],
      ),
    );
  }

  List<Marker> _buildAnchorMarkers() {
    return _anchors.map((anchor) {
      final lat = (anchor['latitude'] as num).toDouble();
      final lng = (anchor['longitude'] as num).toDouble();
      final rarity = anchor['rarity'] as String? ?? 'common';
      final type = anchor['anchor_type'] as String? ?? 'reward';

      return Marker(
        point: LatLng(lat, lng),
        width: 44,
        height: 44,
        child: GestureDetector(
          onTap: () => setState(() => _selectedAnchor = anchor),
          child: _AnchorDot(rarity: rarity, type: type),
        ),
      );
    }).toList();
  }

  Marker _buildUserMarker() {
    return Marker(
      point: LatLng(_userPosition!.latitude, _userPosition!.longitude),
      width: 20,
      height: 20,
      child: Container(
        decoration: BoxDecoration(
          color: AppColors.primary,
          shape: BoxShape.circle,
          border: Border.all(color: Colors.white, width: 3),
          boxShadow: [BoxShadow(color: AppColors.primary.withOpacity(0.5), blurRadius: 12, spreadRadius: 2)],
        ),
      ),
    );
  }

  void _onAnchorClaimed(String anchorId, int xpAwarded) {
    setState(() {
      _anchors.removeWhere((a) => a['id'] == anchorId);
      _selectedAnchor = null;
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('+$xpAwarded XP — Reward claimed!'),
        backgroundColor: AppColors.accent,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    );
  }
}

// ── Anchor Dot Widget ────────────────────────────────────────────────────────

class _AnchorDot extends StatelessWidget {
  final String rarity;
  final String type;
  const _AnchorDot({required this.rarity, required this.type});

  String _emojiForType() => switch (type) {
    'reward'           => '💎',
    'lore'             => '📜',
    'route_checkpoint' => '🗺',
    'faction_node'     => '⚡',
    'collectible'      => '✨',
    'loyalty_stamp'    => '🏅',
    'coupon_dispenser' => '🎟',
    'event_trigger'    => '🎉',
    _ => '📍',
  };

  @override
  Widget build(BuildContext context) {
    final color = AppColors.forRarity(rarity);
    return Container(
      width: 44, height: 44,
      decoration: BoxDecoration(
        color: color.withOpacity(0.85),
        shape: BoxShape.circle,
        border: Border.all(color: Colors.white.withOpacity(0.3), width: 2),
        boxShadow: [BoxShadow(color: color.withOpacity(0.4), blurRadius: 8, spreadRadius: 2)],
      ),
      child: Center(child: Text(_emojiForType(), style: const TextStyle(fontSize: 20))),
    );
  }
}
