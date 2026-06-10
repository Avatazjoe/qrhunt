// lib/shared/providers/wallet_provider.dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../core/network/api_client.dart';
import '../../core/network/endpoints.dart';
import '../models/user_model.dart';

class WalletNotifier extends AsyncNotifier<WalletModel> {
  @override
  Future<WalletModel> build() => _fetch();

  Future<WalletModel> _fetch() async {
    final client = ref.read(apiClientProvider);
    final resp = await client.get(Endpoints.wallet);
    return WalletModel.fromJson(resp.data as Map<String, dynamic>);
  }

  Future<void> refresh() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(_fetch);
  }

  /// Optimistically remove a coupon from the local state after redemption.
  void removeCoupon(String couponId) {
    state.whenData((wallet) {
      state = AsyncData(WalletModel(
        stamps:      wallet.stamps,
        coupons:     wallet.coupons.where((c) => c.id != couponId).toList(),
        cashback:    wallet.cashback,
        memberships: wallet.memberships,
      ));
    });
  }
}

final walletProvider = AsyncNotifierProvider<WalletNotifier, WalletModel>(
  WalletNotifier.new,
);
