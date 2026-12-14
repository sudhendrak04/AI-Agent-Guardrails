# Project overview

## Problem and motivation

A website-testing agent may start with an approved request and still reach an unauthorized destination after a redirect. A sequence of individually permitted requests can exceed the operator's limits. Untrusted site content may also influence the agent to propose actions beyond its authorization. A tool-call decision alone does not establish what happened on the network.

## Objectives

- Let a human specify the approved local testing scope, time window, and limits.
- Enforce scope before tool execution and independently at the network destination and redirect boundary.
- Maintain session-wide limits, operator approvals, stop controls, and an auditable record of actual effects.
- Compare prompt-only, tool-gated, and combined enforcement using matched, repeatable scenarios.

## Scope and non-goals

The MVP targets one agent adapter and one constrained HTTP tool in a sealed lab with synthetic data. The deterministic mock provides a repeatable starting point. A teammate provides the test websites. Public or third-party targets, browser and shell automation, offensive payloads, operator tampering, enterprise coverage, and formal containment proofs are outside scope.

## Proposed contribution

The project aims to produce a reproducible comparison of pre-action authorization and checks on actual effects, with measures of security and legitimate-task utility. The [experiment plan](EXPERIMENT_PLAN.md) records the proposed comparison, and [research traceability](RESEARCH_TRACEABILITY.md) links it to requirements and evidence. Novelty and measured effectiveness are **UNVERIFIED**. Comparisons with closest prior work and controlled results are required before drawing those conclusions.

Source: [Proposed System](AI_Agent_Guardrails_Proposed_System.md).
