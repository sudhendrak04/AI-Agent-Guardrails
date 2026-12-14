# Guardrails for Authorized AI Website-Testing Agents

This final-year IT research project asks whether independent network destination checks and session limits reduce actual unauthorized effects in local website-testing tasks while preserving legitimate work. The proposed prototype places deterministic enforcement outside the AI model and records both proposed actions and independently observed effects.

## Status and setup

Stage 03 provides a health-only FastAPI scaffold. The startup check opens a temporary in-memory SQLite database and runs a probe. The health response reports that execution is disabled. Stage 04 adds a standalone policy evaluator. The adapter, gateway, executor, audit, monitor and evaluation packages remain stubs. The teammate maintains the lab websites separately.

### Authorization policy

The MVP accepts only strict UTF-8 JSON. The [synthetic policy example](docs/examples/policy.json) uses a fixed, expired test window and grants no live access. Run `python -m pytest -q tests/test_policy.py` after setup to validate the example at its fixture time. The loader rejects duplicate keys, unknown fields and inactive policies. General YAML syntax is unsupported.

The evaluator checks exact HTTP origins and paths for GET and HEAD. It rejects percent-encoded paths and all queries, including an empty `?`. See [known limitations](docs/KNOWN_LIMITATIONS.md) for measurement implications. An ALLOW decision alone cannot dispatch a request.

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
