# Requirements Document

## Introduction

Spec 05 of UCT ProcessIQ (ERD v1.0 Sections 8.6 to 8.10 and 23.8, Phase 3 "Improvement Automation"). It delivers nonconformance management, corrective and preventive actions with verification, FMEA, digital 6S audits with photo evidence and audit capture modes (open decision D-08), Kaizen suggestions and PDCA improvement projects, Lean improvement tracking, and the improvement parts of the Dashboard.

**ERD coverage:** FR-QA-01 to FR-QA-08 (management part), FR-LEAN-04, FR-LEAN-06, FR-AUD-01 to FR-AUD-05, FR-KAI-01 to FR-KAI-06, FR-KNOW-04, FR-KNOW-05, FR-DASH-07, FR-DASH-08, FR-MOB-01 to FR-MOB-10, NFR-13, and acceptance criteria AC-10, AC-11 and AC-28.

**Deferred:** offline-capable PWA beyond the D-08 settings, computer vision for 6S, and native mobile apps (ERD Section 15, "C"). FR-AUD-06 (mobile or tablet capture) is met by the responsive browser capture in Requirement 7.

**Depends on:** specs 00 to 04. Approval decisions come from spec 06; until then, actions that need approval stay pending.

## Glossary

- **Nonconformance**: A recorded failure to meet a requirement, linked to a defect, with disposition and status.
- **CorrectiveAction**: A tracked corrective or preventive action with owner, due date, status and source.
- **Verification_Record**: The recorded result of checking that a CorrectiveAction or ImprovementProject worked.
- **FMEA**: A failure mode and effects analysis for one process with title, revision and status.
- **FMEA_Item**: One failure mode in an FMEA with severity, occurrence, detection, risk priority number, action priority and controls.
- **Audit**: A digital 6S audit at a Site, created from an Audit_Template.
- **Audit_Template**: A reusable list of 6S check items with categories.
- **Audit_Finding**: One problem found in an Audit with category, severity, description, status and optional photos.
- **Capture_Mode**: A Site's audit capture setting, either `online_only` or `offline_enabled`.
- **Offline_Draft**: An Audit captured on a device without connection and waiting to sync.
- **KaizenSuggestion**: An improvement idea submitted by a User.
- **ImprovementProject**: A PDCA continuous improvement project with owner, milestones, actions, target date and improvement metrics.
- **Improvement_Metric**: A baseline, target and actual value of one measure for an ImprovementProject.
- **Approved_Baseline**: A KPI baseline approved under spec 07.
- **Approval_Request**: The approval record delivered by spec 06.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Role**, **Site**, **Accessible_Site**, **ProductionLine**, **Workstation**, **Environment**, **Dashboard**, **AuditLog**, **Illustrative_Data_Label**: As defined in spec 00.
- **Analytics_Engine**, **Analysis_Result**: As defined in spec 02.
- **Investigation**, **Evidence**, **Knowledge_Document**: As defined in spec 04.

## Requirements

### Requirement 1: Nonconformances

**User Story:** As a Quality Engineer, I want nonconformances managed, so that every quality failure has a disposition and an owner.

#### Acceptance Criteria

1. WHEN an authorized User records a Nonconformance for a defect, THE ProcessIQ_Backend SHALL store it with disposition, status and detection time.
2. WHEN a User calls `GET /api/v1/quality/nonconformances/`, THE ProcessIQ_Backend SHALL return only Nonconformances at the caller's Accessible_Sites.
3. IF a request sets a Nonconformance disposition to release or use-as-is, THEN THE ProcessIQ_Backend SHALL create a pending Approval_Request and SHALL NOT apply the disposition until it is approved by a human.
4. WHEN an authorized User calls `POST /api/v1/quality/inspections/`, THE ProcessIQ_Backend SHALL store the inspection record with inspector, type and result.

### Requirement 2: Corrective actions

**User Story:** As a Quality Engineer, I want corrective actions tracked to verified closure, so that problems stay fixed.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/quality/corrective-actions/`, THE ProcessIQ_Backend SHALL store a CorrectiveAction with owner, due date, status and its source Investigation, Nonconformance, FMEA_Item or Audit_Finding.
2. WHEN an authorized User calls `POST /api/v1/quality/corrective-actions/{id}/verify/`, THE ProcessIQ_Backend SHALL store a Verification_Record with result, verifier and Evidence.
3. IF a request closes a CorrectiveAction that has no passing Verification_Record, THEN THE ProcessIQ_Backend SHALL reject it.
4. IF an agent identity attempts to close or verify a CorrectiveAction, THEN THE ProcessIQ_Backend SHALL reject it.
5. WHEN a CorrectiveAction passes its due date without closure, THE ProcessIQ_Backend SHALL mark it overdue.
6. WHEN a CorrectiveAction is closed, THE ProcessIQ_Backend SHALL append an AuditLog row.

### Requirement 3: FMEA

**User Story:** As a Quality Engineer, I want FMEA records with calculated risk, so that preventive controls target the highest risks.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/fmea/`, THE ProcessIQ_Backend SHALL create an FMEA with title, process name, revision and status.
2. WHEN an FMEA_Item is saved, THE ProcessIQ_Backend SHALL calculate its risk priority number and action priority with the Analytics_Engine `fmea_service`.
3. THE ProcessIQ_Backend SHALL link FMEA_Items to Investigations, CorrectiveActions and controls.
4. WHEN a new FMEA control is proposed, THE ProcessIQ_Backend SHALL create a pending Approval_Request of action type `fmea_control`.
5. WHEN an FMEA is revised, THE ProcessIQ_Backend SHALL store a new revision and keep earlier revisions unchanged.
6. WHEN a User opens `/risk`, THE ProcessIQ_Frontend SHALL list FMEAs at the selected Site with FMEA_Items sorted by action priority.

### Requirement 4: Audit templates and schedules

**User Story:** As a Production Supervisor, I want 6S audit templates and schedules, so that audits happen regularly and consistently.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Audit_Templates with check items grouped by 6S category.
2. THE ProcessIQ_Backend SHALL store audit schedules per Site, area and Audit_Template.
3. WHEN a scheduled audit date passes without a completed Audit, THE ProcessIQ_Backend SHALL mark that scheduled audit missed.
4. WHEN a User calls `GET /api/v1/audits/`, THE ProcessIQ_Backend SHALL return only Audits at the caller's Accessible_Sites.

### Requirement 5: Audit findings and actions

**User Story:** As a Technician, I want to record audit findings with photos, so that workplace problems are documented and fixed.

#### Acceptance Criteria

1. WHEN an authorized User submits an Audit to `POST /api/v1/audits/`, THE ProcessIQ_Backend SHALL store its Audit_Findings with category, severity, description and status.
2. WHEN a photo is attached to an Audit_Finding, THE ProcessIQ_Backend SHALL validate its file type and size and store it with access limited to Users at the Audit's Site.
3. IF an Audit_Template requires photo evidence for an item, THEN THE ProcessIQ_Backend SHALL reject the Audit when that item's finding has no photo.
4. WHEN an authorized User assigns a CorrectiveAction from an Audit_Finding, THE ProcessIQ_Backend SHALL link the two.
5. WHEN all CorrectiveActions of an Audit are closed with verification, THE ProcessIQ_Backend SHALL mark the Audit actions complete.

### Requirement 6: Audit capture modes

**User Story:** As a Data Owner, I want offline audit capture controlled per site, so that it is enabled only after it has been tested.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store, per Site, the Capture_Mode, photo requirement, maximum photo size, offline storage limit, sync retry limit and conflict resolution policy.
2. WHEN a Site is created, THE ProcessIQ_Backend SHALL set its Capture_Mode to `online_only`.
3. WHEN a User requests to set a Site's Capture_Mode to `offline_enabled`, THE ProcessIQ_Backend SHALL create a pending Approval_Request and SHALL NOT apply the change until it is approved.
4. WHILE the Environment is Production, IF the device and sync acceptance tests have no recorded pass, THEN THE ProcessIQ_Backend SHALL reject setting Capture_Mode to `offline_enabled`.
5. THE ProcessIQ_Backend SHALL expose `GET, PUT /api/v1/config/audit-capture/{site_id}/`, `POST /api/v1/audits/offline-sync/`, `GET /api/v1/audits/offline-drafts/` and `POST /api/v1/config/devices/register/`.

### Requirement 7: Audit capture on mobile and offline

**User Story:** As a Technician, I want to capture audits on a tablet, and offline where allowed, so that audits can be done on the shop floor.

#### Acceptance Criteria

1. THE ProcessIQ_Frontend SHALL make audit capture usable on tablet and mobile browser screen sizes.
2. WHILE a Site's Capture_Mode is `online_only`, THE ProcessIQ_Frontend SHALL NOT offer offline capture and SHALL NOT store Offline_Drafts.
3. WHILE a Site's Capture_Mode is `offline_enabled` and the device has no connection, THE ProcessIQ_Frontend SHALL store the Audit and its photos as an encrypted Offline_Draft, show an offline indicator and show the number of drafts waiting to sync.
4. WHEN connection returns, THE ProcessIQ_Frontend SHALL upload pending Offline_Drafts to `POST /api/v1/audits/offline-sync/`.
5. IF an Offline_Draft conflicts with the server version, THEN THE ProcessIQ_Backend SHALL apply the Site's conflict resolution policy and SHALL mark the draft as a conflict visible to the auditor instead of overwriting silently.
6. IF required fields of an Audit are incomplete, THEN THE ProcessIQ_Frontend SHALL prevent its submission and name the missing fields.
7. WHEN a User first uses offline capture on a device, THE ProcessIQ_Backend SHALL record a device registration with platform and app version.

### Requirement 8: Kaizen suggestions

**User Story:** As a Technician, I want to submit improvement suggestions, so that shop-floor ideas are captured.

#### Acceptance Criteria

1. WHEN a User submits a KaizenSuggestion, THE ProcessIQ_Backend SHALL store it with the submitter, description, Site and status `submitted`.
2. WHEN an authorized User converts a KaizenSuggestion into an ImprovementProject, THE ProcessIQ_Backend SHALL link the two and set the suggestion's status to `converted`.

### Requirement 9: Improvement projects

**User Story:** As an Operations Manager, I want PDCA improvement projects tracked with metrics, so that improvement is managed and measured.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/improvements/`, THE ProcessIQ_Backend SHALL create an ImprovementProject with title, owner, methodology, PDCA phase, milestones and target date.
2. WHEN an authorized User calls `POST /api/v1/improvements/{id}/actions/`, THE ProcessIQ_Backend SHALL store an improvement action with owner and status.
3. WHEN an authorized User calls `POST /api/v1/improvements/{id}/metrics/`, THE ProcessIQ_Backend SHALL store an Improvement_Metric with baseline, target and actual values.
4. WHEN an ImprovementProject is submitted for approval, THE ProcessIQ_Backend SHALL create a pending Approval_Request of action type `improvement_project`.
5. WHEN a User opens `/improvements`, THE ProcessIQ_Frontend SHALL list ImprovementProjects at the selected Site with PDCA phase and status.

### Requirement 10: Improvement verification

**User Story:** As an Operations Manager, I want before-and-after verification, so that only real improvements are reported.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/improvements/{id}/verify/`, THE ProcessIQ_Backend SHALL compare the before and after periods with an Analytics_Engine KPI change test and store a Verification_Record with the test result.
2. IF the KPI change test reports the change as not statistically meaningful, THEN THE ProcessIQ_Backend SHALL record the ImprovementProject as not verified.
3. IF an Improvement_Metric baseline is not an Approved_Baseline, THEN THE ProcessIQ_Backend SHALL reject its use in verification.
4. THE ProcessIQ_Backend SHALL store savings assumptions with their source and SHALL NOT calculate or show a financial savings value unless a validated baseline cost and an approved calculation method exist.
5. WHEN Lean improvement actions are completed, THE ProcessIQ_Backend SHALL verify them with the same KPI change test.

### Requirement 11: Line balancing

**User Story:** As a Manufacturing Engineer, I want line-balancing analysis, so that work is spread evenly across workstations.

#### Acceptance Criteria

1. WHEN a User opens line balancing under `/lean` for a ProductionLine, THE ProcessIQ_Frontend SHALL show each Workstation's cycle time against takt time and the line balance efficiency from the Analytics_Engine.
2. WHERE a ProductionLine has no Workstation cycle times, THE ProcessIQ_Frontend SHALL show an empty state naming the missing data.

### Requirement 12: Lessons learned and reports

**User Story:** As a Manufacturing Engineer, I want lessons from closed work kept and reported, so that the next team does not repeat the same mistakes.

#### Acceptance Criteria

1. WHEN an Investigation or ImprovementProject is closed, THE ProcessIQ_Backend SHALL create a draft lessons-learned Knowledge_Document linked to it for human review.
2. WHEN a User requests a management report, THE ProcessIQ_Backend SHALL build it only from stored records and Analysis_Results.
3. WHEN a User opens `/reports`, THE ProcessIQ_Frontend SHALL list available engineering and management reports for the selected Site.

### Requirement 13: Dashboard improvement sections

**User Story:** As a Production Supervisor, I want pending approvals and project progress on the dashboard, so that I see what needs action.

#### Acceptance Criteria

1. THE ProcessIQ_Frontend SHALL show on the Dashboard the CorrectiveActions and improvement proposals awaiting approval at the selected Site.
2. THE ProcessIQ_Frontend SHALL show on the Dashboard ImprovementProject progress and before-and-after verification status.
3. WHERE a Dashboard value is not derived from stored records, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.

<!-- ERD v1.1 additions (ADR-010). Requirements 14 to 23 extend this spec; Requirements 1 to 13 are unchanged.
     ERD v1.1 coverage: FR-CI-01 to FR-CI-04, FR-CI-05 and FR-CI-06 (corrective-action drafts), FR-CI-07 to FR-CI-10,
     FR-CAPX-04, FR-KNWX-01 to FR-KNWX-04, FR-KNWX-07 to FR-KNWX-09, FR-CFG-CI-01, 02, 04, 05, 06,
     FR-CFG-KNWX-01, 02, 04, 07 (voice default), the pattern_detection_service and effectiveness_service rows,
     the Pattern Detection agent, the /problem-solving and /knowledge/gaps routes, and acceptance criteria
     AC-CI-01 to AC-CI-05, AC-CAPX-02, AC-KNWX-01, AC-KNWX-02, AC-KNWX-04, AC-42, AC-44 to AC-49, AC-51.
     effectiveness_service wraps kpi_test_service (spec 02) and adds the "inconclusive" result (ADR-010 decision 6). -->

### Requirement 14: 8-Step and A3 problem solving

**User Story:** As a Manufacturing Engineer, I want 8-Step and A3 workflows alongside DMAIC, so that each problem uses the method that fits it.

#### Acceptance Criteria

1. WHEN an Investigation is created, THE ProcessIQ_Backend SHALL record its methodology as one of `dmaic`, `8step` or `a3` from those enabled for the Site.
2. THE ProcessIQ_Backend SHALL store each problem-solving workflow with methodology, current step, status and owner, and each step with number, name, status, content, completer and completion time.
3. WHEN a User calls `POST /api/v1/problem-solving/workflows/{id}/advance/`, THE ProcessIQ_Backend SHALL move the workflow to its next step and record any AI assistance used in the completed step.
4. WHEN an Investigation changes methodology, THE ProcessIQ_Backend SHALL keep the earlier workflow and its history unchanged and start a new workflow.
5. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/problem-solving/workflows/` and `GET, POST /api/v1/problem-solving/workflows/{id}/steps/`.
6. WHEN a User opens `/problem-solving`, THE ProcessIQ_Frontend SHALL list workflows for the selected Site with methodology, current step and owner.

### Requirement 15: Pattern detection

**User Story:** As a Quality Engineer, I want recurring issues and repeated causes detected across investigations, so that systemic problems are not treated as one-offs.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL detect recurring issues, emerging risks and repeated root causes with the Analytics_Engine `pattern_detection_service` across Investigations and Manufacturing_Records at the caller's Accessible_Sites.
2. THE ProcessIQ_Backend SHALL store each detected pattern with type, scope, detection time, severity, status, Evidence references and linked Investigations.
3. THE `pattern_detection_service` SHALL return, for each pattern, the rule and data that produced it.
4. WHEN a User calls `POST /api/v1/improvements/patterns/{id}/link/`, THE ProcessIQ_Backend SHALL link the pattern to an Investigation.
5. THE ProcessIQ_Backend SHALL provide the Pattern Detection Specialist_Agent and the `detect_investigation_patterns` tool.
6. THE ProcessIQ_Backend SHALL make pattern detection sensitivity and scope configurable.
7. THE ProcessIQ_Backend SHALL expose `GET /api/v1/improvements/patterns/`.

### Requirement 16: Corrective action drafts

**User Story:** As a Quality Engineer, I want corrective actions drafted from the investigation trail, so that I start from a complete draft that I still approve.

#### Acceptance Criteria

1. WHEN a corrective-action draft is generated under spec 04 Requirement 17, THE ProcessIQ_Backend SHALL store it as a draft and SHALL NOT create a CorrectiveAction from it.
2. WHEN an authorized User approves a corrective-action draft, THE ProcessIQ_Backend SHALL create the CorrectiveAction from it and record the approver.
3. IF an agent identity attempts to approve a corrective-action draft, THEN THE ProcessIQ_Backend SHALL reject it.

### Requirement 17: Shift visibility

**User Story:** As a Production Supervisor, I want improvement status by shift and role, so that work handed over between shifts is not lost.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL record per Site and shift the number of open Investigations, overdue CorrectiveActions and active improvement initiatives on the configured schedule.
2. WHEN a User calls `GET /api/v1/improvements/shift-visibility/`, THE ProcessIQ_Backend SHALL return the counts per shift and role for the caller's Accessible_Sites.
3. THE ProcessIQ_Backend SHALL make the shift visibility schedule and role visibility configurable.

### Requirement 18: Effectiveness verification classification

**User Story:** As an Operations Manager, I want every improvement result classified, so that a fluctuation or an unclear result is never reported as success.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/improvements/{id}/effectiveness/`, THE ProcessIQ_Backend SHALL evaluate the change with the Analytics_Engine `effectiveness_service` and classify it as `meaningful_change`, `temporary_fluctuation` or `inconclusive`.
2. THE ProcessIQ_Backend SHALL store each result with metric, baseline value, after value, statistical test, confidence level and classification.
3. IF the data is insufficient for the configured test, THEN THE `effectiveness_service` SHALL return `inconclusive` and SHALL NOT return `meaningful_change`.
4. THE ProcessIQ_Backend SHALL make the default statistical test and confidence level configurable, and SHALL seed a 95 percent confidence level.
5. THE Analytics_Engine SHALL include known-answer, edge-case and reproducibility tests for `effectiveness_service` and `pattern_detection_service`.

### Requirement 19: Bottleneck to improvement project

**User Story:** As a Manufacturing Engineer, I want a capacity bottleneck turned into an improvement project, so that constraints lead directly to improvement work.

#### Acceptance Criteria

1. WHEN an authorized User converts a Capacity_Constraint, THE ProcessIQ_Backend SHALL create a Lean or Kaizen ImprovementProject linked to it with baseline and target Improvement_Metrics.
2. THE ProcessIQ_Backend SHALL obtain the baseline value from the stored Analysis_Result that found the constraint.
3. THE Tool_Registry SHALL provide `convert_bottleneck_to_project`, which creates the ImprovementProject in draft and SHALL NOT approve it.

### Requirement 20: Knowledge-gap detection

**User Story:** As a Manufacturing Engineer, I want missing, outdated or concentrated knowledge flagged, so that critical know-how gets written down.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL detect knowledge gaps of type `missing`, `outdated` or `concentrated` from approved-knowledge coverage, document age and personnel concentration.
2. THE ProcessIQ_Backend SHALL store each gap with topic, process, equipment, type, concentration score, status and assignee, and create a documentation backlog item.
3. WHEN a User views a gap, THE ProcessIQ_Frontend SHALL show the signals that produced it.
4. WHEN a User calls `POST /api/v1/knowledge/gaps/{id}/assign/`, THE ProcessIQ_Backend SHALL record the assignee.
5. WHEN a User opens `/knowledge/gaps`, THE ProcessIQ_Frontend SHALL show the documentation backlog for the selected Site.
6. THE ProcessIQ_Backend SHALL make the document age and concentration thresholds configurable and SHALL expose `GET /api/v1/knowledge/gaps/` and the `get_knowledge_gaps` tool.

### Requirement 21: Voice capture

**User Story:** As a Technician, I want to report issues by voice, so that I can record problems on the shop floor without typing.

#### Acceptance Criteria

1. WHEN a User submits audio to `POST /api/v1/knowledge/voice-capture/`, THE ProcessIQ_Backend SHALL transcribe it with the configured provider and store the transcript with status `pending_confirmation`.
2. IF a transcript has not been confirmed by its User, THEN THE ProcessIQ_Backend SHALL NOT save it to any Investigation or report.
3. WHEN the User calls `POST /api/v1/knowledge/voice-capture/{id}/confirm/`, THE ProcessIQ_Backend SHALL save the confirmed transcript to its linked record with the submitting User's identity and append an AuditLog row.
4. THE ProcessIQ_Backend SHALL apply the Site's Residency_Policy and Redaction_Profile to every transcription call.
5. THE ProcessIQ_Backend SHALL make voice capture enablement, languages and transcription provider configurable per Site, and SHALL seed voice capture as disabled until approved.
6. THE Tool_Registry SHALL provide `transcribe_voice_capture`.

### Requirement 22: Procedure change impact

**User Story:** As a Quality Engineer, I want to see what a procedure revision affects before it is approved, so that open work is updated with it.

#### Acceptance Criteria

1. WHEN a work instruction or SOP Knowledge_Document revision is submitted, THE ProcessIQ_Backend SHALL list the open Investigations, CorrectiveActions, FMEA_Items and training records that reference the document.
2. WHEN a User calls `GET /api/v1/knowledge/documents/{id}/change-impacts/`, THE ProcessIQ_Backend SHALL return that impact list with its summary.
3. THE ProcessIQ_Frontend SHALL show the impact list in the document version view and link it to the revision's Approval_Request.
4. THE ProcessIQ_Backend SHALL make the checked record types configurable and SHALL provide the `get_procedure_change_impact` tool.

### Requirement 23: Configuration defaults for improvement extensions

**User Story:** As an Administrator, I want the new improvement methods to start from safe defaults, so that sites opt in deliberately.

#### Acceptance Criteria

1. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed DMAIC as enabled and 8-Step and A3 as disabled for every Site, each with the Pending_Confirmation_Flag.
2. THE Configuration_UI SHALL list every seeded value from Requirements 14 to 22 in the "Decisions requiring confirmation" panel until it is confirmed.

Additional glossary terms for Requirements 14 to 23: **Manufacturing_Record** is defined in spec 01; **Capacity_Constraint** in spec 03; **Specialist_Agent**, **Tool_Registry**, **Residency_Policy** and **Redaction_Profile** in spec 04; **Approval_Request** in spec 06; **Pending_Confirmation_Flag** and **Configuration_UI** in spec 07.
