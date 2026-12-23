from django.core.exceptions import ValidationError
from django.db import models

from apps.organizations.models import Status
from config.common.models import TimeStampedModel


class ProductionLine(TimeStampedModel):
    site = models.ForeignKey("organizations.Site", on_delete=models.PROTECT, related_name="production_lines")
    department = models.ForeignKey(
        "organizations.Department", on_delete=models.PROTECT, related_name="production_lines"
    )
    name = models.CharField(max_length=200)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "production_lines"
        constraints = [
            models.UniqueConstraint(fields=["site", "name"], name="unique_line_name_per_site"),
        ]

    def clean(self):
        super().clean()
        if self.department_id and self.site_id and self.department.site_id != self.site_id:
            raise ValidationError({"department": "Department must belong to the line's site."})

    def __str__(self):
        return self.name


class Workstation(TimeStampedModel):
    production_line = models.ForeignKey(ProductionLine, on_delete=models.PROTECT, related_name="workstations")
    name = models.CharField(max_length=200)
    sequence = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "workstations"
        ordering = ["production_line_id", "sequence"]
        constraints = [
            models.UniqueConstraint(
                fields=["production_line", "sequence"], name="unique_workstation_sequence_per_line"
            ),
            models.CheckConstraint(condition=models.Q(sequence__gte=1), name="workstation_sequence_positive"),
        ]

    @property
    def site(self):
        """The Site reached through the production line (not a stored FK); used for authorization."""
        return self.production_line.site

    def __str__(self):
        return self.name
