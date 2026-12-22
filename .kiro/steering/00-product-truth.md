---
inclusion: always
---

# Product Truth — UCT ProcessIQ

This file is the single source of truth for *what we are building*.
If any other document, comment, or your own inference contradicts this file,
**this file wins**. Do not "improve" the scope.

Baseline: UCT ProcessIQ Enterprise Requirements Document (ERD) v1.0 with Section 23, adopted by ADR-007.
Spec-by-spec mapping of every ERD requirement: `docs/ROADMAP.md`.

## Identity
- Name: **UCT ProcessIQ**
- Category: AI-Powered Manufacturing Process Excellence and Capacity Intelligence Platform
- Tagline: "From manufacturing data to measurable improvement."
- Current release: **standalone enterprise web app, Version 1.0**
- Data source for v1: **simulated manufacturing datasets + user-uploaded CSV/Excel.** Integrations are registry, mock connectors and gating only until Phase 4.
- Design principle: **AI recommends; deterministic analytics calculates; evidence is traceable; humans approve controlled changes.**

## What ProcessIQ IS
1. A manufacturing engineering and capacity intelligence layer that complements UCT's MES, ERP, QMS, CMMS, planning and IoT systems.
2. A decision-support system that produces **evidence-backed recommendations**.
3. A human-in-the-loop system: authorized humans approve every controlled change.
4. A deterministic analytics engine wrapped in a multi-agent reasoning layer.

## What ProcessIQ IS NOT (do not build these)
- NOT an autonomous manufacturing control system. No write-back to PLC, SCADA or validated equipment parameters.
- NOT a replacement for MES, ERP, QMS, CMMS or planning systems. No writes to any external system in v1.0.
- NOT a chatbot with a manufacturing theme.
- NOT an educational / tutorial tool.
- NOT a financial-savings calculator. No savings or cost figure without a validated baseline cost and an approved calculation.
- NOT a document-generation toy. Reports are built only from stored records.
- NOT allowed to use UCT proprietary production data without authorization.

## Scope — v1.0 (ERD Section 5.1)

IN SCOPE, by spec:
- **00** Auth (local dev IdP outside Production), 12 roles, site-scoped RBAC, org → site → department → line → workstation, audit log, API standards, app shell and dashboard frame
- **01** Products, orders, CSV/Excel imports with validation, manufacturing records, lineage, Data Source Registry with mock connectors, data quality, units
- **02** Analytics engine: SPC, capability, MSA, yield, OEE, Pareto, takt, bottleneck, FMEA scoring, capacity, demand forecasting, scenarios, KPI change tests
- **03** Capacity Intelligence: resources, shifts, availability, demand, plans, analysis, gaps, bottlenecks, material readiness, scenarios, reports, `/capacity`
- **04** DMAIC investigations, evidence, AI Assistant, orchestrator + 12 specialist agents, tool registry, knowledge center, AI model / residency / redaction / kill switch
- **05** Nonconformances, CAPA with verification, FMEA UI, 6S audits with photos and capture modes, Kaizen, PDCA projects, improvement verification, reports
- **06** Approval requests and matrices, separation of duties, delegation, SLA, governance gates, AI use-case registry, model release gate, security baseline
- **07** Configuration: pilot programs, feature flags, SSO, retention, KPI baselines and success criteria, integration roadmap, bundles, health, decisions panel

Added by ERD v1.1 (ADR-010):
- **03** also: product-mix settings, labor skill modeling, scenario templates, capacity plan freeze
- **04** also: lesson reuse at investigation start, summary and knowledge drafts, hash-verifiable investigation timeline
- **05** also: 8-Step and A3 workflows, pattern detection, corrective-action drafts, shift visibility, effectiveness classification, bottleneck-to-project, knowledge gaps, voice capture, procedure change impact
- **06** also: engineering change proposals, seven new approval action types
- **08** Process control and quality intelligence: recipes, signal ingestion (summaries, no live streams), multivariate and recipe-aware monitoring, anomalies, control plans, MSA health, disposition suggestions, `/process-monitoring`
- **09** Golden profiles (proposed limits only), replication bundles, site-transfer readiness gate, virtual trials, `/golden-profiles`, `/transfers`
- **10** Customer quality and governance — all Phase 4

Specified but Phase 4 (do not build until an ADR opens Phase 4): edge data contracts, process knowledge graph, ML defect classification, virtual metrology, cleanliness analytics, customer views and evidence packs, multi-site capacity pooling, autoencoder models.

OUT OF SCOPE for v1.0 (reject any task touching these):
- Autonomous control of equipment; write-back to PLC, SCADA or any external system
- Live MES / ERP / QMS / CMMS / IoT / planning integrations (Phase 4)
- Automatic approval of engineering changes; automatic release of nonconforming product
- Unvalidated financial savings calculations
- Everything in the "Deferred" list of `docs/ROADMAP.md` (predictive maintenance, multi-site benchmarking, digital twin, optimization solver, causal analytics, real-time SPC streaming, knowledge graph, offline PWA beyond D-08, computer vision, approval analytics, energy KPIs)
- LLM-computed numbers of any kind

## Business objectives (every feature must serve one)
- BO-01 Improve quality — defects, root causes, less rework and scrap.
- BO-02 Improve productivity — bottlenecks, waiting, motion.
- BO-03 Improve process stability — variation and abnormal conditions.
- BO-04 Improve operational efficiency — utilization, throughput, flow.
- BO-05 Institutionalize continuous improvement — knowledge, CAPA, verification.
- BO-06 Improve capacity decisions — demand versus capacity across sites, lines, workstations, labor, equipment, shifts and materials.
- BO-07 Enable evidence-based engineering — recommendations traceable to data, calculations, documents and human decisions.

If a proposed feature serves none of these, it is out of scope. Say so.

## Non-negotiable product truths
- **T1.** Every AI finding is either (a) tied to `evidence_ids`, or (b) explicitly flagged
  `verification_required: true` and `validation_status: "hypothesis"`.
- **T2.** An AI hypothesis is NEVER rendered in the UI as a confirmed root cause.
- **T3.** All numbers — statistics, KPIs, capacity, forecasts, scenarios — are computed by `backend/apps/analytics_engine/`, never by an LLM.
- **T4.** No controlled manufacturing change, disposition, capacity commitment or gated configuration change happens without an approved `ApprovalRequest`.
- **T5.** All sample/demo numbers in the UI are visibly labeled "Illustrative data".
- **T6.** Authorization is enforced server-side; hiding a button is not a control.
- **T7.** Historical measurements, conclusions, snapshots and document versions are never overwritten.
- **T8.** No agent identity may approve any approval request, governance gate, model release or root-cause validation.

## Canonical glossary (use these exact names; see docs/GLOSSARY.md)
| Concept | Canonical name | Do NOT call it |
|---|---|---|
| A problem-solving effort (DMAIC, 8-Step or A3; ADR-010) | `Investigation` | Case, Ticket, Issue |
| A single AI output item | `Finding` | Result, Insight, Output |
| A suspected cause | `RootCause` (validation_status) | Root cause (unqualified) |
| A tracked fix | `CorrectiveAction` | Fix, Remediation, Task |
| A continuous improvement project | `ImprovementProject` | Kaizen (as a model name) |
| A suggestion from a user | `KaizenSuggestion` | Idea |
| An AI run record | `AgentExecution` | Job, Run |
| Proof attached to an investigation | `Evidence` | Attachment, File |
| A site-scoped human approval | `ApprovalRequest` | Sign-off |
| Measured KPI | `ProcessMetric` | Metric (unqualified) |
| A what-if capacity calculation | `CapacityScenario` | Simulation (as a model name) |
| A capacity planning record | `CapacityPlan` | Schedule |
| Forecast demand | `DemandForecast` | Prediction |
| A capacity limit | `CapacityConstraint` | Blocker |
| A first-deployment scope | `PilotProgram` | Trial |
| A registered origin of data | `DataSource` | Connector (as a model name) |
| A required review | `GovernanceGate` | Checkpoint |
| An abnormal condition from an approved model | `AnomalyEvent` | Alert (as a model name) |
| A monitored-metric plan | `ControlPlan` | Monitoring plan |
| Proposed best-run targets and limits | `GoldenProfile` | Golden batch (as a model name) |
| A move of a product or process between sites | `SiteTransfer` | Migration |
| A controlled change to validated settings | `EngineeringChangeProposal` | Change request |
| A model estimate of a quality value | `VMPrediction` | Measurement |
| A customer audit bundle | `EvidencePack` | Report |

## Build order (non-negotiable — see 02-anti-drift-rules.md R-07)
00 platform foundation → 01 manufacturing data → 02 analytics engine → 03 capacity intelligence
→ 04 AI investigation → 05 quality, risk and improvement → 06 approvals and governance → 07 configuration
→ 08 process control and quality intelligence → 09 golden profiles and transfers → 10 customer quality and governance.

**Do not build agents before the data foundation and analytics engine exist.** If asked to, refuse and reference this file.
