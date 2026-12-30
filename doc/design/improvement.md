# Planning and runtime evaluation in v5.0.0

## Split a proposed baseline

[Task decomposition](../../pm/proposals.py) works on a proposed baseline before owner import. It assigns one child to each declared write path, preserves the task's incoming dependencies and makes downstream tasks wait for every child. Children keep all requirements, checks, policy levels, subtasks and resource requests. Integer hours are divided evenly, with the remainder assigned in path order. Generated IDs follow the original ID with a numeric suffix.

Use this when each path can be implemented and tested independently. Path separation alone cannot establish semantic independence. Review each child's title, checks, budget, subtasks and dependencies. Each child has its own attempt budget, so aggregate permitted execution can increase. Update runtime routes to reference the new IDs. Overlap, ID collisions, missing dependencies, cycles and insufficient hours block a proposal. Full policy and resource validation takes place during baseline import.

## Reuse an owner note

The source owner exports one note from an active requirement. The JSON contains its text, requirement ID, revision, a contract fingerprint and a payload digest. Review the text and verify the source before sharing. Treat the file as private. The receiving owner supplies the reviewed digest and current target revision. A digest detects edits after review. It cannot authenticate the author.

All requirement fields except owner, source and revision must match, including the scenario, contract, ADR, acceptance criteria, checks and any validators. The import replaces the target note and records its source ID, revision and digest. Imported guidance follows the same expiry rules as local guidance. Acceptance records, task permissions and role keys remain local.

## Measure attempts

The [performance report](../../pm/performance.py) joins dispatch events from the current cycle to worker logs by lease and task. It counts attempts, including retries, and reports historical acceptance at the time of review or required owner approval. Later invalidation of an accepted revision leaves the historical decision intact. Use release-check to verify current readiness.

| Measurement | Interpretation |
|---|---|
| Acceptance rate | Accepted attempts divided by accepted, rejected, recovered and stopped attempts. Recovery supersedes a stop on the same lease. Pending and invalidated drafts are excluded. |
| Submitted | Attempts that reached the verification queue. A submission can later be rejected. |
| Median execution seconds | Worker start to execution result for timed attempts. |
| Median dispatch to acceptance seconds | Elapsed wall time for accepted attempts, including verification and review. It does not measure human labor. |
| Total tokens | Available only when every attempt in the group reports positive usage. Provider accounting may differ. |
| Unknown runtime | A manual dispatch, missing log or unreadable record. Coordinator decisions still count. |

## Select a runtime

An ordered list of allowed local runtimes opts a task into adaptive routing. Each candidate must pass preflight. SSH tasks retain their fixed node placement. The coordinator evaluates current-cycle history once per invocation. It matches the base commit, exact requirement IDs and revisions, component, risk and autonomy. Within each adapter it matches a fingerprint of the model, endpoint, execution limits and selected tool settings. Earlier logs without the fingerprint still contribute to reports.

The first candidate remains the default until each has at least three resolved comparable attempts, configurable through `minimum_outcomes`. After that, the highest acceptance rate wins. Ties favor list order unless blended prices are configured and every tied candidate has an estimated cost per acceptance. In that case the lowest estimate wins, with list order breaking equal costs. Use fixed routes to collect initial samples. No exploratory model calls are scheduled. The plan reports scores and the selection reason.

This heuristic can reflect differences in task difficulty and reviewer behavior. The price tie-break handles token costs only. These observations cannot establish model superiority. Simulated review in [the tests](../../tests/test_improvement.py) exercises the mechanism only. Keep evaluation projects separate from production history.
