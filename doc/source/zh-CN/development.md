# 开发者指南

## 初始化开发环境

从干净的 Git 检出目录运行，预先安装 Python 3.10 或更高版本、Git 和 Node.js 18 或更高版本。初始化命令在项目根目录创建或复用专用的 .venv，并安装固定版本的直接开发依赖。不要在该目录保存项目数据。

```sh
python3 dev.py bootstrap
.venv/bin/python dev.py doctor
.venv/bin/python dev.py check
.venv/bin/python dev.py test
```

检查命令会验证版本、双语示例、链接和临时 Pages 站点。测试命令还会运行回归套件。安装可选 SDK 后复测 DSH，设置 IF_BROWSER 指向 Chrome 可执行文件后用 `.venv/bin/python dev.py browser` 单独执行浏览器测试。核查所有跳过项。工具不会推送、签署或部署。

## 代码导航

从命令分发开始，结合[系统架构](architecture.md)与[托管流程](managed-workflow.md)追踪一个任务。项目状态由协调器修改，运行时输出须经验证。

| 领域 | 入口 | 回归测试 |
|---|---|---|
| 状态与调度 | [模型](../../../pm/model.py) | [规划](../../../tests/test_harness.py) |
| 托管门禁 | [工程流程](../../../pm/engineering.py) | [生命周期](../../../tests/test_engineering.py) |
| 执行 | [工作进程](../../../pm/worker.py) | [协调](../../../tests/test_coordination.py) |
| 适配器 | [注册表](../../../runtimes/registry.py) | [适配器](../../../tests/test_adapters.py) |
| 证据 | [验证器](../../../pm/validators.py) | [领域测试](../../../tests/test_validators.py) |
| 恢复 | [归档](../../../pm/archive.py) | [演练](../../../tests/test_archive.py) |
| 生命周期就绪度 | [只读快照](../../../pm/readiness.py) | [视图和权限](../../../tests/test_readiness.py) |
| 生产资格 | [资格检查](../../../pm/qualification.py) | [门禁](../../../tests/test_qualification.py) |

## 扩展适配器

1. 实现 [Adapter](../../../runtimes/base.py)。在领取资源前用 `preflight(options)` 验证配置、可执行文件与凭据可用性。序列化配置、提示词和诊断均不得包含密钥。
2. 实现 `execute(context, options, emit)`。使用 `context.workspace` 和 `context.prompt()` 中限定的任务，只在授权范围修改并保留未提交状态。返回 `RuntimeResult(outcome, reason, session, usage)`，结果为 completed、failed 或 handoff。报告实测用量与脱敏诊断。
3. 在 `ADAPTERS` 注册。核查 CLI 选择、配置校验、[子进程序列化](../../../runtimes/child.py)、[监督](../../../runtimes/supervisor.py)和[性能统计](../../../pm/performance.py)中的运行时名单。路由比较应包含影响行为的配置。
4. 用确定性测试覆盖缺少配置、取消、超时、残缺日志、越界和中断恢复。确认过期结果不能推进新租约。L1 由所有者提交，L2 协调器可提交范围内的修改。

## 扩展验证

定义稳定的检查名、环境和证据契约，在基线绑定批准规则。测试合格制品、缺失或畸形字段、版本不符、设备不符、非法数值及阈值变化。跟踪证据经过独立证明、集成、发布复核及归档重放。如需新增门禁，显式更新资格检查，并记录仍需外部核查的断言。

## 测试与文档

使用临时检出目录、Python 3.10 或更高版本的虚拟环境、Git 以及 Node.js 18 或更高版本，在仓库根目录执行。部分集成测试绑定回环端口。环境故障、可选跳过项与断言通过数应分别记录。

```sh
node --version
python3 -m pip install -r requirements.txt -r requirements-console.txt playwright mistune==3.2.0
python3 -m unittest tests.test_archive tests.test_qualification
make test
python3 doc/build.py
python3 doc/build.py --check
```

SDK 用例需安装 `requirements-dsh.txt`，浏览器测试需将 `IF_BROWSER` 指向可用 Chrome。查看 [CI](../../../.github/workflows/validate.yml) 中的运行时配对与仪表板测试。在 `doc/source` 同时修改两种语言，保持命令一致，重新生成并提交 HTML。修改标题时保留旧章节链接。

## 从 v3.4 升级

先在私有副本试用，配套保存旧程序、受保护状态与仓库。变更策略前检查活动租约并处理待完成的发布。验证项目并比较健康与发布证据后再启用新集成。

- v3.5 引入跨项目规划。v3.6 新增规划建议与可选定价。修改基线前先评审建议。
- v3.7 新增分布式调度。对照物理资源与已有直接工作进程检查计划。
- v3.8 新增 CI 发现与部署回执。v3.9 新增身份维护与恢复演练。用隔离凭据和预发布设施测试。
- v4.0 新增[资格检查](qualification.md)。收集缺失证据并记录独立审批。采用细节见[版本历史](../../design/releases.md)。
- v4.1–v4.8 引入版本化材料、人工评审、控制台和工程验证。升级前备份，按[材料指南](artifacts.md)检查旧记录。
- v4.9–v4.9.4 提供[生命周期](lifecycle.md)、[隔离接入](onboarding.md)、[场景](scenarios.md)和[项目标识](isolation.md)。先检查身份和启用条件。
- v5.0.0 使用 `lifecycle readiness` 读取已启用项目的状态。升级不会自动推进阶段或授予审批。

## 就绪度回归测试

使用 Node.js 18 或更高版本运行界面渲染检查。`python3 -m unittest tests.test_readiness -v`
