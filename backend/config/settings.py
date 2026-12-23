"""Django settings for UCT ProcessIQ.

Secrets and environment-specific values come from environment variables only (R-16).
For local runs they are loaded from the repository-root `.env` file; see `.env.example`.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Existing environment variables win over values in .env (Docker Compose passes them directly).
load_dotenv(BASE_DIR.parent / ".env", override=False)


def env(name, default=None, required=False):
    value = os.environ.get(name, default)
    if required and (value is None or value == ""):
        raise ImproperlyConfigured(f"Environment variable {name} is required. See .env.example.")
    return value


def env_bool(name, default=False):
    return str(env(name, str(default))).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in str(env(name, default)).split(",") if item.strip()]


def env_int(name, default):
    return int(env(name, str(default)))


_ENVIRONMENTS = ("local", "development", "staging", "production")
PROCESSIQ_ENVIRONMENT = str(env("PROCESSIQ_ENVIRONMENT", "local") or "local").strip().lower()
if PROCESSIQ_ENVIRONMENT not in _ENVIRONMENTS:
    raise ImproperlyConfigured(
        f"PROCESSIQ_ENVIRONMENT must be one of {', '.join(_ENVIRONMENTS)}; got {PROCESSIQ_ENVIRONMENT!r}."
    )

# An empty value counts as unset. Default: enabled outside production, disabled in production.
_local_idp_raw = str(env("PROCESSIQ_LOCAL_IDP_ENABLED", "") or "").strip()
if _local_idp_raw:
    PROCESSIQ_LOCAL_IDP_ENABLED = env_bool("PROCESSIQ_LOCAL_IDP_ENABLED")
else:
    PROCESSIQ_LOCAL_IDP_ENABLED = PROCESSIQ_ENVIRONMENT != "production"

# Requirement 1.9: refuse to start in Production with the local email/password login enabled.
if PROCESSIQ_ENVIRONMENT == "production" and PROCESSIQ_LOCAL_IDP_ENABLED:
    raise ImproperlyConfigured(
        "PROCESSIQ_ENVIRONMENT=production conflicts with PROCESSIQ_LOCAL_IDP_ENABLED=true. "
        "Disable PROCESSIQ_LOCAL_IDP_ENABLED in production."
    )

SECRET_KEY = env("DJANGO_SECRET_KEY", required=True)
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "rest_framework_simplejwt.token_blacklist",
    "apps.accounts",
    "apps.organizations",
    "apps.audit_logs",
    "apps.production",
]

AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    # First, so every response (including errors from later middleware) gets X-Request-ID (Requirement 10.3).
    "config.common.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", required=True),
        "USER": env("DB_USER", required=True),
        "PASSWORD": env("DB_PASSWORD", required=True),
        "HOST": env("DB_HOST", "localhost"),
        "PORT": env("DB_PORT", "5432"),
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL", "redis://localhost:6379/0"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# All timestamps are stored timezone-aware in UTC (Requirement 6.3).
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
    ],
    # Views opt in with ScopedRateThrottle and throttle_scope (Requirement 10.8).
    "DEFAULT_THROTTLE_RATES": {"login": env("LOGIN_THROTTLE_RATE", "10/min")},
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Every error becomes a Controlled_Error_Response (Requirements 10.2, 10.5).
    "EXCEPTION_HANDLER": "config.common.exceptions.exception_handler",
}

# ADR-002. Lifetimes come from the environment (design.md: 15 minutes and 7 days by default).
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env_int("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", 15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env_int("JWT_REFRESH_TOKEN_LIFETIME_DAYS", 7)),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": False,
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "UCT ProcessIQ API",
    "DESCRIPTION": "From manufacturing data to measurable improvement.",
    "VERSION": "1.0.0",
    "SCHEMA_PATH_PREFIX": "/api/v1",
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:3000")

# Import file storage (ADR-015, task 1.2). Two private S3-compatible buckets: uploaded files and quarantine.
_S3_REQUIRED = (
    "S3_ENDPOINT_URL",
    "S3_ACCESS_KEY_ID",
    "S3_SECRET_ACCESS_KEY",
    "S3_BUCKET_NAME",
    "S3_QUARANTINE_BUCKET_NAME",
    "S3_REGION_NAME",
)
if PROCESSIQ_ENVIRONMENT in ("staging", "production"):
    _missing_s3 = [name for name in _S3_REQUIRED if not env(name)]
    if _missing_s3:
        raise ImproperlyConfigured(
            f"PROCESSIQ_ENVIRONMENT={PROCESSIQ_ENVIRONMENT} requires these environment variables: "
            f"{', '.join(_missing_s3)}. See .env.example."
        )


def _s3_storage(bucket_setting):
    return {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": env(bucket_setting) or None,
            "endpoint_url": env("S3_ENDPOINT_URL") or None,
            "access_key": env("S3_ACCESS_KEY_ID") or None,
            "secret_key": env("S3_SECRET_ACCESS_KEY") or None,
            "region_name": env("S3_REGION_NAME") or None,
            "default_acl": "private",
            "querystring_auth": False,
            "addressing_style": "path",
            "signature_version": "s3v4",
            "file_overwrite": False,
        },
    }


# Django's built-in defaults are repeated so adding the named storages keeps them intact.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "import_files": _s3_storage("S3_BUCKET_NAME"),
    "import_quarantine": _s3_storage("S3_QUARANTINE_BUCKET_NAME"),
}
# Import limits and scanner (ADR-016 item 10, ADR-015 item 5).
IMPORT_MAX_UPLOAD_BYTES = env_int("IMPORT_MAX_UPLOAD_BYTES", 8388608)
IMPORT_MAX_ROWS = env_int("IMPORT_MAX_ROWS", 100000)
IMPORT_MAX_ROW_ERRORS = env_int("IMPORT_MAX_ROW_ERRORS", 5000)
IMPORT_SCANNER_CLASS = env("IMPORT_SCANNER_CLASS") or "apps.production.ingestion.scanner.ClamdScanner"
CLAMD_HOST = env("CLAMD_HOST", "localhost")
CLAMD_PORT = env_int("CLAMD_PORT", 3310)
CLAMD_TIMEOUT_SECONDS = env_int("CLAMD_TIMEOUT_SECONDS", 30)
CELERY_BROKER_URL = env("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_TIMEZONE = "UTC"
