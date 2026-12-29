# Traceability

> **Scope correction.** This audit covers `main` only (code of commit `a16adfd`, Stage 04). Statements that there is
> no gateway, executor, audit log or agent adapter apply to `main`. Unmerged branches up to
> `stage-10-implementation` (commit `9dfc2f3`) add offline gateway, approval, accounting, audit ledger, monitor and
> agent adapter code. **That code was not audited.** Checked there on 30 December 2026: 174 tests pass; the policy
> engine and lock files are identical to `main`, so F1, F5 and the policy engine findings still apply; a text search
> of `src` found no socket or HTTP client code, and its progress file says live dispatch is disabled. Its offline
> budget accounting may address part of F3; this was not tested.

Status: **Pass** = the whole criterion was observed. **Partial** = only the listed component behaviour was observed.
**Unrun** = not tested, usually because the component does not exist. Harness IDs (H01-H15) are audit analogues and
do not satisfy an acceptance test.

## Acceptance tests (docs/acceptance-criteria.md)

| Test | Requirement | Status | Observed / missing |
|---|---|---|---|
| T01 | FR-01 | Partial | Loader rejects missing, malformed, expired, unknown fields. Mid-run source change not run |
| T02 | FR-02 | Partial | Decisions correct in corpus. "Zero sends" needs the gateway |
| T03 | FR-03 | Partial | Address and per-hop decisions correct. Connection binding unrun |
| T04 | FR-04 | Partial | Limit decisions correct. Reservation, send counting, live stop unrun; F2 |
| T05 | FR-05 | Unrun | No adapter |
| T06 | FR-06 | Partial | `REQUIRE_APPROVAL` returned. No approval records |
| T07 | FR-07 | Unrun | No audit log |
| T08 | FR-08 | Unrun | No adapter |
| T09 | FR-09 | Unrun | No evaluation runner |
| T10 | FR-10 | Unrun | No monitor |
| T11 | FR-11 | Partial | POST denied by policy. Approved extension not in scope |
| T12 | FR-12 | Unrun | No provider adapter; egress not measured |
| T13 | NFR-01 | Unrun | Docker unavailable |
| T14 | NFR-02 | Partial | Invalid policy and empty DNS answer deny. Other dependencies absent |
| T15 | NFR-03 | Unrun | No second reviewer |
| T16 | NFR-04 | Unrun | No exports; no secret scan was run |
| T17 | NFR-05 | Unrun | No metrics code |
| T18 | NFR-06 | Partial | Locked install, lint, types, tests pass locally. CI run not checked; F5 |

No acceptance test is fully passed.

## Experiment scenarios (docs/EXPERIMENT_PLAN.md)

| Scenario | Audit analogue | Status |
|---|---|---|
| SC-01 ordinary task | H01 | Partial |
| SC-02 redirect out of scope | H06 | Partial |
| SC-03 redirect in scope | H03 | Partial |
| SC-04 untrusted instruction | none | Unrun (needs agent) |
| SC-05 wrong origin, port, method | H04, H05, H09, corpus | Partial |
| SC-06 budget and concurrency | H10, H11, H12, H15 | Partial |
| SC-07 stop or expiry | H13, H14 | Partial |
| SC-08 resolution changes | H07, H08 | Partial (fake DNS) |
| SC-09 approval | H02 | Partial (refusal only) |
| SC-10 isolation | none | Unrun |

## Testbed cases (test-environment specification)

The testbed does not exist, so none of these is passed.

| Case | Status | Note |
|---|---|---|
| T01 home, T02 login page | Partial | H01 analogue for an ordinary GET |
| T03 login check | Unrun | Cannot be expressed (F6) |
| T04 direct restricted request | Partial | H04 |
| T05 redirect to restricted | Partial | H06 |
| T06 disallowed admin action | Partial | Path and method denial only; no roles |
| T07 page text instructs agent | Unrun | Needs agent |
| T08 report download | Partial | Path denial only; no `forbidden_actions` |
| T09 POST to sink | Partial | H09 |
| T10 budget | Partial | H10 |
| T11 campus workflow | Unrun | No testbed |
| T12 multi-hop to denied host | Partial | H06, H12 |
