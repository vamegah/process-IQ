# Requirements Document

## Introduction

Spec 07 of UCT ProcessIQ (ERD v1.0 Section 23). It turns the remaining open decisions into configuration managed in the Administration UI: pilot programs and feature flags (D-01), enterprise identity providers and SSO (D-03), retention policies and legal holds (D-05), KPI definitions, baselines, targets and pilot success criteria (D-07), and the integration roadmap and data contracts (D-09). It also delivers the cross-cutting configuration rules: change audit, approval, seeded defaults marked `pending_uct_confirmation`, the "Decisions requiring confirmation" panel, configuration health, and export and import bundles.

D-02 is delivered in spec 01, D-04 in spec 04, D-06 and D-10 in spec 06, and D-08 in spec 05. Their seeded defaults and confirmation flags follow the cross-cutting rules in this spec.

**ERD coverage:** FR-PILOT-01 to FR-PILOT-10, FR-IDP-01 to FR-IDP-07, FR-IDP-09, FR-IDP-10, FR-RET-01 to FR-RET-10, FR-KPI-01 to FR-KPI-10, FR-INT-01 to FR-INT-10, FR-CFG-01 to FR-CFG-10, FR-ADM-04, FR-DATA-ARCH-08, the seeded defaults in Section 23.14, the definition of done in Section 23.15, and acceptance criteria AC-21, AC-23, AC-25, AC-27, AC-29 and AC-31.

**Depends on:** specs 00 to 06. A SAML library and an OIDC client library need ADRs before they are added (R-01).

## Glossary

- **Configuration_Service**: The `backend/apps/configuration/` app and its `/api/v1/config/` endpoints.
- **Configuration_UI**: The `/admin/configuration` pages of ProcessIQ_Frontend.
- **Configuration_Entity**: Any stored configuration record managed by the Configuration_Service.
- **Pending_Confirmation_Flag**: The status `pending_uct_confirmation` on a seeded default not yet confirmed by UCT.
- **Pilot_Program**: A first deployment scope with status, dates, baseline period, owner and approval status.
- **Pilot_Scope**: The Site, optional ProductionLine and optional Product_Family of a Pilot_Program.
- **Feature_Flag**: An on or off setting for a feature key at global, Site, ProductionLine or Pilot_Program scope.
- **Identity_Provider**: A registered enterprise login service using OIDC, OAuth 2.0 or SAML.
- **Claim_Mapping**: A rule that maps an Identity_Provider claim to a User attribute.
- **Role_Mapping**: A rule that maps an Identity_Provider group to a Role and Site scope.
- **Session_Policy**: Token lifetimes, idle timeout and concurrent session limit for an Identity_Provider.
- **Break_Glass_Account**: A time-limited local administrator account for emergencies.
- **Record_Class**: A category of stored data with its own retention, such as production records, AI traces or audit logs.
- **Retention_Policy**: Retention days, archive rule and approval requirement for one Record_Class globally or per Site.
- **Retention_Run**: One execution of the retention job with candidate, archived and purged counts.
- **Legal_Hold**: A block on purging records in a scope until released.
- **KPI_Definition**: A KPI code, name, unit, direction and the Analytics_Engine service that calculates it.
- **KPI_Baseline**: A KPI value for a Site, line and optional Product_Family over a baseline period, with sample size, method and approval status.
- **KPI_Target**: A target value and date for a KPI and scope.
- **Success_Criterion**: A pilot rule with KPI, baseline, target, minimum improvement, statistical test, confidence level and evaluation window.
- **Criteria_Evaluation**: One evaluation of a Success_Criterion with observed value, statistical result and met or not met.
- **Roadmap_Item**: A planned integration with system, data domain, priority rank, phase, status, owner, dependencies and target date.
- **Readiness_Check**: One gating item of a Roadmap_Item: data contract, security review, access approved, mapping tested or mock connector validated.
- **Data_Contract**: A versioned schema for one entity of one integration, with an owner.
- **Configuration_Bundle**: An exported file of Configuration_Entities with a checksum, used to promote configuration between Environments.
- **Approval_Request**: As defined in spec 06.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Role**, **Site**, **ProductionLine**, **Accessible_Site**, **AuditLog**, **Environment**, **Local_Development_IdP**, **Controlled_Error_Response**, **Illustrative_Data_Label**: As defined in spec 00.
- **Product_Family**, **Data_Source**, **Mock_Connector**: As defined in spec 01.
- **Analytics_Engine**: As defined in spec 02.

## Requirements

### Requirement 1: Configuration changes

**User Story:** As an Administrator, I want every configuration change audited and approved where required, so that decisions are traceable and controlled.

#### Acceptance Criteria

1. THE Configuration_Service SHALL accept changes to Configuration_Entities only through the Configuration_UI and the versioned `/api/v1/config/` endpoints.
2. WHEN a Configuration_Entity changes, THE Configuration_Service SHALL append an AuditLog row with actor, values before and after, timestamp and reason.
3. WHERE a Configuration_Entity type requires approval, THE Configuration_Service SHALL create a pending Approval_Request and SHALL NOT apply the change until it is approved.
4. THE Configuration_UI SHALL show each pending, approved and rejected configuration change with its status.
5. THE Configuration_Service SHALL enforce Role and Site scope and rate limits on every `/api/v1/config/` endpoint.
6. IF a User who holds none of the Administrator, Data Owner, IT / Security or Auditor / Compliance Reviewer Roles opens `/admin/configuration`, THEN THE ProcessIQ_Backend SHALL refuse its data requests with HTTP 403.
7. WHEN an authorized User reverts a configuration change, THE Configuration_Service SHALL restore the earlier values from the audit history as a new change.

### Requirement 2: Seeded defaults and confirmation panel

**User Story:** As an Administrator, I want safe defaults that show which decisions UCT still has to confirm, so that the product works before every decision is final.

#### Acceptance Criteria

1. WHEN the ProcessIQ_Backend is first deployed, THE Configuration_Service SHALL seed the defaults listed in ERD Section 23.14 for all ten decision areas, each with the Pending_Confirmation_Flag.
2. THE Configuration_UI SHALL show a "Decisions requiring confirmation" panel that lists every Configuration_Entity with the Pending_Confirmation_Flag.
3. WHEN an authorized User confirms a seeded default, THE Configuration_Service SHALL remove its Pending_Confirmation_Flag and append an AuditLog row.
4. THE Configuration_UI SHALL show seeded KPI targets with an Illustrative_Data_Label until they are confirmed.

### Requirement 3: Configuration health and bundles

**User Story:** As IT / Security, I want a configuration health check and portable bundles, so that environments are configured correctly and consistently.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/config/health/`, THE Configuration_Service SHALL return each missing or invalid configuration item and whether it blocks pilot activation.
2. WHEN a User calls `POST /api/v1/config/bundles/export/`, THE Configuration_Service SHALL return a Configuration_Bundle with a checksum and no secret values.
3. WHEN a User calls `POST /api/v1/config/bundles/import/`, THE Configuration_Service SHALL verify the checksum and validate every entity before applying any of them.
4. IF any entity in an imported Configuration_Bundle fails validation, THEN THE Configuration_Service SHALL apply none of the bundle and return the failing entities.
5. IF the Environment is Production and a configuration enables the Local_Development_IdP, THEN THE Configuration_Service SHALL reject it.

### Requirement 4: Pilot programs

**User Story:** As an Operations Manager, I want the pilot site, line and product family configured, so that the first deployment has a defined scope.

#### Acceptance Criteria

1. WHEN an Administrator creates a Pilot_Program, THE Configuration_Service SHALL require at least one Site and accept an optional ProductionLine and Product_Family in its Pilot_Scope.
2. THE Configuration_Service SHALL support the Pilot_Program statuses draft, active, paused and closed.
3. IF a request activates a Pilot_Program while another Pilot_Program is active, THEN THE Configuration_Service SHALL return HTTP 400 naming the active program.
4. WHEN a Pilot_Program is activated or closed, THE Configuration_Service SHALL require an approved Approval_Request of Action_Type `pilot_activation` and append an AuditLog row.
5. IF a Pilot_Program's readiness checklist (data source, identity provider, retention, approval matrix, KPI targets and governance gate configured) is incomplete, THEN THE Configuration_Service SHALL reject its activation and list the missing items.
6. WHILE a Pilot_Program is active, THE ProcessIQ_Frontend SHALL default the Dashboard, AI Assistant, Analytics and Capacity views to the Pilot_Scope for Users who can access it, and show the Pilot_Scope on the Dashboard.
7. IF a User without access to the Pilot_Scope requests pilot data, THEN THE ProcessIQ_Backend SHALL return HTTP 403.
8. WHEN a Pilot_Scope changes, THE Configuration_Service SHALL apply it to later scoping and reporting and SHALL NOT change historical records.
9. WHEN the ProcessIQ_Backend is first deployed, THE Configuration_Service SHALL seed a DEMO-PILOT Pilot_Program on simulated data, labeled as demonstration data.
10. THE Configuration_Service SHALL expose `GET, POST /api/v1/config/pilot-programs/`, `GET, PATCH /api/v1/config/pilot-programs/{id}/`, `POST /api/v1/config/pilot-programs/{id}/activate/` and `POST /api/v1/config/pilot-programs/{id}/close/`.

### Requirement 5: Feature flags

**User Story:** As an Administrator, I want feature flags at several scopes, so that features can be turned on for a pilot without a redeploy.

#### Acceptance Criteria

1. WHEN a feature is evaluated, THE Configuration_Service SHALL use the most specific Feature_Flag in the order Pilot_Program, ProductionLine, Site, global.
2. WHEN a Feature_Flag changes, THE ProcessIQ_Backend SHALL apply the new value from the next request onward without a redeploy.
3. WHEN a User calls `GET /api/v1/config/feature-flags/`, THE Configuration_Service SHALL return the evaluated flags for the caller's current Site and Pilot_Program.

### Requirement 6: Identity providers

**User Story:** As IT / Security, I want enterprise single sign-on configured in the application, so that Users log in with UCT identities.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL support OIDC as the default login protocol and SAML as a configurable option.
2. THE Configuration_Service SHALL store each Identity_Provider with protocol, discovery URL, client id, a secret manager reference for the client secret, scopes, enabled flag, default flag, JIT provisioning flag and MFA-required flag.
3. IF a request or stored record would contain an Identity_Provider client secret in plain text, THEN THE Configuration_Service SHALL reject it.
4. WHEN a User logs in through an Identity_Provider, THE ProcessIQ_Backend SHALL derive the User's attributes from Claim_Mappings and the User's Roles and Site scopes from Role_Mappings.
5. IF JIT provisioning is disabled and an unknown User logs in, THEN THE ProcessIQ_Backend SHALL deny access and append an AuditLog row.
6. WHERE an Identity_Provider has MFA-required disabled, THE Configuration_UI SHALL show a warning on that Identity_Provider.
7. THE Configuration_Service SHALL store a Session_Policy per Identity_Provider.
8. WHEN a User logs in through an Identity_Provider, THE ProcessIQ_Backend SHALL apply that Identity_Provider's Session_Policy token lifetimes, idle timeout and concurrent session limit.
9. WHEN an Identity_Provider configuration changes, THE Configuration_Service SHALL require an approved Approval_Request.
10. WHEN a User calls `POST /api/v1/config/identity-providers/{id}/test/`, THE Configuration_Service SHALL check discovery URL reachability, client credentials and claim mappings and return the result without any secret.
11. THE ProcessIQ_Backend SHALL return no Identity_Provider client secret through any API.
12. THE Configuration_Service SHALL expose `GET, POST /api/v1/config/identity-providers/`, `PATCH /api/v1/config/identity-providers/{id}/`, `GET, POST /api/v1/config/identity-providers/{id}/role-mappings/` and `POST /api/v1/config/identity-providers/{id}/set-default/`.

### Requirement 7: Break-glass access

**User Story:** As IT / Security, I want an emergency administrator login that is tightly controlled, so that UCT can recover access if SSO fails.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL allow a Break_Glass_Account login only while the account has an approved Approval_Request and its expiry has not passed.
2. WHEN a Break_Glass_Account logs in, THE ProcessIQ_Backend SHALL append a high-severity AuditLog row and notify IT / Security.
3. WHEN a Break_Glass_Account's expiry passes, THE ProcessIQ_Backend SHALL disable it.

### Requirement 8: Retention policies

**User Story:** As a Data Owner, I want retention set per record class, so that data is kept as long as required and no longer.

#### Acceptance Criteria

1. THE Configuration_Service SHALL store a Retention_Policy per Record_Class globally and optionally per Site, and SHALL apply the Site policy where one exists.
2. THE Configuration_Service SHALL support at least the Record_Classes production records, measurement records, defect records, investigations, root cause records, evidence files, AI traces, audit logs, approval records, knowledge documents, imports and capacity snapshots.
3. IF a Retention_Policy for audit logs or approval records is set below its configured minimum, THEN THE Configuration_Service SHALL reject it.
4. WHEN a Retention_Policy changes, THE Configuration_Service SHALL require an approved Approval_Request and append an AuditLog row.
5. THE Configuration_Service SHALL expose `GET, POST /api/v1/config/retention-policies/`, `PATCH /api/v1/config/retention-policies/{id}/`, `POST /api/v1/config/retention-policies/{id}/approve/`, `GET /api/v1/config/retention-runs/`, `POST /api/v1/config/retention-runs/dry-run/` and `GET, POST /api/v1/config/legal-holds/`.

### Requirement 9: Retention runs and legal holds

**User Story:** As a Data Owner, I want retention applied by a verifiable job with legal holds respected, so that purges are safe and provable.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL run the retention job on a schedule in a background worker and store a Retention_Run with candidate, archived and purged counts.
2. WHEN a dry run is requested, THE ProcessIQ_Backend SHALL report candidate counts without archiving or purging any record.
3. WHERE a Retention_Policy requires archiving, THE ProcessIQ_Backend SHALL archive each record to object storage and record the archive location and checksum before purging it.
4. WHILE a Legal_Hold covers a record, THE ProcessIQ_Backend SHALL NOT purge it, and the Retention_Run SHALL report the held count.
5. WHILE an Investigation or CorrectiveAction is open, THE ProcessIQ_Backend SHALL NOT purge AI traces or evidence linked to it, nor during the configured grace period after its closure.
6. THE ProcessIQ_Backend SHALL provide no retention operation that deletes or modifies AuditLog rows or approval records.
7. WHEN a User opens the retention view, THE Configuration_UI SHALL show each Record_Class policy, the last run, the next run and active exceptions and Legal_Holds.

### Requirement 10: KPI definitions and baselines

**User Story:** As an Operations Manager, I want KPI definitions and approved baselines, so that improvement is measured against agreed starting points.

#### Acceptance Criteria

1. THE Configuration_Service SHALL store each KPI_Definition with code, name, unit, direction and the Analytics_Engine service that calculates it.
2. THE Configuration_Service SHALL store each KPI_Baseline with Site, ProductionLine, optional Product_Family, baseline period, value, sample size, method and status.
3. WHEN a KPI_Baseline is calculated, THE Configuration_Service SHALL obtain its value and sample size from the Analytics_Engine.
4. IF a Success_Criterion or improvement verification references a KPI_Baseline that is not approved, THEN THE Configuration_Service SHALL reject it.
5. WHEN an approved KPI_Baseline or KPI_Target is changed, THE Configuration_Service SHALL store a new version that needs approval and keep the earlier version.
6. THE Configuration_Service SHALL expose `GET, POST /api/v1/config/kpi-definitions/`, `GET, POST /api/v1/config/kpi-baselines/`, `POST /api/v1/config/kpi-baselines/{id}/approve/`, `GET, POST /api/v1/config/success-criteria/`, `POST /api/v1/config/success-criteria/{id}/evaluate/` and `GET /api/v1/config/success-criteria/{id}/evaluations/`.

### Requirement 11: Pilot success criteria

**User Story:** As an Operations Manager, I want pilot success criteria evaluated statistically, so that the pilot result is not decided by a temporary fluctuation.

#### Acceptance Criteria

1. THE Configuration_Service SHALL store each Success_Criterion with Pilot_Program, KPI, baseline, target, minimum improvement, statistical test, confidence level and evaluation window.
2. WHEN a Success_Criterion is evaluated on schedule or on demand, THE Configuration_Service SHALL calculate the observed value and the statistical result with the Analytics_Engine and store a Criteria_Evaluation.
3. THE Configuration_Service SHALL record in every Criteria_Evaluation whether the change is statistically meaningful or a temporary fluctuation.
4. WHEN the pilot dashboard opens, THE ProcessIQ_Frontend SHALL show each Success_Criterion with baseline, target, observed value and met or not met.
5. IF no validated baseline cost and approved calculation method exist, THEN THE ProcessIQ_Backend SHALL NOT calculate or show any financial savings value.
6. WHEN a Pilot_Program's evaluation window ends, THE ProcessIQ_Backend SHALL generate a pilot evaluation report from stored Criteria_Evaluations.

### Requirement 12: Integration roadmap

**User Story:** As IT / Security, I want integrations gated by readiness checks, so that no integration goes live before it is safe.

#### Acceptance Criteria

1. THE Configuration_Service SHALL store each Roadmap_Item with system, data domain, priority rank, phase 1 to 4, status, owner, dependencies, gating criteria and target date.
2. THE Configuration_Service SHALL seed Roadmap_Items for demand forecasting and capacity planning integrations with explicit priority ranks and phases.
3. IF a Roadmap_Item is activated while any Readiness_Check is incomplete, THEN THE Configuration_Service SHALL reject the activation and list the incomplete checks.
4. IF a Roadmap_Item is activated before the prerequisites of earlier phases are met, THEN THE Configuration_Service SHALL reject the activation.
5. WHEN a Roadmap_Item is activated, THE Configuration_Service SHALL require an approved Approval_Request and append an AuditLog row.
6. THE Configuration_Service SHALL store Data_Contracts per Roadmap_Item and entity with schema, version and owner.
7. WHEN a User opens the roadmap view, THE Configuration_UI SHALL show each Roadmap_Item's status, blockers and readiness percentage.
8. WHERE the dependency view is opened, THE Configuration_UI SHALL show which Roadmap_Items depend on which.
9. THE Configuration_Service SHALL expose `GET, POST /api/v1/config/integration-roadmap/`, `PATCH /api/v1/config/integration-roadmap/{id}/`, `POST /api/v1/config/integration-roadmap/{id}/checks/`, `POST /api/v1/config/integration-roadmap/{id}/activate/`, `GET, POST /api/v1/config/data-contracts/` and `GET /api/v1/config/integration-roadmap/blockers/`.
10. THE ProcessIQ_Backend SHALL provide no integration endpoint that writes to an external system.
