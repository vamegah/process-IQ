---
inclusion: always
---

# Product Truth — UCT ProcessIQ

This file is the single source of truth for *what we are building*.
If any other document, comment, or your own inference contradicts this file,
**this file wins**. Do not "improve" the scope.

## Identity
- Name: **UCT ProcessIQ**
- Category: AI-powered Manufacturing Process Improvement Platform
- Tagline: "From manufacturing data to measurable improvement."
- Current release: **standalone enterprise web app, Version 1.0**
- Data source for v1: **simulated manufacturing datasets + user-uploaded CSV/Excel only.**

## What ProcessIQ IS
1. A manufacturing intelligence + continuous-improvement platform.
2. A decision-support system that produces **evidence-backed recommendations**.
3. A human-in-the-loop system: engineers approve all process changes.
4. A deterministic analytics engine wrapped in a multi-agent reasoning layer.

## What ProcessIQ IS NOT (do not build these)
- NOT an autonomous manufacturing control system.
- NOT connected to real MES / ERP / QMS / CMMS / IoT in v1.
- NOT a chatbot with a manufacturing theme.
- NOT an educational / tutorial tool.
- NOT a financial-savings calculator (no savings claims without validated baselines).
- NOT a document-generation toy. Reports must be derived from stored records.

## Scope Ledger — MVP (v1.0)

IN SCOPE:
- Auth + RBAC + site-scoped access
- Organization → Site → ProductionLine → Workstation hierarchy
- CSV/Excel import with validation
- Defects, nonconformances, inspection records
- Analytics: SPC, Cp/Cpk, FPY, OEE, Pareto, takt time, bottleneck
- DMAIC investigation records with evidence links
- AI investigation workflow (Orchestrator + Quality + Root Cause + Six Sigma + Knowledge)
- Corrective actions + engineering approval gate
- Kaizen improvement projects + metrics
- Dashboard, AI Assistant UI, investigation workspace
- Audit log of all important actions

OUT OF SCOPE for v1.0 (reject any task touching these):
- MES/ERP/QMS/CMMS/IoT live integrations
- Predictive maintenance
- Multi-site rollups (multi-site *data model* yes; cross-site *analytics* no)
- Digital 6S audits UI (model may exist; no UI)
- FMEA full UI (model may exist; no UI)
- Autonomous parameter changes of any kind
- Mobile native apps
- LLM-computed statistics

## The five business objectives (every feature must serve one)
1. Improve quality — find defects, find causes, reduce rework.
2. Improve productivity — find bottlenecks, motion, waiting.
3. Improve process stability — detect abnormal variation.
4. Improve operational efficiency — throughput and flow.
5. Institutionalize improvement — capture knowledge, verify results.

If a proposed feature serves none of these, it is out of scope. Say so.

## Non-negotiable product truths
- **T1.** Every AI finding is either (a) tied to `evidence_ids`, or (b) explicitly flagged
  `verification_required: true` and `validation_status: "hypothesis"`.
- **T2.** An AI hypothesis is NEVER rendered in the UI as a confirmed root cause.
- **T3.** All statistics are computed by `backend/apps/analytics_engine/`, never by an LLM.
- **T4.** No controlled manufacturing change happens without `approval_requests` approval.
- **T5.** All sample/demo numbers in the UI are visibly labeled "Illustrative data".
- **T6.** Authorization is enforced server-side; hiding a button is not a control.
- **T7.** Historical measurements, conclusions, and document versions are never overwritten.

## Canonical glossary (use these exact names; see docs/GLOSSARY.md)
| Concept | Canonical name | Do NOT call it |
|---|---|---|
| A DMAIC effort | `Investigation` | Case, Ticket, Issue |
| A single AI output item | `Finding` | Result, Insight, Output |
| A suspected cause | `RootCause` (validation_status) | Root cause (unqualified) |
| A tracked fix | `CorrectiveAction` | Fix, Remediation, Task |
| A continuous improvement project | `ImprovementProject` | Kaizen (as a model name) |
| A suggestion from a user | `KaizenSuggestion` | Idea |
| An AI run record | `AgentExecution` | Job, Run |
| Proof attached to an investigation | `Evidence` | Attachment, File |
| A site-scoped human approval | `ApprovalRequest` | Sign-off |
| Measured KPI | `ProcessMetric` | Metric (unqualified) |

## Build order (non-negotiable — see 02-anti-drift-rules.md R-07)
1. Platform foundation (auth, org/site, line/workstation, dashboard shell)
2. Manufacturing data management (imports, defects, inspections)
3. Analytics engine (deterministic, tested)
4. AI orchestration + investigation workflow
5. Lean / FMEA / Kaizen / corrective actions
6. Dashboard + UX polish
7. Governance + validation
8. Deployment readiness

**Do not build 8 independent agents before the data foundation and analytics
engine exist.** If asked to, refuse and reference this file.
