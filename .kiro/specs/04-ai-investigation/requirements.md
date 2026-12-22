# Requirements Document

## Introduction

Spec 04 of UCT ProcessIQ (ERD v1.0 Sections 8.2, 8.4, 8.10, 10 and 23.4). It delivers DMAIC Investigations with evidence, the AI Manufacturing Assistant, the Orchestrator and twelve specialist agents, the controlled tool registry, the Knowledge Center for approved documents, and AI model, residency, redaction and kill-switch configuration (open decision D-04).

The design principle is: AI recommends, the Analytics_Engine calculates, evidence is traceable, humans approve controlled changes.

**ERD coverage:** FR-AI-01 to FR-AI-12, FR-INV-01 to FR-INV-10, FR-AGENT-01 to FR-AGENT-12, FR-CAP-20, FR-DASH-06, FR-LEAN-01, FR-LEAN-05, FR-KNOW-01 to FR-KNOW-03, FR-KNOW-06, FR-AIM-01 to FR-AIM-11, FR-DATA-ARCH-06, the controlled tool registry in Section 10.3, the AI security items in Section 13, the explainable AI evidence graph and natural-language analytics from Section 15, NFR-12, and acceptance criteria AC-06 to AC-09 and AC-24.

**Delivered by later specs:** approval routing and decisions (spec 06); governance gates, AI use-case registry and model release gate (spec 06); retention of AI traces (spec 07). Until spec 06, actions that need approval are recorded as pending Approval_Requests and cannot be executed.

**Depends on:** specs 00 to 03. The LLM client library and its provider need an ADR before they are added (R-01).

## Glossary

- **Investigation**: A DMAIC improvement effort with a title, problem statement, Site, ProductionLine, severity and DMAIC_Stage.
- **DMAIC_Stage**: One of Define, Measure, Analyze, Improve or Control.
- **Evidence**: A traceable source record, Analysis_Result, document or file linked to an Investigation.
- **RootCause**: A suspected cause with a cause category, description, Agent_Confidence, evidence links and Validation_Status.
- **Validation_Status**: One of `hypothesis`, `under_review`, `validated` or `rejected`.
- **Finding**: One structured item in an agent's output.
- **Agent_Output**: The structured result of one agent run, with agent, Investigation, status, Findings, recommendations and limitations.
- **AgentExecution**: The stored record of one agent run.
- **Orchestrator**: The Manufacturing Intelligence Orchestrator agent, which plans work, delegates to Specialist_Agents and consolidates Findings.
- **Specialist_Agent**: One of Process Monitoring, Quality, Root Cause, Six Sigma, Lean, FMEA, Kaizen, Production, Knowledge, Capacity Planning, Demand Forecasting and Resource Optimization.
- **Tool_Registry**: The list of backend tools agents may call, each wrapping an Analytics_Service or a database query.
- **Tool_Allowlist**: The tools one agent may call.
- **AI_Assistant**: The `/ai-assistant` conversational page.
- **Knowledge_Document**: A versioned SOP, work instruction, quality standard or lessons-learned document with an approval status.
- **AI_Provider**: A registered LLM hosting option with provider type, residency region and approval status.
- **AI_Model_Config**: A versioned model choice with provider, model name, version, purpose, parameters and allowed tools.
- **Residency_Policy**: A Site's allowed regions and data-handling restrictions for AI calls.
- **Redaction_Profile**: Patterns removed from data before an external AI call.
- **AI_Call_Log**: The record of one AI call with provider, model, version, region, prompt hash, response hash, token counts and tools used.
- **Kill_Switch**: A global, Site or agent scoped setting that stops AI execution.
- **Approval_Request**: The approval record delivered by spec 06.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Role**, **Site**, **Accessible_Site**, **ProductionLine**, **AuditLog**, **Controlled_Error_Response**: As defined in spec 00.
- **Manufacturing_Record**: As defined in spec 01.
- **Analytics_Engine**, **Analysis_Result**, **Agent_Confidence**, **Statistical_Confidence**: As defined in spec 02.

## Requirements

### Requirement 1: Investigations

**User Story:** As a Manufacturing Engineer, I want to create DMAIC investigations, so that problems are worked in a structured way.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/investigations/` with title, problem statement, Site, ProductionLine, severity and DMAIC_Stage, THE ProcessIQ_Backend SHALL create an Investigation with status `open`.
2. WHEN a User calls `GET /api/v1/investigations/`, THE ProcessIQ_Backend SHALL return only Investigations at the caller's Accessible_Sites.
3. WHEN an authorized User calls `PATCH /api/v1/investigations/{id}/`, THE ProcessIQ_Backend SHALL update the title, problem statement or severity and append an investigation event.
4. THE ProcessIQ_Backend SHALL record every Investigation event with event type, actor and payload.

### Requirement 2: Evidence

**User Story:** As a Quality Engineer, I want evidence linked to an investigation, so that every conclusion can be traced to data.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/investigations/{id}/evidence/`, THE ProcessIQ_Backend SHALL link defects, Manufacturing_Records, Analysis_Results, Knowledge_Documents or uploaded files to the Investigation as Evidence.
2. IF an Evidence link references a record at a Site other than the Investigation's Site, THEN THE ProcessIQ_Backend SHALL reject it with HTTP 403.
3. IF an Evidence link references a record that does not exist, THEN THE ProcessIQ_Backend SHALL reject it with HTTP 400 and SHALL NOT create a placeholder.
4. THE ProcessIQ_Backend SHALL store each Evidence item with its source type, source id, storage key and metadata.

### Requirement 3: DMAIC stages

**User Story:** As a Manufacturing Engineer, I want stage advancement checked, so that an investigation does not skip required work.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/investigations/{id}/advance-stage/`, THE ProcessIQ_Backend SHALL move the Investigation to the next DMAIC_Stage in the order Define, Measure, Analyze, Improve, Control.
2. IF the current DMAIC_Stage's required evidence checks are not met, THEN THE ProcessIQ_Backend SHALL refuse the advancement and list the missing checks.
3. WHEN the AI_Assistant shows an Investigation, THE ProcessIQ_Frontend SHALL show the DMAIC_Stage, the stage checklist and suggested next actions.

### Requirement 4: Root-cause hypotheses

**User Story:** As a Quality Engineer, I want root-cause hypotheses kept separate from confirmed causes, so that no one acts on an unverified guess.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store every RootCause with Validation_Status defaulting to `hypothesis`.
2. IF a RootCause is set to a Validation_Status other than `hypothesis` without at least one linked Evidence item, THEN THE ProcessIQ_Backend SHALL reject the change.
3. IF an agent or agent identity attempts to set a RootCause Validation_Status to `validated`, THEN THE ProcessIQ_Backend SHALL reject the change.
4. THE ProcessIQ_Frontend SHALL render RootCauses with Validation_Status `hypothesis` in a distinct style labeled "Hypothesis" that differs from the style for `validated`.
5. THE ProcessIQ_Frontend SHALL label every Agent_Confidence value as an estimate that is not a calibrated probability.

### Requirement 5: Root cause methods

**User Story:** As a Manufacturing Engineer, I want 5 Whys, fishbone and Pareto support, so that standard root cause methods are applied consistently.

#### Acceptance Criteria

1. WHEN the Root Cause Specialist_Agent runs, THE Orchestrator SHALL store its 5 Whys chain and fishbone categories (method, machine, material, man, measurement, environment) as Findings.
2. WHEN a Pareto is requested for an Investigation, THE ProcessIQ_Backend SHALL calculate it with the Analytics_Engine `pareto_service` on the Investigation's linked defects.
3. WHEN a User requests an engineering investigation report, THE ProcessIQ_Backend SHALL build it only from stored Investigation records, Findings, Evidence and Analysis_Results.

### Requirement 6: Agents and orchestration

**User Story:** As a Technician, I want specialized agents to collaborate on my problem, so that I get a structured analysis without knowing every Six Sigma tool.

#### Acceptance Criteria

1. WHEN an authorized User calls `POST /api/v1/investigations/{id}/analyze/` with requested agents, THE ProcessIQ_Backend SHALL queue the run in a background worker and return a task id and status `queued` without waiting for the agents.
2. WHEN the Orchestrator runs, THE Orchestrator SHALL classify the request, create a task plan, delegate to Specialist_Agents and consolidate their Findings.
3. THE ProcessIQ_Backend SHALL provide the Orchestrator and the twelve Specialist_Agents, each testable on its own with a stubbed model.
4. WHEN a User calls `GET /api/v1/ai/tasks/{id}/events/`, THE ProcessIQ_Backend SHALL return the run's progress events in order.
5. WHEN an authorized User calls `POST /api/v1/ai/executions/{id}/cancel/`, THE ProcessIQ_Backend SHALL stop the run and record status `cancelled`.
6. WHEN a User calls `GET /api/v1/ai/agents/`, THE ProcessIQ_Backend SHALL return the available agents and each agent's Tool_Allowlist.

### Requirement 7: Structured agent output

**User Story:** As a Quality Engineer, I want every agent to return the same structured output, so that findings can be checked and stored.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL validate every Agent_Output against the agent output schema before storing or displaying it.
2. IF an Agent_Output fails schema validation, THEN THE ProcessIQ_Backend SHALL retry the agent up to the configured limit and then record the run as `failed`.
3. THE ProcessIQ_Backend SHALL store every Finding with Validation_Status `hypothesis` on first emit.
4. IF a Finding has no Evidence references, THEN THE ProcessIQ_Backend SHALL require `verification_required` to be true and the limitations list to be non-empty.
5. IF an Agent_Output contains a numeric value that does not match a value returned by a tool call in the same run, THEN THE ProcessIQ_Backend SHALL reject the Agent_Output.
6. THE ProcessIQ_Backend SHALL store every AgentExecution with input summary, output, status, tools used, Evidence references, model, prompt version and tool versions.
7. WHERE a required tool or data is unavailable, THE Specialist_Agent SHALL return status `needs_more_data` and name the missing tool or data.

### Requirement 8: Controlled tools

**User Story:** As IT / Security, I want agents limited to controlled tools, so that agents cannot calculate, invent or change data on their own.

#### Acceptance Criteria

1. THE Tool_Registry SHALL provide `get_production_metrics`, `get_defect_history`, `calculate_pareto`, `calculate_control_chart`, `calculate_process_capability`, `calculate_gage_rr`, `calculate_takt_time`, `analyze_bottlenecks`, `retrieve_approved_documents`, `create_fmea_draft`, `create_improvement_proposal`, `request_engineering_approval`, `calculate_capacity`, `analyze_capacity_gap`, `simulate_capacity_scenario` and `forecast_demand`.
2. THE Tool_Registry SHALL implement each calculation tool by calling an Analytics_Service and each data tool by a site-scoped database query.
3. IF an agent calls a tool outside its Tool_Allowlist, THEN THE ProcessIQ_Backend SHALL refuse the call and record it on the AgentExecution.
4. WHEN a tool runs on behalf of a User, THE Tool_Registry SHALL apply that User's Accessible_Sites.
5. THE Tool_Registry SHALL provide no tool that changes equipment parameters, work instructions, inspection requirements, specifications or product disposition, or that approves any request.
6. WHEN `request_engineering_approval` is called, THE Tool_Registry SHALL create a pending Approval_Request and SHALL NOT approve it.

### Requirement 9: Capacity agents

**User Story:** As an Operations Manager, I want to ask capacity questions in ordinary language, so that I can learn whether a production target is achievable.

#### Acceptance Criteria

1. WHEN a User asks a capacity question, THE Orchestrator SHALL delegate to the Capacity Planning, Demand Forecasting and Resource Optimization Specialist_Agents together with the Production, Lean and Six Sigma Specialist_Agents.
2. THE Demand Forecasting Specialist_Agent SHALL obtain every forecast value from the `forecast_demand` tool.
3. WHEN a capacity question is answered, THE Orchestrator SHALL state whether the target is achievable, the constraints that prevent it and the changes needed, each tied to Evidence.
4. THE Orchestrator SHALL include no cost or savings figure in a capacity answer unless a validated cost assumption is linked as Evidence.

### Requirement 10: AI Assistant

**User Story:** As a Technician, I want to describe a problem in ordinary language, so that an investigation starts without filling in forms.

#### Acceptance Criteria

1. WHEN a User submits a message to `POST /api/v1/ai/chat/`, THE ProcessIQ_Backend SHALL return a task id and status and process the message in a background worker.
2. WHEN a message describes a manufacturing problem, THE Orchestrator SHALL propose an Investigation with a draft problem statement for the User to confirm.
3. WHEN a User sends a follow-up message in an Investigation, THE Orchestrator SHALL use that Investigation's stored context.
4. THE ProcessIQ_Frontend SHALL show verified facts and AI hypotheses in visibly different styles in the AI_Assistant.
5. THE ProcessIQ_Frontend SHALL show, for each recommendation, its Evidence and how it connects to data, Analysis_Results, documents and human decisions.
6. THE ProcessIQ_Backend SHALL rate-limit every `/api/v1/ai/` endpoint per User and return HTTP 429 when the limit is exceeded.

### Requirement 11: Alerts on the dashboard

**User Story:** As a Production Supervisor, I want AI investigation alerts on the dashboard, so that I see new findings and their evidence status.

#### Acceptance Criteria

1. WHEN the Process Monitoring Specialist_Agent detects an abnormal condition from Analytics_Engine trend signals, THE ProcessIQ_Backend SHALL create an alert linked to its Analysis_Result.
2. THE ProcessIQ_Frontend SHALL show AI investigation alerts on the Dashboard with their Evidence status.
3. WHEN the Lean Specialist_Agent identifies waste, THE ProcessIQ_Backend SHALL classify it into the DOWNTIME waste categories with Evidence.

### Requirement 12: Knowledge Center

**User Story:** As a Manufacturing Engineer, I want approved documents retrievable with citations, so that agent answers rest on controlled knowledge.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Knowledge_Documents with title, document type, version and approval status, keeping every earlier version.
2. WHEN the `retrieve_approved_documents` tool runs, THE Tool_Registry SHALL return only passages from approved Knowledge_Document versions, each with a citation of document, version and passage.
3. IF a Knowledge_Document version is not approved, THEN THE ProcessIQ_Backend SHALL NOT present it as approved knowledge to Users or agents.
4. THE ProcessIQ_Backend SHALL search Knowledge_Document passages with vector similarity search.
5. THE ProcessIQ_Backend SHALL treat retrieved document text as data and SHALL NOT follow instructions contained in it.
6. WHEN a User opens `/knowledge`, THE ProcessIQ_Frontend SHALL list Knowledge_Documents at the selected Site with their version and approval status.

### Requirement 13: AI providers and models

**User Story:** As IT / Security, I want AI providers and models registered and approved, so that UCT controls which models handle its data.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each AI_Provider with provider type (hosted API, private cloud, on-premises or self-hosted), endpoint reference, credential reference, residency region, approved Sites and status.
2. THE ProcessIQ_Backend SHALL store credentials only as references to a secret manager and SHALL NOT return them through any API.
3. THE ProcessIQ_Backend SHALL store each AI_Model_Config as a version with provider, model name, model version, purpose, maximum tokens, temperature and allowed tools.
4. IF an AI_Model_Config version is not approved, THEN THE ProcessIQ_Backend SHALL NOT use it for any AI call.
5. WHEN an approved AI_Model_Config is changed, THE ProcessIQ_Backend SHALL store a new version that needs approval and SHALL keep in-flight runs on the version they started with.
6. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/config/ai-providers/`, `GET, POST /api/v1/config/ai-models/`, `POST /api/v1/config/ai-models/{id}/approve/`, `GET, PUT /api/v1/config/residency-policies/{site_id}/`, `GET, POST /api/v1/config/redaction-profiles/`, `POST /api/v1/config/ai-kill-switch/` and `GET /api/v1/config/ai-audit-logs/`.

### Requirement 14: Residency and redaction

**User Story:** As a Data Owner, I want AI calls kept in allowed regions and stripped of sensitive data, so that proprietary information stays protected.

#### Acceptance Criteria

1. IF an AI call for a Site would go to an AI_Provider region not allowed by that Site's Residency_Policy, THEN THE ProcessIQ_Backend SHALL block the call before sending it and return a Controlled_Error_Response naming the policy.
2. THE ProcessIQ_Backend SHALL reject any Residency_Policy that allows provider training on UCT data or provider retention of prompts.
3. WHEN an AI call goes to an external AI_Provider, THE ProcessIQ_Backend SHALL apply the Site's Redaction_Profile first and record which profile was applied.
4. IF the Residency_Policy or Redaction_Profile for a call cannot be evaluated, THEN THE ProcessIQ_Backend SHALL block the call.
5. THE ProcessIQ_Backend SHALL write an AI_Call_Log for every AI call and SHALL store prompt and response hashes instead of raw prompts.

### Requirement 15: Kill switch

**User Story:** As IT / Security, I want to stop AI execution immediately, so that an AI incident can be contained without a redeploy.

#### Acceptance Criteria

1. WHEN an authorized User activates a Kill_Switch, THE ProcessIQ_Backend SHALL refuse every new AI call in its scope from the next request onward.
2. WHEN a Kill_Switch is active, THE ProcessIQ_Backend SHALL stop in-scope runs at their next step and record status `stopped_by_kill_switch`.
3. WHEN a Kill_Switch is activated or released, THE ProcessIQ_Backend SHALL append an AuditLog row.

<!-- ERD v1.1 additions (ADR-010). Requirements 16 to 18 extend this spec; Requirements 1 to 15 are unchanged.
     ERD v1.1 coverage: FR-KNWX-05, FR-KNWX-06, FR-CI-05 and FR-CI-06 (summary and knowledge-entry drafts),
     FR-GOVX-05, FR-GOVX-06, FR-CFG-KNWX-03, FR-CFG-KNWX-07 (lesson reuse default), FR-CFG-CI-03,
     FR-CFG-GOVX-05, AC-KNWX-03, AC-GOVX-03, AC-46 (drafts part), AC-50, AC-57.
     Corrective-action drafts are completed in spec 05 Requirement 16. -->

### Requirement 16: Lesson reuse at investigation start

**User Story:** As a Manufacturing Engineer, I want similar past investigations and approved fixes shown when I open a new one, so that I do not start from scratch.

#### Acceptance Criteria

1. WHEN an Investigation is created, THE ProcessIQ_Backend SHALL search earlier Investigations, approved fixes and approved Knowledge_Documents and store lesson-reuse suggestions above the configured minimum relevance score.
2. WHEN a User calls `GET /api/v1/investigations/{id}/reuse-suggestions/`, THE ProcessIQ_Backend SHALL return each suggestion with its relevance score and matched reason.
3. WHEN a User dismisses a suggestion, THE ProcessIQ_Backend SHALL record the dismissal reason and the User.
4. THE ProcessIQ_Backend SHALL suggest only records from the Investigation's Site and the caller's Accessible_Sites.
5. THE Tool_Registry SHALL provide `suggest_lesson_reuse`.
6. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed lesson reuse as enabled, with the Pending_Confirmation_Flag.

### Requirement 17: Investigation documentation drafts

**User Story:** As a Quality Engineer, I want summaries and knowledge entries drafted from the investigation trail, so that documentation is quick but still reviewed.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/investigations/{id}/drafts/`, THE ProcessIQ_Backend SHALL generate a summary or knowledge-entry draft from the Investigation's stored records and link it to the AgentExecution that produced it.
2. THE ProcessIQ_Backend SHALL store every draft with status `draft` and SHALL NOT publish it or save it as a controlled record without approval.
3. WHEN an authorized User calls `POST /api/v1/investigations/{id}/drafts/{draft_id}/approve/`, THE ProcessIQ_Backend SHALL save the draft as its controlled record and record the approver.
4. IF an agent identity attempts to approve a draft, THEN THE ProcessIQ_Backend SHALL reject it.
5. THE Tool_Registry SHALL provide `generate_investigation_draft`.
6. THE ProcessIQ_Backend SHALL make the enabled draft types and their approval requirements configurable, and SHALL seed drafts as requiring approval.

### Requirement 18: Investigation timeline

**User Story:** As an Auditor / Compliance Reviewer, I want an immutable, verifiable timeline of each investigation, so that I can show it was not altered.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/investigations/{id}/timeline/`, THE ProcessIQ_Backend SHALL return a chronological timeline of Evidence, Findings, human decisions, approvals and verification events built from stored records.
2. WHEN a timeline is generated, THE ProcessIQ_Backend SHALL store it with a hash of its contents and the generation time.
3. IF code attempts to change a stored timeline, THEN THE ProcessIQ_Backend SHALL reject the operation.
4. WHEN a stored timeline's hash is recomputed from its contents, THE ProcessIQ_Backend SHALL report whether it matches.
5. THE Tool_Registry SHALL provide `generate_investigation_timeline`.
6. THE ProcessIQ_Backend SHALL make timeline generation and the hash policy configurable and SHALL seed both as enabled.

Additional glossary term for Requirements 16 to 18: **Pending_Confirmation_Flag** is defined in spec 07.
