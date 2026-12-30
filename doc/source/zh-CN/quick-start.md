# 快速入门

## 选择工作流程

请在 InfraFrontier 仓库根目录下运行命令。每次演练都使用新目录。以下命令适用于 macOS 或 Linux 上的 POSIX 兼容终端。

| 目标 | 入口 | 预期结果 |
|---|---|---|
| 直接查看看板 | [示例看板](../../../examples/transfer/reports/index.html#kanban) | 离线快照，已有三项任务通过验收 |
| 接入现有仓库 | [预览并隔离接入](onboarding.md) | 核对固定版本和配置后创建受管副本 |
| 查看待审材料 | [生命周期就绪度](lifecycle.md) | 已启用项目的阻塞项、角色和材料修订 |
| 体验项目规划 | [规划试点](quick-start.md#运行规划试点) | 11 项任务，T01 就绪 |
| 运行完整的本地示例 | [工程示例](quick-start.md#运行完整的本地工程示例) | Git 变更、证据归档和模拟发布 |
| 管理实际 Git 项目 | [托管项目初始化](managed-workflow.md#初始化托管项目) | 已审定的基线、限定范围的工作树和角色密钥 |

## 安装并检查命令行工具

请准备 Python 3.10 或更高版本和 Git。在每个仓库副本中执行一次以下命令。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
./infrafrontier --help
```

通过 `--root PATH` 指定协调目录。省略时使用当前目录。将私密密钥保存在共享工作区之外。有关本地控制的适用范围，请阅读[信任边界](managed-workflow.md#信任边界)。

## 运行规划试点

在装有 PyYAML 的环境中，从仓库根目录运行以下命令。请确保 `pilot` 目录尚未使用。

```sh
./infrafrontier --root pilot init --demo
./infrafrontier --root pilot plan
./infrafrontier --root pilot next
./infrafrontier --root pilot claim worker-1
./infrafrontier --root pilot status
./infrafrontier --root pilot report weekly
./infrafrontier --root pilot dashboard
```

在浏览器中打开命令输出的看板路径。更新数据后刷新页面。示例从 T01 开始，便于逐步演练。真实项目请使用其他目录。

## 运行完整的本地工程示例

选择一个尚不存在的输出目录。

```sh
python3 examples/reference/demo.py /tmp/infrafrontier-example
```

示例会新建 Git 仓库，安装运行时配置，批准从 FR-01@1 到 FR-01@2 的变更，启动执行程序，运行两项字节复制测试，复验集成版本并记录发布结束。看板位于输出目录下的 `project/.project/reports/index.html`。可查看[基线](../../../examples/reference/baseline.yaml)、[变更提案](../../../examples/reference/change.yaml)和[演练脚本](../../../examples/reference/demo.py)。单个进程模拟所有角色，全程无需外部服务。

## 演示之后

用 `./infrafrontier --version` 核对程序版本。跟随[实践教程](tutorials.md)创建并验证归档、解读七项缺失条件并提出任务拆分建议。真实项目在导入基线前先检查[配置](configuration.md)。
