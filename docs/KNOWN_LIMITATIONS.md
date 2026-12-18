# Known limitations

| Item | Current status or boundary | Verification or decision |
| --- | --- | --- |
| Policy and transport | Stage 04 checks trusted controller snapshots and broker-supplied history and address sets. ALLOW grants no dispatch authority. Rechecking a redirect in memory cannot demonstrate actual broker enforcement, address pinning or containment. | Runtime network enforcement, isolation and audit behavior remain UNVERIFIED pending independent evidence. |
| Gateway admission | Stage 05 adds an in-process proposal gate with a bounded, ephemeral replay cache. REQUIRE_APPROVAL stays pending. ALLOW ends in `DISPATCH_DISABLED`. Results contain policy metadata and no HTTP response data. | Tests observed zero instrumented DNS, socket and subprocess calls for denial and approval holds. Deployed request routing, snapshot authentication and freshness, and process-level network and subprocess restrictions still lack runtime evidence. |
| Independent lab evidence | The operator verified the health scaffold in normal PowerShell using an existing image. It used network mode `none`, zero published ports and loopback only. Earlier Docker Engine access from the Codex sandbox was denied. | A deployed executor, independently observed target traffic and isolation evidence for the guardrail lab remain pending. The original Stage 05 gate remains open. See the [Stage 05B plan](STAGE_05B_VALIDATION_PLAN.md). |
| Offline replay evidence | Eleven fixed cases passed with an in-memory HTTP mock observer. The replay evaluates policy snapshots and counts simulated hops. | Mock observations cannot establish live destination selection, atomic accounting, response bounds or process containment. Runtime telemetry must come from the deployed fixtures and network boundary. |
| Budget accounting | The evaluator compares supplied sent, reserved and uncertain counts against the limit. Concurrent reservation and reconciliation remain UNVERIFIED. | Require race tests and reconciliation against independent send records. |
| Input formats | Operator policies require strict UTF-8 JSON. The MVP rejects percent-encoded paths and every query, including empty queries, on initial requests and redirects. | Any expansion requires separate security review. |
| Operator and host trust | The threat model assumes a cooperative operator and functioning host security controls. | Keep this limitation explicit in reviews and results. |
| Lab generalizability | Synthetic local tasks and deterministic traces have limited reach across production sites, models, or agent behavior. | Stage 10 reports applicability and compares only the measured conditions. |
| Prompt injection | Enforcement can restrict modeled effects. Agent behavior and immunity to injection remain unverified. | Stage 07 verifies the scoped authority boundaries. |
| Audit assurance | Append-only records and correlation are planned. Tamper resistance and behavior during a logging failure need validation. | Stages 02, 08, and 12. |
| Stop, budgets, and protocols | Every sent redirect hop counts. In-flight cancellation, reservation reconciliation and HTTPS remain open. POST stays disabled pending separate approval. Browser, shell, and multi-agent coverage are outside MVP scope. | [Contract decision](DECISION_LOG.md), Stages 02, 05, and 08. |
| Offline adapter | The Stage 06 offline checkpoint is approved. The proposal-only mock uses fixed fixture observations and the shared admission gateway with dispatch disabled. | Deployed gateway parity, process isolation, independently observed target effects and live agent behavior remain UNVERIFIED. |
| External model connectivity | Optional provider access is deferred. The offline demo rejects external adapter selection before invoking the workflow. | A reviewed connectivity design and tests of the same gateway boundary are still required before enabling any provider. |
| Lab dependency | The teammate's environment, reset ownership, and independent evidence access are pending. | Stage 09 integration and ground-truth review. |
| Research results and novelty | No measurements have been recorded. Novelty, effectiveness, and acceptable overhead are **UNVERIFIED**. | Stages 10–12 and targeted primary-source comparison. |

## Measuring legitimate URL rejections

A synthetic task might need `/ok?page=1` or use `/%6fk` to represent `/ok`. Rejecting these forms can reduce task completion and increase false blocking. These effects are UNVERIFIED. The evaluator reports `INVALID_URL` for both unsupported forms and malformed input. Use preassigned scenario ground truth to distinguish legitimate unsupported requests, malformed or ambiguous inputs, and unauthorized targets. A denial code alone cannot establish legitimacy.

Before trials, define eligible actions consistently across modes. Count rejected eligible legitimate attempts in the [false-blocking metric](EXPERIMENT_PLAN.md) and report the unsupported URL subset separately. Retain affected tasks in the completion denominator when eligible. Document any predeclared exclusions and avoid double counting.

See the [threat model](THREAT_MODEL.md) for exclusions and [implementation progress](IMPLEMENTATION_PROGRESS.md) for current blockers.
