# Operating InfraFrontier v5.0.1

Use the [operations handbook](../source/en/operations.md) for fleet and role maintenance and the [recovery drill](../source/en/qualification.md#recovery-drill) for archives.

## Architecture decision

Keep one trusted POSIX coordinator per project. Git records source revisions, the locked project snapshot records decisions, and a content-addressed archive holds check output. The coordinator owns acceptance across native, DSH and external workers. Each adapter can change independently of release policy.

| Decision | Benefit and cost | Revisit when |
|---|---|---|
| Serialize state through a local file lock | Simple recovery with no database service. A coordinator outage stops dispatch. | Multiple writers need independent hosts or failover. Move state transitions and lease claims into transactions before adding replicas. |
| Compare reviewed Git objects and modes | A path allowlist alone admits later edits on approved paths. Exact matching requires separate review of conflict resolutions. | Large task graphs make diff computation expensive. Cache immutable diffs by commit pair and keep final tree verification. |
| Export local snapshots through the CLI | No listening service or added server dependency. Each read scans logs and verifies current evidence while holding the coordinator lock. | Polling delays claims. Measure lock duration and move telemetry to a snapshot reader before increasing scrape frequency. |
| Use private capability files | Simple local enrollment. Processes sharing an account may access the same files. | Reviewers require independent, auditable identities. Use an external identity service and protected CI. |

## Operating procedure

Keep the verifier, keys and coordinator outside worker control. Use a separate isolated runner for untrusted code. Worktrees share repository metadata. Before upgrading existing projects, inspect ownership and remove group and other access with `chmod 700 .project` and `chmod 600` on each key. Use regular key files owned by the invoking account. Keep private backups of keys separate from project backups.

Run the [managed workflow commands](../user/en/managed-workflow.html) against the coordinator. Health reports expired running leases, missing managed roles, unreadable attempt logs, damaged current evidence and shared directory permissions. Investigate stopped workers and partially written logs before recovery. Attempt counts include historical logs. An unfinished log alone cannot establish that a process is running.

Health and release readiness are independent. Exit code 2 indicates a failed check and 1 indicates a command error. Metrics include both results as gauges. Poll at an interval appropriate to the project size. Publish successful output atomically through a local textfile collector and monitor its freshness separately. Metric labels expose only fixed task and attempt states. Keep detailed JSON private.

Integration composes each task's old and new Git objects in dependency order, including additions, removals and mode changes. Rework divergent edits through a reviewed task. Release verification checks the recorded HEAD, task inputs, applicable recorded GitHub evidence, reviewed tree and current archive digests. It blocks pending changes and active rollouts. It does not query live branch protection, check a deployed image or grant authorization. A closed rollout may still have valid evidence.

Quiesce workers before backup. Preserve the coordinator directory, evidence archive, Git objects including task commits, and any unfinished worktrees. Test restoration in isolation at matching paths with dispatch disabled. Compare revisions, inspect leases, run health and verify integration before resuming. Recover corrupt evidence from a trusted backup or repeat verification. If a rollout fails, stop traffic and restore the previous deployment through the target system. Record rollback and collect fresh integration evidence before retrying.

## Rehearsal evidence

Run `python3 -m evaluations.rehearsal PY_PTO_CHECKOUT SIMPLER_CHECKOUT` from the harness root with trusted checkouts at the [recorded revisions](../../evaluations/rehearsal-summary.json). The program executes one copied module from each HEAD in temporary repositories with deterministic workers and simulated roles.

PyPTO alignment failures fell from 113 of 512 to zero. The Simpler exercise added a JSON serializer and checked nested causes for 16 exception classes. Its initial failures represent an absent feature. Both runs exercised review, integration, simulated rollback, invalidation, new evidence and closure. Full upstream suites, live models, remote hardware and deployment remain outside this rehearsal.

## Full checkout rehearsal in v3.1

Run the following from InfraFrontier with trusted local checkouts. It executes code from each committed HEAD. Local edits stay outside the rehearsal.

```sh
python3 -m evaluations.onboarding "$PYPTO" "$SIMPLER"
```

The runner fetches a shallow copy of each committed tree into a private temporary repository. It rejects pre-existing coordinator state and engineering inputs, checks that bootstrap preserves tracked files, and confines each change to one new Python module. The PyPTO helper normalizes unaligned columns without modifying the protected upstream test generator. The Simpler serializer exercises nested error causes. The probes invoke these helpers directly.

The [recorded run](../../evaluations/onboarding-summary.json) covers 625 PyPTO entries and 604 Simpler entries. All 512 alignment probes and 16 serializer cases passed through simulated review, rollback, fresh integration and closure. Submodules were left uninitialized. The run covers scoped CPU contracts only. Production adoption still requires project builds, independent upstream tests, physical hardware checks where applicable and deployment controls.

The [validation workflow](../../.github/workflows/validate.yml) exercises an isolated Git fixture, checks the reference project's health and release evidence, and runs a separate native and DSH smoke test with local model fixtures. It requires no provider or deployment credentials.

## Offline project control in v3.4

The dashboard command generates a private HTML snapshot at `.project/reports/index.html`. Open the file locally. The Dependencies tab shows the task graph and can isolate upstream and downstream work or the union of milestone critical paths. Fit to width provides a compact overview. Return to normal scale to read dense graphs.

For managed projects, explicitly generating the dashboard also evaluates coordinator health, local release readiness and [current-cycle runtime measurements](improvement.md). These checks read logs and evidence while the coordinator lock is held. Ordinary state changes regenerate a lighter page to keep dispatch responsive. Run dashboard again and reload the file for updated metrics. Existing browser tabs retain their previous snapshot. Treat reports as private because they include task descriptions, worktree paths, history and checkpoint metadata.

The Recovery tab prepares a JSON request offline. The browser never needs a key. For a running lease, independently verify the worker has stopped and inspect local and remote side effects. Prepare a recovery request, inspect the downloaded file and supply it to the owner CLI. A successful recovery pauses the task. Refresh the page from a new dashboard command. A paused task with a saved patch and remaining attempts can prepare a separate handoff request after patch review. Approval queues the patch for the next dispatch.

The [request validator](../../pm/dashboard.py) matches the current state file digest, task, lease, action and applicable snapshot digest under the project lock. Any state change requires a new request. Recovery notes can be edited and must be reviewed by the owner. File matching grants no authority. Normal owner, snapshot and scope checks still apply. A successful request neither stops an external process nor starts a new worker.
