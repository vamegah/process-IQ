# Glossary — UCT ProcessIQ

Use these names in models, serializers, URLs, components and prose (R-11). If a term is missing, ask before inventing one.

Sources: the canonical glossary in `.kiro/steering/00-product-truth.md` and the glossary in `.kiro/specs/00-platform-foundation/requirements.md`. If this file and `00-product-truth.md` disagree, `00-product-truth.md` wins.

## Canonical names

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

Each spec's `requirements.md` glossary defines the terms that spec uses. Terms defined in an earlier spec are referenced, not redefined.

## Platform foundation terms

| Term | Definition |
|---|---|
| ProcessIQ_Backend | The Django REST Framework service that exposes the `/api/v1/` API. |
| ProcessIQ_Frontend | The Next.js (App Router, TypeScript) web application. |
| Repository | The UCT ProcessIQ monorepo containing frontend, backend and configuration. |
| Dashboard | The `/dashboard` page of the ProcessIQ_Frontend. |
| User | A person with an account in ProcessIQ_Backend. |
| Role | One of Technician, Manufacturing Engineer, Quality Engineer, Production Supervisor, Operations Manager, Administrator. |
| Organization | The top-level owner of Sites. |
| Site | A manufacturing location belonging to one Organization. It is the unit of data isolation. |
| Department | A named grouping within a Site. |
| ProductionLine | A production line belonging to one Site and one Department. |
| Workstation | A station on a ProductionLine, ordered by an integer `sequence`. |
| UserSiteRole | The assignment of one Role to one User at one Site. |
| Accessible_Site | A Site for which the requesting User has at least one UserSiteRole. |
| Access_Token | A short-lived credential that authorizes API requests. |
| Refresh_Token | A longer-lived credential used only to obtain a new Access_Token. |
| AuditLog | The append-only record of actor, action, resource type, resource id, timestamp and metadata. |
| KPI_Tile | A Dashboard tile showing one of First Pass Yield, Open Defects, OEE or Active Improvements. |
| Illustrative_Data_Label | A visible label reading "Illustrative data" attached to any demonstration value. |
| Request_Correlation_ID | The value of the `X-Request-ID` response header. |
| Controlled_Error_Response | A JSON body of the form `{"error": {"code", "message", "details"}}`. |
