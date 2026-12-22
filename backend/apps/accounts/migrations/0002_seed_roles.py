from django.db import migrations

# Literal copy of the twelve ERD roles; migrations must not import app code.
ROLE_NAMES = [
    "Technician",
    "Manufacturing Engineer",
    "Quality Engineer",
    "Production Supervisor",
    "Operations Manager",
    "Capacity Planner",
    "Supply Chain / Materials Planner",
    "Maintenance Planner",
    "Data Owner",
    "Administrator",
    "Auditor / Compliance Reviewer",
    "IT / Security",
]


def seed_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for name in ROLE_NAMES:
        Role.objects.get_or_create(name=name)


def unseed_roles(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    Role.objects.filter(name__in=ROLE_NAMES).delete()


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [migrations.RunPython(seed_roles, unseed_roles)]
