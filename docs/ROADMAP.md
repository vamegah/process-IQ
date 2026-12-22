# Roadmap — UCT ProcessIQ (ERD v1.0)

Source: UCT ProcessIQ Enterprise Requirements Document v1.0 with Section 23, adopted by ADR-007.

Specs are built in this order (R-07, R-19). A spec's design and tasks are written only when the spec before it is complete, unless the user approves otherwise in chat.

## Spec order

| # | Spec | ERD phase | Depends on | Status |
|---|---|---|---|---|
| 00 | `00-platform-foundation` | Phase 0 Foundation | none | requirements, design and tasks current; tasks 1, 2, 3.1, 3.2 merged; ready to implement from task 3.3 |
| 01 | `01-manufacturing-data` | Phase 1 | 00 | requirements |
| 02 | `02-analytics-engine` | Phase 2 | 00, 01 | requirements |
| 03 | `03-capacity-intelligence` | Phase 2 | 00, 01, 02 | requirements |
| 04 | `04-ai-investigation` | Phase 1 and 3 | 00 to 03 | requirements |
| 05 | `05-quality-risk-improvement` | Phase 3 | 00 to 04 | requirements |
| 06 | `06-approvals-governance` | Phase 3 | 00 to 05 | requirements |
| 07 | `07-configuration` | Phase 3 | 00 to 06 | requirements |

Capacity Intelligence (03) comes right after the data foundation and the analytics engine it depends on. It cannot come before 02, because every capacity number must come from the analytics engine (R-02).

Approval routing arrives in 06. Before that, specs 01, 03, 04 and 05 create pending approval requests that cannot be executed. No spec may add a path that skips approval.

## ERD requirement map

| ERD section or IDs | Spec |
|---|---|
| FR-ADM-01 to 03, FR-ADM-06, FR-DATA-01 (hierarchy), FR-DATA-ARCH-01, FR-DATA-ARCH-02, FR-DASH-01 (frame), FR-DASH-09, FR-IDP-08, API standards 12.3, NFR-01, 04, 05, 06, 09, 11, 14 | 00 |
| FR-DATA-01 (products, orders) to FR-DATA-10, FR-QA-01 and 02 (records), FR-SRC-01 to 11, FR-DATA-ARCH-03, 05, 07, 09, 10, file security, semantic layer (units) | 01 |
| FR-SPC-01 to 11, Section 11.2 services, Section 9.3 calculations, FR-QA-06, FR-KPI-06 tests, FR-DATA-ARCH-04, NFR-03, 10, 15 | 02 |
| BO-06, FR-CAP-01, FR-CAP-06 to 19, FR-DASH-05, Sections 9.4 and 9.5 | 03 |
| FR-AI-01 to 12, FR-INV-01 to 10, FR-AGENT-01 to 12, FR-CAP-20, FR-DASH-06, FR-LEAN-01, 05, FR-KNOW-01 to 03, 06, FR-AIM-01 to 11, FR-DATA-ARCH-06, Section 10.3 tools, evidence graph, NFR-12 | 04 |
| FR-QA-01 to 08 (management), FR-LEAN-04, 06, FR-AUD-01 to 06, FR-KAI-01 to 06, FR-KNOW-04, 05, FR-DASH-07, 08, FR-MOB-01 to 10, NFR-13 | 05 |
| FR-APP-01 to 06, FR-APM-01 to 10, FR-GOV-01 to 12, FR-ADM-05, Section 13 security, NFR-02, 07, 08 | 06 |
| FR-PILOT-01 to 10, FR-IDP-01 to 07, 09, 10, FR-RET-01 to 10, FR-KPI-01 to 10, FR-INT-01 to 10, FR-CFG-01 to 10, FR-ADM-04, FR-DATA-ARCH-08, Section 23.14 seeds | 07 |

## Acceptance criteria map

| ERD AC | Spec |
|---|---|
| AC-01, AC-02, AC-20 | 00 |
| AC-03, AC-22 | 01 |
| AC-04, AC-05, AC-14 | 02 |
| AC-13, AC-15 to AC-19 | 03 |
| AC-06 to AC-09, AC-24 | 04 |
| AC-11, AC-28 | 05 |
| AC-10, AC-12, AC-26, AC-30 | 06 |
| AC-21, AC-23, AC-25, AC-27, AC-29, AC-31 | 07 |

## Open decisions (ERD Section 20) map

| Decision | Spec |
|---|---|
| D-01 Pilot program | 07 |
| D-02 Data sources | 01 |
| D-03 Identity provider | 00 (local dev IdP), 07 (SSO) |
| D-04 AI hosting and residency | 04 |
| D-05 Retention | 07 |
| D-06 Approval matrix | 06 |
| D-07 KPI targets | 07 |
| D-08 Mobile and offline audits | 05 |
| D-09 Integration priority | 07 |
| D-10 Governance gates | 06 |

## Deferred (ERD Section 15 "C" and Phase 4)

Not in any v1.0 spec. Add to a spec only with a new ADR.

- Live MES, ERP, QMS, CMMS, IoT and planning integrations (Phase 4; specs 01 and 07 provide registry, mocks and gating)
- Event-driven ingestion, time-series store, real-time SPC streaming
- Manufacturing knowledge graph, digital twin, optimization solver
- Causal and Bayesian analytics
- Predictive maintenance signals
- Multi-site benchmarking
- Offline PWA beyond the D-08 settings, computer vision for 6S
- Approval analytics, sustainability and energy KPIs
- LLMOps beyond the model release gate (model registry, drift monitoring)

## New dependencies that need ADRs first (R-01)

| Needed by | Dependency |
|---|---|
| 01 | Excel parser, malware scanner client, S3-compatible storage client |
| 02 | Pandas, NumPy, SciPy |
| 04 | LLM client library, pgvector Python client |
| 06 | OpenTelemetry SDK, Sentry SDK |
| 07 | OIDC client library, SAML library |
