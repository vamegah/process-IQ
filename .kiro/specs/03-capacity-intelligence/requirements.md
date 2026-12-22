# Requirements Document

## Introduction

Spec 03 of UCT ProcessIQ (ERD v1.0 Section 9, Capacity Intelligence). It delivers capacity resources, shift calendars, resource availability, demand forecasts, capacity plans, analysis, gap and bottleneck views, what-if scenarios, capacity reports, and the `/capacity` module with its ten views. All numbers come from the spec 02 Analytics_Engine.

ProcessIQ is an engineering intelligence layer next to UCT's planning systems. It does not replace them (ERD Section 3.1 and risk "Capacity planning conflicts").

**ERD coverage:** BO-06, FR-CAP-01, FR-CAP-06 to FR-CAP-19, FR-DASH-01 (capacity tiles), FR-DASH-05, the capacity tables in Section 9.4, the capacity APIs in Section 9.5, and acceptance criteria AC-13, AC-15, AC-16, AC-17, AC-18 and AC-19.

**Delivered by later specs:** the Capacity Planning, Demand Forecasting and Resource Optimization agents and FR-CAP-20 (spec 04); approval routing and scenario commitment (FR-APM-09, spec 06); cross-site benchmarking, digital twin and optimization solver (deferred, ERD Section 15).

**Depends on:** specs 00, 01 and 02.

## Glossary

- **Capacity_Module**: The capacity part of ProcessIQ_Backend and the `/capacity` route of ProcessIQ_Frontend.
- **Capacity_Resource**: An equipment item, labor group or Workstation whose hours limit output.
- **Shift_Calendar**: A Site's working schedule of shifts, breaks and non-working days.
- **Resource_Availability**: Available operating hours for one Capacity_Resource in one period, after shifts, downtime and maintenance.
- **Skill_Qualification**: A skill a labor Capacity_Resource holds and a Workstation requires.
- **Demand_Forecast**: Demand per Product or Product_Family per period, either uploaded or produced by a Forecast_Method.
- **Order_Backlog**: Open Production_Order quantity not yet produced.
- **Capacity_Plan**: A named capacity planning record for a Site and period range with its owner.
- **Capacity_Requirement**: Required resources and hours to meet a Demand_Forecast.
- **Capacity_Snapshot**: A stored, unchangeable capacity measurement for a period.
- **Production_Schedule**: Planned production quantities per line and period.
- **Capacity_Scenario**: A stored what-if calculation with its baseline, Scenario_Input, results, assumptions and status.
- **Capacity_Constraint**: An identified limit on output with its type: workstation, line, labor, equipment or material.
- **Material_Readiness**: Whether the materials for a planned quantity are available, from uploaded inventory, shortage and supplier lead-time data.
- **Approval_Request**: The approval record delivered by spec 06.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Role**, **Site**, **Accessible_Site**, **ProductionLine**, **Workstation**, **AuditLog**, **KPI_Tile**, **Illustrative_Data_Label**: As defined in spec 00.
- **Product**, **Product_Family**, **Production_Order**, **Capacity_Input_Record**: As defined in spec 01.
- **Analytics_Engine**, **Analysis_Result**, **Forecast_Method**, **Scenario_Input**: As defined in spec 02.

## Requirements

### Requirement 1: Capacity resources

**User Story:** As a Capacity Planner, I want equipment, labor and workstations registered as capacity resources, so that capacity is calculated from what actually limits output.

#### Acceptance Criteria

1. THE Capacity_Module SHALL store each Capacity_Resource with its Site, type (equipment, labor or workstation), name, linked Workstation or equipment, and status.
2. WHEN a User calls `GET /api/v1/capacity/resources/`, THE Capacity_Module SHALL return only Capacity_Resources at the caller's Accessible_Sites, with pagination, filtering and sorting.
3. THE Capacity_Module SHALL store Skill_Qualifications held by each labor Capacity_Resource and required by each Workstation.
4. IF a labor Capacity_Resource is assigned to a Workstation whose required Skill_Qualification it does not hold, THEN THE Capacity_Module SHALL exclude those hours from that Workstation's available labor and report the mismatch as a Capacity_Constraint.

### Requirement 2: Shift calendars and availability

**User Story:** As a Production Supervisor, I want shift calendars and availability stored, so that available hours reflect real schedules, downtime and maintenance.

#### Acceptance Criteria

1. THE Capacity_Module SHALL store a Shift_Calendar per Site with shifts, shift lengths, breaks and non-working days in the Site's timezone.
2. WHEN Resource_Availability is calculated for a period, THE Capacity_Module SHALL subtract recorded downtime and planned maintenance from the scheduled shift hours.
3. THE Capacity_Module SHALL store each calculated Resource_Availability with its period, scheduled hours, deductions and available hours.
4. WHEN a User changes a Shift_Calendar, THE Capacity_Module SHALL append an AuditLog row and SHALL NOT change earlier Capacity_Snapshots.
5. WHERE a Site records overtime hours, THE Capacity_Module SHALL report overtime hours separately from scheduled hours.

### Requirement 3: Demand forecasts

**User Story:** As a Capacity Planner, I want demand forecasts compared with capacity, so that I can see whether demand can be met.

#### Acceptance Criteria

1. THE Capacity_Module SHALL store Demand_Forecasts per Site, Product or Product_Family and period, with their source (uploaded or Forecast_Method).
2. WHEN a User calls `POST /api/v1/capacity/forecast/` with a Forecast_Method and history range, THE Capacity_Module SHALL produce the forecast with the Analytics_Engine and store it with the method, parameters and Analysis_Result.
3. THE Capacity_Module SHALL calculate Order_Backlog from open Production_Order quantities.
4. WHEN a Demand_Forecast is published, THE Capacity_Module SHALL create a pending Approval_Request of action type `demand_forecast_publish` and SHALL keep the forecast in draft until it is approved.
5. WHERE actual demand exists for past forecast periods, THE Capacity_Module SHALL show forecast accuracy and bias from the Analytics_Engine.

### Requirement 4: Capacity analysis

**User Story:** As a Capacity Planner, I want to run a capacity analysis for a site, line and period, so that I know available capacity, required capacity, utilization and gaps.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/capacity/analyze/` with a Site, optional ProductionLine, optional Product and period range, THE Capacity_Module SHALL calculate available capacity, required capacity, utilization, capacity cushion, capacity gap, throughput, labor capacity and equipment utilization with the Analytics_Engine.
2. THE Capacity_Module SHALL pass product mix, changeover time, yield, staffing and maintenance Capacity_Input_Records to the Analytics_Engine where they exist.
3. THE Capacity_Module SHALL report which adjustments were applied and which were skipped for missing data.
4. WHEN a capacity analysis completes, THE Capacity_Module SHALL store a Capacity_Snapshot linked to its Analysis_Result.
5. IF code attempts to update a stored Capacity_Snapshot, THEN THE Capacity_Module SHALL reject the operation.
6. THE Capacity_Module SHALL report daily, weekly and monthly output and capacity for the selected range.

### Requirement 5: Capacity gaps

**User Story:** As an Operations Manager, I want capacity gaps by site, line, product and period with their causes, so that I know what prevents demand from being met.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/capacity/gaps/`, THE Capacity_Module SHALL return capacity gaps by Site, ProductionLine, Product and period for the caller's Accessible_Sites.
2. WHEN a gap is positive, THE Capacity_Module SHALL list the Capacity_Constraints that cause it, with each constraint's type and the hours or units it removes.
3. WHEN no gap exists for a period, THE Capacity_Module SHALL return the remaining capacity for that period.

### Requirement 6: Bottlenecks and constraints

**User Story:** As a Manufacturing Engineer, I want bottlenecks identified across workstations, labor, equipment and material, so that improvement effort goes to the real constraint.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/capacity/bottlenecks/`, THE Capacity_Module SHALL return the constraining resource per ProductionLine from the Analytics_Engine `bottleneck_service`.
2. THE Capacity_Module SHALL classify each Capacity_Constraint as workstation, line, labor, equipment or material.
3. THE Capacity_Module SHALL store each identified Capacity_Constraint with its period and the Analysis_Result that found it.
4. WHERE Material_Readiness data shows a shortage or a supplier lead time that ends after the planned production date, THE Capacity_Module SHALL report a material Capacity_Constraint for the affected quantity.

### Requirement 7: Material readiness

**User Story:** As a Supply Chain / Materials Planner, I want material availability and lead times considered, so that capacity plans account for parts that will not arrive in time.

#### Acceptance Criteria

1. THE Capacity_Module SHALL read material availability, inventory, component shortages and supplier lead times from uploaded Capacity_Input_Records.
2. WHEN Material_Readiness is calculated for a Production_Schedule, THE Capacity_Module SHALL mark each scheduled quantity as ready, short or late.
3. WHERE no material data exists for a period, THE Capacity_Module SHALL report Material_Readiness as `insufficient_data` and SHALL NOT assume materials are available.

### Requirement 8: Capacity plans and schedules

**User Story:** As a Capacity Planner, I want capacity plans and production schedules stored with owners, so that capacity work is accountable.

#### Acceptance Criteria

1. THE Capacity_Module SHALL store each Capacity_Plan with Site, period range, named owner, status and linked Capacity_Requirements.
2. THE Capacity_Module SHALL store Production_Schedules per ProductionLine and period.
3. IF a User who does not hold the Capacity Planner or Administrator Role at the Site creates or edits a Capacity_Plan, THEN THE Capacity_Module SHALL return HTTP 403.
4. WHEN a Capacity_Plan is submitted, THE Capacity_Module SHALL create a pending Approval_Request of action type `capacity_plan`.

### Requirement 9: What-if scenarios

**User Story:** As a Capacity Planner, I want to simulate demand, shift, cycle-time, downtime, line-balance and equipment changes, so that I can compare options before committing.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/capacity/simulate/` with a baseline and a Scenario_Input, THE Capacity_Module SHALL return the baseline result, the scenario result and the differences from the Analytics_Engine `scenario_service`.
2. WHEN a User calls `POST /api/v1/capacity/scenarios/`, THE Capacity_Module SHALL store a Capacity_Scenario with its baseline, Scenario_Input, assumptions, results and status `draft`.
3. WHEN a User calls `GET /api/v1/capacity/scenarios/{id}/`, THE Capacity_Module SHALL return the stored Capacity_Scenario for an Accessible_Site.
4. IF code attempts to change the inputs or results of a stored Capacity_Scenario, THEN THE Capacity_Module SHALL reject the operation.
5. WHEN a User edits a stored Capacity_Scenario, THE Capacity_Module SHALL store the edited version as a new Capacity_Scenario linked to the original.
6. THE Capacity_Module SHALL provide no path that turns a Capacity_Scenario into an approved plan without an approved Approval_Request of action type `scenario_commit`.

### Requirement 10: Capacity recommendations

**User Story:** As an Operations Manager, I want feasible capacity options with their constraints and risks, so that I can decide how to close a gap.

#### Acceptance Criteria

1. WHEN a capacity gap is positive, THE Capacity_Module SHALL list candidate options from cycle-time reduction, additional shifts, downtime reduction, line balancing and additional equipment, each with its scenario result.
2. THE Capacity_Module SHALL state each option's remaining constraints and risks.
3. IF no validated cost and capacity assumptions exist for an option, THEN THE Capacity_Module SHALL show no cost or savings figure for it.
4. WHEN a capacity expansion option is proposed for adoption, THE Capacity_Module SHALL create a pending Approval_Request of action type `capacity_expansion`.

### Requirement 11: Capacity overview

**User Story:** As an Operations Manager, I want a capacity overview, so that I can see capacity health at a glance.

#### Acceptance Criteria

1. WHEN a User calls `GET /api/v1/capacity/overview/` for a Site and period, THE Capacity_Module SHALL return available capacity, demand forecast, utilization, remaining capacity and utilization per ProductionLine.
2. WHEN a User opens `/capacity`, THE ProcessIQ_Frontend SHALL show the overview values for the selected Site.
3. THE ProcessIQ_Frontend SHALL show the Dashboard KPI_Tiles for Capacity Utilization, Demand Forecast, Capacity Gap and Remaining Capacity from the overview endpoint.
4. WHERE a capacity value is derived from simulated or illustrative data, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.

### Requirement 12: Capacity module views

**User Story:** As a Capacity Planner, I want one capacity module with views for each kind of analysis, so that capacity work is in one place.

#### Acceptance Criteria

1. THE ProcessIQ_Frontend SHALL provide, within `/capacity`, the views Capacity Overview, Production Capacity, Equipment Utilization, Labor and Shift Planning, Demand Forecasting, Bottleneck Analysis, Capacity Gap Analysis, What-if Simulation, AI Recommendations and Capacity Reports.
2. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states in every capacity view.
3. THE ProcessIQ_Frontend SHALL give every capacity chart a text alternative and make it operable by keyboard.
4. WHILE spec 04 has not delivered the capacity agents, THE ProcessIQ_Frontend SHALL show the AI Recommendations view as unavailable.

### Requirement 13: Capacity reports

**User Story:** As an Operations Manager, I want capacity reports by site, line, product and period, so that I can share capacity status.

#### Acceptance Criteria

1. WHEN a User requests a capacity report, THE Capacity_Module SHALL build it only from stored Capacity_Snapshots, Capacity_Scenarios and Analysis_Results.
2. THE Capacity_Module SHALL allow filtering a capacity report by Site, ProductionLine, Product and period.
3. THE Capacity_Module SHALL list in every capacity report the data gaps and skipped adjustments that limit its accuracy.
