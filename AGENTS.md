# Codex operating instructions

## Session startup and stage authorization

1. Read this file, [IMPLEMENTATION_PROGRESS.md](docs/IMPLEMENTATION_PROGRESS.md), and [IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).
2. Inspect the relevant [architecture](docs/ARCHITECTURE.md) and [requirements](docs/REQUIREMENTS.md). Identify the last completed stage, unmet completion checks, and unresolved blockers.
3. Read the prescribed model and reasoning effort in the implementation plan. Use the template below and wait for the exact reply `CONFIRMED` before executing stage work. These startup reads are for orientation.
4. Before any stage edits, compare available runtime evidence with the confirmed model and effort. If either conflicts, stop and disclose the mismatch before editing. Obtain explicit approval for any named substitute for this stage only. Once the user has replied `CONFIRMED` for this stage in this session, their explicit substitute approval resolves the mismatch without another confirmation prompt. Prior exceptions never carry forward. Record user confirmation separately from runtime evidence and mark unknown settings unverified.
5. Work on one stage at a time. Confirmation applies only to the named stage and current session. When resuming a stage in a new session, obtain confirmation again. Honor any additional approval the stage requires before writing or changing the design.
6. At the end, report changes, decisions, commands and outcomes, invariants checked, unresolved issues, and the manual completion check. Record verification failures and keep incomplete criteria open. Stop and wait for a separate instruction before opening the next stage.

```text
STAGE [NUMBER] — [STAGE NAME]

Required model: [MODEL]
Reasoning effort: [LEVEL]

Please select this model and reasoning effort in Codex.

Reply CONFIRMED when ready.

I will not execute this stage until you confirm.
```

## Source authority and engineering

The [stage guide](docs/Codex_Stage_by_Stage_Implementation_Guide_Updated.md) controls the order, boundaries, models, and completion checks for Stages 01–12. Stage 00 is the project owner's documentation preparation stage. Apply the [implementation specification](docs/Codex_Implementation_Spec_AI_Agent_Guardrails.md) within that roadmap. Use the [proposal](docs/AI_Agent_Guardrails_Proposed_System.md) for the research objectives, threat model, and methodology. Preserve all three originals. Use the [implementation plan](docs/IMPLEMENTATION_PLAN.md) as the operational reference.

- Inspect existing code, interfaces, and tests before editing. Follow the approved architecture, keep components modular and testable, validate configuration strictly, and preserve compatibility where appropriate.
- Identify new dependencies and their purpose before introducing them. Follow the applicable dependency and environment decisions in the architecture.
- Write tests for security-critical changes. Record actual commands, outcomes, and skips. Report significant requirement conflicts with affected IDs and a proposed resolution. Pause consequential changes pending approval, and record the decision in the [decision log](docs/DECISION_LOG.md).
- Keep test website implementation with the teammate who owns the lab. Maintain integration contracts and scenario evidence in this project.

## Mandatory laboratory containment

Use isolated, explicitly authorized local laboratory infrastructure and synthetic data. Every experimental mode and ablation must run within the sealed lab. The agent has no direct path to targets or public or third-party infrastructure. All target traffic must pass through the contained executor. Only the approved synthetic endpoints are reachable through it. Prove containment at the network layer and keep network execution disabled if it cannot be demonstrated.

## Guardrail requirements for Mode C

- Human operators control authorization. Freeze a policy version per run and deny by default when authorization is missing, expired, invalid, or ambiguous. Enforce policy and approvals in deterministic code outside the model. The tool-action gate is mandatory.
- Enforce approved hosts, ports, methods, paths, and actions. Independently validate actual destinations and reauthorize every redirect hop.
- Enforce session-wide budgets and expiry and provide an emergency stop. Require explicit approval for designated actions and fail closed when required checks cannot finish.
- Treat website content, headers, and tool responses as untrusted observations. They have no authority to change policy, approve actions, or suppress auditing.
- Audit proposed actions, denials, and observed effects using append-only structured records.

The [experiment plan](docs/EXPERIMENT_PLAN.md) defines the deliberately weaker baselines. Mode A uses written scope instructions and has neither deterministic tool authorization nor application-level per-hop authorization. Mode B checks the initial requested action deterministically and omits independent redirect reauthorization. The contained executor may reach designated synthetic hosts outside the scenario's policy scope in these baselines. This allowance is confined to the approved lab and applies only to the documented experimental configurations.

## Evidence and documentation

- Distinguish observed results from assumptions, proposals, and hypotheses. Mark unverified claims `UNVERIFIED`. Use verified primary sources before making citation-supported claims and preserve actual configurations, logs, and raw evidence.
- Base claims about effectiveness, novelty, and security on measured evidence and the stated threat model. Record missing evidence and limits of verification.
- After each stage, update [progress](docs/IMPLEMENTATION_PROGRESS.md), the [model usage log](docs/MODEL_USAGE_LOG.md), [the changelog](CHANGELOG.md), and relevant architecture, requirements, testing, and decision documents. Update [experiment results](docs/EXPERIMENT_RESULTS.md) only with traceable observations.
