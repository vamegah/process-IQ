---
inclusion: fileMatch
fileMatchPattern: "backend/**/*.py"
---

# Backend conventions — Django REST Framework

- Django + DRF, modular monolith. **No microservices** (see ADR-001).
- All models inherit `TimeStampedModel`:
  UUID primary key (`uuid.uuid4`, `editable=False`),
  `created_at = auto_now_add`, `updated_at = auto_now`.
- Timestamps are **UTC**. Store timezone-aware; render in site timezone.
- Foreign keys use `on_delete=models.PROTECT` unless there is a written reason.
- Every manufacturing record is reachable to an `Organization` and a `Site`
  (directly or via parent). Enforce in the model `clean()` and in permissions.
- Long-running work (imports, agent runs, bulk stats) goes to **Celery**.
  The HTTP layer never blocks on a multi-agent workflow.
- Business rules live in `services.py` per app, not in views or serializers.
- Serializers validate shape. Models validate invariants. Services orchestrate.
- API is versioned: `/api/v1/`. Never add an unversioned route.
- Error responses are consistent: `{"error": {"code", "message", "details"}}`.
- Add `drf-spectacular` annotations to every view.
- No raw SQL. No `eval`. No `pickle`.
- Tests: `pytest` + `pytest-django`. Factories over fixtures.
- Do not add a package to `requirements/` without an ADR (R-01).

## App layout (mirror exactly)
```
backend/apps/
  accounts/ organizations/ production/ quality/
  investigations/ analytics_engine/ capacity/ improvements/
  risk_management/ audits/ knowledge/ approvals/ audit_logs/
  configuration/ process_control/ golden_profiles/ customer_quality/
backend/ai_engine/
  orchestrator/ agents/ tools/ prompts/ schemas/ evaluations/
```
