# 需求工程

## 建立层级

在托管基线创建单独的文档分支工作树，由可信编辑者提交 Markdown 文件。在制品描述中设置 `source_ref` 保持执行 HEAD 不变。保留该分支以便校验来源。

```sh
git -C "$ROOT" worktree add -b documents "$DOCS"
```

在参考复制项目的 DOCS 中提交 `docs/FR-01.md`，然后使用下面的描述。完整复制执行需求及验证器。单独定义业务和系统需求，通过[依赖列表](artifacts.md)关联父需求。叶节点使用 functional-requirement 或 non-functional-requirement。

```yaml
id: FR-01
type: functional-requirement
owner: runtime-lead
title: Independent buffer copy
revision: 1
source: docs/FR-01.md
source_ref: refs/heads/documents
metadata:
  priority: P1
  stakeholders: [runtime-team]
  requirement:
    revision: 1
    owner: runtime-lead
    source: SC-1
    scenario: Copy one byte buffer without aliasing it
    adr: ADR-01
    contract: copy@1
    acceptance: Mutating the source preserves copied bytes
    checks: {contract: simulator}
```

## 起草与评审

使用需求分析技能和受限工作任务在允许的草稿路径生成建议，提供场景、反例和量化边界。人工检查后再移到文档分支。登记并[提交](reviews.md)给 requirements-reviewer。在控制台比较 Specification、Document 与 Inputs，确认量化标准、依赖、相关方及验证方法。

```sh
./infrafrontier --root "$ROOT" requirements tree
./infrafrontier --root "$ROOT" requirements coverage
./infrafrontier --root "$ROOT" requirements validate
./infrafrontier --root "$ROOT" requirements export-srs "$OUTPUT"
```

OUTPUT 必须是项目外的新文件。缺少批准或执行记录不一致将阻止导出。控制台 Requirements 页读取 GET `/api/v1/requirements`。

## 受控变更

提出需求变更、分析影响、提交新文档，并登记与提议需求一致的新制品修订。文档与需求修订号可独立递增。评审后使用 `change approve` 在一次事务中绑定审核摘要并重置受影响的任务证据。未登记文档的需求保留原变更流程。
