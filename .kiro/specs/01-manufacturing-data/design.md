# Design Document

## Overview

Spec 01 builds the manufacturing data foundation of UCT ProcessIQ under ERD v1.0 (ADR-007). It implements Requirements 1 to 13 of `requirements.md` on top of spec 00. It covers:

- Products, Product_Families and Production_Orders.
- CSV and Excel upload with content checks, malware scanning, background parsing, mapping, row validation and per-row results.
- Six Manufacturing_Record types in one revision-based model: production, defect, inspection, measurement, downtime and capacity input.
- Append-only history (revisions, withdrawal) and Lineage_Records.
- The Data Source Registry, field mappings, conflict resolution by Priority_Rank, mock connectors and source health.
- Data quality counts, Unit_Definitions and process metric definitions.
- Frontend pages for imports, data quality and defects.

No live integration, no write to an external system, no statistics and no agent is built (R-07, R-02). Nonconformance handling is spec 05. Analytics is spec 02.

Key decisions (ADR-013 to ADR-016):

- **Approval dependency (ADR-013).** Enabling a non-file Data_Source or changing a Priority_Rank returns HTTP 409 `approval_required`, applies nothing and appends an AuditLog row. Spec 06 replaces the 409 with a pending Approval_Request.
- **Endpoints (ADR-014).** Nine endpoint lines are added to the contract. Records use one generic pair, `/production/records/{record_type}/{id}/` and `/lineage/`.
- **Dependencies (ADR-015).** `openpyxl`, `django-storages[s3]`, `boto3`, an S3-compatible server and ClamAV behind a scanner interface.
- **Placement and record design (ADR-016).** Data Source code lives in `apps/production` (the `configuration` app is spec 07). Every record table stores one row per revision. No new tables are needed.
- **Reuse of spec 00.** Site scoping (`HasSiteRole`, `filter_to_accessible_sites`), `record_event()`, the idempotency mixin, `TimeStampedModel`, the Controlled_Error_Response handler and the frontend `apiClient`, hooks and common state components are reused unchanged.
- **Upload is asynchronous.** The HTTP request validates, stores and enqueues. Scanning, parsing and validation run in Celery.

## Architecture

```mermaid
flowchart LR
  Browser --> Proxy[Next.js session proxy]
  Proxy -->|multipart upload| Upload[POST /production/imports/]
  Upload --> Check[Size and content check]
  Check --> Store[(import_files bucket)]
  Check --> Run[(imports row: uploaded)]
  Run -->|on_commit| Celery[Celery task process_import_run]
  Celery --> Scan[Scanner interface: ClamdScanner or FakeScanner]
  Scan -->|flagged| Quarantine[(quarantine bucket)]
  Scan -->|clean| Parse[CSV or xlsx parser]
  Parse --> Map[Apply field mapping and transforms]
  Map --> Validate[Row validation]
  Validate -->|invalid| RowErr[(import_row_errors)]
  Validate -->|valid| Ingest[ingest_record: natural key, revision, conflict decision]
  Ingest --> Rec[(record tables, append-only)]
  Ingest --> Lin[(lineage_records)]
  Sync[POST /config/data-sources/id/sync/] --> Connector[Mock_Connector, read only]
  Connector --> Map
```

### Placement (ADR-016)

| Area | Path | Owns |
|---|---|---|
| shared | `backend/config/common/records.py` | `AppendOnlyModel`, `ManufacturingRecord` abstract base, `RecordQuerySet.current()` |
| production | `backend/apps/production/` | `ProductFamily`, `Product`, `ProductionOrder`, `UnitDefinition`, `ProcessMetric`, `ProductionRecord`, `DowntimeRecord`, `CapacityInputRecord`, `ImportRun`, `ImportRowError`, `LineageRecord`, `DataSource`, `DataSourceMapping`, `DataSourceHealthEvent`, and their services, serializers, views and tasks |
| ingestion | `backend/apps/production/ingestion/` | `record_types.py`, `parsers.py`, `mapping.py`, `validation.py`, `ingest.py`, `scanner.py`, `storage.py`, `pipeline.py` |
| connectors | `backend/apps/production/connectors/` | `base.py`, `mock.py`, `registry.py` |
| quality | `backend/apps/quality/` (new app) | `Equipment`, `Defect`, `InspectionRecord`, `MeasurementRecord`, defect views |
| audit | `backend/apps/audit_logs/` | unchanged; `record_event()` is the only audit writer |
| frontend | `frontend/src/app/production/`, `frontend/src/app/quality/`, `frontend/src/features/production/`, `frontend/src/features/quality/` | pages and hooks |

The phase-scope policy already opens `production` (spec 00) and lists `quality` for spec 01. The new `quality` app is added to `INSTALLED_APPS` in the task that creates it.

## Components and Interfaces

### Endpoints

All endpoints are under `/api/v1/`. Every one is in `06-api-contracts.md` (existing lines, the Data Source lines of spec 01 and the section "Added by ADR-014"). Roles are the twelve fixed roles of ADR-007. The role sets below are assumptions for the user to confirm.

| Method | Path | Permission | Requirements |
|---|---|---|---|
| GET, POST | `/production/products/` | IsAuthenticated + `HasOrganizationRole` (POST: Manufacturing Engineer, Data Owner or Administrator at an active Site of the Organization) | 1.1, 1.2 |
| GET, POST | `/production/product-families/` | same as products | 1.1 |
| GET, POST | `/production/orders/` | HasSiteRole (POST: Manufacturing Engineer, Production Supervisor or Administrator; Site resolved from the ProductionLine) | 1.3, 1.4 |
| GET | `/production/imports/` | HasSiteRole (any role; `site_id` filter) | 13.1 |
| POST | `/production/imports/` | HasSiteRole (Manufacturing Engineer, Quality Engineer, Data Owner or Administrator at the Site in the form) | 2.1 to 2.6 |
| GET | `/production/imports/{id}/` | HasSiteRole (any role at the run's Site) | 3.7, 6.3 |
| GET | `/production/records/{record_type}/{id}/` | HasSiteRole (any role at the record's Site) | 5.4 |
| GET | `/production/records/{record_type}/{id}/lineage/` | HasSiteRole (any role at the record's Site) | 6.2 |
| GET | `/production/data-quality/` | HasSiteRole (any role; `site_id` required) | 11.1 to 11.3 |
| GET, POST | `/production/units/` | IsAuthenticated (POST: Data Owner or Administrator at one or more Sites) | 12.1 |
| GET | `/production/metrics/` | HasSiteRole (any role; lists process metric definitions) | 12.3 |
| POST | `/production/metrics/` | HasSiteRole (Manufacturing Engineer, Quality Engineer, Data Owner or Administrator; Site resolved from the Workstation) | 12.3, 12.4 |
| GET | `/quality/defects/` | HasSiteRole (any role) | 4.8 |
| POST | `/quality/defects/` | HasSiteRole (Technician, Manufacturing Engineer, Quality Engineer, Production Supervisor or Administrator) | 4.9 |
| GET, POST | `/config/data-sources/` | HasSiteRole (GET: Data Owner, IT / Security, Administrator or Manufacturing Engineer; POST: Data Owner or Administrator) | 7.1 to 7.4, 7.8 |
| PATCH | `/config/data-sources/{id}/` | HasSiteRole (Data Owner or Administrator) | 7.3, 7.5 to 7.7 |
| GET, POST | `/config/data-sources/{id}/mappings/` | HasSiteRole (GET: as data sources; POST: Data Owner or Administrator) | 9.1, 9.3 |
| POST | `/config/data-sources/{id}/test-connection/` | HasSiteRole (Data Owner, IT / Security or Administrator) | 10.3, 10.4 |
| POST | `/config/data-sources/{id}/sync/` | HasSiteRole (Data Owner, IT / Security or Administrator) | 7.8, 10.2 |
| GET | `/config/data-sources/health/` | HasSiteRole (as data sources GET) | 10.5 |

`POST /quality/inspections/` stays in the contract but is not built here, because no spec 01 requirement needs it; inspection records arrive through imports. No endpoint writes to an external system (Requirement 10.6).

**Standard behavior.** List endpoints use `PageNumberPagination`, django-filter and `OrderingFilter`. Create POSTs accept `Idempotency-Key` through `IdempotentCreateMixin`. For `POST /production/imports/` the multipart body is not read on a replay, the same way spec 00's `get_site_for_create` handles a stored response. Typed serializers and `drf-spectacular` annotations cover every view.

**Organization-scoped permission.** Products and Product_Families belong to an Organization, not a Site. `HasOrganizationRole` (in `apps/production/permissions.py`) lists the Organizations of the caller's Accessible_Sites. A `GET` is filtered to them. A `POST` naming an Organization outside that set, or without a required role at an active Site of it, returns 403 (R-12). Units are global lookups: any authenticated user may read them, and `POST` needs the role at one or more Sites.

### Upload endpoint

`POST /production/imports/` takes multipart fields `file`, `record_type`, `site` and optional `data_source`. Steps, all synchronous and fast:

1. `HasSiteRole` resolves `site` from the form field and checks role and access (403 otherwise). An unknown or malformed value is a 400 for a missing field and a 403 for an inaccessible one, as in spec 00.
2. Validate `record_type` (one of the six). Resolve the Data_Source: the given id, or the Site's enabled `csv` or `excel` source matching the detected format. The source must belong to the Site, be enabled and be a file source (`csv` or `excel`). Otherwise 400.
3. **Size check.** `file.size` greater than `IMPORT_MAX_UPLOAD_BYTES` returns 400 `file_too_large`.
4. **Content check** (`ingestion/parsers.detect_format`): reads the head of the file, never the extension or the declared content type.
   - `.xlsx`: starts with `PK\x03\x04`, opens as a ZIP, contains `[Content_Types].xml` and `xl/workbook.xml`, with the sum of declared uncompressed sizes at most 20 times the limit. An OLE2 header (legacy `.xls`) is rejected.
   - CSV: no NUL bytes, decodes as UTF-8 (BOM allowed) in the first 64 KiB, and has a header row with at least one non-empty column name.
   - Anything else returns 400 `unsupported_file_type`.
5. Compute SHA-256, store the file in the `import_files` storage under `imports/<site_id>/<run_id>/<sha256>`, create the `ImportRun` in status `uploaded`, and enqueue `process_import_run(run_id)` with `transaction.on_commit`. Return 202 with `{id, status}`.

A rejected request (steps 3 and 4) creates no ImportRun and stores nothing (Requirement 2.3). The stored object key and any URL are never serialized (Requirement 2.6). The bucket is private, no endpoint downloads the file, and the application reads it only inside the worker.

### Import pipeline

`process_import_run(run_id)` is a Celery task (`apps/production/tasks.py`).

1. **Scan.** Status `scanning`. `get_scanner().scan(stream)` returns `ScanResult(clean, signature)`. If flagged: copy the object to the quarantine bucket, delete it from `import_files`, set status `rejected` with `scan_signature`, and call `record_event(None, "import.quarantined", ...)` (Requirement 2.5). Nothing is parsed (Requirement 2.4). A `ScannerUnavailable` error retries up to three times with backoff, then sets status `failed` with error summary `scan_unavailable`. A scanner error is never treated as clean.
2. **Access check.** The uploader must still have the role at the Site (`roles_at_site`). Otherwise status `failed`, summary `access_revoked`.
3. **Parse.** Status `processing`. The parser yields `(row_number, dict)` where `row_number` is the 1-based line or sheet row of the source file (the header is row 1). More than `IMPORT_MAX_ROWS` rows sets status `failed`, summary `too_many_rows`, with no records stored. An unreadable file sets `failed`, summary `unreadable_file`.
4. **Mapping.** The latest `DataSourceMapping` for the Data_Source and record type is applied: rename columns, then the transform rules. With no mapping, columns named like the canonical target fields map to themselves. The `mapping_version` is stored on the run (Requirement 9.2).
5. **Validation and ingest, in batches of 500 rows**, each batch in one transaction that also updates `last_processed_row`, `total_rows`, `accepted_rows` and `rejected_rows`. A retry of the task resumes after `last_processed_row`. For each row:
   - Validate (see "Row validation"). On failure, append an `ImportRowError` (up to `IMPORT_MAX_ROW_ERRORS`; the counter still increases beyond that and the summary notes `errors_truncated`).
   - On success, call `ingest_record()`, which applies the revision and conflict rules and appends the Lineage_Record.
6. **Finish.** Status `completed` when no row was rejected, `completed_with_errors` otherwise. `error_summary` holds counts per reason code. Counts satisfy `accepted_rows + rejected_rows = total_rows` (Requirement 3.3, 6.3). A row that loses a conflict (see below) is valid and counts as accepted.

`process_import_run` is idempotent for a finished run and does nothing for it.

### Row validation

`ingestion/validation.py` is a pure function `validate_row(record_type, row, context) -> (cleaned, errors)` with no database writes. `context` carries the Site, its timezone, the uploader's Accessible_Site ids and lookup caches built once per run.

| Check | Reason code | Notes |
|---|---|---|
| Required column absent or value empty | `missing_column`, `missing_value` | column named |
| Type (integer, decimal, enumerated value, timestamp) | `invalid_type`, `invalid_choice` | decimals use `Decimal`, never float |
| Mapping validation rules (`min`, `max`, `allowed_values`, `max_length`, `required`) | `rule_violation` | closed rule set, no code evaluation |
| `site` column present: names an Accessible_Site | `site_not_accessible` | same code for an unknown and an inaccessible Site (no existence leak, Requirement 3.4) |
| `site` column present: names a different accessible Site than the run's | `site_mismatch` | |
| Referenced product, order, line, workstation, metric not found at the Site | `unknown_reference`, `ambiguous_reference` | master data must belong to the run's Site |
| Timestamp without timezone | none, converted | interpreted in the Site timezone with `zoneinfo`, stored in UTC (Requirement 3.5) |
| Timestamp in a DST gap or overlap | `ambiguous_local_time` | rejected, not guessed |
| Unit text has no `UnitDefinition` | `unknown_unit` | Requirement 3.6 |
| Unit dimension differs from the metric's unit dimension | `unit_dimension_mismatch` | |
| Same natural key and identical values from the same source, in this file or already stored | `duplicate` | Requirement 3.1 |
| Downtime end not after start | `invalid_range` | |

Rejected rows record `row_number`, `column` (blank when the failure is not column-specific), `reason_code` and a short `message`. A message never echoes more than 200 characters of the cell value.

### Record types and natural keys

`ingestion/record_types.py` is the single registry of record types: target fields, required and optional fields, reference columns and the natural-key fields. Mappings (Requirement 9.3) validate against it.

| Record type | Table | Required fields | Optional fields | Natural key |
|---|---|---|---|---|
| `production` | `production_records` | `order_number`, `line_name`, `workstation_name`, `good_quantity`, `scrap_quantity`, `timestamp` | none | order, workstation, timestamp |
| `defect` | `defects` | `product_code`, `product_revision`, `line_name`, `workstation_name`, `defect_code`, `severity`, `timestamp` | `description` | product, workstation, defect code, timestamp |
| `inspection` | `inspection_records` | `product_code`, `product_revision`, `inspection_type`, `result`, `timestamp` | `inspector`, `line_name`, `workstation_name` | product, inspection type, timestamp |
| `measurement` | `measurement_records` | `line_name`, `workstation_name`, `metric_name`, `measured_value`, `unit`, `timestamp` | `equipment_code` | metric, equipment, timestamp |
| `downtime` | `downtime_records` | `start`, `end` and one of (`line_name` and `workstation_name`) or `equipment_code` | `reason_category` | workstation or equipment, start |
| `capacity-input` | `capacity_input_records` | `input_type`, `timestamp` | `product_code`, `product_revision`, `line_name`, `workstation_name`, `value`, `unit`, `detail` | input type, product, line, workstation, timestamp |

Reference columns resolve names to rows at the run's Site. `product_revision` may be omitted when the product code has exactly one revision; otherwise the row is rejected as `ambiguous_reference`. `site` is an extra optional column on every type, used only for the Site checks above. Optional fields are the fields counted as "missing optional fields" by the data quality view.

Enumerations: severity `minor`, `major`, `critical`; inspection result `pass`, `fail`; capacity `input_type` one of `product_mix`, `changeover_time`, `yield`, `staffing`, `shift`, `maintenance`. Production, defect and measurement timestamps map to `occurred_at`; downtime `start` maps to `occurred_at` and `end` to `ended_at`.

**Natural key and record key.** `natural_key` is the SHA-256 of the canonical, delimiter-escaped natural-key fields (UTC instants in ISO 8601). `record_key` is `uuid5(RECORD_NAMESPACE, f"{record_type}:{site_id}:{natural_key}")`. Because the key is deterministic, the unique constraint on `(record_key, revision)` serializes two concurrent inserts for the same record: the loser gets `IntegrityError`, re-reads the current revision and applies the revision or conflict rules.

### Revisions and withdrawal (Requirements 5.1 to 5.4, R-15)

Every record table inherits `ManufacturingRecord` (an abstract model in `config/common/records.py`).

- Columns: `site`, `record_key`, `revision` (starts at 1), `status` (`active` or `withdrawn`), `natural_key`, `occurred_at`.
- `AppendOnlyModel.save()` raises when the row already exists. `delete()` raises. `RecordQuerySet.update()` and `delete()` raise. This is the same pattern as `AuditLog`.
- `RecordQuerySet.current()` returns the rows whose `revision` equals the maximum `revision` for their `record_key` (a `Subquery` on the same table). `current_active()` also filters `status = active`. Specs 02 and 03 read through these.
- **Correction.** A new row with `revision + 1` and the new values. The earlier row is untouched.
- **Withdrawal.** `withdraw_record(actor, record_type, record_key, reason)` in `services.py` appends a row with `revision + 1`, the same values and `status = withdrawn`, a Lineage_Record with decision `withdrawal`, and an AuditLog row. No endpoint exposes it (ADR-014).
- **Reading.** `GET /production/records/{record_type}/{id}/` returns the current revision, `earlier_revision_count = revision - 1` and `is_simulated`. A withdrawn record is returned with status `withdrawn`.
- **Measurement values.** In addition to the ORM guard, a PostgreSQL trigger created in a migration raises on `UPDATE` and `DELETE` of `measurement_records` (Requirement 5.2). It is the only raw SQL and lives in a migration. The same trigger pattern for `audit_logs` stays in BL-001.

### Conflict resolution (Requirement 8)

`ingest_record()` runs inside the batch transaction:

1. Compute `natural_key` and `record_key`. Load the current revision and its Lineage_Record.
2. No current revision: append revision 1 (decision `first`).
3. Current revision from the same Data_Source: identical values and `active` status is a `duplicate` rejection. Different values append a new revision (decision `correction`).
4. Current revision from a different Data_Source that is enabled: compare Priority_Rank values at ingest time. The lower value wins.
   - **Incoming wins:** append a new revision (decision `won_conflict`). Its Lineage_Record lists `competing_sources` (each entry has data source id, name, rank, import run id and source row) and `winning_data_source`.
   - **Incoming loses:** append no record revision. Append a Lineage_Record with decision `lost_conflict` that points at the winning revision, with the same competitor list. The earlier current value stays current.
5. Current revision from a disabled Data_Source: the incoming value is a `correction`.

Ranks are read when the row is ingested and are copied into `competing_sources`, so a later rank change never alters a stored decision (Requirement 8.3). Ranks are unique per Site, so a tie cannot occur between different sources. A winning revision is never reordered by arrival order: for any set of sources and any arrival order, the current value comes from the lowest rank among the sources that supplied it (confluence, Property 19).

### Lineage (Requirement 6)

`LineageRecord` has `site`, `record_type`, `record_key`, `record_id` (the revision row; a plain UUID, not a foreign key, because six tables share it), `data_source`, `import_run` (null for manual defects and withdrawals), `uploader` (null for connector syncs), `source_row_number` (null for manual and withdrawal), `ingested_at`, `decision`, `competing_sources` (JSON) and `winning_data_source`. A partial unique constraint allows exactly one non-`lost_conflict` Lineage_Record per `(record_type, record_id)`. `GET .../lineage/` returns the Lineage_Record of the current revision and the `lost_conflict` records pointing at the same `record_key`.

### Data Source Registry (Requirement 7)

- **Registration on Site creation.** A `post_save` receiver on `Site` (`created=True`) calls `register_default_sources(site)`: enabled `csv` (rank 10), `excel` (rank 20) and `manual` (rank 30) Data_Sources, each read-only, with one AuditLog row. A data migration registers them for existing Sites. Both paths are idempotent through `get_or_create` on `(site, source_type, name)`.
- **Create.** `POST /config/data-sources/` stores `read_only = true` always. A `source_type` other than csv, excel or manual is stored with `enabled = false`. A request body with `read_only = false` returns 400. A rank already used at the Site returns 400.
- **Patch.** Allowed fields: `name`, `owner`, `enabled`, `read_only`, `priority_rank`.
  - `read_only = false`: 400 (Requirement 7.5).
  - `enabled = false` on the last enabled `csv` or `excel` source of the Site: 409 `last_file_source` (Requirement 7.3). `delete_data_source()` exists as a service for the same rule and is not exposed.
  - `enabled = true` on a non-file source, or any `priority_rank` change: 409 `approval_required` (ADR-013), nothing applied, AuditLog row `data_source.change_blocked` with the requested values.
  - Any other effective change appends `data_source.updated` with `{"before": {...}, "after": {...}}` in the same transaction (Requirement 7.7).
- `connection_status` and `last_sync_at` are set only by the test and sync services. They are operational state, not history; history is in `data_source_health_events`.

### Field mappings (Requirement 9)

`POST /config/data-sources/{id}/mappings/` appends a `DataSourceMapping` with the next `version` for the pair (Data_Source, record type). Mappings are never edited. The body is:

```json
{
  "record_type": "defect",
  "field_mapping": {"Defect Code": "defect_code", "When": "timestamp"},
  "transform_rules": {"timestamp": {"date_format": "%d/%m/%Y %H:%M"}, "severity": {"lower": true}},
  "validation_rules": {"defect_code": {"max_length": 20}, "severity": {"allowed_values": ["minor", "major", "critical"]}}
}
```

- Target names must exist on the record type's registry, otherwise 400 with the unknown names in `details` (Requirement 9.3). Target names are unique within one mapping.
- Closed transform set: `trim`, `upper`, `lower`, `date_format` (a `strptime` format), `decimal_comma`, `default`. Closed validation set: `required`, `min`, `max`, `allowed_values`, `max_length`. Unknown keys return 400. No code is evaluated.
- Transforms run first, then validation rules, then the registry's own type checks.

### Connectors and health (Requirement 10)

`connectors/base.py` defines `Connector` with two read-only methods, `test_connection() -> ConnectionResult` and `fetch(site, since) -> Iterator[RawRow]`. It has no method that sends data anywhere. `connectors/mock.py` implements `MockConnector(source_type, scenario, seed)`, registered for `mes`, `qms`, `erp`, `cmms` and `iot` in `connectors/registry.py`. Each mock reads only the Site's own master data and generates canonical-field rows in memory.

| Source_Type | Record types produced |
|---|---|
| `mes` | production, downtime |
| `qms` | defect, inspection |
| `erp` | capacity-input (`product_mix`) |
| `cmms` | downtime, capacity-input (`maintenance`) |
| `iot` | measurement |

| Scenario | Connection test | Sync output |
|---|---|---|
| `normal` | success, latency 40 ms | all rows, timestamps current |
| `degraded` | success, latency 2500 ms, health event `degraded`, status `degraded` | every third row omits its optional fields |
| `failure` | failure with reason `simulated_failure`, status `failed`, health event `connection_failed` | raises `ConnectorFailure`; the Import_Run is `failed` |
| `late-data` | success, health event `late_data` | rows whose timestamps lag by 36 hours |

Latency is a simulated number returned by the scenario, not a sleep. Generation uses `random.Random(seed)` with `seed = sha256(data_source_id + scenario + since)`, so the same inputs give the same rows (R-14). The scenario is a column on the Data_Source (`mock_scenario`, default `normal`) and is only valid on non-file types.

- **Test connection.** Runs the connector, updates `connection_status` (not `last_sync_at`, which only a sync sets) and appends a health event for every result. File sources return success with latency 0 and no health event. Response: `{success, failure_reason, latency_ms}`.
- **Sync.** Only for a non-file source that is enabled. A disabled source returns 409 `source_disabled`; a file source returns 400 `sync_not_supported`. A sync creates an `ImportRun` (no file) and runs the same pipeline from step 3, as a Celery task. Because ADR-013 blocks enabling, the API path is reachable only after spec 06; service-level tests enable sources directly.
- **Health.** `GET /config/data-sources/health/` returns, per Data_Source at the caller's Accessible_Sites (or one `site_id`), `connection_status`, `last_sync_at` and the 10 most recent health events.
- **No external write (Requirement 10.6).** `Connector` has no write methods. A test checks the public attributes of every registered connector and that no module under `connectors/` imports `socket`, `http`, `urllib`, `requests`, `httpx` or `smtplib`.
- **Simulated label.** A record whose Lineage_Record Data_Source has a non-file `source_type` is returned with `is_simulated = true`. Spec 01 has no live connector, so all of them are simulated (R-08, Requirement 13.5).

### Data quality (Requirement 11)

`GET /production/data-quality/?site_id=&from=&to=` (dates, default the last 30 days, maximum 366 days) returns one entry per record type:

```json
{
  "site_id": "…", "from": "2026-12-01", "to": "2026-12-24",
  "record_types": [
    {"record_type": "defect", "record_count": 120, "rejected_row_count": 7,
     "rows_with_missing_optional": 18, "missing_optional_share": "0.1500", "no_data": false}
  ]
}
```

- `record_count`: current, active revisions at the Site with `occurred_at` in the period.
- `rejected_row_count`: the sum of `rejected_rows` of Import_Runs at the Site for that record type, created in the period.
- `rows_with_missing_optional`: current, active revisions with at least one optional field null or empty (a `Count` with a `Q` filter built from the registry's optional fields).
- `missing_optional_share`: `rows_with_missing_optional / record_count` as a four-digit decimal string computed by integer division in `Decimal`, or `null` when `record_count` is 0. `no_data` is true exactly when `record_count` is 0 (Requirement 11.2).
- **R-02 boundary (ADR-016).** These are counts from database queries (Requirement 11.3) and one ratio of two stored integers. They are not statistics. The frontend shows the returned values and computes nothing. They are not placed in `apps/analytics_engine`, which is a spec 02 area. Same inputs always give the same output.

### Units and metric definitions (Requirement 12)

- `UnitDefinition`: `name` (the code rows use, unique), `dimension`, `conversion_factor` (`Decimal`, greater than 0, factor to the dimension's base unit; the base unit has factor 1). It is append-only; a wrong unit is replaced by a new name, because a change would alter the base value of stored measurements.
- `base_value(measured_value, unit)` in `services.py` returns `measured_value * conversion_factor` as an exact `Decimal` (no float). `MeasurementRecord` stores the original `measured_value` and `unit` and the API exposes `base_value` and `base_unit`. Offset conversions (for example temperature scales) are out of scope because Requirement 12.1 defines a factor only.
- `ProcessMetric` (table `process_metrics`): `workstation`, `name`, `unit`, `lower_spec_limit`, `upper_spec_limit`. The serializer and `clean()` reject `lower_spec_limit >= upper_spec_limit` with 400 (Requirement 12.4). Both limits are required.

### Defects (Requirements 4.8, 4.9)

`GET /quality/defects/` filters through `filter_to_accessible_sites`, supports `site_id`, `product`, `workstation`, `severity` and date filters, and returns `is_simulated`. `POST /quality/defects/` calls `create_defect_manual(actor, ...)`, which validates the Workstation's Site (from the body's `workstation`), then runs `ingest_record()` with the Site's `manual` Data_Source, `uploader` = the caller and no Import_Run. The Source_Type `manual` is therefore stored in lineage (Requirement 4.9).

### Audit events (Requirement 7.7 and 2.5)

`record_event()` actions added: `data_source.created`, `data_source.updated`, `data_source.change_blocked`, `import.quarantined`, `record.withdrawn`, `product.created`, `production_order.created`, `unit_definition.created`, `process_metric.created`. Each runs in the same transaction as the change.

### Frontend

| Path | Purpose |
|---|---|
| `frontend/src/app/production/imports/` | `/production/imports`: upload form and Import_Run history for the selected Site, with detail panel (Requirements 13.1, 13.2) |
| `frontend/src/app/production/data-quality/` | `/production/data-quality`: table per record type with period selector and missing-data indicator (Requirements 11.1, 11.2) |
| `frontend/src/app/quality/` | `/quality`: defect list for the selected Site (Requirement 13.3) |
| `frontend/src/features/production/` | import and data quality hooks, `ImportsView`, `ImportRunDetail`, `UploadForm`, `DataQualityView`, `ProductionSubNav` |
| `frontend/src/features/quality/` | `useDefects`, `DefectsView`, types |
| `frontend/src/components/navigation/MainNavigation.tsx` | adds the `/quality` entry |
| `frontend/src/services/apiClient.ts`, `frontend/src/services/proxy.ts` | multipart support (below) |

- **Routes (ADR-016).** No top-level route is added. `/production/imports` and `/production/data-quality` follow the `/admin/configuration` precedent. `ProductionSubNav` is a row of native links on `/production` pages (Lines, Imports, Data quality) so users can reach the pages.
- **Upload.** React Hook Form with Zod: a file input, a record type select and the selected Site. It posts `FormData` through `apiClient.postForm` with a fresh `Idempotency-Key`. The proxy currently reads the body as text, which corrupts binary files. The proxy change forwards the body as an `ArrayBuffer` with the original `Content-Type` including the multipart boundary. A backend 400 shows its message in the form.
- **Run status.** `useImportRun(id)` polls `GET /production/imports/{id}/` every 2 seconds while the status is `uploaded`, `scanning` or `processing`, and stops at a final status. The detail shows accepted and rejected counts, the status and the rejection list (row, column, reason), paged through the `rejections_page` query parameter of the detail endpoint.
- **Timestamps** use `formatInSiteTimezone` with the selected Site's timezone. Counts and shares come from the API; the frontend computes nothing (frontend rules).
- **States.** Each page maps query states to the shared `LoadingState`, `EmptyState` and `ErrorState`. A 403 shows "You are not authorized for this site."
- **Illustrative data.** Defect rows with `is_simulated` show `IllustrativeDataBadge` next to the row (Requirement 13.5).
- **Accessibility.** Native form controls and tables with captions. The existing axe test is extended to the new pages.

## Data Models

All models inherit `TimeStampedModel` (UUID `id`, `created_at`, `updated_at`). Foreign keys use `on_delete=PROTECT`. All tables are already in `05-data-model.md`, so no list update and no new table is needed (R-06); `data_source_schedules` stays unbuilt. Models marked "append-only" inherit `AppendOnlyModel`.

| Table | Columns (beyond id and timestamps) | Constraints and notes |
|---|---|---|
| `product_families` | organization, name | unique (organization, name) |
| `products` | organization, family (null), code, name, revision, status | unique (organization, code, revision) |
| `production_orders` | site, product, production_line, order_number, quantity | quantity at least 1 (check); unique (site, order_number); `clean()`: line.site equals site |
| `unit_definitions` | name, dimension, conversion_factor | append-only; unique name; factor greater than 0 |
| `process_metrics` | workstation, name, unit, lower_spec_limit, upper_spec_limit | unique (workstation, name); lower less than upper (check and `clean()`) |
| `equipment` (quality) | site, workstation (null), code, name | unique (site, code) |
| `production_records` | record base, order, workstation, good_quantity, scrap_quantity | append-only; both quantities at least 0 |
| `defects` (quality) | record base, product, workstation, defect_code, severity, description | append-only |
| `inspection_records` (quality) | record base, product, workstation (null), inspection_type, result, inspector | append-only |
| `measurement_records` (quality) | record base, metric, measured_value, unit, equipment (null) | append-only; DB trigger blocks UPDATE and DELETE; unit dimension equals metric unit dimension |
| `downtime_records` | record base, workstation (null), equipment (null), ended_at, reason_category | append-only; exactly one of workstation or equipment; ended_at after occurred_at |
| `capacity_input_records` | record base, input_type, product (null), production_line (null), workstation (null), value (null), unit (null), detail (JSON) | append-only |
| `imports` | site, data_source, record_type, kind (`file` or `sync`), status, uploaded_by (null), file_name, file_size, file_sha256, storage_key, mapping_version (null), scan_signature, total_rows, accepted_rows, rejected_rows, last_processed_row, error_summary (JSON), started_at, finished_at | operational state; `storage_key` is never serialized |
| `import_row_errors` | import_run, row_number, column, reason_code, message | append-only; unique (import_run, row_number, column) |
| `lineage_records` | site, record_type, record_key, record_id, data_source, import_run (null), uploader (null), source_row_number (null), ingested_at, decision, competing_sources (JSON), winning_data_source (null) | append-only; partial unique (record_type, record_id) where decision is not `lost_conflict` |
| `data_sources` | site, source_type, name, priority_rank, enabled, read_only, connection_status, last_sync_at (null), owner (null), mock_scenario (null) | unique (site, name); unique (site, priority_rank); `read_only` check true; non-file types: `enabled` false at creation |
| `data_source_mappings` | data_source, record_type, version, field_mapping, transform_rules, validation_rules, created_by | append-only; unique (data_source, record_type, version) |
| `data_source_health_events` | data_source, event_type, detail (JSON) | append-only |

**Record base columns** (abstract `ManufacturingRecord`): `site`, `record_key`, `revision` (at least 1), `status`, `natural_key`, `occurred_at`. Constraints: unique (`record_key`, `revision`); index on (`site`, `occurred_at`); index on (`site`, `natural_key`). `clean()` checks that `site` equals the Site reached through the workstation, order line or metric (Requirement 4.7). `record_id` in a Lineage_Record is the primary key of a revision row.

**Choice values.** `status`: `active`, `withdrawn`. `decision`: `first`, `correction`, `won_conflict`, `lost_conflict`, `withdrawal`. Import `status`: `uploaded`, `scanning`, `processing`, `completed`, `completed_with_errors`, `rejected`, `failed`. `connection_status`: `unknown`, `connected`, `degraded`, `failed`. `mock_scenario`: `normal`, `degraded`, `failure`, `late-data`. Health `event_type`: `connection_ok`, `connection_failed`, `degraded`, `late_data`, `sync_completed`, `sync_failed`.

**Default ranks and settings.** Default Data_Sources per Site: csv 10, excel 20, manual 30. Environment variables (all listed in `.env.example`): `IMPORT_MAX_UPLOAD_BYTES` (8388608), `IMPORT_MAX_ROWS` (100000), `IMPORT_MAX_ROW_ERRORS` (5000), `IMPORT_SCANNER_CLASS`, `CLAMD_HOST`, `CLAMD_PORT`, `CLAMD_TIMEOUT_SECONDS`, `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_BUCKET_NAME`, `S3_QUARANTINE_BUCKET_NAME`, `S3_REGION_NAME`. Settings refuse to load without the S3 variables when `PROCESSIQ_ENVIRONMENT` is `staging` or `production`.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system. Properties connect human-readable specifications to machine-verifiable correctness guarantees.*

Backend properties run with Hypothesis against generated organizations, sites, users, role assignments, files and record histories, with at least 100 examples each. Uploads in properties use the fake scanner and in-memory storage. Frontend properties run with fast-check.

### Property 1: Product codes are unique per Organization

*For any* sequence of Product create requests across any Organizations, a request is accepted exactly when its (product code, revision) pair is not yet stored in that Organization, a rejected request returns HTTP 400 and leaves the stored Products unchanged, and every accepted Product reads back with the submitted code, name, revision and Product_Family.

**Validates: Requirements 1.1, 1.2**

### Property 2: Production_Order creation requires valid references

*For any* Production_Order request with generated product reference, production line (at an accessible or inaccessible Site) and quantity (including zero and negative values), the order is created exactly when the Product exists, the ProductionLine is at an Accessible_Site and the quantity is positive.

**Validates: Requirements 1.3**

### Property 3: Cross-site access is forbidden, not empty

*For any* user and any Site that is not one of the user's Accessible_Sites, every spec 01 request that targets that Site (upload, import detail, record detail, lineage, defect create, data source and mapping requests, data quality, health) returns HTTP 403 with a Controlled_Error_Response and creates no record, Import_Run or object in storage.

**Validates: Requirements 2.1, 3.7, 4.9, 5.4, 6.2, 7.8, 10.5, 11.1**

### Property 4: List results stay inside the caller's scope

*For any* data set and user, every Production_Order, defect and Import_Run returned by the list endpoints belongs to one of the user's Accessible_Sites, and the result equals the set of such rows that match the filters.

**Validates: Requirements 1.4, 4.8, 13.1**

### Property 5: Upload acceptance depends only on content and size

*For any* byte sequence, filename and declared content type, an upload is accepted exactly when the content is a valid CSV or `.xlsx` file and its size is at most the configured maximum. A rejected upload returns HTTP 400, creates no Import_Run and stores no object. An accepted upload returns an id and a non-final status.

**Validates: Requirements 2.1, 2.3**

### Property 6: A flagged file produces no records

*For any* otherwise valid file that the scanner flags, processing marks the Import_Run `rejected`, moves the object to the quarantine bucket, appends one AuditLog row and stores no Manufacturing_Record, error row or lineage row. *For any* file, the parser is not called before the scan result exists.

**Validates: Requirements 2.4, 2.5**

### Property 7: Row validation partitions the file

*For any* generated file of valid and invalid rows, `accepted_rows + rejected_rows = total_rows`, the stored records are exactly the valid, non-duplicate rows, and every rejected row has an `ImportRowError` with its source row number, a reason code and, for column-specific failures, the column. The run's error summary counts each reason code.

**Validates: Requirements 3.1, 3.2, 3.3, 6.3**

### Property 8: Rows naming inaccessible Sites are rejected

*For any* file whose rows name accessible, inaccessible or unknown Sites, a row is accepted only when its Site equals the run's Site, rows naming an inaccessible or unknown Site are rejected with the same reason code, and no record is stored for them.

**Validates: Requirements 3.1, 3.4**

### Property 9: Local timestamps normalize to UTC

*For any* local date-time without a timezone and any Site timezone, the stored instant equals that local time converted from the Site's timezone to UTC when the local time is unambiguous, and the row is rejected when the local time falls in a DST gap or overlap. *For any* timestamp with an offset, the stored instant is the same instant.

**Validates: Requirements 3.5**

### Property 10: Units must be defined and consistent

*For any* measurement row with a unit name, the row is accepted exactly when a Unit_Definition with that name exists and its dimension equals the dimension of the metric's unit.

**Validates: Requirements 3.1, 3.6**

### Property 11: Original measurements are kept and base values are exact

*For any* decimal measured value and any positive conversion factor, the stored `measured_value` and `unit` equal the submitted ones, and the exposed `base_value` equals `measured_value × conversion_factor` computed in decimal arithmetic.

**Validates: Requirements 12.1, 12.2**

### Property 12: Every record has one Site that matches its path

*For any* stored Manufacturing_Record of any type, its `site` equals the Site reached through its workstation, order line or metric, and a record whose `site` differs is rejected by model validation.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7**

### Property 13: Revisions are append-only

*For any* sequence of corrections and withdrawals on a Manufacturing_Record, the earlier revision rows stay byte-identical, revisions are the contiguous numbers 1 to n, no row is deleted, the current revision is the one with the highest number, and the record endpoint returns the current revision with `earlier_revision_count = n − 1`. A withdrawn record shows status `withdrawn`.

**Validates: Requirements 5.1, 5.3, 5.4**

### Property 14: Measurement values cannot be updated in place

*For any* stored measurement record and any attempted `save()` on the stored instance, queryset `update()` or `delete()`, and the raw database `UPDATE` or `DELETE` statement, the operation raises an error and the row stays unchanged.

**Validates: Requirements 5.2**

### Property 15: Every record revision has complete lineage

*For any* import of generated rows, every stored revision has exactly one non-`lost_conflict` Lineage_Record naming its Data_Source, Import_Run, uploader, source row number and ingestion time, and the lineage endpoint returns that Lineage_Record.

**Validates: Requirements 6.1, 6.2**

### Property 16: Registry invariants hold under any operation sequence

*For any* sequence of Site creations and Data_Source create and patch operations, each Site keeps at least one enabled `csv` or `excel` Data_Source and each new Site gets exactly one enabled csv, excel and manual source (a repeated registration adds none). Every Data_Source of a type other than csv, excel or manual is created with `enabled = false`. Every Data_Source has `read_only = true`, and any request that sets it to false is rejected with state unchanged.

**Validates: Requirements 7.2, 7.3, 7.4, 7.5**

### Property 17: Gated Data_Source changes are blocked and recorded

*For any* request that enables a non-file Data_Source or changes a Priority_Rank, the response is HTTP 409 with code `approval_required`, the Data_Source is unchanged and exactly one AuditLog row records the attempt with the requested values.

**Validates: Requirements 7.6**

### Property 18: Effective Data_Source changes are audited with before and after

*For any* allowed Data_Source change, exactly one AuditLog row is appended whose `before` and `after` values equal the stored state before and after the change.

**Validates: Requirements 7.7**

### Property 19: Conflict resolution follows Priority_Rank in any order

*For any* set of enabled Data_Sources with distinct ranks that supply the same record in any arrival order, the current revision carries the value of the source with the lowest rank, and the Lineage_Records list every competing source and the winning source.

**Validates: Requirements 8.1, 8.2**

### Property 20: Rank changes are not retroactive

*For any* sequence of records ingested, followed by a Priority_Rank change made through the service layer and more ingestion, the stored lineage decisions and competing-source entries of earlier records are unchanged, and later records use the new ranks.

**Validates: Requirements 8.3**

### Property 21: Mappings round trip and reference real fields

*For any* mapping body, `POST` accepts it exactly when every target field exists on the record type, and a stored mapping read back through `GET` equals the submitted field mapping, transform rules and validation rules. Unknown targets return HTTP 400 and store nothing.

**Validates: Requirements 9.1, 9.3**

### Property 22: The mapping is applied before validation

*For any* file and any renaming of its columns with a matching field mapping, importing the renamed file yields the same stored records and the same rejection reasons as importing the original file.

**Validates: Requirements 9.2**

### Property 23: Mock scenarios are deterministic and behave as specified

*For any* Mock_Connector type, scenario and seed, two fetches return identical rows. A failure scenario sets the Data_Source `connection_status` to `failed` and appends a health event, a degraded scenario sets `degraded`, and a late-data scenario returns rows older than the lag threshold. No registered connector exposes a write operation.

**Validates: Requirements 10.2, 10.4, 10.6**

### Property 24: Data quality counts equal independent counts

*For any* set of records and Import_Runs and any period, the endpoint's `record_count`, `rejected_row_count` and `rows_with_missing_optional` equal counts computed by filtering the same data in plain Python, `no_data` is true exactly when `record_count` is 0, and two identical requests return identical bodies.

**Validates: Requirements 11.1, 11.2, 11.3**

### Property 25: Specification limits must be ordered

*For any* pair of lower and upper specification limits, a process metric definition is accepted exactly when the lower limit is less than the upper limit; otherwise the response is HTTP 400 and nothing is stored.

**Validates: Requirements 12.3, 12.4**

### Property 26: Upload creates are idempotent

*For any* upload and any number N of repeats with the same `Idempotency-Key` from the same user, with any bodies, exactly one Import_Run and one stored object are created and every response equals the first.

**Validates: Requirements 2.1**

### Property 27: Simulated records are always labeled

*For any* list of defect records, the rendered list shows the "Illustrative data" label next to a row exactly when that row has `is_simulated` true.

**Validates: Requirements 13.5**

## Error Handling

All errors use the Controlled_Error_Response of spec 00 (`{"error": {"code", "message", "details"}}`).

| Situation | Status | `error.code` |
|---|---|---|
| Validation failure (shape, duplicate product, quantity not positive, limits not ordered, unknown mapping target, `read_only` false, rank in use, missing form field) | 400 | `validation_error`, field messages in `details` |
| Upload larger than `IMPORT_MAX_UPLOAD_BYTES` | 400 | `file_too_large` |
| Upload that is not CSV or `.xlsx` by content | 400 | `unsupported_file_type` |
| Sync on a file source | 400 | `sync_not_supported` |
| Site not accessible, or role missing | 403 | `permission_denied` |
| Unknown id at an accessible Site | 404 | `not_found` |
| Disable or delete the last enabled csv or excel source | 409 | `last_file_source` |
| Enable a non-file source or change a Priority_Rank (ADR-013) | 409 | `approval_required` |
| Sync on a disabled source | 409 | `source_disabled` |
| Repeat with an `Idempotency-Key` still in progress | 409 | `idempotency_in_progress` |
| Throttle exceeded | 429 | `throttled` |
| Unhandled error | 500 | `server_error` |

Worker outcomes are stored on the Import_Run, not returned as HTTP errors.

| Worker situation | Run status | `error_summary` key |
|---|---|---|
| Scanner flags the file | `rejected` | `malware_detected` |
| Scanner unreachable after retries | `failed` | `scan_unavailable` |
| Uploader lost access to the Site | `failed` | `access_revoked` |
| File cannot be parsed | `failed` | `unreadable_file` |
| More rows than `IMPORT_MAX_ROWS` | `failed` | `too_many_rows` |
| Connector failure scenario | `failed` | `connector_failure` |
| Some rows rejected | `completed_with_errors` | counts per reason code |

On the frontend, each data page maps query states to the shared loading, empty and error components. A 403 shows "You are not authorized for this site." A failed upload request shows the backend message in the form without clearing the chosen file. A final run status of `rejected` or `failed` shows its reason text in the run detail.

## Testing Strategy

- **Backend unit and API tests:** pytest and pytest-django with plain factory functions in each app's `tests/factories.py` (no factory_boy, as in spec 00). Example tests cover each example-classified criterion.
- **Backend property tests:** Hypothesis, at least 100 examples each, tagged `# Feature: 01-manufacturing-data, Property N: <title>`. They cover Properties 1 to 26. Generators build CSV files with the standard `csv` module and `.xlsx` files with `openpyxl` in memory.
- **No new test dependency.** `settings_test.py` points `STORAGES["import_files"]` and the quarantine storage at Django's `InMemoryStorage`, so no S3 server or mocking package is needed. `IMPORT_SCANNER_CLASS` points at `FakeScanner` (in `ingestion/testing.py`), which flags content containing the EICAR test string and can be set to raise `ScannerUnavailable`.
- **ClamAV client test.** `ClamdScanner` is tested against an in-process TCP server (standard library `socketserver` in a thread) that speaks the clamd `INSTREAM` framing and replies `stream: OK`, `stream: Eicar-Test-Signature FOUND` or an error. This verifies the chunk length prefix, the zero-length terminator and reply parsing without ClamAV.
- **Celery.** Tests call `process_import_run(run_id)` directly and patch `.delay` to assert enqueueing after commit. Resume after a mid-run failure is tested by raising inside a batch.
- **Append-only tests.** ORM guards are tested per record table. The database trigger is tested with one raw `UPDATE` and one raw `DELETE` through a cursor in a transaction test.
- **Introspection tests.** The URL walk from spec 00 is extended: every new route is under `/api/v1/`, appears in `06-api-contracts.md`, has `IsAuthenticated` and, when Site-owned, `HasSiteRole` or `HasOrganizationRole`. A test lists the registered connector classes and fails on any public method whose name starts with a write verb.
- **Frontend tests:** Vitest and React Testing Library for loading, empty, error, upload, polling and label behavior. fast-check runs Property 27. `vitest-axe` extends the shell accessibility test to `/production/imports`, `/production/data-quality` and `/quality`.
- **CI.** The backend job runs the same commands with the fake scanner and in-memory storage; no ClamAV or S3 service starts there (ADR-015). The dependency-pins check covers the new requirements. An optional manual check starts the Compose `storage` and `clamav` services and uploads the EICAR test file.
- **Smoke and integration:** the Compose services start and the bucket-creation command succeeds (manual, task 1.2). The compatibility of `django-storages` with the pinned Django version is checked in task 1.1.
- **Verification gate:** the commands in `03-verification.md`. This spec adds no function to `apps/analytics_engine`, so the analytics acceptance tests do not apply (ADR-016).

Named example tests include: `test_product_create`, `test_order_list_scoped`, `test_upload_returns_202_and_enqueues`, `test_upload_rejects_exe_renamed_csv`, `test_upload_rejects_xls_legacy`, `test_quarantine_moves_object`, `test_import_detail_shape`, `test_one_example_per_record_type`, `test_downtime_end_before_start_rejected`, `test_defect_post_stores_manual_source`, `test_lineage_endpoint_returns_record`, `test_data_source_fields`, `test_connectors_registered_for_five_types`, `test_connection_test_per_scenario`, `test_health_endpoint_shape`, `test_no_connector_write_methods`, `test_unit_definition_fields`, `test_process_metric_fields`, `test_no_storage_key_in_serializers`, `test_import_page_states`, `test_quality_page_states`, `test_data_quality_page_missing_indicator`.

## Decisions to Record

| ADR | Decision | Status |
|---|---|---|
| ADR-013 | `approval_required` 409 until spec 06 | accepted |
| ADR-014 | Endpoints added for spec 01 | accepted |
| ADR-015 | openpyxl, django-storages[s3], boto3, S3-compatible server, ClamAV behind a scanner interface | accepted; the object storage server image needs user confirmation (MinIO image withdrawn) |
| ADR-016 | Placement in `apps/production` and `apps/quality`, revision model, manual source, unique ranks, R-02 boundary, sub-routes, parsing limits | proposed |

Exact pins are written to `requirements/base.txt` and `docker-compose.yml` by tasks 1.1 and 1.2, and the dependency-pins hook rejects loose entries.

## Out of Scope

Live MES, QMS, ERP, CMMS or IoT connections and any write to an external system (Phase 4); event-driven ingestion; scheduling of syncs (`data_source_schedules`); approval creation (spec 06); nonconformance and corrective-action handling (spec 05); statistics, KPIs and charts (spec 02); an endpoint to withdraw or correct a record by hand; file download; equipment management endpoints; and `POST /quality/inspections/`.
