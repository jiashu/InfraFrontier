# Architecture and data ownership

## Coordinator

The [CLI](../../infrafrontier) resolves the project root, locks the coordinator's local state and loads the YAML snapshot. A successful state mutation is persisted before report generation. A failed report refresh can therefore follow a committed transition. Inspect state before retrying.

| Record | Authority | Derived outputs |
|---|---|---|
| Milestones, tasks, owner decisions, budgets and event history | Coordinator under `.project/project.yaml` | Plan, progress, ready queue and reports |
| Source revisions and ancestry | Target Git repository | Candidate scope and integration checks |
| Managed requirement revisions | Approved baseline and change records in project state | Requirement-to-task trace and expected checks |
| Check artifacts | Independent runner plus archived bytes in `.project/artifacts/` | Digest references and review records |
| Project policy and inputs | Reviewed bootstrap files and the imported policy | Allowed scope, risk and resource limits |

The [snapshot model](../../pm/model.py) validates dependencies and derives status, allocation and milestone metrics. [Rendering](../../pm/render.py) consumes the resulting snapshot. The board and reports are disposable views. Locking coordinates clients in one project directory. Separate clones cannot safely coordinate claims through this lock.

## Operating modes

- The planning pilot accepts explicit task definitions. It records supplied evidence references and reviewer names.
- Managed mode imports a complete baseline into an initialized project. It binds tasks to requirements, scopes, budgets and checks. The [engineering controller](../../pm/engineering.py) guards transitions that would otherwise bypass managed checks.
- [Issue imports](../../pm/adapters.py) generate proposals. The coordinator remains authoritative until a project explicitly implements and reviews a different integration.

## Boundaries

A Git worktree separates edits but shares repository metadata. Protect coordinator state, review keys and the CI environment independently. See [the architecture proposal](InfraFrontier.html#part15), [risk and authority](InfraFrontier.html#part17) and [implementation limits](implementation-status.md).
