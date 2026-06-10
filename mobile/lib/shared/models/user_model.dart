// lib/shared/models/user_model.dart

class UserProfileModel {
  final int xp;
  final int level;
  final int anchorsDiscovered;
  final int routesCompleted;
  final int questsCompleted;
  final int currentStreakDays;
  final int longestStreakDays;
  final String referralCode;

  const UserProfileModel({
    required this.xp,
    required this.level,
    required this.anchorsDiscovered,
    required this.routesCompleted,
    required this.questsCompleted,
    required this.currentStreakDays,
    required this.longestStreakDays,
    required this.referralCode,
  });

  factory UserProfileModel.fromJson(Map<String, dynamic> json, {int level = 1}) {
    final profile = json['profile'] as Map<String, dynamic>? ?? {};
    return UserProfileModel(
      xp:                 (profile['xp']                   as num?)?.toInt() ?? 0,
      level:              json['level']                     as int?           ?? level,
      anchorsDiscovered:  (profile['anchors_discovered']    as num?)?.toInt() ?? 0,
      routesCompleted:    (profile['routes_completed']      as num?)?.toInt() ?? 0,
      questsCompleted:    (profile['quests_completed']      as num?)?.toInt() ?? 0,
      currentStreakDays:  (profile['current_streak_days']   as num?)?.toInt() ?? 0,
      longestStreakDays:  (profile['longest_streak_days']   as num?)?.toInt() ?? 0,
      referralCode:       profile['referral_code']          as String?        ?? '',
    );
  }

  static const _thresholds = [0, 200, 500, 1000, 2000, 3500, 5500, 8000, 11500, 16000, 22000];

  double get levelProgressPct {
    final lvl = level - 1;
    final lo = lvl < _thresholds.length ? _thresholds[lvl] : 0;
    final hi = (lvl + 1) < _thresholds.length ? _thresholds[lvl + 1] : lo + 1000;
    return ((xp - lo) / (hi - lo)).clamp(0.0, 1.0);
  }

  int get xpToNextLevel {
    final lvl = level - 1;
    return (lvl + 1) < _thresholds.length ? _thresholds[lvl + 1] : _thresholds.last + 1000;
  }

  UserProfileModel addXp(int amount) => UserProfileModel(
    xp: xp + amount, level: level,
    anchorsDiscovered: anchorsDiscovered, routesCompleted: routesCompleted,
    questsCompleted: questsCompleted, currentStreakDays: currentStreakDays,
    longestStreakDays: longestStreakDays, referralCode: referralCode,
  );
}

// ── Wallet ─────────────────────────────────────────────────────────────────

class StampCardModel {
  final String id;
  final String businessId;
  final String businessName;
  final int stampsRequired;
  final int currentStamps;
  final String rewardDescription;
  final int timesCompleted;
  final double progressPct;
  final bool isDoubleStampActive;

  const StampCardModel({
    required this.id,
    required this.businessId,
    required this.businessName,
    required this.stampsRequired,
    required this.currentStamps,
    required this.rewardDescription,
    required this.timesCompleted,
    required this.progressPct,
    required this.isDoubleStampActive,
  });

  factory StampCardModel.fromJson(Map<String, dynamic> json) => StampCardModel(
    id:                 json['id']                             as String? ?? '',
    businessId:         json['business']                       as String? ?? '',
    businessName:       json['business_name']                  as String? ?? '',
    stampsRequired:     (json['stamps_required']   as num?)?.toInt() ?? 5,
    currentStamps:      (json['current_stamps']    as num?)?.toInt() ?? 0,
    rewardDescription:  json['completion_reward_description']  as String? ?? '',
    timesCompleted:     (json['times_completed']   as num?)?.toInt() ?? 0,
    progressPct:        (json['progress_pct']      as num?)?.toDouble() ?? 0.0,
    isDoubleStampActive: json['is_double_stamp_active']        as bool? ?? false,
  );
}

class CouponModel {
  final String id;
  final String code;
  final String title;
  final String description;
  final String businessId;
  final String businessName;
  final String discountType;
  final double discountValue;
  final DateTime expiresAt;
  final bool isRedeemed;
  final bool isValid;

  const CouponModel({
    required this.id,
    required this.code,
    required this.title,
    required this.description,
    required this.businessId,
    required this.businessName,
    required this.discountType,
    required this.discountValue,
    required this.expiresAt,
    required this.isRedeemed,
    required this.isValid,
  });

  factory CouponModel.fromJson(Map<String, dynamic> json) => CouponModel(
    id:            json['id']            as String? ?? '',
    code:          json['code']          as String? ?? '',
    title:         json['title']         as String? ?? '',
    description:   json['description']   as String? ?? '',
    businessId:    json['business']      as String? ?? '',
    businessName:  json['business_name'] as String? ?? '',
    discountType:  json['discount_type'] as String? ?? 'free_item',
    discountValue: (json['discount_value'] as num?)?.toDouble() ?? 0.0,
    expiresAt:     DateTime.tryParse(json['expires_at'] as String? ?? '') ?? DateTime.now(),
    isRedeemed:    json['is_redeemed']   as bool? ?? false,
    isValid:       json['is_valid']      as bool? ?? true,
  );

  String get daysUntilExpiry {
    final days = expiresAt.difference(DateTime.now()).inDays;
    if (days <= 0) return 'Expired';
    if (days == 1) return 'Expires tomorrow';
    return 'Expires in $days days';
  }
}

class WalletModel {
  final List<StampCardModel> stamps;
  final List<CouponModel> coupons;
  final List<Map<String, dynamic>> cashback;
  final List<Map<String, dynamic>> memberships;

  const WalletModel({
    required this.stamps,
    required this.coupons,
    required this.cashback,
    required this.memberships,
  });

  factory WalletModel.fromJson(Map<String, dynamic> json) => WalletModel(
    stamps: (json['stamps'] as List? ?? [])
        .map((s) => StampCardModel.fromJson(s as Map<String, dynamic>))
        .toList(),
    coupons: (json['coupons'] as List? ?? [])
        .map((c) => CouponModel.fromJson(c as Map<String, dynamic>))
        .toList(),
    cashback:    List<Map<String, dynamic>>.from(json['cashback']    ?? []),
    memberships: List<Map<String, dynamic>>.from(json['memberships'] ?? []),
  );

  static const empty = WalletModel(stamps: [], coupons: [], cashback: [], memberships: []);
}
