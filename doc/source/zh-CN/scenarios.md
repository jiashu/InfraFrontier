# 鉴定场景

## 运行模拟

```sh
./infrafrontier scenario validate examples/scenarios/feature.yaml
./infrafrontier scenario preview examples/scenarios/feature.yaml
./infrafrontier scenario run examples/scenarios/feature.yaml results/one
./infrafrontier scenario status results/one
./infrafrontier scenario resume results/one
./infrafrontier scenario report results/one
./infrafrontier scenario compare results/one results/two
```

比较前先创建第二次运行。每次选择新的私有输出目录。退出码 0 表示成功，1 表示输入无效，2 表示受阻或失败。恢复时核对输入，跳过已完成检查并保留最终结果。运行中断时需使用新目录，避免重复副作用。

十个样例覆盖特性、修复、优化、需求变更、设计变更、拒绝、中断、集成失败、恢复和并发项目。独立计划选择内置测试。审核测试和计划后固定计划文件的 SHA-256。摘要标识内容，不能认证审核人。不会执行 YAML 提供的代码。

## 人工审核

将场景放在[接入配置](onboarding.md)旁，托管目标位于此目录下。接入时导入同一基线。独立审核后替换示例摘要。

```yaml
version: 1
scenario: {id: release, name: Release review, workflow: feature}
inputs: {project: project.yaml, baseline: baseline.yaml}
requirements: {minimum_tasks: 1, require_traceability: true, require_change_rehearsal: true, require_recovery_drill: true}
verification:
  plans:
    - {id: unit, file: checks.yaml, sha256: REPLACE_AFTER_REVIEW}
acceptance: {required_coverage: 1.0, unresolved_critical_defects: 0, unauthorized_approvals: 0}
review: {mode: human}
```

单独的 `checks.yaml` 将任务映射到所需的已认证检查编号。使用审核过的执行计划采集并认证结果。场景读取托管证据，不启动任意命令。

```yaml
version: 1
checks: {Filter: [filtering]}
```

签署前请完成生命周期并解决门禁缺口。发布人员恢复时提供私钥。恢复检查需要备份及可信摘要。三个可选要求默认开启。当前失败用例会阻止完整覆盖。角色检查依赖协调器记录和密钥保管。请人工核验审核人身份和外部缺陷。

```sh
./infrafrontier --actor-key "$RELEASE_KEY" scenario resume results/review "$ARCHIVE" "$DIGEST"
```

状态、JSON、Markdown 和离线 HTML 报告包含本地路径，请私密保存。报告仅反映当时状态。证据变更后重新运行。模拟不能替代人工签署。
