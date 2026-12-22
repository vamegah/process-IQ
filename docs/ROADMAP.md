# Roadmap — UCT ProcessIQ (ERD v1.0 and v1.1)

Sources: the UCT ProcessIQ Enterprise Requirements Document v1.0 with Section 23 (ADR-007), and the v1.1 specification update (ADR-010). Version history and the v1.1 conflict list are in `docs/CHANGELOG.md`.

Specs are built in this order (R-07, R-19). A spec's design and tasks are written only when the spec before it is complete, unless the user approves otherwise in chat.

## Spec order

| # | Spec | ERD phase | Depends on | Status |
|---|---|---|---|---|
| 00 | `00-platform-foundation` | Phase 0 Foundation | none | requirements, design and tasks current; tasks through 9.3 merged |
| 01 | `01-manufacturing-data` | Phase 1 | 00 | requirements |
| 02 | `02-analytics-engine` | Phase 2 | 00, 01 | requirements |
| 03 | `03-capacity-intelligence` | Phase 2 (v1.1 pooling: Phase 4) | 00, 01, 02 | requirements (v1.0 + v1.1) |
| 04 | `04-ai-investigation` | Phase 1 and 3 | 00 to 03 | requirements (v1.0 + v1.1) |
| 05 | `05-quality-risk-improvement` | Phase 3 | 00 to 04 | requirements (v1.0 + v1.1) |
| 06 | `06-approvals-governance` | Phase 3 | 00 to 05 | requirements (v1.0 + v1.1) |
| 07 | `07-configuration` | Phase 3 | 00 to 06 | requirements |
| 08 | `08-process-control-quality` | Phase 1 to 4 (v1.1) | 00 to 07 | requirements (v1.1) |
| 09 | `09-golden-profiles-transfers` | Phase 3 (v1.1) | 00 to 08 | requirements (v1.1) |
| 10 | `10-customer-quality-governance` | Phase 4 (v1.1) | 00 to 09 | requirements (v1.1) |

Capacity Intelligence (03) comes right after the data foundation and the analytics engine it depends on. It cannot come before 02, because every capacity number must come from the analytics engine (R-02).

Approval routing arrives in 06. Before that, specs 01, 03, 04 and 05 create pending approval requests that cannot be executed. No spec may add a path that skips approval.

Requirements marked **(Phase 4)** in specs 03, 08 and 10 are specified but not built in v1.0 until a new ADR opens Phase 4 (ADR-010 decision 3).

## ERD v1.0 requirement map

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

## ERD v1.1 requirement map

| ERD v1.1 IDs | Spec, requirements | v1.1 phase |
|---|---|---|
| FR-CAPX-03, 05, 06, 07, 08, FR-CFG-CAPX-02 to 06 | 03, Req 14 to 18 | Phase 2 |
| FR-CAPX-01, 02 (feasibility), 09, FR-CFG-CAPX-01 | 03, Req 19 | Phase 4 |
| FR-KNWX-05, 06, FR-CFG-KNWX-03 | 04, Req 16 | Phase 1 |
| FR-CI-05, 06 (summary, knowledge drafts), FR-CFG-CI-03 | 04, Req 17 | Phase 3 |
| FR-GOVX-05, 06, FR-CFG-GOVX-05 | 04, Req 18 | Phase 1 |
| FR-CI-01, 02, 10, FR-CFG-CI-01 | 05, Req 14 | Phase 3 |
| FR-CI-03, 04, FR-CFG-CI-02, pattern_detection_service | 05, Req 15 | Phase 3 |
| FR-CI-05, 06 (corrective-action drafts) | 05, Req 16 | Phase 3 |
| FR-CI-07, FR-CFG-CI-05 | 05, Req 17 | Phase 3 |
| FR-CI-08, 09, FR-CFG-CI-04, effectiveness_service | 05, Req 18 | Phase 2 |
| FR-CAPX-04 | 05, Req 19 | Phase 2 |
| FR-KNWX-01, 02, FR-CFG-KNWX-01 | 05, Req 20 | Phase 3 |
| FR-KNWX-03, 04, 09, FR-CFG-KNWX-02 | 05, Req 21 | not placed by v1.1; with 05 |
| FR-KNWX-07, 08, FR-CFG-KNWX-04 | 05, Req 22 | Phase 3 |
| FR-CFG-CI-06, FR-CFG-KNWX-07 (voice) | 05, Req 23 | — |
| FR-GOVX-07, 08, FR-CFG-GOVX-04, new action types | 06, Req 12 and 13 | Phase 1 |
| FR-PCM-01 to 05, 07, 08, 10 to 12, FR-CFG-PCM-01, 03 to 06 | 08, Req 1, 2, 4 to 6, 8 | Phase 2 |
| FR-PCM-09, FR-CFG-PCM-02 | 08, Req 3 | Phase 4 |
| FR-PCM-06 | 08, Req 7 | Phase 4 |
| FR-QLT-06, 07, 12, FR-CFG-QLT-03 | 08, Req 9 | Phase 1 (baseline) |
| FR-QLT-01 to 03, FR-CFG-QLT-01 | 08, Req 10 | Phase 4 |
| FR-QLT-04, 05, FR-CFG-QLT-02 | 08, Req 11 | Phase 4 |
| FR-QLT-08, 09, FR-CFG-QLT-04 | 08, Req 12 | not placed by v1.1; with 08 |
| FR-QLT-10, 11, FR-CFG-QLT-05 | 08, Req 13; 10, Req 3 | Phase 4 |
| FR-AGENT-13, 14, new monitoring and quality tools | 08, Req 15 | — |
| FR-CFG-PCM-06, FR-CFG-QLT-06 | 08, Req 17 | — |
| FR-GLD-01 to 10, FR-GOVX-09, FR-AGENT-16, FR-CFG-KNWX-05 to 07 (transfer) | 09, Req 1 to 8 | Phase 3 |
| FR-GOVX-01 to 04, 10, FR-AGENT-15, FR-CFG-GOVX-01 to 03, 06 | 10, Req 1 to 7 | Phase 4 |

## Acceptance criteria map

| ERD AC | Spec |
|---|---|
| AC-01, AC-02, AC-20 | 00 |
| AC-03, AC-22 | 01 |
| AC-04, AC-05, AC-14 | 02 |
| AC-13, AC-15 to AC-19, AC-40, AC-41, AC-43, AC-CAPX-01, 03, 04, 05 | 03 |
| AC-06 to AC-09, AC-24, AC-46 (drafts), AC-50, AC-57, AC-KNWX-03, AC-GOVX-03 | 04 |
| AC-11, AC-28, AC-42, AC-44 to AC-49, AC-51, AC-CI-01 to 05, AC-CAPX-02, AC-KNWX-01, 02, 04 | 05 |
| AC-10, AC-12, AC-26, AC-30, AC-58, AC-GOVX-04 | 06 |
| AC-21, AC-23, AC-25, AC-27, AC-29, AC-31 | 07 |
| AC-32 to AC-39, AC-PCM-01 to 06, AC-QLT-01 to 05 | 08 |
| AC-52 to AC-54, AC-59, AC-GLD-01 to 04, AC-GOVX-05 | 09 |
| AC-55, AC-56, AC-GOVX-01, 02 | 10 |
| AC-60 (seeded v1.1 defaults) | 03, 04, 05, 06, 08, 09, 10 |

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

Not built in v1.0. Add to a build only with a new ADR.

- Live MES, ERP, QMS, CMMS, IoT and planning integrations (Phase 4; specs 01 and 07 provide registry, mocks and gating)
- Event-driven ingestion, time-series store, real-time SPC streaming
- Digital twin, optimization solver
- Causal and Bayesian analytics
- Predictive maintenance signals
- Multi-site benchmarking beyond the v1.1 capacity pooling view
- Offline PWA beyond the D-08 settings, computer vision for 6S
- Approval analytics, sustainability and energy KPIs
- LLMOps beyond the model release gate (model registry, drift monitoring)
- v1.1 Phase 4 items, specified in specs 03, 08 and 10: edge data contracts, process knowledge graph, ML defect classification, virtual metrology, cleanliness analytics, customer views and evidence packs, multi-site capacity pooling

## New dependencies that need ADRs first (R-01)

| Needed by | Dependency |
|---|---|
| 01 | Excel parser, malware scanner client, S3-compatible storage client |
| 02 | Pandas, NumPy, SciPy |
| 04 | LLM client library, pgvector Python client |
| 05 | Voice transcription provider client |
| 06 | OpenTelemetry SDK, Sentry SDK |
| 07 | OIDC client library, SAML library |
| 08 | PCA and PLS library (for example scikit-learn); Phase 4: autoencoder library, defect classification and virtual metrology model libraries |
