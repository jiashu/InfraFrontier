# 隔离接入

## 准备本地仓库

请将配置保存在仓库之外。检查会显示提交版本、工作区状态及依据目录名推荐的配置。仅复制已提交内容。安装前请审核可信仓库和输入文件。

```sh
./infrafrontier project inspect ../sample
./infrafrontier project init-config ../sample project.yaml
./infrafrontier project validate project.yaml
./infrafrontier project preview project.yaml
./infrafrontier project onboard project.yaml "$FINGERPRINT"
./infrafrontier --root managed/sample project status
```

将 `FINGERPRINT` 设为审核后的预览指纹。核对提交、保留文件、冲突、模板、目标及输入摘要。变更后重新预览。默认目标使用源目录名。

## 配置

```yaml
version: 1
project: {id: sample, name: Sample, repository: ../sample, revision: HEAD, profile: generic}
workspace: {mode: isolated, destination: managed/sample}
engineering: {baseline: engineering/baseline.yaml, policy: engineering/policy.yaml, workflow: feature}
execution: {runtime: native, configuration: private/runtimes.yaml}
verification: {plans: [checks/unit.yaml]}
resources: {agents: 4, reviewers: 2}
```

路径相对配置文件。仅版本、项目和工作区必填。策略应基于 `policies/default.yaml` 的完整内容。提供基线时必须通过托管导入，并初始化所选生命周期。省略时等待手动导入。人数仅用于规划，成员需另行注册。检查计划仅复制供审核，接入时不执行。

## 保管与恢复

分离检出的副本使用本地协调器 Git 配置，没有推送远端。保留原有指南和模板。保留目录、子模块及不安全的路径冲突会阻止安装。运行时配置应放在源仓库之外并使用 0600 权限。密钥使用环境变量引用。未提供配置时只记录运行时选择。

保护 `managed/sample.private/owner.key` 和输入副本。托管副本的概览显示接入快照。当前任务状态请使用 `status`。捕获到错误时会清理新建副本。强制中断后请检查两个目录，换新目标重试。
