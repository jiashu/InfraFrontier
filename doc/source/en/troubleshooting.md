# Troubleshooting

## Troubleshooting

| Symptom | What to check |
|---|---|
| No work is ready | Run `status`, `dependencies` and `blockers`. Check milestone commitment, decisions, resources and overlapping paths. |
| Readiness unavailable | Check [identity](isolation.md) and [lifecycle enrollment](lifecycle.md). Retry after writes finish. Export to a new file outside the project. |
| Integration accepted but production still unknown | Readiness tracks engineering progress. Run [production qualification](qualification.md) with current archive and pilot evidence. |
| Board shows old progress | Run `dashboard` on the same project root and reload the printed file. |
| Worker stopped unexpectedly | Inspect its worktree and logs first. Follow [managed recovery](managed-workflow.md#dispatch-and-recovery) for leased work. |
| Evidence is rejected | Compare the submitted SHA, requirement revisions, check names, environments, artifact paths and digests with the current trace. |
| Demo directory exists | Choose a fresh directory. Keep the previous run for inspection. |

## Recover the board

If a write succeeded but the report failed, inspect state before trying again. Replace PATH with your project root. Open the newly printed dashboard path.

```sh
./infrafrontier --root PATH status
./infrafrontier --root PATH validate
./infrafrontier --root PATH dashboard
```

## Unblock a task

An ordinary dependency puts work in Backlog. For Blocked work, inspect the exact reason with `blockers`. Resolve decisions through the appropriate owner. For resource conflicts, wait for the active task to release its slots. The command `task unblock ID` clears a manual hold only.

## Recover a managed worker

Do not redispatch while the original worker might still be writing. Follow [dispatch and recovery](managed-workflow.md#dispatch-and-recovery) and keep the original worktree until the handoff has been checked.

## Fleet and release diagnostics

| Symptom | Next step |
|---|---|
| Plan changed before launch | Refresh fleet status and plan again. Check competing dispatches and occupied paths. |
| Device unavailable | Compare inventory with reserved device IDs. Inspect expired workers before owner recovery. |
| PR selection fails | Check repository, base, SHA, draft state and duplicate open candidates. Use an explicit matching number. |
| Receipt rejected | Compare the request ID, run ID and observation against the authorized rollout. Verify the controller channel. |
| Recovery gate stays false | Check the trusted digest, revision and state. Archive again after any state mutation. |
| Qualification exits 2 | Read [gate definitions](qualification.md). A local demo leaves external evidence outstanding. |
| Test cannot bind localhost | Use a runner permitting loopback. Record the affected tests as unverified until rerun. |

Consult the [operations handbook](operations.md) before retrying a command with side effects.
