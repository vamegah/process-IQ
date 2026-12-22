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

## Added by ADR-004 and ADR-007
POST `/production/workstations/`

## Capacity (spec 03)
GET `/capacity/overview/` · GET `/capacity/resources/`
POST `/capacity/analyze/` · POST `/capacity/forecast/` · POST `/capacity/simulate/`
GET `/capacity/bottlenecks/` · GET `/capacity/gaps/`
POST `/capacity/scenarios/` · GET `/capacity/scenarios/{id}/`

## Approvals (spec 06)
GET `/approvals/pending/` · POST `/approvals/{id}/decide/` · GET `/approvals/sla-breaches/`

## Audits offline capture (spec 05)
POST `/audits/offline-sync/` · GET `/audits/offline-drafts/`

## Configuration (specs 01, 04, 05, 06, 07)
Data sources (01): GET/POST `/config/data-sources/` · PATCH `/config/data-sources/{id}/`
· GET/POST `/config/data-sources/{id}/mappings/` · POST `/config/data-sources/{id}/test-connection/`
· POST `/config/data-sources/{id}/sync/` · GET `/config/data-sources/health/`

AI (04): GET/POST `/config/ai-providers/` · GET/POST `/config/ai-models/`
· POST `/config/ai-models/{id}/approve/` · GET/PUT `/config/residency-policies/{site_id}/`
· GET/POST `/config/redaction-profiles/` · POST `/config/ai-kill-switch/` · GET `/config/ai-audit-logs/`

Audit capture (05): GET/PUT `/config/audit-capture/{site_id}/` · POST `/config/devices/register/`

Approvals and governance (06): GET/POST `/config/approval-matrices/`
· GET/POST `/config/approval-matrices/{id}/rules/` · GET/POST `/config/delegations/`
· GET/POST `/config/governance-gates/` · GET/POST `/config/governance-gates/{id}/checklists/`
· POST `/config/governance-gates/{id}/review/` · GET/POST `/config/ai-use-cases/`
· POST `/config/ai-use-cases/{id}/classify/` · POST `/config/model-releases/`
· GET `/config/governance/dashboard/`

Configuration (07): GET/POST `/config/pilot-programs/` · GET/PATCH `/config/pilot-programs/{id}/`
· POST `/config/pilot-programs/{id}/activate/` · POST `/config/pilot-programs/{id}/close/`
· GET `/config/feature-flags/` · GET/POST `/config/identity-providers/`
· PATCH `/config/identity-providers/{id}/` · POST `/config/identity-providers/{id}/test/`
· GET/POST `/config/identity-providers/{id}/role-mappings/` · POST `/config/identity-providers/{id}/set-default/`
· GET/POST `/config/retention-policies/` · PATCH `/config/retention-policies/{id}/`
· POST `/config/retention-policies/{id}/approve/` · GET `/config/retention-runs/`
· POST `/config/retention-runs/dry-run/` · GET/POST `/config/legal-holds/`
· GET/POST `/config/kpi-definitions/` · GET/POST `/config/kpi-baselines/`
· POST `/config/kpi-baselines/{id}/approve/` · GET/POST `/config/success-criteria/`
· POST `/config/success-criteria/{id}/evaluate/` · GET `/config/success-criteria/{id}/evaluations/`
· GET/POST `/config/integration-roadmap/` · PATCH `/config/integration-roadmap/{id}/`
· POST `/config/integration-roadmap/{id}/checks/` · POST `/config/integration-roadmap/{id}/activate/`
· GET/POST `/config/data-contracts/` · GET `/config/integration-roadmap/blockers/`
· POST `/config/bundles/export/` · POST `/config/bundles/import/` · GET `/config/health/`

No endpoint in this file may write to an external system.

## Standards
- Pagination, filtering, sorting on all list endpoints.
- Typed serializers; request validation errors → 400 with field details.
- Idempotency keys on all POSTs that create records.
- Site-scoped authorization on every endpoint (R-12).
- `X-Request-ID` correlation header on every response.
- AI endpoints are rate-limited and always return `{task_id, status}` — never
  block for the full workflow.
- OpenAPI via `drf-spectacular` at `/api/schema/`.
