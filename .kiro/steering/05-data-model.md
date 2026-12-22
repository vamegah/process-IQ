---
inclusion: fileMatch
fileMatchPattern: "backend/**/models.py"
---

# Data model conventions

Source tables are listed in `.kiro/specs/*/design.md`. **Do not invent tables.**
If a table is missing, stop and ask (R-17).

## Ownership chain (every model must fit this)
Organization → Site → Department → ProductionLine → Workstation

Any table that hangs off this must expose a path to `Site` for authorization.

## Required columns on every table
`id` (UUID), `created_at`, `updated_at` (UTC), and a `site_id`-reachable FK
unless it is a pure lookup/join table.

## Core tables (v1.0) — do not rename
- Org/production: `organizations`, `sites`, `departments`, `production_lines`,
  `workstations`, `products`, `production_orders`, `production_records`,
  `process_metrics`
- Quality: `defects`, `nonconformances`, `inspection_records`,
  `measurement_records`, `equipment`, `corrective_actions`, `verification_records`
- AI: `investigations`, `investigation_defects`, `root_causes`, `evidence`,
  `agent_executions`, `agent_findings`, `investigation_events`
- Stats: `spc_studies`, `spc_data_points`, `spc_results`,
  `process_capability_results`, `msa_studies`, `msa_results`
- Improvement: `improvement_projects`, `improvement_actions`,
  `improvement_metrics`, `fmea`, `fmea_items`, `audits`, `audit_findings`,
  `kaizen_suggestions`
- Governance: `users`, `roles`, `user_site_roles`, `knowledge_documents`,
  `knowledge_chunks`, `approval_requests`, `audit_logs`

## Invariants (enforce in model validation, not just the UI)
- `root_causes.validation_status` defaults to `"hypothesis"`.
- `root_causes` with `validation_status != "hypothesis"` must have ≥1 evidence.
- `approval_requests` is the ONLY path to change a controlled spec.
- `measurement_records` is append-only (R-15).
- Every `spc_results` / `process_capability_results` stores its
  `algorithm_version` and `input_dataset_ref`.
