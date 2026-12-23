import pytest
from rest_framework import exceptions

from apps.accounts.tests.factories import make_user
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_organization
from apps.production import services
from apps.production.models import Product, ProductFamily, ProductionOrder
from apps.production.tests.factories import (
    make_product,
    make_product_family,
    make_production_line,
    make_production_order,
)

pytestmark = pytest.mark.django_db


def test_create_product_family_writes_audit_row():
    actor = make_user()
    org = make_organization()
    family = services.create_product_family(actor, organization=org, name="Sensors")
    row = AuditLog.objects.get(resource_type="product_family", resource_id=str(family.pk))
    assert row.action == "product_family.created" and row.actor == actor
    assert AuditLog.objects.count() == 1


def test_duplicate_family_name_in_org_rejected_other_org_allowed():
    actor = make_user()
    org = make_organization()
    services.create_product_family(actor, organization=org, name="Sensors")
    with pytest.raises(exceptions.ValidationError):
        services.create_product_family(actor, organization=org, name="Sensors")
    services.create_product_family(actor, organization=make_organization(), name="Sensors")
    assert ProductFamily.objects.count() == 2
    assert AuditLog.objects.count() == 2


def test_create_product_writes_audit_row():
    actor = make_user()
    org = make_organization()
    family = make_product_family(organization=org)
    product = services.create_product(actor, organization=org, family=family, code="X1", name="X", revision="A")
    row = AuditLog.objects.get(resource_type="product", resource_id=str(product.pk))
    assert row.action == "product.created"
    assert row.metadata["family"] == str(family.pk)


def test_product_unique_per_org_code_revision():
    actor = make_user()
    org = make_organization()
    services.create_product(actor, organization=org, code="X1", name="X", revision="A")
    with pytest.raises(exceptions.ValidationError):
        services.create_product(actor, organization=org, code="X1", name="Other", revision="A")
    services.create_product(actor, organization=org, code="X1", name="X", revision="B")
    services.create_product(actor, organization=make_organization(), code="X1", name="X", revision="A")
    assert Product.objects.count() == 3
    assert AuditLog.objects.count() == 3


def test_product_family_from_other_org_rejected():
    actor = make_user()
    family = make_product_family()
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_product(actor, organization=make_organization(), family=family, code="X", name="X", revision="A")
    assert "family" in info.value.detail
    assert not Product.objects.exists()
    assert not AuditLog.objects.exists()


def test_create_production_order_writes_audit_row():
    actor = make_user()
    line = make_production_line()
    product = make_product(organization=line.site.organization)
    order = services.create_production_order(
        actor, site=line.site, product=product, production_line=line, order_number="PO-1", quantity=5
    )
    row = AuditLog.objects.get(resource_type="production_order", resource_id=str(order.pk))
    assert row.action == "production_order.created"
    assert row.metadata["quantity"] == 5


def test_order_number_unique_per_site():
    actor = make_user()
    line = make_production_line()
    product = make_product(organization=line.site.organization)
    kwargs = dict(site=line.site, product=product, production_line=line, quantity=1)
    services.create_production_order(actor, order_number="PO-1", **kwargs)
    with pytest.raises(exceptions.ValidationError):
        services.create_production_order(actor, order_number="PO-1", **kwargs)
    assert ProductionOrder.objects.count() == 1
    assert AuditLog.objects.count() == 1


@pytest.mark.parametrize("quantity", [0, -1])
def test_non_positive_quantity_rejected(quantity):
    actor = make_user()
    line = make_production_line()
    product = make_product(organization=line.site.organization)
    with pytest.raises(exceptions.ValidationError):
        services.create_production_order(
            actor, site=line.site, product=product, production_line=line, order_number="PO-1", quantity=quantity
        )
    assert not ProductionOrder.objects.exists()
    assert not AuditLog.objects.exists()


def test_order_line_from_other_site_rejected():
    actor = make_user()
    line = make_production_line()
    other_line = make_production_line()
    product = make_product(organization=line.site.organization)
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_production_order(
            actor, site=line.site, product=product, production_line=other_line, order_number="PO-1", quantity=1
        )
    assert "production_line" in info.value.detail
    assert not ProductionOrder.objects.exists()
    assert not AuditLog.objects.exists()


def test_order_product_from_other_organization_rejected():
    actor = make_user()
    line = make_production_line()
    foreign_product = make_product(organization=make_organization())
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_production_order(
            actor, site=line.site, product=foreign_product, production_line=line, order_number="PO-1", quantity=1
        )
    assert "product" in info.value.detail
    assert not ProductionOrder.objects.exists()
    assert not AuditLog.objects.exists()


def test_order_product_same_organization_accepted():
    actor = make_user()
    order = make_production_order()
    assert order.product.organization_id == order.site.organization_id
    line = make_production_line(site=order.site)
    product = make_product(organization=order.site.organization)
    services.create_production_order(
        actor, site=order.site, product=product, production_line=line, order_number="PO-NEW", quantity=2
    )
    assert ProductionOrder.objects.count() == 2


def test_product_with_orders_cannot_be_deleted():
    from django.db.models import ProtectedError

    order = make_production_order()
    with pytest.raises(ProtectedError):
        order.product.delete()
