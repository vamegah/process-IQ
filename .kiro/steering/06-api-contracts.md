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

## Added by ERD v1.1 (ADR-010)
Capacity (03): GET/POST `/capacity/pool-views/` · GET `/capacity/pool-views/{id}/entries/`
· POST `/capacity/plans/{id}/freeze/` · GET/POST `/capacity/labor-skills/` · GET/POST `/capacity/scenario-templates/`

Investigations and knowledge (04, 05): GET `/investigations/{id}/reuse-suggestions/`
· POST `/investigations/{id}/drafts/` · POST `/investigations/{id}/drafts/{draft_id}/approve/`
· GET `/investigations/{id}/timeline/` · GET/POST `/problem-solving/workflows/`
· GET/POST `/problem-solving/workflows/{id}/steps/` · POST `/problem-solving/workflows/{id}/advance/`
· GET `/improvements/patterns/` · POST `/improvements/patterns/{id}/link/`
· GET `/improvements/shift-visibility/` · POST `/improvements/{id}/effectiveness/`
· GET `/knowledge/gaps/` · POST `/knowledge/gaps/{id}/assign/` · POST `/knowledge/voice-capture/`
· POST `/knowledge/voice-capture/{id}/confirm/` · GET `/knowledge/documents/{id}/change-impacts/`

Approvals (06): GET/POST `/engineering-change-proposals/` · POST `/engineering-change-proposals/{id}/approve/`
· POST `/engineering-change-proposals/{id}/implement/`

Process control and quality (08): GET/POST `/process/monitoring/models/`
· POST `/process/monitoring/models/{id}/approve/` · POST `/process/monitoring/signals/ingest/`
· GET `/process/monitoring/anomalies/` · POST `/process/monitoring/anomalies/{id}/triage/`
· GET/POST `/process/control-plans/` · GET/POST `/process/control-plans/{id}/items/`
· GET/POST `/process/recipes/` · GET/POST `/process/edge-contracts/`
· GET/POST `/quality/defect-classification/models/` · POST `/quality/defect-classification/models/{id}/approve/`
· POST `/quality/defect-classification/predict/` · POST `/quality/defect-classification/results/{id}/review/`
· GET/POST `/quality/virtual-metrology/models/` · POST `/quality/virtual-metrology/predict/`
· GET `/quality/msa-health/` · GET `/quality/msa-health/{metric_id}/`
· GET `/quality/nonconformances/{id}/disposition-suggestions/` · GET/POST `/quality/cleanliness-records/`

Golden profiles and transfers (09): GET/POST `/golden-profiles/` · POST `/golden-profiles/{id}/approve/`
· POST `/golden-profiles/{id}/bundles/` · GET/POST `/transfers/` · GET `/transfers/{id}/readiness/`
· POST `/transfers/{id}/apply/` · POST `/process/virtual-trials/`

Customer quality (10, Phase 4): GET/POST `/customer-quality/views/` · GET `/customer-quality/views/{id}/data/`
· GET/POST `/customer-quality/evidence-packs/` · POST `/customer-quality/evidence-packs/{id}/approve/`
· POST `/customer-quality/evidence-packs/{id}/generate/`

Configuration groups 23.17 to 23.22 are served by the owning spec's endpoints and `/config/` patterns.

No endpoint in this file may write to an external system.

## Added by ADR-014 (spec 01)
Products (1.1, 1.2): GET/POST `/production/products/` · GET/POST `/production/product-families/`
Orders (1.3): POST `/production/orders/`
Imports (13.1): GET `/production/imports/`
Records (5.4, 6.2): GET `/production/records/{record_type}/{id}/` · GET `/production/records/{record_type}/{id}/lineage/`
(`record_type` is production, defect, inspection, measurement, downtime or capacity-input; `{id}` is the record key shared by all revisions)
Data quality (11.1): GET `/production/data-quality/`
Units and metrics (12, 3.6): GET/POST `/production/units/` · POST `/production/metrics/`
(`GET /production/metrics/` lists process metric definitions)

## Standards
- Pagination, filtering, sorting on all list endpoints.
- Typed serializers; request validation errors → 400 with field details.
- Idempotency keys on all POSTs that create records.
- Site-scoped authorization on every endpoint (R-12).
- `X-Request-ID` correlation header on every response.
- AI endpoints are rate-limited and always return `{task_id, status}` — never
  block for the full workflow.
- OpenAPI via `drf-spectacular` at `/api/schema/`.
