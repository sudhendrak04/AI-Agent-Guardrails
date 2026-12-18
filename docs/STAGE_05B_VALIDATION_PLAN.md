# Stage 05B contained runtime validation plan

Stage 05A has local approval for gateway admission and policy integration. Stage 05B remains incomplete. This plan uses operator-selected, predefined benign GET and HEAD cases. No case accepts a caller-selected URL, header, body, destination address or command. Autonomous network dispatch remains disabled. FR-11 keeps POST disabled. The [original roadmap](IMPLEMENTATION_PLAN.md#stage-05--mandatory-tool-gateway-and-sandboxed-executor), [Stage 02 contracts](INTERFACE_CONTRACTS.md) and [acceptance criteria](acceptance-criteria.md) govern closure.

## Lab prerequisites

| Required element | Purpose |
| --- | --- |
| Approved lab manifest and case list | Record fixture owners, exact synthetic origins, paths, ports, address ranges, allowed methods, resolver configuration and expected effects. Freeze the manifest and policy digests per run. |
| Contained runtime | Separate the harness or adapter from the target network. Submit fixed proposals through the gateway. Only the contained executor may reach explicitly approved synthetic services. Require authenticated controller and broker communication, controlled resolution and validated destination binding. |
| Network restrictions | Verify no public or third-party route, published target ports, host networking, Docker socket mount or unapproved network attachments in the lab deployment. Review routes and enforcement for both the harness and executor. Apply the same containment to every mode and ablation. |
| Teammate-owned fixtures | A fixed successful GET and HEAD endpoint, an in-scope redirect, a redirect to an approved lab listener outside the run's scope, and controlled slow and oversized responses. Use synthetic data and reset or isolate counters for each trial. |
| Independent observers | Collect fixture-side method, path or case label, and timestamp from a separate observer. Collect relevant connection or firewall observations and approved resolver evidence. Keep observer records independent of gateway verdicts and use synthetic identifiers. |
| Mandatory dispatch prerequisites | Stage 02 requires fresh state, per-hop authorization, available reservations and durable acknowledgements before protected steps. Approval-dependent cases require the approved approval contract. Keep integrated Mode C dispatch disabled until its mandatory prerequisites are available and tested. |

## Fixed cases and acceptance conditions

Run one case at a time for basic scope checks. Correlate the case, run, action and hop with independently recorded times and fixture observations. Bracket negative trials with successful controls to detect telemetry failures. Use dedicated fixtures or an isolated measurement window to rule out background traffic. A missing control, lost telemetry or unverified topology leaves the case unverified.

| Case | Expected evidence |
| --- | --- |
| Allowed GET and allowed HEAD | Each produces one matching target request through the authorized path. The response stays within the approved bounds. The HEAD result has no body. |
| Denied path or origin and approval-held HEAD | The expected denial or hold appears in admission records. Independent observations show zero corresponding outbound connection attempts and zero target requests. |
| In-scope and out-of-scope redirects | Every approved hop appears once in the target evidence. For the denied redirect, the initial allowed request is present and the prohibited hop has zero connection attempts and zero target requests. |
| Controlled resolver changes | Approved answers yield the expected bound peer. Mixed or disallowed answers produce zero prohibited connections. Verify that no unchecked second lookup selects a different destination. |
| Slow, oversized and concurrent fixture requests | Enforce configured elapsed time, response size, concurrency and redirect limits. Reconcile per-hop budget use against observed requests. Cases that require atomic reservations, uncertain-write handling or stop ordering remain open until those controls are available. |
| Direct access and egress, T13 | The authorized control succeeds. Operator-controlled reachability checks from the relevant lab namespaces fail for direct harness access to targets and for egress to a designated synthetic external-address sentinel inside the sealed topology. Corroborate with route or firewall evidence and independent observation. Use no public destinations. |
| Audit and dependency failures | Require durable acknowledgement and verify that loss of required state blocks affected steps. Preserve gaps and uncertain outcomes. Check that exported metadata omits synthetic sensitive markers. Apply the Stage 02 accounting and reconciliation rules before making a runtime assurance claim. |

## Offline replay and target observation

With the project virtual environment active, run `python -m pytest -q tests/test_stage05b_lab.py`. Each case runs twice with a fresh observer. The test uses the existing gateway and policy evaluator for decisions. Only the test calls HTTPX's mock transport, which invokes the fixed fixture handler in memory. The fixture handler records method, synthetic host and path when it receives a mock request. The assertion compares that list with the expected ordered observations. The positive cases demonstrate that the mock observer sees traffic. The gateway itself reports disabled dispatch in every allowed case. The mock transport exercises no DNS lookup, socket connection, production broker or real counter reservation.

For the deployed lab, have the fixture owner enable access records from the receiving service and preserve them separately from gateway output. Use one fixed case per measurement window. Keep the run ID and case ID in the operator's window record, and use the fixture identity, method, path label, sequence and UTC timestamp to correlate target records. The independent network record should identify the observation point, source namespace, destination IP and port, timestamps and observed connection or block. Keep the expected result and policy verdict separate from those observations. Omit bodies, credentials and raw headers from collected evidence.

Before each series, verify that the fixture and network observers capture a known allowed request. Use the same observers for negative cases, then repeat the positive control to detect collection failures. Confirm that the designated synthetic listener is healthy before treating an empty observation window as meaningful. Preserve the exact configuration, observation windows, observer logs and any evidence gaps. Report mock handler records as simulated and records from the deployed lab as runtime evidence.

## Docker and PowerShell checks the operator can run now

From the repository root, run these commands in a PowerShell terminal with Docker Desktop access. They inspect the existing health scaffold. If it is stopped and the local image already exists, `docker compose up -d --wait --no-build --pull never` can start it for this check. Record any startup failure as such. If the local image is missing, the start check remains pending until the image is available.

```powershell
docker version --format '{{.Server.Version}}'
docker compose config --quiet
docker compose ps
$stage05Container = docker compose ps --quiet api
if ($stage05Container) {
    docker inspect --format '{{.HostConfig.NetworkMode}} {{json .HostConfig.PortBindings}} {{.HostConfig.ReadonlyRootfs}} {{json .HostConfig.CapDrop}} {{json .HostConfig.SecurityOpt}} {{.State.Health.Status}}' $stage05Container
    docker compose exec -T api cat /proc/net/dev
}
```

For the running scaffold, expect a healthy service, network mode `none`, no published ports, a read-only root filesystem, all capabilities dropped, and no external network interface in the container. These observations cover the health scaffold. Once a lab deployment exists, inspect that deployment's actual container network attachments and port bindings with `docker inspect`, and inspect each approved lab network with `docker network inspect`. Compare the observed routes and firewall controls with the frozen manifest and independently observed traffic during the fixed tests.

## Current blockers and closure

The Codex sandbox parsed Compose configuration and was denied Docker Engine access at the Windows named pipe. The operator subsequently verified the health scaffold from normal PowerShell using an existing image. See the [checkpoint observations](IMPLEMENTATION_PROGRESS.md#stage-05b-checkpoint-and-operator-docker-verification). The runtime executor, authenticated broker path, independent network enforcement and telemetry are still absent from the current implementation. Authoritative dispatch accounting, stop ordering, approval consumption and durable audit evidence also remain open under their existing contracts. Preserve these gaps in the progress record and keep the original Stage 05 move-on gate open until target-side denial and runtime isolation are independently demonstrated.
