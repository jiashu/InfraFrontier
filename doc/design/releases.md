# Release guide for v3.5 through v4.0

## v3.5 Portfolio planning

Copy [the portfolio example](../../examples/portfolio.yaml) to a private location. Project directories resolve relative to that file. Run `./infrafrontier --json fleet plan FILE` to see current-cycle runtime outcomes, active workers, unmet dependencies and the proposed allocation. Shared capacity applies to named resources. Project capacities, local write conflicts, priorities and deadlines remain in force. Running leases consume resources until explicitly recovered. This plan is advisory for direct project commands. Use one trusted coordinator and avoid registering the same physical device on multiple projects.

## v3.6 Planning advice

Run `./infrafrontier --root PROJECT advise imports BASELINE` for a proposed YAML baseline with dependencies inferred from static imports among existing, explicitly scoped Python files. Use the Python import root. Review conditional imports, package aliases, generated code and dynamic loading manually. No target code executes.

Use `advise notes REQUIREMENT DIRECTORY QUERY` to rank local JSON guidance bundles by matching words after checking payload digests and contract compatibility. Review the file before using guidance-import. No notes are applied automatically.

A top-level `usd_per_million_tokens` mapping in runtimes.yaml supplies blended prices by adapter. Adaptive selection uses estimated cost per historical acceptance only for equal leading acceptance rates with sufficient outcomes and complete token coverage. Prices are estimates. Fixed routes remain unchanged.
