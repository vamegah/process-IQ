# Requirements Document

## Introduction

Spec 09 of UCT ProcessIQ (ERD v1.1 Group F, adopted by ADR-010). It delivers golden profiles derived from best-performing runs, replication bundles that package a golden profile with its control plan and work instruction, the site-transfer readiness gate, controlled application of transfers, and simulated what-if trials. It adds the Golden Batch and Transfer Readiness agents and the transfer part of configuration group 23.21.

A golden profile proposes targets and limits. It never replaces the control limits that `spc_service` calculates from the actual process, and its values take effect only through an approved Approval_Request (ADR-010 decision 5).

**ERD v1.1 coverage:** FR-GLD-01 to FR-GLD-10, FR-GOVX-09, FR-CAPX-02 (link to the readiness gate), FR-AGENT-16, FR-CFG-KNWX-05, FR-CFG-KNWX-06, FR-CFG-KNWX-07 (transfer gate default), the `golden_profile_service` row of Section 12, the `/golden-profiles` and `/transfers` routes, and acceptance criteria AC-GLD-01 to AC-GLD-04, AC-GOVX-05, AC-52 to AC-54 and AC-59.

**Depends on:** specs 00 to 08.

## Glossary

- **Production_Run**: A completed production period of one Product at one Workstation with one Recipe version, identified from stored production records.
- **Golden_Profile**: An approved, versioned set of proposed centerlines and limits for one Workstation, Product and Recipe, derived from selected best-performing Production_Runs.
- **Replication_Bundle**: A Golden_Profile packaged with its Control_Plan and work instruction for transfer from a source Site to a target Site.
- **Site_Transfer**: A request to move a product or process from a source Site to a target Site.
- **Readiness_Gate**: The set of checks a target Site must pass before a Site_Transfer or Replication_Bundle is applied: approved procedure available, personnel trained, equipment calibrated and Control_Plan validated.
- **Virtual_Trial**: A simulated run of parameter or schedule changes whose results are labeled as simulated.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Site**, **Accessible_Site**, **Workstation**, **AuditLog**, **Illustrative_Data_Label**: As defined in spec 00.
- **Product**: As defined in spec 01.
- **Analytics_Engine**, **Analysis_Result**, **Algorithm_Version**, **Scenario_Input**: As defined in spec 02.
- **Capacity_Pool_Entry**: As defined in spec 03 Requirement 19.
- **Specialist_Agent**, **Tool_Registry**, **Knowledge_Document**, **Evidence**: As defined in spec 04.
- **ImprovementProject**: As defined in spec 05.
- **Approval_Request**: As defined in spec 06.
- **Pending_Confirmation_Flag**: As defined in spec 07.
- **Recipe**, **Control_Plan**: As defined in spec 08.

## Requirements

### Requirement 1: Golden profile derivation

**User Story:** As a Manufacturing Engineer, I want best-performing runs identified and turned into recommended targets, so that good performance becomes the standard.

#### Acceptance Criteria

1. WHEN a User requests a Golden_Profile for a Workstation, Product and Recipe, THE ProcessIQ_Backend SHALL identify the best-performing Production_Runs and derive proposed centerlines and limits with the Analytics_Engine `golden_profile_service`.
2. IF fewer Production_Runs than the configured minimum are available, THEN THE ProcessIQ_Backend SHALL refuse the derivation and return `insufficient_data`.
3. THE `golden_profile_service` SHALL check that the selected Production_Runs are in statistical control before deriving values from them.
4. THE ProcessIQ_Backend SHALL store each Golden_Profile with derivation method, source Production_Run ids, proposed values, Algorithm_Version, status and approver.
5. THE ProcessIQ_Frontend SHALL label Golden_Profile values as proposed until the Golden_Profile is approved, and SHALL show them separately from SPC control limits.
6. THE ProcessIQ_Backend SHALL make the derivation method and minimum source run count configurable.

### Requirement 2: Golden profile approval and versions

**User Story:** As a Quality Engineer, I want golden profiles approved and versioned, so that no standard changes without review.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/golden-profiles/{id}/approve/`, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `golden_profile_approval`.
2. IF a Golden_Profile is not approved, THEN THE ProcessIQ_Backend SHALL NOT use it as a standard or in a Replication_Bundle.
3. WHEN an approved Golden_Profile is changed, THE ProcessIQ_Backend SHALL store a new version that needs approval and keep the earlier version.
4. WHEN a User calls `GET /api/v1/golden-profiles/`, THE ProcessIQ_Backend SHALL return only Golden_Profiles at the caller's Accessible_Sites.

### Requirement 3: Replication bundles

**User Story:** As an Operations Manager, I want a proven profile packaged with its control plan and instructions, so that another line or site can adopt it.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/golden-profiles/{id}/bundles/`, THE ProcessIQ_Backend SHALL create a Replication_Bundle with the approved Golden_Profile, its Control_Plan, its work instruction Knowledge_Document, the source Site and the target Site.
2. IF the Control_Plan or work instruction in a Replication_Bundle is not an approved version, THEN THE ProcessIQ_Backend SHALL reject the bundle.
3. THE ProcessIQ_Backend SHALL require the User to have access to both the source and the target Site to create a Replication_Bundle.

### Requirement 4: Site-transfer readiness gate

**User Story:** As a Quality Engineer, I want every transfer checked against the receiving site's readiness, so that a process is never moved to a site that cannot run it.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store, for each Site_Transfer, the Readiness_Gate checks, the Evidence for each check, the status (`ready` or `blocked`) and the reviewer.
2. IF any Readiness_Gate check lacks Evidence, THEN THE ProcessIQ_Backend SHALL set the status to `blocked` and list the missing checks.
3. WHEN a User calls `GET /api/v1/transfers/{id}/readiness/`, THE ProcessIQ_Backend SHALL return each check, its Evidence and the overall status.
4. THE ProcessIQ_Backend SHALL make the Readiness_Gate checklist configurable per source and target Site pair.
5. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed a Readiness_Gate that requires all four checks, with the Pending_Confirmation_Flag.
6. WHEN a Capacity_Pool_Entry shows a transfer as eligible or conditional, THE ProcessIQ_Frontend SHALL link it to the Readiness_Gate of the matching Site_Transfer.

### Requirement 5: Applying a transfer

**User Story:** As an Operations Manager, I want transfers applied only through approval, so that moving a process is a controlled action.

#### Acceptance Criteria

1. IF a Site_Transfer or Replication_Bundle is applied while its Readiness_Gate is `blocked`, THEN THE ProcessIQ_Backend SHALL reject it and list the missing checks.
2. WHEN a User calls `POST /api/v1/transfers/{id}/apply/` for a `ready` transfer, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `transfer_apply`.
3. WHEN a `transfer_apply` Approval_Request is approved, THE ProcessIQ_Backend SHALL record the application, the approver and the time, and append an AuditLog row.
4. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/transfers/`.

### Requirement 6: Virtual trials

**User Story:** As a Manufacturing Engineer, I want to try parameter or schedule changes in simulation first, so that production material is not spent on ideas that will not work.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/process/virtual-trials/` with parameter or schedule changes, THE ProcessIQ_Backend SHALL calculate the simulated result with the Analytics_Engine and store it with its Scenario_Input.
2. THE ProcessIQ_Frontend SHALL label every Virtual_Trial result as simulated and SHALL NOT display it as a production result.
3. THE ProcessIQ_Backend SHALL link every Virtual_Trial result to its Scenario_Input.
4. THE ProcessIQ_Backend SHALL allow a Virtual_Trial to be linked to an ImprovementProject and record whether it led to a physical trial.

### Requirement 7: Agents

**User Story:** As an Operations Manager, I want agents to find golden runs and assemble readiness evidence, so that replication is faster without losing control.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL provide the Golden Batch and Transfer Readiness Specialist_Agents.
2. THE Tool_Registry SHALL provide `derive_golden_profile`, `evaluate_transfer_readiness` and `simulate_virtual_trial`.
3. THE Tool_Registry SHALL provide no tool that applies a transfer or changes a control limit.
4. WHEN one of these agents recommends a transfer or a limit change, THE ProcessIQ_Backend SHALL record it as a proposal that needs human approval.

### Requirement 8: Pages

**User Story:** As a Manufacturing Engineer, I want golden profiles and transfers in their own pages, so that replication work is easy to follow.

#### Acceptance Criteria

1. WHEN a User opens `/golden-profiles`, THE ProcessIQ_Frontend SHALL list Golden_Profiles with derivation method, source runs, status and version for the selected Site.
2. WHEN a User opens `/transfers`, THE ProcessIQ_Frontend SHALL list Site_Transfers with their Readiness_Gate status and missing checks.
3. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states on both pages.
4. WHERE a value on these pages comes from simulated data, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.
