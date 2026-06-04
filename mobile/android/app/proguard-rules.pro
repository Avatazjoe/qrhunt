# Flutter
-keep class io.flutter.** { *; }
-keep class io.flutter.plugins.** { *; }

# OneSignal
-keep class com.onesignal.** { *; }
-dontwarn com.onesignal.**

# WebView
-keepclassmembers class * extends android.webkit.WebViewClient {
    public void *(android.webkit.WebView, java.lang.String, android.graphics.Bitmap);
    public boolean *(android.webkit.WebView, java.lang.String);
}

# Geolocator
-keep class com.baseflow.geolocator.** { *; }

# Keep model classes
-keep class app.qrevents.hunt.** { *; }
