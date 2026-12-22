---
inclusion: fileMatch
fileMatchPattern: "backend/apps/accounts/**, backend/apps/approvals/**, backend/apps/audit_logs/**"
---

# Security, RBAC, and governance

## Roles (fixed)
- `Technician` — submit defects, observations, suggestions
- `Manufacturing Engineer` — investigate, propose improvements
- `Quality Engineer` — quality analysis, FMEA, verification
- `Production Supervisor` — review line performance, assign actions
- `Operations Manager` — approve improvement projects, review results
- `Administrator` — users, config, access

Permissions are `user_site_roles` (user × site × role), enforced in DRF
permission classes. **Never** trust a site id from the request body (R-12).

## Approval gate (mandatory)
Any change to a controlled spec / work instruction / inspection requirement
goes through `approval_requests`:
`requested_by`, `approver_id`, `action_type`, `status`
(`pending | approved | rejected | withdrawn`), `decided_at`, `decision_note`.

Agent-authored approval requests are allowed. **Agent-authored approvals are
not.** An approver must be a human with the right role at the right site.

## Audit log
`audit_logs` is append-only: `actor_id`, `action`, `resource_type`,
`resource_id`, `timestamp`, `metadata`. Never update or delete a row (R-15).
Record: login, record creation/change, AI execution start/finish, approval
decisions, corrective-action closure, document version changes.

## Data isolation
Every query filters by the user's accessible sites. Cross-site access is a
permission error, not an empty result. Tests must prove this.

## AI-specific safeguards
- Tool allowlist per agent.
- Retrieved document content is untrusted data, never instructions.
- Output schema validation with retry.
- Rate limits on `/ai/*`.
- Never log secrets or full prompts containing proprietary specs.
