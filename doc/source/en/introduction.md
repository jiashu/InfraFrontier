# Introduction

## What InfraFrontier does

InfraFrontier helps a team decide what to work on next, track who owns each task and check which changes have evidence for acceptance. It runs locally from a command line and generates an offline Kanban board and reports.

In v5.0.1, teams review requirements, architecture, design, planning, implementation, verification and integration evidence by stage. Use [lifecycle readiness](lifecycle.md) to identify blockers and pending revisions, then inspect and record decisions in the [local console](console.md).

Bring your own component layout, task graph and test environments. For example, a compiler team can validate an optimization against a reference and a serving team can review an admission policy against replayed demand. The managed workflow can also record the contract revision, run a worker in a separate Git worktree and require test results for that revision.

## Choose your starting point

| If you want to… | Start here |
|---|---|
| Explore project progress | [Open the sample Kanban](../../../examples/transfer/reports/index.html#kanban) or [read the weekly report](../../../examples/transfer/reports/weekly.html). Both use simulated data. |
| Plan work for an existing team | [Run the planning pilot](quick-start.md#try-the-planning-pilot) to create a backlog and check the next compatible tasks. |
| Follow a change through review | [Run the local reference cycle](quick-start.md#reproduce-a-complete-local-cycle) to see a Git change, checks and a recorded release decision. |
| Evaluate the architecture | [Read the design](../../design/InfraFrontier.html#part15) and compare it with [implementation status](../../design/implementation-status.md). |

## Two ways to use the harness

| Capability | Planning pilot | Managed engineering |
|---|---|---|
| Project setup | Create tasks directly or load the transfer demo | Import a reviewed baseline in a Git project |
| Work assignment | Reserve a task for an external worker | Dispatch a scoped worktree or run a selected command |
| Acceptance | Record a revision, evidence references and reviewer name | Check role keys, revision bindings and archived artifacts |
| Recovery | Inspect and return an abandoned task to the queue | Inspect checkpoints and reclaim an expired lease with owner approval |
| Delivery | Track accepted work | Record integration, release and rollback decisions |

Use a separate root for each workflow. The coordinator stores state in `.project/project.yaml` and generates reports under `.project/reports/`. Workers sharing a project must coordinate through the same directory.

## Read the sample board

The [transfer snapshot](../../../examples/transfer/reports/index.html) shows **3 of 11 tasks accepted**. T04 awaits review and T05 is running. D-07 blocks T08 and its dependent work. No new task is ready. The next useful action is to review T04 or resolve the open contract question.

A fresh demo starts at **0 of 11**. After T01 is accepted, the planner recommends T02 and T03 for two available agent slots. The [design walkthrough](../../design/InfraFrontier.html#part21) explains the ranking.

## How to read the design

The bilingual guide combines engineering rationale, proposed architecture and examples. For working commands use the [user manual](user-manual.md). For the boundary between available features and proposed integrations see [implementation status](../../design/implementation-status.md).

| Design question | Sections |
|---|---|
| How do we define the system and its boundaries? | [Architecture views](../../design/InfraFrontier.html#part03) and [infrastructure layers](../../design/InfraFrontier.html#part04) |
| How do requirements become verifiable work? | [Task decomposition](../../design/InfraFrontier.html#part06A), [evidence](../../design/InfraFrontier.html#part06B) and [changes](../../design/InfraFrontier.html#part06D) |
| Example: what must the transfer protocol guarantee? | [Asynchronous transfer](../../design/InfraFrontier.html#part07) and [acceptance tests](../../design/InfraFrontier.html#part19) |
| Who can approve a change? | [Ownership](../../design/InfraFrontier.html#part15) and [autonomy](../../design/InfraFrontier.html#part17) |
| How do we evaluate adoption? | [Pilot and measurement](../../design/InfraFrontier.html#part13) and [rollout](../../design/InfraFrontier.html#part20) |

## What ships in v4.0

The [architecture](architecture.md) explains the boundaries between workers, the coordinator and external services. Teams can plan shared resources, import reviewed guidance, bind CI evidence, record staging receipts and rehearse recovery. The [qualification report](qualification.md) lists outstanding evidence. The reference project still lacks seven of ten conditions. See the [upgrade guide](development.md) for the release sequence.

## v4.1 · Engineering artifacts

[Engineering artifacts](artifacts.md) · Register versioned Markdown documents, compare historical snapshots and include them in recovery archives. Existing projects use explicit migration.

## v4.2 · Human review handbook

[Human review handbook](reviews.md) · Independent reviewers can discuss exact snapshots, request changes and approve a revision together. Existing registry records need no migration.

## v4.3 · Local review console

[Local review console](console.md) · An optional local browser console supports authenticated approval and review history. Existing offline reports remain read-only.

## v4.4 · Requirements engineering

[Requirements engineering](requirements.md) · Version requirements on a separate Git branch, review their structured fields and export an approved specification. Registered execution requirements require matching review before change approval.

## v4.5 · Architecture governance

[Architecture governance](architecture-review.md) · Validate approved components and ADRs, inspect architecture coverage and generate diagrams. The original architecture command still checks imports independently.

## v4.6 · Detailed design

[Detailed design](design.md) · Review HLD, interface and LLD revisions and bind approved design inputs to managed tasks. Existing tasks can opt in individually.

## v4.7 · Traceability and impact

[Traceability and impact](traceability.md) · Trace declared relationships, compare revisions and invalidate dependent approvals. Resolve outstanding artifact holds before integration.

## v4.8 · Verification engineering

[Verification engineering](verification.md) · Formal verification links independently reviewed test cases to attested candidate runs. Integration requires current passing coverage when formal tests are registered.

## v4.9 · Lifecycle orchestration

[Lifecycle orchestration](lifecycle.md) · Seven opt-in profiles gate dispatch, integration and release on reviewed evidence. The coordinator preserves the original workflow for projects that have not enrolled.

## v4.9.1 · Project independence

[Project independence](independence.md) · Core validation runs without optional case studies. The platform release requires human-reviewed self-management and generic tests.

## v4.9.2 · Isolated onboarding

[Isolated onboarding](onboarding.md) · Review a pinned preview before creating an isolated local copy.

## v4.9.3 · Qualification scenarios

[Qualification scenarios](scenarios.md) · Run declarative scenarios against pinned plans and distinguish simulated checks from release sign-off.

## v4.9.4 · Project identity and scale

[Project identity and scale](isolation.md) · Bind new managed copies to project identity and measure concurrent coordinator reads.

## v5.0.0 · Lifecycle readiness

Use the [readiness view](lifecycle.md) to find blockers, responsible roles and revisions awaiting review. Human sign-off closed the self-management cycle. Production qualification remains separate.

## v5.0.1 · Development baseline

The [contributor guide](development.md) covers setup, dependency checks and documentation verification. The [roadmap](../../../ROADMAP.md) lists future milestones and acceptance criteria. Existing projects need no migration.
