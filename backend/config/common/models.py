"""Abstract base model for every ProcessIQ table (04-backend-python.md)."""

import uuid

from django.db import models


class TimeStampedModel(models.Model):
    """UUID primary key plus UTC creation and update timestamps.

    Timestamps are timezone-aware because settings set USE_TZ = True and TIME_ZONE = "UTC"
    (Requirements 6.3, 6.4).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
