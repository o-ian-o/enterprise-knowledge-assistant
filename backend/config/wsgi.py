"""
WSGI config for Enterprise Knowledge Assistant.

Exposes the WSGI callable as a module-level variable named ``application``.
For production deployment with Gunicorn:
    gunicorn config.wsgi:application --bind 0.0.0.0:8000
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
