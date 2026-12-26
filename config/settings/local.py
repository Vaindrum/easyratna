"""Convenient local development settings. Never use these for a live service."""

import os

from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "local-only-secret-do-not-deploy")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "web"]
