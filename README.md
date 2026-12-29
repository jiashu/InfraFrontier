# InfraFrontier

InfraFrontier plans AI infrastructure work, runs scoped tasks in Git worktrees and connects acceptance decisions to test evidence.

**v4.0** · [Release guide and qualification checklist](doc/design/releases.md) · [Portfolio example](examples/portfolio.yaml)

Run `./infrafrontier --root PROJECT qualify` to identify outstanding evidence. Production qualification remains pending.

## Documentation

[Offline documentation · 文档中心](doc/index.html) · [Document directory](doc/README.md)

| English | 简体中文 |
|---|---|
| [Introduction](doc/user/en/introduction.html) | [产品介绍](doc/user/zh-CN/introduction.html) |
| [Quick start](doc/user/en/quick-start.html) | [快速入门](doc/user/zh-CN/quick-start.html) |
| [User manual](doc/user/en/user-manual.html) | [用户手册](doc/user/zh-CN/user-manual.html) |
| [Managed workflow](doc/user/en/managed-workflow.html) | [托管工程流程](doc/user/zh-CN/managed-workflow.html) |
| [Troubleshooting](doc/user/en/troubleshooting.html) | [故障排查](doc/user/zh-CN/troubleshooting.html) |

**Design and implementation** · [Engineering index](doc/design/README.md) · [Bilingual design guide](doc/design/InfraFrontier.html) · [Implementation status](doc/design/implementation-status.md) · [Operations](doc/design/operations.md)

Open the [interactive dependency graph](examples/transfer/reports/index.html#dependencies) for a simulated project. For managed projects, run `./infrafrontier --root PROJECT dashboard` and open the printed file to compare runtimes, inspect local release readiness and prepare owner-reviewed recovery requests.

For v3.3, see [task decomposition, guidance transfer and adaptive runtime selection](doc/design/improvement.md).

For v3.2, see [coordinating named workers](doc/design/execution.md), [runtime settings](examples/runtimes.yaml) and the [managed workflow](doc/user/en/managed-workflow.html).

For v3.1 adoption, see [full checkout rehearsals](doc/design/operations.md), [matched runtime comparisons](doc/design/runtimes.md) and [GPU inventory checks](doc/design/remote.md).

## Start with your project

Use `init` for a blank planner. For managed engineering, follow the [setup instructions](doc/user/en/managed-workflow.html#start-a-managed-project) and use `bootstrap generic` or a subsystem profile. Define the task graph, resources, check environments and repository policy for your project. See [project configuration](doc/design/architecture.md).

## Agent runtimes

Use [named runtimes](doc/design/runtimes.md) to run native, DeepSeek Harness or Codex workers. Copy the [disabled example](examples/runtimes.yaml) to the managed project's `.project/runtimes.yaml` and enable the desired adapters. Existing explicit workers require no configuration.

## Remote execution and CI

[SSH workers](doc/design/remote.md) reserve node slots and individual accelerators. [GitHub integration](doc/design/github.md) imports issue proposals and checks required workflow runs before CI attestation. Both features are opt-in.

## Domain verification

[Domain checks](doc/design/domain-checks.md) validate compiler graphs, numerical outputs, traces, timings and device identity. Reproduce the local alignment pilot with `python3 -m evaluations.pypto_shapes /path/to/pypto`.

## Optional examples

[Inspect the simulated Kanban](examples/transfer/reports/index.html#kanban) or run a local engineering cycle. Use Python 3.10+, Git and a virtual environment on macOS or Linux. Choose a new output directory.

```sh
python3 -m pip install -r requirements.txt
python3 examples/reference/demo.py /tmp/infrafrontier-example
```

The example prints a dashboard path. It runs real local checks and simulates the reviewer and release roles. It never deploys.

## Contribute

Run `make test` to verify the harness. See [maintaining the documents](doc/README.md) for the source files and rebuild command.
