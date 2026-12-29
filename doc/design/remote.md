# SSH workers and accelerator reservations

For shared scheduling see the [fleet handbook](../source/en/operations.md). Avoid registering one physical accelerator in multiple independent pools.

The coordinator owns a single project directory. Each remote task declares a node alias and capacity needs in the approved baseline. Jobs on the same node reserve distinct slots and visible device IDs under the coordinator lock. Existing dependency, global capacity and path checks remain in force. See [local protocol tests](../../tests/test_remote.py).

## Configure the coordinator

Add the following inventory to the baseline before import. Specify each physical host once. Device IDs are strings. Set the global devices capacity explicitly to apply a lower aggregate limit.

```yaml
nodes:
  lab: {slots: 2, devices: ["0", "1"]}
```

For a task in the baseline, set `node: lab` and `needs: {agents: 1, devices: 1}`. Omit devices for a CPU job. Nodes are pinned per task. Use a fresh baseline cycle for inventory changes. The operator also configures the following entry under `runtimes` in the coordinator's private `.project/runtimes.yaml`.

```yaml
ssh:
  enabled: true
  hosts: {lab: lab-worker}
```

Configure that SSH alias and verify the server key separately. Noninteractive SSH must work with the coordinator account. The adapter requires a previously trusted host key and disables forwarding. It never sends model credentials or coordinator role keys from the environment. **All regular files in the Git index except .project are sent**, along with task context. Ensure the repository and prompts are approved for the host. Symlinks and submodules are unsupported. Transfers are limited to 64 MiB of file data in each snapshot.

## Configure the worker

Install the same InfraFrontier version and its base dependencies on a trusted POSIX host with Git. Make `infrafrontier` available in the noninteractive SSH PATH. Set up `~/.config/infrafrontier/worker.yaml` on the worker account.

```yaml
node: lab
slots: 2
devices: ["0", "1"]
max_seconds: 1800
command: [/opt/engineering/bin/implement-task]
```

The worker administrator selects a fixed executable and arguments. It receives `INFRAFRONTIER_TASK` as JSON with id, paths and prompt, plus `INFRAFRONTIER_LEASE`. It runs in a temporary workspace with a new Git index and no project history. Edit files in place and exit zero. Its temporary HOME is discarded. Configure any necessary credentials on the worker independently. Device visibility uses CUDA_VISIBLE_DEVICES, ROCR_VISIBLE_DEVICES and ASCEND_RT_VISIBLE_DEVICES. These are hints to runtime libraries. Use external isolation to enforce access. A single worker account shares slot and device locks under `~/.local/state/infrafrontier`. Distinct accounts cannot coordinate through those locks.

## Run and recover

```sh
./infrafrontier --root PROJECT next remote
./infrafrontier --root PROJECT runtime doctor ssh
./infrafrontier --root PROJECT --runtime ssh run T01 worker-1
./infrafrontier --root PROJECT --runtime ssh run-ready
./infrafrontier --root PROJECT runtime diagnose T01
```

Doctor checks local configuration only. Local and remote batches filter by placement. A dropped connection can leave a worker active until its deadline. Match the lease ID against the remote marker, confirm that the process has stopped and inspect side effects before owner recovery. The marker prevents repeated execution and does not prove completion. Keep clocks synchronized. A stale or malformed response cannot submit a revision. Verification and hardware attestation are separate from worker reservations. No external cluster scheduler or physical GPU is required for the test suite.

## NVIDIA inventory preflight

After configuring the baseline and worker, run `./infrafrontier --root PROJECT runtime gpu-inventory lab`. The coordinator uses the reviewed SSH alias and requests an inventory without sending source files or reserving a lease. The worker queries `nvidia-smi` for indices and GPU UUIDs. Each configured identifier must resolve to a distinct visible GPU. The worker's node, slot count and ordered device list must match the baseline. Extra physical GPUs outside that list are ignored.

Prefer UUIDs when device order may change. This optional check is a snapshot. It cannot confirm free memory, driver compatibility, accelerator computation or exclusive access. Run independent hardware checks before accepting hardware claims.
