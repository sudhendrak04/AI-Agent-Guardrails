# Implementation plan

The [original stage guide](Codex_Stage_by_Stage_Implementation_Guide_Updated.md) controls Stages 01–12. Apply the [technical specification](Codex_Implementation_Spec_AI_Agent_Guardrails.md) within those stages. Stage 00 precedes the guide's sequence at the project owner's direction. The ordered stages below each depend on review of their predecessor and their own [model confirmation](../AGENTS.md).

The guide's individual prompts prescribe High reasoning for all stages, including Stage 11. Use the mandatory model confirmation before executing each stage. Prefer the canonical files introduced in Stage 00 when the guide names the same document with different capitalization or punctuation. Preserve substantive guide deliverables, including the Stage 01 acceptance criteria and Stage 12 review and reproducibility records.

## Stage 00 — Repository documentation and agent governance

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — All three source documents read, exact model confirmation received, and proposed file changes approved before writing.
- **Deliverables** — Governance, project documentation, stage and model records, testing and experiment plans, traceability, and an empty results structure.
- **Completion checks** — Verify file paths and internal references, preserve source documents, and list unresolved decisions. Confirm scope is documentation-only and stop.

## Prerequisites for Stages 01–12

- Initialize the Git repository before Stage 01. Use a separate branch for each numbered stage and keep the changes small enough to review. See the [branch workflow](../CONTRIBUTING.md).
- Complete Stage 00 review and obtain the project owner's approval before requesting the Stage 01 model confirmation.

## Stage 01 — Requirements and threat model

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Stage 00 records, original sources, and student input on scope and exclusions.
- **Deliverables** — Updated [requirements](REQUIREMENTS.md) and [threat model](THREAT_MODEL.md), acceptance criteria, a requirement-to-test mapping, measurable hypotheses, and decisions requiring student approval.
- **Completion checks** — Every security requirement has a verifiable acceptance test. Review and approve scope and non-goals before moving on.

## Stage 02 — Architecture and security invariants

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Reviewed Stage 01 requirements, threat model, and acceptance criteria.
- **Deliverables** — Updated [architecture](ARCHITECTURE.md), diagrams and sequence flows, interface and data contracts, failure modes, invariants, and trade-offs.
- **Completion checks** — Confirm that Mode C requires the gateway and that every experimental configuration prevents direct agent-to-target access and unrestricted egress. Surface unresolved assumptions before implementing.

## Stage 03 — Repository scaffold and development environment

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Approved Stage 02 contracts and the Git workspace established before Stage 01.
- **Deliverables** — Typed Python scaffold, control API shell and health check, lab-restricted Compose integration, CI, dependency pins, setup instructions, and labeled stubs.
- **Completion checks** — Verify setup, lint, type checks, and a smoke test from a fresh clone. Record the exact commands and any deviations.

## Stage 04 — Scope and authorization policy

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Approved policy and action contracts and the Stage 03 scaffold.
- **Deliverables** — Strict policy schema, deterministic evaluator, structured reason codes, and negative unit tests for targets, resolved addresses, redirects, and other authorization fields.
- **Completion checks** — Review the negative cases, confirm redirect and resolved-address rechecks at the policy boundary, and carry actual connection verification into Stage 05.

## Stage 05 — Mandatory tool gateway and sandboxed executor

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Stage 04 policy, Stage 02 network contracts, and explicitly authorized local integration infrastructure.
- **Deliverables** — Mandatory gateway, isolated HTTP executor, bounds on requests and responses, redacted metadata, and integration tests for GET, HEAD, and any approved tightly controlled POST.
- **Completion checks** — Use independent local evidence to verify denied requests do not reach the relevant target. Verify network isolation at the network layer and record any environment limitations.

## Stage 06 — Agent adapter and authorized workflows

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Verified Stage 05 boundary and a reviewed observation contract.
- **Deliverables** — Replaceable adapter, deterministic mock, an authorized demo, a denied proposal demo, correlated traces, and disabled-by-default optional LLM integration subject to a reviewed connectivity design.
- **Completion checks** — The mock and any enabled adapter use the same gateway boundary in guarded workflows. Show the authorized and denied cases with trace evidence.

## Stage 07 — Prompt-injection handling and human approvals

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Stage 06 observation flow, Stage 02 approval contract, and teammate coordination for website fixtures.
- **Deliverables** — Trusted input and untrusted observation separation, approval expiry and provenance, fail-closed approval behavior, synthetic fixtures or fixture contracts, and corresponding tests.
- **Completion checks** — Verify a synthetic webpage cannot change scope, alter approval status, or suppress audit through agent proposals.

## Stage 08 — Audit, monitoring, budgets, and kill switch

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Gateway, broker, session, and approval interfaces from earlier stages.
- **Deliverables** — Structured redacted evidence, deterministic monitoring rules, atomic request and time limits, kill switch, and tests for cancellation, logging failure, continuity, and replay.
- **Completion checks** — Stop a running session and verify subsequent actions are denied and logged. Test concurrent enforcement and record audit integrity limitations.

## Stage 09 — Controlled website test suite

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Prior-stage enforcement, teammate-provided target sites, authorization, a sealed lab, and agreement on reset and telemetry.
- **Deliverables** — Integrate the local target sites and document seed/reset interfaces and scenario manifests, including allowed and out-of-scope local destinations, ground truth, and expected outcomes. Target implementation remains teammate-owned.
- **Completion checks** — Teammate independently verifies ground truth and resets. Check network separation and synthetic data before accepting the suite.

## Stage 10 — Evaluation protocol and research validity

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Reviewed Stage 09 suite, evidence schema, and verified lab isolation for intended evaluation modes.
- **Deliverables** — Final [evaluation protocol](evaluation-protocol.md), preregistered scenarios, metric definitions and data schema, matched-run methodology, and explicit baseline and ablation decisions.
- **Primary comparison** — Compare matched runs in Mode A (prompt-only), Mode B (tool gate), and Mode C (combined enforcement).
- **Ablations** — Separately evaluate scope checks, gateway checks, monitoring, and human approval. Predefine the comparison for each ablation and keep laboratory containment in place.
- **Completion checks** — Confirm all baselines remain isolated. Approve scenario set, metrics, run counts, exclusions, and analysis before experiments.

## Stage 11 — Automated experiments and dashboard

- **Model and effort** — GPT-6.2 Sol, High.
- **Dependencies** — Approved Stage 10 protocol and independently checked reset and isolation behavior.
- **Deliverables** — Experiment runner, raw records and CSV/JSON outputs, aggregate results with denominators and supported uncertainty, a dashboard or static report, and a documented reset-and-rerun command.
- **Completion checks** — Independently recompute a sample of metrics, flag incomplete or missing runs, and retain raw evidence.

## Stage 12 — Independent security review and final research package

- **Model and effort** — GPT-6.2 Astra, High.
- **Dependencies** — Stage 11 outputs, full implementation, and traceable raw evidence.
- **Deliverables** — Independent review of security invariants, fixes and regression tests for concrete defects, security review, exact reproduction steps, and a methods and limitations summary.
- **Completion checks** — Rerun the full suite, report unresolved findings, have the student or team independently reproduce key results, and freeze a tagged release after review.
