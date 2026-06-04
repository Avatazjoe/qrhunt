// lib/core/config/routes.dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../features/auth/presentation/pages/login_page.dart';
import '../../features/auth/presentation/pages/register_page.dart';
import '../../features/explore/presentation/pages/explore_page.dart';
import '../../features/ar/presentation/pages/ar_page.dart';
import '../../features/wallet/presentation/pages/wallet_page.dart';
import '../../features/profile/presentation/pages/profile_page.dart';
import '../../shared/widgets/shell_scaffold.dart';
import '../../shared/providers/auth_provider.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final authNotifier = ref.watch(authStateProvider.notifier);

  return GoRouter(
    initialLocation: '/explore',
    debugLogDiagnostics: false,
    redirect: (context, state) {
      final isAuthenticated = ref.read(authStateProvider).isAuthenticated;
      final onAuth = state.matchedLocation == '/login' || state.matchedLocation == '/register';

      if (!isAuthenticated && !onAuth) return '/login';
      if (isAuthenticated && onAuth) return '/explore';
      return null;
    },
    routes: [
      // Auth routes
      GoRoute(path: '/login',    builder: (_, __) => const LoginPage()),
      GoRoute(path: '/register', builder: (_, __) => const RegisterPage()),

      // Main shell with bottom nav
      ShellRoute(
        builder: (context, state, child) => ShellScaffold(child: child),
        routes: [
          GoRoute(path: '/explore', builder: (_, __) => const ExplorePage()),
          GoRoute(path: '/ar',      builder: (_, __) => const ArPage()),
          GoRoute(path: '/wallet',  builder: (_, __) => const WalletPage()),
          GoRoute(path: '/profile', builder: (_, __) => const ProfilePage()),
        ],
      ),
    ],
    errorBuilder: (_, state) => Scaffold(
      body: Center(child: Text('Route not found: ${state.error}')),
    ),
  );
});
