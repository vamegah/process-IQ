import itertools

from apps.organizations.tests.factories import make_department, make_site
from apps.production.models import ProductionLine, Workstation

_counter = itertools.count(1)


def make_production_line(**overrides):
    params = {"name": f"Line {next(_counter)}"}
    params.update(overrides)
    if "site" not in params:
        params["site"] = params["department"].site if "department" in params else make_site()
    if "department" not in params:
        params["department"] = make_department(site=params["site"])
    return ProductionLine.objects.create(**params)


def make_workstation(**overrides):
    params = {"name": f"Workstation {next(_counter)}"}
    params.update(overrides)
    if "production_line" not in params:
        params["production_line"] = make_production_line()
    if "sequence" not in params:
        params["sequence"] = next(_counter)
    return Workstation.objects.create(**params)
