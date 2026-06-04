"""qrevents Hunt — Development Settings"""
from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = ["*"]

CORS_ALLOW_ALL_ORIGINS = True

# Use local file storage in dev
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Django Debug Toolbar
INSTALLED_APPS += ["debug_toolbar"]  # noqa: F405
MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]  # noqa: F405
INTERNAL_IPS = ["127.0.0.1", "0.0.0.0", "::1"]

# Faster password hashing in tests
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Email backend (prints to console)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# DRF Spectacular (API Docs)
INSTALLED_APPS += ["drf_spectacular"]  # noqa: F405
REST_FRAMEWORK["DEFAULT_SCHEMA_CLASS"] = "drf_spectacular.openapi.AutoSchema"  # noqa: F405
REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] += [  # noqa: F405
    "rest_framework.renderers.BrowsableAPIRenderer",
]

SPECTACULAR_SETTINGS = {
    "TITLE": "qrevents Hunt API",
    "DESCRIPTION": "Geospatial Urban Exploration Platform API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

# Logging
LOGGING["loggers"]["apps"]["level"] = "DEBUG"  # noqa: F405

# Celery — synchronous in dev for easier debugging
# Uncomment to run tasks inline (no worker needed):
# CELERY_TASK_ALWAYS_EAGER = True
