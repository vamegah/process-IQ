# Implementation Plan

## Overview

This plan builds spec 00 (platform foundation) from `design.md` under ERD v1.0 (ADR-007). Tasks 1, 2, 3.1 and 3.2 are merged on `main` and stay done. The remaining tasks finish the shared backend, build accounts, organizations, audit log and production, then the Next.js shell. Each task names the files it may touch (R-20).

## Tasks

- [x] 1. Record decisions and project documents
  - Create `docs/DECISIONS.md` with ADR-001 to ADR-005 as proposed and an empty Backlog section
  - Create `docs/GLOSSARY.md` and `docs/TRACEABILITY.md`
  - Files: `docs/DECISIONS.md`, `docs/GLOSSARY.md`, `docs/TRACEABILITY.md`
  - _Requirements: 10.6, 10.7_

- [x] 2. Monorepo and Docker development environment
  - `docker-compose.yml` with frontend, backend, celery-worker, postgres and redis; `.env.example`; Dockerfiles; `.gitignore`; README
  - Files: `docker-compose.yml`, `.env.example`, `.gitignore`, `backend/Dockerfile`, `frontend/Dockerfile`, `README.md`
  - _Requirements: 10.7, 11.1, 11.3_

- [x] 3. Django project, settings and shared backend code
- [x] 3.1 Create the Django project and pinned requirements
  - Django project, settings from environment variables, DRF defaults, `/api/v1/` root, pinned `base.txt` and `dev.txt`, pytest config
  - Files: `backend/manage.py`, `backend/config/**`, `backend/requirements/**`, `backend/pytest.ini`
  - _Requirements: 10.1, 10.6, 11.2_

- [x] 3.2 Implement shared backend building blocks
  - `TimeStampedModel`, DRF exception handler, request-id middleware, with tests
  - Files: `backend/config/common/**`, `backend/config/settings*.py`
  - _Requirements: 6.3, 6.4, 10.2, 10.3, 10.5_

- [x] 3.3 Return the error shape for requests that never reach a DRF view
  - `backend/config/common/error_views.py`: `bad_request`, `permission_denied`, `page_not_found` and `server_error` views returning a Controlled_Error_Response as JSON (`bad_request`, `permission_denied`, `not_found`, `server_error`), with no stack trace
  - Wire them as `handler400`, `handler403`, `handler404` and `handler500` in `backend/config/urls.py`
  - Example test `test_unmatched_path_error_shape` for an unmatched `/api/v1/` path and a disallowed host
  - Files: `backend/config/common/**`, `backend/config/urls.py`
  - _Requirements: 10.2, 10.3_

- [x] 3.4 Write property test for error shape and request id
  - **Property 11: Error responses share one shape and carry a request id**
  - Generate paths (matched and unmatched), methods, bodies and incoming `X-Request-ID` values
  - **Validates: Requirements 10.2, 10.3, 10.5**
  - Files: `backend/config/common/tests/**`

- [x] 3.5 Implement the idempotency helper
  - `backend/config/common/idempotency.py`: for create POSTs with an `Idempotency-Key` header, store status and body per user and key in the cache for 24 hours and replay the stored response on repeats, even when the body differs
  - Unit tests with Django's local-memory cache
  - Files: `backend/config/common/idempotency.py`, `backend/config/common/tests/**`
  - _Requirements: 4.6_

- [x] 3.6 Add the environment guard and rate-limiting configuration
  - `backend/config/settings.py`: read `PROCESSIQ_ENVIRONMENT` (local, development, staging, production; anything else raises `ImproperlyConfigured`) and `PROCESSIQ_LOCAL_IDP_ENABLED` (default true outside production, false in production); raise `ImproperlyConfigured` naming both settings when production and the local IdP are both set
  - Add DRF `ScopedRateThrottle` settings with a `login` scope from `LOGIN_THROTTLE_RATE` (default `10/min`); check that 429 responses keep `Retry-After` and use code `throttled`
  - Add the three variables to `.env.example`
  - Example tests `test_production_env_refuses_local_idp` and a missing-secret startup test, importing settings in a subprocess with controlled environment variables
  - Files: `backend/config/settings.py`, `backend/config/settings_test.py`, `backend/config/common/tests/**`, `.env.example`
  - _Requirements: 1.9, 10.6, 10.8_

- [x] 4. Checkpoint
  - Run `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python -m pytest -q`; ask the user if anything is unclear before continuing

- [x] 5. Accounts: User and Role models
- [x] 5.1 Create the custom User model and Role model
  - Before starting: ask the user to approve resetting the dev Postgres volume with `docker compose down -v`, because the dev database already has Django's default user table
  - `User` with email as the unique login field, `full_name`, `is_active`; set `AUTH_USER_MODEL = "accounts.User"` before the first migration
  - `Role` with a data migration that creates the twelve ERD roles
  - Read-only-safe Django admin registration
  - Example test `test_roles_are_twelve`
  - Files: `backend/apps/accounts/**`, `backend/config/settings*.py`
  - _Requirements: 2.2, 6.4_

- [x] 6. Organizations: Organization, Site, Department
- [x] 6.1 Create the hierarchy models and migrations
  - `Organization`, `Site` (IANA timezone validated, unique per organization), `Department` (unique per site), all with `on_delete=PROTECT`
  - Example tests for an invalid timezone and `test_multiple_organizations`
  - Files: `backend/apps/organizations/**`, `backend/config/settings*.py`
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 7. Accounts: site roles and permissions
- [x] 7.1 Create UserSiteRole and the site scope helpers
  - `UserSiteRole` (user, site, role), unique per triple
  - `apps/accounts/scoping.py`: `accessible_site_ids(user)` and `roles_at_site(user, site)`
  - Files: `backend/apps/accounts/**`
  - _Requirements: 3.1, 3.5_

- [x] 7.2 Implement the HasSiteRole permission class
  - `apps/accounts/permissions.py`: resolve the site on the server (object, `site_id` query, or parent named in the body); return 403 for an inaccessible site or a missing role from the view's `required_roles` for the method
  - Unit tests for each resolution path
  - Exclude deactivated Sites in `apps/accounts/scoping.py` (`accessible_site_ids`, `roles_at_site`) with tests (Requirement 3.6, ADR-009)
  - Files: `backend/apps/accounts/permissions.py`, `backend/apps/accounts/scoping.py`, `backend/apps/accounts/tests/**`
  - _Requirements: 3.2, 3.3, 3.4, 3.5, 3.6_

- [x] 8. Audit log
- [x] 8.1 Create the AuditLog model and record_event service
  - `AuditLog` with nullable `actor`, `action`, `resource_type`, `resource_id`, server-set UTC `timestamp`, JSON `metadata`
  - `save()` raises for existing rows, `delete()` raises, queryset `update()` and `delete()` raise; read-only admin; no API write views
  - `apps/audit_logs/services.py`: `record_event(actor, action, resource_type, resource_id, metadata)`
  - Example test `test_audit_log_immutable`
  - Files: `backend/apps/audit_logs/**`, `backend/config/settings*.py`
  - _Requirements: 7.4, 7.5, 7.6_

- [x] 9. Authentication and user endpoints
- [x] 9.1 Implement login, refresh and logout
  - Add the simplejwt blacklist app (ADR-002); list its two tables in `05-data-model.md` (R-06)
  - `POST /auth/login/` by email and password, with the `login` throttle; identical 401 `invalid_credentials` body for unknown email, wrong password, inactive account and a disabled local IdP
  - `POST /auth/refresh/` (401 `invalid_refresh_token` when expired, invalid or blacklisted) and `POST /auth/logout/` (blacklists the refresh token)
  - Login success and failure call `record_event()`; the failure row stores the email and reason, never the password
  - Example tests `test_auth_login_success`, `test_auth_login_failure`, `test_auth_inactive_user`, `test_refresh_and_logout`, `test_unauthenticated_401`, `test_login_throttled`
  - Files: `backend/apps/accounts/**`, `backend/config/settings*.py`, `backend/config/urls.py`, `.kiro/steering/05-data-model.md`
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 7.1, 7.2, 10.8_

- [x] 9.2 Write property test for login failures
  - **Property 10: Login failures reveal nothing**
  - **Validates: Requirements 1.2, 1.3, 7.2**
  - Files: `backend/apps/accounts/tests/**`

- [x] 9.3 Write property test for Production login rejection
  - **Property 13: Production rejects every local login**
  - **Validates: Requirements 1.8**
  - Files: `backend/apps/accounts/tests/**`

- [x] 9.4 Implement user and role endpoints
  - `GET /users/me/` (id, email, full name, UserSiteRole assignments), `GET /roles/`
  - `GET /users/`: only users with a role at sites where the caller is Administrator; 403 when the caller is Administrator nowhere
  - Files: `backend/apps/accounts/**`, `backend/config/urls.py`
  - _Requirements: 2.1, 2.2, 2.3, 2.4_

- [x] 10. Site list endpoint
- [x] 10.1 Implement GET /sites/
  - Returns exactly the caller's Accessible_Sites, paginated
  - Example test `test_site_scoping_list`
  - Files: `backend/apps/organizations/**`, `backend/config/urls.py`
  - _Requirements: 3.1_

- [x] 10.2 Write property test for the site list
  - **Property 1: Site list equals accessible sites**
  - **Validates: Requirements 3.1**
  - Files: `backend/apps/organizations/tests/**`

- [x] 11. Checkpoint
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [x] 12. Production lines and workstations
- [x] 12.1 Create the ProductionLine and Workstation models
  - `ProductionLine` (site, department, name, status) with department/site match in `clean()`; `Workstation` (production_line, name, sequence, status) with positive `sequence` unique per line; `on_delete=PROTECT`
  - Files: `backend/apps/production/**`, `backend/config/settings*.py`
  - _Requirements: 4.1, 5.1, 6.1_

- [x] 12.2 Implement production services
  - `apps/production/services.py`: create and update functions that validate invariants and call `record_event()` in the same transaction; delete functions that turn `ProtectedError` into a 409 `protected` error listing the blocking records
  - Example test `test_workstation_protect_on_delete`
  - Files: `backend/apps/production/**`
  - _Requirements: 5.5, 7.3_

- [x] 12.3 Implement the line and workstation endpoints
  - `GET, POST /production/lines/` and `GET, POST /production/workstations/` with `HasSiteRole` (POST requires Manufacturing Engineer or Administrator at the site), idempotency, pagination, filtering and sorting; workstations ordered by `sequence`
  - Example tests `test_production_line_create`, `test_department_site_mismatch`, `test_workstation_sequence_required`, `test_site_scoping_403`
  - Files: `backend/apps/production/**`, `backend/config/urls.py`
  - _Requirements: 3.2, 3.3, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 5.1, 5.2, 5.3, 5.4_

- [x] 12.4 Write property test for cross-site access
  - **Property 2: Cross-site access is forbidden, not empty**
  - **Validates: Requirements 3.2, 3.3**
  - Files: `backend/apps/production/tests/**`

- [x] 12.5 Write property test for list scoping
  - **Property 3: List results stay inside the caller's scope**
  - **Validates: Requirements 2.3, 4.4, 5.4**
  - Files: `backend/apps/production/tests/**`, `backend/apps/accounts/tests/**`

- [x] 12.6 Write property test for per-site roles
  - **Property 4: The role at the resource's site decides**
  - **Validates: Requirements 3.5, 4.1, 4.2, 5.1**
  - Files: `backend/apps/production/tests/**`

- [x] 12.7 Write property test for idempotent creates
  - **Property 5: Idempotent creates**
  - **Validates: Requirements 4.6**
  - Files: `backend/apps/production/tests/**`

- [x] 12.8 Write property test for hierarchy invariants
  - **Property 6: Hierarchy invariants hold**
  - **Validates: Requirements 4.3, 5.2, 5.3**
  - Files: `backend/apps/production/tests/**`

- [x] 12.9 Write property test for protected deletion
  - **Property 7: Protected deletion reports its blockers**
  - **Validates: Requirements 5.5**
  - Files: `backend/apps/production/tests/**`

- [x] 12.10 Write property test for keys and timestamps
  - **Property 8: Stored records have UUID keys and UTC timestamps**
  - **Validates: Requirements 4.1, 6.3, 6.4, 7.4**
  - Files: `backend/apps/production/tests/**`

- [x] 12.11 Write property test for the audit log
  - **Property 9: Audit log is append-only and complete**
  - **Validates: Requirements 7.3, 7.5**
  - Files: `backend/apps/production/tests/**`

- [x] 13. OpenAPI schema and URL introspection
  - Serve the schema at `/api/schema/`; annotate every view with drf-spectacular
  - Introspection tests: `test_schema_lists_endpoints`, `test_every_view_has_permissions`, `test_no_audit_log_write_routes`, and a check that every API route is under `/api/v1/`
  - Files: `backend/config/urls.py`, `backend/config/common/tests/**`, `backend/apps/accounts/**`, `backend/apps/organizations/**`, `backend/apps/production/**`
  - _Requirements: 3.4, 7.6, 10.1, 10.4_

- [x] 14. Checkpoint
  - Run all backend verification commands; ask the user if anything is unclear before continuing

- [x] 15. Frontend project setup
  - Record ADR-008 (`axe-core` and `vitest-axe` for WCAG 2.1 AA checks) in `docs/DECISIONS.md`
  - Create the Next.js App Router project in `frontend/` with TypeScript, Tailwind CSS and ESLint, using a pinned create-next-app version and exact versions in `package.json`
  - Add TanStack Query, Zustand, React Hook Form, Zod, Vitest, React Testing Library, fast-check, `axe-core` and `vitest-axe` at exact versions; add a `test` script
  - Files: `frontend/**` (project files only, no feature code), `docs/DECISIONS.md`
  - _Requirements: 9.1, 9.9_

- [x] 16. Frontend API client, session and route protection
- [x] 16.1 Implement the API client and query setup
  - `src/services/apiClient.ts`: the only `fetch` caller; adds the access token, maps Controlled_Error_Response to a typed error, retries once through `/auth/refresh/` on 401
  - `src/hooks/`: TanStack Query provider and hooks for `/users/me/` and `/sites/`; `src/stores/`: Zustand store for the selected site; `src/types/`: API types
  - Files: `frontend/src/services/**`, `frontend/src/hooks/**`, `frontend/src/stores/**`, `frontend/src/types/**`, `frontend/src/app/api/proxy/**`, `docs/DECISIONS.md`, `.kiro/specs/00-platform-foundation/design.md`
  - _Requirements: 1.1, 3.1, 8.6_

- [x] 16.2 Implement login and route protection
  - `src/app/login/`: login form (React Hook Form + Zod) and server action that stores tokens in httpOnly, Secure, SameSite=Strict cookies; shows the generic error on 401 and the throttle message on 429
  - `src/proxy.ts`: redirect to `/login` when no session cookie is present
  - Files: `frontend/src/app/login/**`, `frontend/src/proxy.ts`, `frontend/src/services/**`, `.kiro/specs/00-platform-foundation/design.md`, `docs/DECISIONS.md`
  - _Requirements: 1.1, 1.2, 9.2_

- [ ] 17. Application shell and shared components
- [x] 17.1 Implement layout, navigation, site selector and timezone formatting
  - `src/components/layout/` and `src/components/navigation/`: app shell, navigation entries for `/dashboard`, `/production`, `/admin`, keyboard-operable site selector bound to the store
  - `src/utils/datetime.ts`: `formatInSiteTimezone(utcIso, ianaZone)` with `Intl.DateTimeFormat`
  - Example test `test_shell_keyboard_navigation`
  - Files: `frontend/src/components/layout/**`, `frontend/src/components/navigation/**`, `frontend/src/utils/**`, `frontend/src/app/layout.tsx`, `frontend/tests/**`
  - _Requirements: 8.6, 9.1, 9.7, 9.8_

- [x] 17.2 Write property test for timezone formatting
  - **Property 14: Timestamps render in the site's timezone**
  - **Validates: Requirements 9.7**
  - Files: `frontend/src/utils/**`, `frontend/tests/**`

- [ ] 17.3 Implement shared state components and the KPI tile
  - `src/components/common/`: loading, empty and error state components; `IllustrativeDataBadge`; `KpiTile` with a `source` prop of `"records"` or `"demo"`
  - Files: `frontend/src/components/common/**`, `frontend/tests/**`
  - _Requirements: 8.2, 8.3, 8.4, 8.5, 9.4_

- [ ] 17.4 Write property test for demonstration labels
  - **Property 12: Demonstration values are always labeled**
  - **Validates: Requirements 8.5**
  - Files: `frontend/src/components/common/**`, `frontend/tests/**`

- [ ] 18. Dashboard route
  - `src/app/dashboard/`: selected site and eight KPI tiles (First Pass Yield, Open Defects, OEE, Active Improvements, Capacity Utilization, Demand Forecast, Capacity Gap, Remaining Capacity); demo values in one file marked `// DEMO_DATA`, each tile labeled; loading, error and no-site empty states
  - Example tests `test_dashboard_loading_state`, `test_dashboard_eight_tiles`, `test_dashboard_illustrative_label`
  - Files: `frontend/src/app/dashboard/**`, `frontend/tests/**`
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6_

- [ ] 19. Production and admin routes
- [ ] 19.1 Implement the production route
  - `src/app/production/` and `src/features/production/`: lines and workstations for the selected site with loading, empty and error states; timestamps in the site timezone; 403 shows a "not authorized for this site" error
  - Example test `test_production_empty_state`
  - Files: `frontend/src/app/production/**`, `frontend/src/features/production/**`, `frontend/tests/**`
  - _Requirements: 9.4, 9.5, 9.6, 9.7_

- [ ] 19.2 Implement the admin route
  - `src/app/admin/`: user list from `GET /users/`; a 403 from the backend renders the error state
  - Files: `frontend/src/app/admin/**`, `frontend/tests/**`
  - _Requirements: 2.3, 2.4, 9.3, 9.4_

- [ ] 19.3 Add automated accessibility checks for the shell pages
  - `test_shell_pages_axe`: render `/login`, `/dashboard`, `/production` and `/admin` and run axe-core with WCAG 2.1 AA rules through `vitest-axe`; fix any violations in the pages
  - Files: `frontend/tests/**`, `frontend/src/app/**`, `frontend/src/components/**`
  - _Requirements: 9.8, 9.9_

- [ ] 20. Traceability and final verification
  - Fill `docs/TRACEABILITY.md`: every acceptance criterion of spec 00 mapped to its task and test
  - Run every command in `03-verification.md` and report in the required format
  - Start the Docker Compose stack and confirm migrations apply and all services start; confirm the CI run on the pull request passes
  - Files: `docs/TRACEABILITY.md`
  - _Requirements: 10.4, 11.1, 11.2, 11.3, 11.4_

## Notes

- Work tasks top to bottom (R-19). The dependency graph below is strictly sequential for that reason, so there is one task per wave.
- Every task goes on its own branch and pull request into `main`, and merges only when CI is green and the review finds nothing blocking.
- Before marking a task done, run the `03-verification.md` commands that apply and report them in the required format (R-09). Commands that cannot run yet are reported as `not verified`.
- Property tests use Hypothesis (backend) and fast-check (frontend) with at least 100 examples each, tagged `# Feature: 00-platform-foundation, Property N: <title>`.
- Task 5.1 needs the user's approval to reset the dev database volume before it starts.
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
    { "id": 6, "tasks": ["3.5"] },
    { "id": 7, "tasks": ["3.6"] },
    { "id": 8, "tasks": ["4"] },
    { "id": 9, "tasks": ["5.1"] },
    { "id": 10, "tasks": ["6.1"] },
    { "id": 11, "tasks": ["7.1"] },
    { "id": 12, "tasks": ["7.2"] },
    { "id": 13, "tasks": ["8.1"] },
    { "id": 14, "tasks": ["9.1"] },
    { "id": 15, "tasks": ["9.2"] },
    { "id": 16, "tasks": ["9.3"] },
    { "id": 17, "tasks": ["9.4"] },
    { "id": 18, "tasks": ["10.1"] },
    { "id": 19, "tasks": ["10.2"] },
    { "id": 20, "tasks": ["11"] },
    { "id": 21, "tasks": ["12.1"] },
    { "id": 22, "tasks": ["12.2"] },
    { "id": 23, "tasks": ["12.3"] },
    { "id": 24, "tasks": ["12.4"] },
    { "id": 25, "tasks": ["12.5"] },
    { "id": 26, "tasks": ["12.6"] },
    { "id": 27, "tasks": ["12.7"] },
    { "id": 28, "tasks": ["12.8"] },
    { "id": 29, "tasks": ["12.9"] },
    { "id": 30, "tasks": ["12.10"] },
    { "id": 31, "tasks": ["12.11"] },
    { "id": 32, "tasks": ["13"] },
    { "id": 33, "tasks": ["14"] },
    { "id": 34, "tasks": ["15"] },
    { "id": 35, "tasks": ["16.1"] },
    { "id": 36, "tasks": ["16.2"] },
    { "id": 37, "tasks": ["17.1"] },
    { "id": 38, "tasks": ["17.2"] },
    { "id": 39, "tasks": ["17.3"] },
    { "id": 40, "tasks": ["17.4"] },
    { "id": 41, "tasks": ["18"] },
    { "id": 42, "tasks": ["19.1"] },
    { "id": 43, "tasks": ["19.2"] },
    { "id": 44, "tasks": ["19.3"] },
    { "id": 45, "tasks": ["20"] }
  ]
}
```
