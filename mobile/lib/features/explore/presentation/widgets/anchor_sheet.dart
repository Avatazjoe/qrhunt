// lib/features/explore/presentation/widgets/anchor_sheet.dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';

import '../../../../core/network/api_client.dart';
import '../../../../core/network/endpoints.dart';
import '../../../../core/theme/app_theme.dart';

class AnchorSheet extends ConsumerStatefulWidget {
  final Map<String, dynamic> anchor;
  final Position? userPosition;
  final VoidCallback onDismiss;
  final void Function(String anchorId, int xpAwarded) onClaimed;

  const AnchorSheet({
    super.key,
    required this.anchor,
    required this.userPosition,
    required this.onDismiss,
    required this.onClaimed,
  });

  @override
  ConsumerState<AnchorSheet> createState() => _AnchorSheetState();
}

class _AnchorSheetState extends ConsumerState<AnchorSheet> {
  bool _claiming = false;
  String? _error;

  double? get _distanceM {
    final pos = widget.userPosition;
    if (pos == null) return null;
    final anchorLat = (widget.anchor['latitude']  as num).toDouble();
    final anchorLng = (widget.anchor['longitude'] as num).toDouble();
    return Geolocator.distanceBetween(pos.latitude, pos.longitude, anchorLat, anchorLng);
  }

  bool get _isInRange {
    final d = _distanceM;
    if (d == null) return false;
    final radius = (widget.anchor['radius'] as num?)?.toInt() ?? 20;
    return d <= radius + 10;
  }

  Future<void> _claim() async {
    if (widget.userPosition == null) return;
    setState(() { _claiming = true; _error = null; });
    try {
      final client = ref.read(apiClientProvider);
      final resp = await client.post(
        Endpoints.anchorClaim(widget.anchor['id'] as String),
        data: {
          'latitude':  widget.userPosition!.latitude,
          'longitude': widget.userPosition!.longitude,
        },
      );
      final data = resp.data as Map<String, dynamic>;
      widget.onClaimed(widget.anchor['id'] as String, data['xp_awarded'] as int? ?? 0);
    } catch (e) {
      setState(() { _error = 'Could not claim — try again.'; _claiming = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    final rarity  = widget.anchor['rarity']   as String? ?? 'common';
    final type    = widget.anchor['anchor_type'] as String? ?? 'reward';
    final title   = widget.anchor['title']    as String? ?? 'Anchor';
    final xp      = widget.anchor['xp_reward'] as int?   ?? 0;
    final radius  = widget.anchor['radius']   as int?    ?? 20;
    final rarityColor = AppColors.forRarity(rarity);
    final dist    = _distanceM;

    return Positioned(
      bottom: 0, left: 0, right: 0,
      child: GestureDetector(
        onVerticalDragEnd: (d) { if (d.primaryVelocity != null && d.primaryVelocity! > 300) widget.onDismiss(); },
        child: Container(
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
            border: const Border(top: BorderSide(color: AppColors.border)),
          ),
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Handle
              Center(child: Container(width: 40, height: 4, decoration: BoxDecoration(color: AppColors.border, borderRadius: BorderRadius.circular(2)))),
              const SizedBox(height: 16),

              // Rarity badge
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: rarityColor.withOpacity(0.15),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: rarityColor.withOpacity(0.4)),
                ),
                child: Text(rarity.toUpperCase(), style: TextStyle(color: rarityColor, fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 0.1)),
              ),
              const SizedBox(height: 8),

              // Title
              Text(title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppColors.textPrimary)),
              const SizedBox(height: 12),

              // Meta pills
              Wrap(
                spacing: 8, runSpacing: 8,
                children: [
                  _Pill('🏆 $xp XP'),
                  _Pill('📍 ${radius}m radius'),
                  _Pill(type.replaceAll('_', ' ').toUpperCase()),
                  if (dist != null) _Pill('${dist.round()}m away'),
                ],
              ),
              const SizedBox(height: 20),

              // Error
              if (_error != null) ...[
                Text(_error!, style: const TextStyle(color: AppColors.danger, fontSize: 13)),
                const SizedBox(height: 8),
              ],

              // Claim button
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: (_claiming || !_isInRange) ? null : _claim,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: _isInRange ? AppColors.primary : AppColors.surfaceHigh,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    elevation: 0,
                  ),
                  child: _claiming
                      ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                      : Text(
                          _isInRange
                              ? '✓  Claim Reward'
                              : dist != null ? 'Move Closer — ${dist.round()}m' : 'GPS Required',
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                        ),
                ),
              ),
              if (!_isInRange)
                const Padding(
                  padding: EdgeInsets.only(top: 10),
                  child: Center(child: Text('Walk within range to unlock', style: TextStyle(fontSize: 12, color: AppColors.textTertiary))),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Pill extends StatelessWidget {
  final String label;
  const _Pill(this.label);

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
    decoration: BoxDecoration(
      color: AppColors.surfaceHigh,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: AppColors.border),
    ),
    child: Text(label, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
  );
}
