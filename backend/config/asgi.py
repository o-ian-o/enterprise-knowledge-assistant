"""
ASGI config for Enterprise Knowledge Assistant.

Exposes the ASGI callable as a module-level variable named ``application``.
Supports async views and future WebSocket integration for real-time chat.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()
