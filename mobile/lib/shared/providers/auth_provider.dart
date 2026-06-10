// lib/shared/providers/auth_provider.dart
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../core/config/app_config.dart';
import '../../core/network/api_client.dart';
import '../../core/network/endpoints.dart';

// ── Models ──────────────────────────────────────────────────────────────────

class AuthState {
  final bool isAuthenticated;
  final bool isLoading;
  final String? error;
  final Map<String, dynamic>? user;

  const AuthState({
    this.isAuthenticated = false,
    this.isLoading = false,
    this.error,
    this.user,
  });

  AuthState copyWith({
    bool? isAuthenticated,
    bool? isLoading,
    String? error,
    Map<String, dynamic>? user,
  }) =>
      AuthState(
        isAuthenticated: isAuthenticated ?? this.isAuthenticated,
        isLoading: isLoading ?? this.isLoading,
        error: error,
        user: user ?? this.user,
      );
}

// ── Notifier ────────────────────────────────────────────────────────────────

class AuthNotifier extends Notifier<AuthState> {
  final _storage = const FlutterSecureStorage();

  @override
  AuthState build() {
    _checkPersistedToken();
    return const AuthState();
  }

  Future<void> _checkPersistedToken() async {
    final token = await _storage.read(key: AppConfig.tokenKey);
    if (token != null) {
      state = state.copyWith(isAuthenticated: true);
      await refreshProfile();
    }
  }

  Future<bool> login(String email, String password) async {
    state = state.copyWith(isLoading: true, error: null);
    try {
      final client = ref.read(apiClientProvider);
      final resp = await client.post(Endpoints.tokenObtain, data: {
        'email': email,
        'password': password,
      });
      final data = resp.data as Map<String, dynamic>;
      await _storage.write(key: AppConfig.tokenKey,  value: data['access']  as String);
      await _storage.write(key: AppConfig.refreshKey, value: data['refresh'] as String);
      state = state.copyWith(
        isAuthenticated: true,
        isLoading: false,
        user: data['user'] as Map<String, dynamic>?,
      );
      return true;
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: _parseError(e),
        isAuthenticated: false,
      );
      return false;
    }
  }

  Future<bool> register({
    required String email,
    required String username,
    required String password,
    required String passwordConfirm,
  }) async {
    state = state.copyWith(isLoading: true, error: null);
    try {
      final client = ref.read(apiClientProvider);
      await client.post(Endpoints.register, data: {
        'email': email,
        'username': username,
        'password': password,
        'password_confirm': passwordConfirm,
      });
      // Auto-login after register
      return login(email, password);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: _parseError(e));
      return false;
    }
  }

  Future<void> refreshProfile() async {
    try {
      final client = ref.read(apiClientProvider);
      final resp = await client.get(Endpoints.me);
      state = state.copyWith(user: resp.data as Map<String, dynamic>?);
    } catch (_) {}
  }

  Future<void> logout() async {
    await _storage.deleteAll();
    state = const AuthState(isAuthenticated: false);
  }

  String _parseError(dynamic e) {
    if (e is Exception) return e.toString().replaceAll('Exception: ', '');
    return 'Something went wrong. Please try again.';
  }
}

final authStateProvider = NotifierProvider<AuthNotifier, AuthState>(AuthNotifier.new);
