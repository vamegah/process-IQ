# Requirements Document

## Introduction

Spec 02 of UCT ProcessIQ (ERD v1.0, Phase 2 "Statistical and Capacity Intelligence", engine part). It delivers the deterministic analytics engine in `backend/apps/analytics_engine/`: SPC, capability, MSA, yield, OEE, Pareto, takt, bottleneck, FMEA scoring, capacity, demand forecasting, scenarios and KPI change testing. Every number any later spec shows to a User comes from this engine (R-02, ERD FR-AGENT-04).

**ERD coverage:** FR-SPC-01 to FR-SPC-11, FR-CAP-02 to FR-CAP-05 (calculations), FR-LEAN-02 and FR-LEAN-03 (calculations), FR-QA-06, FR-KPI-06 (statistical tests), FR-DATA-ARCH-04, the analytics engine requirements in Section 11.2, the capacity calculations in Section 9.3, NFR-03, NFR-10, NFR-15, and acceptance criteria AC-04, AC-05 and AC-14.

**Out of scope:** the capacity screens and workflows (spec 03), causal and Bayesian analytics, real-time SPC streaming and optimization solvers (deferred, ERD Section 15).

**Depends on:** specs 00 and 01. Pandas, NumPy and SciPy (ERD Section 16) need an ADR before they are added (R-01).

## Glossary

- **Analytics_Engine**: The package `backend/apps/analytics_engine/`, made of pure calculation services.
- **Analytics_Service**: One module of the Analytics_Engine, for example `capability_service.py`.
- **Analytics_API**: The `/api/v1/analytics/` endpoints that run Analytics_Services on stored data.
- **Analysis_Result**: A stored calculation output with its Input_Dataset_Reference, Algorithm_Version, parameters and result.
- **Input_Dataset_Reference**: A stable identifier of the exact records an Analysis_Result used.
- **Algorithm_Version**: The version string of the Analytics_Service function that produced a result.
- **Stability_Gate**: The check that a process is in statistical control before capability is reported as interpretable.
- **Agent_Confidence**: A confidence value estimated by an AI agent, which is not a statistical measure.
- **Statistical_Confidence**: A confidence level or p-value computed by the Analytics_Engine.
- **Forecast_Method**: A deterministic demand forecasting method in `forecast_service.py`.
- **Scenario_Input**: A set of changes to capacity inputs, such as shifts, cycle time, downtime, staffing, line balance or equipment count.
- **ProcessIQ_Backend**, **Site**, **Accessible_Site**, **Controlled_Error_Response**: As defined in spec 00.
- **Manufacturing_Record**, **Capacity_Input_Record**: As defined in spec 01.

## Requirements

### Requirement 1: Service contract

**User Story:** As a Quality Engineer, I want every calculation to be a tested pure function, so that results are correct and repeatable.

#### Acceptance Criteria

1. THE Analytics_Engine SHALL implement each calculation as a function that takes values and parameters and returns a plain dictionary, with no database, network or LLM access.
2. THE Analytics_Engine SHALL provide the Analytics_Services `spc_service`, `capability_service`, `msa_service`, `yield_service`, `oee_service`, `pareto_service`, `takt_service`, `bottleneck_service`, `fmea_service`, `capacity_service`, `forecast_service`, `scenario_service` and `kpi_test_service`, one module each.
3. IF an Analytics_Service receives fewer values than its method requires, non-finite values, or invalid parameters, THEN THE Analytics_Service SHALL raise a `ValueError` whose message names the problem.
4. THE Analytics_Engine SHALL return every result with its method name, sample size, the estimator used and its Algorithm_Version.
5. WHERE an Analytics_Service excludes input values under a documented rule, THE Analytics_Service SHALL return the excluded count and the rule name.
6. WHEN an Analytics_Service is called twice with identical inputs, THE Analytics_Service SHALL return identical outputs.

### Requirement 2: Control charts

**User Story:** As a Quality Engineer, I want control charts, so that I can see whether a process is stable.

#### Acceptance Criteria

1. THE `spc_service` SHALL calculate X-bar/R, I-MR, p, np, c and u charts, returning center line, upper control limit, lower control limit and plotted points.
2. THE `spc_service` SHALL flag points beyond the control limits and SHALL name the run rule applied to each flagged point.
3. IF X-bar/R input subgroups have unequal sizes, THEN THE `spc_service` SHALL raise a `ValueError`.
4. WHEN control limits are calculated for a p, np, c or u chart, THE `spc_service` SHALL clamp a negative lower control limit to zero and report that the limit was clamped.

### Requirement 3: Process capability

**User Story:** As a Quality Engineer, I want Cp, Cpk, Pp and Ppk, so that I can judge whether a process meets its specification.

#### Acceptance Criteria

1. THE `capability_service` SHALL calculate Cp, Cpk, Pp and Ppk with the sigma estimator named in the result.
2. IF the lower specification limit is greater than or equal to the upper specification limit, THEN THE `capability_service` SHALL raise a `ValueError`.
3. IF the sample standard deviation is zero, THEN THE `capability_service` SHALL raise a `ValueError`.
4. WHEN the Stability_Gate reports the process as not in control, THE `capability_service` SHALL return the result with `interpretable` set to false and a reason, and SHALL NOT label the process capable.
5. WHEN the Stability_Gate reports the process as in control, THE `capability_service` SHALL return `interpretable` set to true.

### Requirement 4: Measurement system analysis

**User Story:** As a Quality Engineer, I want Gage R&R and attribute agreement, so that I know whether measurements can be trusted.

#### Acceptance Criteria

1. THE `msa_service` SHALL calculate repeatability, reproducibility and percent Gage R&R from a crossed study of parts, operators and trials.
2. THE `msa_service` SHALL calculate attribute agreement within appraisers, between appraisers and against a standard.
3. IF a Gage R&R study does not have the same number of trials for every part and operator, THEN THE `msa_service` SHALL raise a `ValueError`.

### Requirement 5: Yield, OEE and Pareto

**User Story:** As a Manufacturing Engineer, I want yield, OEE and Pareto results, so that I can find quality and efficiency losses.

#### Acceptance Criteria

1. THE `yield_service` SHALL calculate first pass yield per step and rolled throughput yield across steps.
2. THE `oee_service` SHALL calculate availability, performance, quality and OEE as their product.
3. IF an OEE input has planned production time of zero, THEN THE `oee_service` SHALL raise a `ValueError`.
4. THE `pareto_service` SHALL return categories sorted by descending frequency with count, percentage and cumulative percentage.
5. WHEN two categories have the same frequency, THE `pareto_service` SHALL order them by category name.
6. THE `yield_service` SHALL calculate defect rate, scrap rate and rework rate from unit counts.

### Requirement 6: Takt, cycle time and bottlenecks

**User Story:** As a Manufacturing Engineer, I want takt, cycle time and bottleneck results, so that I can find flow constraints.

#### Acceptance Criteria

1. THE `takt_service` SHALL calculate takt time as available production time divided by customer demand.
2. THE `takt_service` SHALL compare each Workstation's cycle time with takt time and report the difference.
3. IF customer demand is zero or negative, THEN THE `takt_service` SHALL raise a `ValueError`.
4. THE `bottleneck_service` SHALL identify the constraining Workstation or resource as the one with the lowest throughput rate, and SHALL report each resource's throughput, utilization, queue length, waiting time and work in progress where provided.
5. THE `bottleneck_service` SHALL calculate line balance efficiency from Workstation cycle times.

### Requirement 7: FMEA scoring

**User Story:** As a Quality Engineer, I want FMEA risk scores calculated consistently, so that risks are ranked the same way everywhere.

#### Acceptance Criteria

1. THE `fmea_service` SHALL calculate the risk priority number as severity times occurrence times detection.
2. THE `fmea_service` SHALL calculate action priority from severity, occurrence and detection using the configured action priority table.
3. IF severity, occurrence or detection is outside 1 to 10, THEN THE `fmea_service` SHALL raise a `ValueError`.

### Requirement 8: Capacity calculations

**User Story:** As a Capacity Planner, I want capacity measures calculated from real constraints, so that capacity decisions do not assume every minute is productive.

#### Acceptance Criteria

1. THE `capacity_service` SHALL calculate available capacity as available production hours times production rate.
2. THE `capacity_service` SHALL calculate required capacity as demand times standard cycle time.
3. THE `capacity_service` SHALL calculate utilization as required capacity divided by available capacity times 100.
4. THE `capacity_service` SHALL calculate capacity cushion as 100 percent minus utilization.
5. THE `capacity_service` SHALL calculate capacity gap as required capacity minus available capacity.
6. THE `capacity_service` SHALL calculate throughput as units completed divided by elapsed time.
7. THE `capacity_service` SHALL calculate labor capacity as available labor hours divided by labor hours per unit.
8. THE `capacity_service` SHALL calculate equipment utilization as operating time divided by available time.
9. WHERE product mix, changeover time, yield, staffing or planned maintenance inputs are provided, THE `capacity_service` SHALL subtract changeover and maintenance time from available time, weight cycle time by product mix, and divide required output by yield before calculating capacity.
10. THE `capacity_service` SHALL return which adjustments were applied and which were skipped for missing inputs.
11. IF available capacity is zero, THEN THE `capacity_service` SHALL raise a `ValueError` instead of returning a utilization.
12. WHEN a line runs 450 available minutes per shift with a 15-minute cycle time, one shift per day and demand of 36 units per day, THE `capacity_service` SHALL return a daily capacity of 30 units and a capacity gap of 6 units.

### Requirement 9: Demand forecasting

**User Story:** As a Capacity Planner, I want deterministic demand forecasts and forecast accuracy, so that capacity is compared with defensible demand numbers.

#### Acceptance Criteria

1. THE `forecast_service` SHALL provide the Forecast_Methods naive, moving average and seasonal naive, each selected by name with explicit parameters.
2. THE `forecast_service` SHALL return the forecast per period with the Forecast_Method name, parameters and Algorithm_Version.
3. THE `forecast_service` SHALL calculate forecast accuracy as mean absolute percentage error and forecast bias from actual and forecast values.
4. IF an actual demand value used for mean absolute percentage error is zero, THEN THE `forecast_service` SHALL exclude that period from the error and return the excluded count.
5. IF the history is shorter than the selected Forecast_Method requires, THEN THE `forecast_service` SHALL raise a `ValueError` naming the required length.

### Requirement 10: Scenario calculation

**User Story:** As a Capacity Planner, I want what-if scenarios recalculated deterministically, so that I can compare options with the same inputs every time.

#### Acceptance Criteria

1. WHEN the `scenario_service` receives a baseline capacity input and a Scenario_Input, THE `scenario_service` SHALL recalculate capacity with the `capacity_service` and return the baseline result, the scenario result and the differences.
2. THE `scenario_service` SHALL support changes to demand, number of shifts, shift length, cycle time, downtime, staffing, line balance and equipment count.
3. THE `scenario_service` SHALL use no random sampling.
4. IF a Scenario_Input sets a value outside its physical range, such as negative hours or more than 24 hours per day, THEN THE `scenario_service` SHALL raise a `ValueError`.

### Requirement 11: KPI change testing

**User Story:** As an Operations Manager, I want to know whether a KPI change is statistically meaningful, so that a temporary fluctuation is not reported as an improvement.

#### Acceptance Criteria

1. THE `kpi_test_service` SHALL provide a two-sample t-test, a two-proportion test and a control-chart shift test for comparing a KPI before and after a change.
2. WHEN a KPI change test runs, THE Analytics_Engine SHALL return the test name, the test statistic, the p-value, the confidence level and whether the change is statistically meaningful at that level.
3. IF a KPI change test receives fewer observations than the test requires, THEN THE Analytics_Engine SHALL return `insufficient_data` instead of a test result.

### Requirement 12: Result storage and reproducibility

**User Story:** As an Auditor / Compliance Reviewer, I want every stored result reproducible, so that a reported number can be checked later.

#### Acceptance Criteria

1. WHEN the Analytics_API stores an Analysis_Result, THE ProcessIQ_Backend SHALL store the Input_Dataset_Reference, Algorithm_Version, parameters and result.
2. WHEN a stored Analysis_Result is recalculated from its Input_Dataset_Reference with the same Algorithm_Version and parameters, THE ProcessIQ_Backend SHALL produce an identical result.
3. IF code attempts to update a stored Analysis_Result, THEN THE ProcessIQ_Backend SHALL reject the operation.
4. WHEN a calculation is repeated, THE ProcessIQ_Backend SHALL store it as a new Analysis_Result.
5. THE ProcessIQ_Backend SHALL label every Analysis_Result confidence value as Statistical_Confidence, distinct from any Agent_Confidence field.

### Requirement 13: Analytics API

**User Story:** As a Manufacturing Engineer, I want API endpoints that run analyses on stored data, so that the UI and AI agents use the same results.

#### Acceptance Criteria

1. THE Analytics_API SHALL expose `POST /api/v1/analytics/spc/`, `POST /api/v1/analytics/capability/`, `POST /api/v1/analytics/msa/`, `POST /api/v1/analytics/yield/`, `POST /api/v1/analytics/takt-time/`, `POST /api/v1/analytics/oee/`, `GET /api/v1/analytics/trends/` and `GET /api/v1/quality/pareto/`.
2. WHEN an Analytics_API request selects records, THE ProcessIQ_Backend SHALL use only records at the caller's Accessible_Sites.
3. IF an Analytics_Service raises a `ValueError`, THEN THE Analytics_API SHALL return HTTP 400 with a Controlled_Error_Response containing the message.
4. WHERE an analysis is expected to exceed the synchronous time limit, THE Analytics_API SHALL run it in a background worker and return a task id and status.
5. WHEN a capability request is made, THE Analytics_API SHALL run the Stability_Gate on the same data with the `spc_service` and pass its result to the `capability_service`.

### Requirement 14: Verification of the engine

**User Story:** As a Quality Engineer, I want the engine tested against known answers and trusted references, so that its numbers can be relied on.

#### Acceptance Criteria

1. THE Analytics_Engine SHALL include, for every Analytics_Service, a known-answer test with the expected value calculated by hand and written in the test.
2. THE Analytics_Engine SHALL include, for every Analytics_Service, edge-case tests for empty input, one value, zero variance, non-finite values and invalid limits.
3. THE Analytics_Engine SHALL include, for every Analytics_Service, a reproducibility test and a test that invalid input raises.
4. THE Analytics_Engine SHALL include tests that compare results with values from a published statistical reference and record the reference in the test.
5. THE Analytics_Engine SHALL include numerical precision tests that compare floating point results within a stated tolerance.
