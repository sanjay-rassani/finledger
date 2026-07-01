"""Test settings — fast, deterministic, no external broker."""

from __future__ import annotations

from .base import *  # noqa: F401,F403
from .base import DATABASES, env

DEBUG = False
ALLOWED_HOSTS = ["*"]

# Test databases are created/dropped and use session-level features, so connect
# directly to PostgreSQL rather than through PgBouncer's transaction pool.
DATABASES["default"]["HOST"] = env("POSTGRES_HOST", "localhost")
DATABASES["default"]["PORT"] = env("POSTGRES_DIRECT_PORT", "5432")

# Run Celery tasks inline during tests.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Faster password hashing in the test suite.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Use a local-memory cache so tests don't require a running Redis.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

# Capture emails in-memory for assertions.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
DEFAULT_FROM_EMAIL = "no-reply@finledger.local"
