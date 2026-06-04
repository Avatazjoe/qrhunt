// lib/features/profile/presentation/pages/profile_page.dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../../core/theme/app_theme.dart';
import '../../../../shared/providers/auth_provider.dart';

class ProfilePage extends ConsumerWidget {
  const ProfilePage({super.key});

  static const _xpThresholds = [0,200,500,1000,2000,3500,5500,8000,11500,16000,22000];

  int _level(int xp) {
    for (int i = _xpThresholds.length - 1; i >= 0; i--) {
      if (xp >= _xpThresholds[i]) return i + 1;
    }
    return 1;
  }

  double _levelPct(int xp) {
    final lvl = _level(xp) - 1;
    final lo = _xpThresholds[lvl];
    final hi = lvl + 1 < _xpThresholds.length ? _xpThresholds[lvl + 1] : lo + 1000;
    return ((xp - lo) / (hi - lo)).clamp(0.0, 1.0);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authStateProvider);
    final user    = authState.user;
    final profile = user?['profile'] as Map?;
    final badges  = user?['badges']  as List? ?? [];
    final xp      = profile?['xp']   as int? ?? 0;
    final lvl     = _level(xp);
    final pct     = _levelPct(xp);

    return Scaffold(
      backgroundColor: AppColors.background,
      body: CustomScrollView(slivers: [
        SliverToBoxAdapter(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          // Hero
          Container(
            padding: EdgeInsets.fromLTRB(20, MediaQuery.of(context).padding.top + 20, 20, 24),
            child: Column(crossAxisAlignment: CrossAxisAlignment.center, children: [
              Container(
                width: 80, height: 80,
                decoration: BoxDecoration(
                  gradient: const LinearGradient(colors: [AppColors.primary, AppColors.secondary]),
                  shape: BoxShape.circle,
                ),
                child: const Center(child: Text('🧭', style: TextStyle(fontSize: 36))),
              ),
              const SizedBox(height: 12),
              Text(user?['username'] as String? ?? 'Explorer', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800, color: AppColors.textPrimary)),
              Text((user?['faction'] as String? ?? 'none') == 'none' ? 'No Faction' : user?['faction'] as String? ?? '',
                style: const TextStyle(fontSize: 13, color: AppColors.textSecondary)),
              const SizedBox(height: 10),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
                decoration: BoxDecoration(
                  gradient: LinearGradient(colors: [AppColors.primary.withOpacity(0.2), AppColors.secondary.withOpacity(0.2)]),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.primary.withOpacity(0.3)),
                ),
                child: Text('⚡ Level $lvl · ${xp.toString()} XP', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: AppColors.textPrimary)),
              ),
              const SizedBox(height: 12),
              ClipRRect(borderRadius: BorderRadius.circular(4), child: LinearProgressIndicator(
                value: pct, minHeight: 6,
                backgroundColor: AppColors.surfaceHigh,
                valueColor: const AlwaysStoppedAnimation(AppColors.primary),
              )),
            ]),
          ),

          // Stats
          IntrinsicHeight(
            child: Row(
              children: [
                _StatCell(label: 'Anchors',  value: '${profile?['anchors_discovered'] ?? 0}'),
                _StatCell(label: 'Routes',   value: '${profile?['routes_completed']   ?? 0}'),
                _StatCell(label: 'Streak',   value: '${profile?['current_streak_days'] ?? 0}d'),
              ],
            ),
          ),
          const Divider(height: 1),

          // Badges
          const Padding(
            padding: EdgeInsets.fromLTRB(20, 20, 20, 10),
            child: Text('BADGES', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textTertiary, letterSpacing: 0.1)),
          ),
          SizedBox(
            height: 90,
            child: ListView(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              scrollDirection: Axis.horizontal,
              children: [
                ...badges.map((b) => _BadgeItem(badge: b as Map<String, dynamic>)),
                _BadgeLocked(), _BadgeLocked(),
              ],
            ),
          ),

          // Settings
          const Padding(
            padding: EdgeInsets.fromLTRB(20, 20, 20, 10),
            child: Text('SETTINGS', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textTertiary, letterSpacing: 0.1)),
          ),
          _SettingsRow(label: 'Faction', sub: user?['faction'] as String? ?? 'Choose your path', onTap: () {}),
          _SettingsRow(label: 'Notifications', sub: 'Manage push preferences', onTap: () {}),
          _SettingsRow(
            label: 'Log out',
            sub: 'Sign out of your account',
            onTap: () async {
              await ref.read(authStateProvider.notifier).logout();
              if (context.mounted) context.go('/login');
            },
          ),
          const SizedBox(height: 32),
        ])),
      ]),
    );
  }
}

class _StatCell extends StatelessWidget {
  final String label, value;
  const _StatCell({required this.label, required this.value});
  @override
  Widget build(BuildContext context) => Expanded(
    child: Padding(
      padding: const EdgeInsets.symmetric(vertical: 16),
      child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
        Text(value, style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800, color: AppColors.primary)),
        const SizedBox(height: 2),
        Text(label.toUpperCase(), style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppColors.textTertiary, letterSpacing: 0.06)),
      ]),
    ),
  );
}

class _BadgeItem extends StatelessWidget {
  final Map<String, dynamic> badge;
  const _BadgeItem({required this.badge});
  @override
  Widget build(BuildContext context) => Container(
    width: 72, margin: const EdgeInsets.symmetric(horizontal: 5),
    padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
    decoration: BoxDecoration(color: AppColors.surfaceHigh, borderRadius: BorderRadius.circular(16), border: Border.all(color: AppColors.border)),
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      Text(badge['badge_emoji'] as String? ?? '🏆', style: const TextStyle(fontSize: 28)),
      const SizedBox(height: 4),
      Text(badge['badge_name'] as String? ?? '', textAlign: TextAlign.center, style: const TextStyle(fontSize: 9, color: AppColors.textTertiary, height: 1.2), maxLines: 2, overflow: TextOverflow.ellipsis),
    ]),
  );
}

class _BadgeLocked extends StatelessWidget {
  @override
  Widget build(BuildContext context) => Opacity(opacity: 0.3, child: Container(
    width: 72, margin: const EdgeInsets.symmetric(horizontal: 5),
    padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 8),
    decoration: BoxDecoration(color: AppColors.surfaceHigh, borderRadius: BorderRadius.circular(16), border: Border.all(color: AppColors.border)),
    child: const Column(mainAxisSize: MainAxisSize.min, children: [
      Text('🔒', style: TextStyle(fontSize: 28)),
      SizedBox(height: 4),
      Text('???', textAlign: TextAlign.center, style: TextStyle(fontSize: 9, color: AppColors.textTertiary)),
    ]),
  ));
}

class _SettingsRow extends StatelessWidget {
  final String label, sub;
  final VoidCallback onTap;
  const _SettingsRow({required this.label, required this.sub, required this.onTap});
  @override
  Widget build(BuildContext context) => InkWell(
    onTap: onTap,
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
      child: Row(children: [
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppColors.textPrimary)),
          const SizedBox(height: 2),
          Text(sub, style: const TextStyle(fontSize: 12, color: AppColors.textTertiary)),
        ])),
        const Icon(Icons.chevron_right, color: AppColors.textTertiary, size: 22),
      ]),
    ),
  );
}
