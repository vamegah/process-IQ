# Design Document

## Overview

Milestone 1 builds the platform foundation of UCT ProcessIQ: authentication, site-scoped RBAC, the Organization to Workstation hierarchy, an append-only AuditLog, and a Next.js shell with `/dashboard`, `/production` and `/admin`. It implements Requirements 1 to 11 of `requirements.md`.

It is a modular Django monolith (ADR-001) with a Next.js App Router frontend. No AI agents, analytics engine, imports, defects or investigations are built here (R-07).

Key decisions:

- Tokens are issued by `djangorestframework-simplejwt` with its token blacklist app (proposed ADR-002).
- Property-based tests use Hypothesis in the backend and fast-check in the frontend (proposed ADR-003).
- Site scope is resolved on the server from `user_site_roles`, never from the request body (R-12).
- KPI tiles show demonstration values with an "Illustrative data" label, because no analytics exist yet (R-08).

## Architecture

```mermaid
flowchart LR
  Browser --> Next[Next.js frontend]
  Next -->|/api/v1/ + Bearer token| DRF[Django REST Framework]
  DRF --> MW[Middleware: request id, audit context]
  MW --> Perm[Permission classes: IsAuthenticated, HasSiteRole]
  Perm --> Views[ViewSets]
  Views --> Services[services.py per app]
  Services --> PG[(PostgreSQL)]
  Services --> Audit[audit_logs service]
  Audit --> PG
  DRF -.-> Redis[(Redis: idempotency cache)]
```

Celery and its worker are started by Docker Compose (Requirement 11) but no task runs in this milestone.

## Components and Interfaces

### Backend apps

| App | Path | Owns |
|---|---|---|
| core config | `backend/config/` | settings, URL root, DRF defaults, middleware, exception handler |
| accounts | `backend/apps/accounts/` | User, Role, UserSiteRole, auth views, `HasSiteRole`, site scope helpers |
| organizations | `backend/apps/organizations/` | Organization, Site, Department, `/sites/` view |
| production | `backend/apps/production/` | ProductionLine, Workstation, line and workstation views |
| audit_logs | `backend/apps/audit_logs/` | AuditLog model and `record_event()` service |

Shared code lives in `backend/config/common/`: `TimeStampedModel`, the exception handler, the request-id middleware and the idempotency helper.

### Endpoints in this milestone

All under `/api/v1/`. Every one is in `06-api-contracts.md`; no endpoint is added.

| Method | Path | Permission | Requirement |
|---|---|---|---|
| POST | `/auth/login/` | AllowAny | 1.1, 1.2, 1.3, 7.1, 7.2 |
| POST | `/auth/refresh/` | AllowAny | 1.4, 1.5 |
| POST | `/auth/logout/` | IsAuthenticated | 1.6 |
| GET | `/users/me/` | IsAuthenticated | 2.1 |
| GET | `/users/` | IsAuthenticated + Administrator at one or more Sites | 2.3, 2.4 |
| GET | `/roles/` | IsAuthenticated | 2.2 |
| GET | `/sites/` | IsAuthenticated | 3.1 |
| GET, POST | `/production/lines/` | HasSiteRole (POST: Manufacturing Engineer or Administrator) | 4.1 to 4.6 |
| GET, POST | `/production/workstations/` | HasSiteRole (POST: Manufacturing Engineer or Administrator) | 5.1 to 5.4 |

POST on `/production/workstations/` is not yet in `06-api-contracts.md`. Proposed ADR-004 adds it, and the task that builds it also updates that file.

Deleting a ProductionLine or Workstation is not exposed through the API in this milestone. Requirement 5.5 is enforced by `on_delete=PROTECT` and by the service layer, which turns `ProtectedError` into a 409 Controlled_Error_Response whose `details` lists the blocking records.

### Permission model

`HasSiteRole` is a DRF permission class in `apps/accounts/permissions.py`. Each view declares `required_roles` per HTTP method.

1. The site of the request is resolved on the server: from the object for detail views, from `site_id` in the query for lists, or from the parent object named in the body for creates (the `site_id` of the ProductionLine or Department).
2. If that site is not an Accessible_Site of the user, the view returns 403 (Requirement 3.2, 3.3). It never returns an empty list for a forbidden site.
3. If the user has no role from `required_roles` at that site, the view returns 403 (Requirement 3.5, 4.2).
4. List views without `site_id` filter `get_queryset()` to all Accessible_Sites (Requirement 3.1, 4.4, 5.4).

A site id in the request body is used only after it passes check 2.

### Authentication

- Login uses email and password and returns `{access, refresh}`. Access tokens live 15 minutes and refresh tokens 7 days (both from environment variables).
- Wrong email, wrong password and inactive account all return the same 401 body: `{"error": {"code": "invalid_credentials", "message": "Invalid email or password.", "details": {}}}` (Requirement 1.2, 1.3).
- Logout blacklists the submitted refresh token (Requirement 1.6). A blacklisted or expired refresh token returns 401 (Requirement 1.5).
- Login success and failure each call `record_event()`. The failure row stores the submitted email and the reason, never the password (Requirement 7.1, 7.2).

### Cross-cutting behavior

- **Errors.** A custom DRF exception handler wraps every error as a Controlled_Error_Response. Validation errors return 400 with field messages in `details` (Requirement 10.2, 10.5).
- **Request id.** Middleware reads `X-Request-ID` from the request or generates a UUID4, and sets it on every response, including errors (Requirement 10.3).
- **Idempotency.** Create POSTs accept an `Idempotency-Key` header. The key is stored per user in Redis for 24 hours with the original status and body. A repeat returns the stored response, even if the body differs (Requirement 4.6). A POST without the header is processed normally.
- **Pagination, filtering and sorting.** `PageNumberPagination`, django-filter and `OrderingFilter` on every list (Requirement 4.5).
- **OpenAPI.** drf-spectacular serves the schema at `/api/schema/`, and every view is annotated (Requirement 10.4).
- **Secrets.** Settings read secrets from environment variables loaded by python-dotenv. Only `.env.example` is committed (Requirement 10.6, 10.7).

### Audit service

`apps/audit_logs/services.py` exposes `record_event(actor, action, resource_type, resource_id, metadata)`. Services call it inside the same transaction as the change they record (Requirement 7.3).

`AuditLog.save()` raises if the row already exists, and `delete()` always raises. The queryset `update()` and `delete()` methods also raise (Requirement 7.5). The Django admin registers AuditLog as read-only.

### Frontend

| Path | Purpose |
|---|---|
| `frontend/src/app/login/` | `/login` page, public (proposed ADR-005) |
| `frontend/src/app/dashboard/` | `/dashboard`: site context and four KPI tiles |
| `frontend/src/app/production/` | `/production`: lines and workstations for the selected site |
| `frontend/src/app/admin/` | `/admin`: user list for Administrators |
| `frontend/src/middleware.ts` | Redirects to `/login` when no session cookie is present (Requirement 9.2) |
| `frontend/src/components/layout/` | App shell, navigation, site selector |
| `frontend/src/components/common/` | Loading, empty and error state components, `IllustrativeDataBadge` |
| `frontend/src/features/production/` | Line and workstation hooks and tables |
| `frontend/src/services/` | `apiClient`, the only place that calls `fetch` |
| `frontend/src/hooks/` | TanStack Query hooks per resource |
| `frontend/src/stores/` | Zustand store for the selected site |

Session handling: the `/login` server action calls `POST /api/v1/auth/login/` and stores both tokens in httpOnly, Secure, SameSite=Strict cookies. Browser code never reads the tokens. Server components and server actions call the backend through `apiClient` with the access token from the cookie. On a 401, `apiClient` tries `/auth/refresh/` once, then sends the user to `/login`. Hiding navigation entries is only a convenience; the backend still enforces every permission (Requirement 9.3).

Dashboard: the four KPI tiles (First Pass Yield, Open Defects, OEE, Active Improvements) take a `source` prop of `"records"` or `"demo"`. In this milestone every tile uses `"demo"` values defined in one file marked `// DEMO_DATA`, and each renders `IllustrativeDataBadge` (Requirement 8.5, R-08). The selected site comes from the Zustand store, set from `GET /sites/` (Requirement 8.1, 8.6). Zero accessible sites shows the empty state (Requirement 8.4).

## Data Models

All models inherit `TimeStampedModel` (UUID `id`, `created_at`, `updated_at`; `USE_TZ = True`, `TIME_ZONE = "UTC"`). Foreign keys use `on_delete=PROTECT`. Table names match `05-data-model.md`.

| Table | Columns (beyond id and timestamps) | Constraints |
|---|---|---|
| `organizations` | name, status | unique name |
| `sites` | organization_id, name, location, timezone, is_active | timezone must be a valid IANA name; unique (organization, name) |
| `departments` | site_id, name | unique (site, name) |
| `production_lines` | site_id, department_id, name, status | department.site must equal site (validated in `clean()` and the serializer); unique (site, name) |
| `workstations` | production_line_id, name, sequence, status | sequence is a positive integer; unique (production_line, sequence) |
| `users` | email, full_name, is_active, password | custom user model (`AUTH_USER_MODEL`), email is the login field and unique |
| `roles` | name | six fixed rows created by a data migration |
| `user_site_roles` | user_id, site_id, role_id | unique (user, site, role) |
| `audit_logs` | actor_id (nullable), action, resource_type, resource_id, timestamp, metadata (JSON) | append-only; `timestamp` set by the server in UTC |

`status` columns are short choice fields (`active`, `inactive`). Rows are never hard-deleted in this milestone (R-15).

The simplejwt token blacklist app adds its own two tables. Proposed ADR-002 records them, and `05-data-model.md` lists them in the task that adds them (R-06).

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system. Properties connect human-readable specifications to machine-verifiable correctness guarantees.*

Backend properties run with Hypothesis against generated organizations, sites, users and role assignments. The frontend property runs with fast-check.

### Property 1: Site list equals accessible sites

*For any* set of sites and any assignment of UserSiteRoles, `GET /api/v1/sites/` for a user returns exactly the sites where that user has at least one UserSiteRole.

**Validates: Requirements 3.1**

### Property 2: Cross-site access is forbidden, not empty

*For any* user and any site that is not one of the user's Accessible_Sites, every request that targets that site (detail, list with `site_id`, or create naming it) returns HTTP 403 with a Controlled_Error_Response, and creates no record.

**Validates: Requirements 3.2, 3.3**

### Property 3: List results stay inside accessible sites

*For any* data set and user, every ProductionLine and Workstation returned by the list endpoints belongs to one of the user's Accessible_Sites, and workstations of one line come back in ascending `sequence` order.

**Validates: Requirements 4.4, 5.4**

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

*For any* record created in this milestone, `id` is a UUID and `created_at` and `updated_at` are timezone-aware with a UTC offset of zero.

**Validates: Requirements 4.1, 6.3, 6.4, 7.4**

### Property 9: Audit log is append-only and complete

*For any* sequence of ProductionLine and Workstation creates and changes, exactly one AuditLog row is appended per change with the right actor, action, resource type and resource id, and any attempt to update or delete an existing AuditLog row raises and leaves the table unchanged.

**Validates: Requirements 7.3, 7.5**

### Property 10: Login failures reveal nothing

*For any* email and password, the 401 response for an unknown email, a wrong password and an inactive account is byte-for-byte identical, and no AuditLog row contains the submitted password string.

**Validates: Requirements 1.2, 1.3, 7.2**

### Property 11: Error responses share one shape and carry a request id

*For any* request that ends in a 4xx or 5xx status, the body matches the Controlled_Error_Response schema, and *for any* request the response carries an `X-Request-ID` header (echoing the incoming one when provided).

**Validates: Requirements 10.2, 10.3, 10.5**

### Property 12: Demonstration values are always labeled

*For any* KPI tile props, the rendered tile shows the "Illustrative data" label exactly when `source` is `"demo"`.

**Validates: Requirements 8.5**

## Error Handling

| Situation | Status | `error.code` |
|---|---|---|
| Bad credentials or inactive account | 401 | `invalid_credentials` |
| Missing, expired or invalid access token | 401 | `not_authenticated` |
| Expired, invalid or blacklisted refresh token | 401 | `invalid_refresh_token` |
| Site not accessible, or role missing at the site | 403 | `permission_denied` |
| Validation failure (shape, department/site mismatch, duplicate sequence) | 400 | `validation_error`, field messages in `details` |
| Delete blocked by dependent records | 409 | `protected`, blocking records in `details` |
| Unknown resource id at an accessible site | 404 | `not_found` |
| Unhandled error | 500 | `server_error`, no stack trace or secrets in the body |

On the frontend, each data view maps query states to the shared loading, empty and error components (Requirement 8.2 to 8.4, 9.4, 9.6). A 403 shows a "not authorized for this site" error state rather than an empty one.

## Testing Strategy

- **Backend unit and API tests:** pytest + pytest-django with factory classes, one test module per app under `tests/`. Example tests cover each acceptance criterion, including the named tests below.
- **Backend property tests:** Hypothesis, at least 100 examples per property, each tagged `# Feature: 00-platform-foundation, Property N: <title>`. Properties 1 to 11.
- **Frontend tests:** Vitest + React Testing Library for loading, empty, error and label states. fast-check for Property 12.
- **Verification gate:** the commands in `03-verification.md` (`manage.py check`, `makemigrations --check --dry-run`, `pytest`, `npm run lint`, `tsc --noEmit`, `npm test -- --run`).

Named example tests: `test_auth_login_success`, `test_auth_login_failure`, `test_auth_inactive_user`, `test_refresh_and_logout`, `test_site_scoping_list`, `test_site_scoping_403`, `test_production_line_create`, `test_department_site_mismatch`, `test_workstation_sequence_required`, `test_workstation_protect_on_delete`, `test_audit_log_immutable`, `test_schema_lists_endpoints`, `test_dashboard_loading_state`, `test_dashboard_illustrative_label`, `test_production_empty_state`.

## Decisions to Record

These go into `docs/DECISIONS.md` as proposed ADRs before the tasks that need them start (R-01, R-17). The user approved each choice in the design discussion.

| ADR | Decision | Needed by |
|---|---|---|
| ADR-001 | Modular Django monolith, no microservices | all tasks |
| ADR-002 | `djangorestframework-simplejwt` with its token blacklist app for login, refresh and logout. OIDC is added later as another login path. | accounts |
| ADR-003 | Hypothesis (backend) and fast-check (frontend) for property tests; Vitest and React Testing Library as the frontend test runner | test tasks |
| ADR-004 | Add `POST /production/workstations/` to `06-api-contracts.md` | production |
| ADR-005 | Add the public `/login` route to `09-frontend-nextjs.md` | frontend shell |

Exact versions are pinned when the environment is verified, and the dependency-pins hook rejects unpinned entries.

## Out of Scope

AI agents, the analytics engine, data imports, defects, inspections, investigations, approvals, OIDC login, and all frontend routes other than `/login`, `/dashboard`, `/production` and `/admin`.
