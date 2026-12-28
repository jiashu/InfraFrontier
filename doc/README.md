# InfraFrontier documentation

Open [the offline document index](index.html) from the local checkout. On GitHub, use the Markdown [design index](design/README.md) to navigate the engineering documents.

| User document | English | 简体中文 |
|---|---|---|
| Introduction | [Introduction](user/en/introduction.html) | [产品介绍](user/zh-CN/introduction.html) |
| Getting started | [Quick start](user/en/quick-start.html) | [快速入门](user/zh-CN/quick-start.html) |
| Planning | [User manual](user/en/user-manual.html) | [用户手册](user/zh-CN/user-manual.html) |
| Engineering | [Managed workflow](user/en/managed-workflow.html) | [托管工程流程](user/zh-CN/managed-workflow.html) |
| Support | [Troubleshooting](user/en/troubleshooting.html) | [故障排查](user/zh-CN/troubleshooting.html) |

## Editing

- Edit paired Markdown sources in `source/en/` and `source/zh-CN/`. Keep headings in the same order and command blocks identical. Relative links use the published page location. English headings define stable anchors for both languages.
- Maintain the Markdown design notes and [status matrix](design/implementation-status.md) in `design/`. Edit both translations directly in [the interactive design guide](design/InfraFrontier.html).
- Keep the old HTML entry points as redirects for bookmarks. The root index links to both document families.

From the repository root, install the documentation dependency in a virtual environment, regenerate and check the pages. Reading them requires no Python installation.

```sh
python3 -m pip install mistune==3.2.0
python3 doc/build.py
python3 doc/build.py --check
```
