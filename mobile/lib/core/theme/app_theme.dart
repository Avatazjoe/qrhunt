// lib/core/theme/app_theme.dart
import 'package:flutter/material.dart';

abstract class AppColors {
  static const background  = Color(0xFF0A0A14);
  static const surface     = Color(0xFF12121E);
  static const surfaceHigh = Color(0xFF1A1A2A);
  static const border      = Color(0x1AFFFFFF);
  static const primary     = Color(0xFF3B82F6);  // blue-500
  static const secondary   = Color(0xFF8B5CF6);  // violet-500
  static const accent      = Color(0xFF10B981);  // emerald-500
  static const warning     = Color(0xFFF59E0B);  // amber-500
  static const danger      = Color(0xFFEF4444);  // red-500
  static const textPrimary    = Color(0xFFFFFFFF);
  static const textSecondary  = Color(0x80FFFFFF);
  static const textTertiary   = Color(0x40FFFFFF);

  // Rarity
  static const rarityCommon    = Color(0xFF6B7280);
  static const rarityUncommon  = Color(0xFF10B981);
  static const rarityRare      = Color(0xFF3B82F6);
  static const rarityEpic      = Color(0xFF8B5CF6);
  static const rarityLegendary = Color(0xFFF59E0B);

  static Color forRarity(String rarity) {
    return switch (rarity) {
      'uncommon'  => rarityUncommon,
      'rare'      => rarityRare,
      'epic'      => rarityEpic,
      'legendary' => rarityLegendary,
      _ => rarityCommon,
    };
  }
}

abstract class AppTheme {
  static ThemeData dark() => ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    scaffoldBackgroundColor: AppColors.background,
    colorScheme: const ColorScheme.dark(
      surface:          AppColors.background,
      onSurface:        AppColors.textPrimary,
      primary:          AppColors.primary,
      onPrimary:        AppColors.textPrimary,
      secondary:        AppColors.secondary,
      onSecondary:      AppColors.textPrimary,
      tertiary:         AppColors.accent,
    ),
    fontFamily: 'SpaceGrotesk',
    textTheme: const TextTheme(
      displayLarge:  TextStyle(fontSize: 32, fontWeight: FontWeight.w800, color: AppColors.textPrimary),
      displayMedium: TextStyle(fontSize: 24, fontWeight: FontWeight.w800, color: AppColors.textPrimary),
      titleLarge:    TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: AppColors.textPrimary),
      titleMedium:   TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppColors.textPrimary),
      bodyLarge:     TextStyle(fontSize: 15, fontWeight: FontWeight.w400, color: AppColors.textPrimary),
      bodyMedium:    TextStyle(fontSize: 13, fontWeight: FontWeight.w400, color: AppColors.textSecondary),
      labelSmall:    TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: AppColors.textTertiary, letterSpacing: 0.08),
    ),
    cardTheme: CardTheme(
      color: AppColors.surfaceHigh,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: AppColors.border, width: 1),
      ),
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: AppColors.background,
      foregroundColor: AppColors.textPrimary,
      elevation: 0,
      centerTitle: false,
    ),
    bottomNavigationBarTheme: const BottomNavigationBarThemeData(
      backgroundColor: AppColors.background,
      selectedItemColor: AppColors.primary,
      unselectedItemColor: AppColors.textTertiary,
      elevation: 0,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surfaceHigh,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: AppColors.border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: AppColors.border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: AppColors.primary, width: 1.5),
      ),
      labelStyle: const TextStyle(color: AppColors.textSecondary),
      hintStyle: const TextStyle(color: AppColors.textTertiary),
    ),
    elevatedButtonTheme: ElevatedButtonThemeData(
      style: ElevatedButton.styleFrom(
        backgroundColor: AppColors.primary,
        foregroundColor: Colors.white,
        minimumSize: const Size(double.infinity, 52),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, fontFamily: 'SpaceGrotesk'),
        elevation: 0,
      ),
    ),
    dividerTheme: const DividerThemeData(color: AppColors.border, thickness: 1),
  );
}
