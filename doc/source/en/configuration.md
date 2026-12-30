# Configuration reference

## Which file to edit

Start from [the reference baseline](../../../examples/reference/baseline.yaml), [default policy](../../../policies/default.yaml), [runtime example](../../../examples/runtimes.yaml) and [portfolio file](../../../examples/portfolio.yaml). Keep the harness checkout separate from the project. Fields below describe the effective inputs read by v5.0.0.

| File | Lifecycle |
|---|---|
| `.engineering/project.yaml` | Installed profile. Supplies component defaults and recommended practices. |
| `.engineering/policy.yaml` | Set before import. Owner reviews and commits it with the input lock. |
| `.engineering/inputs.lock.yaml` | Maps each installed path to its SHA-256. Review intentional changes before updating the matching digest. |
| Baseline YAML | Reviewed external input to baseline or cycle. Subsequent edits to this file alone do not change state. |
| `.project/runtimes.yaml` | Private execution settings read before launching workers. Keep out of Git. |
| `.project/project.yaml` | CLI-owned snapshot. Use change control for revisions and cycle for a new baseline. |

## Complete minimum baseline

Save as baseline.yaml outside the project. Quote dates and device IDs so YAML preserves strings. IDs should start with an alphanumeric character and use letters, digits, periods, underscores or hyphens.

```yaml
milestones:
  M1: {goal: "Isolate a copy", criteria: "Mutation test passes", due: "2027-06-30"}
requirements:
  FR-01:
    revision: 1
    owner: runtime-lead
    source: SC-1
    scenario: Copy a byte buffer
    adr: ADR-01
    contract: copy@1
    acceptance: Mutating the source preserves copied bytes
    checks: {contract: simulator}
tasks:
  T01:
    title: Implement independent copy
    owner: implementer
    milestone: M1
    requirements: [FR-01]
    paths: [src/copy.py]
    risk: R2
    hours: 2
```

Every requirement needs a task. Each linked task inherits all its requirement checks. A reused check name must agree on environment and validator. A task owner cannot be enrolled in an independent role. Managed milestones enter committed.

| Optional fields | Meaning and limits |
|---|---|
| `priority`, `deps`, `decisions` | Default P1, no dependencies or decision gates. Dependencies must form a DAG. A decision needs question, owner and due. |
| `component`, `epic`, `feature`, `phase`, `subtasks` | Reporting and prompt context. Subtask labels do not create separately schedulable work. |
| `hours`, `budget` | Positive whole hours for estimates. Default attempt budget is 3 attempts and 45 minutes per attempt. Both must fit policy. |
| `risk`, `autonomy` | Defaults R2 and L2. R3/R4 require owner approval after independent review. The lower autonomy of task and policy wins. |
| `needs`, `node` | Default one agent. All needs must be positive integers in declared pools. Hardware work requires devices. A node pins SSH placement. |
| `capacity`, `nodes`, `github` | Top-level project pools, node inventory and optional PR policy. Default capacity is two agents and one reviewer. |

## Policy and check plans

The generic policy caps autonomy at L2 and permits up to three attempts and 90 minutes. L0 permits inspection only. L1 requires owner submission. Higher levels never merge or deploy automatically. Protected top-level paths include tests, docs, benchmarks and coordinator inputs. Critical prefixes require R4. Configure forbidden_imports by path prefix for selected Python imports. The current default r4_environments list is empty. Older policies omitting this key require hardware for R4.

A collect plan names the exact revision, requirement revisions and checks. Each check needs an environment and a nonempty argv list. The default timeout is 300 seconds. For a validator, repeat the approved specification under the check. Print exactly one JSON object, with no extra diagnostics on stdout or stderr. See [all six input/output pairs](../../../examples/domain-checks.yaml).

| Validator | Required observations |
|---|---|
| numeric | values vector matching expected length within atol plus rtol times absolute reference. |
| ir | Graph inputs, nodes and result with allowed and required operators. |
| lifetime | Ordered allocation, acquisition, release and free events. |
| collective | Rank progress for every declared epoch. |
| benchmark | Workload, unit and raw measurements. The requirement also needs benchmark workload, samples, unit and maximum. |
| hardware | Exact device and driver plus passed set to true. Verify provenance independently. |

## Runtime configuration

Copy the [disabled template](../../../examples/runtimes.yaml) into the coordinator directory. Enable only approved adapters. Store credentials in the named environment variable. Inline api_key is rejected. Keep TLS endpoints free of embedded credentials, query strings and fragments. HTTP is restricted to loopback.

| Setting | Default and effect |
|---|---|
| `default_runtime` | Unset. Supply a name explicitly or select one enabled adapter. |
| `execution.max_parallel_tasks` | 2 concurrent workers per invocation. Project-wide capacity still applies. |
| `execution.max_tasks_per_run` | Defaults to parallel limit for coordinate. A single run-ready invocation may issue more tasks. |
| `execution.routes` | Map task IDs to one adapter or an ordered list. Preflight checks every candidate. |
| `execution.minimum_outcomes` | 3 resolved comparable attempts per candidate before adaptive selection. |
| `execution.checkpoint_seconds` | 0 disables periodic drafts. Positive integers enable them for named local workers. |
| `max_model_calls`, `max_tool_calls`, `max_tokens` | Under execution. Defaults 40, 100 and 64000. Enforcement depends on the adapter's telemetry. Set provider quotas separately. |
| `usd_per_million_tokens` | Optional top-level mapping of adapter names to nonnegative blended prices. Missing token measurements prevent cost comparison. |

Native and DSH require a model and default to the DEEPSEEK_API_KEY environment variable. Native uses non-streaming chat completions with tool support and usage totals. Only approved argv arrays belong in checks. DSH uses the pinned SDK, sdk profile and workspace-write mode. Codex requires its installed, authenticated CLI. SSH uses reviewed host aliases and independent worker configuration. See [the deployment and fleet guide](operations.md).
