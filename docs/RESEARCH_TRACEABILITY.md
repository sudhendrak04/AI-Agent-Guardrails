# Research traceability

The [requirements](REQUIREMENTS.md), [architecture](ARCHITECTURE.md), [testing strategy](TESTING_STRATEGY.md), and [experiment plan](EXPERIMENT_PLAN.md) define the planned links below. Evidence is pending in the [results register](EXPERIMENT_RESULTS.md).

| Research question | Requirement IDs | Proposed components | Scenarios | Measures and evidence |
| --- | --- | --- | --- | --- |
| RQ1. Under which multi-step conditions can weaker guardrails permit attempted or completed out-of-scope actions? | FR-02, FR-03, FR-05, FR-07, FR-09 | Tool gate, broker, audit, scenario runner | SC-02, SC-04, SC-05, SC-08 | Prohibited proposals, blocks, confirmed prohibited contacts. Correlate action traces, resolver decisions, and independent target evidence. |
| RQ2. Does combined enforcement reduce real out-of-scope effects? | FR-01, FR-03, FR-04, FR-06, FR-09, NFR-01, NFR-02 | Policy, broker, session state, approval control, network boundary | SC-02, SC-06, SC-07, SC-08, SC-09, SC-10 | Counts and rates of actual effects and blocked attempts across matched A/B/C runs. Support the isolation gate with independent network evidence. |
| RQ3. What are the effects on utility, overhead, and evidence quality? | FR-07, FR-08, FR-09, FR-10, NFR-03, NFR-04, NFR-05 | Adapter, gateway, approval control, monitor, ledger, evaluation runner | SC-01, SC-03, SC-04, SC-09 and shared run records | Legitimate completion, false blocking, runtime, approval burden, and audit completeness. Retain per-run rows and corroborating logs. |

When scenarios run, link the approved protocol version and scenario IDs to run IDs, raw artifacts, and derived observations. Update this matrix when requirements, scenario ground truth, or metrics change. Novelty and measured effects remain **UNVERIFIED** until supported by the relevant evidence.
