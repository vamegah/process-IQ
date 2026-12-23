# Architecture Decision Records â€” UCT ProcessIQ

ADRs are append-only (R-18). Never edit a past ADR. To change a decision, add a new ADR that supersedes the old one and reference it by number.

Statuses: `proposed`, `accepted`, `superseded by ADR-NNN`, `rejected`.

No dependency, endpoint, model or agent is added without an ADR here (R-01, AGENTS.md). Exact dependency versions are pinned when the environment is verified, not in these records.

---

## ADR-001 â€” Modular Django monolith, no microservices

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** all tasks

**Context.** ProcessIQ v1.0 is a standalone enterprise web application. It covers several business domains (production, quality, investigations, analytics, improvements, governance) and runs agent execution and statistical work in the background.

**Decision.** Build the backend as one modular Django + Django REST Framework project. Each business domain is a Django app under `backend/apps/`. The multi-agent layer lives in `backend/ai_engine/`. Long-running work (agent runs, imports, bulk statistics) runs in Celery workers backed by Redis. PostgreSQL is the single transactional database.

**Consequences.**
- One deployable backend keeps operations, migrations and local setup simple.
- Domain boundaries are kept by app structure and `services.py`, not by network calls.
- Agent execution and statistics can scale independently through separate Celery workers.
- Splitting a domain into its own service later requires a new ADR.

---

## ADR-002 â€” Token authentication with djangorestframework-simplejwt

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** task 9.1 (accounts: login, refresh, logout)

**Context.** Requirement 1 needs login that returns an access token and a refresh token, a refresh endpoint, and logout that invalidates the refresh token. The architecture names OIDC / OAuth 2.0, but no identity provider exists for Milestone 1. None of the packages already named in the architecture document issues tokens.

**Decision.** Use `djangorestframework-simplejwt` with its token blacklist app for `POST /auth/login/`, `POST /auth/refresh/` and `POST /auth/logout/`. Access and refresh token lifetimes come from environment variables. OIDC is added later as another login path under a new ADR.

**Consequences.**
- New dependency: `djangorestframework-simplejwt`, pinned to an exact version when the environment is verified.
- The blacklist app adds two tables. They must be listed in `.kiro/steering/05-data-model.md` in the task that adds them (R-06).
- Logout works by blacklisting the submitted refresh token.

---

## ADR-003 â€” Property-based and frontend test tooling

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** tasks 3.3, 9.2, 10.2, 12.4 to 12.11, 15, 17.3, 18, 19

**Context.** `design.md` defines 12 correctness properties. Eleven are backend properties (site scoping, idempotency, audit log, error shape). One is a frontend property (KPI tiles show the "Illustrative data" label for demo values). `03-verification.md` runs `npm test -- --run`, which needs a frontend test runner.

**Decision.**
- Backend property tests: Hypothesis, with pytest and pytest-django.
- Frontend property test: fast-check.
- Frontend test runner: Vitest with React Testing Library.

**Consequences.**
- New dependencies: `hypothesis` (backend dev), `fast-check`, `vitest` and `@testing-library/react` (frontend dev), each pinned to an exact version when the environment is verified.
- The user approved Hypothesis and fast-check. Vitest and React Testing Library still need user confirmation before task 15 adds them.

---

## ADR-004 â€” Add POST /production/workstations/

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** task 12.3

**Context.** Requirement 5.1 lets a Manufacturing Engineer or Administrator create Workstations. The closed endpoint list in `.kiro/steering/06-api-contracts.md` has only `GET /production/workstations/`.

**Decision.** Add `POST /production/workstations/` to `06-api-contracts.md`. It uses the same site-scoped permission (`HasSiteRole`, Manufacturing Engineer or Administrator at the line's Site) and idempotency handling as `POST /production/lines/`.

**Consequences.**
- Task 12.3 updates `06-api-contracts.md` in the same change that builds the endpoint.
- No other endpoint is added.

---

## ADR-005 â€” Add the public /login route

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** tasks 15 and 16.2

**Context.** Requirement 9.2 redirects unauthenticated visitors to a login page using a server-side check. The fixed route list in `.kiro/steering/09-frontend-nextjs.md` has no login route.

**Decision.** Add a public `/login` route outside the authenticated layout. Next.js middleware redirects visitors without a session cookie to `/login`.

**Consequences.**
- Task 15 updates the route list in `09-frontend-nextjs.md`.
- `/login` is the only route that does not require authentication.

---

## ADR-006 â€” Confirm Vitest and React Testing Library as the frontend test runner

- **Status:** proposed
- **Date:** 2026-12-21
- **Supersedes:** the open confirmation in ADR-003 (ADR-003 is otherwise unchanged)
- **Needed by:** tasks 15, 17.3, 18, 19

**Context.** ADR-003 chose Vitest and React Testing Library as the frontend test runner but recorded that this still needed user confirmation.

**Decision.** The user confirmed Vitest and React Testing Library. The full test tooling is now Hypothesis (backend property tests), fast-check (frontend property tests), and Vitest with React Testing Library (frontend test runner), all approved by the user.

**Consequences.**
- Task 15 may add `vitest` and `@testing-library/react` as frontend dev dependencies, pinned to exact versions when the environment is verified.
- No decision from ADR-003 is still waiting on the user.

---

## ADR-007 â€” ERD v1.0 becomes the product baseline

- **Status:** proposed
- **Date:** 2026-12-22
- **Supersedes:** the scope ledger, build order, fixed route list, fixed agent list, table list and endpoint list in `.kiro/steering/00-product-truth.md`, `05-data-model.md`, `06-api-contracts.md`, `08-ai-agents.md` and `09-frontend-nextjs.md` as they stood before this ADR. ADR-001 to ADR-006 are unchanged.
- **Needed by:** all specs

**Context.** The user supplied the UCT ProcessIQ Enterprise Requirements Document (ERD) v1.0 with Section 23 (configuration and governance). It adds Capacity Intelligence, three capacity agents, multi-site capacity analysis, FMEA, 6S audit and mobile audit capture UIs, a configuration domain for the ten open decisions, and new tables and endpoints. The previous product truth listed several of these as out of scope.

**Decision.**
- The ERD is the product baseline. The steering files are rewritten from it in the same change as this ADR.
- Product truths T1 to T7 stay in force, because the ERD requires each of them. T8 is added: no agent identity may approve any approval, governance or model-release decision (ERD FR-APP-05, FR-APM-05, FR-GOV-11).
- R-02 still applies. Every number shown to a user, including capacity, forecasts and scenarios, comes from the deterministic analytics engine. The Demand Forecasting Agent calls `forecast_demand`, which runs a deterministic forecasting method in `forecast_service`. It never produces a number itself.
- The work is split into eight specs in the ERD's engineering order: 00 platform foundation, 01 manufacturing data, 02 analytics engine, 03 capacity intelligence, 04 AI investigation, 05 quality, risk and improvement, 06 approvals, governance and security, 07 configuration. `docs/ROADMAP.md` maps every ERD requirement to a spec.
- Work already merged on `main` (spec 00 tasks 1, 2, 3.1 and 3.2) stays. Spec 00 is revised, and its design and tasks are regenerated next.

**Consequences.**
- Out of scope for v1.0, from ERD Section 5.2: autonomous equipment control, write-back to PLC, SCADA or any external system, replacing MES, ERP, QMS, CMMS or planning systems, automatic approval of engineering changes, automatic release of nonconforming product, unvalidated financial savings, and unauthorized use of UCT proprietary data.
- Live integrations remain Phase 4. Specs 01 and 07 build the registry, mock connectors and gating only.
- Actions that need approval in specs 03, 04 and 05 are recorded as pending until spec 06 delivers approval routing. No spec may add a path that skips approval.
- ERD Section 15 features rated "C" (could have) are deferred and listed in `docs/ROADMAP.md`.

---

## ADR-009 â€” Deactivated sites are hidden from users

- **Status:** proposed
- **Date:** 2026-12-22
- **Needed by:** task 7.2

**Context.** Task 7.1 counted a Site with `is_active` false as accessible because the requirements were silent. The user decided deactivated sites must be hidden.

**Decision.** A deactivated Site is not an Accessible_Site for any User (Requirement 3.6). Site lists exclude it and requests to its resources return 403, the same as any other inaccessible site. Assignments (UserSiteRole rows) are kept, so reactivating the site restores access.

**Consequences.** `accessible_site_ids` and `roles_at_site` filter on `site__is_active=True`. Reactivation needs no data migration.

---

## ADR-010 â€” ERD v1.1 additions and their conflict resolutions

- **Status:** proposed
- **Date:** 2026-12-22
- **Extends:** ADR-007 (ERD v1.0 baseline). No earlier ADR is edited.
- **Needed by:** specs 03 to 10

**Context.** The user supplied the ERD v1.1 specification update package: process control and monitoring, quality intelligence, capacity extensions, continuous improvement extensions, knowledge extensions, golden-batch replication and customer governance. The package asks for conflicts to be flagged, not resolved silently. The user accepted the resolutions below. Details are in `docs/CHANGELOG.md`.

**Decision.**
1. **Agents.** Seven new specialist agents: `recipe_context`, `defect_classification`, `virtual_metrology`, `golden_batch`, `transfer_readiness`, `pattern_detection`, `customer_evidence`. The package lists eight, but the Process Monitoring agent already exists, so its responsibilities are extended instead.
2. **Tables.** The package's groups define 38 tables (the summary says 34). `customers` and `customer_products` are added because `customer_id` has no owning table. Total: 40.
3. **Phase 4.** Edge data contracts, the process knowledge graph, ML defect classification, virtual metrology, cleanliness analytics, customer views and evidence packs, and multi-site capacity pooling are specified now and marked Phase 4. They are not built in v1.0 until a new ADR opens Phase 4.
4. **Dependencies.** PCA and PLS need a library ADR before they are added. Autoencoder models and the voice transcription provider each need their own ADR. Autoencoders are Phase 4.
5. **Golden profiles.** A golden profile proposes centerlines and limits that take effect only through an approved `golden_profile_approval` request. `spc_service` keeps calculating control limits from the actual process.
6. **Duplicates.** FR-CAPX-03 restates FR-CAP-05 and FR-GOVX-09 restates FR-GLD-04; both IDs are kept and mapped to one implementation. `effectiveness_service` wraps `kpi_test_service` and adds the `inconclusive` result.
7. **Engineering change proposals.** An ECP is a record decided by an `ApprovalRequest` of action type `process_change`. New action types: `monitoring_model_approval`, `classification_model_approval`, `vm_model_approval`, `golden_profile_approval`, `transfer_apply`, `capacity_plan_freeze`, `evidence_pack_export`.
8. **Glossary.** `Investigation` becomes a problem-solving effort using DMAIC, 8-Step or A3.
9. **Customer access.** Customer-scoped data needs both customer authorization and site access.
10. **Placement.** Each v1.1 item goes in the spec that owns its domain and dependencies. The package's roadmap phase is recorded as metadata.

**Spec placement.** FR-CAPX (except 04) extends spec 03. Lesson reuse, drafts and the investigation timeline extend spec 04. 8-Step and A3, pattern detection, corrective-action drafts, shift visibility, effectiveness, bottleneck-to-project, knowledge gaps, voice capture and procedure impact extend spec 05. ECPs and the new action types extend spec 06. New spec 08 holds groups A and B. New spec 09 holds group F. New spec 10 holds group G.

**Consequences.**
- Existing requirement and acceptance IDs are unchanged. New requirements are appended.
- New backend apps `process_control`, `golden_profiles` and `customer_quality`, and new routes `/process-monitoring`, `/golden-profiles`, `/transfers`, `/customer-quality`, `/problem-solving` and `/knowledge/gaps`, are added to steering and the phase-scope policy.
- Spec 00 is not affected.

---

## ADR-008 â€” axe-core and vitest-axe for automated accessibility checks

- **Status:** proposed
- **Date:** 2026-12-23
- **Needed by:** tasks 15 and 19.3

**Context.** Requirement 9.9 needs automated WCAG 2.1 AA checks on the shell pages. The frontend test runner is Vitest with React Testing Library (ADR-003, ADR-006), which has no accessibility checker.

**Decision.** Use `axe-core` with `vitest-axe` inside the Vitest and React Testing Library tests, configured for WCAG 2.1 AA rules.

**Consequences.**
- New frontend dev dependencies: `axe-core` and `vitest-axe`, each pinned to an exact version.
- The checks run as part of `npm test`.
- `@hookform/resolvers` (pinned) connects React Hook Form to Zod, the pairing named in `09-frontend-nextjs.md`.
- Automated checks catch only a subset of WCAG issues, so manual review is still needed.

---

## ADR-011 â€” Frontend session proxy route

- **Status:** accepted (user-approved in task 16.1)
- **Date:** 2026-12-24
- **Needed by:** tasks 16.1, 16.2

**Context.** Tokens are stored in httpOnly, Secure, SameSite=Strict cookies and browser code never reads them (Requirement 9.2). TanStack Query hooks run in the browser, so they cannot attach the `Authorization: Bearer` header the backend requires.

**Decision.** Add a same-origin Next.js route handler at `frontend/src/app/api/proxy/[...path]/route.ts`. It reads the access cookie, forwards the request to `${API_BASE_URL}/<path>/` with the Bearer header, and on a backend 401 calls `/auth/refresh/` once, rewrites the cookies and retries the original request once. If refresh fails it clears both cookies and returns the 401. It forwards only to the configured base URL, rejects unsafe path segments, and does not proxy `auth/login` (the login server action in 16.2). The browser `apiClient` calls only `/api/proxy/`. `API_BASE_URL` already exists in `.env.example` and is reused.

**Alternatives rejected.**
- Server-only `apiClient`: server components cannot set refreshed cookies, and client-side hooks could not use it.
- Backend cookie authentication: changes the backend, CORS and CSRF handling, which is outside spec 00's agreed design (ADR-002).

**Consequences.**
- This is a frontend route, not a backend endpoint, so the closed inventory in `06-api-contracts.md` is unchanged.
- The proxy is a second hop on every browser API call.
- Authorization stays server-side in the backend (Requirement 9.3).

---

## ADR-012 â€” Next 16 proxy file convention for route protection

- **Status:** accepted (user-approved in task 16.2)
- **Date:** 2026-12-24
- **Needed by:** task 16.2
- **Relates to:** ADR-005

**Context.** ADR-005 and the spec name `frontend/src/middleware.ts` for redirecting visitors without a session cookie to `/login`. Next.js 16.5.3 deprecated the `middleware` file convention and renamed it `proxy`; the build prints a deprecation warning for `middleware.ts`.

**Decision.** Use `frontend/src/proxy.ts`, exporting a `proxy` function and the same `config.matcher`. Behaviour is unchanged. It is hand-renamed, without the Next codemod (R-01). It is Next's route-protection proxy and is distinct from the API session proxy in `src/app/api/proxy/` and `src/services/proxy.ts` (ADR-011).

**Consequences.**
- References to `middleware.ts` in the spec for 16.2 are superseded by `proxy.ts`. ADR-005's wording "Next.js middleware" means this file.
- The login server action reaches the backend through `src/services/auth.ts`, so `services/` stays the only caller of `fetch`.

---

## ADR-013 â€” Data source changes return 409 `approval_required` until spec 06

- **Status:** accepted (user-approved resolution of the spec 01 review)
- **Date:** 2026-12-24
- **Needed by:** spec 01 tasks for the Data Source Registry (Requirement 7.6)
- **Relates to:** ADR-007 (approvals arrive with spec 06), R-04, R-07

**Context.** Requirement 7.6 says enabling a non-file Data_Source or changing a Priority_Rank creates a pending Approval_Request. `ApprovalRequest` is delivered by spec 06, which comes after spec 01 in the build order (R-07), so spec 01 cannot create one.

**Decision.** In spec 01, a request to enable a non-file Data_Source (a Source_Type other than csv, excel or manual) or to change a Priority_Rank is rejected with HTTP 409 and error code `approval_required` in a Controlled_Error_Response. Nothing is applied, and one AuditLog row records the attempt (action `data_source.change_blocked`, with the requested values). Spec 06 replaces the 409 with creation of a pending `ApprovalRequest` of Action_Type `data_source_change`, and applies the change only after approval. Requirement 7.6 is not rewritten; a note under it points here (requirements are approved, R-18 style append-only).

**Consequences.**
- In spec 01 no non-file Data_Source can be enabled and no Priority_Rank can change through the API. Ranks are set when a Data_Source is created. Mock connector syncs therefore run only on sources enabled by service-level tests until spec 06 lands.
- Spec 06 must remove the 409 path in the Data Source service and add the approval flow. A note is appended to `.kiro/specs/06-approvals-governance/requirements.md`.
- No agent can enable a source or change a rank (R-04, T8).

---

## ADR-014 â€” Endpoints added for spec 01

- **Status:** accepted (user-approved resolution of the spec 01 review)
- **Date:** 2026-12-24
- **Needed by:** spec 01 endpoint tasks (R-17.2)
- **Relates to:** ADR-004 (same pattern for `POST /production/workstations/`), ADR-007

**Context.** The closed endpoint list in `.kiro/steering/06-api-contracts.md` lacks endpoints that the approved spec 01 requirements need. Each addition below is the smallest set that satisfies a stated requirement (R-10). No existing contract line changes.

**Decision.** Add these endpoints in the section `## Added by ADR-014 (spec 01)` of `06-api-contracts.md`:

| Endpoint | Needed by |
|---|---|
| `GET, POST /production/products/` | 1.1, 1.2 (create a Product; list Products so orders can name one) |
| `GET, POST /production/product-families/` | 1.1 (the optional Product_Family must be creatable) |
| `POST /production/orders/` | 1.3 (the contract has only `GET`) |
| `GET /production/imports/` | 13.1 (Import_Run history for a Site) |
| `GET /production/records/{record_type}/{id}/` | 5.4 (current revision and number of earlier revisions) |
| `GET /production/records/{record_type}/{id}/lineage/` | 6.2 (Lineage_Record of a Manufacturing_Record) |
| `GET /production/data-quality/` | 11.1 (counts per record type for a Site and period) |
| `GET, POST /production/units/` | 12.1, 3.6 (define Unit_Definitions; row validation needs them) |
| `POST /production/metrics/` | 12.3, 12.4 (the contract has only `GET /production/metrics/`) |

**URL pattern for records.** `{record_type}` is one of `production`, `defect`, `inspection`, `measurement`, `downtime`, `capacity-input`, and `{id}` is the stable `record_key` shared by all revisions of one record. A generic pair of endpoints serves all six types. Six per-type pairs would add twelve contract lines for identical behavior, and the existing `/quality/defects/` and `/quality/inspections/` entries are list and create endpoints that stay as they are. The generic pair sits under `/production/` because all record types share one revision and lineage design.

**Reuse of an existing line.** `GET /production/metrics/` is read as the list of process metric definitions (Requirement 12.3), because spec 01 stores no other metric data. Measured KPI values come from analytics in spec 02. Only `POST /production/metrics/` is new.

**Not added.** No endpoint to withdraw or correct a record (corrections arrive through imports; withdrawal is a service function, Requirement 5.3), no equipment endpoint (equipment is resolved by code at import), no `POST /quality/inspections/` implementation beyond the existing contract line (not needed by any spec 01 requirement), and no endpoint to download an uploaded file.

**Consequences.** `06-api-contracts.md` is updated in the same change as this ADR. Each endpoint task checks its route against that file. Frontend sub-routes `/production/imports` and `/production/data-quality` are not new top-level routes (see ADR-016).

---

## ADR-015 â€” Dependencies for spec 01: openpyxl, django-storages with boto3, ClamAV

- **Status:** accepted for openpyxl, django-storages, boto3 and the ClamAV daemon image (user-approved). Proposed for the object storage server image, which needs user confirmation (see below).
- **Date:** 2026-12-24
- **Needed by:** spec 01 tasks for storage, scanning and Excel parsing (R-01)
- **Style:** same as ADR-003, ADR-006 and ADR-008. Exact pins below were looked up on 2026-12-24 and are installed and verified by the task that adds them.

**Context.** Requirement 2 needs Excel parsing, object storage for uploaded files and malware scanning. None of the current dependencies provide them.

**Decision.**
1. **Excel parsing:** `openpyxl==3.1.5` (backend runtime). It reads `.xlsx` only, in read-only mode with cached values (`data_only=True`). Legacy `.xls` files are rejected by content check.
2. **Object storage client:** `django-storages[s3]==1.14.6` and `boto3==1.45.7` (backend runtime). A named storage `import_files` in Django `STORAGES` points at an S3-compatible bucket. Settings come from environment variables (R-16): `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_BUCKET_NAME`, `S3_QUARANTINE_BUCKET_NAME`, `S3_REGION_NAME`. `.env.example` lists them with placeholders. The task that adds them pins the transitive packages `botocore` and `s3transfer` if the dependency-pins check requires it.
3. **S3-compatible server for Docker Compose:** the user accepted MinIO. **Finding:** the `minio/minio` and `minio/mc` repositories were withdrawn from Docker Hub in 2026 and the upstream community edition is source-only, so `minio/minio` cannot be pulled. Proposed replacement: `pgsty/silo:RELEASE.2026-12-16T00-00-00Z`, a community-maintained fork of the MinIO server that keeps the S3 API, the `MINIO_*` variables and the `/minio/health/live` route. This replacement needs the user's confirmation before the Compose task runs. The decision to use S3-compatible storage does not change.
4. **Malware scanning:** the `clamav/clamav:1.5.5-debian` image (clamd listening on TCP 3310, signatures preloaded) and a small in-repo client over clamd's `INSTREAM` protocol. No Python client package is added.
5. **Scanner interface.** `apps/production/ingestion/scanner.py` defines a `Scanner` protocol with one method, `scan(stream) -> ScanResult`. `ClamdScanner` implements it. Settings choose the class by dotted path (`IMPORT_SCANNER_CLASS`). Tests use a `FakeScanner` that flags content containing the EICAR test string, so no test needs ClamAV. A scanner error (daemon down, timeout) never counts as clean: the Import_Run fails and nothing is parsed.

**CI.** The backend CI job runs with the fake scanner and Django's `InMemoryStorage` for `import_files`, so it needs neither ClamAV nor an S3 server. `INSTREAM` framing is unit-tested against a small in-process TCP server that speaks the clamd reply format. An optional manual check runs the Compose stack (`docker compose up clamav storage`) and uploads the EICAR file. ClamAV is not started in CI because its signature download is large and slow.

**Consequences.**
- `backend/requirements/base.txt` gains `openpyxl`, `django-storages[s3]` and `boto3`. `docker-compose.yml` gains `storage` and `clamav` services and a volume for each. `.env.example` gains the variables above.
- Compatibility risk: `django-storages` 1.14.6 lists Django up to 5.1 in its classifiers, and the project runs Django 6.1.4. The first task that installs it must run `manage.py check` and the S3 storage import and stop and ask if it fails.
- `defusedxml` is not added. openpyxl documents it as protection against XML entity expansion in untrusted `.xlsx` files. Spec 01 limits compressed size, total uncompressed size and row count instead. Whether to add `defusedxml` is an open question for the user.
- Quarantined files live in a second private bucket and are never read by the application after the move.

---

## ADR-016 â€” Spec 01 placement and record design

- **Status:** proposed
- **Date:** 2026-12-24
- **Needed by:** spec 01 design and tasks
- **Relates to:** ADR-001, ADR-007, ADR-013, ADR-014, R-02, R-06, R-07, R-15

**Context.** Spec 01 adds manufacturing records, imports, lineage and a Data Source Registry. The layout in `01-architecture.md` places Data Source endpoints under `/config/`, but the `configuration` app belongs to spec 07 and is blocked by the phase-scope policy (R-07). Several design choices are not fixed by the requirements.

**Decision.**
1. **Placement.** Models, services, serializers and tasks for products, orders, production, downtime and capacity input records, imports, lineage, units, metric definitions and Data Sources live in `apps/production`. Defects, inspection records, measurement records and equipment live in `apps/quality`, as the layout states. The Data Source endpoints keep their `/config/data-sources/` URLs, routed from `apps/production/urls.py`. Spec 07 may move the code to `apps/configuration` through its own ADR. Import code is a subpackage `apps/production/ingestion/`.
2. **No new tables.** Every table is already listed in `05-data-model.md`. The listed table `data_source_schedules` is not built, because no spec 01 requirement needs scheduling (R-10).
3. **Record revisions.** Every Manufacturing_Record table stores one row per revision with `record_key`, `revision` and `status` (`active` or `withdrawn`). The current revision is the row with the highest `revision` for a `record_key`. No revision row is ever updated or deleted. A correction or a withdrawal appends a row. The ORM blocks updates and deletes on every record table. A PostgreSQL trigger in a migration also blocks `UPDATE` and `DELETE` on `measurement_records` (Requirement 5.2). This is the only raw SQL, and it is inside a migration.
4. **Natural key.** Each record carries a deterministic `natural_key` hash of the fields that identify it (per record type, listed in the design). Equal natural keys at one Site mean "the same Manufacturing_Record" for corrections and for conflict resolution (Requirement 8).
5. **Direct Site column.** Each record also stores `site_id`, validated against the Site reached through its workstation or order line, to make scoping and counting cheap.
6. **Manual Data_Source.** Each Site also gets an enabled `manual` Data_Source on creation, because Requirement 4.9 stores defects with the `manual` Source_Type and a Lineage_Record needs a Data_Source. Requirement 7.2 names only csv and excel; the extra source does not weaken Requirement 7.3.
7. **Unique ranks.** `priority_rank` is unique per Site, so two sources never tie.
8. **R-02 boundary.** Unit conversion to the base unit and the data quality counts and ratio are deterministic storage-layer queries and one multiplication or division of stored integers and decimals. They are not statistics, and `apps/analytics_engine` is a spec 02 area that cannot be built yet (R-07). Requirement 11.3 also requires database queries. They live in `apps/production/services` and are tested against an independent brute-force count. No spec 01 code computes a mean, a deviation, a capability index or any other statistic.
9. **Frontend routes.** The import page and the data quality page are sub-routes `/production/imports` and `/production/data-quality`, following the precedent of `/admin/configuration`. Requirement 13.1 places the import page under `/production`. No top-level route is added.
10. **Parsing limits.** CSV is UTF-8 (BOM allowed). Excel is the first worksheet of an `.xlsx` file. Header is row 1. Defaults: 8 MiB file size (`IMPORT_MAX_UPLOAD_BYTES`), 100000 rows (`IMPORT_MAX_ROWS`), 5000 stored row errors (`IMPORT_MAX_ROW_ERRORS`). The size default keeps requests below the Next.js proxy body limit.
11. **Local time edge cases.** A timestamp without a timezone that falls in a DST gap or overlap in the Site's timezone is rejected as ambiguous (Requirement 3.5), instead of being guessed.
12. **Equipment.** Rows name equipment by code. The import service finds the `equipment` row for the Site and code or creates it. No equipment endpoint is added.

**Consequences.** Spec 07 inherits the Data Source code location and decides whether to move it. Spec 02 reads current revisions through the shared `current()` queryset. A later spec that needs scheduling adds `data_source_schedules` through its own ADR.

---

## ADR-017 — Object storage server image confirmed
- **Status:** accepted
- **Date:** 2026-12-24
- **Relates to:** ADR-015 (item 3)
**Context.** ADR-015 proposed pgsty/silo:RELEASE.2026-12-16T00-00-00Z as the S3-compatible server, because the minio/minio image was withdrawn from Docker Hub, and asked for user confirmation.
**Decision.** The user confirmed the image. Docker Compose uses exactly pgsty/silo:RELEASE.2026-12-16T00-00-00Z for the storage service. The tag was checked with docker manifest inspect and pulled on 2026-12-24.
**Consequences.** ADR-015 stays as written. Its open confirmation is closed by this entry.
---
## Backlog

Items noticed during work that are not in any task (R-10). Add them here instead of implementing them.

- **BL-001 Database-level append-only protection for `audit_logs`** (noticed in task 8.1, PR #15). The ORM blocks updates and deletes, but raw SQL with the application's database role could still change rows. Before production, add a PostgreSQL trigger that rejects `UPDATE` and `DELETE` on `audit_logs`, or revoke those privileges from the application role. Proposed home: spec 06 security baseline (Requirement 11). Needs a migration and a test that raw `UPDATE`/`DELETE` fail.
- **BL-002 Restrict `/api/schema/` outside development** (noticed in task 13, PR #29). The schema endpoint allows any caller with no authentication. Proposed home: spec 06 security baseline.
- **BL-003 Test for an expired refresh token** (Requirement 1.5; noticed in task 20, PR #41). No test covers the session ending when the refresh token has expired. Proposed home: next frontend spec.
- **BL-004 Test for the paginated response shape of `GET /production/lines/`** (Requirement 4.5; noticed in task 20, PR #41). Proposed home: next frontend spec.
- **BL-005 Keyboard tests beyond the shell and site selector** (Requirement 9.8; noticed in task 20, PR #41). Production and admin tables and the login form have no keyboard-operation tests. Proposed home: next frontend spec.
- **BL-006 Real-browser accessibility check** (noticed in task 19.3, PR #39). jsdom cannot evaluate colour contrast or the `html lang` attribute. A browser test runner would need its own ADR (R-01).
- **BL-007 Replace the create-next-app template at `/`** (noticed in tasks 17.1 and 18, PRs #33 and #38). `/` is not in the ADR-005 route list, so decide between a redirect to `/dashboard` and removing the route. Proposed home: spec 00 follow-up.
- **BL-008 Fetch all pages for sites, production lines, workstations and admin users** (noticed in tasks 16.1 and 19, PRs #32 and #39). The frontend reads only the first page (PAGE_SIZE 50), so larger lists are cut off. Proposed home: next frontend spec.
- **BL-009 Derive cookie max-age from the JWT lifetime environment variables** (noticed in task 16.1, PR #32). The ADR-002 defaults are hardcoded and drift if the lifetimes are changed. Proposed home: spec 00 follow-up.
- **BL-010 Skip retries on 4xx in production hooks** (noticed in task 19.1, PR #39). The hooks retry 403 responses before showing the not-authorized error; set `retry` to skip 4xx. Proposed home: next frontend spec.
- **BL-011 Move ESLint from 9.39.5 to 10.x** (noticed in task 15, PR #31). 9.39.5 is deprecated; upgrade once eslint-config-next supports 10.x. Proposed home: next frontend spec.
