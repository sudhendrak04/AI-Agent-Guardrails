# Changelog

## 2026-12-14 — Stage 02 architecture and security invariants

- Recorded final technical approval of ADR-009 and the architecture contracts. Added verification obligations for mutually exclusive accounting states, retained uncertain charges, audit durability, independent runtime testing and Mermaid rendering.

- Clarified per-hop dispatch accounting, stop ordering, cancellation, mandatory audit failure handling and shared A/B/C containment. Aligned operation signatures, sequence diagrams and evidence records. Added ADR-009 and additional review cases.

- `docs/ARCHITECTURE.md` adds the deployment boundaries, sequence diagrams and invariant checks. `docs/INTERFACE_CONTRACTS.md` defines the approved messages, operations and dispatch lifecycle.
- `docs/DECISION_LOG.md` records ADR-008. `docs/TESTING_STRATEGY.md` adds stop and concurrency review cases.
- `docs/IMPLEMENTATION_PROGRESS.md` reconciles the published baseline and review status. `docs/MODEL_USAGE_LOG.md` records the approved substitution. `AGENTS.md` retains a single confirmation per stage and session when a substitute is explicitly approved.

## 2026-12-14 — Stage 01 requirements and threat model

- Refined the authorized scope, failure policy, threat model and research hypotheses.
- Recorded the approved scope, non-goals and 18 mapped acceptance criteria, including conditional tests for disabled extensions.
- Clarified per-request budget accounting, immediate stop for new actions and the evidence required for LLM behavior claims. Recorded the remaining Stage 02 decisions.
- Reconciled the progress record with the Stage 00 baseline commit.

## 2026-12-14 — Stage 00 documentation

- Added repository governance, authorized-use and contribution policies, and the pull request template.
- Recorded the staged roadmap, status tracking, model confirmation, architecture decisions, proposed interfaces, threat model, requirements, and testing strategy.
- Established the experiment protocol outline, traceability matrix, limitations register, and results template.
- Retained the three original Markdown sources. Application development and experimental runs remain pending.
- Corrected the roadmap prerequisites, separated experimental guardrails from mandatory lab containment, and added measurable security acceptance criteria after the final documentation review.
