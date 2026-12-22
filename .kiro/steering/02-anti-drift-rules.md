---
inclusion: always
---

# Anti-Drift Rules — binding on every file you write

Rules are numbered for citation. If a task appears to require breaking a rule,
**stop and ask** — do not silently work around it. Cite rules as `R-04`.

## R-01 — No invented APIs, libraries, or dependencies
Do not call a function, import a package, or reference an endpoint that is not
already in this repo or explicitly named in the task you are implementing.
If you need a new dependency: add it to `docs/DECISIONS.md` as a proposed ADR,
then **ask**. Never `pip install` or `npm install` unpinned.
Pin and lock versions only after the environment is verified.

## R-02 — No LLM arithmetic
You may never compute, estimate, or "reason about" a statistic in prose or code
that runs inside an agent. Any number shown to a user must come from a
deterministic Python function in `backend/apps/analytics_engine/` and be
stored with its inputs. If a tool doesn't exist, **write the tool first** — do
not approximate in the agent.

## R-03 — Hypothesis is not conclusion
Every `agent_findings` row and every `root_causes` row must carry:
- `confidence` (agent-estimated, 0–1) — clearly documented as NOT a calibrated probability
- `validation_status` ∈ {`hypothesis`, `under_review`, `validated`, `rejected`}
- `evidence_ids` (may be empty ONLY if `validation_status = hypothesis`)
UI must render `hypothesis` with a distinct, non-confirmatory style.
Never write "the root cause is…" in agent output. Write "a candidate cause is…".

## R-04 — No autonomous process change
Agents and users cannot change validated manufacturing parameters (torque,
pressure, weld settings, work instructions, specs, inspection requirements,
product disposition). Such changes must flow through:
`recommendation → evidence → risk assessment → ApprovalRequest → authorized approver → controlled action → verification → close`.
Agents may **create** an `ApprovalRequest`; they may never **approve** one.

## R-05 — No fabricated evidence, IDs, or records
Never generate a fake `evidence_id`, `investigation_id`, production record, or
"historical precedent." If the data isn't in the DB, say so and mark
`limitations`. Use the string `"insufficient_data"` — not a made-up number.

## R-06 — No silent schema change
Any change to a Django model requires: (a) a migration file, (b) an update to
`05-data-model.md`'s table list if new tables are added, (c) an ADR entry if
it changes relationships or ownership. Never edit a shipped migration.

## R-07 — No out-of-order building
Follow the build order in `00-product-truth.md`. Do not create agents, FMEA
UI, or integration stubs until their prerequisite spec is marked complete.
Working on a later spec while an earlier one is open requires explicit
approval in the chat.

## R-08 — No unlabeled demo data
Any hardcoded or seeded value shown to a user must carry a visible
"Illustrative data" or "Demonstration data" label in the UI and a comment
`# DEMO_DATA` in code. Never let demo data flow into a record that looks
like a real finding.

## R-09 — No claiming work is done without verification
Before reporting a task complete, run the commands in `03-verification.md`.
If you cannot run them, say "not verified" explicitly. Never write
"tests pass" without pasted output.

## R-10 — No scope creep
Implement only what the current task in `tasks.md` specifies. Do not add
"nice to have" fields, endpoints, agents, or UI polish. If you notice
something missing, append it to `docs/DECISIONS.md` under "Backlog" — do not
implement it.

## R-11 — Names come from the glossary
Use canonical names from `00-product-truth.md` / `docs/GLOSSARY.md` in models,
serializers, URLs, components, and prose. Do not invent synonyms.

## R-12 — Authorization is server-side
Every endpoint checks role + site scope in DRF permission classes. Never
rely on frontend hiding. Never trust a `site_id` from the request body without
validating the user's membership.

## R-13 — Every finding is traceable or explicitly flagged
(Enforced by R-03.) Additionally: every `AgentExecution` stores `input_summary`
and `output_json`, and every `Finding` references `agent_execution_id`.

## R-14 — Statistical reproducibility
Every stored statistical result must record: input dataset reference, algorithm
version, parameters, and result. Re-running on the same inputs must produce
identical output.

## R-15 — Append-only history
Never `UPDATE` a previous `measurement_records` value, a previous
`spc_results` row, a previous `knowledge_documents` version, or a previous
`audit_logs` row. Create a new row. Soft-delete via status fields, not DELETE.

## R-16 — No secrets in code
No API keys, passwords, or tokens in source. Use `.env` + `python-dotenv`.
Commit `.env.example` only.

## R-17 — Stop-and-ask list
Stop and ask (do not guess) when a task requires:
1. A new external dependency
2. A new endpoint not in `06-api-contracts.md`
3. A new model or a change to an existing model's relationships
4. Any UI element not described in the task
5. Any statistic not in `07-analytics-engine.md`
6. Any agent behavior not in `08-ai-agents.md`
7. Any decision that contradicts `docs/DECISIONS.md`
8. Choosing between two equally valid designs

## R-18 — Decisions are append-only
Never edit a past ADR in `docs/DECISIONS.md`. Supersede it with a new ADR
that references the old one.

## R-19 — One spec at a time, tasks in order
Work `tasks.md` top-to-bottom. Mark a task `[x]` only after its acceptance
criteria are met and verification commands pass. Do not reorder tasks.

## R-20 — Stay in your lane
Do not edit files outside the directories named in the task's "Files" line.
If a fix requires touching another area, stop and ask.
