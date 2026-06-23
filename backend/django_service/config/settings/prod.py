"""Production settings — security hardened (Req §9)."""

from __future__ import annotations

from .base import *  # noqa: F401,F403
from .base import env_int

DEBUG = False

# TLS / HSTS — TLS 1.2+ terminated at the load balancer (Req §9 Data Protection).
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = env_int("DJANGO_HSTS_SECONDS", 31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Cookies only over HTTPS (Req §9 Session Strategy).
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
