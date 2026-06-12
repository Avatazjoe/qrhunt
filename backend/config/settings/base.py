"""
qrevents Hunt — Base Django Settings
"""
import os
from pathlib import Path
from datetime import timedelta
import environ

# Path to base.py: <REPO_ROOT>/backend/config/settings/base.py
BASE_DIR = Path(__file__).resolve().parents[2] # backend/
REPO_ROOT = BASE_DIR.parent # qrevents-hunt/ (Project Root)

env = environ.Env(DEBUG=(bool, False))
# Look for .env in the repo root
environ.Env.read_env(str(REPO_ROOT / ".env"))

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = True
ALLOWED_HOSTS = ["*"]

# ─── INSTALLED APPS ─────────────────────────────────────────────────────────
INSTALLED_APPS = [
    "daphne",      # Must be at the very top for WebSockets
    "channels",    # Django Channels
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",

    # Third party
    "rest_framework",
    "rest_framework_gis",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",

    # Local apps
    "apps.core",
    "apps.users",
    "apps.anchors",
    "apps.routes",
    "apps.assets",
    "apps.events",
    "apps.quests",
    "apps.loyalty",
    "apps.rewards",
    "apps.stories",
    "apps.analytics",
    "apps.campaigns",
    "apps.businesses",
    "apps.notifications",
    "apps.organizations",
]

AUTH_USER_MODEL = "users.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

CORS_ALLOW_ALL_ORIGINS = True

# ─── ASGI / CHANNELS ────────────────────────────────────────────────────────
ASGI_APPLICATION = "config.asgi.application"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [env("REDIS_URL", default="redis://127.0.0.1:6379/0")],
        },
    },
}

# ─── REST FRAMEWORK ─────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ─── DATABASE ───────────────────────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": env("POSTGRES_DB"),
        "USER": env("POSTGRES_USER"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST", default="localhost"),
        "PORT": env("POSTGRES_PORT", default="5432"),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
ROOT_URLCONF = "config.urls"

# ─── TEMPLATES ──────────────────────────────────────────────────────────────
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            str(REPO_ROOT / "web-native"),
            str(REPO_ROOT / "web"),
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ─── STATIC & MEDIA ─────────────────────────────────────────────────────────
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Tell Django to look for static files in these directories
STATICFILES_DIRS = [
    REPO_ROOT / "web-native",
    REPO_ROOT / "web",
]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ─── GAME LOGIC ─────────────────────────────────────────────────────────────
QREVENTS_HUNT = {
    "LEVEL_XP_THRESHOLDS": [0, 200, 500, 1000, 2000, 3500, 5500, 8000, 11500, 16000, 22000],
    "NEARBY_RADIUS_METERS": 500,
}

GDAL_LIBRARY_PATH = '/opt/homebrew/opt/gdal/lib/libgdal.dylib'
GEOS_LIBRARY_PATH = '/opt/homebrew/opt/geos/lib/libgeos_c.dylib'
