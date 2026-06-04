// lib/features/wallet/presentation/pages/wallet_page.dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../../../core/network/api_client.dart';
import '../../../../core/network/endpoints.dart';
import '../../../../core/theme/app_theme.dart';

class WalletPage extends ConsumerStatefulWidget {
  const WalletPage({super.key});
  @override
  ConsumerState<WalletPage> createState() => _WalletPageState();
}

class _WalletPageState extends ConsumerState<WalletPage> with SingleTickerProviderStateMixin {
  late TabController _tabs;
  Map<String, dynamic>? _wallet;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 4, vsync: this);
    _loadWallet();
  }

  @override
  void dispose() { _tabs.dispose(); super.dispose(); }

  Future<void> _loadWallet() async {
    try {
      final r = await ref.read(apiClientProvider).get(Endpoints.wallet);
      setState(() { _wallet = r.data as Map<String, dynamic>?; _loading = false; });
    } catch (_) { setState(() => _loading = false); }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: const Text('💳  Wallet', style: TextStyle(fontWeight: FontWeight.w800)),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: _loadWallet)],
        bottom: TabBar(
          controller: _tabs,
          isScrollable: true,
          labelColor: AppColors.primary,
          unselectedLabelColor: AppColors.textTertiary,
          indicatorColor: AppColors.primary,
          tabs: const [Tab(text: '🏅 Stamps'), Tab(text: '🎟 Coupons'), Tab(text: '💰 Cashback'), Tab(text: '✨ Members')],
        ),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: AppColors.primary))
          : TabBarView(
              controller: _tabs,
              children: [
                _StampsTab(stamps: _wallet?['stamps'] as List? ?? []),
                _CouponsTab(coupons: _wallet?['coupons'] as List? ?? []),
                _CashbackTab(cashback: _wallet?['cashback'] as List? ?? []),
                _MembershipsTab(memberships: _wallet?['memberships'] as List? ?? []),
              ],
            ),
    );
  }
}

class _StampsTab extends StatelessWidget {
  final List stamps;
  const _StampsTab({required this.stamps});
  @override
  Widget build(BuildContext context) {
    if (stamps.isEmpty) return const _EmptyState(icon: '🏅', label: 'No active stamp cards yet.\nVisit a business to start collecting!');
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: stamps.length,
      itemBuilder: (_, i) => _StampCard(stamp: stamps[i] as Map<String, dynamic>),
    );
  }
}

class _StampCard extends StatelessWidget {
  final Map<String, dynamic> stamp;
  const _StampCard({required this.stamp});
  @override
  Widget build(BuildContext context) {
    final total   = stamp['stamps_required'] as int? ?? 5;
    final current = stamp['current_stamps']  as int? ?? 0;
    final name    = stamp['business_name']   as String? ?? 'Business';
    final reward  = stamp['completion_reward_description'] as String? ?? 'Free item';
    final pct     = current / total;
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Container(width: 44, height: 44, decoration: BoxDecoration(color: AppColors.surfaceHigh, borderRadius: BorderRadius.circular(12)),
                child: const Center(child: Text('🍺', style: TextStyle(fontSize: 22)))),
            const SizedBox(width: 12),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: AppColors.textPrimary)),
              Text(reward, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
            ])),
            Text('$current/$total', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: AppColors.warning)),
          ]),
          const SizedBox(height: 12),
          Wrap(spacing: 6, runSpacing: 6, children: List.generate(total, (i) => Container(
            width: 26, height: 26,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: i < current ? AppColors.warning : AppColors.surfaceHigh,
              border: Border.all(color: AppColors.border),
            ),
          ))),
          const SizedBox(height: 10),
          ClipRRect(borderRadius: BorderRadius.circular(4), child: LinearProgressIndicator(
            value: pct, backgroundColor: AppColors.surfaceHigh,
            valueColor: const AlwaysStoppedAnimation(AppColors.warning), minHeight: 4,
          )),
        ]),
      ),
    );
  }
}

class _CouponsTab extends StatelessWidget {
  final List coupons;
  const _CouponsTab({required this.coupons});
  @override
  Widget build(BuildContext context) {
    if (coupons.isEmpty) return const _EmptyState(icon: '🎟', label: 'No coupons yet.\nClaim anchors to unlock them!');
    return ListView.builder(
      padding: const EdgeInsets.all(16), itemCount: coupons.length,
      itemBuilder: (_, i) => _CouponCard(coupon: coupons[i] as Map<String, dynamic>),
    );
  }
}

class _CouponCard extends StatelessWidget {
  final Map<String, dynamic> coupon;
  const _CouponCard({required this.coupon});
  @override
  Widget build(BuildContext context) {
    final title   = coupon['title']         as String? ?? 'Coupon';
    final code    = coupon['code']          as String? ?? '------';
    final bizName = coupon['business_name'] as String? ?? '';
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20), side: BorderSide(color: AppColors.accent.withOpacity(0.3))),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppColors.textPrimary)),
          const SizedBox(height: 4),
          Text(bizName, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            decoration: BoxDecoration(color: AppColors.accent.withOpacity(0.1), borderRadius: BorderRadius.circular(10), border: Border.all(color: AppColors.accent.withOpacity(0.3))),
            child: Text(code, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: 0.12, color: AppColors.accent)),
          ),
          const SizedBox(height: 8),
          const Text('Show to staff for redemption', style: TextStyle(fontSize: 12, color: AppColors.textTertiary)),
        ]),
      ),
    );
  }
}

class _CashbackTab extends StatelessWidget {
  final List cashback;
  const _CashbackTab({required this.cashback});
  @override
  Widget build(BuildContext context) {
    if (cashback.isEmpty) return const _EmptyState(icon: '💰', label: 'No cashback balance yet.');
    return ListView.builder(
      padding: const EdgeInsets.all(16), itemCount: cashback.length,
      itemBuilder: (_, i) {
        final c = cashback[i] as Map<String, dynamic>;
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(c['business_name'] as String? ?? '', style: const TextStyle(fontSize: 14, color: AppColors.textSecondary)),
            const SizedBox(height: 4),
            Text('€${c['pending_balance']}', style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w800, color: AppColors.warning)),
            const Text('Available balance', style: TextStyle(fontSize: 11, color: AppColors.textTertiary, letterSpacing: 0.05)),
          ])),
        );
      },
    );
  }
}

class _MembershipsTab extends StatelessWidget {
  final List memberships;
  const _MembershipsTab({required this.memberships});
  @override
  Widget build(BuildContext context) {
    if (memberships.isEmpty) return const _EmptyState(icon: '✨', label: 'No active memberships.');
    return ListView.builder(
      padding: const EdgeInsets.all(16), itemCount: memberships.length,
      itemBuilder: (_, i) {
        final m = memberships[i] as Map<String, dynamic>;
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20), side: BorderSide(color: AppColors.secondary.withOpacity(0.3))),
          child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text((m['tier_name'] as String? ?? '').toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.secondary, letterSpacing: 0.1)),
            const SizedBox(height: 4),
            Text(m['business_name'] as String? ?? '', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppColors.textPrimary)),
            const SizedBox(height: 4),
            Text('€${m['price_monthly']}/mo · Expires ${m['expires_at']?.toString().substring(0,10) ?? ''}', style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
          ])),
        );
      },
    );
  }
}

class _EmptyState extends StatelessWidget {
  final String icon, label;
  const _EmptyState({required this.icon, required this.label});
  @override
  Widget build(BuildContext context) => Center(child: Column(mainAxisSize: MainAxisSize.min, children: [
    Text(icon, style: const TextStyle(fontSize: 48)),
    const SizedBox(height: 16),
    Text(label, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, color: AppColors.textSecondary, height: 1.5)),
  ]));
}
