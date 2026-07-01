"""Base Django settings shared across all environments.

Environment-specific overrides live in ``dev.py``, ``prod.py`` and ``test.py``.
Settings are sourced from environment variables (see ``.env.example``) so that
no secrets are committed to source control (Req §9 "Secrets management").
"""

from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# config/settings/base.py -> config/settings -> config -> django_service
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ---------------------------------------------------------------------------
# Small env helpers (avoid a hard dependency on django-environ)
# ---------------------------------------------------------------------------
def env(key: str, default: str | None = None) -> str | None:
    return os.environ.get(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_list(key: str, default: list[str] | None = None) -> list[str]:
    raw = os.environ.get(key)
    if not raw:
        return list(default or [])
    return [item.strip() for item in raw.split(",") if item.strip()]


def env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    if raw is None or raw == "":
        return default
    return int(raw)


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-only-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "users.User"


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
]

# Bounded contexts (Req §10.1). ``common`` holds shared base models/utilities.
LOCAL_APPS = [
    "apps.common",
    "apps.users",
    "apps.accounts",
    "apps.ledger",
    "apps.transactions",
    "apps.payments",
    "apps.budgets",
    "apps.goals",
    "apps.notifications",
    "apps.audit",
    "apps.permissions",
    "apps.exchange_rates",
    "apps.outbox",
    "apps.ops",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ---------------------------------------------------------------------------
# CORS / CSRF for the SPA frontend (Req §13, ADR 003 session cookies)
# ---------------------------------------------------------------------------
FRONTEND_ORIGINS = env_list("FRONTEND_ORIGINS", ["http://localhost:3000"])
CORS_ALLOWED_ORIGINS = FRONTEND_ORIGINS
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = FRONTEND_ORIGINS

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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


# ---------------------------------------------------------------------------
# Database (PostgreSQL via PgBouncer in transaction-pooling mode, Req §6, §10)
# ---------------------------------------------------------------------------
# CONN_MAX_AGE=0 and DISABLE_SERVER_SIDE_CURSORS=True are required when running
# behind PgBouncer in transaction mode.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "finledger"),
        "USER": env("POSTGRES_USER", "finledger"),
        "PASSWORD": env("POSTGRES_PASSWORD", "finledger"),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "6432"),
        "CONN_MAX_AGE": 0,
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": {
            "connect_timeout": 5,
            # PgBouncer transaction pooling is incompatible with psycopg3's
            # server-side prepared statements; disable them.
            "prepare_threshold": None,
        },
    }
}


# ---------------------------------------------------------------------------
# Cache + Redis (Req §6: cache, rate limiting, Celery broker)
# ---------------------------------------------------------------------------
REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}


# ---------------------------------------------------------------------------
# Password hashing — Argon2id first (Req §7.6, §9)
# ---------------------------------------------------------------------------
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

_PW_VALIDATION = "django.contrib.auth.password_validation"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"{_PW_VALIDATION}.UserAttributeSimilarityValidator"},
    {
        "NAME": f"{_PW_VALIDATION}.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": f"{_PW_VALIDATION}.CommonPasswordValidator"},
    {"NAME": f"{_PW_VALIDATION}.NumericPasswordValidator"},
]


# ---------------------------------------------------------------------------
# Internationalisation / time (Req §7.5: store everything UTC)
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]


# ---------------------------------------------------------------------------
# Django REST Framework (Req §8)
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    # Cursor-based pagination (base64 cursor, default 25 / max 100) (Req §8.2).
    "DEFAULT_PAGINATION_CLASS": "apps.common.api.pagination.CursorPagination",
    # RFC 7807 problem+json errors (Req §8.1).
    "EXCEPTION_HANDLER": "apps.common.api.errors.exception_handler",
    # Rate limiting tiers (Req §8.4); applied per-view via throttle classes.
    "DEFAULT_THROTTLE_RATES": {
        "auth": "10/min",
        "mfa": "5/min",
        "read": "300/min",
        "write": "60/min",
        "payment": "10/min",
        "admin": "30/min",
        "webhook": "100/min",
    },
}


# ---------------------------------------------------------------------------
# Money / Decimal discipline (Req §7.1)
# ---------------------------------------------------------------------------
# Default scale/precision for monetary NUMERIC columns. Banker's rounding is
# applied in the Money value object (Phase 1), never via float.
MONEY_MAX_DIGITS = 19
MONEY_DECIMAL_PLACES = 4
DEFAULT_DISPLAY_CURRENCY = "USD"


# ---------------------------------------------------------------------------
# Celery (broker/back-end on Redis; RabbitMQ swap in Phase 4) (Req §5, §6)
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = env("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", REDIS_URL)
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TIMEZONE = "UTC"
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_TRACK_STARTED = True

# Periodic jobs (Req §5 outbox relay, §7.2 reconciliation).
CELERY_BEAT_SCHEDULE = {
    "outbox-poll": {
        "task": "apps.outbox.tasks.poll_outbox",
        "schedule": 5.0,
    },
    "reconcile-balances": {
        "task": "apps.ledger.tasks.reconcile_all_accounts",
        "schedule": 60.0 * 15,
    },
    "process-scheduled-payments": {
        "task": "apps.payments.tasks.process_scheduled_payments",
        "schedule": 60.0,
    },
    "refresh-exchange-rates": {
        "task": "apps.exchange_rates.tasks.refresh_exchange_rates",
        "schedule": 60.0 * 60,
    },
}


# ---------------------------------------------------------------------------
# Object storage (S3 / MinIO emulator) (Req §6)
# ---------------------------------------------------------------------------
OBJECT_STORAGE = {
    "ENDPOINT_URL": env("S3_ENDPOINT_URL", "http://localhost:9000"),
    "ACCESS_KEY": env("S3_ACCESS_KEY", "finledger"),
    "SECRET_KEY": env("S3_SECRET_KEY", "finledger-secret"),
    "BUCKET": env("S3_BUCKET", "finledger-local"),
    "REGION": env("S3_REGION", "us-east-1"),
}


# ---------------------------------------------------------------------------
# Security headers (tightened further in prod.py) (Req §9)
# ---------------------------------------------------------------------------
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SAMESITE = "Strict"


# ---------------------------------------------------------------------------
# Logging — structured-ish console logging by default
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("DJANGO_LOG_LEVEL", "INFO"),
    },
}
