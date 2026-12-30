# 工程制品管理

## 准备制品

请在托管 Git 仓库中用外部 YAML 描述文件登记 `docs/` 下已提交的 Markdown。写入需所有者授权，作者信息取自 Git 文档历史。示例使用安装的模板演示操作，实际项目请换成真实工程文档。

```yaml
id: ARCH-001
type: architecture
title: Compiler memory architecture
revision: 1
owner: compiler-lead
source: docs/templates/architecture.md
dependencies: []
```

保存为 `artifact.yaml`。ROOT 指向托管项目，OWNER 为外部所有者密钥。已有项目先预览迁移。应用迁移会在 `.project/artifacts/` 下保存旧状态私有副本。新导入的项目已采用版本 1。

```sh
./infrafrontier --root "$ROOT" artifact migrate preview
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact migrate apply
./infrafrontier --root "$ROOT" --owner-key "$OWNER" artifact register artifact.yaml
./infrafrontier --root "$ROOT" artifact validate
./infrafrontier --root "$ROOT" artifact export ARCH-001 1
```

## 修订规则

新草稿修订号加一。其他制品可通过 `dependencies: [{id: ARCH-001, revision: 1}]` 引用已登记输入。可选结构化字段放入 `metadata`。每个编号的类型固定。

```text
business-requirement system-requirement requirement functional-requirement
non-functional-requirement srs architecture adr hld lld interface implementation
test-specification test-case integration release
```

开工前登记计划变动。新 Git 提交会移动 HEAD。分派前遵守现有基线协调规则，单独评审受保护的变动。登记本身不会批准需求或更新任务输入。

## 完整性与恢复

历史记录含 Git 提交、对象、摘要与时间。导出读取私有快照。来源漂移表示磁盘或 HEAD 与最新登记不一致，修订前先核查 Git 历史。快照受损时保留现场并使用可信备份。已验证发布归档包含全部登记快照和关联提交。迁移副本含敏感状态。恢复迁移前副本时应先停用协调器、备份当前状态并匹配仓库和程序版本。
