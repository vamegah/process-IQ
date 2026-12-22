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

## Backlog

Items noticed during work that are not in any task (R-10). Add them here instead of implementing them.

_(empty)_
