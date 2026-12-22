from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError
from django.db import models

from config.common.models import TimeStampedModel


class Status(models.TextChoices):
    ACTIVE = "active", "Active"
    INACTIVE = "inactive", "Inactive"


def validate_iana_timezone(value):
    """Reject anything that is not a valid IANA timezone name (Requirement 6.2)."""
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError, OSError, TypeError):
        raise ValidationError("%(value)s is not a valid IANA timezone.", params={"value": value}, code="invalid_timezone")


class Organization(TimeStampedModel):
    name = models.CharField(max_length=200, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "organizations"

    def __str__(self):
        return self.name


class Site(TimeStampedModel):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, related_name="sites")
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=300, blank=True)
    timezone = models.CharField(max_length=64, validators=[validate_iana_timezone])
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "sites"
        constraints = [
            models.UniqueConstraint(fields=["organization", "name"], name="unique_site_name_per_org"),
        ]

    def clean(self):
        super().clean()
        validate_iana_timezone(self.timezone)

    def __str__(self):
        return self.name


class Department(TimeStampedModel):
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="departments")
    name = models.CharField(max_length=200)

    class Meta:
        db_table = "departments"
        constraints = [
            models.UniqueConstraint(fields=["site", "name"], name="unique_department_name_per_site"),
        ]

    def __str__(self):
        return self.name
