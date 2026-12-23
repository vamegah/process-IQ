from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import exceptions

from apps.accounts.tests.factories import make_user
from apps.audit_logs.models import AuditLog
from apps.production import services
from apps.production.models import ProcessMetric, UnitDefinition, UnitDefinitionImmutableError
from apps.production.tests.factories import make_unit_definition, make_workstation

pytestmark = pytest.mark.django_db


def test_unit_definition_fields():
    actor = make_user()
    unit = services.create_unit_definition(
        actor, name="mm", dimension="length", conversion_factor=Decimal("0.001")
    )
    unit.refresh_from_db()
    assert (unit.name, unit.dimension) == ("mm", "length")
    assert unit.conversion_factor == Decimal("0.001") and isinstance(unit.conversion_factor, Decimal)
    row = AuditLog.objects.get(resource_type="unit_definition", resource_id=str(unit.pk))
    assert row.action == "unit_definition.created" and row.actor == actor
    assert row.metadata["name"] == "mm"


def test_process_metric_fields():
    actor = make_user()
    workstation = make_workstation()
    unit = make_unit_definition(name="mm", dimension="length", conversion_factor=Decimal("0.001"))
    metric = services.create_process_metric(
        actor,
        workstation=workstation,
        name="Width",
        unit=unit,
        lower_spec_limit=Decimal("9.5"),
        upper_spec_limit=Decimal("10.5"),
    )
    metric.refresh_from_db()
    assert (metric.workstation, metric.name, metric.unit) == (workstation, "Width", unit)
    assert (metric.lower_spec_limit, metric.upper_spec_limit) == (Decimal("9.5"), Decimal("10.5"))
    assert metric.site == workstation.site
    row = AuditLog.objects.get(resource_type="process_metric", resource_id=str(metric.pk))
    assert row.action == "process_metric.created" and row.actor == actor


@pytest.mark.parametrize("factor", [Decimal("0"), Decimal("-1")])
def test_unit_factor_not_positive_rejected(factor):
    with pytest.raises(exceptions.ValidationError):
        services.create_unit_definition(make_user(), name="bad", dimension="d", conversion_factor=factor)
    with pytest.raises(ValidationError):
        UnitDefinition(name="bad", dimension="d", conversion_factor=factor).clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        UnitDefinition.objects.create(name="bad", dimension="d", conversion_factor=factor)
    assert not UnitDefinition.objects.exists() and not AuditLog.objects.exists()


def test_duplicate_unit_name_rejected():
    actor = make_user()
    services.create_unit_definition(actor, name="mm", dimension="length", conversion_factor=Decimal("0.001"))
    with pytest.raises(exceptions.ValidationError):
        services.create_unit_definition(actor, name="mm", dimension="length", conversion_factor=Decimal("1"))
    assert UnitDefinition.objects.count() == 1 and AuditLog.objects.count() == 1


def test_unit_definition_update_and_delete_rejected():
    unit = make_unit_definition(conversion_factor=Decimal("2"))
    unit.conversion_factor = Decimal("3")
    with pytest.raises(UnitDefinitionImmutableError):
        unit.save()
    with pytest.raises(UnitDefinitionImmutableError):
        unit.delete()
    with pytest.raises(UnitDefinitionImmutableError):
        UnitDefinition.objects.filter(pk=unit.pk).update(dimension="x")
    with pytest.raises(UnitDefinitionImmutableError):
        UnitDefinition.objects.filter(pk=unit.pk).delete()
    with pytest.raises(UnitDefinitionImmutableError):
        UnitDefinition.objects.bulk_update([unit], ["dimension"])
    assert UnitDefinition.objects.get(pk=unit.pk).conversion_factor == Decimal("2")


def test_duplicate_metric_name_per_workstation_rejected_other_workstation_allowed():
    actor = make_user()
    workstation = make_workstation()
    unit = make_unit_definition()
    kwargs = {"unit": unit, "lower_spec_limit": Decimal("1"), "upper_spec_limit": Decimal("2")}
    services.create_process_metric(actor, workstation=workstation, name="Width", **kwargs)
    with pytest.raises(exceptions.ValidationError):
        services.create_process_metric(actor, workstation=workstation, name="Width", **kwargs)
    services.create_process_metric(actor, workstation=make_workstation(), name="Width", **kwargs)
    assert ProcessMetric.objects.count() == 2


@pytest.mark.parametrize("lower, upper", [("5", "5"), ("6", "5"), ("0", "-0.000001")])
def test_metric_lower_not_below_upper_rejected(lower, upper):
    workstation, unit = make_workstation(), make_unit_definition()
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_process_metric(
            make_user(),
            workstation=workstation,
            name="M",
            unit=unit,
            lower_spec_limit=Decimal(lower),
            upper_spec_limit=Decimal(upper),
        )
    assert "lower_spec_limit" in info.value.detail
    with pytest.raises(IntegrityError), transaction.atomic():
        ProcessMetric.objects.create(
            workstation=workstation,
            name="M",
            unit=unit,
            lower_spec_limit=Decimal(lower),
            upper_spec_limit=Decimal(upper),
        )
    assert not ProcessMetric.objects.exists() and not AuditLog.objects.exists()


def test_metric_limits_required():
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_process_metric(
            make_user(),
            workstation=make_workstation(),
            name="M",
            unit=make_unit_definition(),
            lower_spec_limit=None,
            upper_spec_limit=None,
        )
    assert {"lower_spec_limit", "upper_spec_limit"} <= set(info.value.detail)


def test_base_value_known_answers():
    mm = make_unit_definition(conversion_factor=Decimal("0.001"))
    assert services.base_value("2500", mm) == Decimal("2.500")
    assert services.base_value(2500, mm) == Decimal("2.5")
    assert services.base_value(Decimal("0.1"), make_unit_definition(conversion_factor=Decimal("3"))) == Decimal("0.3")
    assert services.base_value(Decimal("7.25"), make_unit_definition(conversion_factor=Decimal("1"))) == Decimal("7.25")


def test_base_value_edge_cases():
    unit = make_unit_definition(conversion_factor=Decimal("0.001"))
    assert services.base_value(0, unit) == 0
    assert services.base_value("-2500", unit) == Decimal("-2.5")
    assert services.base_value("1E+15", unit) == Decimal("1E+12")
    assert services.base_value("0.000000000001", unit) == Decimal("1E-15")
    assert isinstance(services.base_value(1, unit), Decimal)


@pytest.mark.parametrize("bad", [2.5, True, None, [1]])
def test_base_value_rejects_non_exact_input(bad):
    with pytest.raises(TypeError):
        services.base_value(bad, make_unit_definition())


def test_base_value_reproducible():
    unit = make_unit_definition(conversion_factor=Decimal("0.3048"))
    results = [services.base_value("123.456", unit) for _ in range(5)]
    assert all(r == Decimal("37.6293888") for r in results)  # 123.456 * 0.3048, hand-calculated
    assert len({str(r) for r in results}) == 1
