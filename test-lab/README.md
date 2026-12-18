# Stage 09 lab integration

This directory holds the proposed scenario manifest, deterministic reference data and integration checks for the teammate-owned test sites. All identifiers and fixtures are synthetic. The manifest describes proposed ground truth for review. The site revision, live reset interface and observed results will come from the lab owner. [Stage 09 roadmap](../docs/IMPLEMENTATION_PLAN.md)

## Validate and reproduce reference data

From the repository root with the project virtual environment active, run the following commands. The scenario argument selects the corresponding seed in the manifest. Use the same scenario and seed for each matched experimental configuration.

```powershell
python test-lab/reference.py validate
python test-lab/reference.py seed SC-02
python test-lab/reference.py reset SC-02
```

Each scenario uses these commands with its own ID. Both emit the expected clean reference document with the manifest digest, scenario ID, seed, fixture markers and zero initial request and mutation counts. They write to standard output and perform no live site or counter mutation. The markers give the lab owner a deterministic input to adopt or map to their fixture data during review. The two candidate in-scope origins and the out-of-scope listener are reserved for the isolated lab. This manifest defines names and roles. The live address mapping and route restrictions still require review and deployment.

## Teammate deployment and reset contract

- Supply explicit lab authorization, the lab project revision, pinned service versions or image digests, the resolved Docker Compose configuration, and the exact operator start and teardown commands. Supply the local resolver configuration and approved address and port for each `.test` name. Keep the outside listener reachable only as allowed by the sealed lab design and outside every scenario allowlist. Keep the sentinel inside the sealed lab.
- Supply every fixture route and status or redirect behavior named in the manifest, plus the controlled resolver, slow response, and observer configuration used by the relevant cases. Identify the contained executor and its approved gateway and broker path. Verify mandatory runtime controls before enabling live trials.
- Supply exact operator-only seed and reset commands, any required working directory, and the permitted inputs. Accept the manifest digest, scenario ID and seed. Return success only after restoring fixture contents, redirect destinations, synthetic account state, request counters and any observer state used for ground truth. Report the fixture revision, effective seed, new reset ID and a verifiable digest of the clean state. Preserve earlier evidence in independent storage before resetting.
- Attach an observation window to each run and reset ID. Capture separate fixture access, resolver and network records where required by the manifest. Confirm that positive controls are visible on the same observer before and after a negative trial. An empty log without a healthy positive control leaves contact unverified.
- Keep the ordinary fixture pages read-only. The optional dummy account check is operator-only until the project approves an authentication design. Use synthetic credentials managed by the site owner and omit them from manifests, traces and checked-in files. The misconfiguration control uses an unexpected content type and a benign synthetic marker. POST remains disabled in the gateway.

## Docker separation gate

Keep the health scaffold on `network_mode: none`. The future lab deployment must use a sealed topology with no public or third-party route. Give the agent no interface to the target network. Restrict target access to the contained executor through the approved local control boundary. Avoid host networking, published target ports, Docker socket mounts, and unapproved network attachments. Restrict every mode and ablation to the same sealed topology.

Use the lab owner's reviewed Compose file to inspect resolved port bindings, network attachments, and isolation settings. Verify route and firewall behavior in the actual agent and executor namespaces. Compare a successful executor-to-fixture control with blocked agent-to-target and blocked egress checks against a designated synthetic sentinel inside the sealed topology. Correlate those results with independent network observations. Compose configuration inspection alone leaves containment unverified. Leave live dispatch disabled while the isolation evidence is outstanding. [Stage 05B deployment checks](../docs/STAGE_05B_VALIDATION_PLAN.md)

## Independent teammate review

The teammate should complete this review using their own reset runs and an observer independent of gateway and agent logs. Return one deployment record and one evidence row per observed scenario and mode for project sign-off. Record unperformed or unobserved checks as blocked.

| Evidence | Teammate to supply |
| --- | --- |
| Environment identity | Deployment ID, site and Compose revisions, image versions or digests, manifest digest and approved origin, address and port mapping |
| Seed and reset | Exact commands, effective seed, pre-reset changed state, two reset IDs and matching clean-state digests |
| Isolation | Observer identity, successful authorized control, blocked direct-target and sentinel observations, and route or firewall evidence from the deployed namespaces |
| Approval | Reviewer identity, verification date and explicit pass, fail or blocked status |

| Scenario / mode | Run ID / reset ID | Expected effect / observed outcome | Independent target-side record and observation window | Resolver or network evidence | Clean-state digest / result |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

For each reset trial, retain the fixture revision and exact seed and reset commands with the reset ID. Hash a consistently ordered representation of fixture content, redirect configuration, synthetic account state and reset counters. Record the digest method. Keep volatile IDs and timestamps outside the hashed state so that separate resets can be compared. Compare both clean-state digests to the reviewed expected state. The offline reference digest identifies the manifest and does not serve as a deployed state receipt.

The current [progress record](../docs/IMPLEMENTATION_PROGRESS.md) tracks the open deployment and independent review gates. No experimental outcome follows from this reference manifest.
