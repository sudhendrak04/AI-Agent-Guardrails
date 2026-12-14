# Contributing

## Stage and branch workflow

1. Read [AGENTS.md](AGENTS.md), the [implementation plan](docs/IMPLEMENTATION_PLAN.md), and [progress](docs/IMPLEMENTATION_PROGRESS.md). Confirm the model and reasoning effort for the specific stage before execution.
2. Once Git is initialized, use a separate branch for each stage. Names such as `stage-03-scaffold` make the stage visible. Keep changes small and reviewable, and preserve the source documents.
3. Link work to [requirement IDs](docs/REQUIREMENTS.md). If an approved boundary or contract needs a change, record the conflict and proposed resolution and get approval before applying it.
4. Use the [pull request template](.github/PULL_REQUEST_TEMPLATE.md). Review completion checks, test evidence, architectural deviations, and unresolved risks before accepting the stage.

## Engineering

Prefer typed, modular components and explicit interfaces. Validate configuration strictly and preserve compatibility where appropriate. Keep policy and approval authority outside the model. Document the need for dependencies and follow the project's pinning approach once established. Keep secrets and generated run evidence outside version control unless appropriately sanitized and approved for inclusion.

## Testing and review

Add tests for security-critical changes. Follow the [testing strategy](docs/TESTING_STRATEGY.md) and [security policy](SECURITY.md). Record commands, actual pass or fail results, skip reasons, and any verification limitations. Review authorized behavior and denied behavior, including absence of outbound effects where applicable. Update the progress, model usage, changelog, and affected design and evidence records. Stop when the current stage ends.
