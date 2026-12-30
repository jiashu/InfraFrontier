# InfraFrontier v5.0.1 documentation

Open [the offline portal](index.html) from a local checkout. Search both languages or filter by language. All search terms must occur in the same section. Results link directly to that section. JavaScript runs locally without a network connection. The page list works with scripts disabled.

在本地检出目录打开[文档中心](index.html)，可按语言筛选。多个关键词须同时出现在同一章节。搜索在本地运行，关闭脚本仍可浏览目录。

[Release evidence and limits](design/implementation-status.md) · [Lifecycle readiness](source/en/lifecycle.md) · [生命周期就绪度](source/zh-CN/lifecycle.md) · [生产资格检查](source/zh-CN/qualification.md)

## Guides on GitHub

| English | 简体中文 |
|---|---|
| [Introduction](source/en/introduction.md) | [产品介绍](source/zh-CN/introduction.md) |
| [Quick start](source/en/quick-start.md) | [快速入门](source/zh-CN/quick-start.md) |
| [System architecture and status](source/en/architecture.md) | [系统架构与开发状态](source/zh-CN/architecture.md) |
| [User manual](source/en/user-manual.md) | [用户手册](source/zh-CN/user-manual.md) |
| [Managed workflow](source/en/managed-workflow.md) | [托管工程流程](source/zh-CN/managed-workflow.md) |
| [Practical tutorials](source/en/tutorials.md) | [实战教程](source/zh-CN/tutorials.md) |
| [CLI reference](source/en/cli.md) | [命令行参考](source/zh-CN/cli.md) |
| [Configuration reference](source/en/configuration.md) | [配置参考](source/zh-CN/configuration.md) |
| [Fleet and operations handbook](source/en/operations.md) | [项目组合与运维手册](source/zh-CN/operations.md) |
| [Release qualification](source/en/qualification.md) | [发布资格检查](source/zh-CN/qualification.md) |
| [Contributor guide](source/en/development.md) | [开发者指南](source/zh-CN/development.md) |
| [Engineering artifacts](source/en/artifacts.md) | [工程制品管理](source/zh-CN/artifacts.md) |
| [Human review handbook](source/en/reviews.md) | [人工评审手册](source/zh-CN/reviews.md) |
| [Local review console](source/en/console.md) | [本机评审控制台](source/zh-CN/console.md) |
| [Requirements engineering](source/en/requirements.md) | [需求工程](source/zh-CN/requirements.md) |
| [Architecture governance](source/en/architecture-review.md) | [架构治理](source/zh-CN/architecture-review.md) |
| [Detailed design](source/en/design.md) | [详细设计](source/zh-CN/design.md) |
| [Traceability and impact](source/en/traceability.md) | [追踪与影响分析](source/zh-CN/traceability.md) |
| [Verification engineering](source/en/verification.md) | [验证工程](source/zh-CN/verification.md) |
| [Lifecycle orchestration](source/en/lifecycle.md) | [生命周期编排](source/zh-CN/lifecycle.md) |
| [Project independence](source/en/independence.md) | [项目独立性](source/zh-CN/independence.md) |
| [Isolated onboarding](source/en/onboarding.md) | [隔离接入](source/zh-CN/onboarding.md) |
| [Qualification scenarios](source/en/scenarios.md) | [鉴定场景](source/zh-CN/scenarios.md) |
| [Project identity and scale](source/en/isolation.md) | [项目标识与规模](source/zh-CN/isolation.md) |
| [Troubleshooting](source/en/troubleshooting.md) | [故障排查](source/zh-CN/troubleshooting.md) |

## Engineering references

Start with the [implementation matrix](design/implementation-status.md) for evidence and limits, the [release sequence](design/releases.md) for changes since v3.4 and the [design index](design/README.md) for source and test links. The [historical design study](design/InfraFrontier.html) includes proposed integrations. Its document version is 1.8.

## Editing and verification

1. Edit both Markdown translations in `source/en` and `source/zh-CN`. Keep sections in matching order and fenced examples identical. Use sibling Markdown links with local heading fragments. English second-level headings define stable offline IDs. Preserve those IDs for bookmarks.
2. Register new pairs in `NAMES` in [build.py](build.py) and both README tables. Keep CLI table signatures identical across languages. Review linked design notes and refresh the status record when implementation changes.
3. From the repository root in a Python 3.10+ virtual environment, run the following commands.

```sh
python3 -m pip install -r requirements.txt mistune==3.2.0
python3 doc/build.py
python3 doc/build.py --check
```

Commit the generated portal, user pages and redirects with their sources. The [validation workflow](../.github/workflows/validate.yml) runs the check. It compares generated output, bilingual examples and CLI signatures, parses YAML and shell examples, checks command names against the executable and validates local document links. It cannot verify remote sites or the meaning of translations.

For a manual smoke test, open the portal from disk, search for `deployment-result`, filter to Chinese, open a result and switch languages. Verify that the corresponding section remains selected. Follow the first two exercises in [Practical tutorials](source/en/tutorials.md) using a fresh temporary directory.

## Publish to GitHub Pages

The [online portal](https://jiashu.github.io/InfraFrontier/) serves the same guides and search as the offline edition. [Publish documentation](https://github.com/jiashu/InfraFrontier/actions/workflows/pages.yml) runs on pushes to main and accepts manual dispatch from main. The repository administrator selects **GitHub Actions** under [Settings → Pages → Build and deployment](https://github.com/jiashu/InfraFrontier/settings/pages) once.

To preview the artifact from a clean checkout at the intended commit, run these commands after installing the dependencies above.

```sh
python3 doc/build.py --check
SITE="$(mktemp -d)/site"
python3 doc/publish.py "$SITE"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$SITE"
```

Open [the local preview](http://127.0.0.1:8000/). The publisher requires a new directory. It stages the guides, historical design study, redirects, search assets and simulated dashboard. Markdown and source references open on GitHub at the deployed commit. Keep real project reports and private material out of the tracked example directory.

The publishing workflow requires both validation jobs to pass before deployment. The build checks local links, search targets and repository paths before uploading. The deployment job compares the public [revision marker](https://jiashu.github.io/InfraFrontier/revision.txt) with the workflow commit and requests the portal and both introductions. If deployment fails, inspect the workflow run, Pages source and environment protection rules. After correcting settings, rerun the workflow on main. To roll back a documentation regression, revert the affected changes through review and publish the corrected main revision.

在线文档随 main 分支推送自动发布。首次启用时，管理员在仓库的 Pages 设置中选择 GitHub Actions。可在工作流页面查看构建、部署与线上验证结果。线上版本标识应与发布提交一致。
