from django.conf import settings
from django.db import models
from django.utils import timezone

from config.common.models import TimeStampedModel


class AuditLogImmutableError(Exception):
    """Raised on any attempt to update or delete an AuditLog row (R-15, Requirement 7.5)."""


class AuditLogQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise AuditLogImmutableError("AuditLog rows cannot be updated.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise AuditLogImmutableError("AuditLog rows cannot be updated.")

    def delete(self):
        raise AuditLogImmutableError("AuditLog rows cannot be deleted.")


class AuditLog(TimeStampedModel):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="audit_events",
    )
    action = models.CharField(max_length=100)
    resource_type = models.CharField(max_length=100)
    resource_id = models.CharField(max_length=64, blank=True)
    timestamp = models.DateTimeField(default=timezone.now, editable=False)
    metadata = models.JSONField(default=dict, blank=True)

    objects = AuditLogQuerySet.as_manager()

    class Meta:
        db_table = "audit_logs"
        indexes = [
            models.Index(fields=["resource_type", "resource_id"], name="audit_resource_idx"),
            models.Index(fields=["timestamp"], name="audit_timestamp_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AuditLogImmutableError("AuditLog rows cannot be updated.")
        # Insert only: a forged instance with an existing pk must fail, not overwrite.
        kwargs["force_insert"] = True
        kwargs["force_update"] = False
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AuditLogImmutableError("AuditLog rows cannot be deleted.")

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M:%S} {self.action} {self.resource_type}/{self.resource_id}"
