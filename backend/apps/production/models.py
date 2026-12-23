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


class ProductFamily(TimeStampedModel):
    organization = models.ForeignKey(
        "organizations.Organization", on_delete=models.PROTECT, related_name="product_families"
    )
    name = models.CharField(max_length=200)

    class Meta:
        db_table = "product_families"
        constraints = [
            models.UniqueConstraint(fields=["organization", "name"], name="unique_product_family_name_per_org"),
        ]

    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    organization = models.ForeignKey("organizations.Organization", on_delete=models.PROTECT, related_name="products")
    family = models.ForeignKey(
        ProductFamily, null=True, blank=True, on_delete=models.PROTECT, related_name="products"
    )
    code = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    revision = models.CharField(max_length=50)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        db_table = "products"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code", "revision"], name="unique_product_code_revision_per_org"
            ),
        ]

    def clean(self):
        super().clean()
        if self.family_id and self.organization_id and self.family.organization_id != self.organization_id:
            raise ValidationError({"family": "Product family must belong to the product's organization."})

    def __str__(self):
        return f"{self.code} {self.revision}"


class ProductionOrder(TimeStampedModel):
    site = models.ForeignKey("organizations.Site", on_delete=models.PROTECT, related_name="production_orders")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="production_orders")
    production_line = models.ForeignKey(
        ProductionLine, on_delete=models.PROTECT, related_name="production_orders"
    )
    order_number = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()

    class Meta:
        db_table = "production_orders"
        constraints = [
            models.UniqueConstraint(fields=["site", "order_number"], name="unique_order_number_per_site"),
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="production_order_quantity_positive"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.production_line_id and self.site_id and self.production_line.site_id != self.site_id:
            errors["production_line"] = "Production line must belong to the order's site."
        if self.product_id and self.site_id and self.product.organization_id != self.site.organization_id:
            errors["product"] = "Product must belong to the same organization as the order's site."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.order_number
