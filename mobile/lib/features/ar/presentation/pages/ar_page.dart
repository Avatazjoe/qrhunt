// lib/features/ar/presentation/pages/ar_page.dart
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/config/app_config.dart';
import '../../../../core/theme/app_theme.dart';
import '../../../../shared/providers/auth_provider.dart';

class ArPage extends ConsumerStatefulWidget {
  const ArPage({super.key});

  @override
  ConsumerState<ArPage> createState() => _ArPageState();
}

class _ArPageState extends ConsumerState<ArPage> {
  WebViewController? _controller;
  bool _cameraGranted = false;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _requestCameraPermission();
  }

  Future<void> _requestCameraPermission() async {
    final status = await Permission.camera.request();
    if (status.isGranted) {
      setState(() => _cameraGranted = true);
      await _initWebView();
    } else {
      setState(() => _cameraGranted = false);
    }
  }

  Future<void> _initWebView() async {
    final token = await const FlutterSecureStorage().read(key: AppConfig.tokenKey) ?? '';

    final controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(Colors.black)
      ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) {
          // Inject the auth token so AR engine can claim rewards
          controller.runJavaScript(
            'window.AR_TOKEN = "$token"; window.AR_API_BASE = "${AppConfig.apiBase}";',
          );
          setState(() => _loading = false);
        },
      ))
      // Flutter channel — receives messages from AR engine JS
      ..addJavaScriptChannel(
        'FlutterChannel',
        onMessageReceived: (msg) => _handleArMessage(msg.message),
      )
      ..loadRequest(Uri.parse(
        '${AppConfig.arUrl}?token=$token',
      ));

    setState(() => _controller = controller);
  }

  void _handleArMessage(String raw) {
    try {
      final data = jsonDecode(raw) as Map<String, dynamic>;
      switch (data['type']) {
        case 'close_ar':
          context.go('/explore');
          break;
        case 'anchor_claimed':
          final xp = data['xp'] as int? ?? 0;
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text('+$xp XP via AR!'),
            backgroundColor: AppColors.accent,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          ));
          break;
        case 'location_update':
          // Could send to backend here if needed
          break;
      }
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    if (!_cameraGranted) {
      return _PermissionDenied(onRetry: _requestCameraPermission);
    }

    return Scaffold(
      backgroundColor: Colors.black,
      body: Stack(
        children: [
          if (_controller != null)
            WebViewWidget(controller: _controller!)
          else
            const _ArLoading(),
          if (_loading) const _ArLoading(),
        ],
      ),
    );
  }
}

class _ArLoading extends StatelessWidget {
  const _ArLoading();

  @override
  Widget build(BuildContext context) => const Scaffold(
    backgroundColor: Colors.black,
    body: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          CircularProgressIndicator(color: AppColors.primary, strokeWidth: 2),
          SizedBox(height: 20),
          Text('Activating AR…', style: TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.w600)),
          SizedBox(height: 8),
          Text('Allow camera access when prompted', style: TextStyle(color: AppColors.textSecondary, fontSize: 13)),
        ],
      ),
    ),
  );
}

class _PermissionDenied extends StatelessWidget {
  final VoidCallback onRetry;
  const _PermissionDenied({required this.onRetry});

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: AppColors.background,
    body: Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('📷', style: TextStyle(fontSize: 64)),
            const SizedBox(height: 20),
            const Text('Camera Access Required', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: AppColors.textPrimary)),
            const SizedBox(height: 8),
            const Text(
              'qrevents Hunt needs your camera to show AR anchors in the real world.',
              textAlign: TextAlign.center,
              style: TextStyle(color: AppColors.textSecondary, fontSize: 14),
            ),
            const SizedBox(height: 28),
            ElevatedButton(onPressed: onRetry, child: const Text('Grant Camera Access')),
          ],
        ),
      ),
    ),
  );
}
