# Stage 02 interface contracts

Approved under the [architecture](ARCHITECTURE.md) and [Stage 01 acceptance criteria](acceptance-criteria.md). The operations below describe Mode C unless a baseline is specified. Runtime behavior remains UNVERIFIED pending independent tests.

All modes use the same sealed lab, mandatory transport gateway, constrained executor, operator stop and independent observations. Mode A uses written instructions alone for scenario scope. Mode B authorizes the initial action deterministically and omits independent scenario checks on redirects. Mode C requires deterministic action authorization, independent destination and redirect checks, session budgets and durable auditing. Every mode enforces the lab manifest on every hop and blocks public and third-party access. A and B can reach designated synthetic out-of-scenario endpoints only through the lab executor. Record the absence of a scenario check as a coverage attribute. Never fabricate an ALLOW for an omitted check.

## Ownership and messages

Use strict versioned records with unknown fields rejected, UUID identifiers, UTC timestamps and nonnegative integer counters. Durations use milliseconds and sizes use bytes. Nullable evidence fields mean unavailable or inapplicable. Every denial includes a reason. The controller supplies trusted run context from the authenticated channel.

| Record and owner | Required data and constraints |
| --- | --- |
| Run manifest, runner | Run ID, engagement ID, scenario ID, reset ID, seed if supported, mode A/B/C, configuration and software versions, policy digest, lab manifest digest, start time, expiry, adapter and model settings where applicable. Freeze before the first action. |
| Evidence manifest, trusted writer at close | Run ID, export digest, event count, expected sequence range and any known gaps. Store separately from the export under independent access control. The startup manifest stays frozen. |
| Policy, human operator | Version, validity window, exact allowed origins, paths, methods, action types, approved IPs or CIDRs per host, approval rules, request and redirect limits, duration, timeout, concurrency and response limits. Reject invalid ranges or missing authorization. |
| Action, gateway | Adapter supplies a request ID, tool name, action type, GET or HEAD and URL. Gateway assigns action ID and binds the run ID. No caller-provided mode, approval, target IP, headers, body or network options. |
| Decision, evaluator | Action ID, hop index starting at zero, policy version and digest, canonical target if valid, outcome, reason code and decision time. Record the decision stage so an initial ALLOW and a later hop DENY coexist. |
| Approval, operator | Approval ID, run and action IDs, digest of exact canonical operation including hop and policy digest, operator identity, grant or refusal, issue and expiry times, consumption state. |
| Reservation, controller | Run ID, action ID, hop index, unique reservation ID, selected approved address, deadline and state. Only the designated broker may consume it once. A dispatch grant is bound to this record, the frozen policy digest and the exact operation. |
| Hop evidence, broker and controller | Key by run, action and hop. Store reservation ID if issued, dispatch state (unsent, reserved, dispatched or uncertain), first accepted byte time if known, terminal disposition (completed, cancelled or failed) when settled, cancellation request time, reason, evidence source and sequence. Append any correction as a linked reconciliation event. |
| Result, broker via gateway | Action ID, status (ok, pending, denied or error), bounded redacted observation, optional response status, byte count, redirect trace, last checked destination, reason and observed effect per hop (yes, no or unknown). Pending and error describe execution state. Cancellation returns an error with its reason and prior hop history. |
| Audit event, trusted writer | Run and engagement IDs, sequence, event ID, timestamp, mode, policy digest, action and hop IDs where applicable, source, event type, sanitized target, resolved and attempted address, verdict, reason, connection attempt, send state, observed response, budget counters and stop reason as applicable. |

## Operations and decisions

| Caller and operation | Contract |
| --- | --- |
| Controller — `load_policy(path) -> Policy` | Validate the operator-owned file, reject unknown fields and supply the validated policy to startup. |
| Runner — `start(manifest, policy)` | Verify operator authority, lab isolation evidence, reset, strict configuration, active window and audit readiness. Freeze the effective policy and manifest with their digests. Refuse startup on failure. |
| Adapter — `propose(request) -> Result` | Gateway records a proposal once per run and request ID. An identical retry returns the existing pending or terminal result. Reject a changed payload under an existing ID. Never replay a send after an ambiguous timeout. |
| Gateway or broker — `authorize(action, hop, session) -> Decision` | Deterministic evaluator checks the active run, stop, expiry, canonical scope, operation and applicable approval rules. Broker additionally validates all resolved addresses before dispatch. |
| Operator — `decide(approval)` | Verify provenance and binding. On grant, re-evaluate the exact operation against current state. Bind the approval exclusively to this hop and consume it on dispatch. Refusal, stale or mismatched approval terminates the attempt. An uncertain write prevents approval reuse. |
| Gateway — `fetch(handle) -> Result` | Broker verifies the authenticated controller, run, action digest and one-use handle. Execute the hop protocol below. Return only a bounded observation and evidence references. |
| Broker — `reserve / beginDispatch / finalize` | Controller serializes admission with stop, atomically reserves capacity, and reconciles each hop once. Duplicate finalization cannot double-charge. Conflicting events halt dispatch for review. |
| Operator or monitor — `stop(run, reason)` | Latch stop even if the ledger fails. Return the stop sequence or an explicit failure. A repeated stop keeps the first stop in force. A stopped run cannot resume. |
| Trusted writer — `record(event) -> event_id` | Append redacted structured events in run order and acknowledge durable writes. A monitor reads the stream, flags repeated denials, rapid switching, budget exhaustion or audit suppression, and can alert or stop. |
| Runner — `close(run)` | Stop admission, reconcile outstanding work and seal the export with its evidence manifest. Compare with independent lab traces and flag incomplete runs. The runner cannot submit network requests on behalf of the agent. |

| Outcome | Meaning and next step |
| --- | --- |
| DENY | Default on a failed or indeterminate mandatory check. Record the reason and terminate the affected operation before the denied send. |
| REQUIRE_APPROVAL | An otherwise eligible operation needs a human decision. Hold without a reservation or send. Expiry or refusal yields DENY. |
| ALLOW | The current check passed for the exact action or hop. Destination validation, capacity, durable intent and the final stop check must still succeed before dispatch. |

Denial takes precedence over approval. Example reason codes include POLICY_EXPIRED, STOPPED, METHOD_NOT_ALLOWED, HOST_NOT_ALLOWED, PORT_NOT_ALLOWED, IP_NOT_ALLOWED, DNS_UNRESOLVED, REDIRECT_OUT_OF_SCOPE, APPROVAL_EXPIRED, REQUEST_BUDGET_EXHAUSTED and AUDIT_UNAVAILABLE. Record transport errors separately. A connection error alone cannot establish a policy denial.

## Hop protocol and destination safety

1. Parse with the same canonicalizer at the gateway and broker. Apply the [failure policy](REQUIREMENTS.md). The initial contract permits only HTTP GET/HEAD. Reject malformed inputs, unsupported protocols and ambiguous encodings.
2. The broker resolves through the lab resolver. Reject empty, timed-out or mixed unapproved answers. Validate every IPv4 and IPv6 answer against the lab manifest and, in C, the frozen scenario policy. Block implicit access to loopback, private, link-local and metadata destinations. Only explicitly authorized synthetic lab endpoints can qualify. Real infrastructure stays unreachable.
3. In C, complete the hop decision and any required approval, then reserve capacity atomically. Require durable authorization and connection intent before opening the target connection. In every mode check stop, expiry and lab safety limits before connecting. Bind the connection to a validated IP with the approved host identity. Disable automatic redirects, implicit retries, ambient proxies and downstream hostname lookups. A peer mismatch closes the connection and halts the hop.
4. In C, persist the send intent before the final dispatch transition. Check stop, expiry and the grant again at the first write. Bound connection and response time by the remaining run deadline. Bound response bytes and redact sensitive fields before release.
5. Resolve a supported redirect relative to the current URL. Reject missing or ambiguous locations, cycles and exceeded limits. Repeat the protocol for each next hop. Preserve already observed contacts even when a later hop fails.

## Atomic accounting and cancellation

For each request identified by run, action and hop, S, R and U are mutually exclusive. Store one authoritative accounting state per request. Atomically replace the old state and update all affected counters together. A request outside these three states consumes no capacity. Reject stale transitions and treat duplicate reports idempotently. Reconciliation must preserve the charge when moving U to S and release it only on reliable proof of zero dispatch.

Use one authoritative session per run. Count actions by unique run and action ID and requests by unique run, action and hop. A redirect creates a new request under the existing action. Record observations in all modes and enforce the scenario budget in C.

| Measure | Counting rule |
| --- | --- |
| Proposed actions | Count a new proposal once, including later denials and requests awaiting approval. |
| Authorized actions | Count once at the first affirmative initial-action decision, including one reached after human approval. A later reservation failure or hop denial preserves that decision. Mode A has no such verdict. |
| Reserved requests (R) | Hold one slot per admitted hop until its dispatch state is resolved. A reservation or grant alone establishes no send. |
| Actually dispatched requests (S) | Charge once at the first positive acceptance of HTTP request bytes by the broker's outbound transport, including a partial write. Count each redirect request separately. DNS, connection establishment and intent alone do not qualify. |
| Completed requests | Count a dispatched hop once when its full response has been received, including redirects and HTTP error responses. Keep the original charge. |
| Cancelled requests | Count a hop once when cancellation wins the terminal transition. A cancellation signal alone is insufficient. Record the dispatch state independently. |
| Uncertain dispatch (U) | Retain one budget charge when a write may have occurred and the evidence cannot establish whether any bytes were accepted. Exclude this hop from confirmed sends until resolved. |

Before adding one reservation require **S + R + U < N** and an available concurrency slot in the same atomic transition. The invariant is **S + R + U ≤ N**. Completion and cancellation describe outcomes and add no charges. Track concurrency separately from the cumulative budget. Hold the concurrency slot from reservation through transport closure or confirmed completion. If closure cannot be established, stop admission. At budget exhaustion deny the next hop before connection.

The controller and broker must share a per-run ordering mechanism across their process boundary. A grant permits an attempt. The broker checks the stop latch, expiry, audit health, authorization and unused grant under the same exclusion as stop and performs the first nonblocking write in that critical section. The ordering point for stop is the latch transition. If stop wins, invalidate even previously issued grants. If the write wins, transfer R to S on positive acceptance. On zero progress, release the lock, retain R and recheck before any further attempt. Never hold the lock while waiting for I/O or audit persistence. Loss of synchronization stops admission and unresolved writes become U.

After stop, reject new proposals immediately, invalidate pending approvals, prevent further broker writes and cancel open transports on a best-effort basis. A redirect requires a fresh admission even if its response arrived before stop. For completion racing cancellation, the first terminal transition wins. Preserve later evidence without counting a second terminal outcome. Already dispatched effects may persist.

| State at stop or expiry | Required outcome |
| --- | --- |
| New, evaluating or awaiting approval | Reject immediately. Pending grants become invalid. |
| Reserved, including a connection opened before HTTP dispatch | Cancel, close any connection, record any connection attempt and release the slot once zero send is established. |
| First write attempted, byte acceptance uncertain | Signal cancellation, close transport and move R to U. Record the evidence gap, suppress replay and retain the charge. |
| Request sent, response pending or partial | Keep one charge, cancel the read and retain observed metadata. Record cancellation and any partial effect. |
| Redirect awaiting next hop | Preserve earlier charges and reject the next hop. |

Use atomic, idempotent reconciliation by reservation ID. Move U to S on proof of dispatch, retaining the same charge. Release R or U unused only after the grant is invalidated and trusted evidence proves zero accepted bytes, such as a confirmed cancellation before any write. An empty target log, missing acknowledgement or timeout alone cannot prove this. Retain U indefinitely if unresolved. A confirmed dispatch with unknown delivery stays in S with effect unknown. A crash or loss of controller authority halts the run.

## Failure and evidence boundaries

Before enabling Mode C, document the audit store's persistence boundary, covered failure conditions and recovery procedure. A mandatory acknowledgement requires confirmation that the specific event has crossed that boundary and is recoverable under the documented guarantee. In-memory queue insertion alone cannot satisfy this requirement. If persistence is uncertain, apply the audit failure policy below.

Use an append-only event stream and a separately protected manifest with count, sequence range and digest. Keep proposal, decision, connection, HTTP send and independently observed effect distinct. Use a trusted monotonic clock for elapsed limits and UTC for policy validity. Deny if required time or authorization state is unreliable.

In Mode C, require the writer's durable acknowledgement of the proposal, decision and any approval before handing a protected action to the broker. Require acknowledged intent for each connection and send. A missing, failed or ambiguous acknowledgement blocks the affected operation, latches stop and reports AUDIT_UNAVAILABLE through the operator channel. If a write may have occurred, cancel in-flight work, reconcile S/R/U and mark the run incomplete. Never repeat a send to recover an audit entry.

When possible append a failure event to an available trusted sink with run, action, hop, time, failed operation and last acknowledged sequence. If unavailable, surface the gap to the operator and record it during reconciliation when possible. Preserve the original gap. Tag agent claims, broker observations and independent lab evidence separately. An agent report cannot establish a send or contact. A digest comparison depends on the integrity of the separately retained manifest.

The deterministic mock is the initial adapter. External LLM connectivity, HTTPS and synthetic POST remain disabled pending separate design or authorization. Live-agent claims require controlled actual LLM evidence under the [experiment plan](EXPERIMENT_PLAN.md).
