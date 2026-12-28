# Scheduling, execution and recovery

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
