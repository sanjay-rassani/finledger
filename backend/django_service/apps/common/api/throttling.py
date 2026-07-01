"""Redis-backed rate limiting tiers (Req §8.4).

Scopes map to ``DEFAULT_THROTTLE_RATES`` in settings. Anonymous/auth/webhook
tiers are keyed by client IP; authenticated tiers by user id.
"""

from __future__ import annotations

from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    """Login/register: per-IP."""

    scope = "auth"


class MFARateThrottle(UserRateThrottle):
    scope = "mfa"


class ReadRateThrottle(UserRateThrottle):
    scope = "read"


class WriteRateThrottle(UserRateThrottle):
    scope = "write"


class PaymentRateThrottle(UserRateThrottle):
    scope = "payment"


class AdminRateThrottle(UserRateThrottle):
    scope = "admin"


class WebhookRateThrottle(AnonRateThrottle):
    """Inbound webhooks: per registered provider IP."""

    scope = "webhook"
