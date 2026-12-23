# Requirements Document

## Introduction

Spec 01 of UCT ProcessIQ (ERD v1.0, Phase 1 data foundation). It delivers products and production orders, CSV and Excel imports with validation, the manufacturing record types the analytics and capacity specs read (production, defect, inspection, measurement, downtime and capacity input records), data lineage, the Data Source Registry for open decision D-02, mock connectors, and data quality indicators.

Defects are registered here as data. Nonconformance management, corrective actions and verification are in spec 05.

**ERD coverage:** FR-DATA-01 (products, orders), FR-DATA-02 to FR-DATA-10, FR-QA-01 and FR-QA-02 (registration and records), FR-SRC-01 to FR-SRC-11, FR-DATA-ARCH-02, FR-DATA-ARCH-03, FR-DATA-ARCH-05 (record links), FR-DATA-ARCH-07, FR-DATA-ARCH-09, FR-DATA-ARCH-10, the semantic manufacturing layer from Section 15 (units and measure definitions), File security from Section 13, and acceptance criteria AC-03, AC-22 and the data part of AC-18.

**Out of scope:** live MES, QMS, ERP, CMMS or IoT connections (Phase 4), any write to an external system, and event-driven or streaming ingestion (deferred, ERD Section 15).

**Depends on:** spec 00.

## Glossary

- **ProcessIQ_Backend**: The Django REST Framework service that exposes the `/api/v1/` API.
- **ProcessIQ_Frontend**: The Next.js web application.
- **Import_Service**: The ProcessIQ_Backend component that parses, validates and stores uploaded files as an Import_Run.
- **Import_Run**: One processing of one uploaded file or one connector sync, with its status, row counts and errors.
- **Manufacturing_Record**: A stored production, defect, inspection, measurement, downtime or capacity input row.
- **Capacity_Input_Record**: A Manufacturing_Record that carries product mix, changeover time, yield, staffing, shift or maintenance data used by spec 03.
- **Product**: A manufactured item with a product code, name, revision and optional product family.
- **Product_Family**: A named group of Products.
- **Production_Order**: A planned quantity of one Product on one ProductionLine.
- **Data_Source**: A registered origin of Manufacturing_Records at one Site, with a source type and a priority rank.
- **Source_Type**: One of csv, excel, mes, qms, erp, cmms, iot or manual.
- **Priority_Rank**: An integer per Site where a lower value means a higher priority.
- **Mock_Connector**: A simulated connector for a non-file Source_Type that produces normal, degraded, failure or late-data behavior.
- **Lineage_Record**: The stored link from a Manufacturing_Record to its Data_Source, Import_Run, source row and conflict decision.
- **Unit_Definition**: A registered unit of measure with its dimension and conversion to the base unit.
- **Approval_Request**: The approval record delivered by spec 06.
- **Site**, **Accessible_Site**, **AuditLog**, **Controlled_Error_Response**, **Illustrative_Data_Label**: As defined in spec 00.

## Requirements

### Requirement 1: Products and production orders

**User Story:** As a Manufacturing Engineer, I want products and production orders stored, so that production and capacity data can refer to what is made and planned.

#### Acceptance Criteria

1. WHEN an authorized User creates a Product with a product code, name and revision, THE ProcessIQ_Backend SHALL persist it with an optional Product_Family.
2. IF a Product request reuses a product code and revision that already exist in the Organization, THEN THE ProcessIQ_Backend SHALL return HTTP 400.
3. WHEN an authorized User creates a Production_Order, THE ProcessIQ_Backend SHALL require an existing Product, an existing ProductionLine at an Accessible_Site and a positive quantity.
4. WHEN a User calls `GET /api/v1/production/orders/`, THE ProcessIQ_Backend SHALL return only Production_Orders on ProductionLines at the caller's Accessible_Sites, with pagination, filtering and sorting.

### Requirement 2: File upload

**User Story:** As a Manufacturing Engineer, I want to upload CSV and Excel files, so that I can load manufacturing data without a system integration.

#### Acceptance Criteria

1. WHEN an authorized User uploads a CSV or Excel file to `POST /api/v1/production/imports/` with a target record type and Site, THE Import_Service SHALL create an Import_Run and return its id and status without waiting for processing to finish.
2. THE Import_Service SHALL process each Import_Run in a background worker.
3. IF an uploaded file is not CSV or Excel by content, or exceeds the configured maximum size, THEN THE ProcessIQ_Backend SHALL reject it with HTTP 400 before storing it.
4. THE ProcessIQ_Backend SHALL scan every uploaded file for malware before parsing it.
5. IF the malware scan flags an uploaded file, THEN THE ProcessIQ_Backend SHALL quarantine the file, mark the Import_Run as rejected and append an AuditLog row.
6. THE ProcessIQ_Backend SHALL store uploaded files in object storage that only authorized Users at the file's Site can read.

### Requirement 3: Import validation

**User Story:** As a Manufacturing Engineer, I want every imported row validated, so that bad data does not reach analytics.

#### Acceptance Criteria

1. WHEN the Import_Service processes an Import_Run, THE Import_Service SHALL validate every row for required columns, data types, missing values, duplicates, units, timestamps and Site ownership.
2. IF a row fails validation, THEN THE Import_Service SHALL reject that row and record its row number, column and reason.
3. THE Import_Service SHALL store accepted rows even when other rows in the same file are rejected.
4. IF a row references a Site that is not an Accessible_Site of the uploading User, THEN THE Import_Service SHALL reject that row.
5. IF a row's timestamp has no timezone, THEN THE Import_Service SHALL interpret it in the target Site's timezone and store it in UTC.
6. IF a row's value uses a unit that has no Unit_Definition, THEN THE Import_Service SHALL reject that row.
7. WHEN a User calls `GET /api/v1/production/imports/{id}/`, THE ProcessIQ_Backend SHALL return the Import_Run status, total, accepted and rejected row counts and the row-level rejection reasons.

### Requirement 4: Manufacturing record types

**User Story:** As a Quality Engineer, I want production, defect, inspection, measurement, downtime and capacity input records stored in one model, so that every module reads the same data.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store production records with order, Workstation, good quantity, scrap quantity and timestamp.
2. THE ProcessIQ_Backend SHALL store defects with Product, Workstation, defect code, severity and description.
3. THE ProcessIQ_Backend SHALL store inspection records with Product, inspection type, result and inspector.
4. THE ProcessIQ_Backend SHALL store measurement records with metric, measured value, unit, timestamp and equipment.
5. THE ProcessIQ_Backend SHALL store downtime records with equipment or Workstation, start, end and reason category.
6. THE ProcessIQ_Backend SHALL store Capacity_Input_Records for product mix, changeover time, yield, staffing, shift and maintenance where the source provides them.
7. THE ProcessIQ_Backend SHALL store each Manufacturing_Record with a path to exactly one Site.
8. WHEN a User calls `GET /api/v1/quality/defects/`, THE ProcessIQ_Backend SHALL return only defects at the caller's Accessible_Sites.
9. WHEN an authorized User submits a defect to `POST /api/v1/quality/defects/`, THE ProcessIQ_Backend SHALL store it with the submitting User and the `manual` Source_Type.

### Requirement 5: History preservation

**User Story:** As an Auditor / Compliance Reviewer, I want earlier values kept, so that past analyses can be reproduced.

#### Acceptance Criteria

1. WHEN a corrected value arrives for an existing Manufacturing_Record, THE ProcessIQ_Backend SHALL store a new revision and keep the earlier revision unchanged.
2. IF code attempts to update a stored measurement record value in place, THEN THE ProcessIQ_Backend SHALL reject the operation.
3. WHEN a Manufacturing_Record is withdrawn, THE ProcessIQ_Backend SHALL mark it with a withdrawn status and SHALL NOT delete it.
4. WHEN a User requests a Manufacturing_Record, THE ProcessIQ_Backend SHALL return its current revision and the number of earlier revisions.

### Requirement 6: Data lineage

**User Story:** As a Data Owner, I want every record traced to its origin, so that any calculated result can be traced back to source data.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store a Lineage_Record for every Manufacturing_Record with its Data_Source, Import_Run, uploader, source row number and ingestion time.
2. WHEN a User requests the lineage of a Manufacturing_Record, THE ProcessIQ_Backend SHALL return its Lineage_Record.
3. THE ProcessIQ_Backend SHALL record, for every Import_Run, the source, run time, total rows, accepted rows, rejected rows and an error summary.

### Requirement 7: Data Source Registry

**User Story:** As a Data Owner, I want a registry of data sources with priorities, so that UCT can decide which source wins without a code change.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Data_Source with its Site, Source_Type, name, Priority_Rank, enabled flag, read-only flag, connection status, last sync time and owner.
2. WHEN a Site is created, THE ProcessIQ_Backend SHALL register enabled csv and excel Data_Sources for it.
3. IF a request disables or deletes the last enabled csv or excel Data_Source of a Site, THEN THE ProcessIQ_Backend SHALL reject it.
4. WHEN a Data_Source with a Source_Type other than csv, excel or manual is registered, THE ProcessIQ_Backend SHALL store it with enabled set to false and read-only set to true.
5. IF a request sets read-only to false on any Data_Source, THEN THE ProcessIQ_Backend SHALL reject it.
6. WHEN a User requests to enable a non-file Data_Source or change a Priority_Rank, THE ProcessIQ_Backend SHALL create a pending Approval_Request and SHALL NOT apply the change until that request is approved.
   *Note (ADR-013, spec 06):* until spec 06 delivers the Approval_Request, spec 01 answers such a request with HTTP 409 and error code `approval_required`, applies nothing and appends an AuditLog row for the attempt. Spec 06 replaces that 409 with a pending Approval_Request.
7. WHEN a Data_Source change takes effect, THE ProcessIQ_Backend SHALL append an AuditLog row with the values before and after the change.
8. THE ProcessIQ_Backend SHALL expose the Data_Source endpoints `GET, POST /api/v1/config/data-sources/`, `PATCH /api/v1/config/data-sources/{id}/`, `GET, POST /api/v1/config/data-sources/{id}/mappings/`, `POST /api/v1/config/data-sources/{id}/test-connection/`, `POST /api/v1/config/data-sources/{id}/sync/` and `GET /api/v1/config/data-sources/health/`.

### Requirement 8: Source conflict resolution

**User Story:** As a Data Owner, I want conflicting values resolved by priority, so that each record has one trusted value.

#### Acceptance Criteria

1. WHEN two enabled Data_Sources supply the same Manufacturing_Record, THE ProcessIQ_Backend SHALL keep the value from the Data_Source with the lowest Priority_Rank as the current value.
2. WHEN a conflict is resolved, THE ProcessIQ_Backend SHALL record the competing sources and the winning source in the Lineage_Record.
3. WHEN a Priority_Rank change takes effect, THE ProcessIQ_Backend SHALL apply it to records ingested afterwards and SHALL NOT change earlier conflict decisions.

### Requirement 9: Field mappings

**User Story:** As a Data Owner, I want per-source field mappings, so that each source's columns map to the platform's records.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store, per Data_Source and target record type, a field mapping, transform rules and validation rules.
2. WHEN the Import_Service processes an Import_Run, THE Import_Service SHALL apply the field mapping of its Data_Source before validation.
3. IF a field mapping references a target field that does not exist on the target record type, THEN THE ProcessIQ_Backend SHALL reject the mapping with HTTP 400.

### Requirement 10: Mock connectors and source health

**User Story:** As IT / Security, I want simulated connectors and health status, so that the integration architecture can be tested without UCT systems.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL provide a Mock_Connector for each of the mes, qms, erp, cmms and iot Source_Types.
2. THE Mock_Connector SHALL support the normal, degraded, failure and late-data scenarios.
3. WHEN a User runs a connection test on a Data_Source, THE ProcessIQ_Backend SHALL return success or failure, the failure reason and the latency.
4. WHEN a Mock_Connector runs its failure scenario, THE ProcessIQ_Backend SHALL set the Data_Source connection status to failed and record a health event.
5. WHEN a User opens source health, THE ProcessIQ_Backend SHALL return each Data_Source's status, last sync time and recent health events.
6. THE ProcessIQ_Backend SHALL expose no endpoint and no connector operation that writes data to an external system.

### Requirement 11: Data quality indicators

**User Story:** As a Manufacturing Engineer, I want to see where data is missing or rejected, so that I know how far to trust an analysis.

#### Acceptance Criteria

1. WHEN a User opens the data quality view for a Site, THE ProcessIQ_Frontend SHALL show, per record type, the record count, the rejected row count and the share of rows with missing optional fields over the selected period.
2. WHERE a record type has no data for the selected period, THE ProcessIQ_Frontend SHALL show a missing-data indicator for that record type.
3. THE ProcessIQ_Backend SHALL compute the data quality counts with deterministic database queries.

### Requirement 12: Measure and unit definitions

**User Story:** As a Manufacturing Engineer, I want units and measures defined once, so that analytics and AI agents use the same definitions.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store Unit_Definitions with name, dimension and conversion factor to the dimension's base unit.
2. WHEN a measurement in a non-base unit is stored, THE ProcessIQ_Backend SHALL store the original value and unit unchanged and expose its base-unit value.
3. THE ProcessIQ_Backend SHALL store process metric definitions with workstation, metric name, unit, lower specification limit and upper specification limit.
4. IF a process metric definition has a lower specification limit greater than or equal to its upper specification limit, THEN THE ProcessIQ_Backend SHALL reject it with HTTP 400.

### Requirement 13: Data pages

**User Story:** As a Technician, I want pages to upload data and browse records, so that I can work without calling the API directly.

#### Acceptance Criteria

1. WHEN a User opens the import page under `/production`, THE ProcessIQ_Frontend SHALL show the upload form and the Import_Run history for the selected Site.
2. WHEN an Import_Run finishes, THE ProcessIQ_Frontend SHALL show its accepted and rejected counts and the rejection reasons.
3. WHEN a User opens `/quality`, THE ProcessIQ_Frontend SHALL list defects for the selected Site.
4. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states on every data page in this spec.
5. WHERE a record was loaded from a simulated dataset, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.
