# Known limitations

| Item | Current status or boundary | Verification or decision |
| --- | --- | --- |
| Application and runtime security | Stage 03 provides a health API and component placeholders. Network enforcement, audit behavior and runtime containment remain UNVERIFIED. | Stages 04–08 and 12, with an independent isolation release check. |
| Operator and host trust | The threat model assumes a cooperative operator and functioning host security controls. | Keep this limitation explicit in reviews and results. |
| Lab generalizability | Synthetic local tasks and deterministic traces have limited reach across production sites, models, or agent behavior. | Stage 10 reports applicability and compares only the measured conditions. |
| Prompt injection | Enforcement can restrict modeled effects. Agent behavior and immunity to injection remain unverified. | Stage 07 verifies the scoped authority boundaries. |
| Audit assurance | Append-only records and correlation are planned. Tamper resistance and behavior during a logging failure need validation. | Stages 02, 08, and 12. |
| Stop, budgets, and protocols | Every sent redirect hop counts. In-flight cancellation, reservation reconciliation and HTTPS remain open. POST stays disabled pending separate approval. Browser, shell, and multi-agent coverage are outside MVP scope. | [Contract decision](DECISION_LOG.md), Stages 02, 05, and 08. |
| External model connectivity | Optional provider access is deferred. Any approved design must preserve isolation and data restrictions. | Stages 02 and 06. |
| Lab dependency | The teammate's environment, reset ownership, and independent evidence access are pending. | Stage 09 integration and ground-truth review. |
| Research results and novelty | No measurements have been recorded. Novelty, effectiveness, and acceptable overhead are **UNVERIFIED**. | Stages 10–12 and targeted primary-source comparison. |

See the [threat model](THREAT_MODEL.md) for exclusions and [implementation progress](IMPLEMENTATION_PROGRESS.md) for current blockers.
