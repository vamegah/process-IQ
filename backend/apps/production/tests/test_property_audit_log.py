"""Property 9: the audit log is append-only and complete (Requirements 7.3, 7.5)."""

import uuid

import pytest
from django.db import IntegrityError, transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework import exceptions

from apps.accounts.tests.factories import make_user
from apps.audit_logs.models import AuditLog, AuditLogImmutableError
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production import services
from apps.production.models import ProductionLine, Workstation

pytestmark = pytest.mark.django_db

OPERATIONS = [
    "create_line",
    "update_line",
    "create_workstation",
    "update_workstation",
    "delete_workstation",
]
STATUSES = ["active", "inactive"]

PBT_SETTINGS = dict(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)


class _Rollback(Exception):
    pass


def _name(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _table_state():
    return [
        (row.pk, row.actor_id, row.action, row.resource_type, row.resource_id, row.timestamp, row.metadata)
        for row in AuditLog.objects.order_by("pk")
    ]


operation_strategy = st.tuples(
    st.sampled_from(OPERATIONS),
    st.integers(min_value=0, max_value=2),  # actor choice
    st.integers(min_value=0, max_value=50),  # target choice
    st.integers(min_value=0, max_value=3),  # value choice
    st.sampled_from(["name", "status", "sequence"]),  # field choice
)


# Feature: 00-platform-foundation, Property 9: Audit log is append-only and complete
@settings(**PBT_SETTINGS)
@given(
    actor_count=st.integers(min_value=1, max_value=3),
    operations=st.lists(operation_strategy, min_size=1, max_size=10),
    tamper_choice=st.integers(min_value=0, max_value=1000),
)
def test_audit_log_is_append_only_and_complete(actor_count, operations, tamper_choice):
    try:
        with transaction.atomic():
            actors = [make_user() for _ in range(actor_count)]
            org = make_organization(name=_name("org"))
            site = make_site(organization=org, name=_name("site"))
            dept = make_department(site=site, name=_name("dept"))
            prefix = uuid.uuid4().hex[:8]

            lines = {}  # pk -> {"name", "status"}
            stations = {}  # pk -> {"line", "name", "sequence", "status"}
            seen = set(AuditLog.objects.values_list("pk", flat=True))
            all_rows = []

            def new_rows():
                rows = list(AuditLog.objects.exclude(pk__in=seen).order_by("timestamp", "created_at"))
                seen.update(row.pk for row in rows)
                return rows

            def check(rows, expected):
                if expected is None:
                    assert rows == []
                    return
                assert len(rows) == 1
                row = rows[0]
                actor, action, resource_type, resource_id = expected
                assert row.actor_id == actor.pk
                assert row.action == action
                assert row.resource_type == resource_type
                assert row.resource_id == resource_id
                all_rows.append(row)

            for kind, actor_i, target_i, value_i, field in operations:
                actor = actors[actor_i % len(actors)]
                expected = None  # None means no row appended
                outcome = "skipped"

                if kind == "create_line":
                    name = f"{prefix}-{value_i}"
                    duplicate = any(line["name"] == name for line in lines.values())
                    status = STATUSES[target_i % 2]
                    if duplicate:
                        with pytest.raises(exceptions.ValidationError):
                            services.create_production_line(
                                actor, site=site, department=dept, name=name, status=status
                            )
                        outcome = "rejected"
                    else:
                        line = services.create_production_line(
                            actor, site=site, department=dept, name=name, status=status
                        )
                        lines[line.pk] = {"name": name, "status": status}
                        expected = (actor, "production_line.created", "production_line", str(line.pk))
                        outcome = "changed"

                elif kind == "update_line" and lines:
                    pk = sorted(lines, key=str)[target_i % len(lines)]
                    field = "status" if field == "sequence" else field
                    value = f"{prefix}-{value_i}" if field == "name" else STATUSES[value_i % 2]
                    line = ProductionLine.objects.get(pk=pk)
                    if value == lines[pk][field]:
                        outcome = "noop"
                        services.update_production_line(actor, line, **{field: value})
                    elif field == "name" and any(
                        other != pk and data["name"] == value for other, data in lines.items()
                    ):
                        with pytest.raises(exceptions.ValidationError):
                            services.update_production_line(actor, line, **{field: value})
                        outcome = "rejected"
                    else:
                        services.update_production_line(actor, line, **{field: value})
                        lines[pk][field] = value
                        expected = (actor, "production_line.updated", "production_line", str(pk))
                        outcome = "changed"

                elif kind == "create_workstation" and lines:
                    line_pk = sorted(lines, key=str)[target_i % len(lines)]
                    sequence = value_i + 1
                    status = STATUSES[target_i % 2]
                    name = _name("ws")
                    line = ProductionLine.objects.get(pk=line_pk)
                    duplicate = any(
                        ws["line"] == line_pk and ws["sequence"] == sequence for ws in stations.values()
                    )
                    if duplicate:
                        with pytest.raises(exceptions.ValidationError):
                            services.create_workstation(
                                actor, production_line=line, name=name, sequence=sequence, status=status
                            )
                        outcome = "rejected"
                    else:
                        ws = services.create_workstation(
                            actor, production_line=line, name=name, sequence=sequence, status=status
                        )
                        stations[ws.pk] = {"line": line_pk, "name": name, "sequence": sequence, "status": status}
                        expected = (actor, "workstation.created", "workstation", str(ws.pk))
                        outcome = "changed"

                elif kind == "update_workstation" and stations:
                    pk = sorted(stations, key=str)[target_i % len(stations)]
                    if field == "name":
                        value = f"ws-{value_i}"
                    elif field == "sequence":
                        value = value_i + 1
                    else:
                        value = STATUSES[value_i % 2]
                    ws = Workstation.objects.get(pk=pk)
                    if value == stations[pk][field]:
                        outcome = "noop"
                        services.update_workstation(actor, ws, **{field: value})
                    elif field == "sequence" and any(
                        other != pk and data["line"] == stations[pk]["line"] and data["sequence"] == value
                        for other, data in stations.items()
                    ):
                        with pytest.raises(exceptions.ValidationError):
                            services.update_workstation(actor, ws, **{field: value})
                        outcome = "rejected"
                    else:
                        services.update_workstation(actor, ws, **{field: value})
                        stations[pk][field] = value
                        expected = (actor, "workstation.updated", "workstation", str(pk))
                        outcome = "changed"

                elif kind == "delete_workstation" and stations:
                    pk = sorted(stations, key=str)[target_i % len(stations)]
                    services.delete_workstation(actor, Workstation.objects.get(pk=pk))
                    del stations[pk]
                    expected = (actor, "workstation.deleted", "workstation", str(pk))
                    outcome = "changed"

                event(f"outcome={outcome}")
                check(new_rows(), expected)

            # The rows created by the operations are exactly the expected ones, in order (checked above).
            assert AuditLog.objects.exclude(pk__in=[r.pk for r in all_rows]).count() == len(seen) - len(
                all_rows
            )

            # Tamper paths: each raises and leaves the table unchanged.
            if all_rows:
                target = all_rows[tamper_choice % len(all_rows)]
                before = _table_state()
                count_before = AuditLog.objects.count()

                row = AuditLog.objects.get(pk=target.pk)
                row.action = "tampered.action"
                with pytest.raises(AuditLogImmutableError):
                    row.save()
                with pytest.raises(AuditLogImmutableError):
                    AuditLog.objects.get(pk=target.pk).delete()
                with pytest.raises(AuditLogImmutableError):
                    AuditLog.objects.filter(pk=target.pk).update(action="tampered.action")
                with pytest.raises(AuditLogImmutableError):
                    AuditLog.objects.filter(pk=target.pk).delete()
                with pytest.raises(AuditLogImmutableError):
                    AuditLog.objects.bulk_update([row], ["action"])
                # A forged instance reusing an existing pk must not overwrite the row.
                forged = AuditLog(pk=target.pk, action="tampered.action", resource_type="forged")
                with pytest.raises(IntegrityError):
                    with transaction.atomic():
                        forged.save()

                assert AuditLog.objects.count() == count_before
                assert _table_state() == before
                assert AuditLog.objects.get(pk=target.pk).action == target.action
            raise _Rollback
    except _Rollback:
        pass
