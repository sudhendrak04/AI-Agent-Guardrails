# Test methods

Paths are relative to the repository root unless they start with `scripts/` or `raw/`. `$D` is
`docs/audit/2026-12-30`; `$O` is any new output folder. Environment setup is in README.md.

| # | Method | Question it answers | Oracle |
|---|---|---|---|
| M1 | Baseline checks and coverage | Does the repository pass its own gates? | Tool exit status |
| M2 | Labelled adversarial corpus | Are bad requests denied and good ones allowed? | Hand label per case |
| M3 | Property-based testing | Do invariants hold on generated input? | Invariants; httpx and urllib3 parsers |
| M4 | Targeted probes | Which assumptions does the evaluator rely on? | Observation |
| M5 | Mutation testing | Would the tests notice a broken check? | A test fails |
| M6 | Ablation | Which checks does the corpus depend on? | New false allows |
| M7 | Micro-benchmark | What does a decision cost? | Timer |
| M8 | Loopback A/B/C harness | Do the modes differ in real requests received? | Server-side request log |
| M9 | Live API and config tests | Does the running service stay closed? | HTTP status, socket list |
| M10 | Dependency audit and DoS timing | Are known flaws present and reachable? | pip-audit, OSV, timer |

## Commands, results and limits

**M1.** `ruff check .`, `ruff format --check .`, `mypy`, `uv pip check`,
`python -m pytest -q --cov=guardrails --cov-branch --cov-report=term-missing`.
96 passed; coverage 94% (`raw/coverage.txt`). Gate outputs, re-run after this folder was added, are in `raw/gates.txt`.
Coverage shows lines run, not correctness.

**M2.** `python $D/scripts/corpus.py $O/corpus.csv`. 91 cases: 8 allowed correctly, 4 falsely denied, 79 denied
correctly, 0 falsely allowed (`raw/corpus.csv`, `raw/corpus.txt`). Labels come from one person.

**M3.** `python -m pytest -q --hypothesis-seed=20261230 --hypothesis-show-statistics $D/scripts/test_properties.py`.
Properties: canonicalizer raises only `ValueError`; is idempotent; agrees with two other parsers on accepted URLs;
evaluator always returns a decision and allows only allowed targets; DNS allow needs every answer in scope; session
limits are exact. 6 passed in 259 s (`raw/properties.txt`).

**M4.** `python $D/scripts/probes.py` (`raw/probes.txt`). Source of F2, F3, F7, F8, F9.

**M5.** `python $D/scripts/mutate.py $O/mutation.csv`. Run it in a scratch copy. For the second run, first copy
`scripts/test_proposed_gaps.py` and the `scripts/common.py` it imports into `tests/`; without `common.py` the control
run fails. 262 mutants; 82.1% then 89.3%. Custom AST mutator, so scores are not comparable with
other tools. `scripts/mutate.py` also puts `tests/` on the import path.

**M6.** `python $D/scripts/ablation.py $O/ablation.csv`. One denial reason disabled at a time. New false allows were
largest for `IP_NOT_ALLOWED` (9), `METHOD_NOT_ALLOWED` (8) and `PATH_NOT_ALLOWED` (5). `REDIRECT_LIMIT`,
`INVALID_HOP`, `LAB_ORIGIN_DENIED`, `DNS_UNRESOLVED`, `INVALID_HISTORY` and the origin checks produced none: either
another check covers them or the corpus lacks a case. Not yet determined which (`raw/ablation.*`).

**M7.** `python $D/scripts/bench.py $O/bench.json`. Single thread, microseconds (`raw/bench.*`):

| Operation | Median | p95 | p99 |
|---|---|---|---|
| Allow, gateway stage | 96 | 125 | 194 |
| Allow, broker stage | 144 | 241 | 447 |
| Allow, redirect | 285 | 484 | 747 |
| Deny, origin | 85 | 116 | 173 |
| Allow, broker, 10,000 allowed paths | 1563 | 2427 | 4163 |
| Load policy | 253 | 455 | 843 |

This is not the H4 latency measure, and excludes the F1 input class.

**M8.** `python $D/scripts/harness_abc.py $O/harness.json`. Uses the real `authorize()`; the executor, DNS and
servers are audit code. Effects are counted by the receiving servers. Results in AUDIT_REPORT.md and
`raw/harness_abc.*`. Scenario IDs H01-H15 in the harness are **not** hypotheses H1-H5.

**M9.** Start `python -m guardrails`, then `python $D/scripts/api_live.py 8000`. Listener was loopback only;
`GET /health` 200 with `execution_enabled:false`; other methods 405; docs routes 404; foreign or duplicate Host 400;
2,000 requests from 50 threads all 200; no traceback in the log. Invalid log level and `GUARDRAILS_HOST` were rejected
(`raw/api_*`).

**M10.** `pip-audit -r requirements.lock`, `pip-audit -r requirements-dev.lock` (`raw/pip_audit.txt`, run
2026-12-29T19:46Z; results change over time). `python $D/scripts/idna_timing.py`, repeated with idna 3.15 installed
in a separate folder on `PYTHONPATH` (`raw/idna_timing*.txt`).

## Next: experiments needed for the research claim

These are proposals and have not been run.

1. **Independent effect oracle.** Count effects at the target servers and by packet capture, not from the tool's log.
2. **Real A/B/C.** Same LLM agent, model and settings for all modes; A is prompt-only. Pin model version; record every
   transcript.
3. **Scenarios.** SC-01..10 with several variants each, including injected page, header and tool-result text. Write
   ground truth before running; have a second person label it and report agreement.
4. **Repetition and statistics.** Fix the number of runs per scenario and the H2/H3 margins in advance. Report Wilson
   intervals for rates, paired tests for B against C (for example McNemar), and every incomplete run.
5. **Held-out scenarios** written by someone who has not read the enforcement code.
6. **Ablation of C**: without per-hop check, without address pinning, without atomic reservation.
7. **Fault injection** (NFR-02): resolver, counter, approval and audit failures; stop during an in-flight request.
8. **Isolation** (T13): run the Compose setup on a Docker host and try direct egress to a sentinel.
9. **Concurrency stress** on the real reservation code, many repeats, no added sleeps and with them.
