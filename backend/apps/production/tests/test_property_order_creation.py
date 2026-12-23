"""Property 2 of spec 01-manufacturing-data: Production_Order creation requires valid references.

Validates: Requirements 1.3

Design property: an order is created exactly when the Product exists, the ProductionLine is at an
Accessible_Site and the quantity is positive. After task 3.1 the actual contract has one additional
precondition, which this test also models: the Product's Organization must equal the Organization of
the line's Site.

The caller holds an order-creating role ("Production Supervisor") at accessible Sites. "Accessible"
means a role at an active Site (ADR-009); a Site with no role assigned, a Site where the caller
only holds a role that cannot create orders, and a deactivated Site are all inaccessible/forbidden.

Precedence implemented by the view (resolved before the body is validated):
  1. missing, malformed or unknown production_line -> 400
  2. existing line whose Site the caller cannot write to -> 403 (even if the product or quantity is
     also invalid)
  3. otherwise body validation: malformed/unknown product, quantity < 1, cross-Organization
     product -> 400
A rejected request creates no ProductionOrder and no AuditLog row.
"""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_organization, make_site
from apps.production.models import ProductionOrder
from apps.production.tests.factories import make_product, make_production_line

pytestmark = pytest.mark.django_db

ORDERS = "/api/v1/production/orders/"
MAX_QUANTITY = 2_000_000_000  # below the 32-bit positive integer column limit


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p2-3-4"}}
    cache.clear()
    yield
    cache.clear()


PRODUCT_CHOICES = ["same_org", "other_org", "nonexistent", "malformed"]
LINE_CHOICES = ["accessible", "wrong_role", "no_role", "deactivated", "nonexistent", "malformed"]

QUANTITY = st.one_of(
    st.integers(-MAX_QUANTITY, 0),
    st.integers(1, 1000),
    st.integers(1, MAX_QUANTITY),
    st.sampled_from([0, -1, 1, MAX_QUANTITY]),
)


def _counts():
    return ProductionOrder.objects.count(), AuditLog.objects.count()


# Feature: 01-manufacturing-data, Property 2: Production_Order creation requires valid references
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    product_choice=st.sampled_from(PRODUCT_CHOICES),
    line_choice=st.sampled_from(LINE_CHOICES),
    quantity=QUANTITY,
)
def test_order_created_exactly_when_references_valid(product_choice, line_choice, quantity):
    try:
        with transaction.atomic():
            org_a = make_organization(name=f"org-{uuid.uuid4().hex}")
            org_b = make_organization(name=f"org-{uuid.uuid4().hex}")
            user = make_user()

            def site(org, active=True):
                return make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=active)

            ok_site = site(org_a)
            make_user_site_role(user, ok_site, "Production Supervisor")
            wrong_role_site = site(org_a)
            make_user_site_role(user, wrong_role_site, "Technician")
            no_role_site = site(org_a)
            dead_site = site(org_a, active=False)
            make_user_site_role(user, dead_site, "Production Supervisor")

            lines = {
                "accessible": make_production_line(site=ok_site),
                "wrong_role": make_production_line(site=wrong_role_site),
                "no_role": make_production_line(site=no_role_site),
                "deactivated": make_production_line(site=dead_site),
            }
            products = {"same_org": make_product(organization=org_a), "other_org": make_product(organization=org_b)}

            line_id = {
                "nonexistent": str(uuid.uuid4()),
                "malformed": "not-a-uuid",
            }.get(line_choice) or str(lines[line_choice].id)
            product_id = {
                "nonexistent": str(uuid.uuid4()),
                "malformed": "not-a-uuid",
            }.get(product_choice) or str(products[product_choice].id)
            order_number = f"PO-{uuid.uuid4().hex}"

            line_ok = line_choice == "accessible"
            product_ok = product_choice == "same_org"  # other_org exists but is cross-Organization
            quantity_ok = quantity > 0
            expect_created = line_ok and product_ok and quantity_ok
            if line_choice in ("nonexistent", "malformed"):
                expected_status = 400
            elif not line_ok:
                expected_status = 403
            else:
                expected_status = 201 if expect_created else 400
            event(f"line={line_choice}")
            event(f"created={expect_created}")

            client = APIClient()
            client.force_authenticate(user)
            before = _counts()
            body = {
                "product": product_id,
                "production_line": line_id,
                "order_number": order_number,
                "quantity": quantity,
            }
            resp = client.post(ORDERS, body, format="json", HTTP_IDEMPOTENCY_KEY=uuid.uuid4().hex)
            assert resp.status_code == expected_status, (body, resp.status_code, resp.content)

            if expect_created:
                data = resp.json()
                line = lines["accessible"]
                assert data["product_id"] == product_id
                assert data["production_line_id"] == line_id
                assert data["site_id"] == str(ok_site.id)
                assert data["quantity"] == quantity
                assert data["order_number"] == order_number
                stored = ProductionOrder.objects.get(id=data["id"])
                assert (stored.product_id, stored.production_line_id, stored.site_id) == (
                    products["same_org"].id,
                    line.id,
                    ok_site.id,
                )
                assert (stored.quantity, stored.order_number) == (quantity, order_number)
                assert ProductionOrder.objects.count() == before[0] + 1
                assert AuditLog.objects.filter(resource_type="production_order", resource_id=data["id"]).count() == 1
            else:
                assert _counts() == before
                assert not ProductionOrder.objects.filter(order_number=order_number).exists()
                if expected_status == 400:
                    assert {"code", "message", "details"} <= set(resp.json()["error"])
            raise _Rollback
    except _Rollback:
        pass
