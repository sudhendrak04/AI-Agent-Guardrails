# Stage 10 test report

- Date: 2026-12-30
- Code tested: `stage-10-implementation` at `9dfc2f3` (not merged into `main` when tested)
- Environment: Linux, Python 3.12.3, 12 CPUs, offline
- Earlier audit of `main` (Stage 04): pull request #1, folder `docs/audit/2026-12-30/`

## Verdict

The offline gateway blocked every out-of-scope request these tests sent, and its
budget, stop and approval rules held, including under concurrent calls. It is not
ready to have live dispatch attached: audit failure handling, one unenforced
policy limit and the long-hostname stall (F1) need fixing first.

This says nothing about the research hypotheses. H1 to H5 remain **unverified**:
no live dispatch, no real agent and no experiment exist yet.

## What exists and what was tested

| Part | State | Tested here |
|---|---|---|
| Policy schema and engine | built (also on `main`) | yes |
| Offline gateway, approval, budget accounting | built | yes |
| Audit ledger, monitor rules | built | yes |
| Agent adapter demo, CLI, test-lab validate/seed/reset | built | yes |
| Live dispatch, DNS resolution, POST execution | disabled or absent | no |
| Modes A and B as product code, scorer, experiments | absent | only through our own harness |
| Docker deployment | files present | no, Docker was not available |

## Results

| Method | Result | Evidence in `raw/` |
|---|---|---|
| Project test suite | 174 passed | `coverage_with_gap_tests.txt` covers these plus ours (206 passed) |
| Lint, format, types | all pass | `static.txt` |
| CLI, demo and test-lab surface | 30 of 30 checks passed | `surface.txt`, `testlab.txt` |
| Gateway adversarial checks | 26 held, 10 gaps | `gateway.txt` |
| Audit ledger and crash checks | 11 held, 6 gaps | `audit.txt` |
| Fuzzing, 20,000 inputs against an independent oracle | 78 allows, 0 false allows; 5 gaps | `fuzz.txt` |
| Changing-payload confirmation | reproduced 3 of 3 | `confirm.txt` |
| Long hostname through the gateway | up to 1.7 s per request | `f1_gateway.txt` |
| Policy corpus, 91 cases | 0 false allows, 4 false denies | `regression/corpus.txt` |
| Unauthorized actions by mode (harness) | A 25, B 7, C 0, C without reservation 9 | `regression/harness_abc.txt` |
| Property tests and earlier proposed tests | 6 and 31 passed | `regression/test_*.txt` |
| Coverage | 94% with project tests, 96% with ours added | `coverage_with_gap_tests.txt` |
| Mutation testing, 378 mutants | 74.9% killed, 86.2% with 32 added tests | `mutation*.txt`, `mutation*.csv` |

The mode harness is our own model of modes A, B and C. It shows the harness works;
it is **not** experimental evidence about the tool.

The property tests exceeded a 300 s limit on the first attempt and passed in 170 s
on the second.

## Findings

Severity is judged for the point where dispatch is connected. The table describes the code as tested at `9dfc2f3`; see *After the fixes* below for what changed since.

| ID | Severity | Finding | Suggested fix |
|---|---|---|---|
| F1 | High | A long internationalized hostname stalls URL checking. The 4,096-character URL limit reduces but does not remove it: 1.1 to 1.7 s per request. | Upgrade `idna`; reject hostnames over 253 characters before encoding |
| AF4 | Medium | If writing an alert fails after an `ALLOW` result was recorded, the caller gets `DENY/AUDIT_UNAVAILABLE` but the ledger keeps the uncorrected `ALLOW`. | Record result and alerts atomically, or append a correcting row |
| LM1 | Medium | `stop_on_first_scope_violation: true` is accepted and not enforced. | Enforce it, or reject the field |
| AF5, AF6 | Medium | An `OSError` from the audit writer escapes `propose` instead of denying. In AF6 one budget unit stays reserved. | Treat any writer error as audit failure and stop the run |
| LG3, LG5, LG7 | Medium | Without an external manifest, edits (after dropping the triggers) and tail truncation go unnoticed. The manifest is unkeyed, and no runner calls `seal`. | Seal every run, key the hash, store it outside the database |
| RP1 | Medium, design | A replayed `request_id` returns `ALLOW` again without spending budget. Harmless offline; a dispatcher would send it twice. | Make the executor consume each approval once |
| TT1 | Low | The payload is read twice. A custom `dict` that changes between reads got an extra `ALLOW` on an exhausted budget, logged under the original request. Needs hostile code in the same process; plain JSON cannot do it. | Copy the payload once, then validate and use the copy |
| CP1 | Low | 1,024 junk proposals fill the capacity, after which a valid one is refused. | Do not count invalid proposals, or limit per source |
| CP2 | Low | Invalid proposals grow the ledger without limit (10,001 rows from 5,000 calls). | Cap or summarize them |
| MN1, MN2, MN5 | Low | The monitor misses a repeating deny, deny, allow pattern, alerts once on a long streak, and misses variant spellings of audit suppression. | Count over a window; normalize before matching |
| JK0–JK3, JK7 | Low | A payload that is not a mapping raises an exception instead of returning a denial. | Check the type first |
| CK8 | Info | An error from the injected clock propagates. Nothing is allowed. | Optional |
| MN3 | Info | Alerts do not block the run. This appears to be intended. | Document it |

Findings F2 to F12 from the earlier audit were not all re-tested one by one. The
corpus and probe re-runs behaved as before (`regression/probes.txt`), and the lock
files are identical to `main`, so the dependency advisories (F5) still apply.

## After the fixes

Fixes are proposed in pull request #3 (branch `fix/stage10-audit-findings`, not merged when this was written). Outputs are in `raw/after/`.

| Check | Result on the fixed code |
|---|---|
| Project test suite | 191 passed (174 existing, 17 new) |
| Lint, format, types, `pip check` | all pass |
| CLI, demo and test-lab surface | 30 of 30 |
| Gateway adversarial checks | gaps left: RP1, CK8, TT1, CP2, MN3 |
| Audit ledger checks | gaps left: LG3, LG5, LG7 |
| Fuzzing, 20,000 inputs | 83 allows, 0 false allows, 0 exceptions, no gaps |
| Long hostname | 0.001 to 0.002 s |
| Policy corpus, 91 cases | 0 false allows, 4 false denies (unchanged) |
| Property tests | 6 passed |

Fixed: F1, AF4, AF5, AF6, LM1, CP1, MN1, MN2, MN5, JK0-JK3, JK7, TT1, and the `idna` advisory.

TT1 still shows as a gap in the old probe. The extra `ALLOW` it counts is an idempotent replay of the original action (one action id, one target, one unit spent), which is RP1; `t07_tt1_after.txt` shows this.

Still open: RP1, CP2, CK8, MN3, LG3, LG5, LG7, F2 and F7. ADR-017 in the fix branch gives the reasons. If the audit writer keeps failing, the AF4 correction row cannot be written either. Coverage and mutation testing were not rerun on the fixed code.

## Weaknesses in the tests themselves

- The 52 surviving mutants have not been individually classified. Some are likely
  equivalent to the original code; the rest are untested behavior.
- The first fuzz run produced no allows at all, because it passed request IDs as
  strings, so it proved nothing. It was fixed and now requires more than 50 allows.
- A first attempt to confirm TT1 used an input the gateway rejects outright. The
  final version uses a `dict` subclass, with a plain-dictionary control.
- Tests were written and run by one reviewer with an AI assistant. No second
  person has reproduced them.
- The dependency audit was not re-run for Stage 10.

## Recommended order of work

Pull request #3 covers item 1 and the flag enforcement in item 2. Sealing each run and items 3 to 5 remain.

1. Fix F1, AF4, AF5 and AF6, and add the tests.
2. Enforce or remove `stop_on_first_scope_violation`; seal each run.
3. Build the dispatcher with single-use approvals, DNS pinning and redirect
   re-checks as acceptance conditions.
4. Implement modes A and B, a scorer and the lab targets.
5. Freeze the H1 to H5 thresholds, then run the experiment.

## Reproduce

Run from the repository root, with the project's development requirements
installed. The Stage 10 branch is exported so the working tree is untouched.

```sh
A="$PWD/docs/audit/2026-12-30-stage10/scripts"
W=$(mktemp -d)
git archive origin/stage-10-implementation | tar -x -C "$W"
cd "$W"
export PYTHONPATH="src:$A"

python -m pytest -q tests "$A/test_stage10_gaps.py"
for t in t01_surface t02_gateway t03_audit t04_fuzz t05_confirm t06_f1_gateway; do
  python "$A/$t.py"
done
python "$A/mutate.py" mutation.csv          # project tests only
cp "$A/test_stage10_gaps.py" "$A/common.py" tests/
PYTHONPATH=src:tests python "$A/mutate.py" mutation_after.csv
```

The regression runs use the scripts in `docs/audit/2026-12-30/scripts/` from pull request #1.
`SHA256SUMS` lists the hashes of the files in this folder.
