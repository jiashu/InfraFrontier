# InfraFrontier

InfraFrontier plans AI infrastructure work, runs scoped tasks in Git worktrees and connects acceptance decisions to test evidence.

**v5.0.1** · [Release guide and qualification checklist](doc/design/releases.md) · [Portfolio example](examples/portfolio.yaml)

Use [Lifecycle readiness](doc/source/en/lifecycle.md) · [生命周期就绪度](doc/source/zh-CN/lifecycle.md) to find the next review, inspect blockers and export a read-only snapshot. See the [change log](CHANGELOG.md).

Run `./infrafrontier --root PROJECT qualify` to identify outstanding evidence. Production qualification remains pending.

## Documentation

[Online documentation · 在线文档](https://jiashu.github.io/InfraFrontier/) · [Offline documentation · 文档中心](doc/index.html) · [Document directory](doc/README.md)

Read the Markdown guides on GitHub or open `doc/index.html` locally to search both languages offline.

| English | 简体中文 |
|---|---|
| [Introduction](doc/source/en/introduction.md) | [产品介绍](doc/source/zh-CN/introduction.md) |
| [Quick start](doc/source/en/quick-start.md) | [快速入门](doc/source/zh-CN/quick-start.md) |
| [System architecture and status](doc/source/en/architecture.md) | [系统架构与开发状态](doc/source/zh-CN/architecture.md) |
| [User manual](doc/source/en/user-manual.md) | [用户手册](doc/source/zh-CN/user-manual.md) |
| [Managed workflow](doc/source/en/managed-workflow.md) | [托管工程流程](doc/source/zh-CN/managed-workflow.md) |
| [Practical tutorials](doc/source/en/tutorials.md) | [实战教程](doc/source/zh-CN/tutorials.md) |
| [CLI reference](doc/source/en/cli.md) | [命令行参考](doc/source/zh-CN/cli.md) |
| [Configuration reference](doc/source/en/configuration.md) | [配置参考](doc/source/zh-CN/configuration.md) |
| [Fleet and operations handbook](doc/source/en/operations.md) | [项目组合与运维手册](doc/source/zh-CN/operations.md) |
| [Release qualification](doc/source/en/qualification.md) | [发布资格检查](doc/source/zh-CN/qualification.md) |
| [Contributor guide](doc/source/en/development.md) | [开发者指南](doc/source/zh-CN/development.md) |
| [Engineering artifacts](doc/source/en/artifacts.md) | [工程制品管理](doc/source/zh-CN/artifacts.md) |
| [Human review handbook](doc/source/en/reviews.md) | [人工评审手册](doc/source/zh-CN/reviews.md) |
| [Local review console](doc/source/en/console.md) | [本机评审控制台](doc/source/zh-CN/console.md) |
| [Requirements engineering](doc/source/en/requirements.md) | [需求工程](doc/source/zh-CN/requirements.md) |
| [Architecture governance](doc/source/en/architecture-review.md) | [架构治理](doc/source/zh-CN/architecture-review.md) |
| [Detailed design](doc/source/en/design.md) | [详细设计](doc/source/zh-CN/design.md) |
| [Traceability and impact](doc/source/en/traceability.md) | [追踪与影响分析](doc/source/zh-CN/traceability.md) |
| [Verification engineering](doc/source/en/verification.md) | [验证工程](doc/source/zh-CN/verification.md) |
| [Lifecycle orchestration](doc/source/en/lifecycle.md) | [生命周期编排](doc/source/zh-CN/lifecycle.md) |
| [Project independence](doc/source/en/independence.md) | [项目独立性](doc/source/zh-CN/independence.md) |
| [Isolated onboarding](doc/source/en/onboarding.md) | [隔离接入](doc/source/zh-CN/onboarding.md) |
| [Qualification scenarios](doc/source/en/scenarios.md) | [鉴定场景](doc/source/zh-CN/scenarios.md) |
| [Project identity and scale](doc/source/en/isolation.md) | [项目标识与规模](doc/source/zh-CN/isolation.md) |
| [Troubleshooting](doc/source/en/troubleshooting.md) | [故障排查](doc/source/zh-CN/troubleshooting.md) |

**Design and implementation** · [Engineering index](doc/design/README.md) · [Historical design study 1.8](doc/design/InfraFrontier.html) · [Implementation status](doc/design/implementation-status.md) · [Operations](doc/design/operations.md)

Open the [interactive dependency graph](examples/transfer/reports/index.html#dependencies) for a simulated project. For managed projects, run `./infrafrontier --root PROJECT dashboard` and open the printed file to compare runtimes, inspect local release readiness and prepare owner-reviewed recovery requests.

The [v5.0.0 release](https://github.com/jiashu/InfraFrontier/tree/v5.0.0) completed a human-reviewed seven-stage cycle and passed 142 local regression cases including reruns. [Hosted CI and Pages](https://github.com/jiashu/InfraFrontier/actions/runs/52746229205) passed. The [implementation matrix](doc/design/implementation-status.md) describes platform limits and the [qualification guide](doc/source/en/qualification.md) explains the seven outstanding production checks for the self-management project.

## Start with your project

Run `python3 examples/generic/demo.py NEW_DIRECTORY` for a two-task example with simulated roles. The compiler and runtime case studies are optional. See [project independence](doc/source/en/independence.md) for the platform release criteria.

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

[Development roadmap](ROADMAP.md) · [Milestones](https://github.com/jiashu/InfraFrontier/milestones)

From a fresh checkout, run `python3 dev.py bootstrap` and then `.venv/bin/python dev.py test`. Run `.venv/bin/python dev.py doctor` to check the environment separately.

Install Node.js 18 or newer for the console rendering tests before running `make test`. See the [contributor guide](doc/source/en/development.md) for optional test dependencies. See [maintaining the documents](doc/README.md) for the source files and rebuild command.
