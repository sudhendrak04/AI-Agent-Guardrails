# Decision log

## ADR-001 — Source authority and canonical files

- **Date** — 2026-12-14.
- **Status** — Accepted for Stage 00.
- **Context** — The guide, specification, and proposal contain overlapping plans. Their originals are Markdown.
- **Alternatives** — Maintain parallel stage sequences and duplicate working documents, or maintain one governing roadmap with a canonical working document for each topic.
- **Chosen approach** — Preserve the originals, follow the guide's 12-stage order, apply the specification within it, and use the approved Stage 00 filenames for working documentation.
- **Trade-offs** — Later reports must map guide filenames to their canonical counterparts and retain any distinct deliverables.

## ADR-002 — Mandatory enforcement outside the model

- **Date** — 2026-12-14.
- **Status** — Accepted design constraint. Stage 02 contracts and runtime verification remain pending.
- **Context** — FR-01 through FR-07, NFR-01, and NFR-02 require trusted authorization, actual destination checking, and evidence.
- **Alternatives** — Prompt rules, a tool-action gate alone, or a mandatory gateway plus broker and separate network isolation.
- **Chosen approach** — Use the combined design for the guarded prototype. Preserve a human-owned immutable run policy and a single enforced network path.
- **Trade-offs** — The design adds configuration, operational complexity, and possible latency. Testing must independently demonstrate isolation.

## ADR-003 — Teammate-owned target websites

- **Date** — 2026-12-14.
- **Status** — Accepted. Seed and reset ownership remains open.
- **Context** — Stages 07 and 09 describe website fixtures and targets. The project owner assigned website implementation to a teammate.
- **Alternatives** — Store independently implemented websites here, or integrate the teammate's lab through explicit interfaces.
- **Chosen approach** — Maintain scenario manifests, integration contracts, and evidence verification here. Obtain the relevant fixtures, target capabilities, and reset behavior from the lab owner.
- **Trade-offs** — Network integration and scenario verification depend on a compatible lab and independent agreement on ground truth.

## ADR-004 — Evaluation modes and timing

- **Date** — 2026-12-14.
- **Status** — Accepted as a Stage 00 outline. Final protocol requires Stage 10 review.
- **Context** — The guide uses a paired baseline and guarded comparison with ablations. The specification defines A/B/C, and the proposal adds optional monitoring.
- **Alternatives** — Use a single baseline comparison, or compare A/B/C with matched runs and evaluate monitoring separately.
- **Chosen approach** — Keep the primary matched A/B/C comparison. Use Stage 10 to specify separate scope-check, gateway-check, monitoring, and human-approval ablations and freeze run counts and analysis before experiments. Keep the sealed lab, the contained executor path, and comparable independent observation for every mode and ablation.
- **Trade-offs** — Multiple modes require more trials and careful interpretation. The combined mode bundles checks, so a mode comparison alone cannot identify each check's separate effect.

## ADR-005 — Action, budget, and stop contracts

- **Date** — 2026-12-14.
- **Status** — Stage 01 requirements approved. Interface design and in-flight behavior remain open for Stage 02.
- **Context** — The specification's draft uses GET/HEAD and a boolean decision. The guide adds controlled POST and approvals.
- **Alternatives** — Version the action and decision types or extend the first approved contract. Charge per proposed action or per outbound request. Define stop semantics for new and in-flight work separately.
- **Chosen approach** — Start with GET/HEAD. Keep POST disabled until separately approved. Count each outbound HTTP request including every redirect hop and track proposals separately. Emergency stop must immediately deny new actions.
- **Stage 02 work** — Define the three explicit outcomes `ALLOW`, `DENY` and `REQUIRE_APPROVAL` and the approval lifecycle. Define and test stop behavior for reserved, dispatched and partially completed requests. Specify reservation reconciliation, mandatory audit-failure handling and HTTPS scope.
- **Trade-offs** — Budgeting per outbound request better reflects network effects and complicates multi-hop accounting. Stronger cancellation can reduce effects after stop and depends on executor behavior.

## ADR-006 — Optional LLM connectivity

- **Date** — 2026-12-14.
- **Status** — Open for Stage 02 design and Stage 06 approval.
- **Context** — The guide allows a disabled-by-default external adapter. NFR-01 requires agent isolation and local-only test traffic.
- **Alternatives** — Use only the deterministic mock, use a local model, or isolate a separately approved provider path outside the agent boundary.
- **Chosen approach** — Default to the deterministic mock. Defer any external provider route pending an explicit design and verified isolation and data handling.
- **Trade-offs** — The mock supports reproducibility. Claims about AI-agent behavior require a controlled actual LLM evaluation with recorded model, settings, scenarios and limitations. External connectivity remains optional.

## ADR-007 — Security acceptance evidence

- **Date** — 2026-12-14.
- **Status** — Stage 00 acceptance criteria documented. Stage 02 designs and runtime proof remain pending.
- **Context** — FR-01 through FR-04, FR-07, NFR-01, and NFR-02 need verifiable criteria for policy and URL validation, broker destination binding, concurrent session limits, audit integrity, and independent containment.
- **Alternatives** — Rely on application verdicts and uncorroborated logs, or require structured decisions, independent network observation, and an audit export checked against a trusted manifest.
- **Chosen approach** — Use the acceptance criteria in the [requirements](REQUIREMENTS.md) and [testing strategy](TESTING_STRATEGY.md). Require append-only records with separate proposed and observed events and logged denial reasons. Check event count, sequence, and export digest against a separately retained run manifest. Use a controlled external-address sentinel in a sealed topology to verify the external-address denial requirement without live public traffic. If the evidence cannot demonstrate the required boundary, fail the release gate and keep network execution disabled.
- **Trade-offs** — Audit verification depends on the trusted manifest and covers integrity relative to that record. The controlled sentinel requires an appropriate test topology and independent observation to demonstrate egress isolation.
