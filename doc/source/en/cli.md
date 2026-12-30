# CLI reference

## Invocation

Run from the harness checkout. Examples use a POSIX shell. Uppercase words in tables denote values to supply. Brackets mark optional arguments. Put global options before the command. Paths are relative to the calling directory unless specified otherwise.

```sh
./infrafrontier --version
./infrafrontier --help
./infrafrontier --root "$ROOT" --json status
```

| Option | Effect |
|---|---|
| `--port NUMBER` | Loopback console port for serve. Defaults to 8765. |
| `--root PATH` | Coordinator directory, defaulting to the current directory. For portfolio this selects the output directory. |
| `--json` | Prefer structured output. A state transition usually returns a snapshot with a result field. Worker commands return their own result. |
| `--owner-key FILE` | Owner capability. Keep the file outside the checkout. |
| `--actor-key FILE` | Use the enrolled CI, review or release key for that step. |
| `--runtime NAME` | Select native, dsh, codex or ssh with run or run-ready. |
| `--reason TEXT` | Supplies the action value in place of positional text. Use for explanations. |
| `--demo` | Load the simulated transfer plan during init. |
| `--environment NAME` | Require at least one matching collect check. hardware-test maps to hardware. Other choices are simulator and benchmark. |

Exit 0 means the requested command succeeded. Exit 1 usually indicates a command or validation error. Exit 2 can indicate argument errors, failed health, release-check or qualify gates, or worker errors in coordinate run or fleet run. Inspect stderr and the returned JSON. An empty batch is valid. A successful dispatch says nothing about acceptance.

## Setup and project views

| Syntax | Behavior |
|---|---|
| `init [TITLE]` | Create .project and a private owner.key once. |
| `bootstrap [PROFILE]` | Owner installs reviewed inputs before baseline. Default generic. |
| `baseline FILE` | Owner imports a complete managed plan into an empty project. |
| `cycle TAG FILE` | Owner archives the closed release cycle and imports a new baseline at integrated HEAD. |
| `workflow NAME` | Print an outline. Available names are bootstrap, greenfield, brownfield, feature, bugfix and optimization. |
| `status` | Inspect task states and reasons. JSON includes the project view. |
| `plan` | Display ranked work and milestone paths. |
| `prioritize` | Show the ranked queue without allocating work. |
| `next [local/remote]` | Show the compatible batch, optionally restricted by placement. |
| `blockers` | List blocked tasks and reasons. |
| `dependencies` | List prerequisites and waits. |
| `validate` | Recompute and validate the project snapshot. |
| `replan` | Recompute the plan and regenerate reports. |
| `dashboard` | Rebuild the offline dashboard and print its path. Includes managed health and performance. |
| `report KIND` | Regenerate reports. Choose daily, weekly, milestone, management or engineering. |
| `reconcile OLD_BASE_SHA` | Owner accepts a reviewed change to HEAD and resets tasks. Resolve workers and pending changes first. |
| `trace` | Return the managed requirement mapping and pending tasks. |
| `architecture` | Check the current Git revision against configured static import rules. |

## Planning and decisions

| Syntax | Behavior |
|---|---|
| `milestone ID JSON` | Pilot owner adds goal, criteria and due date. |
| `commit MILESTONE` | Pilot owner commits a nonempty milestone to the plan. No Git operation. |
| `iteration ID JSON` | Owner assigns a list of tasks within an hours budget. |
| `capacity POOL COUNT` | Owner adjusts capacity. Managed remote pools derive from inventory. |
| `risk ID TEXT` | Owner records a risk. |
| `reschedule MILESTONE DATE` | Owner sets an ISO date. |
| `decision ID JSON` | Pilot owner creates a question with owner and due fields. |
| `resolve ID TEXT` | Pilot owner resolves a decision. Any nonempty answer clears the gate. |
| `reopen ID REASON` | Owner reopens a resolved decision and invalidates affected results. |
| `decide ID REV OUTCOME REASON` | Managed owner uses approve, reject or defer at the current decision revision. |
| `change propose ID FILE` | Create a requirement change. Use amend with the same syntax to revise a pending proposal. |
| `change approve ID REV` | Owner approves the exact pending revision. Alternatives are reject and withdraw. |
| `claim WORKER` | Reserve the first compatible pilot task without launching a process. |
| `task ACTION ID [VALUE]` | Use the action table below. Managed transitions have additional gates. |

## Workers and recovery

| Syntax | Behavior |
|---|---|
| `dispatch TASK WORKER [NODE]` | Create a lease and detached worktree. Use the assigned node for remote tasks. |
| `run TASK WORKER [-- PROGRAM ARG...]` | Launch a named runtime or explicit executable under the lease. |
| `run-ready` | Execute a compatible queue using one selected runtime. |
| `coordinate plan` | Preflight all configured routes and preview the first batch. |
| `coordinate run` | Replan and dispatch a bounded set. Stop new claims after failure or L1 handoff. |
| `runtime list` | List adapters and capabilities. Installation is checked by doctor NAME. |
| `runtime gpu-inventory NODE` | Compare a remote NVIDIA inventory to the baseline without reserving a device. |
| `runtime inspect TASK` | Read attempt logs. Use history TASK for cycle events or diagnose TASK for recovery advice. |
| `checkpoint TASK LEASE NOTE [snapshot]` | Record progress. Request snapshot to capture a scoped patch. |
| `finish TASK LEASE [commit-scoped]` | Submit committed changes or let the coordinator commit scoped edits. Owner required at L1. |
| `recover TASK REASON` | Owner pauses a running lease after confirming the process stopped. |
| `handoff TASK LEASE NOTE [DIGEST]` | Owner queues a reviewed draft for a new attempt. A digest selects the saved paused snapshot. |
| `discard-handoff TASK LEASE` | Owner removes a pending handoff from a backlog task. |
| `apply-recovery FILE` | Owner applies an inspected dashboard request against the current state digest. |

## Planning assistance and portfolio

| Syntax | Behavior |
|---|---|
| `decompose BASELINE TASK` | Print a baseline proposal with one child per independent path. |
| `advise imports BASELINE` | Infer dependencies from explicitly scoped Python files under the selected import root. |
| `advise notes REQUIREMENT DIRECTORY QUERY` | Rank contract-compatible local guidance bundles by matching words. |
| `guidance REQUIREMENT REV FILE` | Owner saves a note or passes a single dash to remove it. |
| `guidance-export REQUIREMENT` | Owner emits one private JSON bundle. |
| `guidance-import REQUIREMENT REV FILE DIGEST` | Owner replaces a note after contract and payload checks. |
| `portfolio ROOT...` | Write portfolio.html and return a JSON overview. |
| `fleet plan FILE` | Calculate shared capacity, dependency holds and suggested tasks. |
| `fleet run FILE` | Dispatch one explicit portfolio allocation, subject to local limits. |
| `fleet status FILE` | Show project summaries and last launch journals. |
| `remote-worker [inventory]` | SSH worker entry point. Reads the protocol from stdin or returns GPU inventory. |

## Verification and GitHub

| Syntax | Behavior |
|---|---|
| `collect CHECKOUT PLAN OUTPUT` | Run trusted checks at a clean SHA and save a new manifest outside the tree. |
| `attest TASK MANIFEST` | CI verifies candidate evidence on projects without a GitHub gate. |
| `github-attest TASK MANIFEST PR` | CI also verifies matching workflows. Pass a PR number or auto. |
| `review TASK SHA` | Independent review actor accepts the verified SHA. High risk also needs owner approval. |
| `integrate FILE` | CI verifies the reviewed tree and integrated manifests at HEAD. |
| `github-issues FILE MILESTONE` | Convert exported issues to reviewable proposals. |
| `github-sync REPO MILESTONE` | Query open issues and produce proposals without mutation. |
| `github-pr REPO NUMBER` | Read a pull request. REPO means OWNER/REPO. |
| `github-runs REPO SHA` | Inspect runs for the full candidate commit. |
| `github-workflows REPO` | List workflow IDs, paths and status. |
| `protocol FILE` | Replay the optional transfer trace. |

## Operations and releases

| Syntax | Behavior |
|---|---|
| `enroll NAME ROLE FILE` | Owner creates ci, review, release or a [document reviewer](reviews.md) capability. |
| `rotate NAME NEW_FILE` | Owner replaces an enrolled key. Use a fresh external path. |
| `revoke NAME REASON` | Owner retires an actor name permanently. |
| `health` | Inspect coordinator faults and local release checks. |
| `metrics` | Emit Prometheus text. JSON returns the health report. |
| `performance` | Aggregate current-cycle outcomes, time and token coverage. |
| `scorecard FILE` | Compare matched engineering cohorts. |
| `release-check` | Recheck integrated revision, approvals and archived evidence locally. |
| `release TAG PLAN` | Release actor records one rollout authorization. |
| `deployment-export TAG` | Release actor emits the current controller request. |
| `deployment-result TAG FILE` | Release actor records a closure or rollback receipt. |
| `close TAG OBSERVATION` | Release actor closes a rollout without a deployment mapping. |
| `rollback TAG OBSERVATION` | Release actor records an external rollback and invalidates readiness. |
| `backup NEW_DIRECTORY` | Owner archives the verified current integration outside the project. |
| `restore-check DIRECTORY DIGEST` | Verify the archive in a temporary bare repository. |
| `qualify [DIRECTORY DIGEST [PILOT]]` | List evidence gaps and evaluate readiness for human review. |

## Task actions

| Syntax | Behavior |
|---|---|
| `task add ID JSON` | Pilot owner creates a task. Use revise to edit it within the same milestone. |
| `task revise ID JSON` | Pilot owner updates fields within the same milestone. |
| `task start ID [WORKER]` | Start a ready pilot task. Pause it using task pause ID. |
| `task pause ID` | Pause a running pilot task. |
| `task resume ID` | Resume a paused task to backlog. Managed projects require the owner. |
| `task submit ID REVISION` | Pilot worker submits a revision. |
| `task verify ID JSON` | Pilot records revision and checks mapping. |
| `task review ID NAME` | Pilot records an independent reviewer. |
| `task approve ID [SHA]` | Owner accepts a reviewed high-risk task. Managed projects require the exact SHA. |
| `task reject ID REASON` | Return work from verification or review. Managed projects require the owner. |
| `task invalidate ID REASON` | Invalidate results and dependent work. Managed projects require the owner. |
| `task cancel ID REASON` | Pilot owner cancels a task. |
| `task block ID REASON` | Set a hold. Use task unblock ID to remove it. Managed projects require the owner. |
| `task unblock ID` | Remove a manual hold. Managed projects require the owner. |
| `task priority ID PRIORITY` | Owner selects P0 through P3. |

## Engineering artifacts

| Command | Purpose |
|---|---|
| `artifact migrate preview` | Inspect migration needs. |
| `artifact migrate apply` | Owner initializes the registry once. |
| `artifact register FILE` | Owner registers a draft. |
| `artifact list` | List latest revisions. |
| `artifact show ID` | Read metadata. |
| `artifact revise ID FILE` | Owner appends a revision. |
| `artifact history ID` | List revisions. |
| `artifact diff ID REV1 REV2` | Compare Markdown snapshots. |
| `artifact validate` | Check snapshots, references and current sources. |
| `artifact export ID REV` | Print the exact document. |

## Human review handbook

| Command | Purpose |
|---|---|
| `artifact submit ID REV [NAMES...]` | Owner submits a draft. |
| `reviews pending` | List open reviews, optionally scoped by actor key. |
| `reviews show REVIEW` | Inspect comments and votes. |
| `reviews history ID` | Inspect artifact audit history. |
| `reviews comment REVIEW FILE` | Append a comment or reply. |
| `reviews resolve REVIEW COMMENT` | Resolve your comment. |
| `reviews approve REVIEW REV` | Approve one exact revision. |
| `reviews request-changes REVIEW FILE` | Close with required changes. |
| `reviews reject REVIEW REASON` | Reject this revision. |
| `reviews defer REVIEW REASON` | Record a deferral. |

## Local review console

| Command | Purpose |
|---|---|
| `serve [--port NUMBER]` | Start authenticated review on 127.0.0.1. |

## Requirements engineering

| Command | Purpose |
|---|---|
| `requirements list` | List classified documents. |
| `requirements tree` | Show parent links. |
| `requirements validate` | Require approved matching documents. |
| `requirements coverage` | Inspect document and task gaps. |
| `requirements impact ID` | Find descendants and affected tasks. |
| `requirements export-srs FILE` | Generate an approved SRS. |

## Architecture governance

| Command | Purpose |
|---|---|
| `architecture list` | Show models and ADRs. |
| `architecture diagram ID` | Generate a Mermaid diagram. |
| `architecture coverage` | Find gaps and invalid models. |
| `architecture validate` | Check approved models. |
| `architecture conformance` | Check models and Python imports. |

## Detailed design

| Command | Purpose |
|---|---|
| `design list` | Show current designs. |
| `design validate` | Require complete approved bindings. |
| `design coverage` | Report gaps and errors. |
| `design interfaces ID` | Read linked operations. |
| `design compatibility ID REV1 REV2` | Compare interface contracts. |
| `design propose-tasks ID` | Draft implementation scope. |
| `design bind TASK ID` | Owner binds a task to an approved LLD. |

## Traceability and impact

| Command | Purpose |
|---|---|
| `trace forward ID` | List downstream nodes. |
| `trace backward ID` | List upstream nodes. |
| `trace matrix` | Map requirements to outputs. |
| `trace gaps` | Inspect stale or orphaned records. |
| `trace export FILE` | Write graph edges. |
| `impact ID REV` | Preview the current revision. |
| `impact compare ID REV1 REV2` | Compare fields and current reachability. |

## Verification engineering

| Command | Purpose |
|---|---|
| `verification plan ID` | Inspect a requirement plan. |
| `verification cases` | List cases. |
| `verification record CASE REV SHA OUTCOME NOTE` | CI records passed, failed or skipped. |
| `verification coverage` | Count required checks. |
| `verification gaps` | Identify incomplete mappings. |
| `verification defects` | Show failures and retests. |
| `verification report` | Show readiness and history. |

## Lifecycle orchestration

| Command | Purpose |
|---|---|
| `lifecycle init PROFILE` | Owner freezes a built-in name or YAML profile. |
| `lifecycle status` | Show frozen profile and progress. |
| `lifecycle validate` | Verify structure and digest. |
| `lifecycle gates` | Recompute stage readiness. |
| `lifecycle readiness` | Inspect stages, blockers and snapshot identity. |
| `lifecycle readiness export FILE` | Create a read-only HTML report outside the project. |
| `lifecycle advance STAGE` | Owner records current stage proof. |
| `lifecycle except STAGE KIND REASON` | Owner records an optional exception. |
| `lifecycle history` | Inspect transition history. |

## Project independence

| Command | Purpose |
|---|---|
| `assessment [ARCHIVE DIGEST]` | Read lifecycle evidence for any managed project. |

## Isolated onboarding

| Command | Purpose |
|---|---|
| `project inspect REPO` | Inspect committed source |
| `project init-config REPO FILE` | Create draft |
| `project validate FILE` | Check inputs |
| `project preview FILE` | Review fingerprint |
| `project onboard FILE FINGERPRINT` | Install isolated copy |
| `project status` | Show installation |

## Qualification scenarios

| Command | Purpose |
|---|---|
| `scenario validate FILE` | Validate plans |
| `scenario preview FILE` | Inspect inputs |
| `scenario run FILE OUTPUT` | Start |
| `scenario status OUTPUT` | Read state |
| `scenario resume OUTPUT [ARCHIVE DIGEST]` | Continue |
| `scenario report OUTPUT` | Render reports |
| `scenario compare LEFT RIGHT` | Compare gaps |

## Project identity and scale

| Command | Purpose |
|---|---|
| `project identity` | Inspect identity and migration fingerprint |
| `project migrate FINGERPRINT` | Enable evidence binding as owner |
