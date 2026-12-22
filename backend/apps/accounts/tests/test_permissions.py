import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.accounts.permissions import HasSiteRole, filter_to_accessible_sites
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.models import Department
from apps.organizations.tests.factories import make_department, make_site

pytestmark = pytest.mark.django_db

factory = APIRequestFactory()
ME = "Manufacturing Engineer"
ADMIN = "Administrator"


class ListView(APIView):
    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"GET": [ME], "POST": [ME, ADMIN]}

    def get(self, request):
        return Response({"ok": True})

    def post(self, request):
        return Response({"ok": True})


class NoRoleView(APIView):
    """Method not in required_roles: needs only an accessible site."""

    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"POST": [ADMIN]}

    def get(self, request):
        return Response({"ok": True})


class DefaultKeyView(APIView):
    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"*": [ADMIN]}

    def get(self, request):
        return Response({"ok": True})


class CreateHookView(APIView):
    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"POST": [ME, ADMIN]}

    def get_site_for_create(self, request):
        department_id = request.data.get("department")
        if not department_id:
            return None
        department = Department.objects.filter(pk=department_id).first()
        return department.site_id if department else None

    def post(self, request):
        return Response({"ok": True})


class ObjectView(APIView):
    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"GET": [ME]}

    def get(self, request, pk):
        obj = Department.objects.get(pk=pk)
        self.check_object_permissions(request, obj)
        return Response({"ok": True})


class DottedLookupView(ObjectView):
    site_lookup = "site"


class HookObjectView(ObjectView):
    def get_permission_site(self, obj):
        return obj.site


def call(view, user, method="get", path="/", data=None, **kwargs):
    request = getattr(factory, method)(path, data, format="json") if data is not None else getattr(factory, method)(path)
    force_authenticate(request, user=user)
    return view.as_view()(request, **kwargs)


def test_query_site_allowed_with_role():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, ME)
    assert call(ListView, user, path=f"/?site_id={site.id}").status_code == 200


def test_query_site_not_accessible_is_403():
    user, mine, other = make_user(), make_site(), make_site()
    make_user_site_role(user, mine, ME)
    assert call(ListView, user, path=f"/?site_id={other.id}").status_code == 403


def test_role_at_other_site_does_not_count():
    user, s, t = make_user(), make_site(), make_site()
    make_user_site_role(user, s, "Technician")
    make_user_site_role(user, t, ME)
    assert call(ListView, user, path=f"/?site_id={s.id}").status_code == 403
    assert call(ListView, user, path=f"/?site_id={t.id}").status_code == 200


def test_method_without_required_roles_still_needs_accessible_site():
    user, mine, other = make_user(), make_site(), make_site()
    make_user_site_role(user, mine, "Technician")
    assert call(NoRoleView, user, path=f"/?site_id={mine.id}").status_code == 200
    assert call(NoRoleView, user, path=f"/?site_id={other.id}").status_code == 403


def test_default_key_applies_to_unlisted_method():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Technician")
    assert call(DefaultKeyView, user, path=f"/?site_id={site.id}").status_code == 403
    make_user_site_role(user, site, ADMIN)
    assert call(DefaultKeyView, user, path=f"/?site_id={site.id}").status_code == 200


def test_malformed_site_id_is_400():
    user = make_user()
    response = call(ListView, user, path="/?site_id=not-a-uuid")
    assert response.status_code == 400
    assert response.data["error"]["code"] == "validation_error"
    assert "site_id" in response.data["error"]["details"]


def test_list_without_site_id_is_allowed():
    user = make_user()
    assert call(ListView, user).status_code == 200


def test_unsafe_method_requiring_roles_without_site_is_denied():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, ME)
    assert call(ListView, user, method="post", data={}).status_code == 403


def test_create_hook_allowed_and_denied():
    user, mine, other = make_user(), make_site(), make_site()
    make_user_site_role(user, mine, ME)
    own_dept, foreign_dept = make_department(site=mine), make_department(site=other)
    assert call(CreateHookView, user, "post", data={"department": str(own_dept.id)}).status_code == 200
    assert call(CreateHookView, user, "post", data={"department": str(foreign_dept.id)}).status_code == 403


def test_create_hook_wrong_role_at_site_is_403():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Technician")
    dept = make_department(site=site)
    assert call(CreateHookView, user, "post", data={"department": str(dept.id)}).status_code == 403


def test_query_and_hook_sites_must_both_pass():
    user, a, b = make_user(), make_site(), make_site()
    make_user_site_role(user, a, ME)
    make_user_site_role(user, b, ME)
    other = make_site()
    dept_in_other = make_department(site=other)
    path = f"/?site_id={a.id}"
    assert call(CreateHookView, user, "post", path=path, data={"department": str(dept_in_other.id)}).status_code == 403


@pytest.mark.parametrize("view", [ObjectView, DottedLookupView, HookObjectView])
def test_object_resolution_paths(view):
    user, mine, other = make_user(), make_site(), make_site()
    make_user_site_role(user, mine, ME)
    own, foreign = make_department(site=mine), make_department(site=other)
    assert call(view, user, pk=own.pk).status_code == 200
    assert call(view, user, pk=foreign.pk).status_code == 403


def test_object_wrong_role_is_403():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, "Technician")
    assert call(ObjectView, user, pk=make_department(site=site).pk).status_code == 403


def test_object_without_resolvable_site_is_denied():
    user = make_user()
    request = Request(factory.get("/"))
    request.user = user
    assert HasSiteRole().has_object_permission(request, ObjectView(), object()) is False


def test_unauthenticated_returns_false():
    request = Request(factory.get("/"))
    request.user = AnonymousUser()
    assert HasSiteRole().has_permission(request, ListView()) is False
    assert HasSiteRole().has_object_permission(request, ListView(), make_department()) is False


def test_deactivated_site_is_denied_even_with_valid_role():
    user, site = make_user(), make_site()
    make_user_site_role(user, site, ME)
    dept = make_department(site=site)
    assert call(ListView, user, path=f"/?site_id={site.id}").status_code == 200
    site.is_active = False
    site.save()
    assert call(ListView, user, path=f"/?site_id={site.id}").status_code == 403
    assert call(ObjectView, user, pk=dept.pk).status_code == 403
    assert call(CreateHookView, user, "post", data={"department": str(dept.id)}).status_code == 403


def test_filter_to_accessible_sites():
    user, mine, other, inactive = make_user(), make_site(), make_site(), make_site(is_active=False)
    make_user_site_role(user, mine, ME)
    make_user_site_role(user, inactive, ME)
    own = make_department(site=mine)
    make_department(site=other)
    make_department(site=inactive)
    result = filter_to_accessible_sites(Department.objects.all(), user)
    assert list(result) == [own]
