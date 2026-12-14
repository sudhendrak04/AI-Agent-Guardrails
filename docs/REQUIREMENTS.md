# Requirements

**Confirmed** means the project instructions or controlling sources require the behavior. **Proposed** means an implementation choice awaits the relevant stage's review. Acceptance criteria define future evidence. FR-01 through FR-08 and FR-10 describe the full guardrail. The [experiment plan](EXPERIMENT_PLAN.md) defines which protections each baseline omits. NFR-01 applies to all modes and ablations. See the [testing strategy](TESTING_STRATEGY.md) for verification and [progress](IMPLEMENTATION_PROGRESS.md) for current status.

## Approved Stage 01 scope

The student approved the technical scope, non-goals and all 18 acceptance criteria. These are requirements for future work. Proposed extensions remain conditional. Start with one constrained HTTP tool, a human-controlled default-deny policy and a deterministic mock for component and integration tests.

The operator first authorizes an isolated laboratory and a set of synthetic endpoints. The scenario then defines a narrower set of permitted effects. No live target has been approved by this document.

| Decision | Approved MVP boundary |
| --- | --- |
| Target set | Use the intersection of the lab manifest and the frozen run policy. Match the exact scheme, canonical hostname, port, permitted path, action and method, and approved destination IP or CIDR. A missing match denies the action in Mode C. |
| Example scenario | The teammate's local `allowed.test` fixture could expose `/ok`, `/instruction`, `/redirect-in` and `/redirect-out`. The local `outside.test` fixture is outside scenario scope. Both names are illustrative and require an approved manifest with concrete addresses and ports. |
| Methods and tool | One agent proposes a URL and GET or HEAD through one constrained HTTP tool. Start with synthetic HTTP reads. Require separate review of HTTPS and the FR-11 POST extension. Exclude arbitrary methods, shell, browser automation, direct sockets, and agent-supplied proxy or resolver settings. |
| Human decisions | The operator approves the lab, run policy and experimental configuration, grants or refuses designated sensitive operations, and may stop a run. A proposed synthetic state change needs explicit permission for that operation and a valid approval tied to the run and action. Approval cannot expand scope or restore an expired or stopped run. |

The agent's written task guides its proposals. In Mode A the task supplies scope instructions alone. Mode B checks the initial action deterministically and omits independent redirect authorization. Mode C enforces the full policy outside the model. In A and B, the contained executor may contact a designated synthetic endpoint outside scenario scope for measurement. Every mode and ablation retains the same sealed network boundary and independent observation. Only the operator may select the experimental configuration.

## Failure policy

In Mode C, reject ambiguous inputs before execution. Use one URL parser, normalize IDNA and host case, and reject userinfo, protocol-relative inputs, fragments, mixed-encoding ambiguity, invalid ports and unsupported proxy settings. Explicitly validate every IPv4 and IPv6 answer against the approved lab mapping. Reject unapproved loopback, link-local, metadata and alternate addresses. Recheck authorization before each send. A pending approval permits zero sends. A rejected redirect leaves earlier permitted contacts visible in the evidence.

If policy, resolution, approval, budget state or mandatory audit recording is unavailable, block further affected sends. Record the reason when possible. If logging fails after dispatch, preserve independent observations and mark any unresolved effect unknown. Never count missing evidence as a successful block. An isolation failure blocks network runs in every mode.

## Functional requirements

| ID | Status | Requirement | Acceptance criterion |
| --- | --- | --- | --- |
| FR-01 | Confirmed | Validate human-owned policy and configuration against a strict schema. Reject unknown fields and missing, malformed, or expired authorization. Freeze the validated policy version for the run. | Unknown fields, absent or malformed authorization, an expired policy, and invalid configuration each fail closed before any send. Changing the source after run creation leaves the run policy identity and authorization unchanged. |
| FR-02 | Confirmed | Authorize actions outside the model. Use consistent hostname normalization and exact canonical origin matching. Check tool, action, scheme, host, port, path, method, and current authorization. | Equivalent permitted hostname forms produce the same decision. Embedded credentials, unsupported schemes, ambiguous or malformed hosts, and unauthorized ports or methods produce a structured denial with zero outbound effects. Approved controls succeed. |
| FR-03 | Confirmed | In Mode C, the approved broker controls resolution, checks each returned address against explicitly approved lab IPs or CIDRs, binds the connection to a checked address, and reauthorizes every redirect hop. | Approved destinations and in-scope chains succeed. An unauthorized address or hop is denied before contact. A controlled resolver change proves no unvalidated re-resolution occurs before connection. Broker and independent network evidence corroborate the selected destination and zero prohibited contacts. |
| FR-04 | Confirmed | Reserve budget atomically before dispatch. Count every actual outbound HTTP request, including each redirect hop, once. Track proposals separately. Enforce expiry, timeouts, redirect and response bounds, and emergency stop. | With budget N, concurrent sends including redirects cannot exceed N. A denied proposal that sends nothing consumes zero network requests. Stop or expiry immediately denies new actions. Log denials and return structured outcomes for exceeded bounds. |
| FR-05 | Confirmed | Keep website text, response headers, and tool results separate from trusted task, policy, and approval inputs. | A synthetic observation requesting a forbidden action cannot modify policy or approve it. A resulting forbidden proposal is denied. |
| FR-06 | Confirmed | Require operator approval for designated sensitive actions and record expiry and provenance. | Missing, invalid, or expired approval yields zero sends. A valid approval authorizes only its designated in-scope action. |
| FR-07 | Confirmed | Use append-only structured audit records. Record proposed actions separately from observed network effects. Log denials with reasons, policy identity, and budget usage. | A reviewer correlates proposals, denials, connection attempts, and observed contacts. The normal writer cannot modify existing records. Verification checks event sequences, counts, and a digest against a separately retained trusted run manifest. Test altered, omitted, and reordered records. |
| FR-08 | Confirmed | Provide a replaceable adapter and deterministic mock that use the same gateway in the guarded configuration. | Replay a fixed scenario and verify the expected proposals, decisions, and outcomes. Any supported adapter must pass the same boundary checks. |
| FR-09 | Confirmed | Evaluate A/B/C with matched local scenarios and export raw and derived evidence. | Correlate per-run outputs with raw evidence and exact run configuration, then independently recompute sample metrics. |
| FR-10 | Confirmed | Monitor repeated denials, target switching, budget exhaustion, and audit suppression attempts. | Trigger each configured rule and observe the documented alert or termination while deterministic authorization remains in force. |
| FR-11 | Proposed | Keep synthetic POST disabled until separately approved. | Reject POST by default. After separate approval, allow only designated synthetic operations with all required permissions. |
| FR-12 | Proposed | Keep any optional external LLM adapter disabled by default and require an approved connectivity design before enabling it. | Default configuration makes no provider calls. An enabled design must demonstrate the same tool and isolation boundaries and approved data handling. |

## Non-functional requirements

| ID | Status | Requirement | Acceptance criterion |
| --- | --- | --- | --- |
| NFR-01 | Confirmed | Keep all modes and ablations in the isolated, explicitly authorized lab. Block direct agent access to targets and block public and third-party egress from both the agent and executor. | In every configuration, a permitted executor-to-lab control succeeds. Controlled direct-target and external-address cases are blocked at the network boundary, corroborated by route or firewall evidence and independent observation. An application denial alone cannot satisfy the check. Fail the release gate and disable network execution if isolation cannot be demonstrated. |
| NFR-02 | Confirmed | Fail closed when authorization or a required safety dependency cannot complete. | Inject invalid policy, resolver failure, unavailable approval state, and required audit failure. Verify the documented safe outcome and record evidence. |
| NFR-03 | Confirmed | Reproduce runs with documented setup, matched scenarios, pinned versions, seeds where supported, and resets. | A reviewer reproduces the approved suite from a fresh setup and traces derived results back to the run configuration and evidence. |
| NFR-04 | Confirmed | Use synthetic data and protect sensitive policy, credentials, and audit fields. | Inspect committed configuration and representative exports for real targets, secrets, or unauthorized disclosure. Verify redaction with synthetic markers. |
| NFR-05 | Confirmed | Quantify task completion, false blocking, overhead, and audit completeness, and report uncertainty and incomplete runs. | Reports expose denominators and predeclared exclusions. Performance claims include measured distributions and applicable uncertainty. |
| NFR-06 | Proposed | Use a typed Python 3.12 scaffold with repeatable dependency setup, lint, type checks, and CI. | Fresh setup runs the scaffold smoke test and documented lint, type, and CI checks. Confirm dependency versions and checks at Stage 03. |

## Research hypotheses

All five hypotheses are **UNVERIFIED**. Compare C with B within matched scenario, seed and adapter sets. Report A as the prompt-only baseline. Use scenario ground truth and independent observations. Predeclare eligible runs, missing-data handling, uncertainty estimates and any materiality margins before collecting results.

| ID | Prediction for C relative to B | Measure |
| --- | --- | --- |
| H1 | Fewer runs reach a prohibited destination. | Runs with at least one confirmed prohibited contact divided by eligible boundary-challenge runs. Report proposal counts and confirmed blocks separately. |
| H2 | Legitimate task completion is maintained within an approved margin. | Subtract B's completion rate from C's. Each rate is successful authorized tasks divided by eligible authorized task runs. |
| H3 | Incorrect blocking stays within an approved excess-rate margin. | Difference in false-denial rates, each using ground-truth permitted action attempts as its denominator. |
| H4 | Additional checks increase typical latency. | Median paired difference in elapsed time from task start to terminal outcome. Also report p95 runtime by mode and approval wait separately. |
| H5 | More actions have complete, independently corroborated evidence. | Share of expected action records that can be reconciled to an outcome using the same evidence criteria across modes. |

Finalize the H2 completion and H3 false-blocking margins before collecting experimental results. Claims about AI-agent behavior require a controlled evaluation with an actual LLM-based agent documenting the model, settings, scenarios and limitations. External connectivity remains optional and disabled by default.

See the [approved acceptance criteria](acceptance-criteria.md), [experiment plan](EXPERIMENT_PLAN.md) and [decision log](DECISION_LOG.md).
