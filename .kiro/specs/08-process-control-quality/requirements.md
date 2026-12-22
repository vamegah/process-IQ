# Requirements Document

## Introduction

Spec 08 of UCT ProcessIQ (ERD v1.1 Groups A and B, adopted by ADR-010). It delivers the recipe registry, process signal ingestion, multivariate and recipe-aware process monitoring, anomaly events and triage, control plans, measurement-system health, nonconformance disposition suggestions, and, in Phase 4, edge data contracts, the process knowledge graph, ML-assisted defect classification, virtual metrology and cleanliness analytics. It also adds the Recipe Context, Defect Classification and Virtual Metrology agents, extends the existing Process Monitoring agent, and adds configuration groups 23.17 and 23.18.

Requirements marked **(Phase 4)** are specified now and built only after a later ADR opens Phase 4 (ADR-010 decision 3). All other requirements are built in the order set in `docs/ROADMAP.md`.

**ERD v1.1 coverage:** FR-PCM-01 to FR-PCM-12, FR-QLT-01 to FR-QLT-12, FR-AGENT-13, FR-AGENT-14, FR-CFG-PCM-01 to 06, FR-CFG-QLT-01 to 06, the `multivariate_service`, `msa_health_service` and `virtual_metrology_service` rows of Section 12, the `/process-monitoring` route and the `/analytics` extension, and acceptance criteria AC-PCM-01 to AC-PCM-06, AC-QLT-01 to AC-QLT-05 and AC-32 to AC-39.

**Depends on:** specs 00 to 07. PCA and PLS need an ADR for their library before they are added; autoencoder models are Phase 4 (ADR-010 decision 4).

## Glossary

- **Recipe**: An approved, versioned set of process settings for one Product at one Workstation.
- **Process_Signal**: One recorded value of a named process or equipment signal, with unit, Recipe version, source type and timestamp.
- **Edge_Data_Contract**: A per-signal rule stating whether a signal is stored raw, stored aggregated, or kept local only.
- **Monitoring_Model**: A versioned multivariate model for one Workstation and Recipe, with model type, signal set, training window and approval status.
- **Anomaly_Event**: An abnormal condition raised by an approved Monitoring_Model, with severity, score, contributing signals and status.
- **Process_Knowledge_Graph**: A model of process structure and cause-effect links used to explain Anomaly_Events.
- **Control_Plan**: An approved, versioned plan for a Site, line, Workstation and Product_Family, made of Control_Plan_Items.
- **Control_Plan_Item**: One monitored metric in a Control_Plan with chart type, sampling plan, reaction plan and owner.
- **MSA_Health_Record**: The recorded measurement-system state of one metric and gauge: Gage R&R percentage, drift since baseline, calibration status and status `healthy`, `watch` or `degraded`.
- **Defect_Classification_Model**: A versioned, approved model that predicts a defect label from an inspection record.
- **Classification_Result**: One prediction of a Defect_Classification_Model with predicted label, confidence, review flag and human label.
- **Virtual_Metrology_Model**: A versioned, approved model that estimates a quality metric from upstream process data.
- **VM_Prediction**: One estimate from a Virtual_Metrology_Model with predicted value, confidence and model version.
- **Disposition_Suggestion**: A proposed disposition for a Nonconformance with its evidence and confidence.
- **Cleanliness_Record**: A chamber-part cleaning result with micro-contamination results and analytical verification reference.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Role**, **Site**, **Accessible_Site**, **ProductionLine**, **Workstation**, **AuditLog**, **Controlled_Error_Response**, **Illustrative_Data_Label**: As defined in spec 00.
- **Product**, **Product_Family**, **Manufacturing_Record**, **Data_Source**, **Mock_Connector**, **Lineage_Record**: As defined in spec 01.
- **Analytics_Engine**, **Analysis_Result**, **Algorithm_Version**, **Agent_Confidence**, **Statistical_Confidence**: As defined in spec 02.
- **Investigation**, **Evidence**, **Specialist_Agent**, **Tool_Registry**: As defined in spec 04.
- **Nonconformance**: As defined in spec 05.
- **Approval_Request**: As defined in spec 06.
- **Pending_Confirmation_Flag**, **Configuration_UI**: As defined in spec 07.

## Requirements

### Requirement 1: Recipe registry

**User Story:** As a Manufacturing Engineer, I want approved recipes registered with versions, so that every signal and result is tied to the recipe that produced it.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Recipe with recipe code, Product, Workstation, version, approval status and effective date.
2. WHEN a Process_Signal, Anomaly_Event or SPC Analysis_Result is stored, THE ProcessIQ_Backend SHALL record the Recipe version in effect.
3. WHEN a Recipe is revised, THE ProcessIQ_Backend SHALL store a new version and keep earlier versions unchanged.
4. WHEN a User calls `GET /api/v1/process/recipes/`, THE ProcessIQ_Backend SHALL return only Recipes at the caller's Accessible_Sites.

### Requirement 2: Process signal ingestion

**User Story:** As a Manufacturing Engineer, I want process signals loaded as summaries, so that monitoring works without storing raw high-frequency streams centrally.

#### Acceptance Criteria

1. WHEN an authorized User or Data_Source submits signals to `POST /api/v1/process/monitoring/signals/ingest/`, THE ProcessIQ_Backend SHALL store each Process_Signal with Workstation, equipment, signal name, unit, Recipe version, value, timestamp and source type.
2. THE ProcessIQ_Backend SHALL accept summarized or aggregated signal values and SHALL NOT require raw high-frequency streams.
3. WHILE no live integration is active, THE ProcessIQ_Backend SHALL accept Process_Signals only from uploaded files, Mock_Connectors or manual entry.
4. THE ProcessIQ_Backend SHALL record a Lineage_Record for every Process_Signal.

### Requirement 3: Edge data contracts (Phase 4)

**User Story:** As IT / Security, I want per-signal capture rules, so that latency-critical or proprietary signals stay at the tool.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Edge_Data_Contract with Workstation, signal name, capture mode (`raw`, `aggregated` or `local_only`), sampling interval, retention hint, version and status.
2. IF a submitted Process_Signal is covered by an Edge_Data_Contract with capture mode `local_only`, THEN THE ProcessIQ_Backend SHALL reject it and SHALL NOT persist it.
3. WHERE an Edge_Data_Contract has capture mode `aggregated`, THE ProcessIQ_Backend SHALL reject individual raw values for that signal.
4. THE ProcessIQ_Backend SHALL provide configurable Edge_Data_Contract templates for the three capture modes.

### Requirement 4: Multivariate monitoring models

**User Story:** As a Quality Engineer, I want monitoring models that watch signals jointly, so that drift is caught even when no single signal leaves its limits.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Monitoring_Model with Workstation, Recipe, signal set, model type (`pca`, `pls` or `statistical`), model version, training window, parameters, status and approver.
2. WHEN a Monitoring_Model is trained, THE ProcessIQ_Backend SHALL train it with the Analytics_Engine `multivariate_service` and store the training window, parameters and Algorithm_Version.
3. IF a Monitoring_Model is not approved, THEN THE ProcessIQ_Backend SHALL NOT let its results raise Anomaly_Events that can trigger Investigations.
4. WHEN a User calls `POST /api/v1/process/monitoring/models/{id}/approve/`, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `monitoring_model_approval`.
5. WHEN a Monitoring_Model is re-run on its stored training window with the same version and parameters, THE Analytics_Engine SHALL produce identical scores.
6. THE ProcessIQ_Backend SHALL allow model type, training window, signal set and approval workflow to be configured per Site and Workstation.
7. WHERE an `autoencoder` model type is requested, THE ProcessIQ_Backend SHALL reject it until a Phase 4 ADR approves the library it needs.

### Requirement 5: Recipe-aware anomaly detection

**User Story:** As a Manufacturing Engineer, I want intentional recipe changes kept apart from real drift, so that I am not flooded with false alarms.

#### Acceptance Criteria

1. WHEN a Monitoring_Model scores signals, THE `multivariate_service` SHALL compare them only with training data of the same Recipe version.
2. WHEN a signal shift coincides with a change to an approved Recipe version, THE ProcessIQ_Backend SHALL classify it as recipe-induced and SHALL NOT raise it as an equipment-drift Anomaly_Event.
3. WHEN a signal shift occurs with no Recipe version change, THE ProcessIQ_Backend SHALL raise it as a possible drift, contamination or malfunction Anomaly_Event.
4. THE ProcessIQ_Backend SHALL make the recipe-change classification rules configurable per Site, line and Recipe.

### Requirement 6: Anomaly events and triage

**User Story:** As a Production Supervisor, I want each anomaly scored, explained and owned, so that it is triaged quickly.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store every Anomaly_Event with Monitoring_Model, model version, training window, Workstation, Recipe version, detection time, severity, score, contributing signals and status (`new`, `triaged`, `investigation_linked` or `dismissed`).
2. THE ProcessIQ_Backend SHALL obtain every score and contributing-signal attribution from the Analytics_Engine `multivariate_service`.
3. WHEN an Anomaly_Event is created, THE ProcessIQ_Backend SHALL set its severity from the configured thresholds and route it by the configured rules for its Site, line and Recipe.
4. WHEN an authorized User calls `POST /api/v1/process/monitoring/anomalies/{id}/triage/`, THE ProcessIQ_Backend SHALL record the new status, the actor and, for dismissal, the reason.
5. IF an Anomaly_Event is dismissed without a reason, THEN THE ProcessIQ_Backend SHALL reject the triage with HTTP 400.
6. THE ProcessIQ_Backend SHALL allow each Anomaly_Event to be linked to an Investigation, a Control_Plan_Item and an owner.
7. WHEN a User calls `GET /api/v1/process/monitoring/anomalies/`, THE ProcessIQ_Backend SHALL return only Anomaly_Events at the caller's Accessible_Sites.

### Requirement 7: Process knowledge graph (Phase 4)

**User Story:** As a Quality Engineer, I want anomalies explained with known cause-effect links, so that triage starts from likely causes.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store the Process_Knowledge_Graph as approved process elements and cause-effect links per Site.
2. WHERE a Process_Knowledge_Graph covers an Anomaly_Event's contributing signals, THE ProcessIQ_Backend SHALL attach a causal explanation built only from approved graph links.
3. THE ProcessIQ_Backend SHALL label every causal explanation as a hypothesis and SHALL NOT present it as a confirmed cause.

### Requirement 8: Control plans

**User Story:** As a Quality Engineer, I want approved control plans linked to charts and anomalies, so that every signal has an owner and a reaction plan.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Control_Plan with Site, line, Workstation, Product_Family, name, version, owner, approval status and effective dates.
2. THE ProcessIQ_Backend SHALL store each Control_Plan_Item with metric code, chart type, sampling plan, reaction plan and owner.
3. WHEN a Control_Plan is changed, THE ProcessIQ_Backend SHALL store a new version that needs an approved Approval_Request and keep the earlier version.
4. WHERE an SPC chart or Anomaly_Event matches a Control_Plan_Item, THE ProcessIQ_Frontend SHALL show the linked Control_Plan_Item and its owner.
5. THE ProcessIQ_Backend SHALL provide configurable Control_Plan templates scoped by Site and Product_Family.
6. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/process/control-plans/` and `GET, POST /api/v1/process/control-plans/{id}/items/`.

### Requirement 9: Measurement-system health

**User Story:** As a Quality Engineer, I want measurement systems watched continuously, so that I know when SPC and capability results cannot be trusted.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store MSA_Health_Records per metric and gauge with study type, Gage R&R percentage, drift since baseline, calibration status, status and recording time.
2. WHEN an MSA_Health_Record is calculated, THE ProcessIQ_Backend SHALL obtain its values from the Analytics_Engine `msa_health_service` and set its status from the configured `healthy`, `watch` and `degraded` thresholds.
3. WHILE a metric's measurement system is `degraded`, THE ProcessIQ_Frontend SHALL show a warning on that metric's SPC charts and capability results linking to the affected metric and equipment.
4. WHEN a capability result is calculated from data produced by a `degraded` measurement system, THE ProcessIQ_Backend SHALL store a warning flag with the Analysis_Result.
5. THE ProcessIQ_Backend SHALL expose `GET /api/v1/quality/msa-health/` and `GET /api/v1/quality/msa-health/{metric_id}/` for the caller's Accessible_Sites.

### Requirement 10: Defect classification (Phase 4)

**User Story:** As a Quality Engineer, I want routine defects classified automatically and unclear ones sent to people, so that reviewers spend time where it matters.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Defect_Classification_Model with Site, line, model type, version, labels, training window, status and approver.
2. IF a Defect_Classification_Model is not approved, THEN THE ProcessIQ_Backend SHALL reject prediction requests for it.
3. WHEN `POST /api/v1/quality/defect-classification/predict/` runs, THE ProcessIQ_Backend SHALL store a Classification_Result with model version, predicted label and confidence.
4. IF a Classification_Result's confidence is below the configured threshold or its predicted severity is high, THEN THE ProcessIQ_Backend SHALL set `requires_human_review` to true and queue it for review.
5. WHEN a reviewer calls `POST /api/v1/quality/defect-classification/results/{id}/review/`, THE ProcessIQ_Backend SHALL store the human label, reviewer and review time and keep the predicted label unchanged.
6. THE ProcessIQ_Backend SHALL make human review labels available as evaluation data for later model versions.
7. THE ProcessIQ_Backend SHALL make classification labels, review confidence threshold and model approval policy configurable.

### Requirement 11: Virtual metrology (Phase 4)

**User Story:** As a Quality Engineer, I want quality estimated where measurement is sparse, so that problems show up before the next physical measurement.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Virtual_Metrology_Model with Workstation, Product, target metric, model type, version, training window, validation metrics, status and approver.
2. IF a Virtual_Metrology_Model's validation metrics do not meet the configured thresholds, THEN THE ProcessIQ_Backend SHALL reject its approval.
3. WHEN `POST /api/v1/quality/virtual-metrology/predict/` runs, THE ProcessIQ_Backend SHALL store a VM_Prediction with predicted value, confidence and model version, calculated by the Analytics_Engine `virtual_metrology_service`.
4. THE ProcessIQ_Frontend SHALL label every VM_Prediction as a prediction with its confidence and model version, and SHALL NOT display it as a measured value.
5. THE ProcessIQ_Backend SHALL store VM_Predictions separately from measurement records and SHALL NOT use them as measurements in SPC or capability calculations.
6. THE ProcessIQ_Backend SHALL make virtual metrology targets, validation thresholds and prediction-use policy configurable per Site and Product.

### Requirement 12: Disposition suggestions

**User Story:** As a Quality Engineer, I want disposition suggestions with evidence, so that dispositions are consistent while I keep the decision.

#### Acceptance Criteria

1. WHEN an authorized User requests suggestions at `GET /api/v1/quality/nonconformances/{id}/disposition-suggestions/`, THE ProcessIQ_Backend SHALL return Disposition_Suggestions based on defect code, severity, Product and historical dispositions, each with evidence references and confidence.
2. THE ProcessIQ_Backend SHALL provide no path by which a Disposition_Suggestion sets a Nonconformance disposition.
3. WHEN a disposition is decided, THE ProcessIQ_Backend SHALL record the deciding User and the suggestion, if any, that was shown.
4. THE ProcessIQ_Frontend SHALL show the deciding authority next to every Disposition_Suggestion.
5. THE ProcessIQ_Backend SHALL make the disposition suggestion policy configurable and SHALL reject any configuration that allows suggestions to apply automatically.

### Requirement 13: Cleanliness and micro-contamination (Phase 4)

**User Story:** As a Quality Engineer, I want cleaning results treated as process data, so that cleanliness trends feed investigations and customer evidence.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Cleanliness_Record with Site, chamber part, cleaning process, micro-contamination results, analytical verification reference, status and recording time.
2. THE ProcessIQ_Backend SHALL validate Cleanliness_Records against the schema configured for their Site.
3. THE ProcessIQ_Backend SHALL allow Cleanliness_Records to be linked to defects and Investigations as Evidence.
4. WHEN a User opens cleaning effectiveness trends, THE ProcessIQ_Frontend SHALL show results calculated by the Analytics_Engine.
5. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/quality/cleanliness-records/` for the caller's Accessible_Sites.

### Requirement 14: Analytics services

**User Story:** As a Quality Engineer, I want the new calculations held to the same standard as the existing engine, so that their numbers can be relied on.

#### Acceptance Criteria

1. THE Analytics_Engine SHALL provide `multivariate_service`, `msa_health_service` and `virtual_metrology_service` as pure functions with no database, network or LLM access.
2. THE Analytics_Engine SHALL include for each of these services known-answer, edge-case, numerical precision, missing-data, outlier and reproducibility tests and a comparison with a published reference.
3. WHERE a model is trained with randomness, THE Analytics_Engine SHALL fix and store the seed so that retraining on the same data reproduces the model.

### Requirement 15: Agents

**User Story:** As a Technician, I want the monitoring and quality agents to explain anomalies and predictions, so that I understand them without reading model internals.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL extend the Process Monitoring Specialist_Agent to evaluate Anomaly_Events, add Recipe context and triage severity.
2. THE ProcessIQ_Backend SHALL provide the Recipe Context, Defect Classification and Virtual Metrology Specialist_Agents.
3. THE Tool_Registry SHALL provide `get_process_signals`, `calculate_multivariate_anomaly`, `get_recipe_context`, `get_control_plan`, `predict_defect_class`, `predict_virtual_metrology`, `get_msa_health`, `suggest_disposition` and `get_cleanliness_records`.
4. IF one of these agents reports an anomaly score, causal explanation, prediction or classification not returned by a tool in the same run, THEN THE ProcessIQ_Backend SHALL reject its Agent_Output.
5. THE ProcessIQ_Backend SHALL require every prediction or classification in an Agent_Output to carry the model version and confidence and to be labeled as a prediction.

### Requirement 16: Process monitoring pages

**User Story:** As a Production Supervisor, I want process monitoring in one place, so that I can see anomalies and their status.

#### Acceptance Criteria

1. WHEN a User opens `/process-monitoring`, THE ProcessIQ_Frontend SHALL show Anomaly_Events, Monitoring_Models and Control_Plan links for the selected Site.
2. THE ProcessIQ_Frontend SHALL show multivariate monitoring results, VM_Predictions and MSA health within `/analytics`.
3. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states on every page in this spec.
4. WHERE a value on these pages comes from simulated data, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.

### Requirement 17: Configuration defaults

**User Story:** As an Administrator, I want safe defaults for monitoring and quality intelligence, so that nothing raises alerts or predictions before it is approved.

#### Acceptance Criteria

1. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed monitoring as disabled until a Monitoring_Model is approved and anomaly routing to the Site quality queue, each with the Pending_Confirmation_Flag.
2. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed human review for confidence below 0.80, a `degraded` MSA threshold of 30 percent Gage R&R, and Disposition_Suggestions disabled until approved, each with the Pending_Confirmation_Flag.
3. THE Configuration_UI SHALL list every seeded value in this spec in the "Decisions requiring confirmation" panel until it is confirmed.
