import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from apps.accounts.models import Role
from apps.accounts.scoping import accessible_site_ids, has_role_at_site, roles_at_site
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_site

pytestmark = pytest.mark.django_db


def test_triple_is_unique():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Administrator")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_user_site_role(user, site, "Administrator")


def test_multiple_roles_and_sites():
    user, s1, s2 = make_user(), make_site(), make_site()
    make_user_site_role(user, s1, "Administrator")
    make_user_site_role(user, s1, "Quality Engineer")
    make_user_site_role(user, s2, "Technician")
    assert roles_at_site(user, s1) == {"Administrator", "Quality Engineer"}
    assert roles_at_site(user, s2) == {"Technician"}


def test_accessible_site_ids_exact():
    user, s1, s2, _other = make_user(), make_site(), make_site(), make_site()
    make_user_site_role(user, s1, "Technician")
    make_user_site_role(user, s1, "Administrator")
    make_user_site_role(user, s2, "Technician")
    assert accessible_site_ids(user) == {s1.id, s2.id}


def test_no_roles_inactive_and_anonymous_are_empty():
    site = make_site()
    assert accessible_site_ids(make_user()) == set()
    inactive = make_user(is_active=False)
    make_user_site_role(inactive, site, "Administrator")
    assert accessible_site_ids(inactive) == set()
    assert roles_at_site(inactive, site) == set()
    assert accessible_site_ids(AnonymousUser()) == set()
    assert roles_at_site(AnonymousUser(), site) == set()


def test_roles_at_site_accepts_instance_or_id():
    user, site, other = make_user(), make_site(), make_site()
    make_user_site_role(user, site, "Technician")
    make_user_site_role(user, other, "Administrator")
    assert roles_at_site(user, site) == {"Technician"}
    assert roles_at_site(user, site.id) == {"Technician"}


def test_has_role_at_site():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Technician")
    assert has_role_at_site(user, site, ["Technician", "Administrator"])
    assert not has_role_at_site(user, site, ["Administrator"])


def test_deactivated_site_is_excluded_and_restored_on_reactivation():
    user, active, inactive = make_user(), make_site(), make_site(is_active=False)
    make_user_site_role(user, active, "Technician")
    make_user_site_role(user, inactive, "Administrator")
    assert accessible_site_ids(user) == {active.id}
    assert roles_at_site(user, inactive) == set()
    assert not has_role_at_site(user, inactive, ["Administrator"])
    inactive.is_active = True
    inactive.save()
    assert accessible_site_ids(user) == {active.id, inactive.id}
    assert roles_at_site(user, inactive) == {"Administrator"}


def test_protect_on_delete_role_and_site():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Technician")
    with pytest.raises(ProtectedError):
        Role.objects.get(name="Technician").delete()
    with pytest.raises(ProtectedError):
        site.delete()
