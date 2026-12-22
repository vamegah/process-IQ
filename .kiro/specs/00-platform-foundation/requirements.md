# Requirements Document

## Introduction

This spec covers Milestone 1 of UCT ProcessIQ, the platform foundation (build order step 1). Users log in, select an authorized Site, manage ProductionLines and Workstations, and see a Dashboard shell. Every action that matters is written to an append-only AuditLog.

This milestone serves business objective 5 (institutionalize improvement) by establishing traceability and access control that later specs depend on. It contains no AI agents, no analytics engine, no data imports, no defects and no investigations.

The exit criteria from the architecture document are: users can log in, navigate the application, select an authorized manufacturing site, manage production lines and view manufacturing information.

Source acceptance criteria covered: AC-01 (login and site access) and AC-02 (create production lines and workstations). Audit trail support from AC-12 is covered for the actions this milestone introduces.

## Glossary

- **ProcessIQ_Backend**: The Django REST Framework service that exposes the `/api/v1/` API.
- **ProcessIQ_Frontend**: The Next.js (App Router, TypeScript) web application.
- **Repository**: The UCT ProcessIQ monorepo containing frontend, backend and configuration.
- **Dashboard**: The `/dashboard` page of the ProcessIQ_Frontend.
- **User**: A person with an account in ProcessIQ_Backend.
- **Role**: One of Technician, Manufacturing Engineer, Quality Engineer, Production Supervisor, Operations Manager, Administrator.
- **Organization**: The top-level owner of Sites.
- **Site**: A manufacturing location belonging to one Organization. It is the unit of data isolation.
- **Department**: A named grouping within a Site.
- **ProductionLine**: A production line belonging to one Site and one Department.
- **Workstation**: A station on a ProductionLine, ordered by an integer `sequence`.
- **UserSiteRole**: The assignment of one Role to one User at one Site.
- **Accessible_Site**: A Site for which the requesting User has at least one UserSiteRole.
- **Access_Token**: A short-lived credential that authorizes API requests.
- **Refresh_Token**: A longer-lived credential used only to obtain a new Access_Token.
- **AuditLog**: The append-only record of actor, action, resource type, resource id, timestamp and metadata.
- **KPI_Tile**: A Dashboard tile showing one of First Pass Yield, Open Defects, OEE or Active Improvements.
- **Illustrative_Data_Label**: A visible label reading "Illustrative data" attached to any demonstration value.
- **Request_Correlation_ID**: The value of the `X-Request-ID` response header.
- **Controlled_Error_Response**: A JSON body of the form `{"error": {"code", "message", "details"}}`.

## Requirements
### Requirement 1: Authentication

**User Story:** As any User, I want to log in and stay logged in, so that I can access my Site's data without re-entering credentials constantly.

#### Acceptance Criteria

1. WHEN a User submits valid credentials to `POST /api/v1/auth/login/`, THE ProcessIQ_Backend SHALL return an Access_Token and a Refresh_Token.
2. IF a User submits invalid credentials to `POST /api/v1/auth/login/`, THEN THE ProcessIQ_Backend SHALL return HTTP 401 with a Controlled_Error_Response that does not reveal whether the email or the password was wrong.
3. IF a User submits a login request for an inactive account, THEN THE ProcessIQ_Backend SHALL reject login with HTTP 401 and the same Controlled_Error_Response used for invalid credentials.
4. WHEN a User submits a valid Refresh_Token to `POST /api/v1/auth/refresh/`, THE ProcessIQ_Backend SHALL return a new Access_Token.
5. IF a User submits an expired or invalid Refresh_Token to `POST /api/v1/auth/refresh/`, THEN THE ProcessIQ_Backend SHALL return HTTP 401.
6. WHEN an authenticated User calls `POST /api/v1/auth/logout/`, THE ProcessIQ_Backend SHALL invalidate that User's Refresh_Token.
7. IF a request to a protected endpoint carries no valid Access_Token, THEN THE ProcessIQ_Backend SHALL return HTTP 401.

### Requirement 2: User profile and roles

**User Story:** As a User, I want to see my own profile and the roles I hold, so that I know what I am allowed to do.

#### Acceptance Criteria

1. WHEN an authenticated User calls `GET /api/v1/users/me/`, THE ProcessIQ_Backend SHALL return that User's id, email, full name and UserSiteRole assignments.
2. WHEN an authenticated User calls `GET /api/v1/roles/`, THE ProcessIQ_Backend SHALL return the six Roles.
3. WHEN a User holding the Administrator Role at a Site calls `GET /api/v1/users/`, THE ProcessIQ_Backend SHALL return only Users who hold a UserSiteRole at Sites where the caller is an Administrator.
4. IF a User who does not hold the Administrator Role at any Site calls `GET /api/v1/users/`, THEN THE ProcessIQ_Backend SHALL return HTTP 403.

### Requirement 3: Site-scoped access

**User Story:** As a User assigned to a Site, I want to see only my Sites' data, so that manufacturing data stays isolated between Sites.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/sites/`, THE ProcessIQ_Backend SHALL return only that User's Accessible_Sites.
2. IF a User requests any resource that belongs to a Site that is not an Accessible_Site, THEN THE ProcessIQ_Backend SHALL return HTTP 403 and not an empty result.
3. IF a request body or query supplies a `site_id` that is not an Accessible_Site of the caller, THEN THE ProcessIQ_Backend SHALL return HTTP 403.
4. THE ProcessIQ_Backend SHALL enforce Site scope and Role checks in DRF permission classes on every endpoint.
5. WHEN a User holds different Roles at different Sites, THE ProcessIQ_Backend SHALL evaluate permissions using the Role held at the Site of the requested resource.

### Requirement 4: Production line management

**User Story:** As a Manufacturing Engineer, I want to define ProductionLines, so that production data can later be attached to them.

#### Acceptance Criteria

1. WHEN a User holding the Manufacturing Engineer or Administrator Role at a Site submits a valid request to `POST /api/v1/production/lines/`, THE ProcessIQ_Backend SHALL persist a ProductionLine with a UUID primary key and UTC `created_at` and `updated_at` timestamps.
2. IF a User who holds neither the Manufacturing Engineer nor the Administrator Role at the target Site calls `POST /api/v1/production/lines/`, THEN THE ProcessIQ_Backend SHALL return HTTP 403.
3. IF a ProductionLine request names a Department that does not belong to the stated Site, THEN THE ProcessIQ_Backend SHALL return HTTP 400 with field-level details.
4. WHEN a User calls `GET /api/v1/production/lines/`, THE ProcessIQ_Backend SHALL return only ProductionLines at the caller's Accessible_Sites.
5. WHEN a User calls `GET /api/v1/production/lines/`, THE ProcessIQ_Backend SHALL support pagination, filtering and sorting.
6. WHEN a `POST` that creates a record is sent with an idempotency key already used by the same User, THE ProcessIQ_Backend SHALL return the original result without creating a second record, even when the request body differs from the original request.

### Requirement 5: Workstation management

**User Story:** As a Manufacturing Engineer, I want to define Workstations on a ProductionLine, so that the line's process sequence is represented.

#### Acceptance Criteria

1. WHEN a User holding the Manufacturing Engineer or Administrator Role at the Site submits a valid Workstation request, THE ProcessIQ_Backend SHALL persist a Workstation linked to an existing ProductionLine with an integer `sequence`.
2. IF a Workstation request omits `sequence` or references a ProductionLine that does not exist, THEN THE ProcessIQ_Backend SHALL return HTTP 400 with field-level details.
3. IF a Workstation request uses a `sequence` already held by another Workstation on the same ProductionLine, THEN THE ProcessIQ_Backend SHALL return HTTP 400.
4. WHEN a User calls `GET /api/v1/production/workstations/`, THE ProcessIQ_Backend SHALL return only Workstations on ProductionLines at the caller's Accessible_Sites, ordered by `sequence`.
5. IF a deletion of a Workstation or ProductionLine is attempted while dependent records exist, THEN THE ProcessIQ_Backend SHALL refuse the deletion with a Controlled_Error_Response whose `details` identify the dependent records that block it.

### Requirement 6: Organization hierarchy

**User Story:** As an Administrator, I want Organizations, Sites and Departments to exist as data, so that every record has an owner and a Site.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Organization, Site, Department, ProductionLine and Workstation records in a hierarchy in which every Workstation is reachable to a Site.
2. THE ProcessIQ_Backend SHALL store each Site with a name, location and IANA timezone.
3. THE ProcessIQ_Backend SHALL store all timestamps in UTC.
4. THE ProcessIQ_Backend SHALL assign every record in this milestone a UUID primary key.

### Requirement 7: Audit log

**User Story:** As an auditor, I want important actions recorded permanently, so that every change is traceable.

#### Acceptance Criteria

1. WHEN a User logs in successfully, THE ProcessIQ_Backend SHALL append an AuditLog row.
2. WHEN a User fails to log in, THE ProcessIQ_Backend SHALL append an AuditLog row that does not contain the submitted password.
3. WHEN a ProductionLine or Workstation is created or changed, THE ProcessIQ_Backend SHALL append an AuditLog row recording the actor, action, resource type and resource id.
4. THE ProcessIQ_Backend SHALL store each AuditLog row with a UTC timestamp.
5. IF code attempts to update or delete an existing AuditLog row, THEN THE ProcessIQ_Backend SHALL reject the operation.

### Requirement 8: Dashboard shell

**User Story:** As any User, I want a Dashboard that shows my selected Site and key tiles, so that I have a starting point in the application.

#### Acceptance Criteria

1. WHEN a User opens `/dashboard`, THE ProcessIQ_Frontend SHALL show the selected Site and four KPI_Tiles for First Pass Yield, Open Defects, OEE and Active Improvements.
2. WHILE Dashboard data is loading, THE ProcessIQ_Frontend SHALL show a loading state.
3. IF Dashboard data fails to load, THEN THE ProcessIQ_Frontend SHALL show an error state.
4. IF a User has no Accessible_Sites, THEN THE ProcessIQ_Frontend SHALL show an empty state on the Dashboard.
5. WHERE a KPI_Tile shows a value that is not derived from stored manufacturing records, THE ProcessIQ_Frontend SHALL display an Illustrative_Data_Label on that KPI_Tile.
6. WHEN a User with more than one Accessible_Site selects a different Site, THE ProcessIQ_Frontend SHALL show that Site on the Dashboard.

### Requirement 9: Navigation shell

**User Story:** As any User, I want a navigation shell with working login, so that I can move around the application.

#### Acceptance Criteria

1. THE ProcessIQ_Frontend SHALL provide navigation entries for `/dashboard`, `/production` and `/admin`.
2. WHEN an unauthenticated visitor opens a protected route, THE ProcessIQ_Frontend SHALL redirect the visitor to the login page using a server-side check.
3. WHEN a User holding no Administrator Role opens `/admin`, THE ProcessIQ_Backend SHALL refuse the data requests that page makes with HTTP 403.
4. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states on every view that fetches data.
5. WHEN a User opens `/production`, THE ProcessIQ_Frontend SHALL list ProductionLines and Workstations for the selected Site.
6. IF the selected Site has no ProductionLines, THEN THE ProcessIQ_Frontend SHALL show an empty state on `/production`.

### Requirement 10: API standards

**User Story:** As a developer, I want consistent API behavior and documentation, so that later specs build on a predictable contract.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL serve all endpoints under `/api/v1/`.
2. THE ProcessIQ_Backend SHALL return a Controlled_Error_Response for every error response.
3. THE ProcessIQ_Backend SHALL include a Request_Correlation_ID on every response.
4. THE ProcessIQ_Backend SHALL publish an OpenAPI schema at `/api/schema/` covering every endpoint in this milestone.
5. IF a request body fails validation, THEN THE ProcessIQ_Backend SHALL return HTTP 400 with field-level details.
6. THE ProcessIQ_Backend SHALL read secrets only from environment variables.
7. THE Repository SHALL contain an `.env.example` file and no real secrets.

### Requirement 11: Development environment

**User Story:** As a developer, I want a reproducible local environment, so that the team can run the same stack.

#### Acceptance Criteria

1. THE Repository SHALL provide a Docker Compose definition that starts the frontend, backend, PostgreSQL and Redis services.
2. WHEN the Docker Compose stack is started with a populated `.env` file, THE ProcessIQ_Backend SHALL connect to PostgreSQL and apply database migrations successfully.
3. THE Repository SHALL contain a README describing how to start the stack and run the verification commands.
