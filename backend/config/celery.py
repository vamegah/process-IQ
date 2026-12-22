"""Celery application. Settings prefixed CELERY_ in config/settings.py configure it.

No task runs in Milestone 1; the worker starts so later specs can add tasks.
"""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("processiq")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
