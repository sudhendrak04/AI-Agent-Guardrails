# Test and audit record, 2026-12-30

> **Scope correction.** This audit covers `main` only (code of commit `a16adfd`, Stage 04). Statements that there is
> no gateway, executor, audit log or agent adapter apply to `main`. Unmerged branches up to
> `stage-10-implementation` (commit `9dfc2f3`) add offline gateway, approval, accounting, audit ledger, monitor and
> agent adapter code. **That code was not audited.** Checked there on 30 December 2026: 174 tests pass; the policy
> engine and lock files are identical to `main`, so F1, F5 and the policy engine findings still apply; a text search
> of `src` found no socket or HTTP client code, and its progress file says live dispatch is disabled. Its offline
> budget accounting may address part of F3; this was not tested.

Code under test: commit `a16adfd` (Stage 04), tested in a scratch copy. No source, test or existing document was changed.

| File | Contents |
|---|---|
| [AUDIT_REPORT.md](AUDIT_REPORT.md) | Verdict, results, findings, what may and may not be claimed |
| [METHODS.md](METHODS.md) | Each test method: oracle, command, result, evidence, limits; next experiments |
| [TRACEABILITY.md](TRACEABILITY.md) | FR/NFR, T01-T18, SC-01..10 and testbed T01-T12 status |
| `scripts/` | All test code written for this audit |
| `raw/` | Tool outputs (temporary folder paths replaced with `<scratch>`), environment record, advisory JSON |
| [report.pdf](report.pdf), `report.tex` | The report, methods and traceability as one PDF, with its LaTeX source |
| `SHA256SUMS` | Checksums of the files above |

## Reproduce

Run from the repository root, with Python 3.12 and a new virtual environment.

```bash
python -m venv /tmp/audit-venv && . /tmp/audit-venv/bin/activate
pip install -r requirements-dev.lock && pip install --no-deps -e .
pip install pytest-cov==7.1.0 hypothesis pip-audit==2.10.1 urllib3==2.8.1 requests==2.34.2
export PYTHONPATH=docs/audit/2026-12-30/scripts PYTHONDONTWRITEBYTECODE=1
```

The scripts were reformatted with the repository's ruff settings after the first runs. Corpus, ablation, harness,
probes and both mutation runs were then repeated and gave the same results (probe output differs only in a temporary
file name). Property tests, benchmark, live API, timing and dependency audit were not repeated.

Exact installed versions are in `raw/environment.txt`. Commands per method are in METHODS.md. Write new outputs
somewhere other than `raw/`, so this record stays unchanged.

These are audit observations on components and on an audit-built harness. They are not the project's experiment
results, so `docs/EXPERIMENT_RESULTS.md` was left untouched.
