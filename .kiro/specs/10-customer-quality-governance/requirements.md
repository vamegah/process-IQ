# Requirements Document

## Introduction

Spec 10 of UCT ProcessIQ (ERD v1.1 Group G, adopted by ADR-010). It delivers customers and customer-product mappings, customer-scoped quality views with backend isolation, and customer-qualification evidence packs. It adds the Customer Evidence agent and configuration group 23.22 except the engineering change proposal and timeline settings, which belong to specs 06 and 04.

All requirements in this spec are **Phase 4**: they are specified now and built only after a later ADR opens Phase 4 (ADR-010 decision 3).

**ERD v1.1 coverage:** FR-GOVX-01 to FR-GOVX-04, FR-GOVX-10, FR-QLT-11 (evidence pack part), FR-AGENT-15, FR-CFG-GOVX-01 to 03, FR-CFG-GOVX-06 (customer and evidence pack defaults), the `/customer-quality` route, and acceptance criteria AC-GOVX-01, AC-GOVX-02, AC-QLT-05 (evidence pack part), AC-55 and AC-56.

**Depends on:** specs 00 to 09.

## Glossary

- **Customer**: A registered UCT customer.
- **Customer_Product**: A mapping of a Customer to a Product it buys.
- **Customer_Access**: An authorization for one User to see one Customer's data.
- **Customer_View**: A scoped view of one Customer's Products across selected Sites.
- **Evidence_Pack**: A generated, approved bundle of process data, Investigations, CorrectiveActions, approvals, verification results and Cleanliness_Records for one Customer or audit.
- **Evidence_Pack_Item**: One record included in an Evidence_Pack, with its type and reference.
- **ProcessIQ_Backend**, **ProcessIQ_Frontend**, **User**, **Site**, **Accessible_Site**, **AuditLog**, **Controlled_Error_Response**, **Illustrative_Data_Label**: As defined in spec 00.
- **Product**: As defined in spec 01.
- **Investigation**, **Evidence**, **Specialist_Agent**, **Tool_Registry**, **AgentExecution**: As defined in spec 04.
- **CorrectiveAction**, **Verification_Record**: As defined in spec 05.
- **Approval_Request**: As defined in spec 06.
- **Retention_Policy**, **Legal_Hold**, **Pending_Confirmation_Flag**: As defined in spec 07.
- **Cleanliness_Record**: As defined in spec 08.

## Requirements

### Requirement 1: Customers and products (Phase 4)

**User Story:** As an Administrator, I want customers and the products they buy registered, so that customer-scoped views know what belongs to whom.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Customer with name, code and status.
2. THE ProcessIQ_Backend SHALL store Customer_Product mappings between Customers and Products.
3. WHEN a Customer or Customer_Product changes, THE ProcessIQ_Backend SHALL append an AuditLog row.

### Requirement 2: Customer-scoped views (Phase 4)

**User Story:** As a Quality Engineer serving a customer, I want quality and investigation status for that customer's products only, so that I can answer customer questions without exposing other customers.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL store each Customer_View with Customer, Sites, Products, authorized Users, status and owner.
2. WHEN a User calls `GET /api/v1/customer-quality/views/{id}/data/`, THE ProcessIQ_Backend SHALL return only records for that Customer's Products at Sites that are both in the Customer_View and Accessible_Sites of the caller.
3. IF the caller has no Customer_Access for the Customer, THEN THE ProcessIQ_Backend SHALL return HTTP 403.
4. IF a request asks for a record of a Product not mapped to the Customer, THEN THE ProcessIQ_Backend SHALL return HTTP 403 and not an empty result.
5. THE ProcessIQ_Backend SHALL enforce Customer_Access in DRF permission classes, not only in the ProcessIQ_Frontend.
6. THE ProcessIQ_Backend SHALL expose `GET, POST /api/v1/customer-quality/views/`.

### Requirement 3: Evidence packs (Phase 4)

**User Story:** As a Quality Engineer, I want a traceable evidence pack for a customer or audit, so that qualification questions are answered from stored records.

#### Acceptance Criteria

1. WHEN a User calls `POST /api/v1/customer-quality/evidence-packs/{id}/generate/`, THE ProcessIQ_Backend SHALL build the Evidence_Pack only from stored process data, Investigations, CorrectiveActions, approvals, Verification_Records and Cleanliness_Records in the Customer's scope.
2. THE ProcessIQ_Backend SHALL store each Evidence_Pack_Item with its item type and reference.
3. IF an Evidence_Pack template requires an item type with no records in scope, THEN THE ProcessIQ_Backend SHALL list it as missing in the pack instead of omitting it silently.
4. WHEN a User calls `POST /api/v1/customer-quality/evidence-packs/{id}/approve/`, THE ProcessIQ_Backend SHALL create a pending Approval_Request of Action_Type `evidence_pack_export`.
5. IF an Evidence_Pack is exported before its Approval_Request is approved, THEN THE ProcessIQ_Backend SHALL reject the export.
6. WHEN an Evidence_Pack is approved, THE ProcessIQ_Backend SHALL record the approving authority on the pack.
7. THE ProcessIQ_Backend SHALL make Evidence_Pack templates and required item types configurable per Customer or audit type.

### Requirement 4: Retention of customer records (Phase 4)

**User Story:** As a Data Owner, I want evidence packs governed by retention and legal holds, so that customer evidence follows the same rules as other records.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL apply the Retention_Policy of a dedicated record class to Evidence_Packs.
2. WHILE a Legal_Hold covers an Evidence_Pack, THE ProcessIQ_Backend SHALL NOT purge it.

### Requirement 5: Customer evidence agent (Phase 4)

**User Story:** As a Quality Engineer, I want an agent to assemble customer views and packs, so that preparation is faster while customer isolation holds.

#### Acceptance Criteria

1. THE ProcessIQ_Backend SHALL provide the Customer Evidence Specialist_Agent.
2. THE Tool_Registry SHALL provide `get_customer_scoped_data` and `generate_customer_evidence_pack`.
3. WHEN these tools run, THE Tool_Registry SHALL apply the calling User's Customer_Access and Accessible_Sites.
4. IF a tool result would include a record outside the authorized Customer scope, THEN THE Tool_Registry SHALL drop it and record the attempt on the AgentExecution.

### Requirement 6: Customer quality page (Phase 4)

**User Story:** As a Quality Engineer, I want a customer quality page, so that I see one customer's status in one place.

#### Acceptance Criteria

1. WHEN a User with Customer_Access opens `/customer-quality`, THE ProcessIQ_Frontend SHALL show that Customer's quality, Investigation and CorrectiveAction status and Evidence_Packs.
2. THE ProcessIQ_Frontend SHALL show explicit loading, empty and error states.
3. WHERE a value comes from simulated data, THE ProcessIQ_Frontend SHALL show an Illustrative_Data_Label next to it.

### Requirement 7: Configuration defaults (Phase 4)

**User Story:** As an Administrator, I want customer features off until configured, so that no customer data is exposed by default.

#### Acceptance Criteria

1. WHEN the ProcessIQ_Backend is first deployed, THE ProcessIQ_Backend SHALL seed Customer_Views as disabled and Evidence_Pack export as requiring approval, each with the Pending_Confirmation_Flag.
2. THE ProcessIQ_Backend SHALL make Customer_Access configurable per User and Customer through the configuration APIs.
