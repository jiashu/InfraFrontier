# Implementation status

## v5.0.1 · Development baseline

Use `python3 dev.py bootstrap` for a dedicated environment, `doctor` for prerequisites and `check` for version consistency, bilingual guide validation and a temporary Pages build. The [roadmap](../../ROADMAP.md) links each milestone to its acceptance criteria. No project state migration is required. Production qualification remains separate.

## v5.0.0 · Lifecycle readiness

The CLI, authenticated console, API and offline report share a revision-bound view of stage gates, reviewer actions, affected artifacts and integration status. See [Lifecycle orchestration](../source/en/lifecycle.md).

The platform milestone combines generic project tests with one human-reviewed InfraFrontier cycle. The cycle closed with all seven stages complete, 14 approved current artifacts, 20 review records and 11 passing evidence checks. A restore drill verified 27 objects. The local exercise did not deploy software. Production qualification remains separate.

## v4.9.4 · Project identity and scale

Bind new managed copies to project identity and measure concurrent coordinator reads. See [Project identity and scale](../source/en/isolation.md).

## v4.9.3 · Qualification scenarios

Run declarative scenarios against pinned plans and distinguish simulated checks from release sign-off. See [Qualification scenarios](../source/en/scenarios.md).

## v4.9.2 · Isolated onboarding

Review a pinned preview before creating an isolated local copy. See [Isolated onboarding](../source/en/onboarding.md).

## v4.9.1 · Project independence

Core validation runs without optional case studies. The platform release requires human-reviewed self-management and generic tests. See [Project independence](../source/en/independence.md).

## v4.9 · Lifecycle orchestration

Seven opt-in profiles gate dispatch, integration and release on reviewed evidence. The coordinator preserves the original workflow for projects that have not enrolled. See [Lifecycle orchestration](../source/en/lifecycle.md).

## v4.8 · Verification engineering

Formal verification links independently reviewed test cases to attested candidate runs. Integration requires current passing coverage when formal tests are registered. See [Verification engineering](../source/en/verification.md).

## v4.7 · Traceability and impact

Trace declared relationships, compare revisions and invalidate dependent approvals. Resolve outstanding artifact holds before integration. See [Traceability and impact](../source/en/traceability.md).

## v4.6 · Detailed design

Review HLD, interface and LLD revisions and bind approved design inputs to managed tasks. Existing tasks can opt in individually. See [Detailed design](../source/en/design.md).

## v4.5 · Architecture governance

Validate approved components and ADRs, inspect architecture coverage and generate diagrams. The original architecture command still checks imports independently. See [Architecture governance](../source/en/architecture-review.md).

## v4.4 · Requirements engineering

Version requirements on a separate Git branch, review their structured fields and export an approved specification. Registered execution requirements require matching review before change approval. See [Requirements engineering](../source/en/requirements.md).

## v4.3 · Local review console

An optional local browser console supports authenticated approval and review history. Existing offline reports remain read-only. See [Local review console](../source/en/console.md).

## v4.2 · Human review handbook

Independent reviewers can discuss exact snapshots, request changes and approve a revision together. Existing registry records need no migration. See [Human review handbook](../source/en/reviews.md).

## v4.1 · Engineering artifacts

Register versioned Markdown documents, compare historical snapshots and include them in recovery archives. Existing projects use explicit migration. See [Engineering artifacts](../source/en/artifacts.md).

## Capability matrix

This matrix covers v5.0.1. The verification history below identifies the revision for each result. **Local** means the checkout implements the capability. **Partial** identifies a limit or an external dependency. **External** assigns responsibility to the operator or deployment system.

| Capability | Status | Evidence and limits |
|---|---|---|
| Project onboarding and identity | Local | [Preview and create an isolated managed copy](../source/en/onboarding.md). [Project identity](../source/en/isolation.md) binds evidence to the intended coordinator. |
| Artifact and human review | Local | [Versioned artifacts](../source/en/artifacts.md), [review decisions](../source/en/reviews.md) and a [loopback console](../source/en/console.md). Operators establish actual reviewer independence. |
| Engineering lifecycle | Local | [Profiles](../source/en/lifecycle.md) govern requirements, architecture, design, planning, implementation, verification and integration. The profile determines which stages apply. |
| Traceability and verification | Local | [Impact analysis](../source/en/traceability.md) follows registered links. [Verification](../source/en/verification.md) binds reviewed cases to evidence for a revision. |
| Readiness | Local | [CLI, authenticated API, console and offline report](../source/en/lifecycle.md) share a snapshot. [Tests](../../tests/test_readiness.py) cover visibility and read-only behavior. |
| Qualification scenarios | Local | [Declarative scenarios](../source/en/scenarios.md) reference reviewed plans. Simulated runs cannot provide human sign-off. |
| Project planning and reporting | Local | Milestones, iteration budgets, priority inheritance, resource checks, Kanban and five reports. [Planning tests](../../tests/test_harness.py) |
| Offline dashboard | Local | [Graph navigation, runtime comparisons and owner-reviewed recovery](operations.md). Browser and coordinator tests cover request preparation and stale lease rejection. |
| Portfolio scheduling | Partial | [Bounded cross-project runs](releases.md) share limits and locks within a portfolio. Direct project commands are outside the shared scheduler. [Portfolio tests](../../tests/test_portfolio.py) |
| Planning advice | Local | Static Python dependency inference, contract-matched note lookup and optional price-aware routing. [Tests](../../tests/test_advice.py) |
| Release qualification | Partial | [Deployment receipts, key maintenance and restore drills](releases.md) are implemented. Live operational approval remains outstanding. |
| Project setup and skills | Local | One generic profile, eight subsystem profiles, six workflow outlines and nineteen shared skills. The transfer skill lives with its example. Bootstrap installs reviewed files in a target checkout. Workflow outlines guide the operator. |
| Requirements and changes | Local | Versioned requirements, decisions, affected-task holds and bidirectional trace records. [Managed tests](../../tests/test_engineering.py) |
| Worker execution and recovery | Local | Explicit programs, isolated Git worktrees, lease expiry, attempt budgets and checkpoints. An owner recovers abandoned work after inspecting side effects. |
| Planning and evaluation | Local | [Scope proposals, owner guidance transfer, observed outcomes and adaptive selection](improvement.md). Routing uses a configurable acceptance-rate heuristic. |
| Multi-runtime coordination | Local | [Task routes, owner guidance and periodic draft recovery](execution.md). [Coordination tests](../../tests/test_coordination.py) cover mixed adapters, budget limits, stale plans and interrupted work. |
| Continuity and repair | Local | [Owner-approved snapshot replay](execution.md), per-completion queue refresh and opt-in native repair. [Continuity tests](../../tests/test_continuity.py) |
| Remote workers | Partial | [SSH and node reservations](remote.md) tested over local transport with simulated device identifiers. Host isolation and real accelerators remain external. |
| Agent runtimes | Partial | Native, DSH and Codex local workers with named selection, batch execution and inspection. [Scripted comparisons](runtimes.md) exercise integration. Live model quality and remote infrastructure remain unverified. |
| Architecture policy | Partial | Scope and protected-path checks plus selected Python import rules. Dynamic imports and other languages need project-specific verification. [Checker](../../pm/checks.py) |
| Evidence and review | Local | Role keys, revision and environment checks, artifact digests and release records. The coordinator and its filesystem must be trusted. [Control tests](../../tests/test_controls.py) |
| Optional transfer example | Partial | The finite trace checker covers ordering, leases, cancellation and reuse. It cannot establish general liveness or physical device behavior. [Protocol tests](../../tests/test_protocol.py) |
| Performance and hardware | Partial | The harness checks submitted metadata and thresholds. Optional [domain checks](domain-checks.md) recompute medians from raw samples and validate device identity. Actual device runs, workload selection and calibration belong to the target project. |
| GitHub and CI | Partial | [Read-only GitHub discovery and an optional candidate gate](github.md) use the GitHub CLI. PR verification was tested with fixtures. Hosted CI and Pages passed for this release. Target projects configure protected CI independently. |
| [Operational checks](operations.md) | Local | Health, Prometheus gauges, exact reviewed tree comparison and release evidence verification. |
| Rollout execution | External | The CLI records decisions and observations. Deployment, monitoring and rollback execution remain with operators. |

## Verification record

[v5.0.0](https://github.com/jiashu/InfraFrontier/tree/v5.0.0) (`6ca003b`) passed all 142 local regression cases across the main run and targeted reruns. The main run passed 138 cases. Two DSH cases passed with the SDK installed and two browser cases passed in Chrome. [GitHub Actions](https://github.com/jiashu/InfraFrontier/actions/runs/52746229205) passed the core suite without optional case studies, Python 3.10 portability checks, Native and DSH integration, and the documentation build and deployment.

The human-reviewed self-management cycle used revision `d28de2a2`. With its matching archive, `qualify` confirmed health, integration and recovery. Seven gates remain open for that cycle. Independent workflow evidence, hardware checks, benchmarks, a full upstream build, a live runtime comparison, measured pilot results and a closed staging receipt are still required. Evaluate each target project against its own integration and evidence.

See the [production gate definitions](../source/en/qualification.md) and [release checklist](releases.md) for evidence requirements.

### Earlier validation records

The v4.0 run at `3beff88` encountered local browser and loopback restrictions. The two earlier CPU rehearsals used simulated roles and exercised 512 PyPTO cases and 16 Simpler cases.

The v3.4 DSH-enabled run passed **93 tests**. The base installation passed 91 and skipped two optional SDK cases. Both used Chrome for [dashboard interaction tests](../../tests/test_dashboard.py). Set IF_BROWSER to a Chrome executable to enable that test. Native and DSH workers submitted separate changes concurrently against scripted loopback endpoints. The [scripted pilot](../../evaluations/scripted-summary.json) passed 108 local trials using real adapters, loopback model fixtures and simulated review. It measures integration only. A separate reference run exercised a Git change, a revised requirement, evidence collection, review and release closure. The Trace and Releases views were checked in Chrome. The reference run uses simulated roles.

The [full checkout rehearsal](operations.md) passed both scoped CPU contracts. A [matched benchmark](runtimes.md) passed 72 scripted trials. The NVIDIA inventory check used a simulated SSH worker and GPU query. Hosted execution of the new CI jobs remains unverified.

The [two-module rehearsal](operations.md) repeated both release cycles with simulated rollback and fresh integration evidence.

The [PyPTO shape pilot](../../evaluations/pypto-shapes.json) observed 113 failures in 512 bounded probes before the deterministic repair and zero afterwards. It operated on a temporary copy of a single source module with simulated review. The upstream checkout was unchanged.

The SSH protocol exercised concurrent temporary workers, device reservation, replay protection and stale responses using a local transport substitute. No remote GPU was accessed. Live GET requests confirmed issue, workflow and run discovery on the public origin. Its successful historical run for `d83c2cd` predates these changes. No open PR was available, so candidate gating used local fixtures.

Reproduce the checks from the repository root after [installing the CLI dependencies](../user/en/quick-start.html#install-and-check-the-cli). Choose an unused directory for the demo.

```sh
make test
python3 examples/reference/demo.py /tmp/infrafrontier-status
./infrafrontier scorecard evaluations/simulated.yaml
```

The [sample scorecard](../../evaluations/simulated.yaml) uses invented counts for an example calculation. The [rollout targets](InfraFrontier.html#part20) remain hypotheses until measured on comparable workloads.

## Before using it for production work

1. Protect coordinator state and role keys. Use isolated execution infrastructure for untrusted code. A Git worktree still shares repository metadata and host privileges.
2. Connect independent CI to the target project's tests. Check the evidence against the required environment and workload, including devices and drivers where applicable.
3. Rehearse recovery, rollback and release authorization. Confirm which system owns each project field before enabling external automation.

See [trust boundaries](../user/en/managed-workflow.html#trust-boundary) and [integration and release](../user/en/managed-workflow.html#integration-and-release) for operator responsibilities.
