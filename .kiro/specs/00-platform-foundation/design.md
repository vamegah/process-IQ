# Design Document

## Overview

Spec 00 builds the platform foundation of UCT ProcessIQ under ERD v1.0 (ADR-007). It covers:

- Login through the Local_Development_IdP, which is blocked in Production.
- Twelve roles with site-scoped RBAC.
- The Organization → Site → Department → ProductionLine → Workstation hierarchy.
- The append-only AuditLog.
- API standards: errors, request id, idempotency, pagination, OpenAPI and rate limiting.
- The Next.js shell with `/login`, `/dashboard` (eight KPI tiles), `/production` and `/admin`.
- The Docker and CI environment.

It implements Requirements 1 to 11 of `requirements.md`.

Already merged on `main`:
- Task 1: decision, glossary and traceability documents.
- Task 2: Docker Compose stack, `.env.example`, Dockerfiles and README.
- Task 3.1: Django project, settings and pinned requirements.
- Task 3.2: `TimeStampedModel`, exception handler and request-id middleware.
- CI: `.github/workflows/ci.yml`, which covers Requirement 11.4.

This design keeps those and plans the rest.

It is a modular Django monolith (ADR-001) with a Next.js App Router frontend. No AI agents, analytics, imports, defects, capacity, approvals or configuration UI are built here (R-07). Enterprise SSO is spec 07.

Key decisions:

- **Tokens.** `djangorestframework-simplejwt` with its token blacklist app issues tokens (ADR-002). In spec 07, an OIDC login will issue the same tokens.
- **Environments.** `PROCESSIQ_ENVIRONMENT` selects Local, Development, Staging or Production. `PROCESSIQ_LOCAL_IDP_ENABLED` turns the email and password login on or off. Settings refuse to load if both Production and the local IdP are set (Requirement 1.9).
- **Rate limiting.** DRF's built-in throttling, backed by the existing Redis cache, provides rate limiting with no new dependency. Spec 00 applies it to `/auth/login/` (Requirement 10.8).
- **Unmatched paths.** `handler400`, `handler403`, `handler404` and `handler500` in `config/urls.py` return the Controlled_Error_Response for requests that never reach a DRF view (Requirement 10.2). This closes the gap found in task 3.2.
- **Property tests.** Hypothesis runs them in the backend and fast-check in the frontend (ADR-003, ADR-006).
- **Accessibility checks.** Automated WCAG checks use `axe-core` through `vitest-axe` (proposed ADR-008).
- **Site scope.** Site scope is resolved on the server from `user_site_roles`, never from the request body (R-12).
- **Demo values.** KPI tiles show demonstration values with an "Illustrative data" label, because no analytics exist yet (R-08).

## Architecture

```mermaid
flowchart LR
  Browser --> Next[Next.js frontend]
  Next -->|/api/v1/ + Bearer token| DRF[Django REST Framework]
  DRF --> MW[Middleware: request id]
  MW --> Throttle[Throttles: login]
  Throttle --> Perm[Permission classes: IsAuthenticated, HasSiteRole]
  Perm --> Views[ViewSets]
  Views --> Services[services.py per app]
  Services --> PG[(PostgreSQL)]
  Services --> Audit[audit_logs service]
  Audit --> PG
  DRF -.-> Redis[(Redis: idempotency and throttle cache)]
  Handlers[handler400/403/404/500] -.-> Browser
```

The Celery worker runs in Docker Compose (Requirement 11.1), but no task runs in this spec.

## Components and Interfaces

### Backend apps

| App | Path | Owns |
|---|---|---|
| core config | `backend/config/` | settings, environment guard, URL root, error handlers, DRF defaults, throttles |
| shared | `backend/config/common/` | `TimeStampedModel`, exception handler, request-id middleware, idempotency helper, JSON error views |
| accounts | `backend/apps/accounts/` | User, Role, UserSiteRole, auth views, `HasSiteRole`, site scope helpers |
| organizations | `backend/apps/organizations/` | Organization, Site, Department, `/sites/` view |
| production | `backend/apps/production/` | ProductionLine, Workstation, line and workstation views and services |
| audit_logs | `backend/apps/audit_logs/` | AuditLog model and `record_event()` service |

### Endpoints in this spec

All endpoints are under `/api/v1/`, and every one is in `06-api-contracts.md`.

| Method | Path | Permission | Requirement |
|---|---|---|---|
| POST | `/auth/login/` | AllowAny + login throttle + local IdP enabled | 1.1, 1.2, 1.3, 1.8, 7.1, 7.2, 10.8 |
| POST | `/auth/refresh/` | AllowAny | 1.4, 1.5 |
| POST | `/auth/logout/` | IsAuthenticated | 1.6 |
| GET | `/users/me/` | IsAuthenticated | 2.1 |
| GET | `/users/` | IsAuthenticated + Administrator at one or more Sites | 2.3, 2.4 |
| GET | `/roles/` | IsAuthenticated | 2.2 |
| GET | `/sites/` | IsAuthenticated | 3.1 |
| GET, POST | `/production/lines/` | HasSiteRole (POST: Manufacturing Engineer or Administrator) | 4.1 to 4.6 |
| GET, POST | `/production/workstations/` | HasSiteRole (POST: Manufacturing Engineer or Administrator) | 5.1 to 5.4 |

The schema is served at `/api/schema/` (Requirement 10.4). No endpoint updates or deletes an AuditLog row (Requirement 7.6). Deleting a ProductionLine or Workstation is not exposed through the API. Requirement 5.5 is enforced by `on_delete=PROTECT` and by the service layer, which turns `ProtectedError` into a 409 Controlled_Error_Response listing the blocking records in `details`.

### Environment guard

`config/settings.py` reads two settings:
- `PROCESSIQ_ENVIRONMENT`: one of `local`, `development`, `staging` or `production`. Any other value raises `ImproperlyConfigured`.
- `PROCESSIQ_LOCAL_IDP_ENABLED`: defaults to true outside Production and false in Production.

If the environment is `production` and `PROCESSIQ_LOCAL_IDP_ENABLED` is true, the settings module raises `ImproperlyConfigured`. Django, gunicorn, Celery and `manage.py` therefore all refuse to start (Requirement 1.9).

The login view checks `PROCESSIQ_LOCAL_IDP_ENABLED` on every request. When it is false, the view returns the same 401 body as invalid credentials (Requirement 1.8). `.env.example` lists both variables.

### Permission model

`HasSiteRole` is a DRF permission class in `apps/accounts/permissions.py`. Each view declares `required_roles` per HTTP method.

1. The site of the request is resolved on the server: from the object for detail views, from `site_id` in the query for lists, or from the parent object named in the body for creates (the ProductionLine or Department).
2. If that site is not an Accessible_Site of the user, the view returns 403 (Requirement 3.2, 3.3). It never returns an empty list for a forbidden site.
3. If the user has no role from `required_roles` at that site, the view returns 403 (Requirement 3.5, 4.2).
4. List views without `site_id` filter `get_queryset()` to all Accessible_Sites (Requirement 3.1, 4.4, 5.4).
5. A Site with `is_active` false is never an Accessible_Site, so it drops out of lists and requests to it return 403 (Requirement 3.6, ADR-009).

A site id in the request body is used only after it passes check 2. A test walks the URL configuration and checks that every view except login and refresh has `IsAuthenticated`, and that every site-owned view has `HasSiteRole` (Requirement 3.4).

### Authentication

- **Login:** uses email and password and returns `{access, refresh}`. Token lifetimes come from `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` and `JWT_REFRESH_TOKEN_LIFETIME_DAYS`.
- **Failures:** a wrong email, a wrong password, an inactive account and a disabled local IdP all return the same 401 body, `{"error": {"code": "invalid_credentials", "message": "Invalid email or password.", "details": {}}}` (Requirement 1.2, 1.3, 1.8).
- **Logout:** blacklists the submitted refresh token (Requirement 1.6). A blacklisted or expired refresh token returns 401 `invalid_refresh_token` (Requirement 1.5).
- **Audit:** login success and failure each call `record_event()`. The failure row stores the submitted email and the reason, never the password (Requirement 7.1, 7.2).
- **Throttle:** a `ScopedRateThrottle` with scope `login` limits attempts per client IP and per email. The rate comes from `LOGIN_THROTTLE_RATE`, default `10/min`. Exceeding it returns 429 `throttled` (Requirement 10.8). Later specs add their own scopes.

### Cross-cutting behavior

- **Errors (merged in 3.2):** the DRF exception handler wraps every DRF error as a Controlled_Error_Response. The new `config/common/error_views.py` adds `bad_request`, `permission_denied`, `page_not_found` and `server_error` views, wired as `handler400`, `handler403`, `handler404` and `handler500`, so unmatched and pre-DRF errors share the shape (Requirement 10.2, 10.5).
- **Request id (merged in 3.2):** the middleware runs first, so every response carries `X-Request-ID`, including the handler responses (Requirement 10.3).
- **Idempotency:** create POSTs accept an `Idempotency-Key` header. The response is stored per user and key in Redis for 24 hours and replayed on repeats, even when the body differs (Requirement 4.6). A POST without the header is processed normally.
- **Pagination, filtering and sorting:** every list uses `PageNumberPagination`, django-filter and `OrderingFilter` (Requirement 4.5).
- **OpenAPI:** drf-spectacular annotates every view (Requirement 10.4).
- **Secrets:** environment variables only, loaded by python-dotenv. Only `.env.example` is committed, and CI checks for committed secret files (Requirement 10.6, 10.7).

### Audit service

`apps/audit_logs/services.py` exposes `record_event(actor, action, resource_type, resource_id, metadata)`. Services call it inside the same transaction as the change they record (Requirement 7.3).

`AuditLog.save()` raises if the row already exists, and `delete()` always raises. The queryset `update()` and `delete()` methods also raise (Requirement 7.5). The Django admin registers AuditLog as read-only, and no API view exposes AuditLog writes (Requirement 7.6).

### Frontend

| Path | Purpose |
|---|---|
| `frontend/src/app/login/` | `/login` page, public (ADR-005) |
| `frontend/src/app/dashboard/` | `/dashboard`: selected site and eight KPI tiles |
| `frontend/src/app/production/` | `/production`: lines and workstations for the selected site |
| `frontend/src/app/admin/` | `/admin`: user list for Administrators |
| `frontend/src/proxy.ts` | Route protection: redirects to `/login` when no session cookie is present (Requirement 9.2). Next 16 renamed middleware to proxy (ADR-012). Distinct from the API session proxy |
| `frontend/src/components/layout/` | App shell, site selector |
| `frontend/src/components/navigation/` | Navigation entries for `/dashboard`, `/production`, `/admin` |
| `frontend/src/components/common/` | Loading, empty and error state components, `IllustrativeDataBadge`, `KpiTile` |
| `frontend/src/features/production/` | Line and workstation hooks and tables |
| `frontend/src/app/api/proxy/` | Same-origin session proxy route handler under the frontend `/api` prefix, at `/api/proxy/<path>` (ADR-011). Not a page route. Reads the httpOnly access cookie, forwards to `API_BASE_URL`, refreshes once on a backend 401. Not a backend endpoint |
| `frontend/src/services/` | `apiClient` (browser, calls only `/api/proxy/`), `proxy.ts`, `auth.ts` (login request) and `session.ts` (server-only), the only place that calls `fetch` |
| `frontend/src/hooks/` | TanStack Query hooks per resource |
| `frontend/src/stores/` | Zustand store for the selected site |
| `frontend/src/utils/datetime.ts` | `formatInSiteTimezone(utcIso, ianaZone)` using `Intl.DateTimeFormat` |

**Sessions.** The `/login` server action calls `POST /api/v1/auth/login/` through `services/auth.ts` (`services/` stays the only `fetch` caller) and stores both tokens in httpOnly, Secure, SameSite=Strict cookies. Browser code never reads the tokens. The browser `apiClient` calls only the same-origin proxy at `/api/proxy/<path>` (ADR-011). The proxy adds the `Authorization: Bearer` header from the access cookie and forwards to the backend. On a backend 401 the proxy calls `/auth/refresh/` once with the refresh cookie. If that succeeds it rewrites the cookies and retries the original request once. If it fails, the proxy clears both cookies and returns the 401 Controlled_Error_Response, and `apiClient` sends the user to `/login`. The proxy only forwards to the configured `API_BASE_URL`, rejects unsafe path segments, and does not proxy `auth/login`. Hiding navigation entries is only a convenience; the backend still enforces every permission (Requirement 9.3).

**Dashboard.** Eight KPI tiles: First Pass Yield, Open Defects, OEE, Active Improvements, Capacity Utilization, Demand Forecast, Capacity Gap and Remaining Capacity. Each takes a `source` prop of `"records"` or `"demo"`. In this spec every tile uses `"demo"` values defined in one file marked `// DEMO_DATA`, and each renders `IllustrativeDataBadge` (Requirement 8.1, 8.5, R-08). Later specs switch tiles to `"records"` as data appears. The selected site comes from the Zustand store, set from `GET /sites/` (Requirement 8.6). Zero accessible sites shows the empty state (Requirement 8.4).

**Timezone and accessibility.** All timestamps are rendered with `formatInSiteTimezone` using the selected Site's timezone (Requirement 9.7). Interactive elements are native buttons, links and form controls with visible focus, and the site selector and tables are keyboard operable (Requirement 9.8). `vitest-axe` runs axe-core checks with WCAG 2.1 AA rules on `/login`, `/dashboard`, `/production` and `/admin` (Requirement 9.9).

## Data Models

All models inherit `TimeStampedModel` (UUID `id`, `created_at`, `updated_at`; `USE_TZ = True`, `TIME_ZONE = "UTC"`). Foreign keys use `on_delete=PROTECT`. Table names match `05-data-model.md`.

| Table | Columns (beyond id and timestamps) | Constraints |
|---|---|---|
| `organizations` | name, status | unique name |
| `sites` | organization_id, name, location, timezone, is_active | timezone must be a valid IANA name; unique (organization, name) |
| `departments` | site_id, name | unique (site, name) |
| `production_lines` | site_id, department_id, name, status | department.site must equal site (validated in `clean()` and the serializer); unique (site, name) |
| `workstations` | production_line_id, name, sequence, status | sequence is a positive integer; unique (production_line, sequence) |
| `users` | email, full_name, is_active, password | custom user model (`AUTH_USER_MODEL = "accounts.User"`), email is the unique login field |
| `roles` | name | twelve fixed rows created by a data migration (ERD Section 6) |
| `user_site_roles` | user_id, site_id, role_id | unique (user, site, role) |
| `audit_logs` | actor_id (nullable), action, resource_type, resource_id, timestamp, metadata (JSON) | append-only; `timestamp` set by the server in UTC |

`status` columns are short choice fields (`active`, `inactive`). Rows are never hard-deleted in this spec (R-15). Several organizations, sites and departments can exist in one deployment (Requirement 6.5).

The simplejwt token blacklist app adds two tables. ADR-002 records them, and the task that adds them lists them in `05-data-model.md` (R-06).

**Dev database reset.** The Docker dev database was migrated with Django's default user table during the task 2 check. Django cannot switch `AUTH_USER_MODEL` after the first migration, so the dev Postgres volume must be reset (`docker compose down -v`) before task 5.1. CI always starts from an empty database.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system. Properties connect human-readable specifications to machine-verifiable correctness guarantees.*

Backend properties run with Hypothesis against generated organizations, sites, users and role assignments, with at least 100 examples each. Frontend properties run with fast-check.

### Property 1: Site list equals accessible sites

*For any* set of sites and any assignment of UserSiteRoles, `GET /api/v1/sites/` for a user returns exactly the sites where that user has at least one UserSiteRole.

**Validates: Requirements 3.1**

### Property 2: Cross-site access is forbidden, not empty

*For any* user and any site that is not one of the user's Accessible_Sites, every request that targets that site (detail, list with `site_id`, or create naming it) returns HTTP 403 with a Controlled_Error_Response, and creates no record.

**Validates: Requirements 3.2, 3.3**

### Property 3: List results stay inside the caller's scope

*For any* data set and user, every ProductionLine and Workstation returned by the list endpoints belongs to one of the user's Accessible_Sites, and workstations of one line come back in ascending `sequence` order. *For any* Administrator, `GET /api/v1/users/` returns exactly the users with a UserSiteRole at a site where the caller is Administrator.

**Validates: Requirements 2.3, 4.4, 5.4**

### Property 4: The role at the resource's site decides

*For any* user holding different Roles at different sites, a create request at site S succeeds exactly when the user holds Manufacturing Engineer or Administrator at S, whatever the roles at other sites.

**Validates: Requirements 3.5, 4.1, 4.2, 5.1**

### Property 5: Idempotent creates

*For any* create request and any number N of repeats with the same `Idempotency-Key` from the same user, with any request bodies, exactly one record is created and every response equals the first response.

**Validates: Requirements 4.6**

### Property 6: Hierarchy invariants hold

*For any* ProductionLine create request, it is accepted only when its Department belongs to its Site. *For any* sequence of Workstation creates on one line, no two stored Workstations share a `sequence`, and a request with a duplicate or missing `sequence` returns 400.

**Validates: Requirements 4.3, 5.2, 5.3**

### Property 7: Protected deletion reports its blockers

*For any* ProductionLine with one or more Workstations, a deletion attempt through the service layer leaves the line in place and returns details that list exactly the blocking Workstations.

**Validates: Requirements 5.5**

### Property 8: Stored records have UUID keys and UTC timestamps

*For any* record created in this spec, `id` is a UUID and `created_at` and `updated_at` are timezone-aware with a UTC offset of zero.

**Validates: Requirements 4.1, 6.3, 6.4, 7.4**

### Property 9: Audit log is append-only and complete

*For any* sequence of ProductionLine and Workstation creates and changes, exactly one AuditLog row is appended per change with the right actor, action, resource type and resource id. Any attempt to update or delete an existing AuditLog row raises and leaves the table unchanged.

**Validates: Requirements 7.3, 7.5**

### Property 10: Login failures reveal nothing

*For any* email and password, the 401 response for an unknown email, a wrong password and an inactive account is byte-for-byte identical, and no AuditLog row contains the submitted password string.

**Validates: Requirements 1.2, 1.3, 7.2**

### Property 11: Error responses share one shape and carry a request id

*For any* request that ends in a 4xx or 5xx status, including paths that match no route, the body matches the Controlled_Error_Response schema. *For any* request, the response carries an `X-Request-ID` header, echoing the incoming one when it is well formed.

**Validates: Requirements 10.2, 10.3, 10.5**

### Property 12: Demonstration values are always labeled

*For any* KPI tile props, the rendered tile shows the "Illustrative data" label exactly when `source` is `"demo"`.

**Validates: Requirements 8.5**

### Property 13: Production rejects every local login

*For any* email and password, including valid credentials of an active user, a login request while the Environment is Production returns HTTP 401 with the same body as invalid credentials, and issues no token.

**Validates: Requirements 1.8**

### Property 14: Timestamps render in the site's timezone

*For any* UTC instant and any IANA timezone, `formatInSiteTimezone` produces the same calendar date, hour and minute as converting that instant to that timezone.

**Validates: Requirements 9.7**

## Error Handling

| Situation | Status | `error.code` |
|---|---|---|
| Bad credentials, inactive account, or local IdP disabled | 401 | `invalid_credentials` |
| Missing, expired or invalid access token | 401 | `not_authenticated` |
| Expired, invalid or blacklisted refresh token | 401 | `invalid_refresh_token` |
| Site not accessible, or role missing at the site | 403 | `permission_denied` |
| Validation failure (shape, department/site mismatch, duplicate sequence) | 400 | `validation_error`, field messages in `details` |
| Malformed request rejected before DRF (for example disallowed host) | 400 | `bad_request` |
| Path matches no route, or unknown resource id at an accessible site | 404 | `not_found` |
| Delete blocked by dependent records | 409 | `protected`, blocking records in `details` |
| Login throttle exceeded | 429 | `throttled`, `Retry-After` header kept |
| Unhandled error | 500 | `server_error`, no stack trace or secrets in the body |
| Production with local IdP enabled | startup refused | `ImproperlyConfigured` naming both settings |

On the frontend, each data view maps query states to the shared loading, empty and error components (Requirement 8.2 to 8.4, 9.4, 9.6). A 403 shows a "not authorized for this site" error state rather than an empty one.

## Testing Strategy

- **Backend unit and API tests:** pytest + pytest-django. Test data comes from plain factory functions in each app's `tests/factories.py`, because factory_boy has no ADR. Example tests cover each example-classified acceptance criterion.
- **Backend property tests:** Hypothesis, at least 100 examples per property, each tagged `# Feature: 00-platform-foundation, Property N: <title>`. They cover Properties 1 to 11 and 13.
- **Introspection tests:** these walk the URL configuration to check `/api/v1/` prefixes (10.1), permission classes on every view (3.4), schema coverage (10.4) and the absence of AuditLog write routes (7.6).
- **Configuration tests:** the environment guard (1.9) and the missing-secret startup failure (10.6) are tested by importing settings in a subprocess with controlled environment variables.
- **Frontend tests:** Vitest + React Testing Library cover loading, empty, error, label, navigation, keyboard and site-switch behavior. fast-check runs Properties 12 and 14, and `vitest-axe` runs the WCAG checks (9.9).
- **Smoke and integration:** `.env.example` and secret files are checked by the CI policy job (10.7). Requirements 11.1, 11.2 and 11.4 are checked by starting the Docker Compose stack and by the CI run on the pull request. Requirement 11.3 is reviewed by hand.
- **Verification gate:** the commands in `03-verification.md`.

Named example tests: `test_auth_login_success`, `test_auth_login_failure`, `test_auth_inactive_user`, `test_refresh_and_logout`, `test_unauthenticated_401`, `test_production_env_refuses_local_idp`, `test_roles_are_twelve`, `test_site_scoping_list`, `test_site_scoping_403`, `test_every_view_has_permissions`, `test_production_line_create`, `test_department_site_mismatch`, `test_workstation_sequence_required`, `test_workstation_protect_on_delete`, `test_multiple_organizations`, `test_audit_log_immutable`, `test_no_audit_log_write_routes`, `test_unmatched_path_error_shape`, `test_login_throttled`, `test_schema_lists_endpoints`, `test_dashboard_loading_state`, `test_dashboard_eight_tiles`, `test_dashboard_illustrative_label`, `test_production_empty_state`, `test_shell_keyboard_navigation`, `test_shell_pages_axe`.

## Decisions to Record

| ADR | Decision | Status |
|---|---|---|
| ADR-001 | Modular Django monolith | recorded |
| ADR-002 | simplejwt with token blacklist | recorded |
| ADR-003, ADR-006 | Hypothesis, fast-check, Vitest, React Testing Library | recorded, confirmed |
| ADR-004 | `POST /production/workstations/` | recorded; endpoint list updated by ADR-007 |
| ADR-005 | Public `/login` route | recorded; route list updated by ADR-007 |
| ADR-007 | ERD v1.0 baseline | recorded |
| ADR-008 | `axe-core` and `vitest-axe` for automated WCAG 2.1 AA checks | to record in task 15 before the packages are added |

Exact versions are pinned when they are added, and the dependency-pins hook rejects unpinned entries.

## Out of Scope

Enterprise SSO, JIT provisioning, MFA and break-glass (spec 07); products, orders, imports and defects (spec 01); analytics (spec 02); capacity (spec 03); AI (spec 04); approvals and configuration UI (specs 06, 07); and all frontend routes other than `/login`, `/dashboard`, `/production` and `/admin`.
