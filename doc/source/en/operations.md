# Fleet and operations handbook

## Coordinate two projects

Prepare separate managed roots. Use [the baseline procedure](managed-workflow.md#start-a-managed-project) in each. The following example assumes compiler/T02 consumes an accepted runtime/T01 change. Set runtime routes in each project's private .project/runtimes.yaml. The portfolio lists which tasks may compete for resources.

```yaml
projects:
  compiler: ../pypto
  runtime: ../simpler
capacity: {agents: 3, devices: 2}
requires:
  compiler/T02: [runtime/T01]
routes: [compiler/T02, runtime/T01]
```

Relative roots resolve from the portfolio file. The planner counts running leases, including expired ones, against shared capacity. It also enforces each project's limits. Cycles, duplicate roots and unknown references fail validation. Plan may omit routes. Run requires explicit routes.

```sh
./infrafrontier --json fleet plan "$PORTFOLIO"
./infrafrontier --json fleet status "$PORTFOLIO"
```

Check waiting, running, free, batch and after_batch. Only after reviewing the target projects and permitted workers, execute one allocation.

```sh
./infrafrontier --json fleet run "$PORTFOLIO"
./infrafrontier --json fleet status "$PORTFOLIO"
```

The runtime task must reach Done before the compiler task can run. Transfer approved source or artifacts separately. Review downstream evidence when upstream decisions change. Fleet does not copy commits or invalidate other projects automatically. Local budget limits can shrink a batch. A lock conflict means another portfolio invocation may still be active.

Each project keeps the last launch in .project/artifacts/fleet.json. A dispatching entry after interruption requires investigation. Inspect means the batch reported an error. Returned means the coordinator returned from the batch. Confirm acceptance in the task state. A fresh run uses the current backlog and leases.

## Remote worker and device reservations

In the managed baseline set the nodes inventory and add node and needs to the existing task. Use string device IDs. Assign one physical host to one project per shared pool.

```yaml
nodes:
  lab: {slots: 2, devices: ["0", "1"]}
```

```yaml
node: lab
needs: {agents: 1, devices: 1}
```

Merge this into the coordinator runtime file. Verify host keys and noninteractive access independently.

```yaml
runtimes:
  ssh:
    enabled: true
    hosts: {lab: lab-worker}
```

On the worker install the same harness and Git, expose infrafrontier on PATH and create $HOME/.config/infrafrontier/worker.yaml with a reviewed absolute command.

```yaml
node: lab
slots: 2
devices: ["0", "1"]
max_seconds: 1800
command: [/opt/engineering/bin/implement-task]
```

```sh
"$IF" --root "$ROOT" runtime doctor ssh
"$IF" --root "$ROOT" runtime gpu-inventory lab
"$IF" --root "$ROOT" next remote
"$IF" --root "$ROOT" --runtime ssh run T01 worker-1
```

Use gpu-inventory only for NVIDIA workers with nvidia-smi. It checks the ordered inventory and slots. It cannot prove free memory or successful computation. The SSH adapter transfers indexed regular files except .project, up to 64 MiB per snapshot. Symlinks and submodules are unsupported. The worker gets a temporary Git index, no original history and device visibility environment variables. Apply real isolation outside the harness. A disconnect requires an independent stop check.

## Reuse a reviewed note

Use the source owner's key to export one active note. Supply a new private file path. Search only a trusted directory of bundles. Verify the source and read the note before explicitly approving its payload digest.

```sh
umask 077
"$IF" --root "$SOURCE" --owner-key "$SOURCE_OWNER" guidance-export FR-01 > "$LIBRARY/copy.json"
"$IF" --root "$TARGET" advise notes FR-02 "$LIBRARY" "copy aliasing"
"$IF" --root "$TARGET" --owner-key "$TARGET_OWNER" guidance-import FR-02 1 "$LIBRARY/copy.json" "$APPROVED_DIGEST"
```

Matching excludes owner, source and revision. Scenario, ADR, acceptance text, checks and validators still have to match. Ranking uses overlapping query words. Import replaces the target note. Keep secrets out of prompts and notes.

## Role maintenance and incident response

Protect .project with mode 700 and role files with mode 600. Use regular files owned by the invoking account. Keep the owner key backed up separately. Rotation replaces an enrolled actor's capability and preserves their role. Revocation permanently retires the actor name. Enroll an independent replacement first if continuity is essential.

```sh
manage_project rotate verifier "$KEYS/verifier-new"
manage_project enroll verifier2 ci "$KEYS/verifier2"
manage_project revoke verifier "custodian retired"
"$IF" --root "$ROOT" health
```

These examples use the owner function from [managed setup](managed-workflow.md#start-a-managed-project). Move old files out of circulation. Investigate a compromised account separately. Local key management cannot secure a host an attacker controls. Preserve audit events and independently review previous approvals.

## Monitoring and recovery

Run health for active lease expiry, damaged current evidence, unreadable attempt logs, missing roles and shared-directory permissions. Metrics outputs Prometheus gauges. Write successful exports atomically and monitor freshness. The current-cycle performance report and retained attempt logs can cover different periods. Polling scans logs and evidence under the project lock. Measure its impact before increasing frequency.

```sh
"$IF" --root "$ROOT" metrics
"$IF" --root "$ROOT" runtime diagnose T01
"$IF" --root "$ROOT" runtime history T01
"$IF" --root "$ROOT" runtime inspect T01
```

Confirm the process stopped, inspect side effects, and compare the saved digest, timestamp and paths to the intended edits. A periodic draft may capture incomplete work. Use [owner handoff](managed-workflow.md#dispatch-and-recovery) or the [dashboard request](managed-workflow.md#offline-dashboard). A new attempt still consumes its budget. For full backup scope see [the recovery drill](qualification.md#recovery-drill).
