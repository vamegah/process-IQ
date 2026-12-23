import itertools

from apps.organizations.tests.factories import make_department, make_organization, make_site
from decimal import Decimal

from apps.production.models import (
    ProcessMetric,
    Product,
    ProductFamily,
    ProductionLine,
    ProductionOrder,
    UnitDefinition,
    Workstation,
)

_counter = itertools.count(1)


def make_production_line(**overrides):
    params = {"name": f"Line {next(_counter)}"}
    params.update(overrides)
    if "site" not in params:
        params["site"] = params["department"].site if "department" in params else make_site()
    if "department" not in params:
        params["department"] = make_department(site=params["site"])
    return ProductionLine.objects.create(**params)


def make_product_family(**overrides):
    params = {"name": f"Family {next(_counter)}"}
    params.update(overrides)
    if "organization" not in params:
        params["organization"] = make_organization()
    return ProductFamily.objects.create(**params)


def make_product(**overrides):
    n = next(_counter)
    params = {"code": f"P{n}", "name": f"Product {n}", "revision": "A"}
    params.update(overrides)
    if "organization" not in params:
        params["organization"] = params["family"].organization if "family" in params else make_organization()
    return Product.objects.create(**params)


def make_production_order(**overrides):
    params = {"order_number": f"PO-{next(_counter)}", "quantity": 10}
    params.update(overrides)
    if "production_line" not in params:
        params["production_line"] = make_production_line(**({"site": params["site"]} if "site" in params else {}))
    if "site" not in params:
        params["site"] = params["production_line"].site
    if "product" not in params:
        params["product"] = make_product(organization=params["site"].organization)
    return ProductionOrder.objects.create(**params)


def make_workstation(**overrides):
    params = {"name": f"Workstation {next(_counter)}"}
    params.update(overrides)
    if "production_line" not in params:
        params["production_line"] = make_production_line()
    if "sequence" not in params:
        params["sequence"] = next(_counter)
    return Workstation.objects.create(**params)

def make_unit_definition(**overrides):
    n = next(_counter)
    params = {"name": f"unit{n}", "dimension": f"dim{n}", "conversion_factor": Decimal("1")}
    params.update(overrides)
    return UnitDefinition.objects.create(**params)


def make_process_metric(**overrides):
    params = {"name": f"Metric {next(_counter)}", "lower_spec_limit": Decimal("1"), "upper_spec_limit": Decimal("2")}
    params.update(overrides)
    if "workstation" not in params:
        params["workstation"] = make_workstation()
    if "unit" not in params:
        params["unit"] = make_unit_definition()
    return ProcessMetric.objects.create(**params)
