// lib/shared/models/anchor_model.dart
import '../../core/theme/app_theme.dart';
import 'package:flutter/material.dart';

class AnchorModel {
  final String id;
  final String anchorType;
  final String title;
  final String? description;
  final double latitude;
  final double longitude;
  final int radius;
  final String rarity;
  final int xpReward;
  final String? assetUrl;
  final double assetScale;
  final String? thumbnailUrl;
  final double? distanceM;
  final bool alreadyClaimed;

  const AnchorModel({
    required this.id,
    required this.anchorType,
    required this.title,
    this.description,
    required this.latitude,
    required this.longitude,
    required this.radius,
    required this.rarity,
    required this.xpReward,
    this.assetUrl,
    this.assetScale = 1.0,
    this.thumbnailUrl,
    this.distanceM,
    this.alreadyClaimed = false,
  });

  factory AnchorModel.fromJson(Map<String, dynamic> json) => AnchorModel(
    id:            json['id']           as String,
    anchorType:    json['anchor_type']  as String? ?? 'reward',
    title:         json['title']        as String? ?? '',
    description:   json['description']  as String?,
    latitude:      (json['latitude']    as num).toDouble(),
    longitude:     (json['longitude']   as num).toDouble(),
    radius:        (json['radius']      as num?)?.toInt() ?? 20,
    rarity:        json['rarity']       as String? ?? 'common',
    xpReward:      (json['xp_reward']   as num?)?.toInt() ?? 0,
    assetUrl:      json['asset_url']    as String?,
    assetScale:    (json['asset_scale'] as num?)?.toDouble() ?? 1.0,
    thumbnailUrl:  json['thumbnail_url'] as String?,
    distanceM:     (json['distance_m']  as num?)?.toDouble(),
    alreadyClaimed: json['already_claimed'] as bool? ?? false,
  );

  Map<String, dynamic> toJson() => {
    'id':             id,
    'anchor_type':    anchorType,
    'title':          title,
    'description':    description,
    'latitude':       latitude,
    'longitude':      longitude,
    'radius':         radius,
    'rarity':         rarity,
    'xp_reward':      xpReward,
    'asset_url':      assetUrl,
    'asset_scale':    assetScale,
    'thumbnail_url':  thumbnailUrl,
    'distance_m':     distanceM,
    'already_claimed': alreadyClaimed,
  };

  Color get rarityColor => AppColors.forRarity(rarity);

  String get rarityLabel => rarity[0].toUpperCase() + rarity.substring(1);

  String get typeEmoji => switch (anchorType) {
    'reward'            => '💎',
    'lore'              => '📜',
    'route_checkpoint'  => '🗺',
    'faction_node'      => '⚡',
    'collectible'       => '✨',
    'loyalty_stamp'     => '🏅',
    'coupon_dispenser'  => '🎟',
    'event_trigger'     => '🎉',
    'membership_gate'   => '🔑',
    'referral_point'    => '🤝',
    _ => '📍',
  };

  String get typeLabel => anchorType.replaceAll('_', ' ')
      .split(' ')
      .map((w) => w.isEmpty ? '' : w[0].toUpperCase() + w.substring(1))
      .join(' ');

  AnchorModel copyWith({double? distanceM, bool? alreadyClaimed}) => AnchorModel(
    id: id, anchorType: anchorType, title: title, description: description,
    latitude: latitude, longitude: longitude, radius: radius, rarity: rarity,
    xpReward: xpReward, assetUrl: assetUrl, assetScale: assetScale,
    thumbnailUrl: thumbnailUrl,
    distanceM: distanceM ?? this.distanceM,
    alreadyClaimed: alreadyClaimed ?? this.alreadyClaimed,
  );
}
