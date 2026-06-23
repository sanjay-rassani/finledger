"""ASGI entry point.

Django Channels routing for user-facing WebSockets (Req §5) is added in
Phase 2; for now this exposes the standard HTTP ASGI application.
"""

from __future__ import annotations

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

application = get_asgi_application()
