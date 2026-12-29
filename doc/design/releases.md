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
