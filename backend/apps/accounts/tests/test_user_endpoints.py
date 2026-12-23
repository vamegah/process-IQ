"""User and role endpoints (Requirements 2.1-2.4, 1.7, 3.6)."""

import uuid

import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_organization, make_site

pytestmark = pytest.mark.django_db

ME = "/api/v1/users/me/"
USERS = "/api/v1/users/"
ROLES = "/api/v1/roles/"


def _client(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def _emails(response):
    return {u["email"] for u in response.json()["results"]}


def test_me_returns_fields_and_only_active_site_assignments():
    org = make_organization()
    active = make_site(organization=org)
    inactive = make_site(organization=org, is_active=False)
    user = make_user()
    make_user_site_role(user, active, "Technician")
    make_user_site_role(user, inactive, "Administrator")
    response = _client(user).get(ME)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(user.id)
    assert body["email"] == user.email
    assert body["full_name"] == user.full_name
    assert body["site_roles"] == [{"site_id": str(active.id), "site_name": active.name, "role": "Technician"}]
    assert "password" not in body


def test_me_unauthenticated_401():
    for url in (ME, USERS, ROLES):
        response = APIClient().get(url)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "not_authenticated"


def test_roles_returns_twelve_names():
    response = _client(make_user()).get(ROLES)
    assert response.status_code == 200
    names = [r["name"] for r in response.json()["results"]]
    assert len(names) == 12
    assert names == sorted(names)


def test_users_admin_sees_only_own_admin_site_users():
    a, b = make_site(), make_site()
    admin = make_user()
    make_user_site_role(admin, a, "Administrator")
    at_a, only_b = make_user(), make_user()
    make_user_site_role(at_a, a, "Technician")
    make_user_site_role(only_b, b, "Technician")
    response = _client(admin).get(USERS)
    assert response.status_code == 200
    assert _emails(response) == {admin.email, at_a.email}
    assert set(response.json()["results"][0]) == {"id", "email", "full_name", "is_active"}


def test_users_admin_at_two_sites_gets_union_without_duplicates():
    a, b = make_site(), make_site()
    admin = make_user()
    make_user_site_role(admin, a, "Administrator")
    make_user_site_role(admin, b, "Administrator")
    shared, only_b = make_user(), make_user()
    make_user_site_role(shared, a, "Technician")
    make_user_site_role(shared, b, "Data Owner")
    make_user_site_role(only_b, b, "Technician")
    response = _client(admin).get(USERS)
    results = response.json()["results"]
    assert len(results) == 3
    assert _emails(response) == {admin.email, shared.email, only_b.email}


def test_users_non_admin_403():
    site = make_site()
    user = make_user()
    make_user_site_role(user, site, "Manufacturing Engineer")
    response = _client(user).get(USERS)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


def test_users_admin_only_at_deactivated_site_403():
    site = make_site(is_active=False)
    admin = make_user()
    make_user_site_role(admin, site, "Administrator")
    assert _client(admin).get(USERS).status_code == 403


def test_users_assignments_at_deactivated_sites_excluded():
    active, inactive = make_site(), make_site(is_active=False)
    admin = make_user()
    make_user_site_role(admin, active, "Administrator")
    make_user_site_role(admin, inactive, "Administrator")
    hidden = make_user()
    make_user_site_role(hidden, inactive, "Technician")
    assert _emails(_client(admin).get(USERS)) == {admin.email}


def test_users_site_id_filter():
    a, b = make_site(), make_site()
    admin = make_user()
    make_user_site_role(admin, a, "Administrator")
    make_user_site_role(admin, b, "Administrator")
    at_b = make_user()
    make_user_site_role(at_b, b, "Technician")
    response = _client(admin).get(USERS, {"site_id": str(b.id)})
    assert _emails(response) == {admin.email, at_b.email}


def test_users_site_id_outside_admin_sites_403():
    a, other = make_site(), make_site()
    admin = make_user()
    make_user_site_role(admin, a, "Administrator")
    for site_id in (other.id, uuid.uuid4()):
        response = _client(admin).get(USERS, {"site_id": str(site_id)})
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "permission_denied"


def test_users_malformed_site_id_400():
    site = make_site()
    admin = make_user()
    make_user_site_role(admin, site, "Administrator")
    response = _client(admin).get(USERS, {"site_id": "nope"})
    assert response.status_code == 400
    assert "site_id" in response.json()["error"]["details"]


def test_users_is_active_filter():
    site = make_site()
    admin = make_user()
    make_user_site_role(admin, site, "Administrator")
    off = make_user(is_active=False)
    make_user_site_role(off, site, "Technician")
    assert _emails(_client(admin).get(USERS, {"is_active": "false"})) == {off.email}


def test_users_response_has_no_password():
    site = make_site()
    admin = make_user()
    make_user_site_role(admin, site, "Administrator")
    response = _client(admin).get(USERS)
    assert "password" not in response.content.decode()
