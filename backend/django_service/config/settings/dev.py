"""Development settings."""

from __future__ import annotations

from .base import *  # noqa: F401,F403
from .base import env_bool, env_list

DEBUG = env_bool("DJANGO_DEBUG", True)
# 0.0.0.0 lets the dev container be reached from the host; dev-only.
ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    ["localhost", "127.0.0.1", "0.0.0.0"],  # noqa: S104  # nosec B104
)

# Relaxed cookie security so local HTTP works without TLS.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Print emails to the console in development.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "no-reply@finledger.local"
