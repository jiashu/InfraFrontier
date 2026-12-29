# Managed workflow

## Managed engineering

Use the managed workflow for versioned engineering work in a local Git repository. For lightweight planning, use the [pilot walkthrough](quick-start.md#try-the-planning-pilot). Use separate project roots. A managed baseline takes over task dispatch, reviews and acceptance.

## Trust boundary

Use a trusted coordinator and filesystem. A Git worktree separates file changes but shares repository metadata, objects, hooks and host privileges. It cannot contain a hostile process. Run only reviewed programs through `run` and `collect`. For untrusted changes use a separate sandbox or isolated CI runner without access to coordinator state, keys, private files or publishing credentials. Keep the protected policy and verifier outside worker control. Key checks establish possession of a local capability. People with direct write access to state or the CLI can bypass them.

GitHub issue exports remain proposals. The bundled CI workflow tests this repository. The target project's CI service must supply independent evidence. InfraFrontier records approval, rollout and rollback decisions. Operating a production environment remains the release operator's responsibility.

## Start a managed project

Choose a fresh coordinator with Git initialized. Keep `.project/` on durable storage outside worker access, backed up together with its artifact archive. Use one coordinator directory for all CLI calls. Do not commit logs, keys, worktrees or reports. Keep state in a separate administrative revision history if needed. Updating the active source branch with administrative commits changes the baseline.

```sh
IF="$PWD/infrafrontier"
ROOT=/path/to/project
KEYS=/private/path/outside/project
mkdir -m 700 "$KEYS"
"$IF" --root "$ROOT" init "My AI infrastructure project"
mv "$ROOT/.project/owner.key" "$KEYS/owner"
manage_project() {
  "$IF" --root "$ROOT" --owner-key "$KEYS/owner" "$@"
}
manage_project bootstrap generic
```

Omitting the profile selects `generic`. Choose the profile that fits your project. The other profiles are serving, framework, compiler, runtime, driver, simulator, kernel or collectives. Bootstrap preserves existing files. Inspect the profile, policy, templates, installed skills and input lock. After intentional edits regenerate the corresponding SHA-256 entries in `.engineering/inputs.lock.yaml` under owner review. Commit the installed files before importing the baseline. Keep the harness itself in a separate checkout.

```sh
manage_project baseline /path/to/reviewed-baseline.yaml
manage_project enroll verifier ci "$KEYS/verifier"
manage_project enroll reviewer review "$KEYS/reviewer"
manage_project enroll operator release "$KEYS/operator"
"$IF" --root "$ROOT" trace
"$IF" --root "$ROOT" plan
```

Distribute each role key privately to its assigned custodian. Each key path must be new. Store backups separately. In later command examples, replace the role key path with the private path held by that operator. The example owner function illustrates owner operations only. Workers should have access to their task contracts and checkouts alone.

## Baseline and planning

Use stable identifiers. The baseline file contains requirements, milestones and tasks, plus optional decisions and capacity. See the [software-only serving example](../../../examples/serving/baseline.yaml) for a project-defined staging pool. The identifiers below are examples. Replace them with those from your baseline.

- Requirements carry a numeric revision, owner, source, scenario, ADR, contract, acceptance text and a mapping of check IDs to environments. Each required check applies to every task linked to that requirement. Split requirements where scopes differ. Use an approved numeric benchmark contract with workload, samples, unit and maximum for a lower-is-better measurement.
- Tasks link to requirements and a milestone. Optional fields include deps, decisions, component, phase, epic, feature, priority, subtasks, hours, needs, risk, autonomy and budget. Paths are relative to the target checkout. Approval covers the full scope. Commit source changes only inside those paths.
- R3 and R4 require owner approval after independent review. The policy field `r4_environments` selects additional required environments for R4. Older policies without this field still require hardware. Declare `capacity.devices` in the baseline and `needs.devices` on the task if a check targets hardware. Protected paths and a critical path list come from the policy. The Python architecture checker enforces configured static import boundaries. Dynamic loading and non-Python dependencies require target-specific checks.
- L0 prevents dispatch. L1 requires a trusted owner to handle submission. L2 permits local candidate commits. L3 and L4 never trigger automatic merge or deployment. Project policy caps task authority. The default is L2.
- Use `workflow greenfield`, `workflow brownfield`, `workflow feature`, `workflow bugfix`, `workflow optimization` or `workflow bootstrap` to inspect the relevant steps. Check `next` before dispatch. In managed mode use `dispatch` or `run` instead of pilot `claim`.
- Use owner commands `iteration ID JSON`, `capacity NAME COUNT`, `task priority ID P0`, `risk ID TEXT` and `reschedule M1 YYYY-MM-DD` to manage scheduling. The iteration budget is a planning constraint.

## Decisions and change control

Decisions in the baseline require question, owner and due. Use `manage_project decide D1 1 approve "rationale"`. For other outcomes replace `approve` with `reject` or `defer`. Rejection leaves the gate closed and increments the decision revision. Reopening invalidates affected results. The free-text pilot resolver is disabled for managed projects.

Run `change propose CR1 proposal.yaml` against an existing requirement. The proposal includes the requirement ID, full proposed next revision, reason and rollback plan. A pending proposal blocks affected tasks and descendants. Recover running work first. Use `change amend CR1 replacement.yaml` to increment the proposal revision. The owner decides with `change approve CR1 2`, `change reject CR1 2` or `change withdraw CR1 2`. Approval rechecks the baseline, resets affected results and derives new checks. Rejection preserves the old requirement. Independent tasks remain available.

## Dispatch and recovery

```sh
"$IF" --root "$ROOT" --json dispatch T01 worker-1
"$IF" --root "$ROOT" checkpoint T01 LEASE_ID "reproducer and remaining work"
"$IF" --root "$ROOT" finish T01 LEASE_ID
```

Dispatch creates a detached worktree, bringing in accepted dependency commits. Inspect the returned path, base, input commit and expiry. Keep the coordinator HEAD at its original baseline until all candidate reviews are complete. Commit only intended files in the worktree before finishing. A dirty checkout, protected change or stale lease prevents submission. Resolve dependency merge conflicts manually and inspect any retained worktrees before retrying.

Alternatively, run `run T01 worker-1 -- EXECUTABLE ARG...` once for a ready task. The selected process receives its assignment through `INFRAFRONTIER_TASK` as JSON, runs in the worktree and must leave its work committed at L2. Output goes to a local worker log. This launches the explicit command with the current account's privileges. No coding service is selected automatically.

After failure inspect `status`, the log and worktree. An expired lease blocks submission and keeps resources reserved until a human confirms the worker stopped. Use `recover T01 "observations"` and `task resume T01` with the owner key, then dispatch again. Each attempt uses a fresh worktree. Recover useful edits explicitly from the prior path. The attempt cap stops repeated failures. Reconcile an externally advanced base with `reconcile OLD_FULL_SHA` only after reviewing the new baseline. This invalidates all current task results. Worktrees and artifacts are retained for inspection.

### Named runtimes

For trusted local projects, copy `examples/runtimes.yaml` from the InfraFrontier checkout to `$ROOT/.project/runtimes.yaml`. Review endpoints and check programs before enabling them. Set `enabled: true` only on the selected runtime. Supply the named credential through the parent process environment. DSH requires `python3 -m pip install -r requirements-dsh.txt` in the same environment. Codex requires an installed, signed-in CLI. The native adapter uses Python's standard library.

```sh
"$IF" runtime list
"$IF" --root "$ROOT" runtime doctor native
"$IF" --root "$ROOT" --runtime native run T01 worker-1
"$IF" --root "$ROOT" runtime inspect T01
"$IF" --root "$ROOT" --runtime dsh run-ready
```

These commands illustrate separate operations. `run-ready` rechecks readiness as each slot opens. It stops claiming work on failure or L1 handoff and lets active workers finish. Choose a named runtime explicitly or set `default_runtime`. A command after `--` selects the original executable worker. Do not combine it with `--runtime`.

Named agents leave uncommitted edits. At L2 and above the coordinator checks the paths, creates a local commit and submits it through the normal gates. L1 always leaves the edits to the owner. On failure inspect the recorded attempt and retained worktree before owner recovery. A fresh attempt has a new lease and session.

The provider receives task and repository context. Worktrees share Git metadata and run with local user privileges. Keep credentials and independent review infrastructure outside the worker's reach. Restrict access to `.project/artifacts/runtimes/` because SDK history may contain sensitive source and tool output.

### Coordinate multiple runtimes

Merge these fields into the existing execution section of your private runtimes.yaml. Enable the named adapters separately and replace the task IDs with current baseline tasks.

```yaml
execution:
  routes: {T01: native, T02: dsh}
  max_parallel_tasks: 2
  max_tasks_per_run: 4
  checkpoint_seconds: 120
```

Optionally save reviewed guidance for a requirement revision before dispatch. Replace the file argument with a single dash to remove the note. Named workers may send this text to external services. Exclude secrets.

```sh
manage_project guidance FR-01 1 ./reviewed-note.txt
"$IF" --root "$ROOT" coordinate plan
"$IF" --root "$ROOT" coordinate run
"$IF" --root "$ROOT" runtime diagnose T01
```

Plan previews the next batch. Run rechecks readiness and dispatches only mapped tasks. Failure or an owner handoff stops new claims. Independent verification and review remain required. The interval enables periodic snapshots for named local workers. Set it to zero to disable them. Inspect the saved digest and patch before recovery. See [coordination and recovery](../../design/execution.md).

### Review proposals and runtime outcomes

Before importing a baseline, split a task with multiple independent paths into a proposal. Choose a new output filename. Review each child's dependencies, inherited checks and budget before owner import.

```sh
"$IF" decompose baseline.yaml T01 > proposed.yaml
```

To share one active note, export it privately. Inspect the text and verify its source before importing. Set TARGET and TARGET_OWNER to the receiving project and its owner key. Replace the target requirement, revision and REVIEWED_SHA256 with the intended values and the reviewed payload digest. Import replaces existing guidance for that requirement.

```sh
umask 077
manage_project guidance-export FR-01 > guidance.json
"$IF" --root "$TARGET" --owner-key "$TARGET_OWNER" guidance-import FR-02 1 guidance.json REVIEWED_SHA256
```

To allow adaptive selection, merge these fields into your private runtime configuration. The first candidate stays selected until both have enough matching outcomes. Review the [measurement rules](../../design/improvement.md) and inspect the plan before dispatch.

```yaml
execution:
  routes: {T01: [native, dsh]}
  minimum_outcomes: 3
```

```sh
"$IF" --root "$ROOT" --json performance
"$IF" --root "$ROOT" coordinate plan
```

### Carry work into a new attempt

The snapshot option records the current scoped edits, including new non-ignored files. Use the returned snapshot digest. The owner must confirm the worker stopped and inspect its side effects before recovery. The following commands illustrate a saved checkpoint and a later restart.

```sh
"$IF" --root "$ROOT" checkpoint T01 LEASE_ID "partial implementation" snapshot
"$IF" --root "$ROOT" runtime history T01
manage_project recover T01 "worker stopped and side effects inspected"
manage_project handoff T01 LEASE_ID "preserve copy semantics and handle empty inputs" SNAPSHOT_SHA256
"$IF" --root "$ROOT" --runtime native run T01 worker-2
```

Omit the digest to capture the current stopped workspace instead. A handoff queues a fresh attempt. Do not also run `task resume`. Use `discard-handoff TASK LEASE_ID` with the owner key to remove a queued handoff. From Verification or Review, handing back the exact clean candidate without a digest rejects it for repair and clears prior acceptance evidence. The owner note goes to the next worker. Keep secrets out of it.

For native workers, define trusted check commands under `runtimes.native.checks`, list their names in `repair_checks` and set `max_repairs` to a small positive integer to permit another model turn on failure. With zero repairs, a configured failed check stops execution. A passing check still requires independent CI. Failure output may be sent to the model.

### Remote execution and GitHub

For [SSH workers](../../design/remote.md), declare nodes in the approved baseline and configure the worker separately. Use `next remote` to preview eligible remote tasks. Check the remote process before recovering a disconnected lease.

[GitHub integration](../../design/github.md) is optional. Issue synchronization produces proposals only. A project with a GitHub baseline policy requires the CI actor to submit both matching Actions runs and the independent evidence manifest.

## Offline dashboard

Generate the dashboard and open the printed HTML path. Dependencies lets you focus a task or show milestone critical paths. Performance compares current-cycle acceptance, execution time, time to acceptance and token usage. Refresh with this command after updates.

```sh
"$IF" --root "$ROOT" dashboard
```

In Recovery, confirm the worker stopped and inspect its side effects before preparing a request. Download the JSON, review its task, lease, action and note, then set REQUEST_FILE to its path. Keep keys outside the browser.

```sh
manage_project apply-recovery "$REQUEST_FILE"
"$IF" --root "$ROOT" dashboard
```

Reload the regenerated page. Recovery pauses the task. To reuse a saved draft, inspect the patch and repeat the procedure with a new handoff request. A stale request requires a fresh snapshot. See [offline controls](../../design/operations.md).

## Operational checks

Run health to inspect coordinator faults. Metrics exports Prometheus gauges. Run release-check after integration to verify local evidence. A failed check exits with code 2. Authorization and deployment are separate steps. See the [operations guide](../../design/operations.md) for permissions and recovery.

```sh
"$IF" --root "$ROOT" health
"$IF" --root "$ROOT" metrics
"$IF" --root "$ROOT" release-check
```

For a configured NVIDIA worker, check the [remote inventory](../../design/remote.md) before dispatch. Replace lab with the baseline node. The check leaves the task queue unchanged.

```sh
"$IF" --root "$ROOT" runtime gpu-inventory lab
```

## Independent evidence

Use `runtime diagnose TASK` to compare the active lease, worktree and latest events before recovery. It cannot confirm that a process stopped.

For [domain checks](../../design/domain-checks.md), bind the validator to the check in the approved requirement and repeat it in the collection plan. Print one JSON object. The coordinator validates it again when attesting the result.

Use a clean checkout and reviewed check plan outside it. The sample below illustrates a CI contract check. Substitute the check name, environment, revision and command from your project. Run `collect CHECKOUT PLAN OUTPUT` to execute a list of argument arrays, retain logs and produce a new manifest. A check must fail with a nonzero exit code on failed assertions. The runner cannot infer a skipped test from a zero exit code. Test plans are trusted executable input. Do not evaluate a plan from a worker or an issue.

```yaml
revision: "FULL_GIT_SHA"
requirements: {FR-01: 1}
checks:
  contract:
    environment: ci
    argv: [python3, -m, unittest, tests.test_contract]
    seconds: 120
```

Use a fresh output path. For example, run `"$IF" collect "$CHECKOUT" plan.yaml candidate.json` with CHECKOUT set to the clean candidate directory. For externally generated manifests each check must include environment, run ID, result equal to pass, readable artifact path and SHA-256. Hardware checks require device and driver identifiers. Benchmark checks require workload, unit, sample count and observed result. Independent CI must verify that metadata corresponds to the actual run. The coordinator checks the declared values and archive integrity.

```sh
"$IF" --root "$ROOT" --actor-key "$KEYS/verifier" attest T01 candidate.json
"$IF" --root "$ROOT" --actor-key "$KEYS/reviewer" review T01 FULL_GIT_SHA
```

For R3 and R4 the owner must additionally run `task approve T01 FULL_GIT_SHA`. Reject with `task reject T01 "reason"` before acceptance or invalidate with `task invalidate T01 "reason"` after acceptance.

## Integration and release

Merge reviewed commits in the target repository while preserving ancestry. Rerun the required checks at the integrated SHA. The integration file contains `revision` and a `tasks` mapping from each task ID to its full evidence manifest for that SHA. Keep evidence files available to the coordinator.

```sh
"$IF" --root "$ROOT" --actor-key "$KEYS/verifier" integrate integrated.json
"$IF" --root "$ROOT" --actor-key "$KEYS/operator" release v1 rollout.yaml
"$IF" --root "$ROOT" --actor-key "$KEYS/operator" close v1 "observations"
```

The rollout file contains revision, scenario equal to pass, rollback, monitor and stop. Record `rollback v1 "observations"` instead of closure after an operator has rolled back. Rollback clears current integration authorization. Reverify the integrated revision before another release. Retain the integrated evidence and review the trace index under `.project/reports/trace.json`. The dashboard includes Trace, Changes, Workers and Releases for managed projects.

## Evaluation

```sh
make test
./infrafrontier scorecard evaluations/simulated.yaml
```

Optional example: `make example-transfer` replays a finite trace for the asynchronous transfer case. It is independent of project verification. The scorecard compares cohorts with matching workloads and execution environments. Replace the simulated counts with measured data. A passing scorecard never authorizes a release.

## Start the next cycle

At an integrated HEAD with a closed release, use the owner command `cycle RELEASE_ID NEXT_BASELINE.yaml`. This archives the previous requirements, tasks, changes, decisions and milestones in project state. It preserves the actor registry, release history and audit events. The next cycle imports a complete reviewed baseline against the current Git revision. An open or rolled-back release cannot start a cycle.

## Production qualification

Use these commands separately. The initial report lists evidence gaps. After integration and staging closure, choose a new private backup directory outside the project. Save the returned manifest digest independently. Supply measured pilot data for the final review. Exit code 2 signals missing evidence. The report cannot authorize deployment. See the [release guide](../../design/releases.md).

```sh
"$IF" --root "$ROOT" qualify
manage_project backup "$ARCHIVE"
"$IF" restore-check "$ARCHIVE" "$MANIFEST_SHA256"
"$IF" --root "$ROOT" qualify "$ARCHIVE" "$MANIFEST_SHA256" "$MEASURED_PILOT"
```

## External rollout and key custody

The `close` example above applies to a plan without a deployment mapping. For mapped releases follow the [staging handoff and recovery drill](qualification.md). Verify the controller receipt before recording it. See [operations](operations.md) for actor rotation, revocation and worker recovery.
