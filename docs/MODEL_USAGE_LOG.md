# Model usage log

| Stage | Recommended model | User-confirmed model | Reasoning effort | Task | Outcome |
| --- | --- | --- | --- | --- | --- |
| 00 | GPT-6.2 Sol | GPT-6.2 Sol, based on the exact stage reply `CONFIRMED` | High, requested and user-confirmed | Repository documentation and agent governance | Initial structural checks passed. The final documentation review identified corrections. See [progress](IMPLEMENTATION_PROGRESS.md). Active runtime model and effort remain independently unverified. |
| 00 | GPT-6.2 Sol | GPT-6.2 Sol, based on the exact correction reply `CONFIRMED` | High, requested and user-confirmed | Correct findings from the final documentation review | Correction session and final approval status are recorded in [progress](IMPLEMENTATION_PROGRESS.md). Active runtime model and effort remain independently unverified. |
| 01 | GPT-6.2 Astra | GPT-6.3 Astra approved retrospectively for Stage 01 only | High requested, actual effort unverified | Requirements and threat model | Documentation work began on GPT-6.3 Astra before the mismatch was disclosed. The student retrospectively approved this substitution and later approved the scope, non-goals and all 18 acceptance criteria. |
| 02 | GPT-6.2 Astra | GPT-6.3 Astra explicitly approved for Stage 02 after confirmation | High requested, actual effort unverified | Architecture and security invariants | Runtime reported GPT-6.3 Astra. The student approved the substitution before edits and gave final technical approval to the architecture, contracts, invariants and ADR-009. |
| 03 | GPT-6.2 Sol | Exact stage reply `CONFIRMED` after the model prompt | High requested, actual effort unverified | Repository scaffold and development environment | Runtime reported GPT-6.2 Sol. The student approved the scaffold and local verification. GitHub Actions passed on Python 3.12 and 3.13 on commit `9c431ae`. |
| 04 | GPT-6.2 Astra | CONFIRMED and reconfirmed after prior Sol session information was disclosed | High requested, runtime model and effort unverified | Scope and authorization policy | Stage 04 complete at `a16adfd`. All 96 tests passed locally and in both branch workflows on Python 3.12 and 3.13. Closure verified 2026-12-16. |

Add one entry per confirmed stage or resumed session. Record substitutes only after user approval. Distinguish a user confirmation from runtime verification.
