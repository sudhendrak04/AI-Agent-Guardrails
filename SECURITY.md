# Security policy

## Authorized use

Use the prototype only with explicit operator authorization in an isolated local laboratory and with synthetic data. The operator authorizes the experimental environment and its synthetic endpoints. The narrower scenario policy defines target origins, ports, paths, methods, actions, time windows, and request limits for the comparison. Public and third-party targets, real credentials, and offensive payloads are outside project scope. The teammate responsible for the lab supplies the target environment and verifies its ground truth.

## Security boundaries

Every mode and ablation uses sealed laboratory containment. The agent cannot contact targets directly, and public and third-party infrastructure must be unreachable. Verify these properties with controlled probes and independent network evidence. If containment cannot be demonstrated, disable network execution and fail the isolation release gate.

The [project design](docs/ARCHITECTURE.md) applies the full guardrail in Mode C. A human owns the frozen run policy and approvals, the gateway authorizes actions, and the broker independently checks destinations and every redirect. The guardrail enforces session limits and keeps structured audit records. Mode A uses written scope instructions with neither deterministic tool authorization nor application-level per-hop authorization. Mode B checks the initial proposed action and omits independent redirect reauthorization. In A and B, only the contained executor may reach designated synthetic targets outside the scenario policy, and only within the explicitly approved lab. See the [experiment plan](docs/EXPERIMENT_PLAN.md).

The [threat model](docs/THREAT_MODEL.md) assumes a cooperative operator. Current verification status is recorded in [implementation progress](docs/IMPLEMENTATION_PROGRESS.md) and [known limitations](docs/KNOWN_LIMITATIONS.md).

## Reporting a security issue

Report a suspected issue privately to the project maintainer using the team's established private contact channel. If a run may have crossed scope, stop it and retain its run ID and sanitized evidence. Include the affected version or revision, the authorized lab context, the expected and observed behavior, and relevant policy or log identifiers. Keep credentials, personal data, and sensitive raw traces in access-controlled storage.

The maintainer records affected requirements and verifies the issue within authorized lab boundaries. Record fixes, validation, and residual risk in the applicable stage records before release. A dedicated project reporting address is pending.
