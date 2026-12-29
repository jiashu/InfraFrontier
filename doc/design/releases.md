# Release guide for v3.5 through v4.0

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
