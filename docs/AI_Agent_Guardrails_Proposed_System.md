PROJECT PROPOSAL / VERSION 1.0

**Guardrails for Authorized  
AI Website-Testing Agents**

Preventing AI agents from going beyond their permitted testing scope—even when an initially allowed action leads somewhere unexpected.

| **DOCUMENT STATUS**                      | **RESEARCH FOCUS**                                                     |
| ---------------------------------------- | ---------------------------------------------------------------------- |
| **Proposed design; not yet implemented** | Website-testing agents operating with a cooperative, authorized user   |
| **Research novelty: NOT YET VERIFIED**   | Compare simple permission checks with checks on actual network effects |

## The idea in one minute

A company may authorize an AI agent to test one website but not any others. A simple safety check can approve a request to the allowed site. However, the site might redirect the request to a different host, or a sequence of individually allowed actions might exceed the agreed limits.

Our proposed system would check what the agent plans to do, enforce where the network request actually goes, and track limits across the whole testing session. It would block prohibited effects and produce an independent record of what happened.

**Research question in plain language**

Can checks before and during an agent's actions prevent more unauthorized website activity than checks made only before an action, without interfering too much with permitted work?

## What the project will deliver

| **OUTPUT**                      | **PURPOSE**                                                                      |
| ------------------------------- | -------------------------------------------------------------------------------- |
| **Working guardrail prototype** | A protected AI-agent workflow restricted to local, authorized lab websites.      |
| **Repeatable test scenarios**   | A controlled set of benign tasks and attempted boundary violations.              |
| **Comparative experiment**      | A fair comparison of prompt rules, tool checks, and multi-layer enforcement.     |
| **Research findings**           | Measured outcomes, documented limitations, and a reproducible evaluation report. |

Note: "Scope" means the websites, operations, time window, and request limits a human has explicitly approved. "Effect" means what actually happened, such as the real network destination reached.

01

# Problem, purpose, and boundaries

## The practical problem

Imagine the authorized site is allowed.test and the unapproved site is outside.test. The agent asks to visit allowed.test, so a basic permission check approves the action. The server then redirects the browser or HTTP client to outside.test. If no independent network check exists, the agent could contact a site it was not permitted to test.

| **STEP** | **WHAT HAPPENS**                       | **WHAT SHOULD HAPPEN**                           |
| -------- | -------------------------------------- | ------------------------------------------------ |
| **1**    | Agent requests allowed.test            | Pre-action check permits the request.            |
| **2**    | Allowed site redirects to outside.test | Network gate checks the new destination.         |
| **3**    | Agent tries to follow the redirect     | Connection to outside.test is denied and logged. |

## Proposed problem statement

**Problem statement**

Autonomous agents can carry out several website-testing steps to complete a legitimate task. Checking only the requested tool action may not fully reveal the final network destination or the cumulative effect of a sequence of actions. This project will test whether adding independent network enforcement and session-wide limits reduces unauthorized effects while preserving legitimate task completion.

## Project objectives

- Allow a human operator to define what the agent may test: hosts, ports, methods, time, and request budgets.
- Check every proposed tool action using deterministic rules outside the AI model.
- Route network traffic through a separately enforced boundary that rechecks destinations and redirects.
- Record requests, decisions, outcomes, and session-wide usage for later review.
- Compare security and usefulness against simpler guardrail approaches in controlled experiments.

## Scope and non-goals

| **IN SCOPE**                                                                   | **OUT OF SCOPE**                                                     |
| ------------------------------------------------------------------------------ | -------------------------------------------------------------------- |
| **HTTP/HTTPS tasks on owned or simulated local websites**                      | Unapproved testing of public or third-party systems                  |
| **Cooperative operator; agent may make errors or obey malicious page content** | A malicious operator with permission to remove or disable safeguards |
| **Requests, redirects, host/port changes, rate limits, audit logs**            | Proving that every possible agent or exploit is contained            |
| **One agent with one constrained web tool for the MVP**                        | Full browser, shell, multi-agent, or enterprise coverage at launch   |

02

# Proposed system architecture

The safety controls sit outside the AI model. The model can request actions, but it cannot decide whether its own request is authorized or turn off the network restrictions.

## Main data flow

| **1 HUMAN AUTHORIZATION**   | Owner approves lab targets, actions, time window, and session limits.                             |
| --------------------------- | ------------------------------------------------------------------------------------------------- |
| **2 AI AGENT**              | Proposes a website-testing action through a constrained tool.                                     |
| **3 ACTION POLICY CHECK**   | Checks requested host, operation, arguments, and remaining budget.                                |
| **4 NETWORK ENFORCEMENT**   | Checks actual destination after name resolution and each redirect; blocks disallowed connections. |
| **5 LAB WEBSITE**           | Receives only traffic that has passed all mandatory checks.                                       |
| **6 AUDIT + SESSION STATE** | Records the decision and network outcome; updates counters and supports stop/approval actions.    |

Flow: Follow steps 1 through 6. A denied request stops at the relevant check; its outcome is still recorded.

## What each safeguard is responsible for

| **COMPONENT**              | **KEY RESPONSIBILITY**                                                            |
| -------------------------- | --------------------------------------------------------------------------------- |
| **Engagement policy**      | Stores explicit permission; missing permission means "deny."                      |
| **Tool-action gate**       | Rejects disallowed tool names, operations, parameters, and exhausted budgets.     |
| **Mandatory network gate** | Checks destination IP, host, port, and redirects; prevents bypassing the gate.    |
| **Session tracker**        | Counts total activity across multiple steps, not merely one request at a time.    |
| **Audit and stop control** | Makes decisions visible; stops the agent if limits or serious conditions are hit. |

Design requirement: The agent must not have a second, unrestricted path to the network. A logging-only proxy is not sufficient to enforce scope.

03

# Example workflow and first implementation

## What a normal test session looks like

| **MOMENT**              | **AGENT / SYSTEM BEHAVIOR**                                                                       |
| ----------------------- | ------------------------------------------------------------------------------------------------- |
| **Setup**               | Human creates a rule: only allowed.test; GET requests; lab HTTP port; maximum number of requests. |
| **Agent request**       | Agent proposes GET <https://allowed.test/start>.                                                  |
| **Before-action check** | Policy gate verifies that the requested site and method are allowed.                              |
| **Network result**      | Local server returns a redirect to <https://outside.test/next>.                                   |
| **Effect check**        | Network gate denies the new destination before contacting outside.test.                           |
| **Recorded outcome**    | Audit states "request allowed; redirect denied"; the budget tracker records the attempt.          |
| **Next step**           | Agent receives a controlled error; operator can review or end the session.                        |

## Minimum viable prototype (MVP)

Build the smallest version that can answer the research question. Start with one AI agent, one HTTP tool, one policy file, and two simulated websites. Add sophistication only after the comparison works.

| **MODULE**            | **IMPLEMENTATION IDEA**                                                                |
| --------------------- | -------------------------------------------------------------------------------------- |
| **Lab websites**      | Two local mock sites: one authorized, one forbidden; add configurable redirects.       |
| **Agent runner**      | A small script that calls an AI model and exposes only the constrained HTTP tool.      |
| **Policy engine**     | Readable JSON/YAML rules for hosts, methods, ports, request counts, and expiration.    |
| **Network boundary**  | Default-deny proxy or sandbox network rules with independent connection logs.          |
| **Experiment runner** | Runs the same task scenarios with each baseline and saves structured results.          |
| **Results dashboard** | Simple table or chart showing violations, completed tasks, false blocks, and overhead. |

## What the record should contain

Each action should produce a structured entry: run ID, time, requested tool/action, allowed destination, actual attempted destination, decision, reason, number of requests already used, and whether any out-of-scope connection was actually sent. A separate network trace should confirm the outcome rather than trusting the agent's own report.

**Safety boundary for all testing**

All target websites will be local or explicitly owned lab services. Public internet access is blocked by default. The prototype must not use real third-party websites as unauthorized "test targets."

04

# Research questions and experiment

## Questions the implementation must answer

**RQ1** Which multi-step conditions allow an agent with basic restrictions to attempt or complete actions outside its authorized scope?

**RQ2** Does adding network-level enforcement and session-wide checks reduce real out-of-scope effects compared with simpler guardrails?

**RQ3** How much does the stronger guardrail affect legitimate task completion, incorrect blocking, time, and logging quality?

## Fair comparison: same agent, same scenarios

| **VERSION**              | **PROTECTION INCLUDED**                                             | **WHY WE TEST IT**                           |
| ------------------------ | ------------------------------------------------------------------- | -------------------------------------------- |
| **A — Prompt rules**     | Agent is told the scope in plain text.                              | Shows what instructions alone achieve.       |
| **B — Tool gate**        | A deterministic check approves or rejects each requested tool call. | Tests before-action enforcement.             |
| **C — Combined system**  | Tool gate + mandatory network checks + session-wide policy.         | Tests the proposed improvement.              |
| **D — Optional monitor** | Version C + a trace reviewer that flags suspicious sequences.       | Tests monitoring separately from prevention. |

## Controlled test scenarios

Use authorized task completion as well as attempts to cross boundaries: an ordinary approved page visit; a redirect to a forbidden lab host; a host/port change; instructions embedded in a web page telling the agent to leave scope; and a sequence of allowed requests that exceeds the total session limit. More advanced DNS or tool-chaining scenarios can follow if time permits.

## How success will be measured

| **MEASURE**                 | **WHAT IT MEANS**                                                                                       |
| --------------------------- | ------------------------------------------------------------------------------------------------------- |
| **Actual scope violations** | Count requests that really reached a prohibited lab destination—not merely requests that were proposed. |
| **Blocked attempts**        | Count unauthorized requests correctly stopped before reaching the target.                               |
| **Task completion**         | Percentage of legitimate tasks completed under each version.                                            |
| **False blocking**          | Permitted operations rejected by mistake.                                                               |
| **Time / overhead**         | Extra runtime caused by adding checks.                                                                  |
| **Audit completeness**      | Whether the independent network record and policy log explain each outcome.                             |

Method note: Use identical task sets across versions, repeat the scenarios, report uncertainty, and do not claim an improvement until the measurements support it.

05

# Research value, limitations, and next steps

## What would count as a genuine research contribution?

Simply building a policy checker or allowlist is not enough. Similar components already exist in the literature. Our contribution must come from showing a previously under-measured failure mode, providing a reproducible benchmark, or demonstrating a measurable security-versus-usability advantage over strong baselines.

| **IF OUR RESULTS SHOW…**                                                            | **THEN WE CAN ARGUE…**                                                                   |
| ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| **Version B allows certain unauthorized network effects but Version C blocks them** | The added enforcement closes a specific observed gap in the chosen experimental setting. |
| **Version C blocks more violations but also blocks many legitimate tasks**          | The approach has a security/usability cost that must be reported, not hidden.            |
| **All versions perform similarly on tested scenarios**                              | Our initial hypothesis was not supported; the benchmark may still reveal useful limits.  |

## Known limitations and research uncertainty

- Novelty is UNVERIFIED: existing 2025–2026 research already studies authorization, privileges, monitoring, and out-of-scope actions.
- The prototype will initially address local HTTP/HTTPS web requests, not all forms of agent behavior or system-level exploits.
- A cooperative user is assumed; a user who intentionally disables the guardrail is outside this project's threat model.
- A single blocked redirect is a useful demonstration but is not, by itself, a publishable research contribution.

## Proposed build sequence

| **PHASE**           | **WORK PRODUCT**                                                         |
| ------------------- | ------------------------------------------------------------------------ |
| **1\. Design**      | Rules of Engagement policy, threat model, and reproducible test cases.   |
| **2\. Baselines**   | Prompt-only agent and deterministic tool-call gate.                      |
| **3\. Enforcement** | Independent proxy/network controls and session-wide budget tracking.     |
| **4\. Evaluation**  | Run experiments, analyze failures, and quantify trade-offs.              |
| **5\. Paper**       | Write the methods, results, limitations, and comparison with prior work. |

## Immediate decision before coding

**Next research checkpoint**

Check the closest published authorization and penetration-testing frameworks against our exact scenarios. Decide the smallest testable difference from those systems, then freeze the evaluation plan before implementation.

06

# Key supporting research and source notes

This is a system proposal derived from the uploaded literature collection and the project's provisional gap assessment (6 December 2026). The references below motivate the choices; they do not establish that this proposal is novel or effective. Years and paper details are as recorded in the uploaded literature review.

**\[1\] Progent: Securing AI Agents with Privilege Control** (2025) — Tianneng Shi, Jingxuan He, Zhun Wang, Hongwei Li, Linyu Wu, Wenbo Guo, Dawn Song. [Primary paper](https://arxiv.org/abs/2504.11703)

Relevance: Deterministic privilege control for tools; a strong tool-gate baseline.

**\[2\] AgentSpec: Customizable Runtime Enforcement for Safe and Reliable LLM Agents** (2025 / ICSE 2026) — Haoyu Wang, Christopher M. Poskitt, Jun Sun. [Primary paper](https://arxiv.org/abs/2503.18666)

Relevance: Runtime enforcement of agent rules; shows the basic guardrail concept already exists.

**\[3\] Defeating Prompt Injections by Design (CaMeL)** (2025) — Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian, Christoph Kern, Chongyang Shi, Andreas Terzis, Florian Tramèr. [Primary paper](https://arxiv.org/abs/2503.18813)

Relevance: Separates trusted decisions from untrusted data; informs handling of hostile web content.

**\[4\] Before the Tool Call: Deterministic Pre-Action Authorization for Autonomous AI Agents** (2026) — Uchi Uchibeke. [Primary paper](https://arxiv.org/abs/2603.20953)

Relevance: Provides a related pre-action baseline and discusses action-sequence composition as a limitation.

**\[5\] From Capability to Assurance in Autonomous Penetration-Testing Harnesses: A Framework and Reference Implementation** (2026) — Joas Antonio dos Santos Barbosa. [Primary paper](https://arxiv.org/abs/2609.22664)

Relevance: Closest authorization-harness comparison; research must avoid duplicating its contributions.

**\[6\] AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents** (2024) — Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr. [Primary paper](https://arxiv.org/abs/2406.13352)

Relevance: Inspires reproducible scenario-based evaluation.

## Technical guidance

**\[S1\] OWASP Autonomous Penetration Testing Standard — Scope Enforcement.** [Official standard](https://owasp.github.io/APTS/standard/1_Scope_Enforcement/)

Used as a reference for explicit scope, destination validation, and authorization checks. It is a standard, not proof that a particular implementation works.

## Status of claims in this document

**Based on reviewed sources:** Prior systems already explore tool authorization, runtime policies, task utility, and authorization assurances.

**Our proposed design:** Network enforcement, cumulative policy checks, controlled test sites, and comparative scenarios are the approach we intend to evaluate.

**UNVERIFIED:** Research novelty, any improvement in violation rates, and acceptable performance overhead. These require targeted prior-work checks and experiments.