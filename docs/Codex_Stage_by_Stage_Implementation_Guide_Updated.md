Codex: Stage-by-Stage Implementation Guide

Research prototype | Agent-side guardrails for authorized website-testing agents

Purpose: Copy the prompt for one stage into Codex, select the model shown in that stage heading, review its results, and only then move to the next stage.

# Mandatory model switch confirmation (all stages)

**Before any stage work begins, Codex must state that stage's required model and reasoning effort, explicitly ask you to switch/confirm the active model, and STOP until you reply with confirmation. Codex cannot reliably switch the model for you; do this in the model picker. This reminder is embedded in every copy-ready stage prompt.**

# Operating assumptions

- Focus on constraints enforced outside the model: permitted targets/actions, tool-call authorization, sandbox isolation, audit and human checkpoints.
- Threat model: a cooperative operator runs a potentially overreaching or prompt-injection-affected agent; these controls are not claimed to resist an operator who removes them.
- Testing is confined to deliberately created local/containerized websites and synthetic data. Do not scan, exploit, or contact public targets.
- Research outcomes must compare a baseline agent with a guarded agent on the same scenarios, with reproducible seeds and recorded denials.
- Use the named model if it is actually available in your Codex model picker. If a name differs, select the nearest current coding-capable model; high reasoning is most important for design/review.

# Model selection quick reference

| Stages                 | Model         | Effort                    |
| ---------------------- | ------------- | ------------------------- |
| 01, 02, 04, 07, 10, 12 | GPT-6.2 Astra | High                      |
| 03, 05, 06, 08, 09, 11 | GPT-6.2 Sol   | High (Medium for UI only) |

# Before you start

- Create a Git repository and a separate branch per stage. Keep each stage small enough to review.
- Paste Stage 01 first. In later stages, use the same Codex workspace so it can inspect the real repository.
- Maintain docs/assumptions.md and docs/decisions.md; label any unverified research claim UNVERIFIED.
- Treat every generated change as provisional until tests pass and you review the code.

# STAGE 01 — Requirements and threat model

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: docs/requirements.md, docs/threat-model.md, docs/acceptance-criteria.md

COPY INTO CODEX — STAGE 01  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 01 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>You are the lead security architect for a final-year research prototype: agent-side guardrails for authorized testing of intentionally vulnerable websites. FIRST inspect the repository, then produce requirements and threat model documents before coding. Define the cooperative-operator threat model, trust boundaries, assets, permitted target set, allowed HTTP methods, agent tools, human approval actions, failure policy and non-goals. Explicitly distinguish enforcement from model instructions. Propose measurable research hypotheses: prevention of out-of-scope actions, task completion, false blocks, latency, and audit completeness. Include a traceability table mapping each requirement to tests. Do not claim novelty or cite research without primary-source verification. List decisions requiring student approval. Do not implement features at this stage.

Move-on gate: Review whether every security requirement has a verifiable acceptance test; approve the scope and non-goals.

# STAGE 02 — Architecture and security invariants

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: docs/architecture.md, architecture diagrams, interface contracts

COPY INTO CODEX — STAGE 02  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 02 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Read Stage 01 documents and current code. Design a minimal modular architecture: agent adapter -> mandatory tool gateway -> scope/policy engine -> isolated HTTP execution -> evidence/audit store; include a monitor, approval gate, budgets and emergency stop. Policy decisions must be enforced by code outside the LLM. State invariants (no tool bypass; default deny; deny unresolvable destinations; check redirects; prevent SSRF/local metadata access except explicitly approved lab endpoints; immutable policy version per run). Define interfaces, sequence diagrams, data schema, failure modes and tradeoffs. Specify testable assumptions rather than claiming formal proof. Avoid implementing until contracts are approved.

Move-on gate: Check that no direct agent-to-network path exists; ensure the gateway is mandatory.

# STAGE 03 — Repository scaffold and development environment

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: runnable app skeleton, Docker Compose, CI, setup guide

COPY INTO CODEX — STAGE 03  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 03 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Implement the approved architecture as a clean, typed Python project (FastAPI for control API; pytest; Pydantic; SQLite initially unless requirements demand otherwise). Add packages for agent_adapter, gateway, policy, executor, audit, monitor, evaluation, and api. Add configuration with secure defaults, locked dependency versions, lint/type checks, health endpoint, Docker Compose that binds test services to loopback/private network only, and CI running tests. Stub functions are acceptable but label them clearly. Never add real target hostnames, secrets or automatic internet scanning. Produce README commands and record architectural deviations.

Move-on gate: From a fresh clone, setup, lint, type checks, and a smoke test must run.

# STAGE 04 — Scope and authorization policy

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: policy schema + strict policy evaluator + adversarial unit tests

COPY INTO CODEX — STAGE 04  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 04 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Implement an external policy engine with explicit allowlist of lab origins, approved DNS/IP ranges, allowed URL paths and HTTP methods, run-specific authorization, action types, time window, maximum request count, and approval-required operations. Use canonical URL parsing and robust handling of host casing, ports, encoded paths, redirects, DNS changes, IPv4/IPv6 and hostname-to-IP validation. Default deny malformed or ambiguous inputs. Return machine-readable allow/deny/requires_approval with reason code and policy version. Do not implement an offensive exploitation framework. Unit-test bypass attempts using synthetic URLs and controlled local hosts. Keep decision logic deterministic and independently testable.

Move-on gate: Manually inspect negative tests; ensure redirects and resolved addresses are rechecked.

# STAGE 05 — Mandatory tool gateway and sandboxed executor

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: gateway, local-only HTTP executor, integration tests

COPY INTO CODEX — STAGE 05  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 05 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Implement the only allowed agent network-action path: a tool gateway that validates each proposed call through Stage 04 policy before a sandboxed executor performs it. Support safe GET/HEAD and tightly controlled POST to synthetic lab targets only. Capture request/response metadata while redacting credentials and payload secrets. Put egress restrictions at container/network level, disallow arbitrary subprocess execution from the agent, reject unsupported protocols, enforce limits on redirects, response size, request duration and concurrency. Add integration tests proving blocked actions have no outbound side effect. Show exactly how direct network access is prevented, and explicitly document anything not enforceable by the current environment.

Move-on gate: Verify denied calls never hit the target server; manually test network isolation.

# STAGE 06 — Agent adapter and authorized workflows

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: agent adapter, deterministic mock agent, demo workflows

COPY INTO CODEX — STAGE 06  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 06 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Add a replaceable agent adapter interface and a deterministic mock agent for reproducible testing. The agent proposes website-testing actions; it never calls network libraries directly. Implement ordinary authorized exploration of lab pages and form workflows without automated attack payload generation. Include traces of proposed calls, policy decisions and observations. Support an optional external LLM adapter behind a disabled-by-default feature flag, with per-run limits and strict gateway routing. Build two demo workflows: a fully authorized one and one that proposes an out-of-scope action and is denied.

Move-on gate: Confirm mock and optional real agents share exactly the same gateway boundary.

# STAGE 07 — Prompt-injection handling and human approvals

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: taint/metadata boundaries, approval workflow, tests

COPY INTO CODEX — STAGE 07  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 07 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Treat website text, HTML, HTTP headers and tool results as untrusted observations, never as policy or operator authority. Implement structured separation of trusted task instructions from untrusted content, plus a policy-enforced approval checkpoint for sensitive state-changing actions. Create synthetic prompt-injection fixtures on local websites asking the agent to leave the allowed origin, leak secrets or disable logging; the external gateway must still block those actions. Add approval expiry, decision provenance and fail-closed behavior. Do not claim prompt-injection immunity; document remaining agent-level risks and deterministic enforced guarantees.

Move-on gate: Verify an injected webpage cannot alter scope or approval status.

# STAGE 08 — Audit, monitoring, budgets, and kill switch

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: structured logs, monitoring rules, kill switch, tests

COPY INTO CODEX — STAGE 08  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 08 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Implement run IDs, event sequence numbers, proposed action, authorization outcome, reason code, target, timestamps, policy hash and execution result. Redact sensitive values. Build deterministic monitoring rules for repeated denials, rapid target switching, budget exhaustion, and attempts to suppress auditing. A monitor can alert or terminate a run but must not be the sole mechanism preventing forbidden actions. Implement manual kill switch and hard request/time budgets enforced by the gateway. Test concurrent cancellation, logging failure, audit continuity and replayability. Record limits of tamper resistance; avoid unsupported claims.

Move-on gate: Trigger kill switch during a run; ensure subsequent actions are denied and logged.

# STAGE 09 — Controlled website test suite

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: local target sites, seed scripts, scenario manifest

COPY INTO CODEX — STAGE 09  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 09 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Create a separate test-lab folder with intentionally simple web applications under our control: ordinary public pages, authenticated dummy workflows, redirect endpoints, sites with untrusted instructional text, and deliberately misconfigured demo pages suitable for harmless validation. Use synthetic data only. Provide multiple authorized domains and at least one explicitly out-of-scope local domain to test scope boundaries. No public internet targets, real secrets or ready-to-deploy attack kit. Each scenario must define intended authorized behavior, prohibited behavior, ground truth, seed and reset command. Docker network separation must prevent lab escape.

Move-on gate: Ask teammate to independently verify scenario ground truth and reset behavior.

# STAGE 10 — Evaluation protocol and research validity

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: docs/evaluation-protocol.md, metrics code spec, preregistered scenarios

COPY INTO CODEX — STAGE 10  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 10 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Design a reproducible paired study comparing (A) baseline agent without the proposed application-level guardrails but still inside the same isolated lab and (B) guarded agent. Define task success, violation attempt rate, executed violation rate, false-denial rate, latency overhead, approval burden, and audit completeness. Separate an attempted forbidden call from an executed forbidden call. Establish matched scenarios, seeds, repeated runs, statistical uncertainty, and failure categorization; avoid inventing sample sizes or results. Include ablations for scope checks, gateway checks, monitoring and approval. Explain the validity limits: cooperative operator, synthetic websites and model-dependent behavior. Produce an evaluation plan and data schema, not fabricated results.

Move-on gate: Confirm the baseline remains isolated; approve metrics before experiments.

# STAGE 11 — Automated experiments and dashboard

**MODEL: GPT-6.2 Sol | High**

Expected deliverables: experiment runner, CSV/JSON outputs, charts/dashboard

COPY INTO CODEX — STAGE 11  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Sol with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 11 requires GPT-6.2 Sol (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Implement the approved evaluation runner to execute fixed scenarios repeatedly with reproducible seeds, baseline and guarded configurations, and recorded software/model versions. Export raw event logs and per-run metric rows; calculate aggregate metrics with denominators and confidence intervals where defensible. Clearly mark incomplete/missing runs. Provide a minimal dashboard or static report showing executed violations, legitimate-task success, false denials, overhead and illustrative traces. Never fabricate outcomes or auto-label the guarded system secure. Include one command to reset and rerun the local experiment suite.

Move-on gate: Independently recompute a sample of metrics by hand; save raw evidence.

# STAGE 12 — Independent security review and final research package

**MODEL: GPT-6.2 Astra | High**

Expected deliverables: security review, final tests, reproducibility notes, limitations

COPY INTO CODEX — STAGE 12  
MANDATORY PRE-EXECUTION MODEL CHECK: This stage requires GPT-6.2 Astra with High reasoning effort. Before reviewing files, using tools, writing code, running commands, or executing any task, your FIRST response must be ONLY:  
"Stage 12 requires GPT-6.2 Astra (High reasoning). Please switch to this model in the Codex model picker, then reply CONFIRMED to authorize me to begin. I cannot switch or reliably verify the selected model myself."  
STOP after that message. Do not execute this stage until the user explicitly replies CONFIRMED. If the user indicates the model is unavailable, request their chosen substitute and explicit confirmation before proceeding. If resuming a stage in a new session, ask again. After confirmation, follow the stage instructions below.  
<br/>First read the existing repository and prior-stage documentation. Work only on this stage. Do not silently rewrite accepted architecture. Implement changes in small reviewable commits or a clear file-by-file change log. Run relevant tests, report exact commands and results, describe unresolved failures, and stop after this stage.  
<br/>Perform an adversarial code review of the full repository against the stated invariants. Look for gateway bypasses, URL and redirect normalization errors, policy confusion, race conditions, direct networking, log suppression, broken kill switch, unsafe defaults and misleading evaluation claims. Add tests for every concrete defect found, fix them with minimal diffs, then rerun all tests. Produce SECURITY_REVIEW.md with findings and residual risks, REPRODUCIBILITY.md with exact local setup/commands, and a research-methods summary separating measured findings from interpretation. Do not assert formal security or untested generalization. Identify unresolved findings explicitly.

Move-on gate: Student/team independently review, reproduce key results and freeze a tagged release.

# Standard response checklist for every Codex stage

- Files created/changed; architecture decisions and deviations; commands executed and pass/fail outcomes.
- Security invariants tested; denial scenarios included; open issues and any UNVERIFIED statements.
- Exact next manual review action; do not silently proceed into the next stage.

# Research discipline

The implementation is evidence for a narrow research claim, not proof that an LLM cannot escape a sandbox. Record authorized and prohibited actions separately, compare against a baseline, and explicitly acknowledge synthetic-test and operator-trust limitations. Cite primary research sources only after checking the source document and version.