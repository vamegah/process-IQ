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
- Token blacklist (simplejwt token blacklist, ADR-002):
  `token_blacklist_outstandingtoken`, `token_blacklist_blacklistedtoken`
- Data management (spec 01): `product_families`, `downtime_records`,
  `capacity_input_records`, `imports`, `import_row_errors`, `lineage_records`,
  `unit_definitions`, `data_sources`, `data_source_mappings`,
  `data_source_schedules`, `data_source_health_events`
- Analytics (spec 02): `analysis_results`
- Capacity (spec 03): `capacity_plans`, `capacity_resources`,
  `resource_availability`, `demand_forecasts`, `capacity_requirements`,
  `capacity_snapshots`, `production_schedules`, `capacity_scenarios`,
  `capacity_constraints`, `shift_calendars`, `skill_qualifications`
- AI (spec 04): `ai_model_providers`, `ai_model_configs`, `ai_residency_policies`,
  `ai_redaction_profiles`, `ai_audit_logs`, `ai_kill_switches`
- Quality and improvement (spec 05): `audit_templates`, `audit_schedules`,
  `audit_capture_settings`, `offline_audit_drafts`, `device_registrations`
- Approvals and governance (spec 06): `approval_matrices`, `approval_rules`,
  `approval_rule_conditions`, `approver_delegations`, `approval_records`,
  `notification_preferences`, `governance_gates`, `gate_checklists`,
  `gate_reviews`, `ai_use_case_registry`, `model_release_records`,
  `governance_reviews`
- Configuration (spec 07): `pilot_programs`, `pilot_scopes`, `pilot_feature_flags`,
  `pilot_success_criteria`, `identity_providers`, `idp_claim_mappings`,
  `idp_role_mappings`, `session_policies`, `break_glass_accounts`,
  `retention_policies`, `retention_runs`, `legal_holds`, `retention_exceptions`,
  `kpi_definitions`, `kpi_baselines`, `kpi_targets`, `success_criteria`,
  `criteria_evaluations`, `integration_roadmap_items`,
  `integration_readiness_checks`, `data_contracts`, `integration_mock_connectors`

ERD v1.1 additions (ADR-010; 38 tables from the package plus `customers` and `customer_products`):
- Capacity (spec 03): `capacity_pool_views`, `capacity_pool_entries`, `capacity_plan_freezes`,
  `labor_skill_requirements`, `demand_capacity_scenario_templates`
- Investigations and knowledge (specs 04, 05): `investigation_drafts`, `investigation_timelines`,
  `lesson_reuse_suggestions`, `problem_solving_workflows`, `problem_solving_steps`,
  `investigation_patterns`, `shift_improvement_visibility`, `improvement_effectiveness_records`,
  `knowledge_gap_records`, `voice_capture_records`, `procedure_change_impacts`
- Approvals (spec 06): `engineering_change_proposals`
- Process control and quality (spec 08): `process_signals`, `process_monitoring_models`,
  `anomaly_events`, `control_plans`, `control_plan_items`, `recipe_registry`, `edge_data_contracts`,
  `defect_classification_models`, `defect_classification_results`, `virtual_metrology_models`,
  `virtual_metrology_predictions`, `msa_health_records`, `nonconformance_disposition_suggestions`,
  `cleanliness_records`
- Golden profiles and transfers (spec 09): `golden_profiles`, `golden_profile_bundles`,
  `site_transfer_readiness`, `virtual_trial_runs`
- Customer quality (spec 10): `customers`, `customer_products`, `customer_quality_views`,
  `customer_evidence_packs`, `customer_evidence_pack_items`

Tables a spec's design adds beyond this list need an ADR and an update here (R-06).

## Invariants (enforce in model validation, not just the UI)
- `root_causes.validation_status` defaults to `"hypothesis"`.
- `root_causes` with `validation_status != "hypothesis"` must have ≥1 evidence.
- `approval_requests` is the ONLY path to change a controlled spec.
- `measurement_records` is append-only (R-15).
- Every `spc_results` / `process_capability_results` stores its
  `algorithm_version` and `input_dataset_ref`.
