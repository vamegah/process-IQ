# Requirements Document

## Introduction

Spec 06 of UCT ProcessIQ (ERD v1.0 Sections 8.11, 13, 14, 23.6 and 23.10). It delivers approval requests, configurable approval matrices with separation of duties, delegation and SLA escalation (open decision D-06), governance gates, the AI use-case registry and model release gate (open decision D-10), notifications, and the security and operations baseline needed before production.

Specs 01, 03, 04 and 05 create pending Approval_Requests. This spec routes and decides them.

**ERD coverage:** FR-APP-01 to FR-APP-06, FR-APM-01 to FR-APM-10, FR-GOV-01 to FR-GOV-12, FR-ADM-05, the security, monitoring, backup and incident-response items in Section 13, NFR-02, NFR-07, NFR-08, and acceptance criteria AC-10, AC-12, AC-26 and AC-30.

**Deferred:** approval analytics (ERD Section 15, "C").

**Depends on:** specs 00 to 05.

## Glossary

- **Approval_Request**: A request for a human decision on an action, with requester, action type, risk level, Site, subject, status and evidence.
- **Action_Type**: One of `capacity_plan`, `scenario_commit`, `capacity_expansion`, `demand_forecast_publish`, `corrective_action`, `process_change`, `fmea_control`, `improvement_project`, `pilot_activation`, `data_source_change`, `configuration_change`, `disposition` or `capture_mode_change`.
- **Approval_Matrix**: A set of Approval_Rules for one Site or the global default, with effective dates.
- **Approval_Rule**: For one Action_Type and risk level, the required Role, required approval count, sequential or parallel order, SLA hours and escalation Role, with optional conditions.
- **Approval_Decision**: One approver's decision of `approved`, `rejected` or `more_evidence` with a comment.
- **Delegation**: A time-limited transfer of a User's approval authority for listed Action_Types to another User.
- **Agent_Identity**: The identity under which an AI agent acts.
- **Governance_Gate**: A required review of type security review, AI use-case review, data residency review, model release gate, deployment gate or periodic review.
- **Gate_Review**: A reviewer's decision on a Governance_Gate of `approved`, `rejected` or `conditional`, with conditions and expiry.
- **AI_Use_Case**: A registered use of AI with risk classification, Sites, agent types, data classes and human-oversight flag.
- **Risk_Classification**: One of `low`, `medium`, `high` or `prohibited`.
- **Model_Release_Record**: The evidence that an AI_Model_Config passed evaluation, red-team testing and residency verification.
- **Notification**: A message to a User about a pending, escalated or decided Approval_Request or Governance_Gate.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **Repository**, **User**, **Role**, **Site**, **Accessible_Site**, **ProductionLine**, **AuditLog**, **Environment**, **Request_Correlation_ID**, **Controlled_Error_Response**: As defined in spec 00.
- **Capacity_Scenario**: As defined in spec 03.
- **AI_Model_Config**, **Kill_Switch**: As defined in spec 04.

## Requirements

### Requirement 1: Approval requests

**User Story:** As a Manufacturing Engineer, I want process changes and other controlled actions to go through approval requests, so that no controlled change happens without an authorized human decision.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store every Approval_Request with requester, Action_Type, risk level, Site, subject, status, evidence and creation time.
2. WHEN an Approval_Request is created, THE ProcessIQ_Backend SHALL select the Approval_Rule from the Site's Approval_Matrix, or from the global default when the Site has none, by Action_Type, risk level and conditions.
3. IF no Approval_Rule matches an Approval_Request, THEN THE ProcessIQ_Backend SHALL keep it pending, mark it `unroutable` and notify the Site's Administrators.
4. THE ProcessIQ_Backend SHALL execute the subject action of an Approval_Request only after the request reaches status `approved`.
5. WHEN a User calls `GET /api/v1/approvals/pending/`, THE ProcessIQ_Backend SHALL return the Approval_Requests the caller may decide at their Accessible_Sites.

### Requirement 2: Approval decisions

**User Story:** As an Operations Manager, I want to approve, reject or ask for more evidence, so that I can decide with enough information.

#### Acceptance Criteria

1. WHEN an eligible approver calls `POST /api/v1/approvals/{id}/decide/` with `approved`, `rejected` or `more_evidence` and a comment, THE ProcessIQ_Backend SHALL store an Approval_Decision.
2. WHEN the number of `approved` decisions reaches the Approval_Rule's required count, THE ProcessIQ_Backend SHALL set the Approval_Request to `approved`.
3. WHEN any approver records `rejected`, THE ProcessIQ_Backend SHALL set the Approval_Request to `rejected`.
4. WHEN an approver records `more_evidence`, THE ProcessIQ_Backend SHALL return the Approval_Request to the requester with the comment.
5. WHILE an Approval_Rule is sequential, THE ProcessIQ_Backend SHALL accept a decision only from the approver whose turn it is.
6. IF an Approval_Decision or a decided Approval_Request is changed, THEN THE ProcessIQ_Backend SHALL reject the operation.
7. WHEN an Approval_Decision is stored, THE ProcessIQ_Backend SHALL append an AuditLog row.

### Requirement 3: Separation of duties

**User Story:** As an Auditor / Compliance Reviewer, I want approvals made by independent humans, so that no one approves their own work and no AI approves anything.

#### Acceptance Criteria

1. IF the requester of an Approval_Request submits a decision on it, THEN THE ProcessIQ_Backend SHALL reject the decision.
2. IF an Agent_Identity submits any Approval_Decision or Gate_Review, THEN THE ProcessIQ_Backend SHALL reject it.
3. IF an approver does not hold the Approval_Rule's required Role at the Approval_Request's Site, THEN THE ProcessIQ_Backend SHALL reject the decision with HTTP 403.
4. WHEN an Agent_Identity creates an Approval_Request, THE ProcessIQ_Backend SHALL record the requesting agent and the User on whose behalf it acted.

### Requirement 4: Approval matrices

**User Story:** As an Administrator, I want approval matrices configurable per site, so that UCT sets ownership without a code change.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Approval_Matrices per Site and a global default with name, status and effective dates.
2. THE ProcessIQ_Backend SHALL store Approval_Rules with Action_Type, risk level, required Role, required count, sequential flag, SLA hours and escalation Role.
3. THE ProcessIQ_Backend SHALL support Approval_Rule conditions on Site, ProductionLine, capacity gap threshold, utilization threshold and value threshold.
4. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed a default Approval_Rule for every Action_Type, marked `pending_uct_confirmation`.
5. WHEN an Approval_Matrix or Approval_Rule changes, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `configuration_change` and append an AuditLog row with the values before and after.
6. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/config/approval-matrices/`, `GET, POST /api/v1/config/approval-matrices/{id}/rules/` and `GET, POST /api/v1/config/delegations/`.

### Requirement 5: Capacity ownership

**User Story:** As an Operations Manager, I want capacity planning owned by named people, so that capacity decisions are accountable.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store a named capacity planning owner per Site.
2. WHEN a Capacity_Scenario is submitted for commitment, THE ProcessIQ_Backend SHALL create an Approval_Request of Action_Type `scenario_commit` that records the scenario's inputs and assumptions.
3. WHEN a `scenario_commit` Approval_Request is approved, THE ProcessIQ_Backend SHALL create an approved capacity plan from the scenario.
4. WHEN a `capacity_expansion` Approval_Request's capacity gap is above the configured threshold, THE ProcessIQ_Backend SHALL route it to the Roles in the matching Approval_Rule.

### Requirement 6: Delegation and escalation

**User Story:** As an Operations Manager, I want to delegate approvals while away and have late approvals escalated, so that approvals do not stall.

#### Acceptance Criteria

1. WHEN an approved Delegation is active, THE ProcessIQ_Backend SHALL let the delegate decide the listed Action_Types for the delegating User.
2. WHEN a Delegation's end time passes, THE ProcessIQ_Backend SHALL stop accepting decisions under it.
3. WHEN an Approval_Request passes its SLA without a decision, THE ProcessIQ_Backend SHALL mark an SLA breach and notify the escalation Role.
4. WHEN a User calls `GET /api/v1/approvals/sla-breaches/`, THE ProcessIQ_Backend SHALL return breached Approval_Requests at the caller's Accessible_Sites.

### Requirement 7: Notifications

**User Story:** As an approver, I want notifications for requests that need me, so that I respond on time.

#### Acceptance Criteria

1. WHEN an Approval_Request is routed to a User, THE ProcessIQ_Backend SHALL send that User a Notification.
2. THE ProcessIQ_Backend SHALL store each User's notification preferences per Notification type and send Notifications only through enabled channels.
3. WHEN a User opens the approval dashboard, THE ProcessIQ_Frontend SHALL show pending approvals, SLA breaches and recent decisions.

### Requirement 8: AI use-case registry

**User Story:** As IT / Security, I want every AI use case registered and classified, so that high-risk uses get oversight and prohibited uses never run.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each AI_Use_Case with name, description, Risk_Classification, Sites, agent types, data classes, human-oversight flag, approver, status and next review date.
2. IF an AI_Use_Case is classified `prohibited`, THEN THE ProcessIQ_Backend SHALL reject its activation with a Controlled_Error_Response.
3. IF an agent run belongs to no active AI_Use_Case, THEN THE ProcessIQ_Backend SHALL refuse to start it.
4. WHEN a periodic review date passes, THE ProcessIQ_Backend SHALL mark the AI_Use_Case review overdue and notify its owner.
5. WHEN a Kill_Switch is activated or an AI incident is recorded, THE ProcessIQ_Backend SHALL open an incident review for the affected AI_Use_Cases.

### Requirement 9: Model release gate

**User Story:** As IT / Security, I want models released only with evaluation evidence, so that untested models do not reach users.

#### Acceptance Criteria

1. IF an AI_Model_Config has no approved Model_Release_Record, THEN THE ProcessIQ_Backend SHALL reject its activation.
2. THE ProcessIQ_Backend SHALL require each Model_Release_Record to contain evaluation results, red-team results and residency verification.
3. THE ProcessIQ_Backend SHALL expose `POST /api/v1/config/model-releases/`, `GET, POST /api/v1/config/ai-use-cases/` and `POST /api/v1/config/ai-use-cases/{id}/classify/`.

### Requirement 10: Governance gates

**User Story:** As IT / Security, I want releases blocked until security and deployment reviews pass, so that production only gets reviewed software.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Governance_Gates with type, subject scope, status, owner Role and checklist items with their evidence requirements.
2. WHEN a reviewer submits a Gate_Review, THE ProcessIQ_Backend SHALL require evidence for every checklist item marked evidence-required.
3. IF a release is promoted to the Production Environment while its security review gate or deployment gate is not approved, THEN THE ProcessIQ_Backend SHALL block the promotion.
4. WHILE a Gate_Review is `conditional`, THE ProcessIQ_Backend SHALL block full activation until every recorded condition is marked verified.
5. WHEN a Gate_Review's expiry passes, THE ProcessIQ_Backend SHALL return the Governance_Gate to pending.
6. IF a stored Gate_Review is changed, THEN THE ProcessIQ_Backend SHALL reject the operation.
7. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/config/governance-gates/`, `GET, POST /api/v1/config/governance-gates/{id}/checklists/`, `POST /api/v1/config/governance-gates/{id}/review/` and `GET /api/v1/config/governance/dashboard/`.
8. WHEN a User opens the governance dashboard, THE ProcessIQ_Frontend SHALL show gates by status, expiring approvals, overdue reviews and blocked releases.

### Requirement 11: Security baseline

**User Story:** As IT / Security, I want the security baseline in place, so that the platform can pass a security review before production.

#### Acceptance Criteria

1. WHILE the Environment is Staging or Production, THE ProcessIQ_Backend SHALL accept connections only over TLS.
2. THE ProcessIQ_Backend SHALL store the database, object storage and backups with encryption at rest in Staging and Production.
3. THE ProcessIQ_Backend SHALL write structured logs that include the Request_Correlation_ID and contain no secrets, passwords, tokens or raw AI prompts.
4. THE ProcessIQ_Backend SHALL export request metrics and traces through OpenTelemetry and report unhandled errors to the error tracker.
5. WHEN an alert threshold for error rate or latency is crossed, THE ProcessIQ_Backend SHALL raise an alert to IT / Security.
6. THE ProcessIQ_Backend SHALL run scheduled database backups and a documented restore test whose result is recorded.
7. THE Repository SHALL contain a security incident and AI incident response procedure.
8. WHEN a dashboard page loads a normal dataset of one Site and one year of records, THE ProcessIQ_Frontend SHALL render it within the response time agreed in the design.

<!-- ERD v1.1 additions (ADR-010). Requirements 12 and 13 extend this spec; Requirements 1 to 11 are unchanged.
     ERD v1.1 coverage: FR-GOVX-07, FR-GOVX-08, FR-CFG-GOVX-04, FR-CFG-GOVX-06 (ECP routing default),
     AC-GOVX-04, AC-58, and the new Action_Types from ADR-010 decision 7. -->

### Requirement 12: Engineering change proposals

**User Story:** As a Manufacturing Engineer, I want every change to validated parameters to go through an engineering change proposal, so that no validated setting changes without risk review and authorized approval.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Engineering_Change_Proposal with title, description, affected parameters, risk assessment, status, requester, approver and implementation record.
2. IF a proposed change touches validated process parameters, torque settings, pressure limits, welding parameters or work instructions, THEN THE ProcessIQ_Backend SHALL require it to be an Engineering_Change_Proposal.
3. WHEN a User calls `POST /api/v1/engineering-change-proposals/{id}/approve/`, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `process_change` whose subject is the Engineering_Change_Proposal, routed by the Approval_Matrix.
4. IF `POST /api/v1/engineering-change-proposals/{id}/implement/` is called before the Approval_Request is approved, THEN THE ProcessIQ_Backend SHALL reject it.
5. IF an Agent_Identity or a User without the required Role at the Site records an implementation, THEN THE ProcessIQ_Backend SHALL reject it.
6. WHEN an authorized User records an implementation, THE ProcessIQ_Backend SHALL store the implementing User and time and append an AuditLog row.
7. THE ProcessIQ_Backend SHALL make the risk assessment fields configurable and SHALL route Engineering_Change_Proposals through the existing Approval_Matrix by default.
8. THE Tool_Registry SHALL provide `create_engineering_change_proposal`, which creates the proposal in draft and SHALL NOT approve or implement it.
9. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/engineering-change-proposals/`.

### Requirement 13: Additional action types

**User Story:** As an Administrator, I want approval routing for the new controlled actions, so that every v1.1 approval follows the same rules.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL support the additional Action_Types `monitoring_model_approval`, `classification_model_approval`, `vm_model_approval`, `golden_profile_approval`, `transfer_apply`, `capacity_plan_freeze` and `evidence_pack_export`.
2. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed a default Approval_Rule for each additional Action_Type, marked `pending_uct_confirmation`.
3. THE ProcessIQ_Backend SHALL apply separation of duties (Requirement 3) to every additional Action_Type.

Additional glossary terms for Requirements 12 and 13: **Engineering_Change_Proposal** is a controlled proposal to change a validated parameter or work instruction, with its risk assessment, decided by an Approval_Request. **Tool_Registry** is defined in spec 04.

**Note from spec 01 (ADR-013, appended 2026-12-24):** Spec 01 answers a request to enable a non-file Data_Source or to change a Priority_Rank with HTTP 409 and error code `approval_required`, applies nothing and appends an AuditLog row. Spec 06 must replace that 409 in the Data Source service with creation of a pending Approval_Request of Action_Type `data_source_change`, and apply the change only after approval.
