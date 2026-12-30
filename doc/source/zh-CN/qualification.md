# 发布资格检查

## 解读报告

v5.0.0 的 `qualify` 命令检查十项生产条件。请结合 `missing`、`health_faults`、`integration_reason`、`revision` 和 `metrics` 判断。正常调用时，退出码 0 表示可送审，2 表示证据不足，1 表示命令或数据错误。审批与部署仍由外部系统负责。

人工评审的自管理周期对应集成提交 `d28de2a2`。传入匹配的归档后，`qualify` 确认健康、集成和恢复三项通过。此周期仍缺七项证据，分别为独立工作流、硬件检查、基准测试、完整上游构建、真实运行时对比、实测试点结果和已关闭的预发布回执。各目标项目应按各自的集成版本和证据单独评估。

前两条命令检查本地健康和发布条件。第三条不执行恢复演练。第四条使用私有备份目录和清单 SHA-256 摘要检查恢复。只有传入实测试点文件才能检查真实运行时对比及试点指标。平台发布 CI 不会自动满足目标项目的独立工作流条件。

```sh
./infrafrontier --root "$ROOT" health
./infrafrontier --root "$ROOT" release-check
./infrafrontier --root "$ROOT" qualify
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST"
```

| 条件 | 所需记录 |
|---|---|
| `health` | 协调器健康检查通过 |
| `integration` | 当前集成通过发布检查 |
| `independent_workflows` | 已集成并配置 GitHub 策略，另行核查工作流来源 |
| `hardware`、`benchmark` | 两类集成检查分别匹配已批准的验证规则与环境 |
| `upstream_build` | 清单包含 `upstream-build`，在 CI 中确认实际构建范围 |
| `staging_receipt` | 本次集成的预发布记录和回执均已关闭 |
| `recovery` | 归档可重放该版本且状态文件逐字节一致 |
| `live_comparison` | native 与 DSH 的配对实测摘要 |
| `pilot_targets` | 实测候选组达到评分目标 |

## 绑定独立 CI

建立基线前先查询目标仓库工作流编号，替换基线中的示例值，配置独立执行器与分支保护。GitHub 命令读取元数据，由操作员发布候选提交并创建拉取请求。

```yaml
github:
  repository: team/project
  base_branch: main
  event: pull_request
  workflow_ids: [42, 77]
```

```sh
./infrafrontier github-workflows "$REPO"
./infrafrontier github-pr "$REPO" "$NUMBER"
./infrafrontier github-runs "$REPO" "$FULL_SHA"
./infrafrontier --root "$ROOT" --actor-key "$KEYS/verifier" github-attest T01 candidate.json auto
```

使用 CI 角色密钥和[托管流程](managed-workflow.md)生成的候选清单。自动选择要求仅有一个匹配候选 SHA 和目标分支的同仓库、开放、非草稿请求。存在歧义时明确指定编号。重新证明前检查每个必需工作流的最新匹配运行。变更后重新评审。

## 预发布交接

集成后将此配置加入经评审的发布计划，写明版本、场景、监控、停止与回滚步骤。将摘要替换为不可变制品标识，使用已登记的发布密钥。

```yaml
deployment:
  environment: staging
  artifact: "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
```

```sh
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" release "$TAG" plan.yaml
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" deployment-export "$TAG"
```

通过已认证渠道传递请求。控制器执行部署，返回的 JSON 必须恰含 `request_id`、`status`（`closed` 或 `rolled_back`）、`run_id` 和 `observation`。核对请求编号并验证运行后记录结果。配置部署映射的发布必须用回执关闭。外部恢复后再记录回滚。

```sh
./infrafrontier --root "$ROOT" --actor-key "$KEYS/operator" deployment-result "$TAG" receipt.json
```

## 恢复演练

发布结束后确认 HEAD 位于已验证的集成提交，在项目外使用新的私有目录。独立保存清单摘要。未加密归档包括对应提交的 Git 历史、协调器状态和当前证据，须按敏感资料保护。为密钥、其他引用、待处理工作树、历史证据与日志另设恢复方案。

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" backup "$ARCHIVE"
./infrafrontier restore-check "$ARCHIVE" "$DIGEST"
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST"
```

DIGEST 取自可信备份记录。演练在隔离的裸仓库中校验，保留活动项目。导入回执等任何状态变动后需重新归档。若摘要不符，保留原件以供调查。

## 实测试点

参考[评分表结构](../../../evaluations/simulated.yaml)，丢弃全部示例数值。设置 `measured: true`，`revision` 为集成 SHA，`baseline` 和 `candidate` 分别指向 `cohorts` 中不同的键。使用相同工作负载和真实硬件，engineering_days 与 human_minutes 为正数，整数 attempts ≥ accepted > 0。候选计数须与当前周期一致。

checks、reviews、faults 和 recovery 均记录为整数对 [通过数, 总数]。候选组各项覆盖率须为百分之百，分母为正，critical、unauthorized、regressions 均为零。每次验收的人工分钟数至少降低 30%，每工程日验收量至少增加 20%。

将[在线对比](tutorials.md)摘要嵌入 `live_comparison`。要求 `scripted: false`、`matched_pair: true`、模型名相同、两组尝试数相等且为正，各至少一次验收，每次都有用量记录。保留服务商日志并独立审核测量数据。[评估器](../../../pm/qualification.py)检查提交的记录，无法鉴定实验真实性。

```sh
./infrafrontier --root "$ROOT" qualify "$ARCHIVE" "$DIGEST" "$PILOT"
```
