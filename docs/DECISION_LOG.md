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
- **Status** — Stage 02 contracts approved. Runtime verification pending.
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
- **Status** — Stage 01 requirements and Stage 02 contracts approved. See ADR-009 for in-flight accounting.
- **Context** — The specification's draft uses GET/HEAD and a boolean decision. The guide adds controlled POST and approvals.
- **Alternatives** — Version the action and decision types or extend the first approved contract. Charge per proposed action or per outbound request. Define stop semantics for new and in-flight work separately.
- **Chosen approach** — Start with GET/HEAD. Keep POST disabled until separately approved. Count each outbound HTTP request including every redirect hop and track proposals separately. Emergency stop must immediately deny new actions.
- **Stage 02 work** — Define the three explicit outcomes `ALLOW`, `DENY` and `REQUIRE_APPROVAL` and the approval lifecycle. Define and test stop behavior for reserved, dispatched and partially completed requests. Specify reservation reconciliation, mandatory audit-failure handling and HTTPS scope.
- **Trade-offs** — Budgeting per outbound request better reflects network effects and complicates multi-hop accounting. Stronger cancellation can reduce effects after stop and depends on executor behavior.

## ADR-006 — Optional LLM connectivity

- **Date** — 2026-12-14.
- **Status** — Stage 02 defers external connectivity. Separate approval is required before activation.
- **Context** — The guide allows a disabled-by-default external adapter. NFR-01 requires agent isolation and local-only test traffic.
- **Alternatives** — Use only the deterministic mock, use a local model, or isolate a separately approved provider path outside the agent boundary.
- **Chosen approach** — Default to the deterministic mock. Defer any external provider route pending an explicit design and verified isolation and data handling.
- **Trade-offs** — The mock supports reproducibility. Claims about AI-agent behavior require a controlled actual LLM evaluation with recorded model, settings, scenarios and limitations. External connectivity remains optional.

## ADR-007 — Security acceptance evidence

- **Date** — 2026-12-14.
- **Status** — Stage 02 design approved. Runtime verification pending.
- **Context** — FR-01 through FR-04, FR-07, NFR-01, and NFR-02 need verifiable criteria for policy and URL validation, broker destination binding, concurrent session limits, audit integrity, and independent containment.
- **Alternatives** — Rely on application verdicts and uncorroborated logs, or require structured decisions, independent network observation, and an audit export checked against a trusted manifest.
- **Chosen approach** — Use the acceptance criteria in the [requirements](REQUIREMENTS.md) and [testing strategy](TESTING_STRATEGY.md). Require append-only records with separate proposed and observed events and logged denial reasons. Check event count, sequence, and export digest against a separately retained run manifest. Use a controlled external-address sentinel in a sealed topology to verify the external-address denial requirement without live public traffic. If the evidence cannot demonstrate the required boundary, fail the release gate and keep network execution disabled.
- **Trade-offs** — Audit verification depends on the trusted manifest and covers integrity relative to that record. The controlled sentinel requires an appropriate test topology and independent observation to demonstrate egress isolation.

## ADR-008 — Stage 02 deployment and session design

- **Date** — 2026-12-14.
- **Status** — Approved with ADR-009. Refines ADR-002 and ADR-005 through ADR-007.
- **Context** — The operator needs a mandatory gateway, independent destination authorization and precise stop semantics even during redirects and concurrent requests.
- **Alternatives** — A shared process simplifies deployment but leaves network capabilities close to the agent. A separate service for each policy, session and approval function adds coordination failures. Releasing uncertain slots could undercount actual sends.
- **Chosen approach** — Separate the agent, trusted controller and isolated broker. Use local IPC, one controller for atomic admission and stop, a one-use dispatch grant and conservative accounting for uncertain sends. Halt on lost mandatory audit durability. Retain HTTP GET/HEAD only. Defer HTTPS, POST and provider connectivity. Use the mock first and require a controlled actual LLM evaluation before behavioral claims.
- **Trade-offs** — Single-controller admission simplifies ordering and limits throughput. Cancellation cannot retract effects already dispatched. Holding unknown slots can reduce legitimate task completion. A trusted manifest can detect later export changes only while its own integrity holds.
- **Integration obligations** — Verify the [contracts](INTERFACE_CONTRACTS.md) and [stop traces](TESTING_STRATEGY.md). Confirm IPC support, lab mapping, independent telemetry and reset ownership with the lab owner before integration.

## ADR-009 — Dispatch, cancellation and mandatory evidence

- **Date** — 2026-12-14.
- **Status** — Approved by the student for Stage 02. Runtime security properties remain UNVERIFIED pending independent tests.
- **Context** — A grant, an outbound HTTP write and a target observation can occur at different times. A missing acknowledgement can hide either a dispatch or an audit failure.
- **Alternatives** — Charging every grant overcounts unused reservations. Counting only completed responses misses partial writes and cancellations.
- **Chosen approach** — Count the first positive transport acceptance of request bytes once per hop. Order the first nonblocking write against stop under shared exclusion. Track completion and cancellation independently of dispatch. Require durable Mode C evidence before each protected step and latch stop on a mandatory persistence failure. Keep A/B/C under identical sealed-lab containment.
- **Accounting obligation** — S, R and U are mutually exclusive per request. Atomic, idempotent transitions must prevent double counting and keep S + R + U ≤ N. Uncertain dispatches retain their charge. Reliable confirmation of dispatch transfers U to S without a second charge. Only verified zero dispatch permits release.
- **Audit obligation** — Acknowledge a mandatory event only after the store confirms persistence under its documented durability guarantee. Queue insertion alone is insufficient. Verify recovery under each covered failure condition.
- **Trade-offs** — Conservative accounting can reduce available capacity. The controller and broker must demonstrate ordering across processes and expose trustworthy first-write evidence. A transport lacking that evidence leaves dispatch uncertain. A failed sink may leave a permanent audit gap.

## ADR-010 — Stage 03 scaffold boundaries

- **Date** — 2026-12-14.
- **Status** — Scaffold choice for Stage 03. The approved deployment and interface contracts govern subsequent implementation.
- **Chosen approach** — Run only the FastAPI health process. Bind to IPv4 loopback. Under Compose use `network_mode: none` with no published ports and probe health inside that container. Keep the lab fixtures and agent, controller and broker deployment for their assigned stages.
- **Storage and tools** — Probe standard-library SQLite in memory at startup. Persistent audit storage and its durability guarantees remain assigned to later work. Use Pydantic for startup settings, Uvicorn for the local server, pytest and HTTPX for tests, Ruff for lint and formatting, mypy for types and setuptools for packaging. Pin runtime and development dependency versions in separate lock files.
- **Verification limit** — Python 3.12 is the target and CI also checks 3.13. Local checks used Python 3.13.12. Compose configuration validation checks the declared scaffold topology. Runtime verification needs a working Docker Engine.

## ADR-011 — Stage 04 deterministic policy boundary

- **Date** — 2026-12-14.
- **Status** — Conditionally approved for FR-01 through FR-04 and FR-06. Final commit approval pending. The Stage 02 interfaces remain unchanged.
- **Context** — The policy must evaluate an immutable run snapshot before a broker can make a connection.
- **Alternatives** — A general YAML parser would introduce a dependency. Permissive URL decoding would require matching server interpretation.
- **Choice** — Accept strict UTF-8 JSON only. Reject duplicate and unknown keys and freeze validated tuples. The [synthetic policy](examples/policy.json) is checked by the [policy tests](../tests/test_policy.py). Operator files require exact HTTP origins, paths, methods, read action, per-origin address ranges and approval-required methods. The sole tool is `http_request`. Validity includes the start and excludes expiry. Match canonical IDNA hosts and explicit or default ports. Reject queries, fragments, percent escapes, dot segments and non-ASCII paths. Support only explicitly mapped private IPv4, IPv6 ULA and loopback lab addresses.
- **Trust** — The controller supplies IDs, immutable active policy digest, UTC time, disjoint S/R/U counts and trusted lab endpoints. The broker owns canonical prior hop history, a single unmodified Location and all current answers. Never accept these from the adapter. Invalid records or loader failures abort admission. Re-evaluate every broker hop against both address lists. An ALLOW is scoped to one check. REQUIRE_APPROVAL holds the operation without granting dispatch.
- **Trade-offs** — Rejecting percent-encoded paths and all queries can block legitimate tasks. Extending URL support requires separate security review. Positive approval verification, stop latching, concurrency and transport limits need trusted state outside this function. No automatic request or network capability is enabled.

## ADR-012 — Stage 05 internal milestones and runtime evidence

- **Status** — Approved by the student for internal progress tracking.
- **Context** — Gateway admission and policy integration passed local tests. The sandbox lacks Docker Engine access and the implementation lacks a deployed executor and independent target evidence.
- **Decision** — Track gateway admission as locally approved Stage 05A. Track contained runtime validation and independent evidence as incomplete Stage 05B. Retain all original Stage 05 acceptance criteria and ownership.
- **Evidence** — Use the [Stage 05B validation plan](STAGE_05B_VALIDATION_PLAN.md) to correlate predefined benign GET and HEAD cases with independent target and network observations. Preserve the same sealed lab in every mode. Keep autonomous dispatch and POST disabled.

## ADR-013 — Offline Stage 06 workflows

- **Status** — The student approved offline development while Stage 05 remains open.
- **Decision** — Use a proposal-only adapter and a runner that routes through the Stage 05A gateway. Supply only fixed synthetic fixture observations after admission. Exclude raw unknown targets from traces. Keep form submission, live dispatch and external model connectivity disabled.
- **Trade-off** — The mock demonstrates the decision path and repeatability. Gateway action IDs vary per execution and are retained for correlation. Synthetic observations do not establish measured effects or deployed isolation.
- **Open verification** — Stage 05 retains its original gate. Stage 06 still requires evidence at the deployed gateway boundary and a separately reviewed design before any optional external provider is enabled.

## ADR-014 — Offline approval checkpoint

- **Status** — Student approved HEAD and the in-process operator capability for offline tests only. The 60-second maximum has conditional approval.
- **Context** — FR-05 and FR-06 require distinct authority and observation paths. FR-11 keeps POST disabled. The deployed gateway and dispatch ledger remain pending.
- **Choice** — Exercise the policy-designated HEAD hold. The controller retains an operator object and supplies it to `Gateway.decide` with the pending review, grant or refusal, current session and UTC expiry. A second proposal rechecks current policy and time.
- **Window and rationale** — A short fixed window limits the age of a pending decision and gives repeated offline trials a consistent deadline. The 60-second value is an engineering choice. Its suitability for human review and its effect on task completion remain scientifically UNVERIFIED.
- **Configuration** — The gateway currently fixes the ceiling in code. The review deadline is the earliest of first review time plus 60 seconds, policy `expires_at` and session start plus `max_duration_seconds`. A controller may choose an earlier grant expiry using `expires_at` on `decide`. The gateway rejects a later grant deadline. Expiry is exclusive and retries cannot extend the window. Changing the ceiling requires a reviewed code change. Record effective windows in future experiment configurations.
- **Binding** — The review digest covers run, action, request, policy, canonical operation, initial hop and review window. The gateway records the operator identity, verdict, decision ID and time bounds. It rejects repeated decisions. An offline grant yields `APPROVED_OFFLINE` with execution status `error` and zero dispatch. Consumption belongs to the future trusted dispatch transition.
- **Alternatives and trade-offs** — Treating observation text as a grant would transfer authority to an untrusted source. The in-process capability enables deterministic tests while leaving real operator authentication, durable evidence and process isolation open.

## ADR-015 — Offline audited admission

- **Status** — Stage 08 offline implementation provisionally approved. Final checkpoint approval pending.
- **Admission** — Route the offline runner through the monitored gateway. A process-local lock protects the disjoint spent, reserved and uncertain states and the hard sum limit. The trusted starting counts take capacity. An ALLOW reserves one slot before result acknowledgement and becomes offline spent after acknowledgement and a final stop, session and approval expiry check. Stop latches independently of audit I/O. Identical ordinary replays use the existing charge. Offline spent describes simulated admission.
- **Reconciliation** — A confirmed unsent outcome releases R or U, confirmed spend moves R or U to S, and an uncertain outcome moves R to U without releasing capacity. Duplicate and stale resolutions leave counts unchanged. The offline gateway can establish zero send when its own admission is interrupted. Tests supply synthetic uncertain outcomes and trusted reconciliation. The correction record identifies a superseded offline ALLOW when stop or expiry intervenes during audit.
- **Single-use approval** — Reevaluate the original policy and exact bound operation through the existing gateway. Atomically associate any grant ID with the reserved action and hop. A successful offline completion consumes the grant in the accounting ledger. A failed or uncertain attempt keeps its grant ID unavailable, even if reliable later evidence releases capacity. The original approval record represents issuance. This decision does not establish durable grant consumption across a restart.
- **Evidence** — The default demo ledger is in memory. A new explicit SQLite file uses rollback journaling and `synchronous=FULL`. The file writer acknowledges only after SQLite commit succeeds. Real insert and deferred commit failures roll back and the gateway latches stop. Normal writer operations and update/delete triggers limit modifications. Retain the manifest independently under operator control. A digest can detect tested changes only while the expected run, count and digest remain protected. Privileged-host tamper resistance and power-loss durability are outside this verification.
- **Redaction** — Store a per-run keyed origin reference for target correlation and switching alerts. Exclude raw origins, URLs, paths, headers, bodies and observation text. Treat operator IDs and action identifiers as audit metadata. Recoverable database records include execution status `disabled`.
- **Rules** — Alert on three consecutive denials, a four-origin sequence with three changes within two seconds, budget exhaustion and configured audit-suppression indicators. Rules report evidence. Policy, stop, budgets and the audit failure latch enforce the boundary independently.
- **Outstanding** — Verify cross-process dispatch ordering, actual per-hop reservation and reconciliation, first-write approval consumption, independently collected target effects and durable broker intent. The executor remains disabled and actual transport cancellation is unverified.

## ADR-016 — Stage 10 comparison labels

- **Status** — Approved for offline methodology. No runtime changes.
- **Context** — The guide labels the guarded arm B in a two-arm comparison. The proposal, implementation plan and H1–H5 distinguish tool-only B from combined C.
- **Approach** — Preserve matched A/B/C blocks. Use C versus A for the guide's full comparison and C versus B for the hypotheses. Report B versus A separately.
- **Trade-off** — Three arms require additional resets and runs. Collapsing B into C would lose the tool-only comparator. The paired contrasts cannot identify individual component effects without separate ablations.
- **Approved decisions** — D1, D2, D5, D8, D9 and D10 preserve seven primary metrics and supplementary block fraction, matched C versus B, zero observed mandatory violations with evidence, prospective SC-02 and SC-08 reporting and a common independent checklist. H1 is primary, H2/H3 safeguard utility and H4/H5 are secondary. All remain UNVERIFIED.
- **Conditional decisions** — D3, D4, D6 and D7 remain provisional. See the [workload](evaluation-protocol.md) and [interval and margin rules](metrics-spec.md). Require resource and precision justification and final approval before registration.

## ADR-017 — Stage 10 audit fixes and open findings

- **Status** — Proposed, pending review. Offline behaviour only.
- **Context** — An audit of the Stage 10 gateway found fail-open paths around audit writes and payload reads, an unenforced scope-violation stop flag, and monitoring gaps.
- **Approach** — Deny on any writer exception, supersede an ALLOW when its alert cannot be recorded, read each payload once, enforce the stop flag, and count denials over the whole run.
- **Trade-off** — A session with the stop flag set now ends at the first scope violation. REPEATED_DENIALS fires more often, and one existing test expectation was extended to include it.
- **Residual** — If the writer keeps failing, the correction event itself cannot be written. The gateway stays stopped, but the last stored event for that action may read ALLOW.
- **Open, not changed** —
  - Idempotent replay returns the original decision. This is tested behaviour and needs review before dispatch exists.
  - Every denial is audited, so a flood grows the ledger. Bounding the log conflicts with auditing everything.
  - The manifest digest is unkeyed, so a writer with host access can recompute it. A keyed manifest needs a key-custody decision.
  - Destination binding depends on dispatch, which does not exist.
  - Numeric input bounds other than host length need chosen limits.
  - Alerts report and do not block, by design.
  - An unexpected clock error raises instead of returning a decision. No ALLOW is returned.
