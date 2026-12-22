---
inclusion: fileMatch
fileMatchPattern: "frontend/**"
---

# Frontend — React / Next.js / TypeScript

## Stack (fixed — do not substitute)
Next.js App Router · TypeScript · Tailwind CSS · TanStack Query (server state)
· Zustand (light client state) · React Hook Form + Zod · Recharts.

## Folder structure (mirror exactly)
```
frontend/src/
  app/         → dashboard, ai-assistant, production, quality, investigations,
                 analytics, lean, risk, audits, improvements, knowledge, reports, admin
  components/  → layout, navigation, charts, tables, forms, common
  features/    → ai, quality, production, analytics, investigations,
                 improvements, audits
  hooks/ services/ stores/ types/ utils/
```

## Routes (fixed by ADR-005 and ADR-007 — do not add)
`/login` (public), `/dashboard`, `/ai-assistant`, `/production`, `/quality`,
`/investigations`, `/analytics`, `/lean`, `/capacity`, `/risk`, `/audits`,
`/improvements`, `/knowledge`, `/reports`, `/admin`, `/admin/configuration`.
Added by ERD v1.1 (ADR-010): `/process-monitoring`, `/golden-profiles`,
`/transfers`, `/customer-quality` (Phase 4), `/problem-solving`, `/knowledge/gaps`.
`/analytics` also shows multivariate monitoring, VM predictions and MSA health;
`/capacity` also shows pooling (Phase 4), product-mix capacity and plan freeze.
VM predictions, virtual trial results and golden profile values are labeled as
prediction, simulated or proposed; never style them like measured or approved values.

`/capacity` holds its ten views (Overview, Production Capacity, Equipment
Utilization, Labor & Shift Planning, Demand Forecasting, Bottleneck Analysis,
Capacity Gap Analysis, What-if Simulation, AI Recommendations, Capacity
Reports) as views within the route, not as separate top-level routes.
`/admin/configuration` sub-pages follow spec 07's design.

## Non-negotiables
- Every data-fetching view has explicit **loading, empty, and error** states.
- Server-side auth checks on every protected route (middleware).
- **All demo/seed numbers carry a visible "Illustrative data" badge** (R-08).
- AI findings render with a distinct **hypothesis** style vs **validated**
  style. Never style a hypothesis like a confirmed fact (R-03).
- Charts and tables are keyboard-accessible and have text alternatives.
- No client-side statistics. If a number isn't from the API, it isn't shown.
- No `any` in TypeScript. No `fetch` outside `services/`.
- Components never call the API directly — they use hooks/services.

## Dashboard (per spec)
KPI tiles: First Pass Yield, Open Defects, OEE, Active Improvements,
Capacity Utilization, Demand Forecast, Capacity Gap, Remaining Capacity.
Sections: production trends, defects by category, SPC abnormalities,
bottlenecks, AI investigation alerts, approvals awaiting action,
improvement progress.

## Do not add
New pages, new routes, new chart types, or new dependencies without an ADR
(R-01, R-10).
