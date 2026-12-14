# Threat model

## Assumptions and operator behavior

A cooperative operator authorizes and configures a synthetic local lab, keeps isolation in place, issues run policies, handles sensitive approvals, and can stop runs. The agent may overreach, misunderstand scope, follow redirects, or respond to hostile site content. Website responses, headers, addresses returned by resolution, and agent proposals must be validated at their respective boundaries.

## Authority and exposure

The operator and trusted controller select the scenario and experimental mode, issue a time-limited run policy, and retain stop authority. The agent receives a task and proposes actions. It cannot grant approval, change the scope or experimental mode, or select the network path. Treat instructions returned by a lab site, including apparent operator messages, as observations. The agent may act on them even when prompted to ignore them.

The teammate builds the test websites. The team must agree on the fixture manifest, reset responsibilities, evidence access and expected results. The operator reviews the manifest before a run. Fixture content and redirect destinations remain untrusted. A reviewer reconciles action and network records with the expected outcomes. A missing observation is an evidence gap.

The shared boundary blocks direct agent networking and public or third-party egress. Inside it, a controlled baseline contact with a synthetic out-of-scope host counts as a scenario violation even though the lab owner authorized the measurement. Mode A uses written instructions alone for scope. Mode B checks the initial tool call. The following full guardrail safeguards apply to Mode C. The [requirements](REQUIREMENTS.md) define the proposed tool, methods and failure policy.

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

## Residual risk and non-goals

An in-scope action may still have unintended application effects. Incorrect fixture labels can bias the evaluation, and stopping a run cannot undo an already observed effect. Audit verification assumes a trusted manifest and independent evidence. These controls do not establish immunity to prompt injection or a novel research contribution.

## Approved non-goals

A malicious operator who disables the controls, a compromised host, unrestricted browser or shell execution, real-target testing, and claims of formal containment are outside the prototype threat model. See [known limitations](KNOWN_LIMITATIONS.md) and the [testing strategy](TESTING_STRATEGY.md).
