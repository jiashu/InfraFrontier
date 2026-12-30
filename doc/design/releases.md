# Release history through v5.0.1

## v5.0.1 · Development baseline

Use `python3 dev.py bootstrap` for a dedicated environment, `doctor` for prerequisites and `check` for version consistency, bilingual guide validation and a temporary Pages build. The [roadmap](../../ROADMAP.md) links each milestone to its acceptance criteria. No project state migration is required. Production qualification remains separate.

## v5.0.0 · Lifecycle readiness

The CLI, authenticated console, API and offline report share a revision-bound view of stage gates, reviewer actions, affected artifacts and integration status. See [Lifecycle orchestration](../source/en/lifecycle.md).

The platform milestone combines generic project tests with one human-reviewed InfraFrontier cycle. The cycle closed with all seven stages complete, 14 approved current artifacts, 20 review records and 11 passing evidence checks. A restore drill verified 27 objects. The local exercise did not deploy software. Production qualification remains separate.

[v5.0.0](https://github.com/jiashu/InfraFrontier/tree/v5.0.0) (`6ca003b`) passed all 142 local regression cases across the main run and targeted reruns. The main run passed 138 cases. Two DSH cases passed with the SDK installed and two browser cases passed in Chrome. [GitHub Actions](https://github.com/jiashu/InfraFrontier/actions/runs/52746229205) passed the core suite without optional case studies, Python 3.10 portability checks, Native and DSH integration, and the documentation build and deployment.

See the [implementation matrix](implementation-status.md) for current limits.

## v4.9.4 · Project identity and scale

Bind new managed copies to project identity and measure concurrent coordinator reads. See [Project identity and scale](../source/en/isolation.md).

## v4.9.3 · Qualification scenarios

Run declarative scenarios against pinned plans and distinguish simulated checks from release sign-off. See [Qualification scenarios](../source/en/scenarios.md).

## v4.9.2 · Isolated onboarding

Review a pinned preview before creating an isolated local copy. See [Isolated onboarding](../source/en/onboarding.md).

## v4.9.1 · Project independence

Core validation runs without optional case studies. The platform release requires human-reviewed self-management and generic tests. See [Project independence](../source/en/independence.md).

## v4.9 · Lifecycle orchestration

Seven opt-in profiles gate dispatch, integration and release on reviewed evidence. The coordinator preserves the original workflow for projects that have not enrolled. See [Lifecycle orchestration](../source/en/lifecycle.md).

## v4.8 · Verification engineering

Formal verification links independently reviewed test cases to attested candidate runs. Integration requires current passing coverage when formal tests are registered. See [Verification engineering](../source/en/verification.md).

## v4.7 · Traceability and impact

Trace declared relationships, compare revisions and invalidate dependent approvals. Resolve outstanding artifact holds before integration. See [Traceability and impact](../source/en/traceability.md).

## v4.6 · Detailed design

Review HLD, interface and LLD revisions and bind approved design inputs to managed tasks. Existing tasks can opt in individually. See [Detailed design](../source/en/design.md).

## v4.5 · Architecture governance

Validate approved components and ADRs, inspect architecture coverage and generate diagrams. The original architecture command still checks imports independently. See [Architecture governance](../source/en/architecture-review.md).

## v4.4 · Requirements engineering

Version requirements on a separate Git branch, review their structured fields and export an approved specification. Registered execution requirements require matching review before change approval. See [Requirements engineering](../source/en/requirements.md).

## v4.3 · Local review console

An optional local browser console supports authenticated approval and review history. Existing offline reports remain read-only. See [Local review console](../source/en/console.md).

## v4.2 · Human review handbook

Independent reviewers can discuss exact snapshots, request changes and approve a revision together. Existing registry records need no migration. See [Human review handbook](../source/en/reviews.md).

## v4.1 · Engineering artifacts

Register versioned Markdown documents, compare historical snapshots and include them in recovery archives. Existing projects use explicit migration. See [Engineering artifacts](../source/en/artifacts.md).

## v3.5 Portfolio planning

Copy [the portfolio example](../../examples/portfolio.yaml) to a private location. Project directories resolve relative to that file. Run `./infrafrontier --json fleet plan FILE` to see current-cycle runtime outcomes, active workers, unmet dependencies and the proposed allocation. Shared capacity applies to named resources. Project capacities, local write conflicts, priorities and deadlines remain in force. Running leases consume resources until explicitly recovered. This plan is advisory for direct project commands. Use one trusted coordinator and avoid registering the same physical device on multiple projects.

## v3.6 Planning advice

Run `./infrafrontier --root PROJECT advise imports BASELINE` for a proposed YAML baseline with dependencies inferred from static imports among existing, explicitly scoped Python files. Use the Python import root. Review conditional imports, package aliases, generated code and dynamic loading manually. No target code executes.

Use `advise notes REQUIREMENT DIRECTORY QUERY` to rank local JSON guidance bundles by matching words after checking payload digests and contract compatibility. Review the file before using guidance-import. No notes are applied automatically.

A top-level `usd_per_million_tokens` mapping in runtimes.yaml supplies blended prices by adapter. Adaptive selection uses estimated cost per historical acceptance only for equal leading acceptance rates with sufficient outcomes and complete token coverage. Prices are estimates. Fixed routes remain unchanged.

## v3.7 Distributed dispatch

Set routes in the portfolio to an explicit list of project/task IDs and configure each local execution.routes mapping. Use fleet plan, then `fleet run FILE` for a single bounded allocation. Local limits may reduce the proposed batch. SSH tasks use the existing node reservations and remote worker protocol. Run runtime gpu-inventory for each NVIDIA node before dispatch. Assign each host to only one project.

Fleet operations take exclusive per-project fleet locks in path order. Use one portfolio for each shared pool. Direct project operations and external edits are outside this lock. Freeze upstream decisions during a batch. Cross-project prerequisites are scheduling constraints and do not transfer source files or invalidate prior evidence.

The persisted project backlogs and leases are the durable queue. `fleet status FILE` adds the last launch journal for each project. After an interruption inspect dispatching entries and reconcile side effects before another launch. Running leases consume capacity until recovery. No background daemon or automatic replay is installed.

## v3.8 CI discovery and deployment receipts

Use auto as the PR number in github-attest for automatic discovery. Only one open, same-repository, non-draft PR may match the candidate commit and target branch. The existing CI role, check manifest and latest exact workflow gates still apply.

For an external controller, add a deployment mapping with environment and artifact (sha256 followed by a colon and 64 lowercase hex digits) to a rollout plan. The release role runs deployment-export TAG after authorization and passes its JSON to a trusted deployment system. Verify the artifact's build provenance independently. The controller must authenticate requests, deduplicate request_id and confirm current authorization before acting. No cloud action is executed here.

The release role records deployment-result TAG FILE using a mapping with request_id, run_id, observation and status (closed or rolled_back). Closure rechecks the integration and archives. A rollback invalidates readiness and can still be recorded when checks are broken. These are operator assertions. The receipt digest alone does not authenticate an external service.

## v3.9 Identity maintenance and recovery drills

The owner can rotate an active actor's capability with rotate NAME NEW_KEY_FILE or retire an actor with revoke NAME REASON. Enroll a replacement first when continuity matters. Retired names cannot be reused. Historical approvals retain their original actor names. Securely retire obsolete files separately. Protect the owner key and account through external identity controls.

After integration and outside an active rollout, use backup NEW_DIRECTORY with the owner key. Retain the returned manifest_sha256 independently on trusted storage. Run restore-check DIRECTORY DIGEST to rebuild a temporary bare repository, validate Git objects, and repeat the integrated tree and evidence checks. Never use untrusted backup files. Treat the archive as sensitive because it contains project state, Git history and current evidence. Backups are local and unencrypted. Preserve credentials, other branches, work in progress, worker logs and prior cycles' evidence separately. This drill does not overwrite the original project or bring a service online.

## v4.0 Production qualification

This release provides the qualification workflow. Operational sign-off remains external. Run `./infrafrontier --root PROJECT qualify` for a JSON gap report. Exit 2 indicates missing evidence, 1 indicates an invalid command or input, and 0 indicates readiness for human review. No command in this workflow deploys code.

### Collect evidence

1. Establish a managed baseline with the project's GitHub workflow policy, an upstream-build check, and hardware and benchmark checks with approved validators. Require the target project's independent CI to run the full build. A check name cannot establish build coverage on its own.
2. Record attestations and reviews, integrate the accepted revision, authorize a staging deployment and import the controller's closed staging receipt. Protect operator keys and authenticate controller traffic externally.
3. In an isolated environment collect a matched live native and DSH comparison on the same model. Keep the raw trial records and summary. The check requires non-scripted paired runs, at least one acceptance per adapter and complete usage coverage. Pilot review remains simulated. Review live outputs independently.
4. Measure a baseline and a candidate on the same hardware and workload using the scorecard format. Set the top-level revision to the integrated Git commit, measured to true, candidate to the candidate cohort name, and live_comparison to the comparison summary mapping. Each cohort needs positive engineering_days, human_minutes, accepted and attempts values, plus coverage and incident counts. The candidate counts must match this project's current cycle. Measure real time and outcomes. Do not reuse the invented sample data. The existing targets require 30% less human time per acceptance and 20% higher throughput with complete recorded coverage and clean incident gates.
5. After all state changes, create a private backup and store the digest separately. Run `make qualify ROOT=PROJECT ARCHIVE=DIRECTORY MANIFEST_SHA256=DIGEST PILOT=MEASURED_FILE`. The drill must reproduce the current revision and state file. A later state change requires a fresh backup.

The report checks local evidence and declared measurements. It cannot independently confirm physical hardware execution, provider identity, staging behavior or operator assertions. It never grants release authority. Inspect build provenance, protected CI logs, provider records, deployment authentication, runner isolation and disaster recovery before any production decision.

### Current validation limits

The human-reviewed self-management cycle used revision `d28de2a2`. With its matching archive, `qualify` confirmed health, integration and recovery. Seven gates remain open for that cycle. Independent workflow evidence, hardware checks, benchmarks, a full upstream build, a live runtime comparison, measured pilot results and a closed staging receipt are still required. Evaluate each target project against its own integration and evidence. The optional CPU case studies cover limited contracts. No production environment has been certified.
