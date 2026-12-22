import itertools

from apps.organizations.models import Department, Organization, Site

_counter = itertools.count(1)


def make_organization(**overrides):
    params = {"name": f"Organization {next(_counter)}"}
    params.update(overrides)
    return Organization.objects.create(**params)


def make_site(**overrides):
    params = {"name": f"Site {next(_counter)}", "location": "Test location", "timezone": "UTC"}
    params.update(overrides)
    if "organization" not in params:
        params["organization"] = make_organization()
    return Site.objects.create(**params)


def make_department(**overrides):
    params = {"name": f"Department {next(_counter)}"}
    params.update(overrides)
    if "site" not in params:
        params["site"] = make_site()
    return Department.objects.create(**params)
