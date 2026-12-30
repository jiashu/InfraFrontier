# 生命周期编排

## 启用周期

全部任务处于待办状态时，托管项目可由所有者启用流程。本周期固定已校验的配置及摘要。将当前配置与项目记录一起保存。下一周期可启用新配置。未启用的项目保留原流程。

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" lifecycle init feature
./infrafrontier --root "$ROOT" lifecycle validate
./infrafrontier --root "$ROOT" lifecycle gates
./infrafrontier --root "$ROOT" lifecycle status
```

greenfield、brownfield、feature、migration 和 optimization 使用全部七阶段。bugfix 与 research 省略架构和设计阶段。使用小写名称。原 workflow 命令提供建议提纲，生命周期配置控制执行。控制台 Lifecycle 页读取 GET `/api/v1/lifecycle`。

## 操作门禁

| 阶段 | 所有者推进前的条件 |
|---|---|
| requirements | [已批准需求](requirements.md)与基线一致。 |
| architecture | 已批准的[模型和决定](architecture-review.md)覆盖需求。 |
| design | 评审 HLD、接口和 LLD，[绑定全部任务](design.md)。 |
| planning | 解决决策，核查路径、负责人、风险和预算。推进后可分派。 |
| implementation | 完成任务，独立证明候选版本并取得代码批准。 |
| verification | 每项检查登记通过的[用例结果](verification.md)，推进后允许 CI 集成。 |
| integration | 合并、重跑 CI、集成，并批准 metadata.revision 为集成 Git SHA 的 integration 制品。 |

候选证明前批准测试规格与用例。最终集成制品使用独立文档分支。外部发布授权前评审就绪报告。发布密钥保持独立。

```sh
./infrafrontier --root "$ROOT" --owner-key "$OWNER" lifecycle advance requirements
./infrafrontier --root "$ROOT" lifecycle history
```

对每个就绪阶段重复推进。阻塞阶段显示缺失输入。证明变化后需重新推进。解决评论或修改上游输入后重新检查关系图。早期历史仍保留。

## 自定义配置

可传入已评审 YAML 路径。以下精简配置允许独立准备其他文档，同时保留强制门禁。完整流程在 planning 前加入 architecture 和 design 并相应修改 depends_on。

```yaml
name: reviewed-fix
version: 1
stages:
  - id: requirements
    approval_roles: [requirements-reviewer]
    optional: [srs]
  - id: planning
    depends_on: [requirements]
  - id: implementation
    depends_on: [planning]
  - id: verification
    depends_on: [implementation]
    require_all_checks: true
  - id: integration
    depends_on: [verification]
    required_artifacts: [integration]
```

required_artifacts 增补阶段默认要求。仅显式 optional 输入可由所有者记录理由后例外处理。强制验证仍然执行。未知阶段、循环和缺少核心依赖都会校验失败。

## 查看就绪度与评审依据

在已有[项目标识](isolation.md)且已启用生命周期的受管项目上执行。将 REPORT 指向项目外可信目录中的新文件，避免使用符号链接。

```sh
./infrafrontier --root "$ROOT" lifecycle readiness
./infrafrontier --root "$ROOT" lifecycle readiness export "$REPORT"
```

1. 在控制台登录后选择 **Readiness**，或通过已认证会话读取 `GET /api/v1/lifecycle/readiness`。按阶段查看阻塞项。核对角色、建议操作、材料编号、修订号和评审编号。部分用户看不到其他人的指派信息。
2. 例如设计评审未完成时，先打开对应版本，检查需求覆盖和关联变更，再通过[评审流程](reviews.md)记录决定。刷新后检查阻塞项是否解除。读取和导出均不会批准或推进阶段。
3. 比较 `readiness@1` 的 `snapshot` 中的项目标识、基线、HEAD、状态摘要和证据摘要。时间戳可不同。若快照持续变化，等待写入结束后重试。若仍失败，检查项目标识、生命周期和导出路径，勿将失败视为通过。
4. 本地 CLI 使用文件系统权限。离线 HTML 含详细数据，按项目权限分发，审批前回到协调器核对当前版本。集成就绪与已验收分别由 `integration.ready` 和 `integration.accepted` 表示。未知值不能作为批准依据。生产状态在此视图中始终为 `unknown`，请另行运行 [qualify](qualification.md)。
