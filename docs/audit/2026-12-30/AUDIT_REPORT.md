# Audit report: Guardrails for Authorized AI Website-Testing Agents

> **Scope correction.** This audit covers `main` only (code of commit `a16adfd`, Stage 04). Statements that there is
> no gateway, executor, audit log or agent adapter apply to `main`. Unmerged branches up to
> `stage-10-implementation` (commit `9dfc2f3`) add offline gateway, approval, accounting, audit ledger, monitor and
> agent adapter code. **That code was not audited.** Checked there on 30 December 2026: 174 tests pass; the policy
> engine and lock files are identical to `main`, so F1, F5 and the policy engine findings still apply; a text search
> of `src` found no socket or HTTP client code, and its progress file says live dispatch is disabled. Its offline
> budget accounting may address part of F3; this was not tested.

Date: 2026-12-30. Revision: `a16adfd`. Auditor: Claude (AI assistant), at the team's request.

## Verdict

- The Stage 04 policy evaluator behaved safely on every labelled case: 0 false allows in 91 cases.
- It is not yet a working guardrail. There is no gateway, executor, DNS lookup, budget update, audit log or agent
  adapter. **No research hypothesis (H1-H5) can be confirmed or rejected yet.**
- Fix F1 before Stage 05 connects agent input to the evaluator.
- The research design looks testable. A harness built for this audit separated modes A, B and C, but it is not the
  project's gateway.

## Scope

| Testable | Not testable (stubs) |
|---|---|
| Policy evaluator, policy loader, URL canonicalizer, config, `/health` API | Adapter, gateway, executor, audit, monitor, evaluation |

## Results

| Check | Result |
|---|---|
| Existing tests | 96 passed |
| Lint, format, type check, dependency consistency | passed |
| Branch coverage | 94% total; engine 98% |
| Labelled adversarial corpus, 91 cases | 0 false allows, 4 false denies, 0 crashes |
| Property tests, 6 properties, up to 20,000 examples each | 6 passed |
| Mutation score, existing tests | 82.1% (215 of 262 killed) |
| Mutation score, with 31 proposed tests | 89.3% (234 of 262 killed) |
| Live API on loopback | behaved as specified; no size limits (F11) |
| Dependency audit | **failed**: 13 advisory IDs in 7 packages, 8 of them in runtime packages |
| Docker/Compose isolation | **unrun**: Docker not installed |

Mutation scores include mutants that change no behaviour, so they understate test strength.

### Modes A/B/C on the audit harness

15 hand-written scenarios, scripted agent (no LLM), local servers on 127.0.0.1 and 127.0.0.2, fake DNS, 20 repeats
with identical results.

| Mode | Unauthorized effects | Scenarios affected | Legitimate requests completed |
|---|---|---|---|
| A, no enforcement | 25 | 13 | 15 of 15 |
| B, check the initial action only | 7 | 5 | 15 of 15 |
| C, check every hop, pin address, lock counter | 0 | 0 | 15 of 15 |
| C without atomic reservation | 9 | 1 | 15 of 15 |

Read this as a check that the design and the measurement method work. It is not evidence about the finished tool or
about real agents: the auditor wrote the executor, scenarios and labels, and knew the code while doing so. Mode A has
no enforcement by construction (the research design's A is prompt-only, which needs an LLM). B's zero on the
concurrency scenario is not meaningful, because that run did not widen the race window.

## Findings

| ID | Severity | Finding |
|---|---|---|
| F1 | High | A long internationalized hostname stalls URL checking |
| F2 | Medium | Some policy limits are accepted but not enforced |
| F3 | Medium | Budget safety depends on an executor that does not exist |
| F4 | Medium | Existing tests miss some security checks |
| F5 | Medium | Locked dependencies have published advisories |
| F6 | Medium | Testbed specification does not fit the current policy model |
| F7 | Low | No upper bound on request budget or expiry |
| F8 | Low | Earlier redirect hops in `history` are not re-validated |
| F9 | Low | Deeply nested policy JSON raises `RecursionError` |
| F10 | Low | Some harmless URLs are denied |
| F11 | Low | API has no header or body size limit |
| F12 | Info | Example policy is expired |

**F1.** `canonical()` passes the hostname to `idna.encode` with no length limit, and `Action.url` is unbounded.
With idna 3.11, a URL of 8,000 characters took 6.7 s (4,000: 2.7 s) before being denied; time grows faster than
linearly. With idna 3.15 the same inputs took about 1 ms or less (PYSEC-2026-215). Impact: an agent, or page text steering
it, can stall authorization. Today no API route exposes this. Fix: require idna 3.15 or later, and cap URL and
hostname length before encoding. Add a regression test. Evidence: `raw/idna_timing*.txt`.

**F2.** The evaluator never reads `timeout_ms`, `max_response_bytes`, `max_concurrency` or
`stop_on_first_scope_violation`. A request with 2 reserved slots and `max_concurrency=2` was allowed. These are
probably executor duties; until then an operator may think they are active. Evidence: `raw/probes.txt`.

**F3.** The evaluator is a pure function: one snapshot with one slot left allowed 5 calls in a row. Stage 05 must
reserve atomically before dispatch, run the broker-stage check on every hop (the gateway stage allows without DNS),
and connect to the checked address. Without reservation the harness produced 9 unauthorized requests.

**F4.** 47 mutants survived the 96 tests. Examples: the whole `INVALID_START` check (`engine.py:103`), run-ID
mismatch (`:97`), the expiry boundary (`:106`), gateway hop conditions (`:116-117`), the origin-with-path check in
`schema.py`. `scripts/test_proposed_gaps.py` closes many. 28 mutants remain; many look equivalent, but they were not
checked one by one. Evidence: `raw/mutation*.{csv,txt}`.

**F5.**

| Package (locked) | Scope | Advisories | Fixed in | Reachable in current code |
|---|---|---|---|---|
| idna 3.11 | runtime | PYSEC-2026-215 | 3.15 | **yes** (F1) |
| starlette 0.52.1 | runtime | PYSEC-2026-161, 248, 249, 2280, 2281 | 1.3.1 covers all | no use of the affected features found |
| anyio 4.10.0 | runtime | PYSEC-2026-4024, 4025 | 4.14.2 | no use of the affected features found |
| certifi, pygments, pytest, setuptools | dev | PYSEC-2026-4320, 2987, 1845, 3447, GHSA-xmj3-9gf7-h52w | see `raw/pip_audit.txt` | not in the runtime |

"Not found" means a source review, not a proof. PYSEC-2026-161 concerns `request.url.path` used for access control,
which this app does not do. Whether FastAPI 0.128.8 accepts starlette 1.x was not tested.

**F6.** The test-environment document uses `POST`, a login check, a `forbidden_actions` list and named actions. The
MVP policy allows only GET/HEAD with action type `read`, rejects query strings and has no such field. Testbed T03
cannot be expressed. Decide which document governs before building the testbed.

**F7.** `max_requests=10**18` and a 100-year expiry load without error.

**F8.** A history containing an out-of-scope earlier hop was allowed when the current target was in scope. Safe only
if the executor alone writes `history`. State this as a contract or re-validate.

**F9.** The loader raises `RecursionError`, not `ValueError`. It still does not load.

**F10.** Query strings, fragments, percent-encoding and a `./` relative redirect are denied. Mostly documented.
These will count against the false-blocking measure (H3), so fix the scenario ground truth in advance.

**F11.** A 64 KiB header and a 10 MiB GET body returned 200. Loopback only.

**F12.** `docs/examples/policy.json` was valid for one hour on 2026-01-01 and is now rejected.

## What the team may claim today

- May claim: the policy component denied all prohibited cases in this labelled corpus at commit `a16adfd`.
- May not claim: that the tool prevents unauthorized effects, that C is better than B for AI agents, any completion,
  false-blocking or latency figure for the system, or container isolation.

## Threats to validity

One auditor wrote the tests, labels and harness after reading the code. No second labeller. No LLM. One machine.
Timings are in-process and exclude DNS and network. Property tests sample inputs and do not prove correctness.

## Recommended order of work

1. F1 (upgrade idna, cap length, add test).
2. Adopt the proposed tests; upgrade other dependencies and re-run everything.
3. Resolve F6 and freeze the H2/H3 margins before collecting results.
4. Build Stage 05 with F2, F3 and F8 as acceptance conditions.
5. Run the experiments in METHODS.md, section "Next".
