# Architecture Decision Records — UCT ProcessIQ

ADRs are append-only (R-18). Never edit a past ADR. To change a decision, add a new ADR that supersedes the old one and reference it by number.

Statuses: `proposed`, `accepted`, `superseded by ADR-NNN`, `rejected`.

No dependency, endpoint, model or agent is added without an ADR here (R-01, AGENTS.md). Exact dependency versions are pinned when the environment is verified, not in these records.

---

## ADR-001 — Modular Django monolith, no microservices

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

## ADR-002 — Token authentication with djangorestframework-simplejwt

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

## ADR-003 — Property-based and frontend test tooling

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

## ADR-004 — Add POST /production/workstations/

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** task 12.3

**Context.** Requirement 5.1 lets a Manufacturing Engineer or Administrator create Workstations. The closed endpoint list in `.kiro/steering/06-api-contracts.md` has only `GET /production/workstations/`.

**Decision.** Add `POST /production/workstations/` to `06-api-contracts.md`. It uses the same site-scoped permission (`HasSiteRole`, Manufacturing Engineer or Administrator at the line's Site) and idempotency handling as `POST /production/lines/`.

**Consequences.**
- Task 12.3 updates `06-api-contracts.md` in the same change that builds the endpoint.
- No other endpoint is added.

---

## ADR-005 — Add the public /login route

- **Status:** proposed
- **Date:** 2026-12-21
- **Needed by:** tasks 15 and 16.2

**Context.** Requirement 9.2 redirects unauthenticated visitors to a login page using a server-side check. The fixed route list in `.kiro/steering/09-frontend-nextjs.md` has no login route.

**Decision.** Add a public `/login` route outside the authenticated layout. Next.js middleware redirects visitors without a session cookie to `/login`.

**Consequences.**
- Task 15 updates the route list in `09-frontend-nextjs.md`.
- `/login` is the only route that does not require authentication.

---

## ADR-006 — Confirm Vitest and React Testing Library as the frontend test runner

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

## ADR-007 — ERD v1.0 becomes the product baseline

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

## ADR-009 — Deactivated sites are hidden from users

- **Status:** proposed
- **Date:** 2026-12-22
- **Needed by:** task 7.2

**Context.** Task 7.1 counted a Site with `is_active` false as accessible because the requirements were silent. The user decided deactivated sites must be hidden.

**Decision.** A deactivated Site is not an Accessible_Site for any User (Requirement 3.6). Site lists exclude it and requests to its resources return 403, the same as any other inaccessible site. Assignments (UserSiteRole rows) are kept, so reactivating the site restores access.

**Consequences.** `accessible_site_ids` and `roles_at_site` filter on `site__is_active=True`. Reactivation needs no data migration.

---

## ADR-010 — ERD v1.1 additions and their conflict resolutions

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

## ADR-008 — axe-core and vitest-axe for automated accessibility checks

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

## ADR-011 — Frontend session proxy route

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

## ADR-012 — Next 16 proxy file convention for route protection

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
