---
inclusion: fileMatch
fileMatchPattern: "backend/apps/**/api/**, backend/apps/**/serializers.py"
---

# API contract — the endpoint inventory is closed

Base path: `/api/v1/`
**Do not add, rename, or "improve" endpoints.** If you need one, stop and ask
(R-17). Every endpoint must be in this list.

## Auth & users
POST `/auth/login/` · POST `/auth/logout/` · POST `/auth/refresh/`
GET `/users/me/` · GET `/users/` · GET `/roles/` · GET `/sites/`

## Production
GET/POST `/production/lines/` · GET `/production/workstations/`
GET `/production/orders/` · GET `/production/metrics/`
POST `/production/imports/` · GET `/production/imports/{id}/`

## Quality
GET/POST `/quality/defects/` · GET `/quality/nonconformances/`
POST `/quality/inspections/` · GET `/quality/pareto/`
POST `/quality/corrective-actions/` · POST `/quality/corrective-actions/{id}/verify/`

## Investigations
GET/POST `/investigations/` · GET/PATCH `/investigations/{id}/`
POST `/investigations/{id}/evidence/` · POST `/investigations/{id}/analyze/`
GET `/investigations/{id}/findings/` · POST `/investigations/{id}/advance-stage/`

## AI orchestration
POST `/ai/chat/` · POST `/ai/tasks/` · GET `/ai/tasks/{id}/`
GET `/ai/tasks/{id}/events/` · GET `/ai/agents/`
GET `/ai/executions/{id}/` · POST `/ai/executions/{id}/cancel/`

## Analytics
POST `/analytics/spc/` · POST `/analytics/capability/`
POST `/analytics/msa/` · POST `/analytics/yield/`
POST `/analytics/takt-time/` · POST `/analytics/oee/`
GET `/analytics/trends/`

## Continuous improvement
GET/POST `/improvements/` · GET `/improvements/{id}/`
POST `/improvements/{id}/actions/` · POST `/improvements/{id}/metrics/`
POST `/improvements/{id}/verify/`
GET/POST `/audits/` · POST `/fmea/` · GET `/fmea/{id}/`

## Standards
- Pagination, filtering, sorting on all list endpoints.
- Typed serializers; request validation errors → 400 with field details.
- Idempotency keys on all POSTs that create records.
- Site-scoped authorization on every endpoint (R-12).
- `X-Request-ID` correlation header on every response.
- AI endpoints are rate-limited and always return `{task_id, status}` — never
  block for the full workflow.
- OpenAPI via `drf-spectacular` at `/api/schema/`.
