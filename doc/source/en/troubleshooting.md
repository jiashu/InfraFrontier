# Troubleshooting

## Troubleshooting

| Symptom | What to check |
|---|---|
| No work is ready | Run `status`, `dependencies` and `blockers`. Check milestone commitment, decisions, resources and overlapping paths. |
| Board shows old progress | Run `dashboard` on the same project root and reload the printed file. |
| Worker stopped unexpectedly | Inspect its worktree and logs first. Follow [managed recovery](managed-workflow.html#dispatch-and-recovery) for leased work. |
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

Do not redispatch while the original worker might still be writing. Follow [dispatch and recovery](managed-workflow.html#dispatch-and-recovery) and keep the original worktree until the handoff has been checked.
