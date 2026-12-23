# Implementation Plan

## Overview

This plan builds spec 01 (manufacturing data) from `design.md` under ERD v1.0 (ADR-007). It builds backend first: dependencies and environment, catalog data, units, the record framework and record models, the Data Source Registry, the ingestion core, the upload pipeline, record endpoints, connectors, data quality, then the frontend pages and traceability. Each task names the files it may touch (R-20) and is sized for one pull request.

## Tasks

- [x] 1. Dependencies and environment
- [x] 1.1 Add the Python dependencies and verify them
  - Add exact pins to `backend/requirements/base.txt`: `openpyxl==3.1.5`, `django-storages[s3]==1.14.6`, `boto3==1.45.7` (ADR-015); pin `botocore` and `s3transfer` to the versions pip resolves if the dependency-pins check requires it
  - Install into `backend/.venv`, then run `python manage.py check` and `python -c "import storages.backends.s3, openpyxl"`
  - `django-storages` 1.14.6 lists Django up to 5.1 and the project runs Django 6.1.4: if the import or the check fails, stop and ask the user (R-17)
  - Files: `backend/requirements/base.txt`
  - _Requirements: 2.3, 2.6_

- [x] 1.2 Add object storage and ClamAV to the Compose stack and settings
  - Before starting: confirm the S3-compatible server image with the user (the `minio/minio` image was withdrawn from Docker Hub; ADR-015 proposes `pgsty/silo:RELEASE.2026-12-16T00-00-00Z`)
  - `docker-compose.yml`: `storage` service (S3-compatible, health check, data volume) and `clamav` service (`clamav/clamav:1.5.5-debian`, health check, signature volume); backend and celery-worker depend on them
  - `.env.example`: `S3_ENDPOINT_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_BUCKET_NAME`, `S3_QUARANTINE_BUCKET_NAME`, `S3_REGION_NAME`, `CLAMD_HOST`, `CLAMD_PORT`, `CLAMD_TIMEOUT_SECONDS`, `IMPORT_SCANNER_CLASS`, `IMPORT_MAX_UPLOAD_BYTES`, `IMPORT_MAX_ROWS`, `IMPORT_MAX_ROW_ERRORS`, with placeholders only (R-16)
  - `backend/config/settings.py`: `STORAGES["import_files"]` and `STORAGES["import_quarantine"]` using `storages.backends.s3.S3Storage` with private ACLs and no querystring auth; import limits; `IMPORT_SCANNER_CLASS`; raise `ImproperlyConfigured` for missing S3 variables when `PROCESSIQ_ENVIRONMENT` is staging or production
  - `backend/config/settings_test.py`: both storages use `django.core.files.storage.InMemoryStorage`; `IMPORT_SCANNER_CLASS` points at the fake scanner
  - Management command `ensure_import_buckets` (creates the two buckets if missing); the backend `command` in Compose runs it before `migrate`
  - Files: `docker-compose.yml`, `.env.example`, `backend/config/settings.py`, `backend/config/settings_test.py`, `backend/apps/production/management/**`
  - _Requirements: 2.4, 2.6_

- [x] 1.3 Implement the scanner interface, ClamdScanner, FakeScanner and storage helpers
  - `apps/production/ingestion/scanner.py`: `ScanResult`, `ScannerUnavailable`, the `Scanner` protocol and `get_scanner()` from `IMPORT_SCANNER_CLASS`; `ClamdScanner` over clamd TCP `INSTREAM` (length-prefixed chunks, zero-length terminator, reply parsing, timeout); any socket or protocol error raises `ScannerUnavailable`, never a clean result
  - `apps/production/ingestion/testing.py`: `FakeScanner` that flags content containing the EICAR test string and can be set to raise `ScannerUnavailable`
  - `apps/production/ingestion/storage.py`: `store_upload`, `open_upload`, `quarantine_upload` (copy to the quarantine storage, then delete from `import_files`); object keys `imports/<site_id>/<run_id>/<sha256>`
  - Tests: `ClamdScanner` against an in-process TCP server speaking the clamd reply format (clean, FOUND, error, timeout, connection refused); `FakeScanner`; storage round trip on `InMemoryStorage`
  - Files: `backend/apps/production/ingestion/**`, `backend/apps/production/tests/**`
  - _Requirements: 2.4, 2.5, 2.6_

- [x] 2. Checkpoint - Ensure all tests pass
  - Run `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python -m pytest -q`; ask the user if anything is unclear before continuing

- [ ] 3. Products, Product_Families and Production_Orders
- [x] 3.1 Create the catalog models and services
  - `ProductFamily`, `Product` (unique organization, code, revision) and `ProductionOrder` (positive quantity, unique per site, `clean()` checks the line's Site) with migration
  - `services.py`: `create_product_family`, `create_product`, `create_production_order`, each calling `record_event()` in the same transaction
  - Files: `backend/apps/production/models.py`, `backend/apps/production/services.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 3.2 Implement the catalog endpoints
  - `apps/production/permissions.py`: `HasOrganizationRole` (Organizations of the caller's Accessible_Sites; 403 for any other Organization)
  - `GET, POST /production/products/` and `/production/product-families/`; `GET, POST /production/orders/` with `HasSiteRole` (Site from the ProductionLine named in the body), idempotency, pagination, filtering and sorting
  - Example tests `test_product_create`, `test_order_list_scoped`
  - Files: `backend/apps/production/permissions.py`, `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 1.1, 1.2, 1.3, 1.4_

- [ ] 3.3 Write property test for product uniqueness
  - **Property 1: Product codes are unique per Organization**
  - **Validates: Requirements 1.1, 1.2**
  - Files: `backend/apps/production/tests/**`

- [ ] 3.4 Write property test for order creation
  - **Property 2: Production_Order creation requires valid references**
  - **Validates: Requirements 1.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 4. Units and process metric definitions
- [ ] 4.1 Create UnitDefinition and ProcessMetric
  - `UnitDefinition` (append-only, unique name, factor greater than 0) and `ProcessMetric` (unique per workstation and name, both limits required, `clean()` and a check constraint for lower less than upper) with migration
  - `services.py`: `create_unit_definition`, `create_process_metric`, `base_value(measured_value, unit)` in `Decimal`
  - Example tests `test_unit_definition_fields`, `test_process_metric_fields`
  - Files: `backend/apps/production/models.py`, `backend/apps/production/services.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 12.1, 12.3, 12.4_

- [ ] 4.2 Implement the unit and metric endpoints
  - `GET, POST /production/units/` (POST needs Data Owner or Administrator at one or more Sites); `GET, POST /production/metrics/` with `HasSiteRole` (Site from the Workstation); idempotency, pagination, filtering and sorting
  - Files: `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 12.1, 12.3, 12.4_

- [ ] 4.3 Write property test for specification limits
  - **Property 25: Specification limits must be ordered**
  - **Validates: Requirements 12.3, 12.4**
  - Files: `backend/apps/production/tests/**`

- [ ] 5. Checkpoint - Ensure all tests pass
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [ ] 6. Record framework and record models
- [ ] 6.1 Implement the append-only record base
  - `backend/config/common/records.py`: `AppendOnlyModel` (`save()` raises for an existing row, `delete()` raises, queryset `update()` and `delete()` raise), abstract `ManufacturingRecord` (`site`, `record_key`, `revision`, `status`, `natural_key`, `occurred_at`; unique `record_key` and `revision`; indexes), `RecordQuerySet.current()` and `current_active()`, `make_record_key()` (uuid5) and `make_natural_key()`
  - Unit tests with a test-only concrete model
  - Files: `backend/config/common/records.py`, `backend/config/common/tests/**`
  - _Requirements: 5.1, 5.2, 5.3, 4.7_

- [ ] 6.2 Create the quality app and its models
  - New app `apps/quality` added to `INSTALLED_APPS`: `Equipment`, `Defect`, `InspectionRecord`, `MeasurementRecord` (unit dimension must equal the metric's unit dimension) with migrations; `clean()` checks the Site path
  - Example tests `test_one_example_per_record_type` (quality types)
  - Files: `backend/apps/quality/**`, `backend/config/settings.py`
  - _Requirements: 4.2, 4.3, 4.4, 4.7_

- [ ] 6.3 Create the production record models
  - `ProductionRecord`, `DowntimeRecord` (one of workstation or equipment; end after start) and `CapacityInputRecord` (six `input_type` values) with migration; `clean()` checks the Site path
  - Example tests `test_one_example_per_record_type` (production types), `test_downtime_end_before_start_rejected`
  - Files: `backend/apps/production/models.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 4.1, 4.5, 4.6, 4.7_

- [ ] 6.4 Add the database trigger for measurement records
  - Migration in `apps/quality` with a PostgreSQL trigger that raises on `UPDATE` and `DELETE` of `measurement_records`; reversible
  - Files: `backend/apps/quality/migrations/**`, `backend/apps/quality/tests/**`
  - _Requirements: 5.2_

- [ ] 6.5 Write property test for the record Site path
  - **Property 12: Every record has one Site that matches its path**
  - **Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7**
  - Files: `backend/apps/production/tests/**`, `backend/apps/quality/tests/**`

- [ ] 6.6 Write property test for in-place measurement updates
  - **Property 14: Measurement values cannot be updated in place**
  - **Validates: Requirements 5.2**
  - Files: `backend/apps/quality/tests/**`

- [ ] 7. Data Source Registry
- [ ] 7.1 Create the Data Source models
  - `DataSource` (unique name and unique priority rank per Site, `read_only` check true), `DataSourceMapping` (append-only, versioned), `DataSourceHealthEvent` (append-only) with migration
  - Example test `test_data_source_fields`
  - Files: `backend/apps/production/models.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 7.1, 9.1_

- [ ] 7.2 Register default sources for every Site
  - `services.register_default_sources(site)` (csv 10, excel 20, manual 30; enabled, read-only; idempotent); `post_save` receiver on `Site` with `created=True`, connected in `ProductionConfig.ready()`; data migration for existing Sites; one AuditLog row per created source
  - Files: `backend/apps/production/services.py`, `backend/apps/production/signals.py`, `backend/apps/production/apps.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 7.2_

- [ ] 7.3 Implement the Data Source services
  - `create_data_source` (read-only forced, non-file types disabled, rank unique), `update_data_source` (rules of design: `read_only` false rejected, last file source 409 `last_file_source`, enabling a non-file source or changing a rank 409 `approval_required` with a `data_source.change_blocked` AuditLog row, effective changes audited with before and after), `delete_data_source` (same last-file-source rule, not exposed)
  - Files: `backend/apps/production/services.py`, `backend/apps/production/tests/**`
  - _Requirements: 7.3, 7.4, 7.5, 7.6, 7.7_

- [ ] 7.4 Implement the Data Source endpoints
  - `GET, POST /config/data-sources/` and `PATCH /config/data-sources/{id}/` with `HasSiteRole`, idempotency, pagination, filtering and sorting; routes added to `apps/production/urls.py` under `/config/` (ADR-016); example test for the route list (7.8)
  - Files: `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 7.1, 7.3, 7.4, 7.5, 7.6, 7.8_

- [ ] 7.5 Implement field mapping validation and endpoint
  - `ingestion/record_types.py`: the registry of record types, target fields, required and optional fields and natural-key fields (design table)
  - `GET, POST /config/data-sources/{id}/mappings/`: appends the next `version`; validates target fields against the registry (400 with unknown names), the closed transform set and the closed validation rule set
  - Files: `backend/apps/production/ingestion/record_types.py`, `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 9.1, 9.3, 7.8_

- [ ] 7.6 Write property test for registry invariants
  - **Property 16: Registry invariants hold under any operation sequence**
  - **Validates: Requirements 7.2, 7.3, 7.4, 7.5**
  - Files: `backend/apps/production/tests/**`

- [ ] 7.7 Write property test for gated changes
  - **Property 17: Gated Data_Source changes are blocked and recorded**
  - **Validates: Requirements 7.6**
  - Files: `backend/apps/production/tests/**`

- [ ] 7.8 Write property test for audited changes
  - **Property 18: Effective Data_Source changes are audited with before and after**
  - **Validates: Requirements 7.7**
  - Files: `backend/apps/production/tests/**`

- [ ] 7.9 Write property test for mappings
  - **Property 21: Mappings round trip and reference real fields**
  - **Validates: Requirements 9.1, 9.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 8. Checkpoint - Ensure all tests pass
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [ ] 9. Ingestion core
- [ ] 9.1 Create the import and lineage models
  - `ImportRun`, `ImportRowError` (append-only) and `LineageRecord` (append-only, partial unique constraint) with migration
  - Files: `backend/apps/production/models.py`, `backend/apps/production/migrations/**`, `backend/apps/production/tests/**`
  - _Requirements: 3.2, 6.1, 6.3_

- [ ] 9.2 Implement the mapping engine
  - `ingestion/mapping.py`: apply the latest mapping (column rename, closed transform rules `trim`, `upper`, `lower`, `date_format`, `decimal_comma`, `default`); identity mapping when none exists; returns the mapping version used
  - Files: `backend/apps/production/ingestion/mapping.py`, `backend/apps/production/tests/**`
  - _Requirements: 9.2_

- [ ] 9.3 Implement row validation
  - `ingestion/validation.py`: `validate_row(record_type, row, context)` pure function with the checks and reason codes of the design table (required values, types with `Decimal`, mapping rules, Site checks, reference resolution, timestamps with `zoneinfo` including DST gap and overlap, unit definition and dimension, downtime range); no database writes
  - Files: `backend/apps/production/ingestion/validation.py`, `backend/apps/production/tests/**`
  - _Requirements: 3.1, 3.2, 3.4, 3.5, 3.6_

- [ ] 9.4 Implement record ingest, revisions and withdrawal
  - `ingestion/ingest.py`: `ingest_record()` with natural key, deterministic record key, revision and conflict rules (decisions `first`, `correction`, `won_conflict`, `lost_conflict`), `IntegrityError` retry, and the Lineage_Record; `services.withdraw_record()` appends a `withdrawn` revision, a `withdrawal` lineage row and an AuditLog row; equipment lookup-or-create by Site and code
  - Files: `backend/apps/production/ingestion/ingest.py`, `backend/apps/production/services.py`, `backend/apps/production/tests/**`
  - _Requirements: 5.1, 5.3, 6.1, 8.1, 8.2, 8.3_

- [ ] 9.5 Write property test for revisions
  - **Property 13: Revisions are append-only**
  - **Validates: Requirements 5.1, 5.3, 5.4**
  - Files: `backend/apps/production/tests/**`

- [ ] 9.6 Write property test for conflict resolution
  - **Property 19: Conflict resolution follows Priority_Rank in any order**
  - **Validates: Requirements 8.1, 8.2**
  - Files: `backend/apps/production/tests/**`

- [ ] 9.7 Write property test for rank changes
  - **Property 20: Rank changes are not retroactive**
  - **Validates: Requirements 8.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 9.8 Write property test for timestamp normalization
  - **Property 9: Local timestamps normalize to UTC**
  - **Validates: Requirements 3.5**
  - Files: `backend/apps/production/tests/**`

- [ ] 9.9 Write property test for unit validation
  - **Property 10: Units must be defined and consistent**
  - **Validates: Requirements 3.1, 3.6**
  - Files: `backend/apps/production/tests/**`

- [ ] 9.10 Write property test for measurement values and base values
  - **Property 11: Original measurements are kept and base values are exact**
  - **Validates: Requirements 12.1, 12.2**
  - Files: `backend/apps/production/tests/**`, `backend/apps/quality/tests/**`

- [ ] 10. Checkpoint - Ensure all tests pass
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [ ] 11. Upload endpoint and import pipeline
- [ ] 11.1 Implement file format detection and parsers
  - `ingestion/parsers.py`: `detect_format()` by content (xlsx ZIP structure with uncompressed-size limit, legacy `.xls` rejected, CSV checks), `iter_csv_rows()` (UTF-8 with BOM, source row numbers) and `iter_xlsx_rows()` (openpyxl read-only, `data_only=True`, first sheet, source row numbers); row limit check
  - Files: `backend/apps/production/ingestion/parsers.py`, `backend/apps/production/tests/**`
  - _Requirements: 2.3, 3.1_

- [ ] 11.2 Implement the import pipeline and Celery task
  - `ingestion/pipeline.py` and `apps/production/tasks.py`: `process_import_run(run_id)` with the scan, access check, parse, mapping, validate and ingest steps, batches of 500 in one transaction each, resume from `last_processed_row`, final statuses and `error_summary` keys of the design, quarantine plus `import.quarantined` AuditLog row, scanner retries with backoff
  - Files: `backend/apps/production/ingestion/pipeline.py`, `backend/apps/production/tasks.py`, `backend/config/celery.py`, `backend/apps/production/tests/**`
  - _Requirements: 2.2, 2.4, 2.5, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 6.3, 9.2_

- [ ] 11.3 Implement the import endpoints
  - `POST /production/imports/` (multipart; steps 1 to 5 of the design; 202 with `{id, status}`; `file_too_large` and `unsupported_file_type` 400s; enqueue on commit; idempotency that does not read the body on a replay), `GET /production/imports/` (history) and `GET /production/imports/{id}/` (status, counts, error summary, paged `rejections` through `rejections_page`); the storage key is never serialized
  - Example tests `test_upload_returns_202_and_enqueues`, `test_upload_rejects_exe_renamed_csv`, `test_upload_rejects_xls_legacy`, `test_quarantine_moves_object`, `test_import_detail_shape`, `test_no_storage_key_in_serializers`
  - Files: `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 2.1, 2.3, 2.6, 3.7, 6.3, 13.1_

- [ ] 11.4 Write property test for upload acceptance
  - **Property 5: Upload acceptance depends only on content and size**
  - **Validates: Requirements 2.1, 2.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.5 Write property test for flagged files
  - **Property 6: A flagged file produces no records**
  - **Validates: Requirements 2.4, 2.5**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.6 Write property test for row validation
  - **Property 7: Row validation partitions the file**
  - **Validates: Requirements 3.1, 3.2, 3.3, 6.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.7 Write property test for Site ownership of rows
  - **Property 8: Rows naming inaccessible Sites are rejected**
  - **Validates: Requirements 3.1, 3.4**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.8 Write property test for mapping before validation
  - **Property 22: The mapping is applied before validation**
  - **Validates: Requirements 9.2**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.9 Write property test for lineage
  - **Property 15: Every record revision has complete lineage**
  - **Validates: Requirements 6.1, 6.2**
  - Files: `backend/apps/production/tests/**`

- [ ] 11.10 Write property test for idempotent uploads
  - **Property 26: Upload creates are idempotent**
  - **Validates: Requirements 2.1**
  - Files: `backend/apps/production/tests/**`

- [ ] 12. Checkpoint - Ensure all tests pass
  - Run the backend verification commands; ask the user if anything is unclear before continuing

- [ ] 13. Defect and record endpoints
- [ ] 13.1 Implement the defect endpoints
  - `GET, POST /quality/defects/` in `apps/quality`: scoped list with filters and `is_simulated`; `POST` through `create_defect_manual()` which ingests with the Site's `manual` Data_Source and the caller as uploader; idempotency
  - Example test `test_defect_post_stores_manual_source`
  - Files: `backend/apps/quality/views.py`, `backend/apps/quality/serializers.py`, `backend/apps/quality/services.py`, `backend/apps/quality/urls.py`, `backend/config/urls.py`, `backend/apps/quality/tests/**`
  - _Requirements: 4.2, 4.8, 4.9, 13.3_

- [ ] 13.2 Implement the record detail and lineage endpoints
  - `GET /production/records/{record_type}/{id}/` (current revision, `earlier_revision_count`, status, `is_simulated`, `base_value` for measurements) and `.../lineage/` (Lineage_Record of the current revision and `lost_conflict` entries); Site resolved from the stored record
  - Example test `test_lineage_endpoint_returns_record`
  - Files: `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 5.4, 6.2, 12.2_

- [ ] 13.3 Write property test for cross-site access
  - **Property 3: Cross-site access is forbidden, not empty**
  - **Validates: Requirements 2.1, 3.7, 4.9, 5.4, 6.2, 7.8, 10.5, 11.1**
  - Files: `backend/apps/production/tests/**`, `backend/apps/quality/tests/**`

- [ ] 13.4 Write property test for list scoping
  - **Property 4: List results stay inside the caller's scope**
  - **Validates: Requirements 1.4, 4.8, 13.1**
  - Files: `backend/apps/production/tests/**`, `backend/apps/quality/tests/**`

- [ ] 14. Mock connectors and source health
- [ ] 14.1 Implement the connector interface and mock connectors
  - `connectors/base.py` (read-only `Connector`, `ConnectionResult`, `ConnectorFailure`), `connectors/mock.py` (five source types, four scenarios, seeded generation from the Site's master data), `connectors/registry.py`
  - Example tests `test_connectors_registered_for_five_types`, `test_no_connector_write_methods`
  - Files: `backend/apps/production/connectors/**`, `backend/apps/production/tests/**`
  - _Requirements: 10.1, 10.2, 10.6_

- [ ] 14.2 Implement connection test, sync and health endpoints
  - `POST /config/data-sources/{id}/test-connection/` (updates `connection_status`, appends health events, returns `{success, failure_reason, latency_ms}`), `POST /config/data-sources/{id}/sync/` (409 `source_disabled`, 400 `sync_not_supported`, otherwise creates a `sync` Import_Run and enqueues the pipeline), `GET /config/data-sources/health/`
  - Example tests `test_connection_test_per_scenario`, `test_health_endpoint_shape`
  - Files: `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/services.py`, `backend/apps/production/tasks.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 7.8, 10.3, 10.4, 10.5_

- [ ] 14.3 Write property test for mock scenarios
  - **Property 23: Mock scenarios are deterministic and behave as specified**
  - **Validates: Requirements 10.2, 10.4, 10.6**
  - Files: `backend/apps/production/tests/**`

- [ ] 15. Data quality
- [ ] 15.1 Implement the data quality service and endpoint
  - `services.data_quality(site, date_from, date_to)` with database counts per record type (record count, rejected rows from Import_Runs, rows with missing optional fields from the registry, share as `Decimal` string, `no_data`); `GET /production/data-quality/` with `site_id` required, default 30-day period, maximum 366 days
  - Files: `backend/apps/production/services.py`, `backend/apps/production/views.py`, `backend/apps/production/serializers.py`, `backend/apps/production/urls.py`, `backend/apps/production/tests/**`
  - _Requirements: 11.1, 11.2, 11.3_

- [ ] 15.2 Write property test for data quality counts
  - **Property 24: Data quality counts equal independent counts**
  - **Validates: Requirements 11.1, 11.2, 11.3**
  - Files: `backend/apps/production/tests/**`

- [ ] 16. OpenAPI schema and URL introspection
  - Annotate every new view with drf-spectacular; extend the spec 00 introspection tests to the new routes (under `/api/v1/`, listed in `06-api-contracts.md`, permission classes present, no external-write route)
  - Files: `backend/config/common/tests/**`, `backend/apps/production/**`, `backend/apps/quality/**`
  - _Requirements: 7.8, 10.6_

- [ ] 17. Checkpoint - Ensure all tests pass
  - Run all backend verification commands; ask the user if anything is unclear before continuing

- [ ] 18. Frontend pages
- [ ] 18.1 Support multipart uploads through the proxy
  - `apiClient.postForm(path, formData, options)` sends `FormData` without setting `Content-Type`; `services/proxy.ts` forwards the request body as an `ArrayBuffer` with the original `Content-Type` (text and JSON bodies unchanged); update the existing proxy and apiClient tests and add a binary round-trip test
  - Files: `frontend/src/services/apiClient.ts`, `frontend/src/services/proxy.ts`, `frontend/tests/services/**`
  - _Requirements: 2.1, 13.1_

- [ ] 18.2 Add types, hooks and navigation
  - `features/production`: types and hooks `useImportRuns`, `useImportRun` (polls every 2 seconds while the status is `uploaded`, `scanning` or `processing`), `useUploadImport`, `useDataQuality`; `features/quality`: `useDefects` and types; `ProductionSubNav` (Lines, Imports, Data quality); `/quality` entry in `MainNavigation`
  - Files: `frontend/src/features/production/**`, `frontend/src/features/quality/**`, `frontend/src/components/navigation/**`, `frontend/src/types/**`, `frontend/tests/**`
  - _Requirements: 13.1, 13.3_

- [ ] 18.3 Implement the import page
  - `/production/imports`: `UploadForm` (React Hook Form and Zod: file, record type, selected Site, new `Idempotency-Key` per submit), `ImportsView` with run history, `ImportRunDetail` (status, accepted and rejected counts, rejection reasons with row, column and reason, paged), loading, empty and error states, timestamps in the Site timezone
  - Example tests `test_import_page_states`, `test_import_run_finished_shows_counts_and_reasons`
  - Files: `frontend/src/app/production/imports/**`, `frontend/src/features/production/**`, `frontend/tests/**`
  - _Requirements: 13.1, 13.2, 13.4_

- [ ] 18.4 Implement the defects page
  - `/quality`: `DefectsView` listing defects of the selected Site with `IllustrativeDataBadge` on `is_simulated` rows; loading, empty and error states (403 message)
  - Example test `test_quality_page_states`
  - Files: `frontend/src/app/quality/**`, `frontend/src/features/quality/**`, `frontend/tests/**`
  - _Requirements: 13.3, 13.4, 13.5_

- [ ] 18.5 Implement the data quality page
  - `/production/data-quality`: period selector, a table per record type with record count, rejected row count, missing-optional count and the share as returned by the API, and a missing-data indicator when `no_data`; loading, empty and error states
  - Example test `test_data_quality_page_missing_indicator`
  - Files: `frontend/src/app/production/data-quality/**`, `frontend/src/features/production/**`, `frontend/tests/**`
  - _Requirements: 11.1, 11.2, 13.4_

- [ ] 18.6 Write property test for simulated labels
  - **Property 27: Simulated records are always labeled**
  - **Validates: Requirements 13.5**
  - Files: `frontend/tests/**`

- [ ] 18.7 Extend the accessibility checks
  - Add `/production/imports`, `/production/data-quality` and `/quality` to the `vitest-axe` test with WCAG 2.1 AA rules; fix violations in the new pages
  - Files: `frontend/tests/a11y/**`, `frontend/src/app/production/**`, `frontend/src/app/quality/**`, `frontend/src/features/**`
  - _Requirements: 13.4_

- [ ] 19. Checkpoint - Ensure all tests pass
  - Run `npm run lint`, `npx tsc --noEmit` and `npm test -- --run`; ask the user if anything is unclear before continuing

- [ ] 20. Traceability and final verification
  - Fill `docs/TRACEABILITY.md`: every acceptance criterion of spec 01 mapped to its task and test
  - Run every command in `03-verification.md` and report in the required format
  - Start the Compose stack (`storage`, `clamav`, backend, worker), run `ensure_import_buckets`, upload the EICAR test file and a valid CSV, and record the result; confirm the CI run on the pull request passes
  - Files: `docs/TRACEABILITY.md`
  - _Requirements: 2.4, 2.5, 2.6, 7.8, 10.6, 13.1_

## Notes

- Work tasks top to bottom (R-19). The dependency graph below is strictly sequential for that reason, so there is one task per wave.
- Every task goes on its own branch and pull request into `main`, and merges only when CI is green and the review finds nothing blocking.
- Before marking a task done, run the `03-verification.md` commands that apply and report them in the required format (R-09). Commands that cannot run yet are reported as `not verified`.
- Property tests use Hypothesis (backend) and fast-check (frontend) with at least 100 examples each, tagged `# Feature: 01-manufacturing-data, Property N: <title>`.
- Task 1.1 stops and asks the user if `django-storages` does not work with Django 6.1.4. Task 1.2 needs the user's confirmation of the S3-compatible server image first (ADR-015).
- No task adds or changes a table outside `05-data-model.md`, an endpoint outside `06-api-contracts.md`, or a function in `apps/analytics_engine` (R-06, R-17, ADR-016).
- Until spec 06, enabling a non-file Data_Source and changing a Priority_Rank return 409 `approval_required` (ADR-013). Spec 06 replaces that path.
- Anything missing that is not in a task goes to the Backlog in `docs/DECISIONS.md`, not into code (R-10).

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2"] },
    { "id": 2, "tasks": ["1.3"] },
    { "id": 3, "tasks": ["2"] },
    { "id": 4, "tasks": ["3.1"] },
    { "id": 5, "tasks": ["3.2"] },
    { "id": 6, "tasks": ["3.3"] },
    { "id": 7, "tasks": ["3.4"] },
    { "id": 8, "tasks": ["4.1"] },
    { "id": 9, "tasks": ["4.2"] },
    { "id": 10, "tasks": ["4.3"] },
    { "id": 11, "tasks": ["5"] },
    { "id": 12, "tasks": ["6.1"] },
    { "id": 13, "tasks": ["6.2"] },
    { "id": 14, "tasks": ["6.3"] },
    { "id": 15, "tasks": ["6.4"] },
    { "id": 16, "tasks": ["6.5"] },
    { "id": 17, "tasks": ["6.6"] },
    { "id": 18, "tasks": ["7.1"] },
    { "id": 19, "tasks": ["7.2"] },
    { "id": 20, "tasks": ["7.3"] },
    { "id": 21, "tasks": ["7.4"] },
    { "id": 22, "tasks": ["7.5"] },
    { "id": 23, "tasks": ["7.6"] },
    { "id": 24, "tasks": ["7.7"] },
    { "id": 25, "tasks": ["7.8"] },
    { "id": 26, "tasks": ["7.9"] },
    { "id": 27, "tasks": ["8"] },
    { "id": 28, "tasks": ["9.1"] },
    { "id": 29, "tasks": ["9.2"] },
    { "id": 30, "tasks": ["9.3"] },
    { "id": 31, "tasks": ["9.4"] },
    { "id": 32, "tasks": ["9.5"] },
    { "id": 33, "tasks": ["9.6"] },
    { "id": 34, "tasks": ["9.7"] },
    { "id": 35, "tasks": ["9.8"] },
    { "id": 36, "tasks": ["9.9"] },
    { "id": 37, "tasks": ["9.10"] },
    { "id": 38, "tasks": ["10"] },
    { "id": 39, "tasks": ["11.1"] },
    { "id": 40, "tasks": ["11.2"] },
    { "id": 41, "tasks": ["11.3"] },
    { "id": 42, "tasks": ["11.4"] },
    { "id": 43, "tasks": ["11.5"] },
    { "id": 44, "tasks": ["11.6"] },
    { "id": 45, "tasks": ["11.7"] },
    { "id": 46, "tasks": ["11.8"] },
    { "id": 47, "tasks": ["11.9"] },
    { "id": 48, "tasks": ["11.10"] },
    { "id": 49, "tasks": ["12"] },
    { "id": 50, "tasks": ["13.1"] },
    { "id": 51, "tasks": ["13.2"] },
    { "id": 52, "tasks": ["13.3"] },
    { "id": 53, "tasks": ["13.4"] },
    { "id": 54, "tasks": ["14.1"] },
    { "id": 55, "tasks": ["14.2"] },
    { "id": 56, "tasks": ["14.3"] },
    { "id": 57, "tasks": ["15.1"] },
    { "id": 58, "tasks": ["15.2"] },
    { "id": 59, "tasks": ["16"] },
    { "id": 60, "tasks": ["17"] },
    { "id": 61, "tasks": ["18.1"] },
    { "id": 62, "tasks": ["18.2"] },
    { "id": 63, "tasks": ["18.3"] },
    { "id": 64, "tasks": ["18.4"] },
    { "id": 65, "tasks": ["18.5"] },
    { "id": 66, "tasks": ["18.6"] },
    { "id": 67, "tasks": ["18.7"] },
    { "id": 68, "tasks": ["19"] },
    { "id": 69, "tasks": ["20"] }
  ]
}
```
