import uuid

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_organization, make_site
from apps.production.models import Product, ProductFamily, ProductionOrder
from apps.production.tests.factories import (
    make_product,
    make_product_family,
    make_production_line,
    make_production_order,
)

PRODUCTS = "/api/v1/production/products/"
FAMILIES = "/api/v1/production/product-families/"
ORDERS = "/api/v1/production/orders/"


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "t32"}}
    cache.clear()
    yield
    cache.clear()


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def user_at(site, role="Manufacturing Engineer"):
    user = make_user()
    make_user_site_role(user, site, role)
    return user


def product_payload(org, **extra):
    return {"organization": str(org.id), "code": "P-100", "name": "Widget", "revision": "A", **extra}


def order_payload(line, product, **extra):
    return {
        "production_line": str(line.id),
        "product": str(product.id),
        "order_number": "PO-1",
        "quantity": 5,
        **extra,
    }


@pytest.mark.django_db
def test_product_create():
    site = make_site()
    family = make_product_family(organization=site.organization)
    user = user_at(site)
    response = client_for(user).post(PRODUCTS, product_payload(site.organization, family=str(family.id)), format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["organization_id"] == str(site.organization_id)
    assert body["family_id"] == str(family.id)
    assert (body["code"], body["name"], body["revision"], body["status"]) == ("P-100", "Widget", "A", "active")
    assert uuid.UUID(body["id"])
    assert Product.objects.count() == 1
    assert AuditLog.objects.filter(action="product.created", actor=user).count() == 1


@pytest.mark.django_db
def test_product_create_without_family_and_data_owner_allowed():
    site = make_site()
    response = client_for(user_at(site, "Data Owner")).post(PRODUCTS, product_payload(site.organization), format="json")
    assert response.status_code == 201
    assert response.json()["family_id"] is None


@pytest.mark.django_db
def test_duplicate_product_code_revision_is_400_but_new_revision_ok():
    site = make_site()
    make_product(organization=site.organization, code="P-100", revision="A")
    client = client_for(user_at(site))
    assert client.post(PRODUCTS, product_payload(site.organization), format="json").status_code == 400
    assert client.post(PRODUCTS, product_payload(site.organization, revision="B"), format="json").status_code == 201
    assert Product.objects.count() == 2


@pytest.mark.django_db
def test_product_family_from_other_organization_is_400():
    site = make_site()
    foreign = make_product_family()
    response = client_for(user_at(site)).post(
        PRODUCTS, product_payload(site.organization, family=str(foreign.id)), format="json"
    )
    assert response.status_code == 400
    assert "family" in response.json()["error"]["details"]


@pytest.mark.django_db
def test_product_missing_or_malformed_organization_is_400():
    client = client_for(user_at(make_site()))
    r = client.post(PRODUCTS, {"code": "x", "name": "x", "revision": "A"}, format="json")
    assert r.status_code == 400 and "organization" in r.json()["error"]["details"]
    r = client.post(PRODUCTS, {"organization": "nope", "code": "x", "name": "x", "revision": "A"}, format="json")
    assert r.status_code == 400 and "organization" in r.json()["error"]["details"]


@pytest.mark.django_db
@pytest.mark.parametrize("url", [PRODUCTS, FAMILIES])
def test_post_for_inaccessible_or_unknown_organization_is_403(url):
    site = make_site()
    other = make_organization()
    client = client_for(user_at(site))
    payload = {"code": "P", "name": "N", "revision": "A"}
    assert client.post(url, {**payload, "organization": str(other.id)}, format="json").status_code == 403
    assert client.post(url, {**payload, "organization": str(uuid.uuid4())}, format="json").status_code == 403
    assert Product.objects.count() == 0 and ProductFamily.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("url", [PRODUCTS, FAMILIES])
def test_post_with_wrong_role_is_403(url):
    site = make_site()
    response = client_for(user_at(site, "Technician")).post(
        url, {"organization": str(site.organization_id), "code": "P", "name": "N", "revision": "A"}, format="json"
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_role_must_be_at_active_site_of_the_organization():
    org = make_organization()
    site_a, site_b = make_site(organization=org), make_site(organization=org)
    user = user_at(site_a, "Technician")
    make_user_site_role(user, site_b, "Manufacturing Engineer")
    assert client_for(user).post(FAMILIES, {"organization": str(org.id), "name": "F"}, format="json").status_code == 201
    site_b.is_active = False
    site_b.save()
    assert client_for(user).post(FAMILIES, {"organization": str(org.id), "name": "G"}, format="json").status_code == 403


@pytest.mark.django_db
def test_family_create_and_duplicate_name_is_400():
    site = make_site()
    client = client_for(user_at(site))
    payload = {"organization": str(site.organization_id), "name": "Fam"}
    assert client.post(FAMILIES, payload, format="json").status_code == 201
    assert client.post(FAMILIES, payload, format="json").status_code == 400
    assert ProductFamily.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize("url", [PRODUCTS, FAMILIES, ORDERS])
def test_unauthenticated_is_401(url):
    assert APIClient().get(url).status_code == 401
    assert APIClient().post(url, {}, format="json").status_code == 401


@pytest.mark.django_db
def test_product_and_family_lists_scoped_to_accessible_organizations():
    site = make_site()
    make_product(organization=site.organization, code="MINE")
    make_product(organization=make_organization(), code="THEIRS")
    make_product_family(organization=site.organization, name="Mine")
    make_product_family(name="Theirs")
    client = client_for(user_at(site, "Technician"))
    assert [p["code"] for p in client.get(PRODUCTS).json()["results"]] == ["MINE"]
    assert [f["name"] for f in client.get(FAMILIES).json()["results"]] == ["Mine"]


@pytest.mark.django_db
def test_product_list_filter_sort_and_pagination_shape():
    site = make_site()
    make_product(organization=site.organization, code="B", status="inactive")
    make_product(organization=site.organization, code="A")
    client = client_for(user_at(site, "Technician"))
    body = client.get(PRODUCTS, {"ordering": "-code"}).json()
    assert set(body) >= {"count", "next", "previous", "results"}
    assert [p["code"] for p in body["results"]] == ["B", "A"]
    assert [p["code"] for p in client.get(PRODUCTS, {"status": "inactive"}).json()["results"]] == ["B"]


@pytest.mark.django_db
def test_order_create_site_from_line():
    site = make_site()
    line = make_production_line(site=site)
    product = make_product(organization=site.organization)
    user = user_at(site, "Production Supervisor")
    response = client_for(user).post(ORDERS, order_payload(line, product), format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["site_id"] == str(site.id)
    assert body["production_line_id"] == str(line.id)
    assert body["product_id"] == str(product.id)
    assert body["quantity"] == 5
    assert AuditLog.objects.filter(action="production_order.created", actor=user).count() == 1


@pytest.mark.django_db
def test_order_validation_errors_are_400():
    site = make_site()
    line = make_production_line(site=site)
    product = make_product(organization=site.organization)
    client = client_for(user_at(site))
    r = client.post(ORDERS, {**order_payload(line, product), "production_line": str(uuid.uuid4())}, format="json")
    assert r.status_code == 400 and "production_line" in r.json()["error"]["details"]
    r = client.post(ORDERS, {"product": str(product.id), "order_number": "X", "quantity": 1}, format="json")
    assert r.status_code == 400 and "production_line" in r.json()["error"]["details"]
    r = client.post(ORDERS, {**order_payload(line, product), "product": str(uuid.uuid4())}, format="json")
    assert r.status_code == 400 and "product" in r.json()["error"]["details"]
    r = client.post(ORDERS, order_payload(line, product, quantity=0), format="json")
    assert r.status_code == 400 and "quantity" in r.json()["error"]["details"]
    foreign = make_product()
    r = client.post(ORDERS, order_payload(line, foreign), format="json")
    assert r.status_code == 400 and "product" in r.json()["error"]["details"]
    assert ProductionOrder.objects.count() == 0


@pytest.mark.django_db
def test_order_duplicate_number_at_site_is_400():
    site = make_site()
    line = make_production_line(site=site)
    product = make_product(organization=site.organization)
    make_production_order(site=site, production_line=line, product=product, order_number="PO-1")
    r = client_for(user_at(site)).post(ORDERS, order_payload(line, product), format="json")
    assert r.status_code == 400
    assert ProductionOrder.objects.count() == 1


@pytest.mark.django_db
def test_order_inaccessible_line_is_403_and_wrong_role_is_403():
    mine, other = make_site(), make_site()
    other_line = make_production_line(site=other)
    product = make_product(organization=other.organization)
    client = client_for(user_at(mine))
    assert client.post(ORDERS, order_payload(other_line, product), format="json").status_code == 403
    line = make_production_line(site=mine)
    mine_product = make_product(organization=mine.organization)
    assert client_for(user_at(mine, "Technician")).post(
        ORDERS, order_payload(line, mine_product), format="json"
    ).status_code == 403
    assert ProductionOrder.objects.count() == 0


@pytest.mark.django_db
def test_order_list_scoped():
    mine, other = make_site(), make_site()
    make_production_order(site=mine, order_number="MINE")
    make_production_order(site=other, order_number="THEIRS")
    client = client_for(user_at(mine, "Technician"))
    body = client.get(ORDERS).json()
    assert [o["order_number"] for o in body["results"]] == ["MINE"]
    assert body["count"] == 1
    assert client.get(ORDERS, {"site_id": str(other.id)}).status_code == 403
    assert client.get(ORDERS, {"site_id": str(mine.id)}).json()["count"] == 1


@pytest.mark.django_db
def test_order_list_filter_sort_and_pagination():
    site = make_site()
    line_a, line_b = make_production_line(site=site), make_production_line(site=site)
    make_production_order(site=site, production_line=line_a, order_number="A", quantity=30)
    make_production_order(site=site, production_line=line_b, order_number="B", quantity=10)
    make_production_order(site=site, production_line=line_b, order_number="C", quantity=20)
    client = client_for(user_at(site, "Technician"))
    nums = lambda params: [o["order_number"] for o in client.get(ORDERS, params).json()["results"]]  # noqa: E731
    assert nums({"production_line": str(line_b.id), "ordering": "quantity"}) == ["B", "C"]
    assert nums({"ordering": "-order_number"}) == ["C", "B", "A"]
    assert nums({}) == ["A", "B", "C"]
    body = client.get(ORDERS).json()
    assert set(body) >= {"count", "next", "previous", "results"}


@pytest.mark.django_db
def test_idempotent_product_replay_creates_one_row():
    site = make_site()
    client = client_for(user_at(site))
    headers = {"HTTP_IDEMPOTENCY_KEY": "prod-1"}
    first = client.post(PRODUCTS, product_payload(site.organization), format="json", **headers)
    second = client.post(PRODUCTS, product_payload(site.organization, code="OTHER"), format="json", **headers)
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()
    assert Product.objects.count() == 1


@pytest.mark.django_db
def test_idempotent_product_replay_checks_original_organization():
    site = make_site()
    other = make_organization()
    user = user_at(site)
    client = client_for(user)
    headers = {"HTTP_IDEMPOTENCY_KEY": "prod-2"}
    first = client.post(FAMILIES, {"organization": str(site.organization_id), "name": "F"}, format="json", **headers)
    # Body names an inaccessible organization, but the replay is authorized against the original.
    second = client.post(FAMILIES, {"organization": str(other.id), "name": "G"}, format="json", **headers)
    assert first.status_code == second.status_code == 201 and second.json() == first.json()
    assert ProductFamily.objects.count() == 1
    user.site_roles.all().delete()
    third = client.post(FAMILIES, {"organization": str(site.organization_id), "name": "F"}, format="json", **headers)
    assert third.status_code == 403


@pytest.mark.django_db
def test_idempotent_order_replay_checks_original_site():
    site, other = make_site(), make_site()
    line = make_production_line(site=site)
    other_line = make_production_line(site=other)
    product = make_product(organization=site.organization)
    user = user_at(site)
    client = client_for(user)
    headers = {"HTTP_IDEMPOTENCY_KEY": "ord-1"}
    first = client.post(ORDERS, order_payload(line, product), format="json", **headers)
    second = client.post(ORDERS, order_payload(other_line, product, order_number="PO-2"), format="json", **headers)
    missing = client.post(ORDERS, {"order_number": "x"}, format="json", **headers)
    assert first.status_code == second.status_code == missing.status_code == 201
    assert second.json() == first.json() == missing.json()
    assert ProductionOrder.objects.count() == 1
    user.site_roles.all().delete()
    assert client.post(ORDERS, order_payload(line, product), format="json", **headers).status_code == 403


@pytest.mark.django_db
def test_schema_lists_catalog_paths(client):
    paths = client.get("/api/schema/?format=json").json()["paths"]
    for path in ("/api/v1/production/products/", "/api/v1/production/product-families/", "/api/v1/production/orders/"):
        assert set(paths[path]) >= {"get", "post"}
