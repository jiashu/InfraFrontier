# InfraFrontier development roadmap

Baseline [v5.0.0](https://github.com/jiashu/InfraFrontier/tree/v5.0.0) · [Milestones](https://github.com/jiashu/InfraFrontier/milestones) · [Qualification](doc/source/en/qualification.md)

Use the linked issue for scope, task IDs and current status. The sequence expresses dependencies. A milestone does not grant permission to publish or operate a deployment.

| Milestone | Scope | Priority | Acceptance evidence |
|---|---|---|---|
| [v5.0.1](https://github.com/jiashu/InfraFrontier/issues/1) | Development baseline | P0 | Clean baseline, reproducible setup, successful regression and bilingual Pages checks, private evidence preserved. |
| [v5.1](https://github.com/jiashu/InfraFrontier/issues/2) | Live agent evaluation | P0 | Reproduce scripted comparisons. Run authorized matched Native and DSH trials in isolation with complete usage, cost limits and independent output review. |
| [v5.2](https://github.com/jiashu/InfraFrontier/issues/3) | GitHub and independent CI | P0 | Rehearse a real PR. Reject stale or failed evidence. Verify independent workflows and full upstream build coverage. |
| [v5.3](https://github.com/jiashu/InfraFrontier/issues/4) | Distributed execution | P0 | Exercise two worker environments, reject conflicting allocations and stale results, verify real device and benchmark records separately from simulation. |
| [v5.4](https://github.com/jiashu/InfraFrontier/issues/5) | Engineering governance | P1 | Trace mandatory requirements through design, implementation and verification. Demonstrate invalidation and blocked advancement after relevant changes. |
| [v5.5](https://github.com/jiashu/InfraFrontier/issues/6) | Team and portfolio coordination | P1 | Run concurrent projects, enforce visibility and resource limits, and distinguish human from agent actions. |
| [v5.6](https://github.com/jiashu/InfraFrontier/issues/7) | Operational readiness | P0 | Rehearse authorized staging, verify a closed revision-bound receipt, roll back and restore from a fresh archive. |
| [v5.7](https://github.com/jiashu/InfraFrontier/issues/8) | Measured engineering pilots | P0 | Measure comparable cohorts. Report misses and follow-up work. Qualification requires 30% less human time per acceptance, 20% higher throughput, complete coverage and clean incident gates. |
| [v6.0](https://github.com/jiashu/InfraFrontier/issues/9) | Production qualification | P0 | One target integration must meet all ten conditions with current evidence. Keep qualification open if any condition fails. A passing report still needs a human decision. |

## Decision register

| Decision | Rationale | Revisit when |
|---|---|---|
| D01 · Develop from a clean clone of upstream main. | A release must be reproducible without private coordinator data or historical scripts. | A new canonical upstream is adopted. |
| D02 · Keep provider, project and hardware configuration external. | Generic tests must work without paid access or optional case studies. | A capability becomes mandatory across supported projects. |
| D03 · Separate platform acceptance from operational qualification. | Independent workflows, live trials and staging receipts are scoped to a target project. | A reviewed change revises qualification policy. |
| D04 · Record human decisions per revision. | Earlier approvals cannot authorize later changes. | The review model changes. |

## Release procedure

1. Establish scope, acceptance criteria, owners and applicable lifecycle gates in the tracking issue. Review design and risks before feature work.
2. Collect regression results, inspect skipped cases and run the required optional checks separately. Update the English and Chinese guides. Run `python3 dev.py check` from the committed checkout.
3. Record human review of the candidate and its evidence. After release authorization, push one release commit to main. Verify hosted CI, Pages revision and both guides before tagging.
4. Archive the exact commit, test results and decisions privately. Resolve outstanding issues before closing the milestone. Recheck qualification against one current integration before any production decision.
