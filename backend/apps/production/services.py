"""Production services: validate invariants, write the change and its AuditLog row in one transaction."""

from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from rest_framework import exceptions, status

from apps.audit_logs.services import record_event

from .models import (
    Product,
    ProductFamily,
    ProcessMetric,
    ProductionLine,
    ProductionOrder,
    UnitDefinition,
    Workstation,
)

PROTECTED_MESSAGE = "This record cannot be deleted because other records depend on it."

LINE_UPDATABLE = ("name", "department", "status")
WORKSTATION_UPDATABLE = ("name", "sequence", "status")


class ProtectedRecordsError(exceptions.APIException):
    """409: deletion blocked by dependent records (Requirement 5.5)."""

    status_code = status.HTTP_409_CONFLICT
    default_code = "protected"
    default_detail = PROTECTED_MESSAGE

    def __str__(self):
        # The exception handler uses str(exc) as the message when the detail is a dict.
        return PROTECTED_MESSAGE


def _json_value(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def _field_value(instance, field):
    """Stored value of a field; foreign keys give the id."""
    model_field = instance._meta.get_field(field)
    return _json_value(getattr(instance, model_field.attname))


def _snapshot(instance, fields):
    return {field: _field_value(instance, field) for field in fields}


def _validate_and_save(instance):
    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        raise exceptions.ValidationError(exc.message_dict if hasattr(exc, "error_dict") else exc.messages)
    try:
        with transaction.atomic():  # savepoint, so a race does not poison the outer transaction
            instance.save()
    except IntegrityError:
        raise exceptions.ValidationError({"non_field_errors": ["The record conflicts with an existing record."]})


def _create(actor, instance, resource_type, fields):
    with transaction.atomic():
        _validate_and_save(instance)
        record_event(
            actor,
            f"{resource_type}.created",
            resource_type,
            str(instance.pk),
            _snapshot(instance, fields),
        )
    return instance


def _update(actor, instance, changes, allowed, resource_type, fields):
    unknown = sorted(set(changes) - set(allowed))
    if unknown:
        raise exceptions.ValidationError({name: ["This field cannot be changed."] for name in unknown})
    with transaction.atomic():
        before = _snapshot(instance, allowed)
        for name, value in changes.items():
            setattr(instance, name, value)
        after = _snapshot(instance, allowed)
        changed = {name: [before[name], after[name]] for name in allowed if before[name] != after[name]}
        if not changed:
            return instance
        _validate_and_save(instance)
        record_event(actor, f"{resource_type}.updated", resource_type, str(instance.pk), {"changed": changed})
    return instance


def _delete(actor, instance, resource_type):
    pk = str(instance.pk)
    name = str(instance)
    try:
        with transaction.atomic():
            instance.delete()
            record_event(actor, f"{resource_type}.deleted", resource_type, pk, {"name": name})
    except ProtectedError as exc:
        blocking = [
            {"resource_type": obj._meta.db_table, "id": str(obj.pk), "name": str(obj)}
            for obj in exc.protected_objects
        ]
        raise ProtectedRecordsError({"blocking_records": blocking})


def create_production_line(actor, *, site, department, name, status=ProductionLine._meta.get_field("status").default):
    line = ProductionLine(site=site, department=department, name=name, status=status)
    return _create(actor, line, "production_line", ("site", "department", "name", "status"))


def update_production_line(actor, line, **changes):
    return _update(actor, line, changes, LINE_UPDATABLE, "production_line", LINE_UPDATABLE)


def create_workstation(
    actor, *, production_line, name, sequence, status=Workstation._meta.get_field("status").default
):
    workstation = Workstation(production_line=production_line, name=name, sequence=sequence, status=status)
    return _create(actor, workstation, "workstation", ("production_line", "name", "sequence", "status"))


def update_workstation(actor, workstation, **changes):
    return _update(actor, workstation, changes, WORKSTATION_UPDATABLE, "workstation", WORKSTATION_UPDATABLE)


def create_product_family(actor, *, organization, name):
    family = ProductFamily(organization=organization, name=name)
    return _create(actor, family, "product_family", ("organization", "name"))


def create_product(
    actor, *, organization, code, name, revision, family=None, status=Product._meta.get_field("status").default
):
    product = Product(organization=organization, family=family, code=code, name=name, revision=revision, status=status)
    return _create(actor, product, "product", ("organization", "family", "code", "name", "revision", "status"))


def create_production_order(actor, *, site, product, production_line, order_number, quantity):
    order = ProductionOrder(
        site=site, product=product, production_line=production_line, order_number=order_number, quantity=quantity
    )
    return _create(
        actor, order, "production_order", ("site", "product", "production_line", "order_number", "quantity")
    )


def delete_production_line(actor, line):
    _delete(actor, line, "production_line")


def delete_workstation(actor, workstation):
    _delete(actor, workstation, "workstation")


def create_unit_definition(actor, *, name, dimension, conversion_factor):
    unit = UnitDefinition(name=name, dimension=dimension, conversion_factor=conversion_factor)
    return _create(actor, unit, "unit_definition", ("name", "dimension", "conversion_factor"))


def create_process_metric(actor, *, workstation, name, unit, lower_spec_limit, upper_spec_limit):
    metric = ProcessMetric(
        workstation=workstation,
        name=name,
        unit=unit,
        lower_spec_limit=lower_spec_limit,
        upper_spec_limit=upper_spec_limit,
    )
    return _create(
        actor,
        metric,
        "process_metric",
        ("workstation", "name", "unit", "lower_spec_limit", "upper_spec_limit"),
    )


def base_value(measured_value, unit):
    """Unit conversion (not a statistic): measured_value * unit.conversion_factor, in Decimal.

    Accepts Decimal, int or str. Float (and bool) is rejected so binary rounding never enters.
    No quantization is applied; the result uses the default Decimal context (28 digits).
    """
    if isinstance(measured_value, (float, bool)) or not isinstance(measured_value, (Decimal, int, str)):
        raise TypeError("measured_value must be Decimal, int or str, not float.")
    return Decimal(measured_value) * Decimal(unit.conversion_factor)
