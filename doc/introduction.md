# Introduction

## What InfraFrontier does

InfraFrontier helps a team decide what to work on next, track who owns each task and check which changes have evidence for acceptance. It runs locally from a command line and generates an offline Kanban board and reports.

Consider a runtime team changing when a source buffer can be reused. The planner can identify which tasks depend on that decision. The managed workflow can also record the contract revision, run a worker in a separate Git worktree and require test results for that revision.

## Choose your starting point

| If you want to… | Start here |
|---|---|
| Explore project progress | [Open the sample Kanban](../examples/transfer/reports/index.html#kanban) or [read the weekly report](../examples/transfer/reports/weekly.html). Both use simulated data. |
| Plan work for an existing team | [Run the planning pilot](user-manual.html#try-the-planning-pilot) to create a backlog and check the next compatible tasks. |
| Follow a change through review | [Run the local reference cycle](user-manual.html#reproduce-a-complete-local-cycle) to see a Git change, checks and a recorded release decision. |
| Evaluate the architecture | [Read the design](InfraFrontier.html#part15) and compare it with [implementation status](implementation-status.html). |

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

The [transfer snapshot](../examples/transfer/reports/index.html) shows **3 of 11 tasks accepted**. T04 awaits review and T05 is running. D-07 blocks T08 and its dependent work. No new task is ready. The next useful action is to review T04 or resolve the open contract question.

A fresh demo starts at **0 of 11**. After T01 is accepted, the planner recommends T02 and T03 for two available agent slots. The [design walkthrough](InfraFrontier.html#part21) explains the ranking.

## How to read the design

The bilingual guide combines engineering rationale, proposed architecture and examples. For working commands use the [user manual](user-manual.html). For the boundary between available features and proposed integrations see [implementation status](implementation-status.html).

| Design question | Sections |
|---|---|
| How do we define the system and its boundaries? | [Architecture views](InfraFrontier.html#part03) and [infrastructure layers](InfraFrontier.html#part04) |
| How do requirements become verifiable work? | [Task decomposition](InfraFrontier.html#part06A), [evidence](InfraFrontier.html#part06B) and [changes](InfraFrontier.html#part06D) |
| What must the transfer protocol guarantee? | [Asynchronous transfer](InfraFrontier.html#part07) and [acceptance tests](InfraFrontier.html#part19) |
| Who can approve a change? | [Ownership](InfraFrontier.html#part15) and [autonomy](InfraFrontier.html#part17) |
| How do we evaluate adoption? | [Pilot and measurement](InfraFrontier.html#part13) and [rollout](InfraFrontier.html#part20) |
