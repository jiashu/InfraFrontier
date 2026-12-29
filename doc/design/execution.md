# Scheduling, execution and recovery

For cross-project scheduling see [fleet operations](../source/en/operations.md). Shared limits apply within a portfolio. Direct project commands can consume capacity independently.

## Readiness and priority

The [scheduler](../../pm/model.py) rejects cycles and missing dependencies. A committed backlog item can become Ready when its prerequisites have finished, decisions have cleared and resources permit execution. Ordinary dependency waits remain in Backlog. Manual holds, unresolved decisions and unavailable capacity can yield Blocked. These labels are derived views of stored task state.

Ready tasks inherit urgency and deadlines from eligible downstream work. Sorting then favors longer estimated chains, more descendants, earlier waiting times and stable task IDs. A batch preview eliminates overlapping write scopes and capacity conflicts. Iteration hours measure the planning commitment. They do not restrict all dispatch to the iteration.

## Managed handoff

1. A controller reserves resources, checks the baseline and attempt limits, creates a detached worktree and brings in accepted prerequisite commits.
2. The lease records the base, input commit, requirement versions, path and expiration. The [worker launcher](../../pm/worker.py) runs a selected executable outside the coordinator lock.
3. Checkpoint and finish operations validate the lease. Submission checks scope and commit ancestry. Verification and review then follow [the evidence policy](verification.md).
4. Lease expiry prevents submission. The owner checks side effects and confirms that execution stopped before reclaiming the task. A new attempt uses a new worktree. Old edits require explicit handoff.

## Changes during execution

A pending change holds affected work and descendants. Approval binds to the proposal revision and prior requirement, then invalidates affected results. Rejection preserves the earlier requirement. Managed decision rejection keeps the gate closed. The planning pilot clears its gate on any nonempty resolution.

Start with [managed transitions](../../pm/engineering.py), [reset propagation](../../pm/actions.py) and [dependency and recovery tests](../../tests/test_engineering.py). For rationale see [change management](InfraFrontier.html#part06D) and [long-running work](InfraFrontier.html#part09).

## Continuing work across attempts

The v2.5 [handoff implementation](../../pm/continuity.py) stores scoped changes as binary Git patches under `.project/artifacts/handoffs/`. A normal checkpoint updates the revision and note while retaining the latest saved patch for the lease. Add the optional `snapshot` argument to retain a restorable patch. Quiesce writes during capture. Snapshotting compares the current files against the task input, including non-ignored new files, using a temporary Git index. It does not preserve the distinction between staged and unstaged edits. Only regular file changes and deletions are supported.

Use `runtime history TASK` for the current cycle's checkpoint, owner and submission records. The owner selects either the latest snapshot digest on the paused lease or the present worktree. Returning a Verification or Review candidate requires the exact clean candidate. This rejects the candidate, invalidates evidence and queues the owner-reviewed changes. The owner can discard a pending handoff before dispatch. The archive remains available for audit. Do not store secrets in patches or notes.

A fresh dispatch verifies the digest, requirement and decision revisions, dependencies, scope, baseline and input tree. It stages the restored patch on the new lease and provides its paths and the owner's note to the worker. Normal retry remains clean. No provider session, review authority or attempt credit transfers. See [operator commands](../user/en/managed-workflow.html#dispatch-and-recovery).

The ready queue is refreshed after each worker completion. Dispatch still acquires the project lock and checks all gates. A worker failure or L1 handoff stops new claims. In-flight workers may finish. The scheduler does not revise the dependency graph or change policy autonomously.

## Coordinated runs in v3.2

Use an explicit task-to-runtime mapping in the coordinator's private configuration. All listed tasks and adapters undergo preflight before any dispatch. Remote tasks require an SSH route to their approved node. A plan previews the first eligible batch. Running computes a fresh plan. Recheck mappings whenever a new cycle reuses IDs.

The [coordinator](../../pm/worker.py) filters the scheduler's ready queue to mapped tasks before allocating slots. Active tasks outside the mapping still consume capacity and block conflicting writes. Each invocation attempts a given task at most once. Its total dispatch budget defaults to the parallel limit. Both limits apply per invocation. Shared project capacity and leases remain authoritative across processes.

Each dispatch checks the base, cycle, requirements and guidance against the run's initial snapshot under the project lock. It rechecks readiness and attempt limits. An observed failure or L1 handoff stops new claims while other workers drain. A failed worker yields exit code 2 with per-task results. Configuration and planning errors exit with code 1. Tasks awaiting evidence or independent approval remain at their gates. Restarting the command reads current state and never automatically recovers active leases.

## Owner guidance

An owner can persist one UTF-8 note of up to 2,000 characters per requirement revision. The managed status includes active notes. Named workers receive only notes matching their assignment and leased revisions. This can send text to a model provider or remote host. Keep secrets out. Updates require an idle requirement. Approved requirement changes remove its note. Reconciliation clears active guidance and a cycle transition archives it. Notes are advisory. Use normal change control for acceptance criteria.

## Periodic recovery drafts

A positive checkpoint interval enables best-effort snapshots for named local workers during run, run-ready and coordinated runs. The default is zero. Explicit commands and SSH jobs use their existing recovery procedures. Each capture checks the lease and scope. It records a new checkpoint only for a changed, nonempty patch. Attempts can fail during concurrent writes. Check the runtime log for snapshot_failed and review the latest saved paths and time before replay.

Capture uses the coordinator lock and reads the worktree while the worker may be writing. A patch can contain incomplete edits. The latest draft may predate a revert or a later progress note. Review the patch under the handoff archive, confirm the process has stopped, inspect side effects, then use the existing owner recovery and handoff procedure. Only the current saved digest is eligible for replay. Budget storage for retained patches and allow enough time between captures for large trees.
