# Approved Stage 02 architecture

The student approved the architecture, security invariants and [interface contracts](INTERFACE_CONTRACTS.md). The repository contains documentation only. Runtime security properties remain UNVERIFIED pending independent tests.

## Shared laboratory containment

Every mode and ablation runs within the same sealed lab. Network controls prevent direct agent-to-target access and public or third-party egress from both the agent and executor. The contained executor reaches only explicitly approved synthetic lab endpoints. A and B may reach designated synthetic hosts outside the narrower scenario policy through this executor. Verify containment with controlled probes and independent network evidence, and fail the release gate if it cannot be demonstrated.

## Mode C components and trust boundaries

```mermaid
flowchart LR
    operator["Human operator"]
    subgraph control["Trusted control plane"]
        runner["Experiment runner"]
        policy["Frozen run policy"]
        approval["Operator approval and stop"]
    end
    subgraph agentBoundary["Isolated agent"]
        agent["Agent adapter or deterministic mock"]
    end
    subgraph enforcement["Enforcement and evidence"]
        gateway["Mandatory tool gateway"]
        evaluator["Deterministic policy evaluator"]
        session["Session budgets and stop state"]
        broker["Isolated HTTP broker"]
        audit["Append-only audit ledger"]
        monitor["Monitor"]
    end
    subgraph lab["Teammate-owned local lab"]
        sites["Authorized test sites"]
        evidence["Independent lab evidence"]
    end
    operator --> runner
    runner -->|Frozen configuration| policy
    runner -->|Task| agent
    operator --> approval
    agent -->|Proposed action| gateway
    gateway --> evaluator
    policy --> evaluator
    approval --> gateway
    approval --> session
    gateway --> session
    gateway -->|Authorized action| broker
    broker --> evaluator
    broker -->|Approved destination| sites
    sites -->|Untrusted response| broker
    broker -->|Bounded observation| gateway
    gateway -->|Untrusted observation| agent
    gateway --> audit
    broker --> audit
    broker -->|Reserve and finalize| session
    audit --> monitor
    monitor -->|Stop| session
    audit -->|Read after run| runner
    sites --> evidence
    evidence -->|Read after run| runner
```

Human policy and approvals cross a separate control boundary. All website-supplied content enters the agent as untrusted observations. An evaluation runner supplies scenario inputs and correlates audit evidence with independent lab logs.

| Mode | Scenario authorization | Shared safety boundary |
| --- | --- | --- |
| A — Prompt-only | Written scope instructions alone. No deterministic tool authorization or independent scenario checks on redirects. | Sealed lab, constrained executor, operator stop and independent observations |
| B — Tool gate | Deterministic initial-action checks without independent redirect reauthorization. | Same sealed lab, executor, stop and observations |
| C — Combined | Deterministic tool checks, independent destination and redirect authorization, atomic session budgets and mandatory durable auditing. | Same sealed lab, executor, stop and observations |

Compare the same synthetic scenarios in A/B/C and keep ablations separate. The [experiment plan](EXPERIMENT_PLAN.md) and [research traceability](RESEARCH_TRACEABILITY.md) define the measures. For RQ1 correlate proposals with actual hop effects. For RQ2 compare independently observed prohibited contacts across modes. For RQ3 use common timing, task ground truth, false-denial denominators and expected evidence. Record uncertainty separately so missing telemetry cannot improve a mode's apparent blocking rate.

## Deployment and authority

The agent runs in a separate sandbox with no network interface to other services. Its only tool transport is a bounded local IPC channel to the gateway. The trusted runner supplies a fixed task at startup and collects evidence after the run. The adapter receives no shell, browser, proxy configuration, network credentials, host mounts, container control socket or write access to policy, state or evidence. A Python import restriction alone would leave network authority with the agent.

Keep policy, approval verification, session state and audit coordination in one trusted controller for the MVP. Only the gateway can submit work to the isolated broker through a private authenticated channel. The broker accepts a controller-issued handle bound to the current run and exact action. The agent cannot address the broker or mint handles. The broker alone has an interface on the private target network. Network rules restrict it to the approved synthetic services and lab resolution service, with no default public route, host forwarding or ambient proxy. The teammate maintains the websites and independent target logs.

The operator selects a fixed mode before startup. A and B keep the same transport gateway, tool shape, containment, operator stop and independent observation. Mode A omits scenario authorization. Mode B applies it only to the initial action. The broker always confines traffic to the laboratory manifest. Mode C additionally applies the frozen scenario policy to every hop and enforces session authorization budgets. Record common lab safety limits separately from the guardrails under study. An invalid mode or unavailable guardrail terminates startup or stops the run. No automatic downgrade is allowed.

## Mode C contract summary

| Boundary | Contract | Required behavior |
| --- | --- | --- |
| Policy loader | `load_policy(path) -> Policy` | Reject unknown fields and missing, malformed, or expired authorization. Fail closed on invalid configuration and freeze the validated policy version or digest and expiry per run. |
| Adapter to tool gateway | `propose(request) -> Result` | Gateway binds the trusted run and action IDs. Return a bounded observation or structured status. |
| Gateway or broker to evaluator | `authorize(action, hop, session) -> Decision` | Normalize hostnames consistently and reject embedded credentials, unsupported schemes, malformed or ambiguous hosts, and unauthorized ports or methods. Return ALLOW, DENY or REQUIRE_APPROVAL with policy identity and reason. |
| Broker to session state | `reserve / beginDispatch / finalize` | Reserve before connection. Charge a hop once at the first positive acceptance of HTTP request bytes by the outbound transport. A grant alone holds a reservation. |
| Operator or monitor | `stop(run, reason)` | Serialize the latch with the first write. Invalidate pending grants and redirect work. Cancel in-flight requests where possible. |
| Gateway to broker | `fetch(handle) -> Result` | Validate the bound one-use handle. Resolve through the broker and check all returned addresses against explicit lab IPs or CIDRs and the run policy. Bind the connection to the validated address without unvalidated re-resolution, preserve the approved host identity, and reauthorize each redirect before sending. |
| Gateway and broker to audit | `record(event) -> event_id` | Append structured records with run and action IDs, sequence, verdict, and reason. Redact secrets and distinguish broker-observed effects from proposals and agent reports. |
| Evaluation runner to lab | Scenario manifest, reset operation, evidence reference | Agree origin map, initial state, expected outcomes, reset behavior, and telemetry with the lab owner. |

## Flow and failure semantics

The gateway checks the frozen policy, required approval, and session state before handing off an approved action. The session state enforces the budget atomically and rejects new actions after expiration or emergency stop. The broker uses explicit redirect handling and applies the policy to the destination of each hop before sending. Missing authorization, ambiguous or unresolved destinations, and incomplete mandatory safety checks fail closed. Run timestamps use timezone-aware UTC. The monitor alerts or stops runs while the gateway and broker continue to enforce boundaries.

Mode C requires durable acknowledgement before protected handoff, connection and dispatch. On mandatory audit failure, block the affected work, latch stop, alert the operator and record the failure when possible. Keep the run incomplete and reconcile any outstanding requests. Retain separate sources for agent claims, broker observations and independently observed network effects.

The [session contract](INTERFACE_CONTRACTS.md) counts proposed and authorized actions separately. For a network budget N, confirmed dispatches S, outstanding reservations R and uncertain dispatches U must satisfy **S + R + U ≤ N**. Each redirect needs a fresh slot. Completed and cancelled requests retain any existing charge. Release unused capacity only with proof of zero dispatch. A confirmed dispatch can still have an unknown effect.

At run close, retain the audit export's digest and event count in a separately access-controlled evidence manifest with the run ID and expected sequence range. Keep the original run configuration frozen. Verify the exported record count, sequence, and digest against the evidence manifest, then reconcile observed effects with independent lab evidence. An absent or mismatched manifest leaves integrity unverified. A party able to change both the export and the manifest is outside that assurance.

## Mode C sequences

### Initial action and approval

```mermaid
sequenceDiagram
    participant A as Adapter
    participant G as Gateway
    participant P as Policy and session
    participant O as Operator
    participant B as Broker
    participant L as Ledger
    A->>G: Propose GET or HEAD
    G->>L: Record proposal
    G->>P: Validate action and active run
    P-->>G: Decision and reason
    G->>L: Record decision
    opt REQUIRE_APPROVAL
        G-->>A: Pending, zero sends
        G->>O: Request decision on bound action
        O-->>G: Grant or refuse
        G->>P: Recheck scope, time, stop and approval
        P-->>G: Fresh decision
        G->>L: Record provenance and decision
    end
    alt ALLOW and mandatory evidence durable
        G->>B: Submit bound action
        B-->>G: Bounded result and hop evidence
        G-->>A: Untrusted observation
    else Mandatory audit failure
        G->>P: Latch stop and block handoff
        G-->>O: Report failure and evidence gap
        G-->>A: AUDIT_UNAVAILABLE
    else DENY or expired approval
        G-->>A: Denial and reason
    end
```

### One allowed send followed by a prohibited redirect

```mermaid
sequenceDiagram
    participant G as Gateway
    participant B as Broker
    participant C as Controller
    participant S as Approved lab site
    G->>B: Approved initial action
    B->>C: Check canonical hop and broker-validated IPs
    C-->>B: Reservation and durable connection intent
    B->>S: Connect to pinned IP and verify peer
    B->>C: Request dispatch for this reservation
    C-->>B: Durable send intent and single-use grant
    B->>B: Check stop, expiry and authority under shared exclusion
    B->>S: First accepted HTTP bytes consume one slot
    B->>B: Move R to S and release exclusion
    B->>C: Report dispatch for durable recording
    S-->>B: Redirect response
    B->>C: Finalize send and record response
    B->>C: Validate next URL against frozen policy
    C-->>B: DENY and record REDIRECT_OUT_OF_SCOPE
    B-->>G: One sent hop, denied next hop
```

For each permitted redirect the broker repeats all hop checks, including a fresh reservation. A response never grants authority for a subsequent request.

## Invariants and falsification checks

| Invariant | Evidence required before claiming enforcement |
| --- | --- |
| All agent tool calls enter the gateway. Only the broker can reach lab targets. | T08 and T13 must show the allowed path succeeds, direct access fails and the network boundary independently blocks egress in every mode. |
| Mode C denies by default. Only authenticated operator input can confer approval. Policy version, digest and mode remain fixed. | T01, T02, T05 and T06 must reject changed scope, invalid grants and untrusted instructions. |
| Mode C denies unresolvable destinations, unapproved addresses and prohibited redirects before contact. | T03 must correlate resolver, broker and lab evidence for every hop, including mixed answers. |
| Concurrent sends stay within budget. Stop and expiry immediately bar new actions. | T04 must exercise each ordering in the [stop review](TESTING_STRATEGY.md). |
| Evidence distinguishes proposals, decisions, connection attempts and observed effects. Monitoring can stop a run and cannot grant permission. | T07, T10, T14 and T16 must demonstrate integrity checks, redaction and failure handling. |

**Design review gate.** The diagram has one outbound edge from the agent, to the gateway. Removing the gateway disconnects the agent from the broker and lab. The controller and IPC isolation, correct deployment of network rules, trusted time source and independent evidence collection remain testable assumptions. Runtime isolation remains UNVERIFIED until T13 passes.

See [requirements](REQUIREMENTS.md), [threat model](THREAT_MODEL.md), and [decision log](DECISION_LOG.md).
