import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_site

pytestmark = pytest.mark.django_db

URL = "/api/v1/sites/"


def _client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_site_scoping_list():
    a, b, c = make_site(name="A"), make_site(name="B"), make_site(name="C")
    user = make_user()
    make_user_site_role(user, a, "Technician")
    make_user_site_role(user, b, "Administrator")
    response = _client(user).get(URL)
    assert response.status_code == 200
    assert [row["id"] for row in response.json()["results"]] == [str(a.id), str(b.id)]
    assert str(c.id) not in {row["id"] for row in response.json()["results"]}


def test_deactivated_site_excluded():
    active, inactive = make_site(name="Active"), make_site(name="Inactive", is_active=False)
    user = make_user()
    make_user_site_role(user, active, "Technician")
    make_user_site_role(user, inactive, "Technician")
    ids = [row["id"] for row in _client(user).get(URL).json()["results"]]
    assert ids == [str(active.id)]


def test_user_without_roles_gets_empty_list():
    make_site()
    response = _client(make_user()).get(URL)
    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["results"] == []


def test_unauthenticated_401():
    assert APIClient().get(URL).status_code == 401


def test_paginated_shape_and_fields():
    site = make_site(name="Shape")
    user = make_user()
    make_user_site_role(user, site, "Technician")
    body = _client(user).get(URL).json()
    assert {"count", "next", "previous", "results"} <= set(body)
    row = body["results"][0]
    assert row["name"] == "Shape"
    assert row["organization_id"] == str(site.organization_id)
    assert row["organization_name"] == site.organization.name
    assert {"location", "timezone"} <= set(row)


def test_two_roles_at_one_site_listed_once():
    site = make_site()
    user = make_user()
    make_user_site_role(user, site, "Technician")
    make_user_site_role(user, site, "Quality Engineer")
    body = _client(user).get(URL).json()
    assert body["count"] == 1
