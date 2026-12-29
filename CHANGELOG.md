# Changelog

## Audit fixes for the Stage 10 offline gateway (2026-12-30)

Not a numbered stage. Live dispatch and POST remain disabled.

- Ledger or alert write failures of any exception type now deny and release budget. A failed alert write appends an AUDIT_UNAVAILABLE event that supersedes the recorded ALLOW.
- Payloads are snapshotted once; non-mapping payloads are rejected as invalid.
- `stop_on_first_scope_violation` now stops the session. Audit-suppression checks ignore case. Repeated denials are counted over the run, not only consecutively.
- Denied proposals are cached so repeats do not use admission capacity.
- Hosts over 253 characters are rejected before IDNA processing. Deeply nested policies raise a validation error.
- Upgraded `idna` from 3.11 to 3.15 (PYSEC-2026-215).

## Stage 10 evaluation design draft

- Recorded approved metric roles, common independent evidence, distinct connection and HTTP outcomes, prospective comparisons and provisional workload, bootstrap and margin decisions. No data collected.
- Proposed matched A/B/C comparisons, four separate ablations, a scenario register, evidence schema and scoring rules. Collection remains blocked pending approval and independent laboratory verification.

## Stage 09 offline lab handoff checkpoint

- Added a proposed ten-scenario manifest, deterministic reference seed and reset commands, and manifest validation tests.
- Documented the teammate-owned deployment, live reset, independent evidence and isolation checks. The lab acceptance gate remains open.
- Recorded provisional approval and expanded the worksheet for deployment identity, observed effects and independent reset evidence. Final checkpoint approval remains pending.

## Stage 08 offline audit and session controls

- Added controlled offline reservation and reconciliation, single-use approval accounting, stop and expiry checks during result persistence, and real SQLite transaction rollback tests.

- Added sequenced audit events, optional SQLite persistence and manifest verification for offline runs.
- Added redacted target references, deterministic alerts, hard offline limits and an irreversible stop at the gateway.
- Tested logging failures, audit replay, concurrent budget enforcement and stop during a pending action. Live dispatch remains disabled.

## Stage 07 approved offline checkpoint

- Recorded conditional approval of the 60-second offline review ceiling in ADR-014. Strengthened existing checks for post-grant policy changes, replay, run and operation binding, and shorter policy and session deadlines. Stage 05, 06 and 07 runtime gates remain open.

- Separated operator task input from bounded, source-labelled untrusted observations in the offline adapter and demos.
- Added initial-hop review records, operator decisions and time checks to gateway admission. Live execution and POST remain disabled.
- Added 12 synthetic checks for injection and approval handling. All 151 tests passed locally.

## Stage 06 offline checkpoint

- Added a proposal-only adapter interface, deterministic mock and bounded offline workflow runner using the existing gateway.
- Added authorized and denied demos with correlated traces and labelled synthetic observations. External adapter selection fails closed.
- The student approved the offline implementation and its 139 passing tests. Stage 05 runtime verification and the Stage 06 deployed gateway boundary remain open.

## Stage 05B intermediate checkpoint

- Added fixed GET and HEAD replay cases with an in-memory fixture observer. All 132 tests passed locally.
- Recorded the operator's successful health scaffold check on Docker Engine 29.6.2 using the existing image. The student approved the mock validation and scaffold observations as a checkpoint. The live executor and independent runtime verification remain pending.

## Stage 05A local approval

- Recorded the student's local approval of gateway admission and policy integration with 121 passing tests.
- Documented the [Stage 05B defensive validation plan](docs/STAGE_05B_VALIDATION_PLAN.md) and manual scaffold checks. The Stage 05 runtime gate remains open.

## 2026-12-16 — Stage 05 gateway admission

- Added a strict in-process gateway that evaluates proposals against a bound run snapshot, reports redacted decision metadata and keeps dispatch disabled.
- Added 25 component test cases. All 121 tests passed locally. Docker Compose configuration validation passed. The sandbox denied access to Docker Engine, so runtime isolation checks remain open.

## 2026-12-16 — Stage 04 closure

- Verified matching local and GitHub branch tips at `a16adfd`. All 96 tests passed locally and on Python 3.12 and 3.13 in both [main](https://github.com/sudhendrak04/AI-Agent-Guardrails/actions/runs/49346263845) and [stage-04-policy](https://github.com/sudhendrak04/AI-Agent-Guardrails/actions/runs/49346269881) workflows.
- Closed the policy component checks. The [progress log](docs/IMPLEMENTATION_PROGRESS.md) retains outstanding runtime verification obligations.

## 2026-12-14 — Stage 04 integration

- `src/guardrails/policy/schema.py` validates and freezes operator inputs. `urls.py` canonicalizes lab URLs. `engine.py` evaluates each action and hop. `__init__.py` exports the policy interface.
- `pyproject.toml` declares the existing locked idna 3.11 dependency directly for strict IDNA processing. No lock versions changed.
- The initial 89 tests passed in the isolated copy and on `stage-04-policy`. After conditional review, `tests/test_policy.py` covers 88 policy cases. All 96 tests passed, including eight scaffold regressions. Ruff and full mypy passed.
- Added a tested [strict UTF-8 JSON example](docs/examples/policy.json) and documented the input restrictions in the README and known limitations. Tests separate scope denials, malformed URLs and legitimate URLs excluded by the MVP. URL handling remains unchanged.
- Verified repeatable decisions, frozen policy identity and per-hop rechecks in process. Network enforcement and isolation remain UNVERIFIED.
- `docs/DECISION_LOG.md`, `docs/IMPLEMENTATION_PROGRESS.md` and `docs/MODEL_USAGE_LOG.md` record scope, evidence and review status.

## 2026-12-14 — Stage 03 scaffold

- `pyproject.toml`, `requirements.lock` and `requirements-dev.lock` define Python packaging, lint and type checks, and exact dependency versions.
- `src/guardrails/config.py`, `__main__.py` and `api/` add strict startup settings, the loopback launcher, SQLite startup probe and health route. The remaining package initializers label the adapter, gateway, policy, executor, audit, monitor and evaluation stubs.
- `Dockerfile`, `compose.yaml` and `.dockerignore` define the loopback-only health container and its build context. `.github/workflows/ci.yml` runs setup, quality checks and the Compose smoke check.
- `tests/test_config.py` and `tests/test_health.py` cover startup settings and the API surface. `.gitignore` excludes generated Python build files.
- `README.md` describes local and Compose setup. Architecture, decisions, limitations, progress and model usage document the scaffold boundary and verification status.
- Rechecked the clean virtual environment, lint, formatting, focused typing, configuration tests and Compose configuration. The locked install remained blocked by PyPI socket access. Missing runtime dependencies blocked the full type and API checks. Docker Engine pipe permissions blocked container verification.
- Added the missing transitive pin `sniffio==1.3.1` to the shared runtime lock. Verified both lock graphs, `pip check`, all eight tests, full typing and native health in the populated virtual environment. Fresh installation and the Docker build remained blocked in the workspace.
- Recorded the student's manual Docker results. The in-container health endpoint reported execution disabled, and the probe to `1.1.1.1:443` returned network unreachable.
- Recorded a passing no-cache Docker build with pinned dependencies and `pip check`, healthy Compose startup with zero published ports, successful teardown and a passing `pip check` in a temporary clean Windows environment.
- Recorded Stage 03 technical approval and verified the GitHub Actions runs on `main` and `stage-03-implementation` at `9c431ae`. Python 3.12 and 3.13 passed on both branches. Python 3.12 also passed the Compose smoke check.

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
