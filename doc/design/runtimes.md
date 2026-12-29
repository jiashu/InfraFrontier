# Runtime integration decision

Use the [adapter extension guide](../source/en/development.md) and [practical tutorials](../source/en/tutorials.md) for current integration and comparison procedures.

Keep scheduling, scope, leases, Git submission and evidence in InfraFrontier. Run one adapter process per attempt. This lets the coordinator survive provider changes and use the same acceptance rules with shell workers, native model calls, DeepSeek Harness and Codex. See the [comparative survey](harness-survey.md) and [example configuration](../../examples/runtimes.yaml).

## Worker contract

The existing executable path receives the original task and requirements JSON in `INFRAFRONTIER_TASK` and owns its commits. Named runtimes receive a task context and ephemeral options through a pipe. The controller supplies the worktree input commit including prerequisites. The named runtime leaves edits against that commit. The coordinator rechecks its lease, autonomy, write scope, staged paths, clean revision and architecture before submission. A submitted revision still needs independent evidence and review.

Inspect per-lease JSONL in `.project/artifacts/runtimes/` with `runtime inspect TASK`. Events record starts, usage where reported, session IDs, execution outcomes and handoffs. They omit prompts, tool content and API keys. DSH stores separate private SDK state alongside events. Native model messages live in memory for the attempt. Inspection does not resume work. A failed worker may have left external side effects. Follow [owner recovery](execution.md) and explicitly transfer useful edits to a new worktree.

| Backend | Setup and limits |
|---|---|
| subprocess | Explicit argv, existing log and commit contract. Only the lease bounds execution. |
| native | OpenAI-compatible non-streaming chat completions. Requires tool calling and total token usage. Exact text patches, tracked-file search, reads and configured checks. Calls and tools are bounded before execution. Usage is charged after each response. |
| dsh | Optional pinned Python SDK and bundled runtime. Standard SDK profile, per-attempt home, workspace-write, explicit approval denial. Budgets use observed session events. |
| codex | Installed signed-in Codex CLI with JSON events, workspace-write and no interactive approvals. Tool and token limits are checked from reported events. Its CLI does not expose individual model request counts. |

Token and event limits cannot guarantee a provider spend cap. Set quotas at the provider. Native `checks` maps names to reviewed argument arrays. Their outputs can be sent to the model. These checks carry no CI authority. Worktrees provide no host isolation. Run only trusted programs in a dedicated account with a restricted home and no reviewer secrets. Keep local configuration, model endpoints and executable search paths under operator control.

## Reproducing the comparison

Run from the repository root in a fresh environment with the optional SDK. Add `--include-codex` only with an installed Codex CLI. The scripted run uses loopback API fixtures, an isolated Codex home and simulated reviewer roles. It exercises real adapters and Git submissions. Its reference responses deliberately supply the correct solution. Success measures integration and says nothing about model quality.

```sh
python3 -m pip install -r requirements.txt -r requirements-dsh.txt
python3 -m unittest discover -v
python3 -m evaluations.pilot /tmp/infrafrontier-scripted --jobs 4 --include-codex
```

Choose a new private directory per run. The twelve CPU exercises cover indexing, layout, integer operations, ordering and buffer calculations. The default runs three repetitions in seeded random order. Each trial records the input, candidate, usage and elapsed time including setup. Inspect `trials.jsonl`, `summary.json` and individual manifests. This pilot does not measure GPU performance or exercise a real release.

For an opt-in live comparison, enable one or more providers in a private configuration copied from the example. Use `--live-config PATH` instead of `--include-codex`. This sends prompts to configured services, can incur charges and **executes generated code locally**. Use a disposable, isolated machine. Keep fixture settings out of live configurations. Run one case first with `--case alignment --repeats 1`. For engineering outcomes use the separate `scorecard` command with measured reviewer time, costs, attempt counts and recovery coverage. Keep failure counts even when accepted changes are zero.

## Recovery and evaluation in v2.3

Run `./infrafrontier --root PROJECT runtime diagnose TASK` before intervention. It compares the current lease, checkout, requirement revisions, baseline, session and terminal event. It cannot confirm a process stopped. Confirm that separately before owner recovery. The reader tolerates a truncated final event and ignores earlier attempts when reporting the current lease. Native and DSH workers now receive private HOME and TMPDIR directories per attempt. This limits accidental credential inheritance but does not isolate the host.

Use one enabled runtime for a live smoke test or several for a comparison. The pilot records failures in the denominator and reports median and p95 trial durations, including setup. For live trials, an optional top-level `usd_per_million_tokens` mapping supplies a blended USD rate per runtime. Estimates include failed attempts and stay null when any trial lacks token usage. Scripted runs never report monetary costs. Review is simulated and human time remains unmeasured. A matching initial commit and trial set are required for comparing completed inputs.

## Native repair loop

For trusted local pre-submission checks, configure the following fields under `runtimes.native`. Replace the example program with a reviewed executable outside the worker tree.

```yaml
checks:
  smoke: [python3, -I, -B, /trusted/smoke.py]
repair_checks: [smoke]
max_repairs: 1
```

On proposed completion the runtime reruns the named checks in order. The first failing check can trigger another turn with up to 4,000 characters of diagnostic output. Review what the command prints before enabling it. Every retry starts the checks from the beginning and shares the lease, model, tool and token limits. Tool failures, timeout or budget exhaustion stop execution. With the default empty list no automatic checks run. A failed configured check with zero repairs stops for owner intervention. Successful local checks never replace independent evidence. Inspect local check exit codes and repair rounds in `runtime inspect TASK`.

Named workers also receive the task's subtasks, resolved decisions, dependency revisions and any [approved handoff](execution.md). Other tasks' conversations are excluded.

## Matched comparisons in v3.1

Enable only native and DSH in a private copy of the runtime configuration. Both must use the same model and base URL. Review quotas and isolate generated code before running trials.

```sh
python3 -m evaluations.pilot "$OUTPUT" --live-config "$CONFIG" --matched-pair --case alignment --repeats 1 --preflight
```

Preflight checks local settings, installed adapters and the presence of credentials. It creates no trial directory and makes no provider request. Remove `--preflight` to run the two billable trials. A failed matched trial produces a nonzero exit after reporting the cohort. Inspect per-trial records for the actual inputs, failure stages and usage coverage.

The [scripted comparison](../../evaluations/matched-summary.json) used `--matched-pair --jobs 4` without a live configuration. Both adapters passed 36 trials across 12 tasks. Each adapter used its own loopback fixture with the same scripted solution. The timings include setup under concurrent load. They cannot establish a live model quality, cost or latency advantage.
