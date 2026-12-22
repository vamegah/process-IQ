# Change Log — UCT ProcessIQ requirements

| Version | Date | Author | Summary |
|---|---|---|---|
| 1.0 | 2026-12-21 | ProcessIQ product team | Baseline ERD with Section 23 (ADR-007) |
| 1.1 | 2026-12-22 | ProcessIQ product team | Process control, quality intelligence, capacity extensions, continuous improvement extensions, knowledge extensions, golden-batch replication and customer governance (ADR-010) |

## v1.1 — added IDs

- **Requirements:** FR-PCM-01 to 12, FR-QLT-01 to 12, FR-CAPX-01 to 09, FR-CI-01 to 10, FR-KNWX-01 to 09, FR-GLD-01 to 10, FR-GOVX-01 to 10, FR-AGENT-13 to 16.
- **Configuration:** FR-CFG-PCM-01 to 06, FR-CFG-QLT-01 to 06, FR-CFG-CAPX-01 to 06, FR-CFG-CI-01 to 06, FR-CFG-KNWX-01 to 07, FR-CFG-GOVX-01 to 06 (ERD Sections 23.17 to 23.22).
- **Acceptance criteria:** AC-PCM-01 to 06, AC-QLT-01 to 05, AC-CAPX-01 to 05, AC-CI-01 to 05, AC-KNWX-01 to 04, AC-GLD-01 to 04, AC-GOVX-01 to 05, AC-32 to AC-60.
- **Routes:** `/process-monitoring`, `/golden-profiles`, `/transfers`, `/customer-quality`, `/problem-solving`, `/knowledge/gaps`. `/analytics` and `/capacity` are extended.
- **Agents:** 7 new (see conflict 1). **Analytics services:** 6 new. **Tools:** 25 new.
- **Tables:** 38 from the package plus 2 added (see conflict 2).

No existing requirement ID, acceptance criterion, API route, priority or AI safeguard was changed.

## v1.1 — conflicts flagged and resolved

The package asks for conflicts to be flagged rather than resolved silently. Each was raised with the user, who accepted the resolution shown. ADR-010 records them.

| # | Conflict | Resolution |
|---|---|---|
| 1 | The summary says 7 new agents; Section 11 lists 8, and the Process Monitoring Agent already exists in v1.0. | 7 new agents; the existing `process_monitoring` agent is extended. |
| 2 | The summary says 34 new tables; the groups define 38. `customer_id` is referenced with no owning table. | 38 tables plus `customers` and `customer_products` (from FR-CFG-GOVX-01). |
| 3 | The knowledge graph, live edge ingestion, ML defect classification, virtual metrology, cleanliness analytics, customer views and packs, and multi-site pooling conflict with v1.0 deferrals. | Specified now and marked Phase 4, matching the package's own roadmap placement. Not built in v1.0. |
| 4 | PCA and PLS, autoencoders and voice transcription need new external dependencies (R-01). | Each needs an ADR before it is added. Autoencoders are Phase 4. |
| 5 | Deriving control limits from best-performing runs conflicts with SPC practice and with control limits being controlled settings (R-04). | Golden profiles propose limits that need approval. `spc_service` still calculates control limits from the actual process. |
| 6 | FR-CAPX-03 duplicates FR-CAP-05; FR-GOVX-09 duplicates FR-GLD-04; `effectiveness_service` overlaps `kpi_test_service`. | IDs kept and mapped to one implementation. `effectiveness_service` wraps `kpi_test_service`. |
| 7 | Engineering change proposals overlap the v1.0 `process_change` approval. | An ECP is decided by an `ApprovalRequest` of type `process_change`. Seven new action types added. |
| 8 | The glossary defines `Investigation` as a DMAIC effort; 8-Step and A3 are added. | `Investigation` is redefined as a problem-solving effort using DMAIC, 8-Step or A3. |
| 9 | Customer-scoped views cut across site-scoped authorization. | Both customer authorization and site access are required. |
| 10 | The package's Phase 1 items depend on specs 02, 04 and 06, which v1.0 builds later. | Items placed by dependency; the phase is kept as metadata in `docs/ROADMAP.md`. |
