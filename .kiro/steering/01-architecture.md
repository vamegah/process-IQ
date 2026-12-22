---
inclusion: always
---

# Architecture

- Modular Django monolith (Django + DRF) plus a Next.js (App Router, TypeScript) frontend. No microservices (ADR-001).
- Data stores: PostgreSQL (with pgvector), Redis, S3-compatible object storage. Background work: Celery worker and Celery Beat.
- Deterministic statistics live only in `backend/apps/analytics_engine/` (R-02).
- The multi-agent layer lives in `backend/ai_engine/` and calls analytics through tools. It never computes statistics.
- API is versioned under `/api/v1/`. The endpoint inventory is closed (see `06-api-contracts.md`).
- Authorization is enforced server-side in DRF permission classes (R-12).

## Layout
```
backend/
  config/
  apps/
    accounts/ organizations/ production/ quality/
    investigations/ analytics_engine/ capacity/ improvements/
    risk_management/ audits/ knowledge/ approvals/ audit_logs/
    configuration/ process_control/ golden_profiles/ customer_quality/
  ai_engine/
    orchestrator/ agents/ tools/ prompts/ schemas/ evaluations/
frontend/
  src/
docs/
.kiro/
```
