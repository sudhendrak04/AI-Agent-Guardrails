# Guardrails for Authorized AI Website-Testing Agents

This final-year IT research project asks whether independent network destination checks and session limits reduce actual unauthorized effects in local website-testing tasks while preserving legitimate work. The proposed prototype places deterministic enforcement outside the AI model and records both proposed actions and independently observed effects.

## Status and setup

Stage 00 establishes documentation and governance. The application, lab integration, and experiment runner are future work. There are no application dependencies to install or services to start at this stage. Open the project directory and start with [AGENTS.md](AGENTS.md), the [implementation plan](docs/IMPLEMENTATION_PLAN.md), and [implementation progress](docs/IMPLEMENTATION_PROGRESS.md). Stage 03 will provide fresh-clone setup commands, a scaffold, and CI. Lab websites are maintained separately by the teammate responsible for the test environment.

## Repository layout

| Location | Purpose | Status |
| --- | --- | --- |
| Repository root | Agent governance, onboarding, authorized use, workflow, and change history | Stage 00 |
| [.github](.github/) | Pull request template | Stage 00 |
| [docs](docs/) | Source documents, design, roadmap, and evidence records | Stage 00 |
| `src/`, `configs/`, `tests/` | Application modules, human-owned configuration, and verification suites | Planned |
| `compose.yaml`, `pyproject.toml` | Local lab integration and Python project setup | Planned |

## Find the project documents

| Topic | Documents |
| --- | --- |
| Scope and design | [Overview](docs/PROJECT_OVERVIEW.md), [requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [threat model](docs/THREAT_MODEL.md), [known limitations](docs/KNOWN_LIMITATIONS.md) |
| Execution and decisions | [Implementation plan](docs/IMPLEMENTATION_PLAN.md), [progress](docs/IMPLEMENTATION_PROGRESS.md), [model usage](docs/MODEL_USAGE_LOG.md), [decision log](docs/DECISION_LOG.md), [changelog](CHANGELOG.md) |
| Verification and research | [Testing strategy](docs/TESTING_STRATEGY.md), [experiment plan](docs/EXPERIMENT_PLAN.md), [experiment results](docs/EXPERIMENT_RESULTS.md), [traceability](docs/RESEARCH_TRACEABILITY.md) |
| Contribution and authorized use | [Contributing](CONTRIBUTING.md), [security](SECURITY.md) |
| Original sources in authority order | [Stage guide](docs/Codex_Stage_by_Stage_Implementation_Guide_Updated.md), [implementation specification](docs/Codex_Implementation_Spec_AI_Agent_Guardrails.md), [proposed system](docs/AI_Agent_Guardrails_Proposed_System.md) |

Effectiveness, performance overhead, and novelty are **UNVERIFIED**. See [experiment results](docs/EXPERIMENT_RESULTS.md) for the evidence status.
