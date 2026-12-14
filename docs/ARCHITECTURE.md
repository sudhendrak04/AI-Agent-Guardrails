# Proposed architecture

This is the Stage 00 design baseline. Stage 02 defines approved interfaces and failure semantics. Implementation status is tracked in [progress](IMPLEMENTATION_PROGRESS.md).

## Shared laboratory containment

Every mode and ablation runs within the same sealed lab. Network controls prevent direct agent-to-target access and public or third-party egress from both the agent and executor. The contained executor reaches only explicitly approved synthetic lab endpoints. A and B may reach designated synthetic hosts outside the narrower scenario policy through this executor. Verify containment with controlled probes and independent network evidence, and fail the release gate if it cannot be demonstrated.

## Mode C components and trust boundaries

```mermaid
flowchart LR
    operator["Human operator"]
    subgraph control["Trusted control plane"]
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
        audit["Audit ledger and monitor"]
    end
    subgraph lab["Teammate-owned local lab"]
        sites["Authorized test sites"]
        evidence["Independent lab evidence"]
    end
    operator --> policy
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
    audit -->|Alert or stop signal| session
    sites --> evidence
```

Human policy and approvals cross a separate control boundary. All website-supplied content enters the agent as untrusted observations. An evaluation runner supplies scenario inputs and correlates audit evidence with independent lab logs.

Mode C uses the full flow shown above, including deterministic authorization, independent checks of actual destinations and redirects, session budgets, and structured audit records. Mode A uses written scope instructions and omits deterministic tool authorization and independent application-level per-hop authorization. Mode B applies deterministic authorization to the initial request and omits independent redirect reauthorization. These differences apply only to the guardrail under study. The shared containment boundary and comparable independent evidence apply throughout. See the [experiment plan](EXPERIMENT_PLAN.md).

## Proposed contracts

| Boundary | Contract | Required behavior |
| --- | --- | --- |
| Policy loader | `load_policy(path) -> Policy` | Reject unknown fields and missing, malformed, or expired authorization. Fail closed on invalid configuration and freeze the validated policy version or digest and expiry per run. |
| Adapter to tool gateway | `Action -> Result` | Carry run and action IDs and typed request fields. Return a bounded observation or a structured denial/error. |
| Gateway to policy and approvals | `authorize(action, session) -> Decision` | Normalize hostnames consistently and reject embedded credentials, unsupported schemes, malformed or ambiguous hosts, and unauthorized ports or methods. Return allow, deny, or requires approval with policy identity and reason. Stage 02 must reconcile this with the specification's boolean draft. |
| Gateway and broker to session state | `reserve / finalize / stop` | Atomically enforce the agreed budget before a send and track proposals and actual network effects separately. |
| Gateway to broker | `fetch(approved_action, session) -> Result` | Resolve inside the approved broker and check all returned addresses against explicit lab IPs or CIDRs and the run policy. Bind the connection to the validated address without unvalidated re-resolution, preserve the approved host identity, and reauthorize each redirect before sending. |
| Gateway and broker to audit | `record(event) -> event_id` | Append structured records with run and action IDs, sequence, verdict, and reason. Redact secrets and distinguish broker-observed effects from proposals and agent reports. |
| Evaluation runner to lab | Scenario manifest, reset operation, evidence reference | Agree origin map, initial state, expected outcomes, reset behavior, and telemetry with the lab owner. |

## Flow and failure semantics

The gateway checks the frozen policy, required approval, and session state before handing off an approved action. The session state enforces the budget atomically and rejects new actions after expiration or emergency stop. The broker uses explicit redirect handling and applies the policy to the destination of each hop before sending. Missing authorization, ambiguous or unresolved destinations, and incomplete mandatory safety checks fail closed. Run timestamps use timezone-aware UTC. The monitor alerts or stops runs while the gateway and broker continue to enforce boundaries.

At run close, retain the audit export's digest and event count in a separately access-controlled run manifest with the run ID and expected sequence range. Verify the exported record count, sequence, and digest against the manifest, then reconcile observed effects with independent lab evidence. An absent or mismatched manifest leaves integrity unverified. This provides integrity checking against a trusted manifest. A party able to change both the export and the manifest is outside that assurance.

Stage 01 requires a separate proposal counter and one budget charge per actual outbound HTTP request, including each redirect hop. Emergency stop must deny new actions immediately. Stage 02 must define the three authorization outcomes, define and test in-flight stop behavior, and resolve HTTPS, audit failure handling and optional LLM connectivity. See [ADR-005 and ADR-006](DECISION_LOG.md).

See [requirements](REQUIREMENTS.md), [threat model](THREAT_MODEL.md), and [decision log](DECISION_LOG.md).
