// lib/core/config/app_config.dart
import 'package:flutter/foundation.dart';

abstract class AppConfig {
  static const String _devApiBase  = 'http://localhost:8000/api/v1';
  static const String _prodApiBase = 'https://api.qrevents.app/api/v1';

  static const String _devArUrl   = 'http://localhost:8000/ar/';
  static const String _prodArUrl  = 'https://api.qrevents.app/ar/';

  static String get apiBase  => kDebugMode ? _devApiBase  : _prodApiBase;
  static String get arUrl    => kDebugMode ? _devArUrl    : _prodArUrl;
  static String get wsBase   => kDebugMode ? 'ws://localhost:8000' : 'wss://api.qrevents.app';

  static const String oneSignalAppId = String.fromEnvironment(
    'ONESIGNAL_APP_ID', defaultValue: '',
  );

  // Map tile config (CartoDB Dark — matches web prototype)
  static const String tileUrl =
      'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png';
  static const String tileAttrib = '© OpenStreetMap contributors © CARTO';

  // Default map centre: Lavapiés, Madrid
  static const double defaultLat = 40.4080;
  static const double defaultLng = -3.7005;
  static const double defaultZoom = 17.0;

  // Gameplay
  static const int nearbyRadiusM = 200;
  static const int maxNearbyAnchors = 50;
  static const int geofenceClaimRadiusM = 30;

  // JWT
  static const String tokenKey = 'qr_access_token';
  static const String refreshKey = 'qr_refresh_token';
}
