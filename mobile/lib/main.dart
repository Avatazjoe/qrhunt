import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:onesignal_flutter/onesignal_flutter.dart';

import 'core/config/app_config.dart';
import 'core/config/routes.dart';
import 'core/theme/app_theme.dart';
import 'shared/providers/auth_provider.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Lock to portrait orientation
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Status bar — transparent + dark icons in light areas
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.light,
    systemNavigationBarColor: Color(0xFF0A0A14),
    systemNavigationBarIconBrightness: Brightness.light,
  ));

  // OneSignal
  if (AppConfig.oneSignalAppId.isNotEmpty) {
    OneSignal.Debug.setLogLevel(OSLogLevel.error);
    OneSignal.initialize(AppConfig.oneSignalAppId);
    await OneSignal.Notifications.requestPermission(true);
  }

  runApp(const ProviderScope(child: QreventsHuntApp()));
}

class QreventsHuntApp extends ConsumerWidget {
  const QreventsHuntApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);
    return MaterialApp.router(
      title: 'qrevents Hunt',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.dark(),
      routerConfig: router,
    );
  }
}
