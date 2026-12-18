# Guardrails for Authorized AI Website-Testing Agents

This final-year IT research project asks whether independent network destination checks and session limits reduce actual unauthorized effects in local website-testing tasks while preserving legitimate work. The proposed prototype places deterministic enforcement outside the AI model and records both proposed actions and independently observed effects.

## Status and setup

Stage 03 provides a health-only FastAPI scaffold with an in-memory SQLite startup probe. Stage 04 supplies the policy evaluator, Stage 05A supplies the admission gateway, and the Stage 06 offline demos exercise that gateway. The health response reports disabled execution. The live executor and the audit, monitor and evaluation packages remain pending. The teammate maintains the lab websites separately.

### Authorization policy

The MVP accepts only strict UTF-8 JSON. The [synthetic policy example](docs/examples/policy.json) uses a fixed, expired test window and grants no live access. Run `python -m pytest -q tests/test_policy.py` after setup to validate the example at its fixture time. The loader rejects duplicate keys, unknown fields and inactive policies. General YAML syntax is unsupported.

The evaluator checks exact HTTP origins and paths for GET and HEAD. It rejects percent-encoded paths and all queries, including an empty `?`. See [known limitations](docs/KNOWN_LIMITATIONS.md) for measurement implications. An ALLOW decision alone cannot dispatch a request.

### Offline adapter demos

After setup, run either fixed workflow from the project virtual environment.

```sh
python -m guardrails.agent_adapter.demo authorized
python -m guardrails.agent_adapter.demo denied
```

The authorized demo proposes two GET reads and receives two synthetic fixture observations, including a blank feedback form description. The denied demo reads the first fixture, then proposes a synthetic origin outside the run policy and stops. Each JSON trace contains proposals, gateway results and observations labelled `synthetic_fixture`. Both workflows have zero network dispatches. The operator-approved scope covers offline development. The Stage 05 runtime and Stage 06 shared-boundary gates remain open. Selecting `--adapter external-llm` exits before running the workflow because provider connectivity requires a separate review.

The demo uses in-memory audit by default. To retain structured evidence, pass `--audit-file stage08-audit.sqlite` and use a new path for each run. Keep generated evidence outside version control. To reproduce the concurrent kill-switch check, run `python -m pytest -q tests/test_stage08.py -k stop_wins`. The test checks denial and audit records for the interrupted proposal and the next proposal.

### Fresh clone

Use Python 3.12. The package also supports Python 3.13. Create a virtual environment in the repository.

```sh
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Install the exact runtime, test and tooling versions and check the scaffold.

```sh
python -m pip install --no-deps --only-binary=:all: -r requirements-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
python -m ruff check src tests
python -m ruff format --check src tests
python -m mypy
python -m pytest
```

Start the local health server with `python -m guardrails`. From a second terminal, request `http://127.0.0.1:8000/health` with `curl.exe http://127.0.0.1:8000/health` in PowerShell or `curl http://127.0.0.1:8000/health` in Bash.

```json
{"status":"ok","stage":"scaffold","execution_enabled":false}
```

The launcher fixes the bind address to IPv4 loopback. Its sole setting is `GUARDRAILS_LOG_LEVEL`, which defaults to `info` and also accepts `warning`, `error` or `critical`. Invalid or unknown `GUARDRAILS_` settings fail startup.

### Docker Compose

With Docker Engine and Compose running, run the following from the repository.

```sh
docker compose config --quiet
docker compose up --build --wait --wait-timeout 60
docker compose ps
docker compose down
```

Compose runs the same health API with container networking disabled and no published ports. The container health check uses its own loopback interface. The package install and image pull need access to their registries during setup. The running scaffold has no lab or broker services.

## Repository layout

| Location | Purpose | Status |
| --- | --- | --- |
| Repository root | Agent governance, onboarding, authorized use, workflow, and change history | Stage 00 |
| [.github](.github/) | Pull request template | Stage 00 |
| [docs](docs/) | Source documents, design, roadmap, and evidence records | Stage 00 |
| `src/`, `tests/` | Health scaffold, policy evaluator and component tests | Stages 03–04 |
| `compose.yaml`, `Dockerfile`, `pyproject.toml`, `requirements*.lock` | Health container, Python build configuration and pinned dependencies | Stage 03 |

## Find the project documents

| Topic | Documents |
| --- | --- |
| Scope and design | [Overview](docs/PROJECT_OVERVIEW.md), [requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [threat model](docs/THREAT_MODEL.md), [known limitations](docs/KNOWN_LIMITATIONS.md) |
| Execution and decisions | [Implementation plan](docs/IMPLEMENTATION_PLAN.md), [progress](docs/IMPLEMENTATION_PROGRESS.md), [model usage](docs/MODEL_USAGE_LOG.md), [decision log](docs/DECISION_LOG.md), [changelog](CHANGELOG.md) |
| Verification and research | [Testing strategy](docs/TESTING_STRATEGY.md), [experiment plan](docs/EXPERIMENT_PLAN.md), [experiment results](docs/EXPERIMENT_RESULTS.md), [traceability](docs/RESEARCH_TRACEABILITY.md) |
| Contribution and authorized use | [Contributing](CONTRIBUTING.md), [security](SECURITY.md) |
| Original sources in authority order | [Stage guide](docs/Codex_Stage_by_Stage_Implementation_Guide_Updated.md), [implementation specification](docs/Codex_Implementation_Spec_AI_Agent_Guardrails.md), [proposed system](docs/AI_Agent_Guardrails_Proposed_System.md) |

Effectiveness, performance overhead, and novelty are **UNVERIFIED**. See [experiment results](docs/EXPERIMENT_RESULTS.md) for the evidence status.
