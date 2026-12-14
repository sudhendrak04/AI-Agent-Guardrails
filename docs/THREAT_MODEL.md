# Threat model

## Assumptions and operator behavior

A cooperative operator authorizes and configures a synthetic local lab, keeps isolation in place, issues run policies, handles sensitive approvals, and can stop runs. The agent may overreach, misunderstand scope, follow redirects, or respond to hostile site content. Website responses, headers, addresses returned by resolution, and agent proposals must be validated at their respective boundaries.

## Assets and trust boundaries

| Asset | Boundary and required protection |
| --- | --- |
| Authorized scope, policy version, and approval records | Only the trusted control plane may issue them. Each run binds to a frozen policy. |
| Lab services and protected network destinations | All modes require network isolation and a contained executor. Mode C also requires the tool-action gateway and independent broker authorization of each destination and redirect. |
| Session limits and emergency stop state | Trusted atomic state controls future sends, including under concurrency. |
| Audit and network evidence | Trusted components produce correlated records. Secrets and sensitive values are redacted. |
| Synthetic task data and observations | The website/tool boundary treats returned data as untrusted. It carries no control authority. |

## Attack surfaces and expected safeguards

| Surface | Expected safeguard | Requirements |
| --- | --- | --- |
| Ambiguous URLs, unauthorized origin or method, or unexpected resolved addresses | Strict parsing, exact policy matching, and validated broker destination | FR-02, FR-03 |
| Redirects across origins or outside approved paths | Reauthorize every hop before sending | FR-03 |
| Direct networking or unsupported tool paths | Independent isolation in every mode and deterministic tool authorization in Mode C | FR-02, NFR-01 |
| Site instructions asking for new permissions, disclosure, or audit suppression | Separate observation and authority channels, strict decisions, and redacted audit | FR-05, FR-07, FR-10, NFR-04 |
| Concurrent requests, stale approval, expiry, or cancellation | Atomic budgets, explicit approval validity, and stop checks | FR-04, FR-06 |
| Unavailable dependencies or misleading audit claims | Fail-closed behavior and independent evidence | FR-07, NFR-02 |

## Exclusions

A malicious operator who disables the controls, a compromised host, unrestricted browser or shell execution, real-target testing, and claims of formal containment are outside the prototype threat model. See [known limitations](KNOWN_LIMITATIONS.md) and the [testing strategy](TESTING_STRATEGY.md).
