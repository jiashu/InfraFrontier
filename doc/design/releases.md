# Release guide for v3.5 through v4.0

## v3.5 Portfolio planning

Copy [the portfolio example](../../examples/portfolio.yaml) to a private location. Project directories resolve relative to that file. Run `./infrafrontier --json fleet plan FILE` to see current-cycle runtime outcomes, active workers, unmet dependencies and the proposed allocation. Shared capacity applies to named resources. Project capacities, local write conflicts, priorities and deadlines remain in force. Running leases consume resources until explicitly recovered. This plan is advisory for direct project commands. Use one trusted coordinator and avoid registering the same physical device on multiple projects.
