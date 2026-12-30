# System architecture and status

## Release boundary

**InfraFrontier 5.0.0** is a local coordinator for AI infrastructure work. Its CLI plans tasks, launches adapters and checks evidence. You bring the source repositories, trusted runners, credentials and deployment system. The qualification command reports gaps for a human reviewer. The current reference run is **not production qualified**.

The [lifecycle profile](lifecycle.md) determines the applicable stages. The CLI and authenticated console share a read-only snapshot implementation. The console filters fields by role. Local CLI access follows filesystem permissions. Approval binds to a revision. Exported HTML represents the state at generation time.

| Question | Current behavior |
|---|---|
| Does it require DeepSeek Harness? | No. The coordinator can run an explicit program, a native model client, DSH, Codex or a configured SSH worker. |
| What runs continuously? | Batches stop when tasks run out, budgets are reached or a stop condition occurs. The optional `serve` command runs the local review console until stopped. |
| Who can authorize delivery? | A release role records approval after integration. An external operator or controller performs deployment and rollback. |
| What can agents decide? | They propose scoped edits. Role checks, protected paths, independent evidence, review and release gates remain with the coordinator. |

## Follow one change

1. **Plan.** The owner imports reviewed requirements, tasks and constraints. A proposed change holds affected tasks and their descendants. Approval resets their results and attempts.
2. **Allocate.** The scheduler derives readiness from commitments, dependencies, decisions, capacity and overlapping write scopes. Dispatch checks again under the project lock and reserves a lease.
3. **Execute.** A detached Git worktree starts from the project base and includes accepted dependency commits. The worker runs outside the state lock. On submission the coordinator checks lease, paths and ancestry.
4. **Verify.** Independent CI checks a clean candidate at its exact revision, retains log bytes and attests the manifest. A GitHub policy adds matching PR and workflow evidence.
5. **Accept.** A separate reviewer signs off. R3 and R4 also require the owner. Only Done tasks satisfy dependencies.
6. **Integrate.** Preserve reviewed ancestry, rerun the checks at the merged revision and compare the complete tree to the composition of reviewed Git object IDs and modes. Manual conflict edits need review.
7. **Operate.** Record rollout authorization, observe the external outcome and close or roll back. Rollback requires fresh integration evidence before retry. A closed release allows the next cycle.

```text
Backlog → Running → Verification → Review → Done
             ↓           ↓            ↓
           Paused     reject ─────── reject
             ↓           ↓
           resume ──→ Backlog
```

Ready and Blocked are computed labels. For example, an expired lease can display Blocked while the stored state is Running. Its device reservations persist. Check the worker before recovering it.

## Artifact registry

The [registry](artifacts.md) links committed Markdown to private, digest-addressed history. Registering engineering material preserves its content independently of working tree changes. Task and release authorities continue to use managed baseline checks.

## Sources of truth

| Record | What to preserve |
|---|---|
| `.project/project.yaml` | Tasks, event history, actors, lease inputs, decisions, releases and previous cycles. A local file lock protects atomic replacement. |
| Git and `.engineering/` | Project history, reviewed policy, profile, input lock, task commits and integrated tree. A new clone might lack unpushed objects. |
| `.project/worktrees/` | Attempt-specific edits. Stop writers before a consistent copy. |
| `.project/artifacts/` | Evidence by digest, handoff patches, runtime event logs and the last fleet journal. Preserve worker logs separately. |
| `.project/reports/` | Replaceable HTML, Markdown and trace outputs. A report error can follow a successful state write. Inspect status before retrying. |

## Process and trust boundaries

A project lock coordinates processes using the same coordinator directory. Fleet execution also takes per-project fleet locks in sorted order. Independent clones, direct CLI dispatches and external schedulers do not share a global lock. Use a single allocator for each pool and keep project membership fixed during a batch.

Worktrees share Git metadata and host privileges. A worker able to edit the coordinator can bypass local controls. Use isolated runners for untrusted code. Place protected CI checks outside worker control. Model calls may transmit source and project context. SSH sends a source snapshot. Review destinations before enabling either.

## Validation record

[v5.0.0](https://github.com/jiashu/InfraFrontier/tree/v5.0.0) (`6ca003b`) passed all 142 local regression cases across the main run and targeted reruns. The main run passed 138 cases. Two DSH cases passed with the SDK installed and two browser cases passed in Chrome. [GitHub Actions](https://github.com/jiashu/InfraFrontier/actions/runs/52746229205) passed the core suite without optional case studies, Python 3.10 portability checks, Native and DSH integration, and the documentation build and deployment.

The [qualification checklist](qualification.md) explains the seven missing evidence groups. See the [implementation matrix](../../design/implementation-status.md) for links to code and tests. Read [the historical design study](../../design/InfraFrontier.html#part01) for rationale and research proposals. Its document version 1.8 is independent of the CLI version.
