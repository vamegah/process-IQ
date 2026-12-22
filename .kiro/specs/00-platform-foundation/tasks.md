# Implementation Plan

## Overview

This plan builds Milestone 1 (platform foundation) from `design.md`: documents and environment, the Django backend (accounts, organizations, audit log, production), then the Next.js shell. Each task names the files it may touch (R-20).

## Tasks

- [x] 1. Record decisions and project documents
  - Create `docs/DECISIONS.md` with ADR-001 (modular monolith), and ADR-002 to ADR-005 from the "Decisions to Record" table in `design.md`, each with status `proposed`, plus an empty "Backlog" section
  - Create `docs/GLOSSARY.md` from the canonical glossary in `00-product-truth.md` and the glossary in `requirements.md`
  - Create `docs/TRACEABILITY.md` with an empty table: acceptance criterion, task, test
  - Files: `docs/DECISIONS.md`, `docs/GLOSSARY.md`, `docs/TRACEABILITY.md`
  - _Requirements: 10.6, 10.7_

- [x] 2. Monorepo and Docker development environment
  - Create `docker-compose.yml` with `frontend`, `backend`, `celery-worker`, `postgres` (pgvector image, pinned tag) and `redis` (pinned tag) services; secrets come from `.env`
  - Create `.env.example` listing every variable the stack reads, with placeholder values only
  - Create `backend/Dockerfile`, `frontend/Dockerfile`, `.gitignore` (ignores `.env`, `.venv`, `node_modules`, `.next`) and `README.md` (start the stack, run the verification commands)
  - Files: `docker-compose.yml`, `.env.example`, `.gitignore`, `backend/Dockerfile`, `frontend/Dockerfile`, `README.md`
  - _Requirements: 10.7, 11.1, 11.3_

- [ ] 3. Django project, settings and shared backend code
- [x] 3.1 Create the Django project and pinned requirements
  - Create `backend/manage.py` and `backend/config/` (settings, urls, wsgi, celery app); settings read secrets and database settings from environment variables via python-dotenv
  - Set `USE_TZ = True`, `TIME_ZONE = "UTC"`, DRF defaults (JWT authentication class, `IsAuthenticated`, `PageNumberPagination`, django-filter, `OrderingFilter`), CORS and drf-spectacular
  - Create `backend/requirements/base.txt` and `dev.txt` with exact `==` pins for the packages named in the architecture document plus ADR-002 and ADR-003 packages; pytest and pytest-django config in `backend/pytest.ini`
  - Mount the API root at `/api/v1/`
  - Files: `backend/manage.py`, `backend/config/**`, `backend/requirements/**`, `backend/pytest.ini`
  - _Requirements: 10.1, 10.6, 11.2_

- [ ] 3.2 Implement shared backend building blocks
  - `backend/config/common/models.py`: abstract `TimeStampedModel` (UUID `id`, `created_at`, `updated_at`)
  - `backend/config/common/exceptions.py`: DRF exception handler that returns a Controlled_Error_Response for every error, with field messages in `details` for validation errors and no stack trace for 500
  - `backend/config/common/middleware.py`: request-id middleware that echoes or generates `X-Request-ID` on every response
  - Files: `backend/config/common/**`, `backend/config/settings*.py`
  - _Requirements: 6.3, 6.4, 10.2, 10.3, 10.5_

- [ ] 3.3 Write property test for error shape and request id
  - **Property 11: Error responses share one shape and carry a request id**
  - **Validates: Requirements 10.2, 10.3, 10.5**
  - Files: `backend/config/common/tests/**`

- [ ] 3.4 Implement the idempotency helper
  - `backend/config/common/idempotency.py`: for create POSTs with an `Idempotency-Key` header, store status and body per user in Redis for 24 hours and replay the stored response on repeats, even when the body differs
  - Unit tests with a fake cache
  - Files: `backend/config/common/idempotency.py`, `backend/config/common/tests/**`
  - _Requirements: 4.6_

- [ ] 4. Checkpoint
  - Run `python manage.py check` and `python -m pytest -q`; ask the user if anything is unclear before continuing

- [ ] 5. Accounts: User and Role models
- [ ] 5.1 Create the custom User model and Role model
  - `User` with email as the unique login field, `full_name`, `is_active`; set `AUTH_USER_MODEL = "accounts.User"` before the first migration
  - `Role` with a data migration that creates the six fixed Roles
  - Read-only-safe Django admin registration
  - Files: `backend/apps/accounts/**`, `backend/config/settings*.py`
  - _Requirements: 2.2, 6.4_

- [ ] 6. Organizations: Organization, Site, Department
- [ ] 6.1 Create the hierarchy models and migrations
  - `Organization`, `Site` (IANA timezone validated, unique per organization), `Department` (unique per site), all with `on_delete=PROTECT`
  - Update `05-data-model.md` only if a table name differs from its list (R-06)
  - Files: `backend/apps/organizations/**`
  - _Requirements: 6.1, 6.2, 6.3, 6.4_

- [ ] 7. Accounts: site roles and permissions
- [ ] 7.1 Create UserSiteRole and the site scope helpers
  - `UserSiteRole` (user, site, role), unique per triple
  - `apps/accounts/scoping.py`: `accessible_site_ids(user)` and `roles_at_site(user, site)`
  - Files: `backend/apps/accounts/**`
  - _Requirements: 3.1, 3.5_

- [ ] 7.2 Implement the HasSiteRole permission class
  - `apps/accounts/permissions.py`: resolve the site on the server (object, `site_id` query, or parent named in the body), return 403 for an inaccessible site or a missing role from the view's `required_roles` for the method
  - Unit tests for each resolution path
  - Files: `backend/apps/accounts/permissions.py`, `backend/apps/accounts/tests/**`
  - _Requirements: 3.2, 3.3, 3.4, 3.5_

- [ ] 8. Audit log
- [ ] 8.1 Create the AuditLog model and record_event service
  - `AuditLog` with nullable `actor`, `action`, `resource_type`, `resource_id`, server-set UTC `timestamp`, JSON `metadata`
  - `save()` raises for existing rows, `delete()` raises, queryset `update()` and `delete()` raise; read-only admin
  - `apps/audit_logs/services.py`: `record_event(actor, action, resource_type, resource_id, metadata)`
  - Example test `test_audit_log_immutable`
  - Files: `backend/apps/audit_logs/**`
  - _Requirements: 7.4, 7.5_

- [ ] 9. Authentication and user endpoints
- [ ] 9.1 Implement login, refresh and logout
  - Add simplejwt and its blacklist app (ADR-002); update `05-data-model.md` with the two blacklist tables (R-06)
  - `POST /auth/login/` by email and password; identical 401 `invalid_credentials` body for unknown email, wrong password and inactive account
  - `POST /auth/refresh/` (401 `invalid_refresh_token` when expired, invalid or blacklisted) and `POST /auth/logout/` (blacklists the refresh token)
  - Login success and failure call `record_event()`; the failure row stores the email and reason, never the password
  - Example tests `test_auth_login_success`, `test_auth_login_failure`, `test_auth_inactive_user`, `test_refresh_and_logout`
  - Files: `backend/apps/accounts/**`, `backend/config/settings*.py`, `backend/config/urls.py`, `.kiro/steering/05-data-model.md`
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 7.1, 7.2_

- [ ] 9.2 Write property test for login failures
  - **Property 10: Login failures reveal nothing**
  - **Validates: Requirements 1.2, 1.3, 7.2**
  - Files: `backend/apps/accounts/tests/**`

- [ ] 9.3 Implement user and role endpoints
  - `GET /users/me/` (id, email, full name, UserSiteRole assignments), `GET /roles/`
  - `GET /users/`: only users with a role at sites where the caller is Administrator; 403 when the caller is Administrator nowhere
  - Files: `backend/apps/accounts/**`
  - _Requirements: 2.1, 2.2, 2.3, 2.4_

- [ ] 10. Site list endpoint
- [ ] 10.1 Implement GET /sites/
  - Returns exactly the caller's Accessible_Sites, paginated
  - Example test `test_site_scoping_list`
  - Files: `backend/apps/organizations/**`
  - _Requirements: 3.1_

- [ ] 10.2 Write property test for the site list
  - **Property 1: Site list equals accessible sites**
  - **Validates: Requirements 3.1**
  - Files: `backend/apps/organizations/tests/**`

- [ ] 11. Checkpoint
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [ ] 12. Production lines and workstations
- [ ] 12.1 Create the ProductionLine and Workstation models
  - `ProductionLine` (site, department, name, status) with department/site match in `clean()`; `Workstation` (production_line, name, sequence, status) with positive `sequence` unique per line; `on_delete=PROTECT`
  - Files: `backend/apps/production/**`
  - _Requirements: 4.1, 5.1, 6.1_

- [ ] 12.2 Implement production services
  - `apps/production/services.py`: create and update functions that validate invariants and call `record_event()` in the same transaction; delete functions that turn `ProtectedError` into a 409 `protected` error listing the blocking records
  - Example test `test_workstation_protect_on_delete`
  - Files: `backend/apps/production/**`
  - _Requirements: 5.5, 7.3_

- [ ] 12.3 Implement the line and workstation endpoints
  - `GET, POST /production/lines/` and `GET, POST /production/workstations/` with `HasSiteRole` (POST requires Manufacturing Engineer or Administrator at the site), idempotency, pagination, filtering and sorting; workstations ordered by `sequence`
  - Add `POST /production/workstations/` to `06-api-contracts.md` (ADR-004)
  - Example tests `test_production_line_create`, `test_department_site_mismatch`, `test_workstation_sequence_required`, `test_site_scoping_403`
  - Files: `backend/apps/production/**`, `backend/config/urls.py`, `.kiro/steering/06-api-contracts.md`
  - _Requirements: 3.2, 3.3, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 5.1, 5.2, 5.3, 5.4_

- [ ] 12.4 Write property test for cross-site access
  - **Property 2: Cross-site access is forbidden, not empty**
  - **Validates: Requirements 3.2, 3.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.5 Write property test for list scoping
  - **Property 3: List results stay inside accessible sites**
  - **Validates: Requirements 4.4, 5.4**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.6 Write property test for per-site roles
  - **Property 4: The role at the resource's site decides**
  - **Validates: Requirements 3.5, 4.1, 4.2, 5.1**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.7 Write property test for idempotent creates
  - **Property 5: Idempotent creates**
  - **Validates: Requirements 4.6**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.8 Write property test for hierarchy invariants
  - **Property 6: Hierarchy invariants hold**
  - **Validates: Requirements 4.3, 5.2, 5.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.9 Write property test for protected deletion
  - **Property 7: Protected deletion reports its blockers**
  - **Validates: Requirements 5.5**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.10 Write property test for keys and timestamps
  - **Property 8: Stored records have UUID keys and UTC timestamps**
  - **Validates: Requirements 4.1, 6.3, 6.4, 7.4**
  - Files: `backend/apps/production/tests/**`

- [ ] 12.11 Write property test for the audit log
  - **Property 9: Audit log is append-only and complete**
  - **Validates: Requirements 7.3, 7.5**
  - Files: `backend/apps/production/tests/**`

- [ ] 13. OpenAPI schema
  - Serve the schema at `/api/schema/`; annotate every view with drf-spectacular
  - Example test `test_schema_lists_endpoints` checks every endpoint of this milestone is in the schema
  - Files: `backend/config/urls.py`, `backend/apps/accounts/**`, `backend/apps/organizations/**`, `backend/apps/production/**`
  - _Requirements: 10.4_

- [ ] 14. Checkpoint
  - Run all backend verification commands; ask the user if anything is unclear before continuing

- [ ] 15. Frontend project setup
  - Create the Next.js App Router project in `frontend/` with TypeScript, Tailwind CSS and ESLint, using a pinned create-next-app version and exact versions in `package.json`
  - Add TanStack Query, Zustand, React Hook Form, Zod, Vitest, React Testing Library and fast-check (ADR-003) at exact versions; add `test` script
  - Add `/login` to the route list in `09-frontend-nextjs.md` (ADR-005)
  - Files: `frontend/**` (project files only, no feature code), `.kiro/steering/09-frontend-nextjs.md`
  - _Requirements: 9.1_

- [ ] 16. Frontend API client, session and route protection
- [ ] 16.1 Implement the API client and query setup
  - `src/services/apiClient.ts`: the only `fetch` caller; adds the access token, maps Controlled_Error_Response to a typed error, retries once through `/auth/refresh/` on 401
  - `src/hooks/`: TanStack Query provider and hooks for `/users/me/`, `/sites/`; `src/stores/`: Zustand store for the selected site; `src/types/`: API types
  - Files: `frontend/src/services/**`, `frontend/src/hooks/**`, `frontend/src/stores/**`, `frontend/src/types/**`
  - _Requirements: 1.1, 3.1, 8.6_

- [ ] 16.2 Implement login and route protection
  - `src/app/login/`: login form (React Hook Form + Zod) and server action that stores tokens in httpOnly, Secure, SameSite=Strict cookies
  - `src/middleware.ts`: redirect to `/login` when no session cookie is present
  - Files: `frontend/src/app/login/**`, `frontend/src/middleware.ts`
  - _Requirements: 1.1, 1.2, 9.2_

- [ ] 17. Application shell and shared components
- [ ] 17.1 Implement layout, navigation and site selector
  - `src/components/layout/`: app shell, navigation entries for `/dashboard`, `/production`, `/admin`, site selector bound to the store
  - Files: `frontend/src/components/layout/**`, `frontend/src/components/navigation/**`, `frontend/src/app/layout.tsx`
  - _Requirements: 8.6, 9.1_

- [ ] 17.2 Implement shared state components and the illustrative data badge
  - `src/components/common/`: loading, empty and error state components; `IllustrativeDataBadge`; KPI tile with a `source` prop of `"records"` or `"demo"`
  - Files: `frontend/src/components/common/**`
  - _Requirements: 8.2, 8.3, 8.4, 8.5, 9.4_

- [ ] 17.3 Write property test for demonstration labels
  - **Property 12: Demonstration values are always labeled**
  - **Validates: Requirements 8.5**
  - Files: `frontend/src/components/common/**`, `frontend/tests/**`

- [ ] 18. Dashboard route
  - `src/app/dashboard/`: selected site and four KPI tiles; demo values in one file marked `// DEMO_DATA`, each tile labeled; loading, error and no-site empty states
  - Example tests `test_dashboard_loading_state`, `test_dashboard_illustrative_label`
  - Files: `frontend/src/app/dashboard/**`, `frontend/tests/**`
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [ ] 19. Production and admin routes
- [ ] 19.1 Implement the production route
  - `src/app/production/` and `src/features/production/`: lines and workstations for the selected site with loading, empty and error states; 403 shows a "not authorized for this site" error
  - Example test `test_production_empty_state`
  - Files: `frontend/src/app/production/**`, `frontend/src/features/production/**`, `frontend/tests/**`
  - _Requirements: 9.4, 9.5, 9.6_

- [ ] 19.2 Implement the admin route
  - `src/app/admin/`: user list from `GET /users/`; a 403 from the backend renders the error state
  - Files: `frontend/src/app/admin/**`, `frontend/tests/**`
  - _Requirements: 2.3, 2.4, 9.3, 9.4_

- [ ] 20. Traceability and final verification
  - Fill `docs/TRACEABILITY.md`: every acceptance criterion mapped to its task and test
  - Run every command in `03-verification.md` and report in the required format; confirm the Docker Compose stack starts and migrations apply
  - Files: `docs/TRACEABILITY.md`
  - _Requirements: 10.4, 11.2_

## Notes

- Work tasks top to bottom (R-19). The dependency graph below is strictly sequential for that reason, so there is one task per wave.
- Before marking a task done, run the `03-verification.md` commands that apply and report them in the required format (R-09). Commands that cannot run yet (for example frontend checks before task 15) are reported as `not verified`.
- Property tests use Hypothesis (backend) and fast-check (frontend) with at least 100 examples each, tagged `# Feature: 00-platform-foundation, Property N: <title>`.
- ADR-002 to ADR-005 must exist in `docs/DECISIONS.md` (task 1) before the tasks that depend on them start. Dependencies are pinned exactly; the dependency-pins hook rejects loose versions.
- Anything missing that is not in a task goes to the Backlog in `docs/DECISIONS.md`, not into code (R-10).

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2"] },
    { "id": 2, "tasks": ["3.1"] },
    { "id": 3, "tasks": ["3.2"] },
    { "id": 4, "tasks": ["3.3"] },
    { "id": 5, "tasks": ["3.4"] },
    { "id": 6, "tasks": ["4"] },
    { "id": 7, "tasks": ["5.1"] },
    { "id": 8, "tasks": ["6.1"] },
    { "id": 9, "tasks": ["7.1"] },
    { "id": 10, "tasks": ["7.2"] },
    { "id": 11, "tasks": ["8.1"] },
    { "id": 12, "tasks": ["9.1"] },
    { "id": 13, "tasks": ["9.2"] },
    { "id": 14, "tasks": ["9.3"] },
    { "id": 15, "tasks": ["10.1"] },
    { "id": 16, "tasks": ["10.2"] },
    { "id": 17, "tasks": ["11"] },
    { "id": 18, "tasks": ["12.1"] },
    { "id": 19, "tasks": ["12.2"] },
    { "id": 20, "tasks": ["12.3"] },
    { "id": 21, "tasks": ["12.4"] },
    { "id": 22, "tasks": ["12.5"] },
    { "id": 23, "tasks": ["12.6"] },
    { "id": 24, "tasks": ["12.7"] },
    { "id": 25, "tasks": ["12.8"] },
    { "id": 26, "tasks": ["12.9"] },
    { "id": 27, "tasks": ["12.10"] },
    { "id": 28, "tasks": ["12.11"] },
    { "id": 29, "tasks": ["13"] },
    { "id": 30, "tasks": ["14"] },
    { "id": 31, "tasks": ["15"] },
    { "id": 32, "tasks": ["16.1"] },
    { "id": 33, "tasks": ["16.2"] },
    { "id": 34, "tasks": ["17.1"] },
    { "id": 35, "tasks": ["17.2"] },
    { "id": 36, "tasks": ["17.3"] },
    { "id": 37, "tasks": ["18"] },
    { "id": 38, "tasks": ["19.1"] },
    { "id": 39, "tasks": ["19.2"] },
    { "id": 40, "tasks": ["20"] }
  ]
}
```
